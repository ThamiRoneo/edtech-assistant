import os


class Settings:
    def __init__(self):
        self.ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
        self.DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://edtech:edtech@localhost:5432/edtech")
        self.REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.CLERK_SECRET_KEY = os.getenv("CLERK_SECRET_KEY", "")
        self.CLERK_PUBLISHABLE_KEY = os.getenv("CLERK_PUBLISHABLE_KEY", "")
        self.CLERK_JWKS_URL = os.getenv("CLERK_JWKS_URL", "")
        self.CLERK_ISSUER = os.getenv("CLERK_ISSUER", "")
        self.CLERK_AUDIENCE = os.getenv("CLERK_AUDIENCE", "")
        self.DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() == "true"
        self.DEMO_JWT_SECRET = os.getenv("DEMO_JWT_SECRET", "")
        self.DEMO_USER_ID = os.getenv("DEMO_USER_ID", "demo-user")
        self.DEMO_USER_EMAIL = os.getenv("DEMO_USER_EMAIL", "demo@example.com")
        self.OPENAI_API_BASE = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
        self.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
        self.LLM_MODEL_GRADE = os.getenv("LLM_MODEL_GRADE", "gpt-4o-mini")
        self.LLM_MODEL_TUTOR = os.getenv("LLM_MODEL_TUTOR", "gpt-4o")
        self.S3_ENDPOINT = os.getenv("S3_ENDPOINT", "")
        self.S3_BUCKET = os.getenv("S3_BUCKET", "opengrade-uploads")
        self.S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "")
        self.S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "")
        self.S3_REGION = os.getenv("S3_REGION", "us-east-1")
        # MinIO and some S3-compatible stores require path-style addressing
        # (endpoint/bucket/key instead of bucket.endpoint/key).
        self.S3_FORCE_PATH_STYLE = os.getenv("S3_FORCE_PATH_STYLE", "false").lower() == "true"
        try:
            self.S3_PRESIGN_EXPIRES = int(os.getenv("S3_PRESIGN_EXPIRES", "3600"))
        except ValueError:
            self.S3_PRESIGN_EXPIRES = 3600
        self.CORS_ORIGINS = [
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
            if origin.strip()
        ]
        self.TRUSTED_PROXIES = [p.strip() for p in os.getenv("TRUSTED_PROXIES", "").split(",") if p.strip()]
        self.RATE_LIMIT_FAIL_CLOSED = os.getenv("RATE_LIMIT_FAIL_CLOSED", "false").lower() == "true"

    def validate(self):
        missing = []
        if self.ENVIRONMENT == "production":
            if not self.CLERK_SECRET_KEY:
                missing.append("CLERK_SECRET_KEY")
            if not self.CLERK_JWKS_URL:
                missing.append("CLERK_JWKS_URL")
            if not self.OPENAI_API_KEY:
                missing.append("OPENAI_API_KEY")
            if not self.DATABASE_URL or "edtech:edtech" in self.DATABASE_URL:
                missing.append("DATABASE_URL")
            if not self.REDIS_URL:
                missing.append("REDIS_URL")
            # Image grading needs real object storage in production.
            if not self.S3_ACCESS_KEY:
                missing.append("S3_ACCESS_KEY")
            if not self.S3_SECRET_KEY:
                missing.append("S3_SECRET_KEY")
            if not self.S3_BUCKET:
                missing.append("S3_BUCKET")
        if self.DEMO_MODE and self.ENVIRONMENT == "production":
            missing.append("DEMO_MODE (must be disabled in production)")
        if self.DEMO_MODE and not self.DEMO_JWT_SECRET:
            missing.append("DEMO_JWT_SECRET")
        if missing:
            raise RuntimeError(f"Missing required env vars: {', '.join(missing)}")


settings = Settings()
