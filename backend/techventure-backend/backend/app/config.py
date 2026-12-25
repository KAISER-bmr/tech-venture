import json
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str | None = None   # local development
    db_secret_arn: str | None = None  # production: AWS Secrets Manager secret (RDS format)
    db_host: str | None = None        # needed only if the secret has no "host" (RDS-managed master secrets hold just username and password)
    db_port: int = 5432
    db_name: str = "techventure"
    aws_region: str = "ap-south-1"
    s3_bucket: str | None = None      # unset = file uploads switched off
    event_year: int = 2027
    db_pool_size: int = 10
    db_max_overflow: int = 5
    db_statement_timeout_ms: int = 5000
    cors_origins: str = "http://localhost:5173"  # comma-separated trusted frontend origins
    session_hours: int = 8
    app_env: str = "development"      # "production" turns on strict start-up checks
    rate_register_per_min: int = 60   # per client IP, per server copy (campuses share IPs: keep generous)
    rate_presign_per_min: int = 30
    rate_login_per_min: int = 20
    trusted_proxy_hops: int = 0       # proxies in front of the API: 0 = none, 1 = ALB, 2 = CloudFront + ALB
    max_body_bytes: int = 262144      # JSON request limit; PDFs never pass through the API

def _secret_url(arn: str, region: str, host: str | None = None, port: int = 5432, name: str = "techventure") -> str:
    import boto3
    sec = json.loads(boto3.client("secretsmanager", region_name=region).get_secret_value(SecretId=arn)["SecretString"])
    return URL.create("postgresql+psycopg", username=sec["username"], password=sec["password"], host=sec.get("host") or host,
                      port=int(sec.get("port", port)), database=sec.get("dbname", name)
                      ).render_as_string(hide_password=False)  # URL.create escapes odd characters in the password

def load() -> Settings:
    s = Settings()
    if s.app_env == "production":  # a wrong proxy count would make every visitor share one rate-limit bucket
        if "trusted_proxy_hops" not in s.model_fields_set:
            raise RuntimeError("Production needs TRUSTED_PROXY_HOPS (1 = ALB, 2 = CloudFront + ALB, 0 = no proxy)")
        if "cors_origins" not in s.model_fields_set or "localhost" in s.cors_origins:
            raise RuntimeError("Production needs CORS_ORIGINS set to the real frontend address")
    if not s.database_url:
        if not s.db_secret_arn:
            raise RuntimeError("Set DATABASE_URL, or DB_SECRET_ARN to read the database login from Secrets Manager")
        s.database_url = _secret_url(s.db_secret_arn, s.aws_region, s.db_host, s.db_port, s.db_name)
    return s

settings = load()
