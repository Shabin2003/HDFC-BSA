"""
Transaction Categorizer for HDFC Bank Statement Analyzer.

Provides keyword-based categorization of bank transactions into predefined
categories. Uses ordered rules where more specific categories are checked
first (first match wins).
"""

import re
import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Category rules — ORDER MATTERS (first match wins).
# More specific categories appear before broader/generic ones.
# Total keywords: 250+
# ---------------------------------------------------------------------------
CATEGORY_RULES: List[tuple] = [
    # ── Salary & Income ───────────────────────────────────────────────
    ("Salary", [
        "SALARY", "SAL CR", "PAYROLL", "STIPEND", "WAGES",
        r"NEFT CR.*SALARY", "COMPENSATION", "PAY CREDIT", "MONTHLY PAY",
        "SAL CREDIT", "SALARY CREDIT", "EMOLUMENT", "HONORARIUM",
        "REMUNERATION", "PENSION", "GRATUITY", "BONUS CREDIT",
        "INCENTIVE CR", "ARREAR", "DA ARREAR", "LEAVE ENCASH",
    ]),

    # ── EMI / Loan ────────────────────────────────────────────────────
    ("EMI / Loan", [
        "EMI", "LOAN", "HDFC LOAN", "BAJAJ FIN", "NACH DR", "ECS DR",
        "REPAY", "MORTGAGE", "HOME LOAN", "CAR LOAN", "PERSONAL LOAN",
        "EDUCATION LOAN", "GOLD LOAN", "LOAN REPAY", "INSTALLMENT",
        r"NACH.*LOAN", "MANAPPURAM", "MUTHOOT", "TATA CAPITAL",
        "FULLERTON", "HERO FINCORP", "MAHINDRA FIN", "PIRAMAL",
        "SHRIRAM", "SUNDARAM FIN", "L&T FINANCE", "IDFC FIRST",
        r"KOTAK.*EMI", r"ICICI.*EMI", "HDB FINANCIAL", "FEDBANK FIN",
        "IIFL", "CAPITAL FIRST", "CREDIT LINE", "FLEXI PAY",
        "EQUITAS", "BANDHAN.*EMI", "MICRO FINANCE", "NBFC",
        "HOME CREDIT", "LENDING", "DISBURSEMENT",
    ]),

    # ── Rent ──────────────────────────────────────────────────────────
    ("Rent", [
        "RENT", "HOUSE RENT", "RENTAL", "TENANT", "LEASE",
        "LANDLORD", "PG CHARGES", "HOSTEL", "ACCOMMODATION",
        "ROOM RENT", "FLAT RENT", "OFFICE RENT", "MONTHLY RENT",
        "RENT PAYMENT", "PROPERTY RENT", "COLIVING", "STANZA LIVING",
        "NESTAWAY", "ZOLO", "OYO LIFE",
    ]),

    # ── Food & Dining ─────────────────────────────────────────────────
    ("Food & Dining", [
        "SWIGGY", "ZOMATO", "RESTAURANT", "CAFE", "DOMINOS",
        "MCDONALD", "HOTEL", "PIZZA HUT", "BURGER KING", "KFC",
        "STARBUCKS", "DUNKIN", "SUBWAY", "FOOD", "DINER", "EATERY",
        "BARBEQUE", "BIRYANI", "HALDIRAM", "BIKANERVALA", "CHAAYOS",
        "CCD", "COFFEE", "BAKERY", "FRESH MENU", "FAASOS", "BOX8",
        "BEHROUZ", "BASKIN ROBBINS", "NATURALS ICE", "REBEL FOODS",
        "EATSURE", "DINEOUT", "FOODPANDA", "CANTEEN", "MESS",
        "CATERING", "SNACK", "JUICE", "SMOOTHIE", "CHAI", "TEA POST",
        "THIRD WAVE", "BLUE TOKAI", "TACO BELL", "WOW MOMO",
        "ROLLS MANIA", "CHICKING", "SOCIAL", "BREWHOUSE",
    ]),

    # ── Travel & Transport ────────────────────────────────────────────
    ("Travel", [
        "IRCTC", "UBER", "OLA", "RAPIDO", "IXIGO", "MAKEMYTRIP",
        "REDBUS", "PETROL", "FUEL", "BPCL", "HPCL", "IOCL",
        "INDIAN OIL", "BHARAT PETR", "INDIGO", "AIR INDIA",
        "SPICEJET", "GO AIR", "VISTARA", "AKASA", "CLEARTRIP",
        "YATRA", "GOIBIBO", "EASEMYTRIP", "FLIGHT", "AIRLINE",
        "RAILWAY", "METRO", "TOLL", "FASTAG", "PARKING", "CAB",
        "TAXI", "AUTO", "SHELL", "NAYARA", "DIESEL", "ABHIBUS",
        "TRAINMAN", "AIR ASIA", "ETIHAD", "EMIRATES", "LUFTHANSA",
        "SINGAPORE AIR", "QATAR", "BRITISH AIRWAY", "BUS TICKET",
        "TRAVEL", "TRIP", "HOTEL BOOKING", "OYO", "TREEBO",
        "FABHOTEL", "LEMON TREE", "TAJ HOTEL", "ITC HOTEL",
        "AIRBNB", "ZOSTEL", "HOSTELWORLD", "AGODA",
    ]),

    # ── Shopping ──────────────────────────────────────────────────────
    ("Shopping", [
        "AMAZON", "FLIPKART", "MYNTRA", "AJIO", "MEESHO", "NYKAA",
        "RETAIL", "SHOPPING", "MALL", "DMART", "BIG BAZAAR",
        "RELIANCE", "CROMA", "VIJAY SALES", "DECATHLON", "TATA CLIQ",
        "SNAPDEAL", "SHOPPERS STOP", "LIFESTYLE", "PANTALOONS",
        "WESTSIDE", "ZARA", "H&M", "IKEA", "PEPPERFRY",
        "URBAN LADDER", "LENSKART", "BOAT", "NOISE", "ONEPLUS",
        "SAMSUNG STORE", "APPLE STORE", "MI STORE", "JIOMART",
        "PURPLLE", "MAMAEARTH", "WOW SKIN", "SUGAR COSMETICS",
        "BEWAKOOF", "SOULED STORE", "FIRST CRY", "HOPSCOTCH",
        "FABINDIA", "BATA", "METRO SHOES", "WOODLAND", "SKECHERS",
        "NIKE", "ADIDAS", "PUMA", "REEBOK", "CHROMA", "ELECTRONIC",
        "FURNITURE", "HOME CENTRE", "HOMETOWN", "CROSSWORD",
        "ARCHIES", "TITAN", "TANISHQ", "KALYAN JEWEL", "MALABAR",
        "PC JEWEL", "SENCO GOLD", "BLUESTONE", "CARATLANE",
    ]),

    # ── Utilities ─────────────────────────────────────────────────────
    ("Utilities", [
        "ELECTRICITY", "BESCOM", "MSEB", "BSES", "TATA POWER",
        "GAS", "WATER BILL", "ADANI GAS", "MAHANAGAR GAS", "IGL",
        "TORRENT POWER", "CESC", "PGVCL", "UGVCL", "DGVCL", "MGVCL",
        "KSEB", "TNEB", "TANGEDCO", "NBPDCL", "SBPDCL", "UPPCL",
        "JVVNL", "AVVNL", "DHBVN", "UHBVN", "PSPCL", "MUNICIPAL",
        "PROPERTY TAX", "PIPED GAS", "PNG", "LPG", "INDANE",
        "BHARAT GAS", "HP GAS", "SEWAGE", "NAGAR PALIKA",
        "NAGAR NIGAM", "ELECTRICITY BILL", "ENERGY BILL",
        "POWER BILL", "MSEDCL", "WBSEDCL", "BRPL", "BYPL",
        "TPDDL", "APEPDCL", "APCPDCL", "GESCOM", "HESCOM",
        "MESCOM", "CHAMUNDESHWARI", "HUBBALLI",
    ]),

    # ── Telecom ───────────────────────────────────────────────────────
    ("Telecom", [
        "AIRTEL", "JIO", "VODAFONE", "BSNL", "RECHARGE", "POSTPAID",
        "BROADBAND", "IDEA", "VI PREPAID", "VI POSTPAID",
        "ACT FIBERNET", "HATHWAY", "TATA SKY", "DISH TV", "D2H",
        "SITI CABLE", "DEN CABLE", "EXCITEL", "YOU BROADBAND",
        "TIKONA", "SPECTRANET", "MTNL", "INTERNET BILL",
        "WIFI", "MOBILE BILL", "PHONE BILL", "TATA PLAY",
        "SUN DIRECT", "AIRTEL XSTREAM", "JIO FIBER",
    ]),

    # ── Entertainment ─────────────────────────────────────────────────
    ("Entertainment", [
        "NETFLIX", "HOTSTAR", "AMAZON PRIME", "SPOTIFY",
        "BOOKMYSHOW", "ZEE5", "DISNEY", "SONY LIV", "VOOT",
        "JIOCINEMA", "MX PLAYER", "YOUTUBE PREMIUM", "APPLE MUSIC",
        "GAANA", "WYNK", "PVR", "INOX", "CINEPOLIS", "MULTIPLEX",
        "MOVIE", "GAMING", "PLAYSTATION", "XBOX", "STEAM",
        "EPIC GAMES", "AUDIBLE", "KINDLE", "APPLE TV",
        "HBO", "CRUNCHYROLL", "LIONSGATE", "SHEMAROO",
        "EROS NOW", "ALT BALAJI", "AAMIR KHAN", "HUNGAMA",
        "TIDAL", "DEEZER", "TWITCH", "MINICOY", "FUNIMATION",
        "PAYTM INSIDER", "SKILLBOX", "CONCERT", "EVENT",
        "THEME PARK", "AMUSEMENT", "WONDERLA", "IMAGICA",
    ]),

    # ── Healthcare ────────────────────────────────────────────────────
    ("Healthcare", [
        "PHARMACY", "APOLLO", "MEDPLUS", "HOSPITAL", "CLINIC",
        "DIAGNOSTIC", "MEDICAL", "DOCTOR", "HEALTH", "PATHLAB",
        "PRACTO", "1MG", "PHARMEASY", "NETMEDS", "WELLNESS",
        "FORTIS", "MAX HOSPITAL", "MANIPAL", "NARAYANA", "MEDANTA",
        "AIIMS", "THYROCARE", "DR LAL", "SRL DIAGNOSTIC",
        "METROPOLIS", "DENTAL", "OPTICIAN", "LENSKART", "TITAN EYE",
        "VISION EXPRESS", "AMBULANCE", "CHEMIST", "DRUG STORE",
        "NURSING HOME", "PHYSIOTHERAPY", "YOGA", "GYM",
        "CULT FIT", "CUREFIT", "FITPASS", "GOLD GYM",
        "ANYTIME FITNESS", "LIFESPAN", "HEALTHIANS", "ORANGE HEALTH",
        "TRUWORTH", "MEDIBUDDY", "MFINE", "TATA HEALTH",
    ]),

    # ── Education ─────────────────────────────────────────────────────
    ("Education", [
        "SCHOOL FEE", "COLLEGE", "UDEMY", "COURSERA", "BYJU",
        "UNACADEMY", "TUITION", "UNIVERSITY", "INSTITUTE", "ACADEMY",
        "COACHING", "EXAM FEE", "UPGRAD", "SIMPLILEARN",
        "GREAT LEARNING", "SCALER", "CODING NINJAS",
        "LINKEDIN LEARNING", "SKILLSHARE", "EDUREKA", "WHITEHAT",
        "VEDANTU", "PHYSICS WALLAH", "ALLEN", "FIITJEE", "RESONANCE",
        "AAKASH", "BOOKS", "STATIONERY", "LIBRARY", "SCHOLARSHIP",
        "EDUCATION", "SCHOOL", "CAMPUS", "SEMESTER FEE",
        "ADMISSION FEE", "EXAMINATION", "CONVOCATION",
        "CUEMATH", "TOPPR", "DOUBTNUT", "TESTBOOK",
        "GRADEUP", "WIFISTUDY", "ADDA247", "MADE EASY",
    ]),

    # ── Investments ───────────────────────────────────────────────────
    ("Investments", [
        "MUTUAL FUND", "SIP", "ZERODHA", "GROWW", "UPSTOX",
        "NSDL", "CDSL", "DEMAT", "SHARES", "EQUITY", "STOCK",
        "BSE", "NSE", "TRADING", r"ANGEL.*BROKING", "ANGEL ONE",
        "MOTILAL OSWAL", "KOTAK SEC", "ICICI DIRECT", "HDFC SEC",
        "AXIS DIRECT", "PAYTM MONEY", "KUVERA", "COIN", "SMALLCASE",
        "ET MONEY", "MIRAE", "NIPPON", "FRANKLIN", "BIRLA", "PPFAS",
        "PPF", "NPS", "NATIONAL PENSION", "FIXED DEPOSIT", "FD",
        "RECURRING DEPOSIT", "RD", "GOLD BOND", "SOVEREIGN GOLD",
        "BOND", "TREASURY", "GILT", "5PAISA", "DHAN", "FYERS",
        "INDMoney", "FISDOM", "SCRIPBOX", "INVESCO", "DSP",
        "EDELWEISS", "PGIM", "TATA MUTUAL", "UTI MUTUAL",
        "QUANTUM", "CANARA ROBECO", "PARAG PARIKH", "DIVIDEND",
        "CAPITAL GAIN",
    ]),

    # ── Insurance ─────────────────────────────────────────────────────
    ("Insurance", [
        "LIC", "ICICI PRU", "HDFC LIFE", "SBI LIFE", "MAX LIFE",
        "PREMIUM", "POLICY", "INSURANCE", "BAJAJ ALLIANZ", "TATA AIA",
        "KOTAK LIFE", "STAR HEALTH", "CARE HEALTH", "NIVA BUPA",
        "NEW INDIA ASSURANCE", "NATIONAL INSURANCE",
        "ORIENTAL INSURANCE", "UNITED INDIA", "GENERAL INSURANCE",
        "HEALTH INSURANCE", "MOTOR INSURANCE", "VEHICLE INSURANCE",
        "DIGIT", "ACKO", "POLICYBAZAAR", "TERM PLAN", "ENDOWMENT",
        "IFFCO TOKIO", "RELIANCE GENERAL", "CHOLAMANDALAM",
        "ROYAL SUNDARAM", "GO DIGIT", "BHARTI AXA", "EXIDE LIFE",
        "AVIVA", "AEGON", "PNB METLIFE", "CANARA HSBC",
        "AGEAS FEDERAL", "SAHARA LIFE", "PRAMERICA",
    ]),

    # ── Cash Withdrawal ──────────────────────────────────────────────
    ("Cash Withdrawal", [
        "ATM", "CASH WDL", "ATM WDL", "WITHDRAWAL", "ATM CASH",
        "CASH WITHDRAWAL", "SELF WDL", "NFS ATM", "CASH DR",
        "CDM", "ATM REVERSAL", "CW ATM", "CARDLESS CASH",
        "MICRO ATM", "AADHAAR ATM", "AEPS", "CASH DEPOSIT",
    ]),

    # ── UPI / Transfer (kept last among specific categories) ─────────
    ("UPI / Transfer", [
        "UPI", "BHIM", "PHONEPE", "GPAY", "PAYTM", "NEFT", "IMPS",
        "RTGS", "FUND TRANSFER", "ONLINE TRANSFER", "BANK TRANSFER",
        "MOB TRANSFER", "MOBILE BANKING", "NET BANKING",
        "GOOGLE PAY", "AMAZON PAY", "WHATSAPP PAY", "CRED",
        "FREECHARGE", "MOBIKWIK", "LAZYPAY", "SIMPL", "SLICE",
        "JUPITER", "FI MONEY", "NIYO", "OPEN MONEY",
        "TRANSFER TO", "TRANSFER FROM", "IFT", "INB",
        "TRF", "TPT", "SELF TRANSFER",
    ]),
]


