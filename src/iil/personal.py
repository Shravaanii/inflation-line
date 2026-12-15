"""'What's your inflation?': a personal inflation rate from a user's own transactions.

1. Read a CSV of transactions. The app shows which columns it found and lets the user change them.
2. Clean each bank narration (UPI ids, reference numbers, bank codes are removed), then sort it into a
   spending category in two steps:
   a. Rules: a list of ~400 known Indian merchants and spending words (very precise).
   b. A text classifier for everything else: TF-IDF on words and character pieces + logistic
      regression, trained on ~6,000 generated bank-style narrations. Low-confidence rows are marked
      "Uncategorised", and the user can correct any row.
3. Weight each category's latest CPI inflation (MoSPI, new base-2024 series) by the user's share of
   spending, giving a personal inflation rate to compare with the official all-India number.

Nothing is stored: the file is processed in memory for the current session only.
"""
from __future__ import annotations

import io
import random
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union

# category -> (source of its inflation, division it belongs to in India's CPI basket)
# source: "food" = CPI food inflation (CFPI); an int = CPI 2024 division code.
CATEGORIES = {
    "Groceries":            ("food", "Food & drinks"),
    "Vegetables & fruits":  ("food", "Food & drinks"),
    "Milk & dairy":         ("food", "Food & drinks"),
    "Eating out":           (11, "Eating out"),
    "Rent":                 (4, "Housing & fuel"),
    "Electricity & gas":    (4, "Housing & fuel"),
    "Clothing & shoes":     (3, "Clothing & shoes"),
    "Transport & fuel":     (7, "Transport"),
    "Phone & internet":     (8, "Phone & internet"),
    "Health":               (6, "Health"),
    "Education":            (10, "Education"),
    "Household":            (5, "Household goods"),
    "Personal care":        (13, "Personal care & misc."),
    "Entertainment":        (9, "Recreation"),
    "Not a price":          (None, None),   # EMIs, investments, transfers, insurance, cash: not in CPI
}
# India's average basket in the new CPI (base 2024), by division weight.
INDIA_BASKET = {"Food & drinks": 36.75, "Housing & fuel": 17.67, "Transport": 8.80, "Clothing & shoes": 6.38,
                "Health": 6.10, "Personal care & misc.": 5.04, "Household goods": 4.47, "Phone & internet": 3.61,
                "Eating out": 3.35, "Education": 3.33, "Paan & tobacco": 2.99, "Recreation": 1.52}

CATEGORY_HELP = {
    "Groceries": "BigBasket, Blinkit, DMart, kirana", "Vegetables & fruits": "sabzi, mandi, fruit stall",
    "Milk & dairy": "Amul, Country Delight, milkman", "Eating out": "Swiggy, Zomato, cafés, canteen",
    "Rent": "house rent, PG, society maintenance", "Electricity & gas": "electricity bill, LPG, piped gas",
    "Clothing & shoes": "Myntra, Ajio, Bata, tailor", "Transport & fuel": "Uber, metro, petrol, IRCTC, FASTag",
    "Phone & internet": "Jio, Airtel, broadband", "Health": "pharmacy, doctor, lab tests",
    "Education": "fees, courses, books", "Household": "furniture, appliances, maid, repairs",
    "Personal care": "salon, Nykaa, jewellery", "Entertainment": "Netflix, movies, games",
    "Not a price": "EMI, SIP, insurance, transfers, ATM",
}

