# Feature list

Editions: **C** CRM, **S** Service, **E** ERP, **T** factory and trade packs, **A** agents, analytics and Gulf.

**Engine** means a matching document type exists in the stable ERPNext 16, India Compliance, Frappe or HR code, checked on 24 December 2026. It still needs set-up, your own screens and testing. **Build** means you write it. **Both** means the engine holds the record and you add the working part.

## CRM

| Area | Features | Edition | From |
| --- | --- | --- | --- |
| Lead capture | Web forms, WhatsApp, missed calls, email, IndiaMART, Meta and Google lead ads, card and QR scan, Excel import, duplicate check, source | C | Build |
| Lead handling | Routing by area, product and load; response timer; qualification checklist; lost reasons; reminders | C | Both |
| Companies and people | Groups, sites, decision roles, GSTIN check, tags | C | Both |
| Machines at each site | Make, model, serial number, warranty dates, photos, manuals, history | C | Both |
| Items | Items, services, spares, cost with its date, HSN and SAC codes, price lists, kits | C | Engine |
| Site survey | Checklist by trade, photos, measurements, sketch, load details | C | Build |
| Quotes | Kits, options, margin floor, versions, terms library, approval by discount, PDF, view tracking | C | Both |
| Pipeline | Several pipelines, exit rules, value and margin, next step, competitors, win and loss | C | Both |
| Activities | Tasks, visits with location, calls, meetings, voice notes | C | Both |
| Conversations | Shared WhatsApp inbox, call log, recording with consent | C | Build |
| Basic jobs and contracts | Job list with status and dates, contract list, renewal reminders | C | Both |
| E-sign and payment links | Quote and contract signature, payment request | S | Both |
| Tickets | From WhatsApp, email, phone or a QR code on the machine; service levels; warranty and contract check; satisfaction score | S | Both |
| Service contracts | Cover, preventive visits, billing schedule, price escalation, renewals | S | Both |
| Dispatch | Board, skills and certificates, area, map, capacity | S | Build |
| Field app | Works offline; checklists, photos, parts used, meter readings, time, travel, expenses, signature, job certificate | S | Build |
| Credit status | Balance and overdue from Tally shown on the quote and the job | S | Build |
| Customer portal | Approve quotes, pay, raise requests, see machine history, reorder | E | Build |
| Email and calendar | Two-way Google and Microsoft sync, meeting booking | E | Both |
| Campaigns | Segments, WhatsApp and email with opt-in, trade fairs, referrals, follow-up sequences, lead scoring | A | Both |
| Sales performance | Targets, territories, forecast, commission, visit plans | A | Both |
| Dealers | Dealer price lists, deal registration, schemes and claims, stock view | A | Both |
| Account growth | Reorder prediction, cross-sell from installed machines, renewal risk | A | Build |

## ERP

