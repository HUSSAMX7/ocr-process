import os
import stat

from fastapi.testclient import TestClient

from ocr_process.app import create_app


PDF_BYTES = b"%PDF-1.4 test invoice\n"
TEXT_BYTES = b"this is not an invoice file"


def test_unsupported_file_type_is_rejected_and_list_stays_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    kept = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    )
    assert kept.status_code == 201
    kept_id = kept.json()["id"]

    rejected = client.post(
        "/api/invoices",
        files={"file": ("notes.txt", TEXT_BYTES, "text/plain")},
    )

    assert rejected.status_code == 415
    listed = client.get("/api/invoices").json()["invoices"]
    assert [invoice["id"] for invoice in listed] == [kept_id]
    assert listed[0]["filename"] == "invoice.pdf"


def test_non_invoice_bytes_labeled_as_pdf_are_rejected(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    kept = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    )
    assert kept.status_code == 201
    kept_id = kept.json()["id"]

    rejected = client.post(
        "/api/invoices",
        files={"file": ("notes.pdf", TEXT_BYTES, "application/pdf")},
    )

    assert rejected.status_code == 415
    listed = client.get("/api/invoices").json()["invoices"]
    assert [invoice["id"] for invoice in listed] == [kept_id]


def test_pdf_bytes_are_accepted_even_with_generic_content_type(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    upload = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/octet-stream")},
    )

    assert upload.status_code == 201
    created = upload.json()
    assert created["content_type"] == "application/pdf"
    listed = client.get("/api/invoices").json()["invoices"]
    assert [invoice["id"] for invoice in listed] == [created["id"]]


def test_upload_with_no_file_is_rejected_and_list_stays_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    kept = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    )
    assert kept.status_code == 201
    kept_id = kept.json()["id"]

    rejected = client.post("/api/invoices")

    assert rejected.status_code == 400
    listed = client.get("/api/invoices").json()["invoices"]
    assert [invoice["id"] for invoice in listed] == [kept_id]


def test_failed_source_file_save_does_not_list_invoice(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    kept = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    )
    assert kept.status_code == 201
    kept_id = kept.json()["id"]

    files_dir = tmp_path / "files"
    for stored in files_dir.iterdir():
        stored.unlink()
    files_dir.rmdir()
    files_dir.write_text("blocked")

    failed = client.post(
        "/api/invoices",
        files={"file": ("second.pdf", PDF_BYTES, "application/pdf")},
    )

    files_dir.unlink()
    files_dir.mkdir()

    assert failed.status_code == 500
    listed = client.get("/api/invoices").json()["invoices"]
    assert [invoice["id"] for invoice in listed] == [kept_id]
    assert all(invoice["status"] == "received" for invoice in listed)


def test_failed_metadata_save_does_not_list_invoice(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    kept = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    )
    assert kept.status_code == 201
    kept_id = kept.json()["id"]

    database = tmp_path / "invoices.db"
    os.chmod(database, stat.S_IREAD)
    try:
        failed = client.post(
            "/api/invoices",
            files={"file": ("second.pdf", PDF_BYTES, "application/pdf")},
        )
    finally:
        os.chmod(database, stat.S_IWRITE | stat.S_IREAD)

    assert failed.status_code == 500
    listed = client.get("/api/invoices").json()["invoices"]
    assert [invoice["id"] for invoice in listed] == [kept_id]
    assert all(invoice["status"] == "received" for invoice in listed)