# ---------------------------------------------------------------- rules: merchants and spending words
RULES = {
    "Groceries": ["bigbasket", "big basket", "blinkit", "grofers", "zepto", "dmart", "d mart", "avenue supermarts",
                  "reliance fresh", "reliance smart", "smart bazaar", "jiomart", "more retail", "more supermarket",
                  "spencers", "star bazaar", "nature basket", "instamart", "bbdaily", "kirana", "general store",
                  "provision", "supermarket", "super market", "hypermarket", "grocery", "groceries", "ratnadeep",
                  "vishal mega mart", "easyday", "nilgiris", "flipkart minutes", "swiggy instamart", "dunzo",
                  "ration", "atta", "flour mill", "kirana store", "big bazaar", "bigbazaar", "lulu hypermarket"],
    "Vegetables & fruits": ["sabzi", "sabji", "subzi", "vegetable", "vegetables", "veggies", "fruit",
                            "fruits", "mandi", "fresh produce", "kisan", "otipy", "fraazo", "bhajiwala", "phal"],
    "Milk & dairy": ["amul", "mother dairy", "country delight", "milkbasket", "milk", "dairy", "doodh",
                     "gokul", "nandini", "aavin", "heritage foods", "paneer", "chitale", "akshayakalpa",
                     "dudh", "hatsun", "milky mist", "verka"],
    "Eating out": ["swiggy", "zomato", "eatsure", "dominos", "domino", "mcdonald", "mcdonalds", "kfc",
                   "pizza hut", "burger king", "subway", "starbucks", "cafe coffee day", "ccd", "chaayos",
                   "chai point", "haldiram", "barbeque nation", "wow momo", "behrouz", "faasos", "box8",
                   "restaurant", "restro", "dhaba", "cafe", "café", "canteen", "bakery", "biryani", "hotel food",
                   "food court", "juice center", "vada pav", "chai", "tea stall", "sweets", "mithai", "bistro",
                   "kitchen", "eatery", "bar and", "pub", "magicpin", "dineout", "zomato order", "swiggy order",
                   "theobroma", "keventers", "naturals ice cream", "baskin", "irani cafe"],
    "Rent": ["rent", "house rent", "flat rent", "room rent", "pg rent", "paying guest", "landlord", "nobroker",
             "nestaway", "stanza living", "zolo", "society maintenance", "maintenance charges", "housing society",
             "cred rent", "rentpay"],
    "Electricity & gas": ["electricity", "power bill", "adani electricity", "tata power", "msedcl", "mahavitaran",
                          "bescom", "tneb", "tangedco", "bses", "cesc", "torrent power", "best undertaking",
                          "uppcl", "kseb", "wbsedcl", "mahanagar gas", "mgl", "indraprastha gas", "igl",
                          "gujarat gas", "adani gas", "lpg", "indane", "hp gas", "bharat gas", "bharatgas",
                          "gas cylinder", "piped gas", "png bill", "water bill", "water tax"],
    "Clothing & shoes": ["myntra", "ajio", "zara", "h&m", "hm store", "westside", "pantaloons", "max fashion",
                         "lifestyle", "shoppers stop", "bata", "metro shoes", "mochi", "puma", "nike", "adidas",
                         "reebok", "skechers", "levis", "uniqlo", "fabindia", "biba", "w for woman", "manyavar",
                         "raymond", "peter england", "allen solly", "van heusen", "trends", "zudio", "tailor",
                         "saree", "garments", "clothing", "apparel", "footwear", "shoes", "decathlon", "snitch",
                         "souled store", "bewakoof", "libas", "meesho"],
    "Transport & fuel": ["uber", "ola", "olacabs", "rapido", "blusmart", "namma yatri", "meru", "indian oil",
                         "iocl", "hpcl", "hp petrol", "bharat petroleum", "bpcl", "shell", "nayara", "petrol",
                         "diesel", "fuel", "cng", "fastag", "toll", "parking", "metro", "dmrc", "mmrda", "bmrcl",
                         "best bus", "ksrtc", "msrtc", "redbus", "abhibus", "irctc", "railway", "train", "local pass",
                         "indigo", "air india", "akasa", "spicejet", "vistara", "makemytrip", "goibibo", "cleartrip",
                         "yatra", "ixigo", "auto rickshaw", "taxi", "cab", "bus ticket", "flight", "airport",
                         "yulu", "bounce", "vehicle service", "car service", "puncture"],
    "Phone & internet": ["jio", "reliance jio", "airtel", "vodafone", "vi prepaid", "vi postpaid", "idea cellular",
                         "bsnl", "mtnl", "act fibernet", "hathway", "excitel", "tata play fiber", "you broadband",
                         "broadband", "fiber", "fibre", "recharge", "postpaid", "prepaid", "wifi", "internet bill",
                         "mobile bill", "dth", "tata play", "dish tv", "sun direct", "d2h", "airtel xstream"],
    "Health": ["apollo", "medplus", "1mg", "tata 1mg", "pharmeasy", "netmeds", "truemeds", "pharmacy", "chemist",
               "medical store", "medicals", "medicine", "hospital", "clinic", "nursing home", "diagnostic",
               "pathlab", "path lab", "lal pathlabs", "metropolis", "thyrocare", "redcliffe", "practo", "doctor",
               "dr ", "dental", "dentist", "physio", "eye care", "lenskart", "optical", "cult fit", "cultfit",
               "healthkart", "fortis", "manipal hospital", "max healthcare", "narayana", "aster", "vaccination"],
    "Education": ["school", "college", "university", "tuition", "coaching", "classes", "academy", "institute",
                  "fees", "exam fee", "coursera", "udemy", "unacademy", "byjus", "byju", "physics wallah",
                  "upgrad", "simplilearn", "great learning", "vedantu", "duolingo", "skillshare", "linkedin learning",
                  "book store", "books", "crossword", "stationery", "kindle", "allen career", "aakash", "fiitjee"],
    "Household": ["ikea", "pepperfry", "urban ladder", "home centre", "homecentre", "urban company", "urbanclap",
                  "croma", "reliance digital", "vijay sales", "furniture", "appliance", "plumber", "electrician",
                  "carpenter", "repair", "maid", "cook salary", "house help", "laundry", "dry clean", "pest control",
                  "hardware", "paint", "asian paints", "utensils", "kitchenware", "wakefit", "sleepwell",
                  "amazon home", "home decor", "cleaning", "detergent"],
    "Personal care": ["salon", "parlour", "parlor", "barber", "haircut", "hair cut", "spa", "nykaa", "purplle",
                      "mamaearth", "lakme", "naturals salon", "jawed habib", "looks salon", "enrich", "toni guy",
                      "grooming", "cosmetics", "beauty", "tanishq", "kalyan jewellers", "malabar gold", "caratlane",
                      "jewellers", "jewellery", "jewelry", "pnb gold", "sephora", "bodycraft", "manicure"],
    "Entertainment": ["netflix", "spotify", "hotstar", "jiohotstar", "disney", "prime video", "amazon prime",
                      "sonyliv", "sony liv", "zee5", "youtube premium", "apple music", "gaana", "jiosaavn",
                      "bookmyshow", "district", "paytm insider", "pvr", "inox", "cinepolis", "cinema", "movie",
                      "concert", "playstation", "steam games", "xbox", "gaming", "amusement", "imagicaa",
                      "wonderla", "bowling", "smaaash", "timezone", "club membership"],
    "Not a price": ["emi", "loan", "nach", "ach d", "ecs", "credit card payment", "cc payment", "card bill",
                    "cred club", "sip", "mutual fund", "zerodha", "groww", "upstox", "angel one", "kuvera",
                    "smallcase", "ppf", "nps", "fixed deposit", " fd ", "recurring deposit", "lic", "insurance",
                    "lic premium", "insurance premium", "policy bazaar", "policybazaar", "atm", "cash withdrawal", "cash wdl", "self transfer",
                    "own account", "to self", "transfer to", "sent to", "gift", "donation",
                    "income tax", "gst payment", "advance tax", "refund", "reversal", "interest paid",
                    "annual fee", "wallet load", "paytm wallet", "amazon pay balance"],
}
# longest phrases first, so "swiggy instamart" wins over "swiggy"
_RULES = sorted(((kw, cat) for cat, kws in RULES.items() for kw in kws), key=lambda t: -len(t[0]))
_RULE_RE = [(re.compile(r"(?<![a-z])" + re.escape(kw.strip()) + r"(?![a-z])"), kw, cat) for kw, cat in _RULES]

