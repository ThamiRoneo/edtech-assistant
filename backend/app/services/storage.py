try:
    import boto3
    from botocore.config import Config as BotoConfig
    from botocore.exceptions import ClientError
except Exception:
    boto3 = None
    BotoConfig = None
    ClientError = Exception

from app.core.config import settings
from typing import Any, Dict, Optional, Tuple


def build_client_kwargs(s=settings) -> Dict[str, Any]:
    """boto3 client kwargs from settings (pure; unit-testable without network).

    Real AWS S3 needs no endpoint. MinIO / S3-compatible stores set
    S3_ENDPOINT and usually S3_FORCE_PATH_STYLE=true.
    """
    kwargs: Dict[str, Any] = {
        "aws_access_key_id": s.S3_ACCESS_KEY,
        "aws_secret_access_key": s.S3_SECRET_KEY,
        "region_name": getattr(s, "S3_REGION", "us-east-1") or "us-east-1",
    }
    if getattr(s, "S3_ENDPOINT", ""):
        kwargs["endpoint_url"] = s.S3_ENDPOINT
    if BotoConfig is not None and getattr(s, "S3_FORCE_PATH_STYLE", False):
        kwargs["config"] = BotoConfig(s3={"addressing_style": "path"})
    return kwargs


class StorageService:
    def __init__(self):
        self.client = None
        if boto3 and settings.S3_ACCESS_KEY and settings.S3_SECRET_KEY:
            try:
                self.client = boto3.client("s3", **build_client_kwargs())
            except Exception:
                self.client = None
        self.bucket = settings.S3_BUCKET

    @property
    def is_configured(self) -> bool:
        return self.client is not None

    def ensure_bucket(self) -> bool:
        """Create the configured bucket if missing (local MinIO convenience).

        No-op (False) when storage is unconfigured. Idempotent.
        """
        if not self.client:
            return False
        try:
            self.client.head_bucket(Bucket=self.bucket)
            return True
        except Exception:
            try:
                self.client.create_bucket(Bucket=self.bucket)
                return True
            except Exception:
                return False

    def generate_presigned_put(self, key: str, content_type: str = "application/octet-stream", expires_in: Optional[int] = None) -> Optional[str]:
        if not self.client:
            return None
        try:
            url = self.client.generate_presigned_url(
                "put_object",
                Params={"Bucket": self.bucket, "Key": key, "ContentType": content_type},
                ExpiresIn=expires_in if expires_in is not None else settings.S3_PRESIGN_EXPIRES,
            )
            return url
        except Exception:
            return None

    def generate_presigned_get(self, key: str, expires_in: Optional[int] = None) -> Optional[str]:
        if not self.client:
            return None
        try:
            return self.client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": key},
                ExpiresIn=expires_in if expires_in is not None else settings.S3_PRESIGN_EXPIRES,
            )
        except Exception:
            return None

    def get_object_bytes(self, key: str) -> Optional[Tuple[bytes, Optional[str]]]:
        """Download an object, returning (bytes, content_type) or None."""
        if not self.client:
            return None
        try:
            resp = self.client.get_object(Bucket=self.bucket, Key=key)
            body = resp["Body"].read()
            return body, resp.get("ContentType")
        except Exception:
            return None


storage_service = StorageService()
