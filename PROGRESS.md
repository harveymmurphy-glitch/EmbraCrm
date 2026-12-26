# PROGRESS

## RESUME HERE

- Task: T03, the CRM in the product. The owner said yes to Frappe CRM on 2026-12-26 and asked that CRM and ERP be separate tools which work alone or together, without complicating things, and that the CRM fit home care with the greatest ease of use and data protection. That is T03, then T07, then T04a. Approved so far: T01, T02a and US1. T02b has an approved spec and nothing built.
- T03 is built, and every finding of its audits is in. T07 is built on the branch `t07-packs`, which holds `main` as well, with the findings of its first audit. How the CRM works inside is in docs/engine.md.
- Exact next action: on this branch: one fresh auditor checks two things on `t07-packs`: the last 3 fixes of T03 (docs/log.md, "a check of the seven fixes") and the packs as a whole. Then fix what blocks, `dev/test.sh`, `dev/test_setup.sh`, `dev/walk.py`, the tag T03-approved, bring T07 onto main, test again, the tag T07-approved. Then T04a: docs/tasks/T04a.md is a draft, its spec needs an audit.
- The owner's copy: he wants every file on his PC as well, in the git clone `C:\CRM-ERP`. Bring it up to date after every push, with the steps in docs/log.md under "The owner's copy". When the folder isn't connected to the session, ask him to press Pull there.
- Last approved: T02a-approved and US1-approved, both on the commit "T02a and US1 approved" of 2026-12-26. Nothing is half-done since then; T02b has only its spec.
- Commands to start the system and run the tests: `dev/setup.sh` (about 11 minutes the first time, 1 to 2 after that), `dev/test.sh` (about 15 minutes, most of it the company commands), then `python3 dev/walk.py` for what only a browser shows (4 minutes, needs Playwright and Chrome); when `dev/` changes also `dev/test_setup.sh`. If Docker is not running in a cloud sandbox: `dockerd > /tmp/dockerd.log 2>&1 &`.
- Last test run, 2026-12-26 18:20, on this commit: the tests of both tools (`equip_core.tests.test_tools`), exit 0, 9 steps and 8 brand tests; `dev/walk.py`, exit 0, 13 checks. The complete `dev/test.sh` passed last on an earlier state of T03 of that morning, `dev/test_setup.sh` on 9a0e9f9.
- Last audit, 2026-12-26: T03, a check of the seven fixes by a separate agent: they are right, and three new findings, built in since and not audited yet. T07, first audit of the result by a separate agent: rejected, 3 findings, built in, not audited yet.

## WAITING ON ME

- Since 2026-12-26: his approval of the rest of docs/blueprint/7-crm-first.md and its decisions 2 to 4: size of the first customers, where the support team sits, a price floor.
- For T09: an account with a texting company such as Twilio, and its registration with the American carriers. It replaces the WhatsApp Business account, which is no longer needed.
- Since 2026-12-25: an API account for the product's AI, with a low spending limit (needed at T10).
- Since 2026-12-25: the name of a stand-in who will learn to restore a company alone (needed at T15).
- Before the first customer: a US lawyer's check of the open-source licences, of the agreement on health data (HIPAA) and of the privacy law.
- Since 2026-12-26: making the repository private: on GitHub under Settings, General, Danger Zone, Change visibility. A session isn't allowed to do it. The Claude GitHub App is on this repository now, so the AI should keep its access. If a new session can't read the repository: switch back, and add EmbraCrm to Claude's app under https://github.com/settings/installations. On the same page stands Vercel's app: it can read and write this repository, and nothing here needs it. He can take it off.

## GATES

- Demand: open. Blocks the offline field app (T22).
- CRM edition: open. Blocks stage 2.
- Service edition: open. Blocks stage 3.
- ERP edition: open. Blocks stage 4.
- Factory and trade packs: open. Blocks stage 5.

## TASK BOARD

Stage 1, CRM, in the order of docs/blueprint/7-crm-first.md. India's words in task names are replaced by part 6.

- T01 done: Learn the framework; repository, tests, environments
- US1 done: The system for the United States (added 2026-12-25)
- US2 done: What takes India's place: docs/blueprint/6-united-states.md. The rest of it became part 7
- T02 doing: New-customer set-up. T02a done: create, back up, restore and prove one company. T02b and T02c below
- Step 1, something to show
  - T03 doing: CRM and ERP as separate tools of one product, alone or together; our brand on every page
  - T07 todo: Leads and pipeline as two packs of data: warehouse, home care
- Step 2, easy to use
  - T06 todo: Companies, contacts, duplicates, Excel import
  - T08 todo: Services and rates, a short quote form, approvals
  - T14 todo: Help, onboarding, first-day tour; five strangers try three tasks
- Step 3, safe enough for real data
  - T04 todo: Roles, two-step sign-in, support door, health fields covered, log of looks, secrets
  - T02b doing (spec approved, nothing built): automatic backups, second store, monthly proofs, outside monitoring
  - T02c todo: production recipe, outside calls forbidden, updates within 7 days, runbook
  - T05 todo: Privacy: health data agreement, consent, export, erasure, supplier list
  - T13 todo: Security test and fixes
  - T15 todo: Breach runbook and a trained stand-in
  - T16 todo: Leak tests for caches and router, restricted keys