# ---------------------------------------------------------------- cleaning bank narrations
_NOISE_TOKENS = re.compile(
    r"\b(upi|dr|cr|pos|ecom|nfs|vps|mmt|ib|mb|txn|ref|refno|utr|rrn|payment|paid|pay|to|from|via|by|"
    r"yesb|hdfc|hdfcbank|icic|icici|sbin|utib|axis|kkbk|kotak|barb|pnb|punb|idfb|idfc|indb|ubin|cnrb|"
    r"ybl|okaxis|oksbi|okhdfcbank|okicici|paytm|apl|ibl|axl|upi id|in|ltd|pvt|private|limited|india|"
    r"mumbai|pune|delhi|bangalore|bengaluru|chennai|hyderabad|kolkata|thane|navi)\b", re.I)


def clean(desc: str) -> str:
    s = str(desc).lower()
    s = re.sub(r"[\w.\-]+@[\w]+", lambda m: m.group(0).split("@")[0], s)   # vpa: swiggy.order@ybl -> swiggy.order
    s = re.sub(r"[/\-_*|:#.,()\[\]]+", " ", s)
    s = re.sub(r"\b[a-z]*\d[\w]*\b", " ", s)                                # refs, card numbers, codes with digits
    s = _NOISE_TOKENS.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def rule_category(text: str) -> str | None:
    t = f" {text} "
    for rx, _, cat in _RULE_RE:
        if rx.search(t):
            return cat
    return None


