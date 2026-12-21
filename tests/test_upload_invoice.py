from fastapi.testclient import TestClient

from ocr_process.app import create_app


PDF_BYTES = b"%PDF-1.4 test invoice\n"
JPEG_BYTES = b"\xff\xd8\xff\xe0jpeg-invoice"
PNG_BYTES = b"\x89PNG\r\n\x1a\npng-invoice"


def test_upload_pdf_appears_in_invoice_list(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    upload = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    )

    assert upload.status_code == 201
    created = upload.json()
    assert created["filename"] == "invoice.pdf"
    assert created["content_type"] == "application/pdf"
    assert created["size"] == len(PDF_BYTES)
    assert created["status"] == "received"
    assert created["id"]
    assert created["uploaded_at"]

    listed = client.get("/api/invoices")

    assert listed.status_code == 200
    invoices = listed.json()["invoices"]
    assert len(invoices) == 1
    assert invoices[0]["id"] == created["id"]
    assert invoices[0]["filename"] == "invoice.pdf"
    assert invoices[0]["status"] == "received"
    assert invoices[0]["uploaded_at"] == created["uploaded_at"]


def test_stored_source_file_matches_uploaded_bytes(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    upload = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    )
    invoice_id = upload.json()["id"]

    downloaded = client.get(f"/api/invoices/{invoice_id}/file?download=1")

    assert downloaded.status_code == 200
    assert downloaded.content == PDF_BYTES
    assert downloaded.headers["content-type"].startswith("application/pdf")
    assert downloaded.headers["x-content-type-options"] == "nosniff"
    assert "attachment" in downloaded.headers["content-disposition"]


def test_upload_jpeg_creates_received_invoice(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    upload = client.post(
        "/api/invoices",
        files={"file": ("invoice.jpg", JPEG_BYTES, "image/jpeg")},
    )

    assert upload.status_code == 201
    created = upload.json()
    assert created["filename"] == "invoice.jpg"
    assert created["content_type"] == "image/jpeg"
    assert created["status"] == "received"

    listed = client.get("/api/invoices").json()["invoices"]
    assert listed[0]["id"] == created["id"]


def test_upload_png_creates_received_invoice(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    upload = client.post(
        "/api/invoices",
        files={"file": ("invoice.png", PNG_BYTES, "image/png")},
    )

    assert upload.status_code == 201
    created = upload.json()
    assert created["filename"] == "invoice.png"
    assert created["content_type"] == "image/png"
    assert created["status"] == "received"

    listed = client.get("/api/invoices").json()["invoices"]
    assert listed[0]["id"] == created["id"]


def test_uploading_the_same_file_twice_creates_two_invoices(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    first = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    ).json()
    second = client.post(
        "/api/invoices",
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
    ).json()

    listed = client.get("/api/invoices").json()["invoices"]
    ids = [invoice["id"] for invoice in listed]
    assert first["id"] != second["id"]
    assert set(ids) == {first["id"], second["id"]}


def test_invoice_list_is_newest_first(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    first = client.post(
        "/api/invoices",
        files={"file": ("first.pdf", PDF_BYTES, "application/pdf")},
    ).json()
    second = client.post(
        "/api/invoices",
        files={"file": ("second.pdf", PDF_BYTES, "application/pdf")},
    ).json()

    listed = client.get("/api/invoices").json()["invoices"]
    assert [invoice["id"] for invoice in listed] == [second["id"], first["id"]]
    assert [invoice["filename"] for invoice in listed] == ["second.pdf", "first.pdf"]


