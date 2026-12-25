# PROGRESS

## RESUME HERE

- Task: T02a (commands to create, back up, restore and prove one customer company), from the spec docs/tasks/T02a.md. Status: last audit agreed by the owner on 2026-12-25. It works, every test passes, and all findings of four audit rounds are fixed. Done in it: code in equip_core/company.py and equip_core/commands.py, tests in equip_core/tests/test_company.py. T02b (schedule, outside monitoring, production recipe, runbook) comes after it.
- The market changed: the owner wrote on 2026-12-25 "we need to make this program for US, not for India". What that means for each task is worked out in US1 and US2 on the task board. Until US2 is approved, start no task that depends on tax, Tally, WhatsApp, Hindi, prices or law.
- Exact next action: wait for the three auditors of T02a (the last audit; spec, breaker, security; they work on `git diff ab9a357..HEAD -- .gitattributes equip_core dev docs/tasks/T02a.md` in /tmp/audit) and the auditor of the draft spec docs/tasks/T02b.md. The owner's terms: T02a is approved unless the audit finds lost data, leaked data or a company that goes down; missing tests go on a list in docs/tasks/T02a-findings.md. Then tag T02a-approved and do US1: docs/tasks/US1.md.
- The owner's copy: he wants every file on his PC as well, in the git clone `C:\CRM-ERP`. Bring it up to date after every push, with the steps in docs/log.md under "The owner's copy". When the folder isn't connected to the session, ask him to press Pull there.
- Last approved tag: T01-approved (15d7041). Half-done since then: all of T02a.
- Commands to start the system and run the tests: `dev/setup.sh` (about 11 minutes the first time, 1 to 2 after that), `dev/test.sh` (about 8 minutes, most of it the company commands); when `dev/` changes also `dev/test_setup.sh`. If Docker is not running in a cloud sandbox: `dockerd > /tmp/dockerd.log 2>&1 &`.
- Last test run, 2026-12-25, in a fresh clone on another machine: on 67799fe `dev/setup.sh` took 9 minutes and `dev/test.sh` passed (12 hook cases, 8 company steps, 6 environment tests). `dev/test_setup.sh` passed on dd9ad89; since then only `.gitattributes` and one hook case changed in what it tests. In checks outside the repository about 70 behaviours of company.py were taken away one at a time, each on the code of that moment; the tests notice every one, some only after they were sharpened.
- Last audit: T02a round 4, four separate agents, 2026-12-25: lean code approved, spec, breaker and security rejected. Last approval: T01, separate agent, round 3, 2026-12-25.

## WAITING ON ME

- Since 2026-12-25: a WhatsApp Business account with a test number (needed at T09, approval can take 2.5 weeks).
- Since 2026-12-25: an API account for the product's AI, with a low spending limit (needed at T10).
- Since 2026-12-25: the name of a stand-in who will learn to restore a company alone (needed at T15).
- Before the first customer: a US lawyer's check of the open-source licences and the privacy law.
- Since 2026-12-25: does he want the repository public? Told on 2026-12-25: competitors can read it and probably reuse it, and no licence forces it to be public.
- Since 2026-12-25: are the buyers still equipment companies with 15 to 75 staff, now in the United States? Assumed yes, and he was told so.

## GATES

- Demand: open. Blocks the offline field app (T22).
- CRM edition: open. Blocks stage 2.
- Service edition: open. Blocks stage 3.
- ERP edition: open. Blocks stage 4.
- Factory and trade packs: open. Blocks stage 5.

## TASK BOARD

Stage 1, CRM

- T01 done: Learn the framework; repository, tests, environments
- US1 todo: The system for the United States: India Compliance out; country, dollars, accounts, year and time zone in (added 2026-12-25)
- US2 todo: The US version of the blueprint: what changes in tax, books link, messages, law, prices, competitors and in which tasks (added 2026-12-25; the owner approves it)
- T02 doing: New-customer set-up: one database each, backups, tested restore, monitoring
  - T02a in audit: commands to create, back up, restore and prove one company
  - T02b todo: schedule, outside monitoring, production recipe, runbook
- T03 todo: App shell and design system
- T04 todo: Roles, two-step sign-in, support-access rules, secrets
- T05 todo: Privacy: consent, export, erasure, supplier list
- T06 todo: Companies, contacts, sites, equipment, duplicates, Excel import
- T07 todo: Leads, pipeline, visits, lead sources
- T08 todo: Items with cost and HSN, site survey, quotes and approvals
- T09 todo: WhatsApp inbox and call log
- T10 todo: AI gateway: scope, limits, approvals, log, cost cap
- T11 todo: AI capture and drafting
- T12 todo: Basic jobs and service contracts with reminders
- T13 todo: Security test and fixes
- T14 todo: Hindi and English, help, onboarding
- T15 todo: Breach runbook and a trained stand-in
- T16 todo: Leak tests for caches and router, restricted keys
- T17 todo: CRM pilot feedback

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
- T65 todo: Gulf: Arabic, UAE provider, Saudi rules
- T66 todo: Set-up by description, live job view, agent endpoint
- T67 todo: Deliveries, transporters, proof of delivery

## KNOWN PROBLEMS

- 33 JavaScript packages of ERPNext's `islands` folder have no lock file upstream, so they are resolved at build time, not pinned.
- `git cherry-pick` skips the commit hook by git's own design.
- Tags can't be pushed from the cloud workspace (403). Approved commits: T01 = 15d7041.