# ---------------------------------------------------------------- the classifier
MERCHANTS = {cat: [k for k in kws if len(k) > 3] for cat, kws in RULES.items()}
EXTRA = {   # extra phrasings the classifier learns from (not used as rules)
    "Groceries": ["daily needs store", "monthly ration", "kirana bill", "rice and dal", "provision bill", "mini mart",
                  "agarwal stores", "sharma general", "patel provisions", "fresh mart"],
    "Vegetables & fruits": ["sabziwala", "bhaji market", "tomato onion potato", "banana seller", "mango box",
                            "coconut vendor", "greens farm"],
    "Milk & dairy": ["milkman monthly", "dairy farm", "curd ghee", "doodhwala"],
    "Eating out": ["dosa corner", "pav bhaji", "thali house", "shawarma", "momos stall", "chinese corner",
                   "lunch home", "family restaurant", "fast food", "ice cream parlour", "sweet mart", "food hub"],
    "Rent": ["monthly rent flat", "room rent owner", "hostel fees rent"],
    "Electricity & gas": ["light bill", "bijli bill", "cylinder refill", "gas booking"],
    "Clothing & shoes": ["kurta house", "cloth store", "fashion store", "shoe palace", "boutique", "readymade"],
    "Transport & fuel": ["petroleum service station", "filling station", "auto fare", "toll plaza", "rail ticket",
                         "bus pass", "car wash", "tyre shop"],
    "Phone & internet": ["data pack", "talktime", "net pack", "router bill"],
    "Health": ["medico", "health care", "polyclinic", "path labs", "scan centre", "pharma", "wellness clinic"],
    "Education": ["study material", "school bus fees", "test series", "learning app", "notebook shop"],
    "Household": ["home appliances", "electronics store", "service centre", "bucket mop", "decor store"],
    "Personal care": ["unisex salon", "hair studio", "makeup studio", "gold jewels", "beauty store"],
    "Entertainment": ["ott subscription", "movie tickets", "game zone", "water park", "music subscription"],
    "Not a price": ["home loan", "personal loan", "car loan emi", "card payment", "investment", "stock broker",
                    "term plan", "health insurance premium", "atm cash", "transfer friend", "rent deposit refund"],
}
TEMPLATES = ["UPI/DR/{n}/{m}/YESB/{v}@ybl", "UPI-{M}-{v}@okaxis-{n}", "POS {n} {M} MUMBAI", "{M} PVT LTD",
             "NEFT/{n}/{M}", "ECOM {M} {n}", "{m}", "{M}", "{m} order {n}", "IMPS/{n}/{M}", "BILLPAY {M}",
             "{M} STORE {n}", "PAYTM*{M}", "{M} INDIA {n}", "ACH D- {M}-{n}", "VPS/{M}/{n}", "{m} payment"]

_MODEL = None


def _training_rows(seed: int = 7, per: int = 5, holdout: set | None = None):
    rng = random.Random(seed)
    X, y, g = [], [], []
    for cat in RULES:
        for m in MERCHANTS[cat] + EXTRA.get(cat, []):
            if holdout and m in holdout:
                continue
            for _ in range(per):
                raw = rng.choice(TEMPLATES).format(m=m, M=m.upper(), n=rng.randint(100000, 999999999),
                                                   v=re.sub(r"\W", "", m)[:10] or "pay")
                X.append(clean(raw)); y.append(cat); g.append(m)
    return X, y, g


def _pipeline():
    feats = make_union(TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True, min_df=1),
                       TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True))
    return make_pipeline(feats, LogisticRegression(max_iter=3000, C=12, class_weight="balanced"))


def model():
    global _MODEL
    if _MODEL is None:
        X, y, _ = _training_rows()
        _MODEL = _pipeline().fit(X, y)
    return _MODEL


