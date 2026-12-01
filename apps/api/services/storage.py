import io
import os
import tempfile
from typing import Optional
from minio import Minio
from minio.error import S3Error

from apps.api.core.config import get_settings

settings = get_settings()


class ObjectStorageService:
    """Quản lý lưu trữ lai trên MinIO / S3 cho văn bản siêu dài (>= 5.000 ký tự) và tệp âm thanh."""

    def __init__(self) -> None:
        self.bucket = settings.MINIO_BUCKET_NAME
        self._client: Optional[Minio] = None

    @property
    def client(self) -> Minio:
        if self._client is None:
            self._client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE,
            )
        return self._client

    def ensure_bucket(self) -> None:
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
        except S3Error:
            pass

    def _parse_uri(self, storage_uri: str) -> tuple[str, str]:
        if storage_uri.startswith("s3://"):
            without_scheme = storage_uri[5:]
            bucket, object_key = without_scheme.split("/", 1)
            return bucket, object_key
        return self.bucket, storage_uri

    def upload_text(self, object_key: str, text: str) -> str:
        self.ensure_bucket()
        raw_bytes = text.encode("utf-8")
        self.client.put_object(
            bucket_name=self.bucket,
            object_name=object_key,
            data=io.BytesIO(raw_bytes),
            length=len(raw_bytes),
            content_type="text/plain; charset=utf-8",
        )
        return f"s3://{self.bucket}/{object_key}"

    def download_text(self, storage_uri: str) -> str:
        bucket, object_key = self._parse_uri(storage_uri)
        response = self.client.get_object(bucket, object_key)
        try:
            return response.read().decode("utf-8")
        finally:
            response.close()
            response.release_conn()

    def upload_bytes(self, object_key: str, data: bytes, content_type: str) -> str:
        self.ensure_bucket()
        self.client.put_object(
            bucket_name=self.bucket,
            object_name=object_key,
            data=io.BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return f"s3://{self.bucket}/{object_key}"

    def download_to_temp_file(self, storage_uri: str) -> str:
        bucket, object_key = self._parse_uri(storage_uri)
        _, ext = os.path.splitext(object_key)
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext or ".audio")
        tmp_path = tmp.name
        tmp.close()
        self.client.fget_object(bucket, object_key, tmp_path)
        return tmp_path


storage_service = ObjectStorageService()