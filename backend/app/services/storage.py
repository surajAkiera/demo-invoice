"""
Aarama E-Invoicing — Object Storage Service
════════════════════════════════════════════
Unified file storage for invoice artifacts:
  - PDF invoices and reports
  - UBL XML documents
  - OCR source images
  - CSV upload archives
  - Audit export files

Backends:
  - local   — filesystem (dev/test)
  - s3      — AWS S3
  - gcs     — Google Cloud Storage

Path convention:
  {tenant_id}/{category}/{year}/{month}/{filename}
  e.g. a1000000-.../invoices/2026/02/INV-2026-0042.pdf
"""
import hashlib
import io
import logging
import mimetypes
import os
import shutil
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Optional, BinaryIO

logger = logging.getLogger("aarama.storage")


class StorageBackend(str, Enum):
    LOCAL = "local"
    S3 = "s3"
    GCS = "gcs"


class FileCategory(str, Enum):
    INVOICES = "invoices"
    UBL_XML = "ubl-xml"
    REPORTS = "reports"
    OCR_SOURCE = "ocr-source"
    CSV_UPLOADS = "csv-uploads"
    EXPORTS = "exports"
    ATTACHMENTS = "attachments"


@dataclass
class StoredFile:
    key: str                       # Full storage path
    url: str = ""                  # Download URL (pre-signed or public)
    size_bytes: int = 0
    content_type: str = ""
    sha256: str = ""
    backend: str = "local"
    created_at: str = ""


@dataclass
class StorageConfig:
    backend: str = "local"
    local_path: str = "/data/aarama-storage"
    s3_bucket: str = ""
    s3_region: str = "me-south-1"    # Bahrain (closest to UAE)
    s3_prefix: str = ""
    gcs_bucket: str = ""
    gcs_prefix: str = ""
    presign_expiry: int = 3600       # Pre-signed URL expiry (seconds)

    @classmethod
    def from_env(cls) -> "StorageConfig":
        return cls(
            backend=os.getenv("STORAGE_BACKEND", "local"),
            local_path=os.getenv("STORAGE_LOCAL_PATH", "/data/aarama-storage"),
            s3_bucket=os.getenv("STORAGE_S3_BUCKET", ""),
            s3_region=os.getenv("STORAGE_S3_REGION", "me-south-1"),
            s3_prefix=os.getenv("STORAGE_S3_PREFIX", ""),
            gcs_bucket=os.getenv("STORAGE_GCS_BUCKET", ""),
            gcs_prefix=os.getenv("STORAGE_GCS_PREFIX", ""),
            presign_expiry=int(os.getenv("STORAGE_PRESIGN_EXPIRY", "3600")),
        )


# ═══════════════════════════════════════════════════════════
# STORAGE INTERFACE
# ═══════════════════════════════════════════════════════════