# Real-looking narrations, with merchants that are NOT in the rule list or the training data,
# used only to measure how well the sorter does on things it has never seen.
TEST_SET = [
    ("UPI/DR/412398765432/ANNAPURNA KIRANA/SBIN/annapurna@oksbi", "Groceries"),
    ("POS 4521XXXX SHREE GANESH GENERAL STORES", "Groceries"),
    ("UPI-MAHALAXMI SUPER MART-mahalaxmi@ybl", "Groceries"), ("ECOM BB NOW ORDER 8823", "Groceries"),
    ("UPI/DR/55531/SAI PROVISIONS/HDFC", "Groceries"), ("JAIN GRAIN STORE NAVI MUMBAI", "Groceries"),
    ("UPI/DR/77821/RAMESH SABJI WALA/YESB", "Vegetables & fruits"), ("UPI-FRESH FRUIT CORNER-ffc@okicici", "Vegetables & fruits"),
    ("KOLI FISH AND VEG MARKET UPI", "Vegetables & fruits"), ("UPI/DR/1234/GREEN LEAF VEGETABLES", "Vegetables & fruits"),
    ("UPI/DR/90812/KRISHNA DAIRY FARM/UTIB", "Milk & dairy"), ("SUDHA MILK BOOTH UPI", "Milk & dairy"),
    ("UPI-PARAG MILK FOODS-parag@ybl", "Milk & dairy"), ("UPI/DR/1112/GOVARDHAN DOODH", "Milk & dairy"),
    ("UPI/DR/40213/SHIV SAGAR VEG RESTAURANT/ICIC", "Eating out"), ("POS 9981 HOTEL SAMRAT THANE", "Eating out"),
    ("UPI-BADE MIYAN KEBABS-bm@okaxis", "Eating out"), ("UPI/DR/3321/MADRAS CAFE MATUNGA", "Eating out"),
    ("ECOM THE BOMBAY CANTEEN", "Eating out"), ("UPI/DR/111/SARDAR PAV BHAJI", "Eating out"),
    ("UPI/DR/8821/JUMBOKING VADAPAV", "Eating out"), ("UPI-IRANI CHAI KHANA", "Eating out"),
    ("NEFT/88123/MR ANIL DESAI RENT DEC", "Rent"), ("UPI/DR/7781/OWNER FLAT 302 RENT", "Rent"),
    ("UPI-HOUSING.COM RENT PAY", "Rent"), ("NEFT GREEN VALLEY CHS MAINTENANCE", "Rent"),
    ("BILLPAY TORRENT POWER AHMEDABAD", "Electricity & gas"), ("NPCL ELECTRICITY BILL PAYMENT", "Electricity & gas"),
    ("UPI/DR/4421/SUPER GAS AGENCY REFILL", "Electricity & gas"), ("BILLPAY GAIL GAS LTD", "Electricity & gas"),
    ("POS 7781 CENTRAL MALL FASHION", "Clothing & shoes"), ("ECOM NYKAA FASHION ORDER", "Clothing & shoes"),
    ("UPI/DR/221/LAXMI SAREE CENTRE", "Clothing & shoes"), ("POS LIBERTY SHOES DADAR", "Clothing & shoes"),
    ("UPI-RAJ TAILORS-raj@ybl", "Clothing & shoes"), ("ECOM THE BEAR HOUSE", "Clothing & shoes"),
    ("POS 3312 JIO-BP FUEL STATION", "Transport & fuel"), ("ECOM KSRTC ONLINE BOOKING", "Transport & fuel"),
    ("UPI/DR/1123/MUMBAI ONE TICKET", "Transport & fuel"), ("NETC FASTAG RECHARGE ICICI", "Transport & fuel"),
    ("ECOM EASEMYTRIP FLIGHT", "Transport & fuel"), ("UPI-QUICK RIDE CARPOOL", "Transport & fuel"),
    ("UPI/DR/889/AUTO DRIVER PAYMENT", "Transport & fuel"), ("POS ESSAR PETROL PUMP", "Transport & fuel"),
    ("BILLPAY AIRTEL POSTPAID 98XXXX", "Phone & internet"), ("UPI-ALLIANCE BROADBAND-abs@okaxis", "Phone & internet"),
    ("ECOM VI RECHARGE 299", "Phone & internet"), ("BILLPAY SPECTRA NET", "Phone & internet"),
    ("UPI/DR/3311/WELLNESS FOREVER", "Health"), ("POS NOBLE PLUS PHARMACY", "Health"),
    ("UPI-DR SHAH DENTAL CARE", "Health"), ("ECOM HEALTHIANS LAB TEST", "Health"),
    ("UPI/DR/882/LILAVATI HOSPITAL", "Health"), ("UPI-SANJIVANI MEDICAL", "Health"),
    ("NEFT/22119/DPS SCHOOL FEES TERM 2", "Education"), ("ECOM SCALER ACADEMY", "Education"),
    ("UPI/DR/5531/IDEAL CLASSES", "Education"), ("ECOM AMAZON KINDLE BOOK", "Education"),
    ("UPI-OM STATIONERY MART", "Education"), ("NEFT MIT WPU FEES", "Education"),
    ("ECOM SAMSUNG SHOP ORDER", "Household"), ("UPI/DR/4410/SHANTI BAI MAID SALARY", "Household"),
    ("POS DURIAN FURNITURE", "Household"), ("UPI-NO BROKER HOME SERVICES CLEANING", "Household"),
    ("UPI/DR/9910/AC SERVICE MECHANIC", "Household"), ("ECOM HOMESHOP UTENSILS", "Household"),
    ("UPI/DR/6611/STYLE ZONE UNISEX SALON", "Personal care"), ("ECOM PLUM GOODNESS", "Personal care"),
    ("POS PN GADGIL JEWELLERS", "Personal care"), ("UPI-BLUSH BEAUTY PARLOUR", "Personal care"),
    ("ECOM SUGAR COSMETICS", "Personal care"), ("UPI/DR/221/GENTS HAIR STYLE", "Personal care"),
    ("ECOM JIOCINEMA PREMIUM", "Entertainment"), ("ECOM AHA OTT SUBSCRIPTION", "Entertainment"),
    ("POS MOVIETIME CINEMAS", "Entertainment"), ("ECOM EPIC GAMES STORE", "Entertainment"),
    ("UPI-SNOW WORLD TICKETS", "Entertainment"), ("ECOM AUDIBLE MEMBERSHIP", "Entertainment"),
    ("ACH D- BAJAJ FINANCE EMI 22113", "Not a price"), ("NEFT TO RAHUL SHARMA SELF", "Not a price"),
    ("UPI/DR/3322/MOM", "Not a price"), ("ECOM HDFC LIFE PREMIUM", "Not a price"),
    ("NFS ATM WDL CASH 5000", "Not a price"), ("ACH D- ICICI PRU MF SIP", "Not a price"),
    ("IMPS/88321/PRIYA BIRTHDAY GIFT", "Not a price"), ("CREDIT CARD AUTOPAY SBI CARD", "Not a price"),
]


