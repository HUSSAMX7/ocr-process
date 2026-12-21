from fastapi.testclient import TestClient

from ocr_process.app import create_app


PDF_BYTES = b"%PDF-1.4 test invoice\n"


def test_fetch_one_invoice_and_download_source_file(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    upload = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    )
    created = upload.json()

    fetched = client.get(f"/api/invoices/{created['id']}")

    assert fetched.status_code == 200
    invoice = fetched.json()
    assert invoice["id"] == created["id"]
    assert invoice["filename"] == "invoice.pdf"
    assert invoice["content_type"] == "application/pdf"
    assert invoice["size"] == len(PDF_BYTES)
    assert invoice["status"] == "received"
    assert invoice["uploaded_at"] == created["uploaded_at"]

    downloaded = client.get(f"/api/invoices/{created['id']}/file")

    assert downloaded.status_code == 200
    assert downloaded.content == PDF_BYTES
    assert downloaded.headers["content-type"].startswith("application/pdf")


def test_unknown_invoice_is_not_found(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    fetched = client.get("/api/invoices/missing-invoice")
    downloaded = client.get("/api/invoices/missing-invoice/file")

    assert fetched.status_code == 404
    assert downloaded.status_code == 404


def test_invoice_survives_restart_with_same_stored_data(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    first_client = TestClient(create_app())

    created = first_client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    ).json()

    restarted = TestClient(create_app())
    listed = restarted.get("/api/invoices").json()["invoices"]
    fetched = restarted.get(f"/api/invoices/{created['id']}")
    downloaded = restarted.get(f"/api/invoices/{created['id']}/file")

    assert [invoice["id"] for invoice in listed] == [created["id"]]
    assert fetched.status_code == 200
    assert fetched.json()["filename"] == "invoice.pdf"
    assert downloaded.status_code == 200
    assert downloaded.content == PDF_BYTES
    assert downloaded.headers["content-type"].startswith("application/pdf")
