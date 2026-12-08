# The Invoice That Almost Got Paid: Shweta Hadadi

## The problem, in my words
A city council's accounts team gets hundreds of supplier invoices every week as PDFs and scans. Staff retype them by hand, mistakes slip through, and last month one invoice was paid twice. They need a tool where AI reads an invoice and a clerk can quickly see what is safe to approve and what needs a human look.

## Questions I asked (and the answers), and questions I'd still ask
I sent SmartDocs one question: if a clerk overrides a duplicate warning, should the system record who did it and why, and should duplicates be matched per vendor only or across all vendors? I had no reply at the time of writing.

The full list of questions I would ask the council is in [QUESTIONS_AND_ASSUMPTIONS.md](QUESTIONS_AND_ASSUMPTIONS.md).

## Assumptions I made
- A duplicate means the same vendor and invoice number, or the same vendor, date and total.
- Any currency is accepted and is not converted.
- One invoice per file, up to 10 MB, one user, no login.
- Only dummy invoices are used.

More detail is in [QUESTIONS_AND_ASSUMPTIONS.md](QUESTIONS_AND_ASSUMPTIONS.md).

## What I built and how to run it
A small web tool. A clerk uploads a PDF or image. The AI (Google Gemini) reads it and returns structured data: vendor, invoice number, dates, line items and totals. **Plain Python code, not the AI, decides whether the invoice is safe:**

- 🟢 **Green:** all key fields are present and the maths works.
- 🟡 **Yellow:** something is missing or unclear, such as a missing field, a future date or low AI confidence.
- 🔴 **Red:** line items don't match the subtotal, subtotal plus tax doesn't match the total, or the invoice is a possible duplicate.

Every status comes with plain-language reasons. The clerk can edit any field, and the data is checked again when they click Approve. Approved invoices are saved in a SQLite database, which is used for duplicate detection.

**Design choice:** the AI only reads the invoice. The safety decision is made by simple code that can be tested, because an AI can be confidently wrong.

**Tech:** FastAPI (Python), SQLite, Google Gemini API, plain HTML, CSS and JavaScript.

**How to run it**

1. Get a free API key at https://aistudio.google.com/apikey
2. Inside the `Backend` folder, create a file named `.env` with:
   ```
   GEMINI_API_KEY=your-key-here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
3. Start the backend:
   ```
   cd Backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn main:app --reload --port 8000
   ```
4. In a second terminal, start the frontend:
   ```
   cd Frontend
   python -m http.server 5500
   ```
5. Open http://localhost:5500 and upload a file from the `sample-invoices` folder.

## How I checked it works
I tested 5 invoices, including a blurry, tilted scan, and compared every extracted field with the original file. The results are in [VERIFICATION_LOG.md](VERIFICATION_LOG.md), and screenshots are in the `screenshots` folder.

**Known limits:**
- "Approve anyway" can push a duplicate through, and the tool does not record who did it or why.
- A blurry scan can still come out green if the AI reads it correctly.
- A missing due date is not flagged.
- Duplicate warnings repeat when the same invoice has been saved several times.
- No login, no audit trail, and no support for multi-page files or several invoices in one file.
- The free Gemini tier may use uploaded data, so this version is for dummy data only.
- The tool is not deployed publicly. I have recorded a demo video instead.

## How I used AI tools
- **Claude** helped me plan the steps and write the first version of the code. I ran it, found the problems and fixed them with its help.
- **Google Gemini** is the AI inside the app that reads the invoices. I first used Claude's API, but it needs paid credits, so I switched to Gemini's free tier.
- I uploaded every test invoice myself and checked the results against the original files.

## What I'd do next with more time
- Require a reason and a user name for every override, and keep an audit log.
- Treat blurry or low-confidence scans as yellow.
- Flag a missing due date.
- Show one clear duplicate message instead of repeating it.
- Add logins and roles, support for multi-page PDFs, and export to the payment system.
- Use a private AI deployment that suits public-sector data.
- Deploy the tool publicly.

## Demo: https://drive.google.com/file/d/1-iyJF__ZRkz9z9mUrfdCx7tGsQeynRY8/view?usp=sharing