def categorise(tx: pd.DataFrame, threshold: float = 0.30) -> pd.DataFrame:
    out = tx.copy()
    cleaned = out.description.map(clean)
    rules = cleaned.map(rule_category)
    m = model()
    proba = m.predict_proba(cleaned.where(cleaned.str.len() > 0, "unknown"))
    best = proba.argmax(axis=1)
    ml_cat = np.array([m.classes_[i] for i in best])
    ml_conf = proba.max(axis=1)
    out["category"] = np.where(rules.notna(), rules, np.where(ml_conf >= threshold, ml_cat, "Uncategorised"))
    out["confidence"] = np.where(rules.notna(), 1.0, ml_conf).round(2)
    out["sorted_by"] = np.where(rules.notna(), "known merchant",
                                np.where(ml_conf >= threshold, "model", "too unclear"))
    return out


def model_quality() -> dict:
    """Honest accuracy figures.

    * unseen_test_accuracy: the full sorter (rules + model) on TEST_SET, 88 narrations whose merchants
      appear in neither the rules nor the training data.
    * model_only_unseen_merchants: the classifier alone, with whole merchants held out (GroupKFold).
    """
    from sklearn.model_selection import GroupKFold
    t = pd.DataFrame(TEST_SET, columns=["description", "truth"]).assign(amount=1.0, date=pd.Timestamp("2026-01-01"))
    c = categorise(t)
    sorted_ = c[c.category != "Uncategorised"]
    X, y, g = _training_rows(seed=11, per=4)
    X, y, g = np.array(X), np.array(y), np.array(g)
    accs = []
    for tr, te in GroupKFold(n_splits=5).split(X, y, g):
        accs.append((_pipeline().fit(X[tr], y[tr]).predict(X[te]) == y[te]).mean())
    return {"unseen_test_accuracy": round(float((c.category == t.truth).mean()), 3),
            "unseen_test_accuracy_when_sorted": round(float((sorted_.category == sorted_.truth).mean()), 3),
            "unseen_test_share_uncategorised": round(float((c.category == "Uncategorised").mean()), 3),
            "unseen_test_rows": len(t),
            "model_only_unseen_merchants": round(float(np.mean(accs)), 3),
            "training_rows": len(_training_rows()[0]), "rules": len(_RULES), "categories": len(RULES)}