| Area | Features | Edition | From |
| --- | --- | --- | --- |
| Jobs | Stages, tasks, timesheets, labour cost rates, subcontractors, variations, site diary, opening cost for running jobs | S | Both |
| Expenses | Claims with photo, approval and job code, posted in Tally until the ERP edition | S | Both |
| Job margin | Quoted, committed and actual cost, daily; stock parts costed from Tally; one route per cost; untagged costs listed; alert when margin slips | S | Build |
| Tally link | Customers, job codes, expenses and stock issues sent; items, invoices, receipts, purchases and stock levels read back; daily matching report | S | Build |
| Stock | Warehouses, sites, serials, batches, reservations, transfers, counts, FIFO and moving average, reorder levels, revaluation of late entries | E | Engine |
| Van stock | Short-term shortage rule, refused-parts queue | E | Build |
| Purchasing | Requisitions, RFQ, quote comparison, order approval, receipt with photo, three-way match, landed cost, returns, supplier rating | E | Engine |
| Orders and delivery | Orders, part deliveries, challans, credit limits with order hold, customer returns | E | Engine |
| Returns from site | Unused material back from a job, with its cost | E | Build |
| Billing | GST invoice, credit and debit notes, advances with GST on services, measured and milestone bills, retention with release dates, recurring bills, several GSTINs, dated tax rates | E | Both |
| E-invoice and e-way bill | Registration, cancellation, retry, status on every invoice | E | Engine |
| E-invoice deadline alert | Warning before the reporting limit | E | Build |
| Ledger | Chart of accounts, posting rules, cost centres, period lock, currencies and exchange differences, rounding, year-end close | E | Engine |
| Edit log | Engine trail switched on for the books, and a copy of changed ledger rows | E | Both |
| Receivables and payables | Ageing net of retention and TDS, reminders, statements, small-supplier due dates | E | Both |
| Bank | Statement import, matching, cheques, bank guarantees | E | Engine |
| Tax | TDS and TCS, GSTR-1 and 3B data, matching purchases with GSTR-2B | E | Engine |
| Assets and budgets | Asset register, depreciation, budgets, several companies | E | Engine |
| Work in progress | Labour journal, cost to complete, revenue policy per job type | E | Build |
| Controls | Maker and checker, approval limits, second approval for bank details, write-offs and reopening a period | E | Both |
| Cut-over kit | Stock count agreed to Tally, open orders, each live job’s billing, advances, retention and cost to date | E | Both |
| Subcontract and warranty | Subcontractor bills, customer-supplied material, supplier warranty claims | E | Both |
| Factory | Multi-level BOM, revisions, routing, work orders, job cards, planning, capacity, scrap, downtime | T | Engine |
| Estimating | Quote from a BOM, material and labour rates, copy from past jobs | T | Build |
| Quality and job work | Checks at receipt, process and dispatch; non-conformance; job work with ITC-04 data | T | Engine |
| Certificates | Test, material and calibration certificates | T | Build |
| Distribution | Price lists by customer, schemes, credit hold, reorder suggestions, sales-rep app | T | Both |
| Warehouse | Barcode app, putaway, pick lists | T | Both |
| Rental | Calendar, hire terms, minimum hire, off-hire, deposits, condition photos, damage bills | T | Build |
| Export papers | Packing list, shipping documents | T | Both |
| People | Attendance, shifts, leave, payroll | A | Engine |
| Deliveries | Delivery planning, transporters, freight, proof of delivery | A | Both |
| Gulf pack | Arabic, UAE VAT and e-invoicing through an accredited provider, Saudi e-invoicing, three-decimal currencies | A | Both |

## AI

| Area | Features | Edition | From |
| --- | --- | --- | --- |
| Controls | Scope per conversation, money limits, approvals with before and after, log, cost cap, off switch, test suite | C | Build |
| Capture | Voice note to visit report, message to lead or ticket, card and nameplate photo to record | C | Build |
| Draft | Follow-ups, quotes from an email or a bill of quantities | C | Build |
| Warn | Stalled deal, slow reply, contract about to lapse, margin slipping | S | Build |
| Receipts and bills | Photo to goods receipt, supplier bill to draft purchase invoice, duplicate-bill check | E | Build |
| Answer | Questions in plain language, answered from fixed, tested queries | A | Build |
| Predict | Cash flow, demand, reorder, machine failure, what-if tests | A | Build |
| Act | Collections, purchasing, dispatch and month-end agents, each with approval | A | Build |
| Set-up by description | Describe the process; the system proposes fields, forms and steps for approval | A | Build |
| Agent endpoint | Another company’s AI can ask for quotes, order status and documents, within limits | A | Build |

## Platform

| Area | Features | Edition | From |
| --- | --- | --- | --- |
| Access | Roles, record and field permissions, two-step sign-in, sign-in with Google or Microsoft, expiring support access | C | Both |
| Data | One database per company, backups, single-company restore, full export, Excel import | C | Both |
| Privacy | Consent, notice, export and erasure requests, recordings included, supplier list, breach runbook | C | Both |
| Customisation | Custom fields, forms, workflows, print templates, assignment rules | C | Engine |
| Languages | English and Hindi in C; Arabic, right to left, in A | C, A | Both |
| Reports | Dashboards, report builder, scheduled reports, drill to document | S | Engine |
| API | REST API, webhooks, keys with limits, versioning | S | Both |
| Admin console | Subscriptions, customer health, version control, alerts | S | Build |
| Change log | Who changed what on leads and quotes in C, then on jobs, timesheets and visits in S | C, S | Build |

## Metrics on screen

- **Sales:** response time, lead to quote rate, quote turnaround, win rate, margin at quote, sales cycle, pipeline cover, discount leakage, forecast accuracy.
- **Service:** first-time fix, jobs per technician per day, service-level hits, repeat visits, contract renewal rate, revenue per machine.
- **Operations:** job margin quoted against actual, on-time and complete delivery, stock turns, stock accuracy, dead stock, supplier on-time rate, purchase price variance, scrap, machine use.
- **Money:** days sales outstanding, overdue net of retention, days payable, cash conversion cycle, work-in-progress age, days to close the month.
