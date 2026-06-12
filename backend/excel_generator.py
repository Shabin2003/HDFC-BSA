"""
Excel Report Generator for HDFC Bank Statement Analyzer.

Produces a professionally styled 3-sheet Excel workbook:
  1. Account Details   – key-value summary
  2. Transaction Ledger – full chronological table
  3. Summary & Analytics – category breakdowns, monthly flows,
     top transactions, salary/EMI detection, coverage stats
"""

import logging
from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from openpyxl import Workbook
from openpyxl.styles import (
    Alignment,
    Border,
    Font,
    NamedStyle,
    PatternFill,
    Side,
    numbers,
)
from openpyxl.utils import get_column_letter

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Style constants
# ---------------------------------------------------------------------------
INR_FORMAT = '₹ #,##,##0.00'
PERCENT_FORMAT = '0.0%'

COLOR_HEADER_BG = "1F4E79"       # dark blue
COLOR_HEADER_FG = "FFFFFF"       # white
COLOR_ALT_ROW   = "F2F7FB"       # light blue-grey
COLOR_SECTION_BG = "2E75B6"      # medium blue
COLOR_LABEL_BG  = "D6E4F0"       # soft blue
COLOR_ACCENT    = "E2EFDA"       # light green

THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)

HEADER_FONT = Font(name="Calibri", bold=True, color=COLOR_HEADER_FG, size=11)
LABEL_FONT = Font(name="Calibri", bold=True, size=11)
VALUE_FONT = Font(name="Calibri", size=11)
TITLE_FONT = Font(name="Calibri", bold=True, size=14, color=COLOR_HEADER_BG)
SECTION_FONT = Font(name="Calibri", bold=True, size=12, color=COLOR_HEADER_FG)

HEADER_FILL = PatternFill(start_color=COLOR_HEADER_BG, end_color=COLOR_HEADER_BG, fill_type="solid")
ALT_FILL    = PatternFill(start_color=COLOR_ALT_ROW, end_color=COLOR_ALT_ROW, fill_type="solid")
LABEL_FILL  = PatternFill(start_color=COLOR_LABEL_BG, end_color=COLOR_LABEL_BG, fill_type="solid")
SECTION_FILL = PatternFill(start_color=COLOR_SECTION_BG, end_color=COLOR_SECTION_BG, fill_type="solid")
ACCENT_FILL  = PatternFill(start_color=COLOR_ACCENT, end_color=COLOR_ACCENT, fill_type="solid")


