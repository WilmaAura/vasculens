"""StorageService abstraction with LocalFilesystem and S3-compatible backends."""

import re
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote
from uuid import UUID

from app.core.config import Settings
from app.core.errors import VascuLensError
from app.schemas.common import ErrorCode, StorageBackendType

CANONICAL_STORAGE_KEY_REGEX = re.compile(
    r"^screenings/[0-9]{4}/[0-9]{2}/[0-9a-f-]{36}/[a-z0-9-]+\.(jpg|png)$"
)
SAFE_SLUG_REGEX = re.compile(r"^[a-z0-9-]+$")


def validate_storage_key(storage_key: str) -> str:
    """Validate storageKey against the canonical CONTRACTS.md 6.6 pattern."""
    if (
        not storage_key
        or "\x00" in storage_key
        or "\\" in storage_key
        or ".." in storage_key
        or not CANONICAL_STORAGE_KEY_REGEX.fullmatch(storage_key)
    ):
        raise VascuLensError(
            code=ErrorCode.INVALID_ASSET_KEY,
            message="Format assetKey tidak valid atau melanggar aturan keamanan path.",
            status_code=400,
        )
    return storage_key


def build_storage_key(
    screening_id: UUID,
    asset_slug: str,
    extension: Literal["jpg", "png"],
    timestamp: datetime | None = None,
) -> str:
    """Build a canonical storageKey without exposing original user filenames."""
    if not SAFE_SLUG_REGEX.fullmatch(asset_slug):
        raise ValueError(f"Invalid asset_slug: {asset_slug!r}")
    dt = (timestamp or datetime.now(UTC)).astimezone(UTC)
    key = f"screenings/{dt.year:04d}/{dt.month:02d}/{screening_id}/{asset_slug}.{extension}"
    return validate_storage_key(key)


class StorageService(ABC):
    """Abstract object/file storage interface (no BLOBs in PostgreSQL)."""

    backend_type: StorageBackendType

    @abstractmethod
    def put_bytes(self, storage_key: str, data: bytes, content_type: str) -> str:
        """Store raw bytes under a validated storage_key and return the key."""

    @abstractmethod
    def get_bytes(self, storage_key: str) -> bytes:
        """Retrieve raw bytes for a validated storage_key."""

    @abstractmethod
    def exists(self, storage_key: str) -> bool:
        """Return True if an object exists for the validated storage_key."""

    @abstractmethod
    def delete(self, storage_key: str) -> None:
        """Delete an object if it exists."""

    @abstractmethod
    def get_access_url(self, storage_key: str) -> str:
        """Return an API URL or presigned URL for retrieving the asset."""


class LocalStorageService(StorageService):
    """Local filesystem implementation of StorageService for development."""

    backend_type = StorageBackendType.LOCAL

    def __init__(self, base_dir: str | Path) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_safe_path(self, storage_key: str) -> Path:
        validated_key = validate_storage_key(storage_key)
        candidate = (self.base_dir / validated_key).resolve()
        if not candidate.is_relative_to(self.base_dir):
            raise VascuLensError(
                code=ErrorCode.INVALID_ASSET_KEY,
                message="Akses path di luar direktori storage ditolak.",
                status_code=400,
            )
        return candidate

    def put_bytes(self, storage_key: str, data: bytes, content_type: str) -> str:
        target = self._resolve_safe_path(storage_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return storage_key

    def get_bytes(self, storage_key: str) -> bytes:
        target = self._resolve_safe_path(storage_key)
        if not target.is_file():
            raise VascuLensError(
                code=ErrorCode.ASSET_NOT_FOUND,
                message="Aset gambar tidak ditemukan.",
                status_code=404,
            )
        return target.read_bytes()

    def exists(self, storage_key: str) -> bool:
        target = self._resolve_safe_path(storage_key)
        return target.is_file()

    def delete(self, storage_key: str) -> None:
        target = self._resolve_safe_path(storage_key)
        if target.is_file():
            target.unlink()

    def get_access_url(self, storage_key: str) -> str:
        validated_key = validate_storage_key(storage_key)
        return f"/api/v1/assets/{quote(validated_key, safe='')}"


class S3StorageService(StorageService):
    """S3-compatible object storage implementation (MinIO / R2 / Supabase)."""

    backend_type = StorageBackendType.S3

    def __init__(
        self,
        bucket_name: str,
        endpoint_url: str | None = None,
        region_name: str = "us-east-1",
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
        presigned_ttl_seconds: int = 900,
        client: Any | None = None,
    ) -> None:
        self.bucket_name = bucket_name
        self.presigned_ttl_seconds = presigned_ttl_seconds
        if client is not None:
            self._client = client
        else:
            import boto3

            self._client = boto3.client(
                "s3",
                endpoint_url=endpoint_url,
                region_name=region_name,
                aws_access_key_id=access_key_id,
                aws_secret_access_key=secret_access_key,
            )

    def put_bytes(self, storage_key: str, data: bytes, content_type: str) -> str:
        validated_key = validate_storage_key(storage_key)
        self._client.put_object(
            Bucket=self.bucket_name,
            Key=validated_key,
            Body=data,
            ContentType=content_type,
        )
        return validated_key

    def get_bytes(self, storage_key: str) -> bytes:
        validated_key = validate_storage_key(storage_key)
        try:
            response = self._client.get_object(Bucket=self.bucket_name, Key=validated_key)
            body = response["Body"].read()
            return bytes(body)
        except Exception as exc:
            raise VascuLensError(
                code=ErrorCode.ASSET_NOT_FOUND,
                message="Aset gambar tidak ditemukan di object storage.",
                status_code=404,
            ) from exc

    def exists(self, storage_key: str) -> bool:
        validated_key = validate_storage_key(storage_key)
        try:
            self._client.head_object(Bucket=self.bucket_name, Key=validated_key)
            return True
        except Exception:
            return False

    def delete(self, storage_key: str) -> None:
        validated_key = validate_storage_key(storage_key)
        self._client.delete_object(Bucket=self.bucket_name, Key=validated_key)

    def get_access_url(self, storage_key: str) -> str:
        validated_key = validate_storage_key(storage_key)
        url = self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket_name, "Key": validated_key},
            ExpiresIn=self.presigned_ttl_seconds,
        )
        return str(url)


def get_storage_service(settings: Settings) -> StorageService:
    """Factory returning the configured StorageService backend."""
    if settings.storage_backend == "s3":
        return S3StorageService(
            bucket_name=settings.s3_bucket_name,
            endpoint_url=settings.s3_endpoint_url,
            region_name=settings.s3_region,
            access_key_id=settings.s3_access_key_id,
            secret_access_key=settings.s3_secret_access_key,
            presigned_ttl_seconds=settings.s3_presigned_url_ttl_seconds,
        )
    return LocalStorageService(base_dir=settings.local_storage_root)
