"""
HDFC Bank Statement PDF Parser.

Extracts account information and transactions from HDFC Bank statement PDFs.
Supports both digitally-generated PDFs (text extraction via pdfplumber) and
scanned PDFs (OCR fallback via pytesseract + pdf2image).
"""

import re
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import pdfplumber

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants / Patterns
# ---------------------------------------------------------------------------

# Date patterns that signal the start of a transaction row
DATE_PATTERN_SLASH = re.compile(
    r"^(\d{2}/\d{2}/\d{2,4})"                      # DD/MM/YY or DD/MM/YYYY
)
DATE_PATTERN_DASH = re.compile(
    r"^(\d{2}-\d{2}-\d{4})"                          # DD-MM-YYYY
)
DATE_PATTERN_ALPHA = re.compile(
    r"^(\d{2}\s+[A-Za-z]{3}\s+\d{4})"                # DD MMM YYYY
)

# Indian-format number  (1,23,456.78 or 23,456.78 or 456.78 or 0.50)
AMOUNT_PATTERN = re.compile(
    r"[\d,]+\.\d{2}"
)

# Account info patterns
RE_ACCOUNT_NAME = re.compile(
    r"(?:Account\s*Name|Customer\s*Name|Name)\s*[:]\s*(.+)",
    re.IGNORECASE,
)
RE_ACCOUNT_NUMBER = re.compile(
    r"(?:Account\s*No|A/?C\s*No|Account\s*Number)\s*[:.]\s*(\d[\d\s]*\d)",
    re.IGNORECASE,
)
RE_BRANCH = re.compile(
    r"(?:Branch|Branch\s*Name)\s*[:]\s*(.+)",
    re.IGNORECASE,
)
RE_IFSC = re.compile(
    r"(?:IFSC|IFSC\s*Code)\s*[:]\s*(HDFC\d{7})",
    re.IGNORECASE,
)
# "From DD/MM/YYYY to DD/MM/YYYY" or "DD/MM/YYYY To DD/MM/YYYY"
RE_PERIOD_SLASH = re.compile(
    r"(?:from|period)\s*[:]?\s*(\d{2}/\d{2}/\d{4})\s*(?:to|-)\s*(\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)
# "From DD MMM YYYY to DD MMM YYYY"
RE_PERIOD_ALPHA = re.compile(
    r"(?:from|period)\s*[:]?\s*(\d{2}\s+\w{3}\s+\d{4})\s*to\s*(\d{2}\s+\w{3}\s+\d{4})",
    re.IGNORECASE,
)
# "Statement from DD-MM-YYYY to DD-MM-YYYY"
RE_PERIOD_DASH = re.compile(
    r"(?:from|period)\s*[:]?\s*(\d{2}-\d{2}-\d{4})\s*(?:to|-)\s*(\d{2}-\d{2}-\d{4})",
    re.IGNORECASE,
)

# Header row markers for the transaction table
TABLE_HEADER_KEYWORDS = [
    "narration", "withdrawal", "deposit", "closing balance",
    "chq", "ref", "value dt", "value date",
]


class HDFCParser:
    """
    Parse an HDFC Bank statement PDF and extract structured data.

    Usage::

        parser = HDFCParser("statement.pdf")
        account_info, transactions = parser.parse()
    """

    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        logger.info("HDFCParser initialized for: %s", pdf_path)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def parse(self) -> Tuple[Dict, List[Dict]]:
        """
        Parse the PDF and return ``(account_info, transactions)``.
        """
        pages_text = self._extract_text_pages()
        full_text = "\n".join(pages_text)

        account_info = self._extract_account_info(full_text)

        # Try pdfplumber table extraction first, fall back to text parsing
        transactions = self._extract_transactions_table()
        if not transactions:
            logger.info("Table extraction yielded 0 transactions; falling back to text parsing.")
            transactions = self._extract_transactions_text(pages_text)

        # Fill opening/closing balance from transactions if not already set
        if transactions:
            if account_info.get("opening_balance") == 0.0:
                first = transactions[0]
                # Opening = closing_balance - deposit + withdrawal
                account_info["opening_balance"] = round(
                    first["balance"] - first["deposit"] + first["withdrawal"], 2
                )
            if account_info.get("closing_balance") == 0.0:
                account_info["closing_balance"] = transactions[-1]["balance"]

        self._validate_balance_chain(transactions)

        logger.info(
            "Parsed %d transactions from %s", len(transactions), self.pdf_path
        )
        return account_info, transactions

    # ------------------------------------------------------------------
    # Text extraction
    # ------------------------------------------------------------------

    def _extract_text_pages(self) -> List[str]:
        """Return a list of strings, one per PDF page."""
        pages: List[str] = []
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    if not text.strip():
                        logger.info("Page %d has no text; trying OCR.", i + 1)
                        text = self._ocr_page_from_pdf(i)
                    pages.append(text)
        except Exception as exc:
            logger.error("Failed to open PDF: %s", exc)
            raise RuntimeError(f"Could not read PDF: {exc}") from exc
        return pages

    def _ocr_page_from_pdf(self, page_index: int) -> str:
        """OCR a single page by converting the PDF page to an image first."""
        try:
            from pdf2image import convert_from_path
            import pytesseract

            images = convert_from_path(
                self.pdf_path,
                first_page=page_index + 1,
                last_page=page_index + 1,
                dpi=300,
            )
            if images:
                return self._ocr_page(images[0])
        except ImportError:
            logger.warning("pdf2image / pytesseract not installed; OCR skipped.")
        except Exception as exc:
            logger.warning("OCR failed for page %d: %s", page_index + 1, exc)
        return ""

    def _ocr_page(self, page_image) -> str:
        """Run Tesseract OCR on a PIL Image and return the text."""
        try:
            import pytesseract
            text = pytesseract.image_to_string(page_image, lang="eng")
            return text or ""
        except Exception as exc:
            logger.warning("Tesseract OCR error: %s", exc)
            return ""

    # ------------------------------------------------------------------
    # Account info extraction
    # ------------------------------------------------------------------

    def _extract_account_info(self, full_text: str) -> Dict:
        """Extract account-level metadata from the full text."""
        info: Dict = {
            "account_holder": "",
            "account_number": "",
            "bank_name": "HDFC Bank",
            "branch": "",
            "ifsc": "",
            "statement_period_from": "",
            "statement_period_to": "",
            "opening_balance": 0.0,
            "closing_balance": 0.0,
        }

        # Account holder
        m = RE_ACCOUNT_NAME.search(full_text)
        if m:
            info["account_holder"] = m.group(1).strip().title()

        # Account number
        m = RE_ACCOUNT_NUMBER.search(full_text)
        if m:
            info["account_number"] = m.group(1).replace(" ", "").strip()

        # Branch
        m = RE_BRANCH.search(full_text)
        if m:
            info["branch"] = m.group(1).strip().title()

        # IFSC
        m = RE_IFSC.search(full_text)
        if m:
            info["ifsc"] = m.group(1).strip().upper()

        # Statement period
        for period_re in (RE_PERIOD_SLASH, RE_PERIOD_ALPHA, RE_PERIOD_DASH):
            m = period_re.search(full_text)
            if m:
                info["statement_period_from"] = self._normalize_date_str(m.group(1).strip())
                info["statement_period_to"] = self._normalize_date_str(m.group(2).strip())
                break

        logger.info("Extracted account info: %s", {k: v for k, v in info.items() if v})
        return info

    # ------------------------------------------------------------------
    # Transaction extraction — pdfplumber tables
    # ------------------------------------------------------------------

    def _extract_transactions_table(self) -> List[Dict]:
        """
        Attempt to extract transactions using pdfplumber's table extraction.
        Returns an empty list if table extraction fails or finds nothing.
        """
        transactions: List[Dict] = []
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    tables = page.extract_tables() or []
                    for table in tables:
                        if not table:
                            continue
                        col_map = self._identify_columns(table)
                        if col_map is None:
                            continue
                        txns = self._parse_table_rows(table, col_map)
                        transactions.extend(txns)
        except Exception as exc:
            logger.warning("Table extraction error: %s", exc)
            return []

        # De-duplicate by checking for exact duplicates
        if transactions:
            transactions = self._deduplicate(transactions)
        return transactions

    def _identify_columns(self, table: list) -> Optional[Dict[str, int]]:
        """
        Look at the first few rows for header keywords and return a column
        index mapping, or None if the table doesn't look like a transaction table.
        """
        for row_idx, row in enumerate(table[:5]):
            if not row:
                continue
            header_text = " ".join((str(c) or "").lower() for c in row)
            matches = sum(1 for kw in TABLE_HEADER_KEYWORDS if kw in header_text)
            if matches >= 3:
                # Build column map
                col_map: Dict[str, int] = {"header_row": row_idx}
                for col_idx, cell in enumerate(row):
                    cell_lower = (str(cell) or "").lower().strip()
                    if "date" in cell_lower and "value" not in cell_lower and "date" not in col_map:
                        col_map["date"] = col_idx
                    elif "narration" in cell_lower or "description" in cell_lower or "particular" in cell_lower:
                        col_map["narration"] = col_idx
                    elif "chq" in cell_lower or "ref" in cell_lower:
                        col_map["cheque_ref"] = col_idx
                    elif "value" in cell_lower:
                        col_map["value_date"] = col_idx
                    elif "withdrawal" in cell_lower or "debit" in cell_lower:
                        col_map["withdrawal"] = col_idx
                    elif "deposit" in cell_lower or "credit" in cell_lower:
                        col_map["deposit"] = col_idx
                    elif "balance" in cell_lower or "closing" in cell_lower:
                        col_map["balance"] = col_idx
                return col_map
        return None

    def _parse_table_rows(self, table: list, col_map: Dict[str, int]) -> List[Dict]:
        """Parse data rows from a recognized transaction table."""
        transactions: List[Dict] = []
        header_row = col_map.get("header_row", 0)

        for row in table[header_row + 1:]:
            if not row or all(not c for c in row):
                continue

            # Get date — skip rows without a valid date
            date_idx = col_map.get("date", 0)
            raw_date = str(row[date_idx] or "").strip()
            if not self._is_date(raw_date):
                # Could be continuation — append narration to previous txn
                if transactions and col_map.get("narration") is not None:
                    extra = str(row[col_map["narration"]] or "").strip()
                    if extra:
                        transactions[-1]["description"] += " " + extra
                continue

            txn: Dict = {
                "date": self._normalize_date_str(raw_date),
                "value_date": "",
                "description": "",
                "cheque_ref": "",
                "withdrawal": 0.0,
                "deposit": 0.0,
                "balance": 0.0,
                "category": "",
            }

            if "value_date" in col_map:
                vd = str(row[col_map["value_date"]] or "").strip()
                txn["value_date"] = self._normalize_date_str(vd) if self._is_date(vd) else txn["date"]
            else:
                txn["value_date"] = txn["date"]

            if "narration" in col_map:
                txn["description"] = str(row[col_map["narration"]] or "").strip()

            if "cheque_ref" in col_map:
                txn["cheque_ref"] = str(row[col_map["cheque_ref"]] or "").strip()

            if "withdrawal" in col_map:
                txn["withdrawal"] = self._parse_amount(str(row[col_map["withdrawal"]] or ""))

            if "deposit" in col_map:
                txn["deposit"] = self._parse_amount(str(row[col_map["deposit"]] or ""))

            if "balance" in col_map:
                txn["balance"] = self._parse_amount(str(row[col_map["balance"]] or ""))

            transactions.append(txn)

        return transactions

    # ------------------------------------------------------------------
    # Transaction extraction — text-based fallback
    # ------------------------------------------------------------------

    def _extract_transactions_text(self, pages_text: List[str]) -> List[Dict]:
        """
        Regex-based line-by-line extraction when table extraction fails.
        """
        transactions: List[Dict] = []
        in_table = False

        for page_text in pages_text:
            lines = page_text.split("\n")
            for line in lines:
                stripped = line.strip()
                if not stripped:
                    continue

                # Detect table header
                lower = stripped.lower()
                header_matches = sum(1 for kw in TABLE_HEADER_KEYWORDS if kw in lower)
                if header_matches >= 3:
                    in_table = True
                    continue

                # Detect end-of-table markers
                if any(marker in lower for marker in [
                    "statement summary", "opening balance", "total",
                    "this is a computer generated", "page ", "continued",
                ]):
                    # These can appear mid-statement; keep in_table True but skip
                    continue

                if not in_table:
                    continue

                # Check if line starts with a date
                date_match = self._extract_leading_date(stripped)
                if date_match:
                    txn = self._parse_transaction_line(stripped, date_match)
                    if txn:
                        transactions.append(txn)
                else:
                    # Continuation of previous narration
                    if transactions:
                        # Only append if it looks like text (not just numbers)
                        if re.search(r"[A-Za-z]", stripped):
                            transactions[-1]["description"] += " " + stripped.split("  ")[0].strip()

        return transactions

    def _extract_leading_date(self, line: str) -> Optional[str]:
        """Return the date string if the line starts with a recognized date."""
        for pat in (DATE_PATTERN_SLASH, DATE_PATTERN_DASH, DATE_PATTERN_ALPHA):
            m = pat.match(line)
            if m:
                return m.group(1)
        return None

    def _parse_transaction_line(self, line: str, date_str: str) -> Optional[Dict]:
        """
        Parse a single transaction line into a dict.

        HDFC typical layout:
        DD/MM/YY  Narration text  REFNO  DD/MM/YY  1,234.56         1,23,456.78
        (date)    (narration)     (ref)  (val dt)  (withdrawal/deposit) (balance)
        """
        txn: Dict = {
            "date": self._normalize_date_str(date_str),
            "value_date": "",
            "description": "",
            "cheque_ref": "",
            "withdrawal": 0.0,
            "deposit": 0.0,
            "balance": 0.0,
            "category": "",
        }

        # Remove the leading date from the line
        rest = line[len(date_str):].strip()

        # Find all amounts in the rest of the line
        amounts = AMOUNT_PATTERN.findall(rest)

        # Find all dates in the rest (value date)
        value_dates = []
        for pat in (DATE_PATTERN_SLASH, DATE_PATTERN_DASH, DATE_PATTERN_ALPHA):
            for m in pat.finditer(rest):
                value_dates.append(m.group(1))

        if value_dates:
            txn["value_date"] = self._normalize_date_str(value_dates[0])
        else:
            txn["value_date"] = txn["date"]

        # Extract narration: text between the date and the first amount
        # Split rest by multiple spaces to isolate fields
        parts = re.split(r"\s{2,}", rest)

        # Narration is typically the first non-date, non-amount part
        narration_parts = []
        for part in parts:
            part = part.strip()
            if not part:
                continue
            # Skip if it's purely an amount
            if AMOUNT_PATTERN.fullmatch(part):
                continue
            # Skip if it's a date
            if self._is_date(part):
                continue
            narration_parts.append(part)
            # Stop collecting narration if we hit amounts area
            if AMOUNT_PATTERN.search(part):
                break

        if narration_parts:
            txn["description"] = narration_parts[0]
            # If there's a second text part, it might be the reference
            if len(narration_parts) > 1:
                txn["cheque_ref"] = narration_parts[1]

        # Parse amounts — HDFC typically shows up to 3 amounts:
        # withdrawal, deposit, balance (but only one of withdrawal/deposit is present)
        parsed_amounts = [self._parse_amount(a) for a in amounts]

        if len(parsed_amounts) == 1:
            # Only balance
            txn["balance"] = parsed_amounts[0]
        elif len(parsed_amounts) == 2:
            # One amount + balance — need context to determine debit vs credit
            txn["balance"] = parsed_amounts[-1]
            # Heuristic: if there's "CR" or "credit" in narration, it's deposit
            desc_upper = txn["description"].upper()
            if any(kw in desc_upper for kw in ["CR", "CREDIT", "SALARY", "DEPOSIT", "REFUND"]):
                txn["deposit"] = parsed_amounts[0]
            else:
                txn["withdrawal"] = parsed_amounts[0]
        elif len(parsed_amounts) >= 3:
            # withdrawal, deposit, balance — one of withdrawal/deposit is 0
            # HDFC format: withdrawal | deposit | balance
            txn["balance"] = parsed_amounts[-1]
            # Check which column has the amount
            if parsed_amounts[0] > 0 and parsed_amounts[1] == 0:
                txn["withdrawal"] = parsed_amounts[0]
            elif parsed_amounts[1] > 0 and parsed_amounts[0] == 0:
                txn["deposit"] = parsed_amounts[1]
            elif parsed_amounts[0] > 0:
                txn["withdrawal"] = parsed_amounts[-3] if len(parsed_amounts) >= 3 else parsed_amounts[0]
                txn["deposit"] = parsed_amounts[-2] if len(parsed_amounts) >= 3 else 0.0

        return txn

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _parse_amount(self, amount_str: str) -> float:
        """
        Parse an Indian-format amount string to float.
        Handles: ``1,23,456.78``, ``23,456.78``, ``456.78``, ``0.50``, empty.
        """
        if not amount_str:
            return 0.0
        cleaned = amount_str.strip().replace(",", "").replace(" ", "")
        # Remove any non-numeric chars except dot and minus
        cleaned = re.sub(r"[^\d.\-]", "", cleaned)
        if not cleaned or cleaned == ".":
            return 0.0
        try:
            return round(float(cleaned), 2)
        except ValueError:
            logger.warning("Could not parse amount: '%s'", amount_str)
            return 0.0

    def _is_date(self, text: str) -> bool:
        """Check whether *text* looks like a date."""
        text = text.strip()
        if not text:
            return False
        for pat in (DATE_PATTERN_SLASH, DATE_PATTERN_DASH, DATE_PATTERN_ALPHA):
            if pat.match(text):
                return True
        return False

    def _normalize_date_str(self, raw: str) -> str:
        """
        Normalize various date formats to DD/MM/YYYY.
        """
        raw = raw.strip()
        if not raw:
            return ""

        # DD/MM/YY → DD/MM/YYYY
        m = re.match(r"^(\d{2})/(\d{2})/(\d{2})$", raw)
        if m:
            d, mo, y = m.groups()
            year = int(y)
            year = year + 2000 if year < 100 else year
            return f"{d}/{mo}/{year:04d}"

        # DD/MM/YYYY — already correct
        m = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", raw)
        if m:
            return raw

        # DD-MM-YYYY → DD/MM/YYYY
        m = re.match(r"^(\d{2})-(\d{2})-(\d{4})$", raw)
        if m:
            return f"{m.group(1)}/{m.group(2)}/{m.group(3)}"

        # DD MMM YYYY → DD/MM/YYYY
        m = re.match(r"^(\d{2})\s+([A-Za-z]{3})\s+(\d{4})$", raw)
        if m:
            d, mon, y = m.groups()
            try:
                dt = datetime.strptime(f"{d} {mon} {y}", "%d %b %Y")
                return dt.strftime("%d/%m/%Y")
            except ValueError:
                pass

        return raw  # return as-is if unrecognized

    def _validate_balance_chain(self, transactions: List[Dict]) -> None:
        """
        Validate that each transaction's closing balance follows logically
        from the previous one.  Logs warnings on mismatches but does not
        raise exceptions.
        """
        if len(transactions) < 2:
            return

        mismatches = 0
        for i in range(1, len(transactions)):
            prev = transactions[i - 1]
            curr = transactions[i]
            expected = round(
                prev["balance"] + curr["deposit"] - curr["withdrawal"], 2
            )
            actual = curr["balance"]
            if actual != 0.0 and abs(expected - actual) > 0.01:
                mismatches += 1
                if mismatches <= 10:  # limit log noise
                    logger.warning(
                        "Balance mismatch at row %d (%s): expected %.2f, got %.2f  "
                        "(prev_bal=%.2f, dep=%.2f, wdl=%.2f)",
                        i + 1, curr.get("date", "?"),
                        expected, actual,
                        prev["balance"], curr["deposit"], curr["withdrawal"],
                    )
        if mismatches:
            logger.warning("Total balance mismatches: %d / %d", mismatches, len(transactions) - 1)
        else:
            logger.info("Balance chain validated successfully for %d transactions.", len(transactions))

    def _deduplicate(self, transactions: List[Dict]) -> List[Dict]:
        """Remove exact duplicate transactions (can happen with overlapping table extraction)."""
        seen = set()
        unique: List[Dict] = []
        for txn in transactions:
            key = (
                txn["date"],
                txn["description"],
                txn["withdrawal"],
                txn["deposit"],
                txn["balance"],
            )
            if key not in seen:
                seen.add(key)
                unique.append(txn)
        removed = len(transactions) - len(unique)
        if removed:
            logger.info("Removed %d duplicate transactions.", removed)
        return unique
