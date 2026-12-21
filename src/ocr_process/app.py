import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/jpg",
    "image/png",
}


def detected_content_type(contents: bytes) -> str | None:
    if contents.startswith(b"%PDF"):
        return "application/pdf"
    if contents.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if contents.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


def data_dir() -> Path:
    return Path(os.environ.get("OCR_PROCESS_DATA_DIR", "data")).resolve()


def connect() -> sqlite3.Connection:
    directory = data_dir()
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "files").mkdir(exist_ok=True)
    connection = sqlite3.connect(directory / "invoices.db")
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS invoices (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            content_type TEXT NOT NULL,
            size INTEGER NOT NULL,
            storage_path TEXT NOT NULL,
            status TEXT NOT NULL,
            uploaded_at TEXT NOT NULL
        )
        """
    )
    connection.commit()
    return connection


def invoice_payload(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "filename": row["filename"],
        "content_type": row["content_type"],
        "size": row["size"],
        "status": row["status"],
        "uploaded_at": row["uploaded_at"],
    }


STATIC_DIR = Path(__file__).parent / "static"


def create_app() -> FastAPI:
    app = FastAPI()
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/")
    def home_page():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/invoices/{invoice_id}")
    def invoice_page(invoice_id: str):
        return FileResponse(STATIC_DIR / "invoice.html")

    @app.post("/api/invoices")
    async def upload_invoice(file: UploadFile | None = File(None)):
        if file is None or not file.filename:
            return JSONResponse(
                status_code=400,
                content={"detail": "No file uploaded"},
            )

        contents = await file.read()
        content_type = detected_content_type(contents)
        if content_type is None:
            return JSONResponse(
                status_code=415,
                content={"detail": "Unsupported file type"},
            )

        invoice_id = str(uuid.uuid4())
        filename = file.filename or "invoice"
        uploaded_at = datetime.now(timezone.utc).isoformat()
        files_dir = data_dir() / "files"
        storage_path = files_dir / invoice_id
        try:
            files_dir.mkdir(parents=True, exist_ok=True)
            storage_path.write_bytes(contents)
            connection = connect()
            try:
                connection.execute(
                    """
                    INSERT INTO invoices (
                        id, filename, content_type, size, storage_path, status, uploaded_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        invoice_id,
                        filename,
                        content_type,
                        len(contents),
                        str(storage_path),
                        "received",
                        uploaded_at,
                    ),
                )
                connection.commit()
            finally:
                connection.close()
        except Exception:
            try:
                storage_path.unlink(missing_ok=True)
            except OSError:
                pass
            return JSONResponse(
                status_code=500,
                content={"detail": "Could not save invoice"},
            )

        return JSONResponse(
            status_code=201,
            content={
                "id": invoice_id,
                "filename": filename,
                "content_type": content_type,
                "size": len(contents),
                "status": "received",
                "uploaded_at": uploaded_at,
            },
        )

    @app.get("/api/invoices")
    def list_invoices():
        connection = connect()
        try:
            rows = connection.execute(
                """
                SELECT id, filename, content_type, size, status, uploaded_at
                FROM invoices
                ORDER BY uploaded_at DESC, id DESC
                """
            ).fetchall()
        finally:
            connection.close()
        return {"invoices": [invoice_payload(row) for row in rows]}

    @app.get("/api/invoices/{invoice_id}")
    def get_invoice(invoice_id: str):
        connection = connect()
        try:
            row = connection.execute(
                """
                SELECT id, filename, content_type, size, status, uploaded_at
                FROM invoices
                WHERE id = ?
                """,
                (invoice_id,),
            ).fetchone()
        finally:
            connection.close()
        if row is None:
            raise HTTPException(status_code=404, detail="Invoice not found")
        return invoice_payload(row)

    @app.get("/api/invoices/{invoice_id}/file")
    def get_invoice_file(invoice_id: str, download: bool = False):
        connection = connect()
        try:
            row = connection.execute(
                """
                SELECT filename, content_type, storage_path
                FROM invoices
                WHERE id = ?
                """,
                (invoice_id,),
            ).fetchone()
        finally:
            connection.close()
        if row is None:
            raise HTTPException(status_code=404, detail="Invoice not found")
        storage_path = Path(row["storage_path"])
        if not storage_path.is_file():
            raise HTTPException(status_code=404, detail="Invoice not found")
        encoded_name = quote(row["filename"])
        viewable = row["content_type"] in ALLOWED_CONTENT_TYPES
        disposition = "attachment" if download or not viewable else "inline"
        return Response(
            content=storage_path.read_bytes(),
            media_type=row["content_type"],
            headers={
                "X-Content-Type-Options": "nosniff",
                "Content-Disposition": f"{disposition}; filename*=UTF-8''{encoded_name}",
            },
        )

    return app


app = create_app()
