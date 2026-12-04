from unittest.mock import MagicMock

from app.services import storage
from app.services.storage import LocalStorageProvider, S3StorageProvider, get_storage_provider


def _s3_provider(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(storage.boto3, "client", lambda *a, **k: client)
    return S3StorageProvider(), client


def test_s3_upload_uses_sanitised_key_and_content_type(monkeypatch):
    provider, client = _s3_provider(monkeypatch)
    key = provider.upload_file(b"data", "folder/report.pdf", "application/pdf")
    assert key == "report.pdf"
    client.put_object.assert_called_once_with(
        Bucket=provider.bucket, Key="report.pdf", Body=b"data", ContentType="application/pdf"
    )


def test_s3_init_ignores_bucket_creation_errors(monkeypatch):
    client = MagicMock()
    client.create_bucket.side_effect = RuntimeError("offline")
    monkeypatch.setattr(storage.boto3, "client", lambda *a, **k: client)
    assert S3StorageProvider().bucket


def test_s3_delete_returns_false_on_error(monkeypatch):
    provider, client = _s3_provider(monkeypatch)
    assert provider.delete_file("a.txt") is True
    client.delete_object.side_effect = RuntimeError("denied")
    assert provider.delete_file("a.txt") is False


def test_get_storage_provider_selects_by_setting(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(storage.settings, "STORAGE_PROVIDER", "local")
    assert isinstance(get_storage_provider(), LocalStorageProvider)
    monkeypatch.setattr(storage.boto3, "client", lambda *a, **k: MagicMock())
    monkeypatch.setattr(storage.settings, "STORAGE_PROVIDER", "s3")
    assert isinstance(get_storage_provider(), S3StorageProvider)
