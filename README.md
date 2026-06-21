# HDFC Bank Statement Analyzer

A full-stack web application that accepts HDFC Bank PDF statements, parses every transaction accurately, categorizes them using keyword/regex rules across 15+ categories, and generates a professional 3-sheet Excel report.

![Built with React + FastAPI](https://img.shields.io/badge/Stack-React%20%2B%20FastAPI-blue)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-green)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow)

---

## 🔗 Live URLs

| Component | URL |
|-----------|-----|
| **Frontend** | *[Frontend url](https://hdfc-k79m3eo3a-shabin2003s-projects.vercel.app/)* |
| **Backend API** | *[https://your-backend.onrender.com](https://hdfc-bsa-backend.onrender.com/)* |

> ⚠️ Replace with actual deployment URLs before submission.

---

## 🏗️ Architecture

```
┌─────────────────────┐         ┌─────────────────────────────────┐
│   React Frontend    │  POST   │        FastAPI Backend           │
│   (Vite + React)    │────────▶│                                 │
│                     │ /analyze│  ┌─────────────┐                │
│  • PDF Upload       │         │  │ PDF Parser  │ pdfplumber     │
│  • Drag & Drop      │         │  │ + OCR       │ + pytesseract  │
│  • Excel Download   │◀────────│  └──────┬──────┘                │
│                     │  .xlsx  │         ▼                       │
└─────────────────────┘         │  ┌─────────────┐                │
                                │  │ Categorizer │ 200+ keywords  │
                                │  │ Engine      │ 15+ categories │
                                │  └──────┬──────┘                │
                                │         ▼                       │
                                │  ┌─────────────┐                │
                                │  │ Excel Gen   │ openpyxl       │
                                │  │ (3 sheets)  │ styled output  │
                                │  └─────────────┘                │
                                └─────────────────────────────────┘
```

### Data Flow

1. User uploads an HDFC Bank PDF statement via the React frontend
2. Frontend sends the PDF to FastAPI backend (`POST /analyze`)
3. Backend pipeline:
   - **PDF Parser** extracts text using `pdfplumber`; falls back to OCR (`pytesseract`) for scanned PDFs
   - **Categorization Engine** classifies each transaction using keyword/regex matching across 15+ categories with 200+ patterns
   - **Excel Generator** produces a styled 3-sheet `.xlsx` report
4. Backend returns the Excel file; frontend triggers automatic download

---

## 📊 Excel Output — 3 Sheets

### Sheet 1: Account Details
- Account Holder Name, Account Number, Branch, IFSC
- Statement Period (From – To)
- Opening & Closing Balance
- Total Credits/Debits (count + amount)

### Sheet 2: Transaction Ledger
- All transactions in chronological order — **zero dropped**
- Columns: Date | Value Date | Description | Cheque/Ref No | Deposits (CR) | Withdrawals (DR) | Running Balance | Category
- Balance chain validated
- Professional styling with alternating row colors

### Sheet 3: Summary & Analytics
- Category-wise summary (debit, credit, count per category)
- Month-wise inflow/outflow breakdown
- Top 5 largest transactions
- Salary detection (recurring similar credits)
- EMI/Loan detection (recurring fixed debits)
- Categorization coverage percentage

---

## 📂 Project Structure

```
HDFC BSA/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── parser_hdfc.py          # PDF parser (pdfplumber + OCR)
│   ├── categorizer.py          # Keyword-based categorization engine
│   ├── excel_generator.py      # 3-sheet Excel generator (openpyxl)
│   ├── requirements.txt        # Python dependencies
│   └── Dockerfile              # Docker config with Tesseract OCR
├── frontend/
│   ├── src/
│   │   ├── App.jsx             # Main application component
│   │   ├── App.css             # Styling (dark mode, glassmorphism)
│   │   ├── index.css           # Global styles
│   │   ├── main.jsx            # React entry point
│   │   ├── api.js              # Backend API wrapper
│   │   └── components/
│   │       ├── FileUpload.jsx  # Drag & drop file upload
│   │       └── ResultPanel.jsx # Result/error/loading display
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
└── README.md
```

---

## 🚀 Setup Instructions

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** and npm
- **Tesseract OCR** (optional, for scanned PDF support)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run the dev server
npm run dev
```

The frontend will be available at `http://localhost:3000` (proxied to backend).

### OCR Setup (for scanned PDFs)

**Windows:**
1. Download Tesseract from https://github.com/UB-Mannheim/tesseract/wiki
2. Install and add to PATH

**macOS:**
```bash
brew install tesseract poppler
```

**Linux / Docker:**
```bash
apt-get install -y tesseract-ocr poppler-utils
```

---

## 🌐 Deployment

### Backend → Render

1. Create a new **Web Service** on [Render](https://render.com)
2. Connect your GitHub repository
3. Set:
   - **Root Directory:** `backend`
   - **Runtime:** Docker
   - **Port:** 8000
4. The `Dockerfile` includes Tesseract OCR and poppler

### Frontend → Vercel

1. Import project on [Vercel](https://vercel.com)
2. Set:
   - **Root Directory:** `frontend`
   - **Framework:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add environment variable:
   - `VITE_API_URL` = your Render backend URL

---

## 🏷️ Categories (15+ with 200+ keywords)

| Category | Example Keywords |
|----------|-----------------|
| Salary | SALARY, PAYROLL, STIPEND, WAGES, COMPENSATION |
| EMI / Loan | EMI, LOAN, NACH DR, ECS DR, BAJAJ FIN, TATA CAPITAL |
| Food & Dining | SWIGGY, ZOMATO, DOMINOS, MCDONALD, STARBUCKS |
| Travel | IRCTC, UBER, OLA, MAKEMYTRIP, PETROL, INDIGO |
| Shopping | AMAZON, FLIPKART, MYNTRA, AJIO, CROMA |
| Utilities | ELECTRICITY, BESCOM, TATA POWER, GAS, WATER BILL |
| Telecom | AIRTEL, JIO, VODAFONE, BSNL, BROADBAND |
| Entertainment | NETFLIX, HOTSTAR, SPOTIFY, BOOKMYSHOW, PVR |
| Healthcare | APOLLO, HOSPITAL, PHARMACY, PRACTO, 1MG |
| Education | SCHOOL FEE, UDEMY, COURSERA, BYJU, UNACADEMY |
| Investments | MUTUAL FUND, SIP, ZERODHA, GROWW, DEMAT |
| Insurance | LIC, HDFC LIFE, PREMIUM, POLICY, STAR HEALTH |
| Cash Withdrawal | ATM, CASH WDL, NFS ATM |
| UPI / Transfer | UPI, NEFT, IMPS, RTGS, PHONEPE, GPAY |
| Rent | RENT, HOUSE RENT, LANDLORD, TENANT, LEASE |
| Other | Fallback when no keyword matches |

---

## 📋 Assumptions

1. **PDF Format:** Targets standard HDFC Bank statement PDFs with the typical column layout (Date, Narration, Chq/Ref No, Value Dt, Withdrawal, Deposit, Closing Balance).
2. **Date Formats:** Handles DD/MM/YY, DD/MM/YYYY, and DD-MM-YYYY formats.
3. **Number Format:** Indian comma format (e.g., 1,23,456.78).
4. **Balance Chain:** Validates that each transaction's running balance equals previous balance ± transaction amount.
5. **Categorization Priority:** More specific categories (Salary, EMI) are checked before generic ones (UPI/Transfer).
6. **OCR Fallback:** If text extraction yields no content, the parser attempts OCR using Tesseract (must be installed separately).
7. **No Database:** Processing is stateless — each upload is processed independently with no persistent storage.
8. **Single Bank Support:** Only HDFC Bank statements are supported in this version.

---

## 🤖 AI Tools Disclosure

The following AI tools were used during development:

| Tool | Purpose |
|------|---------|
| **Google Gemini (Antigravity / Claude Opus)** | Architecture design, code generation for all backend and frontend components, implementation planning, and documentation |

All generated code was reviewed, tested, and adapted for the specific requirements of this assignment. The developer maintained oversight of all design decisions, testing, and deployment.

---

## 📜 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🧪 Testing

### Validation Checks Built Into the System:
- **Balance Chain Validation** — Parser verifies every transaction's running balance
- **Zero-Drop Guarantee** — Transaction count is logged and verified
- **Category Coverage** — Sheet 3 reports % of categorized vs uncategorized transactions
- **Error Handling** — Invalid PDFs, non-HDFC statements, and empty files return clear error messages

### Manual Testing:
1. Upload a real HDFC Bank statement PDF
2. Verify the downloaded Excel has 3 sheets
3. Check Sheet 2 for complete transactions with correct categories
4. Validate balance chain in Sheet 2
5. Review Sheet 3 analytics (month-wise, top 5, salary/EMI detection)
