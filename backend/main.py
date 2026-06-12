"""
HDFC Bank Statement Analyzer — FastAPI Backend.

Exposes a single POST endpoint ``/analyze`` that accepts an HDFC Bank
statement PDF, parses it, categorizes transactions, and returns a
professionally styled Excel report.
"""

import logging
import os
import tempfile
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from categorizer import TransactionCategorizer
from excel_generator import ExcelGenerator
from parser_hdfc import HDFCParser

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="HDFC Bank Statement Analyzer",
    description="Upload an HDFC Bank statement PDF and receive an Excel report with categorized transactions.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OUTPUT_DIR = tempfile.gettempdir()

# Singleton categorizer (rules don't change at runtime)
categorizer = TransactionCategorizer()

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/")
def root():
    """Health/welcome endpoint."""
    return {
        "status": "ok",
        "message": "HDFC Bank Statement Analyzer API",
        "version": "1.0.0",
    }


@app.get("/health")
def health():
    """Lightweight health check."""
    return {"status": "healthy"}


@app.post("/analyze")
async def analyze_statement(file: UploadFile = File(...)):
    """
    Accept an HDFC Bank statement PDF, parse, categorize, and return an
    Excel report as a downloadable file.
    """
    # ── 1. Validate ───────────────────────────────────────────────────
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided.")

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are accepted. Please upload an HDFC Bank statement PDF.",
        )

    content_type = file.content_type or ""
    if content_type and "pdf" not in content_type.lower():
        logger.warning("Unexpected content-type: %s (filename=%s)", content_type, file.filename)

    # ── 2. Save upload to temp file ───────────────────────────────────
    request_id = uuid.uuid4().hex[:12]
    pdf_temp_path = os.path.join(OUTPUT_DIR, f"upload_{request_id}.pdf")
    excel_temp_path = os.path.join(OUTPUT_DIR, f"report_{request_id}.xlsx")

    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        with open(pdf_temp_path, "wb") as f:
            f.write(contents)
        logger.info("[%s] Saved upload (%d bytes) → %s", request_id, len(contents), pdf_temp_path)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("[%s] Failed to save upload: %s", request_id, exc)
        raise HTTPException(status_code=500, detail="Failed to save uploaded file.") from exc

    # ── 3. Parse ──────────────────────────────────────────────────────
    try:
        parser = HDFCParser(pdf_temp_path)
        account_info, transactions = parser.parse()
        logger.info("[%s] Parsed %d transactions.", request_id, len(transactions))
    except RuntimeError as exc:
        _cleanup(pdf_temp_path)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        _cleanup(pdf_temp_path)
        logger.exception("[%s] Parser error", request_id)
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while parsing the PDF: {exc}",
        ) from exc

    if not transactions:
        _cleanup(pdf_temp_path)
        raise HTTPException(
            status_code=422,
            detail="No transactions found in the uploaded PDF. Please ensure it is a valid HDFC Bank statement.",
        )

    # ── 4. Categorize ────────────────────────────────────────────────
    try:
        categorizer.categorize_all(transactions)
    except Exception as exc:
        logger.exception("[%s] Categorizer error", request_id)
        # Non-fatal — proceed with uncategorized data
        for txn in transactions:
            txn.setdefault("category", "Other")

    # ── 5. Generate Excel ────────────────────────────────────────────
    try:
        gen = ExcelGenerator(account_info, transactions, excel_temp_path)
        gen.generate()
        logger.info("[%s] Excel report generated → %s", request_id, excel_temp_path)
    except Exception as exc:
        _cleanup(pdf_temp_path, excel_temp_path)
        logger.exception("[%s] Excel generation error", request_id)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate Excel report: {exc}",
        ) from exc

    # ── 6. Respond ───────────────────────────────────────────────────
    # Clean up PDF; Excel is cleaned up after the response is sent
    _cleanup(pdf_temp_path)

    safe_name = Path(file.filename).stem if file.filename else "statement"
    download_name = f"{safe_name}_analysis.xlsx"

    return FileResponse(
        path=excel_temp_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=download_name,
        background=None,  # keep file until response completes
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cleanup(*paths: str):
    """Silently remove temporary files."""
    for p in paths:
        try:
            if p and os.path.exists(p):
                os.remove(p)
                logger.debug("Cleaned up temp file: %s", p)
        except OSError:
            pass
