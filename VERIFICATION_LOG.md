# Verification Log

How I checked: I made 5 test invoices (4 clean PDFs and 1 messy scan), uploaded each one, and compared every extracted field against the original PDF by eye.


| 1 | 01_clean_invoice.pdf | A perfect invoice | Green, all fields correct | Green. Vendor, number INV-20418, dates, 2 line items, subtotal 321, tax 64.20, total 385.20 all correct | Nothing | Compared each field with the PDF |
| 2 | 02_duplicate_of_01.pdf | The same invoice sent twice | Red, duplicate | Red with "Possible DUPLICATE" messages | The same warning appeared several times when the invoice had been saved more than once, which is noisy. Also "Approve anyway" lets a duplicate through with no record of why | Approved invoice 1 first, then uploaded the copy |
| 3 | 03_wrong_maths.pdf | Line items add to 1200, subtotal says 1250 | Red, maths mismatch | Red: line items add up to 1200.00 but subtotal says 1250.00 | Nothing | Added the line items by hand |
| 4 | 04_missing_invoice_number.pdf | No invoice number, no due date | Yellow | Yellow: "Invoice number is missing", field highlighted | A missing due date is not flagged, only a missing invoice number is | Looked at the PDF: there is no number on it |
| 5 | 05_messy_scan.pdf | Tilted, blurry, noisy scan | Fields read correctly, ideally yellow | All fields read correctly (HS-7781, 2026-12-02, total 176.40). The AI noted "image is slightly blurry and angled" | The result was GREEN even though the AI said the scan was blurry. The note is only shown as information, so blur does not trigger a warning | Checked every number against the original file |

## Other things I found
- The first AI model name I used (gemini-2.5-flash) was no longer available to new users. I changed it to gemini-3.5-flash-lite.
- The clerk can edit fields and the tool re-checks the edited data when they click Approve. I tested this by changing the total of the clean invoice, and it turned red.

## What I would test next
- A real phone photo, a handwritten invoice, an invoice in another language, a multi-page PDF, and a file that is not an invoice.
