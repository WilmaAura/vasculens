"""Tests for StorageService, canonical storageKey validation, and path traversal protection."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from app.core.errors import VascuLensError
from app.schemas.common import ErrorCode
from app.services.storage import (
    LocalStorageService,
    S3StorageService,
    build_storage_key,
    validate_storage_key,
)


def test_build_and_validate_canonical_storage_key() -> None:
    """build_storage_key must produce a valid key without user filenames."""
    screening_id = UUID("7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60")
    ts = datetime(2026, 12, 30, 6, 30, tzinfo=UTC)
    key = build_storage_key(screening_id, "fundus-sanitized", "jpg", timestamp=ts)
    assert key == "screenings/2026/12/7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60/fundus-sanitized.jpg"
    assert validate_storage_key(key) == key


@pytest.mark.parametrize(
    "bad_key",
    [
        "",
        "../etc/passwd",
        "screenings/2026/12/7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60/../../secret.jpg",
        "screenings\\2026\\12\\7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60\\img.jpg",
        "/screenings/2026/12/7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60/img.jpg",
        "screenings/2026/12/7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60/img.exe",
        "screenings/2026/12/7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60/img.jpg\x00.png",
    ],
)
def test_validate_storage_key_rejects_traversal_and_invalid_formats(bad_key: str) -> None:
    """Invalid or traversal keys must fail closed with INVALID_ASSET_KEY."""
    with pytest.raises(VascuLensError) as exc_info:
        validate_storage_key(bad_key)
    assert exc_info.value.code == ErrorCode.INVALID_ASSET_KEY
    assert exc_info.value.status_code == 400


def test_local_storage_crud_and_access_url(tmp_path: Path) -> None:
    """LocalStorageService must store, read, check existence, and delete bytes safely."""
    service = LocalStorageService(base_dir=tmp_path)
    key = "screenings/2026/12/7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60/gradcam-diabetes.png"
    payload = b"\x89PNG\r\n\x1a\nfake-png-bytes"

    assert not service.exists(key)
    stored_key = service.put_bytes(key, payload, "image/png")
    assert stored_key == key
    assert service.exists(key)
    assert service.get_bytes(key) == payload
    assert service.get_access_url(key).startswith("/api/v1/assets/")

    service.delete(key)
    assert not service.exists(key)
    with pytest.raises(VascuLensError) as exc_info:
        service.get_bytes(key)
    assert exc_info.value.code == ErrorCode.ASSET_NOT_FOUND


def test_s3_storage_with_mock_client() -> None:
    """S3StorageService must delegate put/get/head/delete/presign with validated keys."""
    store: dict[str, bytes] = {}

    class FakeBody:
        def __init__(self, data: bytes) -> None:
            self._data = data

        def read(self) -> bytes:
            return self._data

    class FakeS3Client:
        def put_object(self, **kwargs: Any) -> None:
            store[f"{kwargs['Bucket']}/{kwargs['Key']}"] = kwargs["Body"]

        def get_object(self, **kwargs: Any) -> dict[str, Any]:
            full_key = f"{kwargs['Bucket']}/{kwargs['Key']}"
            if full_key not in store:
                raise KeyError(full_key)
            return {"Body": FakeBody(store[full_key])}

        def head_object(self, **kwargs: Any) -> dict[str, Any]:
            if f"{kwargs['Bucket']}/{kwargs['Key']}" not in store:
                raise KeyError(kwargs["Key"])
            return {}

        def delete_object(self, **kwargs: Any) -> None:
            store.pop(f"{kwargs['Bucket']}/{kwargs['Key']}", None)

        def generate_presigned_url(self, client_method: str, **kwargs: Any) -> str:
            params = kwargs["Params"]
            ttl = kwargs["ExpiresIn"]
            return f"https://s3.local/{params['Bucket']}/{params['Key']}?ttl={ttl}"

    service = S3StorageService(bucket_name="vasculens-test", client=FakeS3Client())
    key = "screenings/2026/12/7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60/fundus-sanitized.jpg"
    data = b"\xff\xd8\xff\xe0jpeg-bytes"

    service.put_bytes(key, data, "image/jpeg")
    assert service.exists(key)
    assert service.get_bytes(key) == data
    assert service.get_access_url(key).startswith("https://s3.local/vasculens-test/")
    service.delete(key)
    assert not service.exists(key)
