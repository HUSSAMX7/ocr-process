from fastapi.testclient import TestClient

from ocr_process.app import create_app


def test_home_page_is_arabic_with_upload_and_empty_state(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    page = response.text
    assert 'lang="ar"' in page
    assert 'dir="rtl"' in page
    assert "رفع فاتورة" in page
    assert "لا توجد فواتير مرفوعة" in page
    assert "تسجيل الدخول" not in page
    assert "موافقة" not in page
    assert "استخراج" not in page


def test_invoice_page_is_arabic_and_has_no_review_controls(tmp_path, monkeypatch):
    monkeypatch.setenv("OCR_PROCESS_DATA_DIR", str(tmp_path))
    client = TestClient(create_app())

    response = client.get("/invoices/example-invoice")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    page = response.text
    assert 'lang="ar"' in page
    assert 'dir="rtl"' in page
    assert "تنزيل الملف الأصلي" in page
    assert "لم يتم العثور على الفاتورة" in page
    assert "تسجيل الدخول" not in page
    assert "موافقة" not in page
    assert "استخراج" not in page