class TransactionCategorizer:
    """
    Categorizes HDFC bank transactions using keyword / regex matching.

    Rules are evaluated in order; the first matching category wins.
    If no rule matches, the transaction is tagged as "Other".
    """

    def __init__(self, rules: Optional[List[tuple]] = None):
        self.rules = rules or CATEGORY_RULES
        # Pre-compile regex patterns for performance
        self._compiled_rules: List[tuple] = []
        for category, keywords in self.rules:
            compiled_keywords = []
            for kw in keywords:
                # If the keyword contains regex meta-characters used intentionally
                # (like .*), compile as regex; otherwise do a literal search
                if any(ch in kw for ch in [".*", ".+", r"\d", r"\w", "(", ")"]):
                    compiled_keywords.append(re.compile(kw, re.IGNORECASE))
                else:
                    compiled_keywords.append(re.compile(re.escape(kw), re.IGNORECASE))
            self._compiled_rules.append((category, compiled_keywords))
        logger.info(
            "TransactionCategorizer initialized with %d categories and %d total keywords",
            len(self._compiled_rules),
            sum(len(kws) for _, kws in self._compiled_rules),
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def categorize(self, description: str) -> str:
        """Return the category string for a single transaction description."""
        if not description:
            return "Other"
        for category, patterns in self._compiled_rules:
            for pattern in patterns:
                if pattern.search(description):
                    return category
        return "Other"

    def categorize_all(self, transactions: List[Dict]) -> List[Dict]:
        """
        Add a ``category`` field to every transaction dict in *transactions*.
        Modifies the dicts **in-place** and also returns the list.
        """
        categorized = 0
        for txn in transactions:
            desc = txn.get("description", "")
            cat = self.categorize(desc)
            txn["category"] = cat
            if cat != "Other":
                categorized += 1
        total = len(transactions)
        pct = (categorized / total * 100) if total else 0
        logger.info(
            "Categorized %d / %d transactions (%.1f%% coverage)",
            categorized, total, pct,
        )
        return transactions
