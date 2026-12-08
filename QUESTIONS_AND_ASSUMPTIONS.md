# Questions & Assumptions

## Questions I would ask the council

| 1 | What counts as a duplicate? Same vendor + invoice number only, or also same amount and date? | Last month an invoice was paid twice, so the rule must match how it really happened. | Duplicate = same vendor + same invoice number, OR same vendor + same date + same total. Both are blocked (red). |
| 2 | If a clerk overrides a duplicate warning, should the system record who did it and why? | An override is a payment risk and needs an audit trail. | Overrides are allowed with an "Approve anyway" button. No reason or user is recorded yet (known limit). |
| 3 | Is a duplicate checked per vendor only, or across all vendors? | Vendors can reuse invoice numbers like "001". | Per vendor only. |
| 4 | Which currencies and tax types (VAT, GST) appear? Are there tax-exempt suppliers? | The maths check depends on how tax is shown. | Any currency is accepted and not converted. Tax is read as printed. Missing tax counts as 0. |
| 5 | Are there approval limits (for example, over a set amount needs a manager)? | High-value invoices may need a second person. | No limits. Every invoice is handled the same way. |
| 6 | Can invoice data be sent to a cloud AI service? Where must data be stored? | Public-sector data may have residency and privacy rules. | Only dummy invoices are used. A real deployment would need a paid, private AI tier and a data agreement. |
| 7 | What file types and sizes arrive? Multi-page PDFs? Several invoices in one file? | This affects reading accuracy. | PDF, PNG, JPG, WEBP up to 10 MB, one invoice per file. |
| 8 | What format does the payment system accept? Is there an import file or API? | The output must fit the next system. | None assumed. The tool only shows and stores the data. |
| 9 | Who uses it, and do they need logins and roles? | Needed for audit trails and permissions. | A single user with no login. |
| 10 | What accuracy is acceptable, and what is the cost of a wrong approval versus a slow review? | It sets how cautious the tool should be. | Be cautious: anything doubtful goes to a human. |

## Question I actually sent to SmartDocs
> "If a clerk overrides a duplicate warning, should the system record who did it and why? And should duplicates be matched per vendor only, or across all vendors?"

Their reply: **[paste their reply here, or write "No reply yet"]**

## Other assumptions
- Dates are read as YYYY-MM-DD. Invoice dates in the future are flagged yellow.
- Amounts are compared with a tolerance of 0.02 to allow for rounding.
- The AI is never trusted for the safety decision. Code does the checking.
- Only approved invoices are used for duplicate detection.