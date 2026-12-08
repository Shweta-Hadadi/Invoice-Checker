import os, json, sqlite3, re
from datetime import date, datetime
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

load_dotenv()
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
DB = "invoices.db"
ALLOWED = {"application/pdf", "image/png", "image/jpeg", "image/webp"}
MAX_BYTES = 10 * 1024 * 1024

app = FastAPI(title="Invoice Checker")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


with db() as c:
    c.execute("""CREATE TABLE IF NOT EXISTS invoices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vendor TEXT, vendor_norm TEXT, invoice_number TEXT, invoice_number_norm TEXT,
        invoice_date TEXT, total REAL, status TEXT, data TEXT,
        approved_at TEXT DEFAULT CURRENT_TIMESTAMP)""")

PROMPT = """You are reading a supplier invoice. Return ONLY valid JSON (no markdown) with exactly these keys:
{"vendor": str|null, "invoice_number": str|null, "invoice_date": "YYYY-MM-DD"|null,
 "due_date": "YYYY-MM-DD"|null, "currency": str|null,
 "line_items": [{"description": str, "quantity": number|null, "unit_price": number|null, "amount": number|null}],
 "subtotal": number|null, "tax": number|null, "total": number|null,
 "confidence": "high"|"medium"|"low", "notes": str}
Rules: NEVER guess. If a value is missing or unreadable use null. Copy numbers exactly as printed.
In "notes" mention anything odd: blurry, rotated, handwritten, cut off, several invoices in one file, etc.
Set confidence to "low" if the document is hard to read."""


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def parse_date(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def validate(d, ignore_id=None):
    """Plain code (not AI) decides what is safe. Returns (status, issues)."""
    issues = []
    add = lambda level, field, msg: issues.append({"level": level, "field": field, "msg": msg})

    for f, label in [("vendor", "Vendor"), ("invoice_number", "Invoice number"),
                     ("invoice_date", "Invoice date"), ("total", "Total")]:
        if d.get(f) in (None, ""):
            add("yellow", f, f"{label} is missing.")

    items = d.get("line_items") or []
    if not items:
        add("yellow", "line_items", "No line items found.")
    amounts = [num(i.get("amount")) for i in items]
    for i, it in enumerate(items):
        q, u, a = num(it.get("quantity")), num(it.get("unit_price")), num(it.get("amount"))
        if a is None:
            add("yellow", "line_items", f"Line {i+1} has no amount.")
        elif q is not None and u is not None and abs(q * u - a) > 0.02:
            add("yellow", "line_items", f"Line {i+1}: {q} x {u} = {q*u:.2f}, but amount says {a:.2f}.")

    sub, tax, total = num(d.get("subtotal")), num(d.get("tax")), num(d.get("total"))
    if amounts and None not in amounts and sub is not None and abs(sum(amounts) - sub) > 0.02:
        add("red", "subtotal", f"Line items add up to {sum(amounts):.2f} but subtotal says {sub:.2f}.")
    if sub is not None and total is not None and abs(sub + (tax or 0) - total) > 0.02:
        add("red", "total", f"Subtotal {sub:.2f} + tax {(tax or 0):.2f} = {sub+(tax or 0):.2f}, but total says {total:.2f}.")
    if total is not None and total <= 0:
        add("red", "total", "Total is zero or negative.")

    inv_d, due_d = parse_date(d.get("invoice_date")), parse_date(d.get("due_date"))
    if d.get("invoice_date") and not inv_d:
        add("yellow", "invoice_date", "Invoice date is not a valid date.")
    if inv_d and inv_d > date.today():
        add("yellow", "invoice_date", "Invoice date is in the future.")
    if inv_d and due_d and due_d < inv_d:
        add("yellow", "due_date", "Due date is before the invoice date.")

    if d.get("confidence") == "low":
        add("yellow", "confidence", "The AI was not confident reading this file.")
    if d.get("notes"):
        add("info", "notes", "AI note: " + str(d["notes"]))

    # duplicate checks against already-approved invoices
    vn, inn = norm(d.get("vendor")), norm(d.get("invoice_number"))
    with db() as c:
        if vn and inn:
            for r in c.execute("SELECT id, invoice_date, total FROM invoices WHERE vendor_norm=? AND invoice_number_norm=? AND id IS NOT ?", (vn, inn, ignore_id)):
                add("red", "invoice_number", f"Possible DUPLICATE: same vendor and invoice number already approved (record #{r['id']}).")
        if vn and total is not None and d.get("invoice_date"):
            for r in c.execute("SELECT id FROM invoices WHERE vendor_norm=? AND total=? AND invoice_date=? AND id IS NOT ?", (vn, total, d["invoice_date"], ignore_id)):
                add("red", "total", f"Possible DUPLICATE: same vendor, date and total as record #{r['id']} (invoice number may differ).")

    levels = {i["level"] for i in issues}
    status = "red" if "red" in levels else "yellow" if "yellow" in levels else "green"
    return status, issues


@app.post("/api/extract")
async def extract(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED:
        raise HTTPException(400, "Please upload a PDF, PNG, JPG or WEBP file.")
    raw = await file.read()
    if len(raw) > MAX_BYTES:
        raise HTTPException(400, "File is larger than 10 MB.")
    try:
        resp = client.models.generate_content(
            model=MODEL,
            contents=[types.Part.from_bytes(data=raw, mime_type=file.content_type), PROMPT],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        text = resp.text
        data = json.loads(text[text.index("{"): text.rindex("}") + 1])
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(422, "The AI could not return readable data for this file. A human must enter it.")
    except errors.APIError as e:
        raise HTTPException(502, f"AI service error: {e}")
    status, issues = validate(data)
    return {"data": data, "status": status, "issues": issues}


class ApproveBody(BaseModel):
    data: dict
    override: bool = False


@app.post("/api/approve")
def approve(body: ApproveBody):
    status, issues = validate(body.data)           # re-check after the clerk's edits
    if status == "red" and not body.override:
        return JSONResponse(status_code=409, content={"status": status, "issues": issues})
    d = body.data
    with db() as c:
        cur = c.execute("INSERT INTO invoices (vendor, vendor_norm, invoice_number, invoice_number_norm, invoice_date, total, status, data) VALUES (?,?,?,?,?,?,?,?)",
                        (d.get("vendor"), norm(d.get("vendor")), d.get("invoice_number"), norm(d.get("invoice_number")),
                         d.get("invoice_date"), num(d.get("total")), status, json.dumps(d)))
    return {"ok": True, "id": cur.lastrowid, "status": status}


@app.get("/api/invoices")
def list_invoices():
    with db() as c:
        rows = c.execute("SELECT id, vendor, invoice_number, invoice_date, total, status, approved_at FROM invoices ORDER BY id DESC LIMIT 50").fetchall()
    return [dict(r) for r in rows]