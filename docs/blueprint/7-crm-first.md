# The CRM first, for warehouses and home care

Status: DRAFT of 26 December 2026. It rests on the owner's words of that day, kept in docs/log.md. He approved Frappe CRM and asked for CRM and ERP as separate tools the same day; the rest waits for his approval. Once approved, it wins wherever it contradicts parts 1 to 6. Part 6 keeps the American tax and law facts.

Marks: (k) is general knowledge, not looked up. (e) is an estimate. The rest was tried on our own system on 26 December or carries its source. A lawyer confirms everything about law and licences.

## Who buys

**Warehouses that store and ship for other companies.** They sell space and work, so they have leads, rate quotes, contracts and renewals. A warehouse that only keeps its own firm's goods sells nothing: it needs stock software, and becomes a buyer with the ERP edition.

**Home care agencies.** Families call, hospitals and doctors refer. They need the road from the first call to the first day of care, and a view of which partner sends them whom. Rosters, visits, care plans and billing come later, with the Service edition.

**How big.** Big companies ask for a SOC 2 report, single sign-on, insurance and a seller registered in their country (k). None of it exists yet. So start with firms of about 10 to 100 staff (e). Each of those papers opens the next size.

**Where.** The United States first, then the Emirates.

## Which CRM

Nothing ready-made turned up for either trade, only other software: [Marley Health](https://github.com/earthians/marley) (GPLv3) runs clinics and hospitals on our engine and may help later with care plans; [OpenBoxes](https://github.com/openboxes/openboxes) (Eclipse) and [GreaterWMS](https://github.com/GreaterWMS/GreaterWMS) (Apache) manage stock. So we take a good general CRM and add one pack of data for each trade. Licences and dates below were read in the projects themselves; all of them changed within the last five weeks.

| CRM | Licence | What it means for us |
| --- | --- | --- |
| [Frappe CRM](https://github.com/frappe/crm) 16.10 | AGPLv3 | Runs inside our engine: one sign-in, one database, one backup with quotes and stock |
| Own screens on ERPNext's CRM, with [frappe-ui](https://github.com/frappe/frappe-ui) | MIT | No licence question. We write and keep up everything ourselves: months, not weeks (e) |
| [Krayin](https://github.com/krayin/laravel-crm), [Atomic CRM](https://github.com/marmelab/atomic-crm), [NextCRM](https://github.com/pdovhomilja/nextcrm-app) | MIT | Another technology: a second system with its own sign-in and backup beside the ERP. The work so far would start again |
| [Corteza](https://github.com/cortezaproject/corteza) | Apache 2.0 | The same, and more a building kit than a finished CRM |
| [Twenty](https://github.com/twentyhq/twenty), [EspoCRM](https://github.com/espocrm/espocrm), [SuiteCRM](https://github.com/SuiteCRM/SuiteCRM-Core), [IDURAR](https://github.com/idurar/idurar-erp-crm) | AGPLv3 | The licence of the first row without its advantages |

**Chosen: Frappe CRM, unchanged, set up by data only.** The owner made one exception to his rule "Never AGPL" for it on 26 December 2026.

Section 13 of that licence: whoever *modifies* the program and lets people use it over a network must offer them the source of the modified version. Hosting and selling are allowed. Hence our rules:

1. We never change its files and never copy from them. A wish goes to its makers.
2. What makes it ours is data: name, logo, words, stages, fields, boards.
3. Our own code stays in equip_core, which also runs without the CRM. The two meet only where the engine lets apps meet: our code acts when a record is saved, renamed or deleted, adds two fields to the organization and a script to the form for a new deal, extends the leads at two points, and answers two requests in the CRM's place: saving a new deal, and which customer a quote belongs to. It copies nothing from the CRM and imports nothing of it.
4. The help page names the program and links to its source.
5. A US lawyer confirms this before the first paying customer. The worst case: customers may ask for the source of equip_core. Nobody's data and not our name.

## What the trial showed

Tried with two invented companies. Works without a line of our own code:

- our name and logo; the words, stages, fields, forms and board of a trade
- a salesperson sees her own deals and those given to her, a manager sees all, everybody else nothing; a salesperson can't change settings
- winning a deal makes the customer in the ERP, and a quote starts from the deal
- the board and the records on a phone
- our own backup and its proof

What it still lacks for a customer:

| Found | Cure | Task |
| --- | --- | --- |
| Every CRM page loads a script from its maker's server, although usage reports are off | Our web server forbids the browser anything from outside. Tried: refused, and the CRM works on | T02c |
| [Nine security advisories](https://github.com/frappe/crm/security/advisories) from December 2025 to September 2026, four of them "high" (list as of October) | Look at the list daily, update within 7 days | T02c |
| A morning email names clients and tasks | Off for home care | T07 |
| Company look-up, exchange rates and lead import call outside services | Off until a customer needs one | T03 |
| A salesperson can add, change and delete the stages of everybody's board, and export lists | Role settings | T04 |
| Sign-in page and quote page show the engine's logo | Our brand on every page | T03 |
| The quote form is the engine's, with dozens of fields | A short quote form, the largest own piece of stage 1 | T08 |
| "24 Dec, 02:05 pm" and "$ 9,600.00" instead of "Dec 24, 2:05 PM" and "$9,600.00" | It sits in the CRM's code: offer its makers the fix | T03 |
| A number on a card has no label | Put only what explains itself on a card | T07 |

## The two packs

| | Warehouse | Home care |
| --- | --- | --- |
| Words | Lead, Deal, Organization | First call, Care request, Referral partner |
| Stages | New inquiry, Needs known, Warehouse tour, Rate quote sent, Contract review, Won, Lost | New inquiry, Called back, Home visit booked, Care plan offered, Care started, Not a fit |
| Fields | Pallet positions; storage (dry, chilled, frozen, hazardous); orders a day; start wanted; contract months; link to their system (EDI, Shopify, other) | Who needs care; the caller is; kind of care (companion, personal, after hospital, memory); hours a week; paid by (family, insurance, Medicaid, Veterans Affairs); start wanted |
| Sources | Referral, website, broker, trade show, phone | Hospital, doctor, senior community, family or friend, website, phone |
| Reasons for losing | Rate, no space, another warehouse, project stopped | Price, no caregiver, moved to a facility, another agency, outside our area |
| Card title | The company | Who needs care |

These are guesses (e). The first interviews in each trade correct them, and because they are data, that takes minutes.

## Health data

**United States.** Whoever stores health data for a care provider is its ["business associate" under HIPAA](https://www.hhs.gov/hipaa/for-professionals/special-topics/health-information-technology/cloud-computing/index.html), even if the data is encrypted and we hold no key. So each home care customer signs an agreement with us, and we sign one with every company that touches the data: hosting, backup store, email, texting, AI. An inquiry already counts, because it links a name to a need for care.

- HIPAA allows storing and viewing from abroad, but the authority [counts it as a higher risk](https://www.hhs.gov/hipaa/for-professionals/faq/2083/do-the-hipaa-rules-allow-a-covered-entity-or-business-associate-to-use-a-csp-that-stores-ephi-on-servers-outside-of-the-united-states/index.html). Medicaid contracts of some states forbid it, [Wisconsin](https://natlawreview.com/article/us-healthcare-offshoring-navigating-patient-data-privacy-laws-and-regulations) and [Texas](https://www.jdsupra.com/legalnews/do-you-catch-our-drift-navigating-the-9253456) among them. **So support staff in India must be able to help without seeing health data.** T04 builds that: support is shut out until the customer opens the door for some hours, health fields stay covered, and every look is logged.
- A stricter security rule is proposed: two-step sign-in, encryption, a scan every six months, [a penetration test every year](https://hhs.gov/hipaa/for-professionals/security/hipaa-security-rule-nprm/factsheet). The government now plans to decide [in July 2027](https://www.fiercehealthcare.com/health-tech/feds-push-back-hipaa-security-rule-overhaul-july-2027). We build to it from the start.
- Medicaid visits need [six facts recorded electronically](https://www.medicaid.gov/federal-policy-guidance/downloads/faq051618.pdf): service, client, date, place, caregiver, start and end. That belongs to the Service edition (T18 to T22).
- No AI reads home care data before the AI company has signed such an agreement (T10).

**The Emirates.** Health data about care given there [may not be stored, processed or sent abroad](https://www.trade.gov/market-intelligence/united-arab-emirates-regulations-limit-cross-border-health-data-flows), apart from listed exceptions. So home care there needs a server, both backup stores and support staff inside the Emirates. Warehouses hold no health data. Arabic, 5% VAT and e-invoicing (k) are looked up when that stage begins.

## Prices

The owner's rule: about 70% of the market's price for the same service. Prices seen on 26 December 2026, per user and month, billed yearly.

| Same service | Market | Ours |
| --- | --- | --- |
| CRM for a sales team: [Zoho CRM Professional](https://zoho.com/crm/crm-for-everyone/pricing.html) | $23 | $16 |
| Larger CRM with portals and more automation: Zoho CRM Enterprise | $40 | $28 |
| CRM, service, stock and books: [Odoo Standard](https://www.odoo.com/pricing) | $31.10, first year $24.90 | $22, first year $17 |
| Software for a whole home care agency: AxisCare | Not published; reported from [$200](https://www.jotform.com/blog/axiscare-pricing/) to [$325](https://www.getapp.com/all-software/a/non-medical-homecare-scheduling/) a month | $140 to $230, once rosters and visits exist |

**A warning.** Ten users at $16 bring $160 a month. Two support shifts need at least four people (e), and home care adds dearer hosting, a lawyer and insurance (k). Some 30 to 50 customers have to pay before that team pays for itself (e). Until then: one shift, a price floor of $159 a month with ten users in it, and a one-off fee for moving a customer's data.

## Order of work

Stage 1 in the new order. Task numbers stay as they are; T10, T11 and T12 move behind the pilots.

| Step | Tasks | At its end |
| --- | --- | --- |
| 1. Something to show | T03 CRM in every new company, our brand everywhere. T07 the two packs | A demo for each trade that the owner can use in interviews |
| 2. Easy to use | T06 contacts and Excel import. T08 short quote. T14 help and a first-day tour | A stranger adds a client and sends a quote within ten minutes, unaided |
| 3. Safe enough for real data | T04 sign-in, roles, support door. T02b backups by themselves. T02c server and updates. T05 agreements and breach plan. T13, T15, T16 security tests and stand-in | The first pilot may start |
| 4. In daily use | T09 email first, then calls and texts. T17 what the pilots say | The CRM edition is ready to sell |
| 5. After that | T10, T11 AI. T12 contracts with renewal reminders | Stage 2 |

Step 2 is measured, not claimed: five people who have never seen the product try the same three tasks. Whatever stops two of them is a fault.

The gates stay. The first one is still open: no buyer has been asked yet. Step 1 gives the owner something to show them.

## Decisions for the owner

1. One exception to "Never AGPL", for Frappe CRM used unchanged. Approved by the owner on 26 December 2026.
2. Warehouses that work for others, and agencies of 10 to 100 staff first; the big ones once the security papers exist. Recommended: yes.
3. Where will the support team sit? In India it can serve warehouses everywhere and American home care without seeing health data. Home care in the Emirates needs people there.
4. The price floor of $159 a month with ten users. Recommended: yes, until about 40 customers pay.