# ---------------------------------------------------------------- reading the file
def _dates(s: pd.Series) -> pd.Series:
    """ISO dates (2024-01-05) as year-month-day; anything else day-first, as Indian statements write them."""
    s = s.astype(str).str.strip()
    if s.str.match(r"^\d{4}-\d{2}-\d{2}").mean() > 0.8:
        return pd.to_datetime(s.str[:10], errors="coerce", format="%Y-%m-%d")
    return pd.to_datetime(s, errors="coerce", dayfirst=True)


def load_table(raw: bytes | str) -> pd.DataFrame:
    """Read the uploaded file as a table. Skips bank-statement header lines before the real header."""
    text = raw.decode("utf-8-sig", errors="replace") if isinstance(raw, bytes) else raw
    lines = text.splitlines()
    start = 0
    for i, line in enumerate(lines[:40]):
        low = line.lower()
        if "date" in low and any(k in low for k in ("description", "narration", "details", "particular",
                                                    "remarks", "merchant", "amount", "debit", "withdrawal")):
            start = i
            break
    df = pd.read_csv(io.StringIO("\n".join(lines[start:])), sep=None, engine="python")
    df.columns = [str(c).strip() for c in df.columns]
    return df.dropna(how="all")


def guess_columns(df: pd.DataFrame) -> dict:
    low = {c: c.lower() for c in df.columns}
    find = lambda *names: next((c for c in df.columns if any(n in low[c] for n in names)), None)
    return {"date": find("date"),
            "description": find("description", "narration", "details", "particular", "remarks", "merchant", "info"),
            "amount": find("amount", "amt"),
            "debit": find("debit", "withdrawal", "dr amount", "paid out"),
            "credit": find("credit", "deposit", "cr amount", "paid in")}


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(r"[,₹\s]|INR|Rs\.?", "", regex=True)
                         .str.replace(r"\((.*)\)", r"-\1", regex=True), errors="coerce")


def read_transactions(raw: bytes | str, columns: dict | None = None) -> pd.DataFrame:
    df = load_table(raw)
    cols = {**guess_columns(df), **{k: v for k, v in (columns or {}).items() if v}}
    if not cols["date"] or not cols["description"] or not (cols["amount"] or cols["debit"]):
        raise ValueError("The file needs a date column, a description column and an amount (or debit) column.")
    out = pd.DataFrame({"date": _dates(df[cols["date"]]), "description": df[cols["description"]].astype(str).str.strip()})
    if cols.get("debit") and (not cols.get("amount") or columns and columns.get("debit")):
        out["amount"] = _num(df[cols["debit"]]).abs()
    else:
        amt = _num(df[cols["amount"]])
        # if most values are negative, spending is recorded as negative numbers
        amt = -amt if (amt < 0).mean() >= 0.5 else amt
        out["amount"] = amt
    out = out.dropna(subset=["date", "amount"])
    return out[out.amount > 0].reset_index(drop=True)   # keep spending only


# ---------------------------------------------------------------- the personal rate
def category_inflation(divisions: pd.DataFrame, food_yoy: float) -> dict:
    """Latest year-on-year inflation for each spending category (new CPI, base 2024)."""
    d = divisions[divisions.date == divisions.date.max()].set_index("code").yoy
    out = {}
    for cat, (src, _) in CATEGORIES.items():
        if src is None:
            continue
        out[cat] = float(food_yoy) if src == "food" else float(d.get(src, np.nan))
    return out


