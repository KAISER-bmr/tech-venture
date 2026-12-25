import io, json
import boto3, pytest
from botocore.exceptions import ClientError
from sqlalchemy import select
from sqlalchemy.engine import make_url
from app import config, storage
from app.config import settings
from app.db import SessionLocal
from app.models import AuditLog, Document
from test_api import c, job, login, post, team

JF = "/api/registrations/job-fair"

class FakeS3:
    def __init__(self): self.objs, self.after_get = {}, None
    def etag(self, key): return '"' + str(hash(self.objs[key])) + '"'
    def generate_presigned_post(self, bucket, key, Fields, Conditions, ExpiresIn):
        return {"url": f"https://s3.test/{bucket}", "fields": {**Fields, "key": key}}
    def head_object(self, Bucket, Key):
        if Key not in self.objs: raise ClientError({"Error": {"Code": "404"}}, "HeadObject")
        return {"ContentLength": len(self.objs[Key]), "ETag": self.etag(Key)}
    def get_object(self, Bucket, Key, Range, IfMatch=None):
        if IfMatch and IfMatch != self.etag(Key): raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "GetObject")
        data = self.objs[Key][:5]
        if self.after_get: self.after_get()
        return {"Body": io.BytesIO(data)}
    def copy_object(self, Bucket, Key, CopySource, CopySourceIfMatch=None):
        if CopySourceIfMatch and CopySourceIfMatch != self.etag(CopySource["Key"]):
            raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "CopyObject")
        self.objs[Key] = self.objs[CopySource["Key"]]
    def generate_presigned_url(self, op, Params, ExpiresIn): return f"https://s3.test/{Params['Key']}?sig"

@pytest.fixture
def s3(monkeypatch):
    f = FakeS3()
    monkeypatch.setattr(settings, "s3_bucket", "bkt"); monkeypatch.setattr(storage, "_s3", lambda: f)
    return f

def upload(s3, data=b"%PDF-1.7 hello", kind="resume"):
    key = c.post("/api/uploads/presign", json={"kind": kind}).json()["data"]["key"]
    s3.objs[key] = data
    return key

def test_uploads_off_without_bucket():
    assert c.post("/api/uploads/presign", json={"kind": "resume"}).status_code == 503
    assert post(job(), path=JF).status_code == 201  # local development needs no S3

def test_presign(s3):
    d = c.post("/api/uploads/presign", json={"kind": "resume"}).json()["data"]
    assert d["key"].startswith("pending/") and d["fields"]["Content-Type"] == "application/pdf" and d["max_bytes"] == 5 * 1024**2
    assert c.post("/api/uploads/presign", json={"kind": "exe"}).status_code == 422

def test_resume_flow_and_admin_download(s3):
    r = post({**job(), "resume_key": upload(s3)}, path=JF)
    assert r.status_code == 201
    rid = r.json()["data"]["registration_id"]
    with SessionLocal() as db: doc = db.scalar(select(Document))
    assert doc.s3_key.startswith("documents/") and doc.s3_key in s3.objs
    v = login("viewer")
    url = c.get(f"/api/admin/registrations/{rid}/documents/resume", headers=v).json()["data"]["url"]
    assert doc.s3_key in url
    with SessionLocal() as db: assert db.scalar(select(AuditLog.action)) == "download_resume"
    assert c.get(f"/api/admin/registrations/{rid}/documents/pitch_deck", headers=v).status_code == 404
    assert c.get(f"/api/admin/registrations/{rid}/documents/resume").status_code == 401
    assert c.get(f"/api/admin/registrations/{rid}", headers=v).json()["data"]["documents"][0]["kind"] == "resume"

def test_bad_uploads_rejected(s3):
    assert post(job(), path=JF).status_code == 422                                    # resume required
    assert post({**job(), "resume_key": "pending/" + "a" * 32 + ".pdf"}, path=JF).status_code == 422  # never uploaded
    assert post({**job(), "resume_key": upload(s3, b"MZ not a pdf")}, path=JF).status_code == 422
    assert post({**job(), "resume_key": "../../etc/passwd"}, path=JF).status_code == 422
    b = team(("hackathon",)); b["pitch_deck_key"] = upload(s3, kind="pitch_deck")
    assert post(b).status_code == 422                                                 # deck needs Startup Conclave
    b = team(("startup",), (0,)); b["pitch_deck_key"] = upload(s3, kind="pitch_deck")
    assert post(b).status_code == 201

def test_rate_limits(monkeypatch):
    monkeypatch.setattr(settings, "rate_presign_per_min", 2)
    codes = [c.post("/api/uploads/presign", json={"kind": "resume"}) for _ in range(3)]
    assert [x.status_code for x in codes] == [503, 503, 429] and int(codes[2].headers["retry-after"]) > 0
    monkeypatch.setattr(settings, "rate_register_per_min", 1)
    assert post(team()).status_code == 201
    assert post(team(("startup",), (5,))).status_code == 429

def test_secrets_manager_url(monkeypatch):
    class SM:
        def get_secret_value(self, SecretId):
            return {"SecretString": json.dumps({"username": "tv", "password": "p@ss/w:rd%", "host": "db.x", "port": 5432})}
    monkeypatch.setattr(boto3, "client", lambda name, region_name=None: SM())
    u = make_url(config._secret_url("arn:x", "ap-south-1"))
    assert (u.password, u.host, u.database) == ("p@ss/w:rd%", "db.x", "techventure")

def test_access_log_is_a_metric_line(capsys):
    c.get("/api/events"); c.get("/health/live")
    lines = [json.loads(x) for x in capsys.readouterr().out.splitlines() if x.startswith("{")]
    assert len(lines) == 1 and lines[0]["Route"] == "/api/events" and lines[0]["Status"] == 200 and "_aws" in lines[0]

def test_secret_without_host_uses_db_host(monkeypatch):
    class SM:
        def get_secret_value(self, SecretId): return {"SecretString": json.dumps({"username": "tv", "password": "x"})}
    monkeypatch.setattr(boto3, "client", lambda name, region_name=None: SM())
    assert make_url(config._secret_url("arn:x", "r", host="rds.example")).host == "rds.example"

def test_upload_key_works_once_and_only_if_issued(s3):
    k = upload(s3)
    assert post({**job(0), "resume_key": k}, path=JF).status_code == 201
    r = post({**job(1), "resume_key": k}, path=JF)
    assert r.status_code == 422 and r.json()["error"]["code"] == "upload_invalid"
    s3.objs["pending/" + "b" * 32 + ".pdf"] = b"%PDF-1.4"  # exists in S3 but we never issued it
    assert post({**job(2), "resume_key": "pending/" + "b" * 32 + ".pdf"}, path=JF).status_code == 422

def test_file_swapped_after_check_is_not_copied(s3):
    k = upload(s3)
    s3.after_get = lambda: s3.objs.__setitem__(k, b"MZ not a pdf any more")  # attacker re-uploads mid-check
    r = post({**job(), "resume_key": k}, path=JF)
    assert r.status_code == 422 and r.json()["error"]["code"] == "upload_invalid"
    assert not any(x.startswith("documents/") for x in s3.objs)

def test_production_refuses_unsafe_defaults(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(RuntimeError, match="TRUSTED_PROXY_HOPS"): config.load()
    monkeypatch.setenv("TRUSTED_PROXY_HOPS", "1")
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"): config.load()
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5173")
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"): config.load()
    monkeypatch.setenv("CORS_ORIGINS", "https://techventure.college.edu")
    assert config.load().trusted_proxy_hops == 1