class ExcelGenerator:
    """
    Generate a polished 3-sheet Excel report from parsed HDFC statement data.
    """

    def __init__(
        self,
        account_info: Dict,
        transactions: List[Dict],
        output_path: str,
    ):
        self.account_info = account_info
        self.transactions = transactions
        self.output_path = output_path
        self.wb = Workbook()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self) -> str:
        """Build all sheets and save to *output_path*. Returns the path."""
        self._create_account_details_sheet()
        self._create_transaction_ledger_sheet()
        self._create_summary_sheet()

        # Remove default empty sheet created by Workbook()
        if "Sheet" in self.wb.sheetnames:
            del self.wb["Sheet"]

        self.wb.save(self.output_path)
        logger.info("Excel report saved to %s", self.output_path)
        return self.output_path

    # ==================================================================
    # SHEET 1 — Account Details
    # ==================================================================

    def _create_account_details_sheet(self):
        ws = self.wb.create_sheet("Account Details", 0)

        # Title row
        ws.merge_cells("A1:B1")
        title_cell = ws["A1"]
        title_cell.value = "HDFC Bank Statement — Account Summary"
        title_cell.font = TITLE_FONT
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30

        # Compute credit/debit totals
        total_credits = sum(t["deposit"] for t in self.transactions if t["deposit"] > 0)
        total_debits = sum(t["withdrawal"] for t in self.transactions if t["withdrawal"] > 0)
        credit_count = sum(1 for t in self.transactions if t["deposit"] > 0)
        debit_count = sum(1 for t in self.transactions if t["withdrawal"] > 0)

        rows = [
            ("Account Holder Name", self.account_info.get("account_holder", "")),
            ("Account Number", self.account_info.get("account_number", "")),
            ("Bank Name", self.account_info.get("bank_name", "HDFC Bank")),
            ("Branch", self.account_info.get("branch", "")),
            ("IFSC Code", self.account_info.get("ifsc", "")),
            ("Statement Period",
             f"{self.account_info.get('statement_period_from', '')} to "
             f"{self.account_info.get('statement_period_to', '')}"),
            ("Opening Balance", self.account_info.get("opening_balance", 0.0)),
            ("Closing Balance", self.account_info.get("closing_balance", 0.0)),
            ("Total Credits", f"{credit_count} transactions — ₹ {total_credits:,.2f}"),
            ("Total Debits", f"{debit_count} transactions — ₹ {total_debits:,.2f}"),
        ]

        for idx, (label, value) in enumerate(rows, start=3):
            row = idx
            ws.cell(row=row, column=1, value=label).font = LABEL_FONT
            ws.cell(row=row, column=1).fill = LABEL_FILL
            ws.cell(row=row, column=1).border = THIN_BORDER
            ws.cell(row=row, column=1).alignment = Alignment(horizontal="left")

            val_cell = ws.cell(row=row, column=2, value=value)
            val_cell.font = VALUE_FONT
            val_cell.border = THIN_BORDER
            val_cell.alignment = Alignment(horizontal="right" if isinstance(value, (int, float)) else "left")
            if isinstance(value, float):
                val_cell.number_format = INR_FORMAT

        ws.column_dimensions["A"].width = 28
        ws.column_dimensions["B"].width = 50

    # ==================================================================
    # SHEET 2 — Transaction Ledger
    # ==================================================================

    def _create_transaction_ledger_sheet(self):
        ws = self.wb.create_sheet("Transaction Ledger", 1)

        headers = [
            "Date", "Value Date", "Description", "Cheque/Ref No",
            "Deposits (CR)", "Withdrawals (DR)", "Running Balance", "Category",
        ]

        # Header row
        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.row_dimensions[1].height = 24

        # Data rows
        for row_idx, txn in enumerate(self.transactions, start=2):
            values = [
                txn.get("date", ""),
                txn.get("value_date", ""),
                txn.get("description", ""),
                txn.get("cheque_ref", ""),
                txn.get("deposit", 0.0),
                txn.get("withdrawal", 0.0),
                txn.get("balance", 0.0),
                txn.get("category", ""),
            ]
            for col_idx, val in enumerate(values, start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=val)
                cell.font = VALUE_FONT
                cell.border = THIN_BORDER
                if col_idx in (5, 6, 7):  # amount columns
                    cell.number_format = INR_FORMAT
                    cell.alignment = Alignment(horizontal="right")
                elif col_idx in (1, 2):  # date columns
                    cell.alignment = Alignment(horizontal="center")
                else:
                    cell.alignment = Alignment(horizontal="left", wrap_text=True)

            # Alternating row colour
            if row_idx % 2 == 0:
                for col_idx in range(1, len(headers) + 1):
                    ws.cell(row=row_idx, column=col_idx).fill = ALT_FILL

        # Freeze header row
        ws.freeze_panes = "A2"

        # Auto-fit column widths
        col_widths = [12, 12, 50, 18, 18, 18, 18, 18]
        for i, w in enumerate(col_widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w

    # ==================================================================
    # SHEET 3 — Summary & Analytics
    # ==================================================================

    def _create_summary_sheet(self):
        ws = self.wb.create_sheet("Summary & Analytics", 2)
        row = 1

        # ── A. Category-Wise Summary ──────────────────────────────────
        row = self._write_section_header(ws, row, "A. Category-Wise Summary")
        row = self._write_category_summary(ws, row)
        row += 1

        # ── B. Month-Wise Breakdown ───────────────────────────────────
        row = self._write_section_header(ws, row, "B. Month-Wise Breakdown")
        row = self._write_monthly_breakdown(ws, row)
        row += 1

        # ── C. Top 5 Largest Transactions ─────────────────────────────
        row = self._write_section_header(ws, row, "C. Top 5 Largest Transactions")
        row = self._write_top_transactions(ws, row)
        row += 1

        # ── D. Salary Detection ───────────────────────────────────────
        row = self._write_section_header(ws, row, "D. Salary Detection")
        row = self._write_salary_detection(ws, row)
        row += 1

        # ── E. EMI / Loan Detection ──────────────────────────────────
        row = self._write_section_header(ws, row, "E. EMI / Loan Detection")
        row = self._write_emi_detection(ws, row)
        row += 1

        # ── F. Categorization Coverage ────────────────────────────────
        row = self._write_section_header(ws, row, "F. Categorization Coverage")
        row = self._write_coverage(ws, row)

        # Column widths
        ws.column_dimensions["A"].width = 30
        ws.column_dimensions["B"].width = 22
        ws.column_dimensions["C"].width = 22
        ws.column_dimensions["D"].width = 22
        ws.column_dimensions["E"].width = 22

    # ------------------------------------------------------------------
    # Summary helpers
    # ------------------------------------------------------------------

    def _write_section_header(self, ws, row: int, title: str) -> int:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
        cell = ws.cell(row=row, column=1, value=title)
        cell.font = SECTION_FONT
        cell.fill = SECTION_FILL
        cell.border = THIN_BORDER
        cell.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[row].height = 26
        return row + 1

    def _write_table_header(self, ws, row: int, headers: List[str]) -> int:
        for col_idx, h in enumerate(headers, start=1):
            cell = ws.cell(row=row, column=col_idx, value=h)
            cell.font = LABEL_FONT
            cell.fill = LABEL_FILL
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="center")
        return row + 1

    # ── A ─────────────────────────────────────────────────────────────

    def _write_category_summary(self, ws, row: int) -> int:
        headers = ["Category", "Total Debit", "Total Credit", "Txn Count"]
        row = self._write_table_header(ws, row, headers)

        cat_stats: Dict[str, Dict] = defaultdict(lambda: {"debit": 0.0, "credit": 0.0, "count": 0})
        for txn in self.transactions:
            cat = txn.get("category", "Other")
            cat_stats[cat]["debit"] += txn.get("withdrawal", 0.0)
            cat_stats[cat]["credit"] += txn.get("deposit", 0.0)
            cat_stats[cat]["count"] += 1

        sorted_cats = sorted(cat_stats.items(), key=lambda x: x[1]["count"], reverse=True)

        for i, (cat, stats) in enumerate(sorted_cats):
            ws.cell(row=row, column=1, value=cat).font = VALUE_FONT
            ws.cell(row=row, column=2, value=stats["debit"]).number_format = INR_FORMAT
            ws.cell(row=row, column=3, value=stats["credit"]).number_format = INR_FORMAT
            ws.cell(row=row, column=4, value=stats["count"])
            for c in range(1, 5):
                ws.cell(row=row, column=c).border = THIN_BORDER
                ws.cell(row=row, column=c).font = VALUE_FONT
                if c in (2, 3, 4):
                    ws.cell(row=row, column=c).alignment = Alignment(horizontal="right")
            if i % 2 == 0:
                for c in range(1, 5):
                    ws.cell(row=row, column=c).fill = ALT_FILL
            row += 1
        return row

    # ── B ─────────────────────────────────────────────────────────────

    def _write_monthly_breakdown(self, ws, row: int) -> int:
        headers = ["Month", "Total Inflow", "Total Outflow", "Net Flow"]
        row = self._write_table_header(ws, row, headers)

        monthly: Dict[str, Dict] = defaultdict(lambda: {"inflow": 0.0, "outflow": 0.0})
        for txn in self.transactions:
            month_key = self._extract_month_key(txn.get("date", ""))
            if month_key:
                monthly[month_key]["inflow"] += txn.get("deposit", 0.0)
                monthly[month_key]["outflow"] += txn.get("withdrawal", 0.0)

        for i, (month, data) in enumerate(sorted(monthly.items())):
            net = data["inflow"] - data["outflow"]
            ws.cell(row=row, column=1, value=month).font = VALUE_FONT
            ws.cell(row=row, column=2, value=data["inflow"]).number_format = INR_FORMAT
            ws.cell(row=row, column=3, value=data["outflow"]).number_format = INR_FORMAT
            ws.cell(row=row, column=4, value=net).number_format = INR_FORMAT
            for c in range(1, 5):
                ws.cell(row=row, column=c).border = THIN_BORDER
                ws.cell(row=row, column=c).font = VALUE_FONT
                if c >= 2:
                    ws.cell(row=row, column=c).alignment = Alignment(horizontal="right")
            if i % 2 == 0:
                for c in range(1, 5):
                    ws.cell(row=row, column=c).fill = ALT_FILL
            row += 1
        return row

    # ── C ─────────────────────────────────────────────────────────────

    def _write_top_transactions(self, ws, row: int) -> int:
        headers = ["Date", "Description", "Amount", "Type"]
        row = self._write_table_header(ws, row, headers)

        all_txns = []
        for txn in self.transactions:
            amount = max(txn.get("withdrawal", 0.0), txn.get("deposit", 0.0))
            txn_type = "CR" if txn.get("deposit", 0.0) > txn.get("withdrawal", 0.0) else "DR"
            all_txns.append((amount, txn, txn_type))

        top5 = sorted(all_txns, key=lambda x: x[0], reverse=True)[:5]

        for i, (amount, txn, txn_type) in enumerate(top5):
            ws.cell(row=row, column=1, value=txn.get("date", "")).font = VALUE_FONT
            ws.cell(row=row, column=2, value=txn.get("description", "")).font = VALUE_FONT
            ws.cell(row=row, column=3, value=amount).number_format = INR_FORMAT
            ws.cell(row=row, column=4, value=txn_type).font = VALUE_FONT
            for c in range(1, 5):
                ws.cell(row=row, column=c).border = THIN_BORDER
                if c == 3:
                    ws.cell(row=row, column=c).alignment = Alignment(horizontal="right")
            if i % 2 == 0:
                for c in range(1, 5):
                    ws.cell(row=row, column=c).fill = ALT_FILL
            row += 1
        return row

    # ── D ─────────────────────────────────────────────────────────────

    def _write_salary_detection(self, ws, row: int) -> int:
        """
        Detect recurring credits of similar amounts (within 10 % variance)
        appearing monthly and report them as probable salary.
        """
        # Group credits by month
        monthly_credits: Dict[str, List[Dict]] = defaultdict(list)
        for txn in self.transactions:
            if txn.get("deposit", 0.0) > 0:
                mk = self._extract_month_key(txn.get("date", ""))
                if mk:
                    monthly_credits[mk].append(txn)

        # Find recurring amounts across months
        salary_candidates = self._find_recurring_amounts(monthly_credits, variance=0.10)

        if salary_candidates:
            for sc in salary_candidates:
                ws.cell(row=row, column=1, value="Detected Salary Amount").font = LABEL_FONT
                ws.cell(row=row, column=2, value=sc["amount"]).number_format = INR_FORMAT
                ws.cell(row=row, column=1).fill = ACCENT_FILL
                ws.cell(row=row, column=1).border = THIN_BORDER
                ws.cell(row=row, column=2).border = THIN_BORDER
                row += 1

                ws.cell(row=row, column=1, value="Frequency").font = LABEL_FONT
                ws.cell(row=row, column=2, value=f"{sc['count']} months").font = VALUE_FONT
                ws.cell(row=row, column=1).border = THIN_BORDER
                ws.cell(row=row, column=2).border = THIN_BORDER
                row += 1

                ws.cell(row=row, column=1, value="Months Detected").font = LABEL_FONT
                ws.cell(row=row, column=2, value=", ".join(sc["months"])).font = VALUE_FONT
                ws.cell(row=row, column=1).border = THIN_BORDER
                ws.cell(row=row, column=2).border = THIN_BORDER
                row += 1
        else:
            ws.cell(row=row, column=1, value="No recurring salary pattern detected.").font = VALUE_FONT
            ws.cell(row=row, column=1).border = THIN_BORDER
            row += 1

        return row

    # ── E ─────────────────────────────────────────────────────────────

    def _write_emi_detection(self, ws, row: int) -> int:
        """
        Detect recurring fixed debits (exact same amount) appearing monthly.
        """
        monthly_debits: Dict[str, List[Dict]] = defaultdict(list)
        for txn in self.transactions:
            if txn.get("withdrawal", 0.0) > 0:
                mk = self._extract_month_key(txn.get("date", ""))
                if mk:
                    monthly_debits[mk].append(txn)

        emi_candidates = self._find_recurring_amounts(monthly_debits, variance=0.001)  # near-exact

        if emi_candidates:
            headers = ["Amount", "Frequency", "Likely Payee"]
            row = self._write_table_header(ws, row, headers)
            for i, ec in enumerate(emi_candidates):
                ws.cell(row=row, column=1, value=ec["amount"]).number_format = INR_FORMAT
                ws.cell(row=row, column=2, value=f"{ec['count']} months").font = VALUE_FONT
                ws.cell(row=row, column=3, value=ec.get("payee", "")).font = VALUE_FONT
                for c in range(1, 4):
                    ws.cell(row=row, column=c).border = THIN_BORDER
                if i % 2 == 0:
                    for c in range(1, 4):
                        ws.cell(row=row, column=c).fill = ALT_FILL
                row += 1
        else:
            ws.cell(row=row, column=1, value="No recurring EMI/loan pattern detected.").font = VALUE_FONT
            ws.cell(row=row, column=1).border = THIN_BORDER
            row += 1

        return row

    # ── F ─────────────────────────────────────────────────────────────

    def _write_coverage(self, ws, row: int) -> int:
        total = len(self.transactions)
        categorized = sum(1 for t in self.transactions if t.get("category", "Other") != "Other")
        uncategorized = total - categorized
        pct = categorized / total if total else 0

        data = [
            ("Total Transactions", total),
            ("Categorized", categorized),
            ("Uncategorized (Other)", uncategorized),
            ("Coverage %", pct),
        ]
        for label, value in data:
            ws.cell(row=row, column=1, value=label).font = LABEL_FONT
            ws.cell(row=row, column=1).fill = ACCENT_FILL
            ws.cell(row=row, column=1).border = THIN_BORDER
            val_cell = ws.cell(row=row, column=2, value=value)
            val_cell.font = VALUE_FONT
            val_cell.border = THIN_BORDER
            if isinstance(value, float):
                val_cell.number_format = PERCENT_FORMAT
            row += 1

        return row

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _extract_month_key(self, date_str: str) -> Optional[str]:
        """Parse DD/MM/YYYY → 'YYYY-MM' key for monthly grouping."""
        if not date_str:
            return None
        try:
            parts = date_str.split("/")
            if len(parts) == 3:
                return f"{parts[2]}-{parts[1]}"
        except Exception:
            pass
        return None

    def _find_recurring_amounts(
        self,
        monthly_txns: Dict[str, List[Dict]],
        variance: float = 0.10,
    ) -> List[Dict]:
        """
        Among transactions grouped by month, find amounts that recur across
        multiple months within *variance* tolerance.

        Returns a list of dicts with keys: amount, count, months, payee.
        """
        # Flatten to (month, amount, description) tuples
        entries: List[Tuple[str, float, str]] = []
        for month, txns in monthly_txns.items():
            for txn in txns:
                amt = max(txn.get("withdrawal", 0.0), txn.get("deposit", 0.0))
                if amt > 0:
                    entries.append((month, amt, txn.get("description", "")))

        if not entries:
            return []

        # Group by approximate amount
        clusters: List[Dict] = []
        used = set()
        for i, (m1, a1, d1) in enumerate(entries):
            if i in used:
                continue
            cluster_months = {m1}
            cluster_descs = [d1]
            cluster_amounts = [a1]
            for j, (m2, a2, d2) in enumerate(entries):
                if j in used or j == i:
                    continue
                if m2 in cluster_months:
                    continue  # only one per month
                if a1 > 0 and abs(a2 - a1) / a1 <= variance:
                    cluster_months.add(m2)
                    cluster_descs.append(d2)
                    cluster_amounts.append(a2)
                    used.add(j)
            used.add(i)
            if len(cluster_months) >= 2:  # at least 2 months to be "recurring"
                avg_amount = round(sum(cluster_amounts) / len(cluster_amounts), 2)
                clusters.append({
                    "amount": avg_amount,
                    "count": len(cluster_months),
                    "months": sorted(cluster_months),
                    "payee": cluster_descs[0] if cluster_descs else "",
                })

        # Sort by count descending
        clusters.sort(key=lambda x: x["count"], reverse=True)
        return clusters