def personal_rate(tx: pd.DataFrame, cat_infl: dict, official: float) -> dict:
    spend = tx[~tx.category.isin(["Not a price", "Uncategorised"])].groupby("category").amount.sum()
    spend = spend[spend.index.isin(cat_infl.keys())]
    if spend.sum() <= 0:
        return {"ok": False}
    w = spend / spend.sum()
    contrib = (w * pd.Series(cat_infl)).dropna()
    rate = float(contrib.sum())
    groups = pd.Series({c: CATEGORIES[c][1] for c in w.index})
    my_groups = (w.groupby(groups).sum() * 100).round(1).to_dict()
    biggest = contrib.sort_values(ascending=False)
    return {"ok": True, "rate": rate, "official": official, "gap": rate - official,
            "weights": (w * 100).round(1).to_dict(), "contrib": contrib.round(3).to_dict(),
            "category_inflation": {k: round(v, 2) for k, v in cat_infl.items()},
            "my_groups": my_groups, "india_groups": INDIA_BASKET,
            "top_pushers": list(biggest.index[:3]),
            "excluded_amount": float(tx[tx.category.isin(["Not a price", "Uncategorised"])].amount.sum()),
            "counted_amount": float(spend.sum())}


# ---------------------------------------------------------------- sample file
def sample_csv(seed: int = 3) -> str:
    """Six months of made-up transactions for a young professional in Mumbai, in a bank-statement style."""
    rng = random.Random(seed)
    rows = []
    months = pd.date_range("2026-06-01", periods=6, freq="MS")
    ref = lambda: rng.randint(100000000000, 999999999999)
    plan = [("NEFT/{r}/MR DESAI HOUSE RENT", 18000), ("BILLPAY ADANI ELECTRICITY MUMBAI", 1400),
            ("BILLPAY MAHANAGAR GAS LTD", 650), ("UPI/DR/{r}/JIO RECHARGE/YESB/jio@ybl", 349),
            ("BILLPAY ACT FIBERNET", 799), ("ECOM NETFLIX.COM", 199), ("ACH D- GROWW MF SIP-{r}", 5000)]
    for m in months:
        day = lambda: m + pd.Timedelta(days=rng.randint(0, 27))
        for d, amt in plan:
            rows.append((m + pd.Timedelta(days=rng.randint(0, 4)), d.format(r=ref()), amt))
        for _ in range(4):
            rows.append((day(), rng.choice(["UPI/DR/{r}/BIGBASKET/ICIC/bigbasket@icici", "POS 4521 DMART THANE",
                                            "UPI/DR/{r}/BLINKIT/YESB", "UPI-ZEPTO-zepto@ybl"]).format(r=ref()),
                         rng.randint(700, 2600)))
        for _ in range(6):
            rows.append((day(), rng.choice(["UPI/DR/{r}/RAMU SABZI WALA/SBIN", "UPI-FRUIT STALL-fs@oksbi",
                                            "UPI/DR/{r}/VEGETABLE VENDOR"]).format(r=ref()), rng.randint(120, 600)))
        for _ in range(4):
            rows.append((day(), "UPI/DR/{r}/COUNTRY DELIGHT/HDFC".format(r=ref()), rng.randint(500, 900)))
        for _ in range(7):
            rows.append((day(), rng.choice(["UPI/DR/{r}/SWIGGY/YESB/swiggy@ybl", "UPI-ZOMATO-zomato@hdfcbank",
                                            "POS CAFE COFFEE DAY ANDHERI", "UPI/DR/{r}/VADA PAV STALL"]).format(r=ref()),
                         rng.randint(80, 650)))
        for _ in range(8):
            rows.append((day(), rng.choice(["UPI/DR/{r}/UBER INDIA/UTIB", "UPI-OLA-olacabs@ybl", "ECOM MUMBAI METRO ONE",
                                            "POS INDIAN OIL PETROL PUMP"]).format(r=ref()), rng.randint(60, 900)))
        if rng.random() < .6:
            rows.append((day(), rng.choice(["POS APOLLO PHARMACY", "ECOM PRACTO CONSULTATION"]), rng.randint(250, 1500)))
        if rng.random() < .5:
            rows.append((day(), rng.choice(["ECOM MYNTRA DESIGNS", "POS BATA INDIA"]), rng.randint(800, 3000)))
        if rng.random() < .5:
            rows.append((day(), "UPI/DR/{r}/LOOKS SALON".format(r=ref()), rng.randint(300, 900)))
        rows.append((day(), "CREDIT CARD PAYMENT HDFC", rng.randint(3000, 9000)))
    rows.append((months[2] + pd.Timedelta(days=10), "ECOM UDEMY COURSE", 499))
    df = pd.DataFrame(rows, columns=["Date", "Narration", "Withdrawal Amt"]).sort_values("Date")
    df["Date"] = df.Date.dt.strftime("%d/%m/%Y")
    return df.to_csv(index=False)