- Step 4, in daily use
  - T09 todo: Email, then calls and texts in one timeline
  - T17 todo: CRM pilot feedback
- After the pilots
  - T10 todo: AI gateway: scope, limits, approvals, log, cost cap
  - T11 todo: AI capture and drafting
  - T12 todo: Contracts with renewal reminders, basic jobs

Stage 2, Service

- T18 todo: Job stages, timesheets, expenses, labour rates
- T19 todo: Tickets, service levels, warranty and contract cover
- T20 todo: Preventive visits, contract billing, renewals
- T21 todo: Dispatch board with skills
- T22 todo: Offline field app and job certificate
- T23 todo: Two-way Tally program: signed, updated, daily matching
- T24 todo: Job margin: quoted, committed, actual
- T25 todo: Dashboards and KPIs
- T26 todo: E-sign and payment links
- T27 todo: Subscriptions and admin console
- T28 todo: Full penetration test and fixes
- T29 todo: Pack: equipment sales and service
- T30 todo: Commitments register and opening job costs
- T31 todo: Job code in Tally, one source per cost
- T32 todo: Warnings: stalled deals, slow replies, lapsing contracts, margin
- T33 todo: API keys, limits, versioning
- T34 todo: Expense claims from the engine’s HR app
- T35 todo: Service pilot feedback

Stage 3, ERP

- T36 todo: Stock, purchasing and orders: set-up, screens, permissions
- T37 todo: GST invoicing, e-invoice, e-way bill, return data
- T38 todo: Advances, retention, measured bills, TDS
- T39 todo: Books: ledger set-up, bank matching, statements, year-end rehearsal
- T40 todo: Maker and checker, period lock, edit log
- T41 todo: Cut-over kit from Tally
- T42 todo: Van and site stock rule, refused-parts queue
- T43 todo: Work in progress and cost to complete
- T44 todo: Customer portal
- T45 todo: Email and calendar sync
- T46 todo: Subcontractor bills, guarantees, returns, warranty claims
- T47 todo: Supplier bill and receipt capture
- T48 todo: Assets, budgets, several companies: set-up
- T49 todo: Labour journal to the ledger
- T50 todo: Off-server log of changed ledger and stock rows
- T51 todo: Site returns, certificates, deadline alert
- T52 todo: Finance pilot feedback

Stage 4, Packs

- T53 todo: BOM-based estimating
- T54 todo: Work-order and shop-floor screens
- T55 todo: Quality, job work, export papers
- T56 todo: Pack: make to order
- T57 todo: Distribution: price lists, credit hold, reorder, rep app
- T58 todo: Barcode warehouse app
- T59 todo: Rental: calendar, hire terms, deposits, condition photos
- T60 todo: Factory and distributor pilots

Stage 5, Agents, Gulf

- T61 todo: Four agents: collections, purchasing, dispatch, month-end
- T62 todo: Plain-language questions, forecasts, what-if tests
- T63 todo: Campaigns, targets, commission, dealers
- T64 todo: HR set-up and payroll export
- T65 todo: The Emirates: server there, Arabic, VAT, e-invoicing. The owner wants it right after the United States
- T66 todo: Set-up by description, live job view, agent endpoint
- T67 todo: Deliveries, transporters, proof of delivery

## KNOWN PROBLEMS

- 33 JavaScript packages of ERPNext's `islands` folder have no lock file upstream, so they are resolved at build time, not pinned.
- `git cherry-pick` skips the commit hook by git's own design.
- Tags can't be pushed from the cloud workspace (403). Approved commits: T01 = 15d7041; T02a and US1 = see "Last approved".
- Before any customer gets the role System Manager (T04): the engine lets it run any function as a scheduled job, and so reach other companies' queues. See the end of docs/tasks/T02a-findings.md.
- Raise `__version__` in equip_core/__init__.py whenever our app gains data (forms, fields, patches), or a restore won't migrate an older backup. T02c will enforce it.
- For T02c, the production recipe: `/files` as attachments or under the browser rule, and the engine's cube picture; a trade's words after an update of the engine; clients' names stay out of the web server's log; the walk through the pages by hand after every update (test 5 of T03).
- For T06: phone numbers written differently are different people; an import of a person whose name is taken is refused with the question; merging two organizations that both have a customer leaves one customer without an organization, so merge the customers first; somebody known by the last name only isn't recognized.
- For T08: a quote for the second person of one name says "(2)". For T09: the invitation email, the browser tab of the calendar and the name of the installable app say "Frappe CRM".
- Known and left from T03's audits: a customer's administrator can switch on the CRM's own `create_customer_on_status_change` and gets two customers per won deal; a salesperson can empty an organization's customer through the API; someone who calls privately from a firm's contact lands with the firm unless a client is named.
