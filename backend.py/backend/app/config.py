import json
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str | None = None   # local development
    db_secret_arn: str | None = None  # production: AWS Secrets Manager secret (RDS format)
    aws_region: str = "ap-south-1"
    s3_bucket: str | None = None      # unset = file uploads switched off
    event_year: int = 2027
    db_pool_size: int = 10
    db_max_overflow: int = 5
    db_statement_timeout_ms: int = 5000
    cors_origins: str = "http://localhost:5173"  # comma-separated trusted frontend origins
    session_hours: int = 8
    rate_register_per_min: int = 60   # per client IP, per server copy (campuses share IPs: keep generous)
    rate_presign_per_min: int = 30
    rate_login_per_min: int = 20

def _secret_url(arn: str, region: str) -> str:
    import boto3
    sec = json.loads(boto3.client("secretsmanager", region_name=region).get_secret_value(SecretId=arn)["SecretString"])
    return URL.create("postgresql+psycopg", username=sec["username"], password=sec["password"], host=sec["host"],
                      port=int(sec.get("port", 5432)), database=sec.get("dbname", "techventure")
                      ).render_as_string(hide_password=False)  # URL.create escapes odd characters in the password

def load() -> Settings:
    s = Settings()
    if not s.database_url:
        if not s.db_secret_arn:
            raise RuntimeError("Set DATABASE_URL, or DB_SECRET_ARN to read the database login from Secrets Manager")
        s.database_url = _secret_url(s.db_secret_arn, s.aws_region)
    return s

settings = load()
