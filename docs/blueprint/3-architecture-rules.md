# Architecture rules

Build to these rules. Each one closes a failure that a reviewer found in an earlier draft.

## Who owns each record

| Record | CRM edition | Service edition | ERP edition |
| --- | --- | --- | --- |
| Customers | Imported from Tally, then yours | Yours, new ones sent to Tally | Yours |
| Sites, machines, quotes, contracts | Yours | Yours | Yours |
| Items and costs | Imported from Tally, dated | Tally, read daily | Yours |
| Jobs, visits, timesheets, parts used | Basic job list | Yours | Yours |
| Expenses | Not covered | Approved in yours, posted in Tally with the job code | Yours |
| Purchase bills | Tally | Tally, tagged with the job code | Yours |
| Orders placed but not billed | Not covered | Yours, as a register | Yours, as purchase orders |
| Stock | Tally | Tally, with job issues sent to it | Yours |
| Invoices and credit notes | Tally | Tally, read daily | Yours |
| Receipts | Tally | Tally; payment-link receipts sent to it | Yours |
| Ledger and tax returns | Tally | Tally | Yours |

During the two parallel month-ends your system issues the invoices. Tally receives copies for comparison.

## Job margin

- Materials bought for one job, and subcontractors, come from Tally bills tagged with the job code, held as a Tally cost centre. Parts taken from stock or a van are costed at Tally’s daily item cost, and the stock issue is sent to Tally. Labour comes from timesheets at a set cost rate. Expenses come from the app.
- Each cost enters by one route only, so nothing counts twice. Until the ERP edition Tally holds the ledger. The engine’s HR app posts every approved expense claim to its own ledger, so your app must override that, with a test.
- Untagged costs appear in a list on the job screen. They are never hidden.
- Jobs already running start with their cost to date.

## Stock and ledger

- Stock and ledger change together, through the engine only. Corrections are new entries.
- When a late entry changes old costs, the engine rewrites its own rows. Copy the old and new rows to a log outside the server and keep it eight years.
- Your app stores the date something happened, because the engine keeps only a posting date. An entry that falls in a closed period posts in the open one and shows both dates.
- Warehouse stock can’t go below zero. A van may run short for a short time. The engine allows negatives only per item or for a whole company, so you build this rule. Refused parts wait in a queue for a person.
- Timesheet cost reaches the ledger through a labour journal, or work in progress will be wrong.
- Every day, prove that stock equals its movements, that customer and supplier balances equal their control accounts, and that totals match Tally while Tally is in use.

## Invoices and tax

- The server numbers invoices per GSTIN and year. Each invoice is pending, registered, failed or cancelled.
- Business-to-business invoices from a company above the e-invoicing line carry a government reference. Consumer invoices don’t.
- The India Compliance app registers e-invoices through its vendor’s paid gateway. We did not check its price, so get one before you quote the ERP edition. Alert before the credits run out.
- Tax rates are dated, so an old invoice keeps its old rate.
- An accountant writes the expected results for GST, TDS, advances, retention and rounding before the code is written.
- Have the accountant confirm these points, which we did not check at source: the 24-hour cancellation window, the 30-day reporting limit, GST on service advances, the 45-day small-supplier rule (15 days without a written agreement), eight-year retention and daily backups of the books in India.

## Controls against fraud and error

- Whoever raises a purchase, write-off, credit note or bank change can’t approve it. The engine allows self-approval by default, so switch that off.
- Supplier bank details and reopening a period need a second approval.
- Switch on the engine’s audit trail and immutable ledger. That trail covers the books only. Changes to items, customers, suppliers and bank accounts are logged by default, so make sure nobody can switch that off. Leads, quotes, jobs, timesheets and visits have no change log, so add one in the edition where each first appears.
- Block the bulk-delete tool. Never give a customer the System Manager role.
- A privacy erasure request never touches the books.

## Tally link

- It runs from the Service edition onward. The CRM edition imports items and customers from a Tally export and shows the date of that export.
- It is a signed Windows program that updates itself, with one key per company.
- It writes only a fixed list of record types, and raises an alert when it goes silent.
- It compares counts and values every day and explains every difference.

## Field app

- It works without signal. If two people change the same thing, the server decides and queues the conflict for a person.
- Offline it issues a job certificate with photos and a signature, never a tax invoice.
- Phones are encrypted and can be wiped.
- The sync interface is versioned, so an old phone keeps working after an update.

## AI gateway

- A run sees only the customer in that conversation. The customer’s own database enforces this.
- After reading outside text, a run can’t send messages or change prices, credit limits or bank details. It can only propose.
- The approver sees the exact change, before and after. Only low-risk fields accept on their own.
- The model never writes database queries and never posts to the ledger.
- Each customer has a cost cap and an off switch. Capture still works when the AI is down.
- Personal data is masked where the task allows it. Every supplier that receives data is listed: AI, speech to text, messaging and the e-invoice gateway.

## Links to other services

- Every outgoing call carries a key, so a retry can’t repeat it. Before retrying, ask the other side what happened. If a WhatsApp send is uncertain, hold it for a person.
- Drop duplicate incoming messages.
- Alert on stuck queues, rejected e-invoices and undelivered messages.
- A sent message can’t be undone, so sending always needs a rule or a person.

## Isolation and shared services

- Each customer company has its own database and its own backups.
- Companies on one server still share running processes. Caches, the message router and field sync therefore get a leak test on every build, along with screens, background work, files, search, reports and AI.
- The AI gateway holds short-lived, limited keys. It never holds a master key for every company.
- Limit each customer’s heavy reports and API calls, so one can’t slow the rest.

## Security and recovery

- Two-step sign-in, a secrets vault, and support access that expires and needs the customer’s approval.
- Audit copies are stored where nobody can alter them.
- Lose at most 15 minutes of data and be back within 4 hours. Test a single-company restore, files included, every month. Keep one locked backup copy in a separate account.
- Before the first pilot, name a stand-in who has restored a company alone. From the ERP edition, a second engineer reviews tax, ledger and security code.
- Keep a breach runbook. Have a lawyer confirm the reporting times for the privacy law and for CERT-In.

## Upgrades

- Pin the stable release, version 16. Take security patches every month, on a test company first.
- Budget four weeks a year for patches, upgrades and server care.
- Run a load test before the tenth customer.

## Licence hygiene

- Phone, browser and Windows programs contain no ERPNext code.
- Keep server scripts switched off. One switch covers the whole server.
- Frappe CRM and the Saudi tax app use the stricter AGPL licence. Don’t mix their code into yours.