class ObjectStorage:
    """Unified object storage interface."""

    def __init__(self, config: Optional[StorageConfig] = None):
        self.config = config or StorageConfig.from_env()

    def _key(self, tenant_id: str, category: str, filename: str) -> str:
        """Build a storage key: {tenant}/{category}/{year}/{month}/{filename}"""
        now = datetime.now(timezone.utc)
        return f"{tenant_id}/{category}/{now.year}/{now.month:02d}/{filename}"

    async def put(self, tenant_id: str, category: str, filename: str,
                  data: bytes, content_type: str = "") -> StoredFile:
        """Store a file. Returns StoredFile with key and URL."""
        key = self._key(tenant_id, category, filename)
        if not content_type:
            content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

        sha = hashlib.sha256(data).hexdigest()

        if self.config.backend == "s3":
            return await self._put_s3(key, data, content_type, sha)
        elif self.config.backend == "gcs":
            return await self._put_gcs(key, data, content_type, sha)
        else:
            return self._put_local(key, data, content_type, sha)

    async def get(self, key: str) -> Optional[bytes]:
        """Retrieve file bytes by key."""
        if self.config.backend == "s3":
            return await self._get_s3(key)
        elif self.config.backend == "gcs":
            return await self._get_gcs(key)
        else:
            return self._get_local(key)

    async def get_url(self, key: str) -> str:
        """Get a download URL (pre-signed for cloud, path for local)."""
        if self.config.backend == "s3":
            return await self._url_s3(key)
        elif self.config.backend == "gcs":
            return await self._url_gcs(key)
        else:
            return f"/storage/{key}"

    async def delete(self, key: str) -> bool:
        """Delete a file."""
        if self.config.backend == "s3":
            return await self._delete_s3(key)
        elif self.config.backend == "gcs":
            return await self._delete_gcs(key)
        else:
            return self._delete_local(key)

    async def list_files(self, tenant_id: str, category: str = "",
                         prefix: str = "") -> list[str]:
        """List files for a tenant, optionally filtered by category."""
        search = f"{tenant_id}/{category}" if category else tenant_id
        if prefix:
            search = f"{search}/{prefix}"

        if self.config.backend == "s3":
            return await self._list_s3(search)
        elif self.config.backend == "gcs":
            return await self._list_gcs(search)
        else:
            return self._list_local(search)

    # ── LOCAL BACKEND ──

    def _local_path(self, key: str) -> Path:
        return Path(self.config.local_path) / key

    def _put_local(self, key: str, data: bytes, content_type: str, sha: str) -> StoredFile:
        path = self._local_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return StoredFile(
            key=key, url=f"/storage/{key}", size_bytes=len(data),
            content_type=content_type, sha256=sha, backend="local",
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    def _get_local(self, key: str) -> Optional[bytes]:
        path = self._local_path(key)
        return path.read_bytes() if path.exists() else None

    def _delete_local(self, key: str) -> bool:
        path = self._local_path(key)
        if path.exists():
            path.unlink()
            return True
        return False

    def _list_local(self, prefix: str) -> list[str]:
        base = Path(self.config.local_path) / prefix
        if not base.exists():
            return []
        return [str(p.relative_to(self.config.local_path)) for p in base.rglob("*") if p.is_file()]

    # ── S3 BACKEND ──

    async def _put_s3(self, key: str, data: bytes, content_type: str, sha: str) -> StoredFile:
        import boto3
        s3 = boto3.client("s3", region_name=self.config.s3_region)
        full_key = f"{self.config.s3_prefix}/{key}" if self.config.s3_prefix else key
        s3.put_object(
            Bucket=self.config.s3_bucket, Key=full_key,
            Body=data, ContentType=content_type,
            Metadata={"sha256": sha},
        )
        url = await self._url_s3(key)
        return StoredFile(
            key=key, url=url, size_bytes=len(data),
            content_type=content_type, sha256=sha, backend="s3",
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    async def _get_s3(self, key: str) -> Optional[bytes]:
        import boto3
        s3 = boto3.client("s3", region_name=self.config.s3_region)
        full_key = f"{self.config.s3_prefix}/{key}" if self.config.s3_prefix else key
        try:
            resp = s3.get_object(Bucket=self.config.s3_bucket, Key=full_key)
            return resp["Body"].read()
        except Exception:
            return None

    async def _url_s3(self, key: str) -> str:
        import boto3
        s3 = boto3.client("s3", region_name=self.config.s3_region)
        full_key = f"{self.config.s3_prefix}/{key}" if self.config.s3_prefix else key
        return s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.config.s3_bucket, "Key": full_key},
            ExpiresIn=self.config.presign_expiry,
        )

    async def _delete_s3(self, key: str) -> bool:
        import boto3
        s3 = boto3.client("s3", region_name=self.config.s3_region)
        full_key = f"{self.config.s3_prefix}/{key}" if self.config.s3_prefix else key
        s3.delete_object(Bucket=self.config.s3_bucket, Key=full_key)
        return True

    async def _list_s3(self, prefix: str) -> list[str]:
        import boto3
        s3 = boto3.client("s3", region_name=self.config.s3_region)
        full_prefix = f"{self.config.s3_prefix}/{prefix}" if self.config.s3_prefix else prefix
        resp = s3.list_objects_v2(Bucket=self.config.s3_bucket, Prefix=full_prefix, MaxKeys=1000)
        return [obj["Key"] for obj in resp.get("Contents", [])]

    # ── GCS BACKEND ──

    async def _put_gcs(self, key: str, data: bytes, content_type: str, sha: str) -> StoredFile:
        from google.cloud import storage as gcs
        client = gcs.Client()
        bucket = client.bucket(self.config.gcs_bucket)
        full_key = f"{self.config.gcs_prefix}/{key}" if self.config.gcs_prefix else key
        blob = bucket.blob(full_key)
        blob.upload_from_string(data, content_type=content_type)
        blob.metadata = {"sha256": sha}
        blob.patch()
        url = await self._url_gcs(key)
        return StoredFile(
            key=key, url=url, size_bytes=len(data),
            content_type=content_type, sha256=sha, backend="gcs",
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    async def _get_gcs(self, key: str) -> Optional[bytes]:
        from google.cloud import storage as gcs
        client = gcs.Client()
        bucket = client.bucket(self.config.gcs_bucket)
        full_key = f"{self.config.gcs_prefix}/{key}" if self.config.gcs_prefix else key
        blob = bucket.blob(full_key)
        try:
            return blob.download_as_bytes()
        except Exception:
            return None

    async def _url_gcs(self, key: str) -> str:
        from google.cloud import storage as gcs
        from datetime import timedelta
        client = gcs.Client()
        bucket = client.bucket(self.config.gcs_bucket)
        full_key = f"{self.config.gcs_prefix}/{key}" if self.config.gcs_prefix else key
        blob = bucket.blob(full_key)
        return blob.generate_signed_url(expiration=timedelta(seconds=self.config.presign_expiry))

    async def _delete_gcs(self, key: str) -> bool:
        from google.cloud import storage as gcs
        client = gcs.Client()
        bucket = client.bucket(self.config.gcs_bucket)
        full_key = f"{self.config.gcs_prefix}/{key}" if self.config.gcs_prefix else key
        bucket.blob(full_key).delete()
        return True

    async def _list_gcs(self, prefix: str) -> list[str]:
        from google.cloud import storage as gcs
        client = gcs.Client()
        bucket = client.bucket(self.config.gcs_bucket)
        full_prefix = f"{self.config.gcs_prefix}/{prefix}" if self.config.gcs_prefix else prefix
        return [blob.name for blob in bucket.list_blobs(prefix=full_prefix, max_results=1000)]


# ═══════════════════════════════════════════════════════════
# SINGLETON + CONVENIENCE
# ═══════════════════════════════════════════════════════════

_storage: Optional[ObjectStorage] = None


def get_storage() -> ObjectStorage:
    global _storage
    if _storage is None:
        _storage = ObjectStorage()
    return _storage


async def store_invoice_pdf(tenant_id: str, invoice_number: str, pdf_bytes: bytes) -> StoredFile:
    return await get_storage().put(tenant_id, FileCategory.INVOICES, f"{invoice_number}.pdf", pdf_bytes, "application/pdf")


async def store_ubl_xml(tenant_id: str, invoice_number: str, xml_bytes: bytes) -> StoredFile:
    return await get_storage().put(tenant_id, FileCategory.UBL_XML, f"{invoice_number}.xml", xml_bytes, "application/xml")


async def store_report(tenant_id: str, filename: str, data: bytes, content_type: str = "application/pdf") -> StoredFile:
    return await get_storage().put(tenant_id, FileCategory.REPORTS, filename, data, content_type)


async def store_ocr_source(tenant_id: str, filename: str, data: bytes) -> StoredFile:
    return await get_storage().put(tenant_id, FileCategory.OCR_SOURCE, filename, data)
