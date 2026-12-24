# CRM and ERP blueprint: markets, product, architecture and timeline

Dec 24, 2026 · Manager

## The answer

Build one system for equipment companies: firms that make, sell or install machines and earn from servicing them. Sell to them first. The same CRM suits all five of the best industries, so take those buyers when they come and add packs for them later.

- **Best industries:** wholesale distribution, machinery makers, metal fabrication, specialty contractors and industrial equipment service.
- **Build yourself:** the CRM, the field app, live job margin and the AI controls. Today’s products are weak there.
- **Don’t build yourself:** the accounting, stock and GST engine. Run ERPNext underneath.
- **Time, one full-time developer on Claude Pro:** about 9 months to a CRM on sale, about 3 years to a CRM plus ERP for equipment companies, and about 4 years for everything in this plan. For 80% odds, plan on 12, 44 and 63 months.
- **Time, three people on Claude Max:** about 5, 17 and 21 months.
- **Sooner:** from about month 11 you can deliver both by putting your CRM on top of standard ERPNext, one client at a time, once the controls under Timeline are in place.
- **Money:** on our guesses, one builder earns no salary from the product in the first three years. Plan savings, set-up projects or outside money.

Four critics rejected the first draft and now approve with open points. Only customers can settle three of those: whether three firms pay a deposit, whether they choose you over Odoo at these prices, and whether set-up really takes two weeks.

This assumes a competent full-stack developer in India, selling there first and starting on 4 January 2027.

More detail: Feature list · Architecture rules · Scores and estimates · Review log

## Market: the room is in small companies

CRM is large, but nobody owns it. Salesforce took [20.0% of 2025 CRM revenue, and the top five vendors about 41% together](https://dianapps.com/blog/crm-market-share/). Its share slipped to [19.6% in the first half of 2026](https://commandlinux.com/statistics/crm-market-share-salesforce-hubspot-zoho/). Size estimates run from [$79.6 billion for 2025](https://www.landbase.com/blog/crm-statistics) to [$126 billion for 2026](https://wavecnct.com/blogs/crm-statistics), because each analyst draws the boundary differently.

*(Chart in the original, transcribed.)* **Small firms are the gap: 41% have an ERP, 25% a CRM.** Share of EU firms using each system in 2025, by staff size.

| Staff | ERP | CRM |
| --- | --- | --- |
| 10-49 | 41% | 25% |
| 50-249 | 70% | 44% |
| 250+ | 89% | 65% |

Large firms are already served. Below 50 staff, most still have neither system, and those are the firms a new vendor can reach.

**India splits in two.** Incorporated companies are the market. In June 2026 there were [400,034 active manufacturing companies and 154,791 private construction companies](https://www.ceicdata.com/en/india/company-registration-active-companies). The register includes dormant firms, so the real number is lower.

Small unincorporated workshops can’t pay for this. Those that repair or install machinery and employ staff add only about ₹6.2 lakh of value a year ([official small-business survey, 2025](https://api.mospi.gov.in/)). The average registered factory adds ₹4.0 crore in metal products and ₹11.9 crore in machinery ([Annual Survey of Industries, 2023-24](https://api.mospi.gov.in/)).

**Sell only to firms with turnover above ₹5 crore.** That is also [the line for GST e-invoicing](https://www.e-invoice.app/), so it is easy to ask. ₹15,000 a month is under 0.4% of that turnover.

| Date | Rule | What it means for you |
| --- | --- | --- |
| In force | India: e-invoicing above ₹5 crore turnover | Your invoicing must do this from day one |
| 1 Feb 2027 | Saudi Arabia: [e-invoicing wave 25, revenue above SAR 187,500](https://www.e-invoice.app/) | The Gulf comes last in this plan. Sell upgrades there later |
| 13 May 2027 | India: [DPDP privacy duties, penalties up to ₹250 crore](https://www.minebrat.com/insights/business-transformation/dpdp-act-compliance-guide/) | Consent, erasure and breach handling ship before the first pilot |
| 1 Jul 2027 | UAE: [e-invoicing for firms below AED 50 million](https://www.cleartax.com/ae/e-invoicing-uae) | You will miss it. Same as Saudi Arabia |
| 31 Dec 2027 | [SAP ECC mainstream support ends](https://www.panorama-consulting.com/18-months-to-the-sap-ecc-cliff-and-half-of-customers-still-havent-moved/) | Large enterprises. Not your buyer |

## Industries: five to sell to, one place to start

Start with equipment companies: firms that make, sell or install machines and earn from servicing them. They cut across four of the five best industries.

*(Chart in the original: "The five best industries of 35 for a CRM plus ERP", score out of 100. The same scores are in the industry table of scores-and-estimates.md. The chart prints Energy, water and waste as 52, the table as 51.)*

Each industry was scored on need for a CRM and ERP (35%), ability to pay (25%), the gap in the market (25%) and how winnable it is for a new vendor (15%). Company counts, value added and software use come from [Eurostat](https://ec.europa.eu/eurostat/databrowser/view/isoc_eb_iipn2/default/table), the only source found that measures almost every sector the same way. It compares industries with each other. It does not measure India.

**Treat the ranking as a hypothesis.** Judgement carries 62.5% of the score. On the data alone the five rank 1st, 8th, 11th, 14th and 19th of 31. Ranks 4 to 10 sit within three points of each other.

| Industry | Why they buy | What you can sell them |
| --- | --- | --- |
| Machinery and equipment makers | Long quotes, then years of installation, spares and service. 73% in the EU already run an ERP | CRM, then Service for their after-sales team. Factory pack last |
| Specialty contractors: HVAC, solar, electrical, fire | Crews on site, margin lost job by job. 16% of EU construction firms have a CRM | CRM, Service, then ERP |
| Industrial equipment service | Service contracts, serial numbers, spare parts | CRM, Service, then ERP |
| Metal fabrication | Many quotes on thin margins. 22% in the EU have a CRM | CRM first, factory pack later |
| Wholesale distribution | The best numbers, and the best served by rivals | CRM first, distribution pack later |

**Aim at equipment companies of 15 to 75 staff:** dealers, makers and installers of compressors, pumps, generators, lifts, chillers or lab equipment. Scored as a segment of their own they get about 70, which would be third. They share one workflow, and they can keep their books in Tally while they try you.

**Pick one trade for the first pack.** It ships with the Service edition. Choose the trade where your first conversations bring the most deposits.

**Next ring, 63 to 64 points:** real estate, freight and warehousing, engineering firms, general builders and equipment rental. Rental shares the equipment workflow, so it is a planned add-on.

**Not now:** banks and government buy too slowly. Hospitals bring patient-record rules. Restaurants, hotels and retail already have specialist systems. Education and salons have small budgets.

## Competitors: price is not your edge in India

Odoo lists at about ₹13,100 a month for a 40-person company, if technicians can use light licences. You win on being ready for one trade, not on being cheap.

The example company has 10 office staff and 30 technicians. Prices are list prices before tax. The last two columns are our own assessment.

| Product | List price | This company pays a month | Strong at | Leaves open |
| --- | --- | --- | --- | --- |
| [Odoo Standard](https://thefullsendtech.com/resources/odoo-pricing-india/) | ₹725 a user, [₹195 a light user](https://www.techultrasolutions.com/india) | ₹13,100 | Every app in one suite | A partner project, [reported at ₹3 to 8 lakh](https://www.tech4lyf.com/blog/erp-cost-india-2026-pricing-breakdown/) |
| ERPNext with a partner | No licence fee | Hosting and project time | The same engine you will use | Field app, WhatsApp, trade set-up |
| [Zoho One](https://codingclave.com/blog/best-erp-software-india-2026) | ₹1,250 an employee or ₹3,500 a user | ₹35,000 to 50,000 | Breadth | Many apps to join up |
| [Zoho CRM Standard](https://codroiditlabs.com/odoo-vs-zoho-crm/) | ₹800 a user | ₹8,000 for 10 | Low-cost CRM | Jobs, service, stock |
| [TallyPrime Gold](https://larwell.com/blog/erp-software-for-small-business-india-2026-guide) | ₹67,500 once, ₹13,500 a year | About ₹1,100 after year one | Accountants trust it | Pipeline, dispatch, field app |
| [Business Central](https://crevio.co/blog/odoo-alternatives) | $80 to 110 a user | $800 for 10 | Finance inside Microsoft | CRM is a separate product |
| [Salesforce](https://www.cloudsheer.com/blog/salesforce-vs-hubspot) | Core, $195 a user | $1,950 for 10 | Depth, AI agents | Stock, jobs, books |
| [HubSpot](https://teczpert.com/hubspot-vs-salesforce-2026/) | Sales Pro, $90 a seat plus $1,500 onboarding | $900 for 10 | Marketing, ease of use | Field service, ERP |
| [ServiceTitan](https://resources.rework.com/tools/field-service/best-field-service-management-software-2026) | Not published, reported from $245 a technician | About $7,350 for 30 | Large US home-service firms | Price, narrow focus |
| [Zoho FSM](https://www.scoop.solar/blog/best-field-service-management-software/) | $30 to 55, by number of appointments | Depends on volume | Cheap dispatch | Stock, job cost |

You will also meet specialists that are not priced here: Simpro, Jobber and Zuper in field service, MRPeasy, Katana and JobBOSS in factories, Marg and Busy in distribution, Point of Rental in hire. Price three per industry during your interviews.

### How the leaders cover the whole job

| What an equipment company needs | Salesforce | HubSpot | Zoho One | Dynamics 365 | Odoo | ERPNext |
| --- | --- | --- | --- | --- | --- | --- |
| Quotes with cost and margin | Add-on | Basic | Basic | Basic | Built in | Basic |
| WhatsApp inbox | Add-on | Higher plans | Built in | Add-on | Paid edition | Extra app |
| Machines and service contracts | Separate | No | Separate | Separate | Basic | Basic |
| Offline field app | Separate | No | Separate | Separate | Basic | No |
| Stock and purchasing | No | No | Separate | Separate | Built in | Built in |
| Cost and margin per job | No | No | Basic | Separate | Built in | Basic |
| Ledger with GST e-invoicing | No | No | Separate | Separate | Built in | Built in |

No product covers all seven well in one place. Odoo comes closest, so it is your main rival. “Separate” means another product or app from the same vendor, often with its own licence. This table is from general knowledge, and only Odoo and ERPNext were partly checked in their code. Confirm it in a demo before you use it in a sales talk.

### What today’s leaders miss

| Gap | Evidence | Your answer |
| --- | --- | --- |
| People type instead of selling | Sellers spend [40% of the week selling, and 35% fully trust their data](https://attention.com/blog-posts/crm-data-entry-tax-rep-time-2026) | Capture from WhatsApp, calls, voice and photos. People approve |
| Field and office run apart | [16% of field service organisations ](https://hvacflatratepricingsoftware.com/statistics/field-service-industry-statistics/)run both on one platform | One record from enquiry to service visit |
| Margin shows too late | Our view. Test it in interviews | Quoted, committed and actual cost on every job, daily |
| Set-up is a project | [Nine-month median](https://www.4labsinc.com/blogs/erp-implementation-best-practices-a-guide-to-successful-deployment), [30% over budget](https://flectic.com/blog/erp-implementation-statistics-and-success-rates) | A ready pack for one trade, live in two weeks for a fixed fee |
| AI acts without control | Gartner expects [40% of companies to demote or switch off autonomous agents by 2027](https://everywan.com/en/blog/enterprise-ai-agents-40-percent-canceled) | Limits, approvals and a log on every action |
| AI is metered | [About $0.10 an action](https://gigabit.agency/compare/hubspot-vs-salesforce/) at Salesforce’s list price | AI included, with a cap. 1,000 actions cost you about $6 |

### Why a buyer would not pick Odoo, and when they should

At 40 staff your CRM and Service editions cost less a month than Odoo. Your ERP edition costs more until about 65 staff, and wins only on set-up. Over three years a 40-person company pays about ₹6.4 lakh with you, against ₹7.7 to 12.7 lakh with Odoo and its partner.

Odoo is the better choice for a buyer who needs a web shop or point of sale, or who has a cheap partner. Check what a light user is allowed to do. If technicians need full licences, Odoo’s bill rises to ₹29,000 a month.

## Product: one record, four editions

Every edition works on the same record: enquiry, survey, quote, job, visit, invoice, payment, service contract, repeat order. From the ERP edition on, nobody types a detail twice. Before that, invoices are still typed in Tally.

| Edition | What it adds | Books live in |
| --- | --- | --- |
| CRM | Leads, sites, machines, quotes with a margin floor, WhatsApp, visits, basic jobs, contract reminders, AI capture | Tally |
| Service | Tickets, warranty and contract cover, dispatch, offline field app, expenses, live job margin, two-way Tally link | Tally |
| ERP | Stock, purchasing, GST and e-invoicing, advances, retention, TDS, ledger, bank matching, approvals, customer portal | Your system |
| Factory and trade packs | BOM estimates, work orders, job work, distribution pricing, credit hold, barcode, rental | Your system |

**AI that waits for approval.** It captures: a voice note becomes a visit report, a photo becomes a goods receipt. It drafts quotes, follow-ups and purchase orders. It warns when margin slips, a deal stalls or a contract is about to lapse. Later it collects payments, reorders and dispatches, inside limits the customer sets.

**What makes it forward-looking:**

- A live view of each job, with cost, stock, schedule and documents in one place.
- What-if tests. If steel goes up 8%, which open quotes lose money?
- Voice in Hindi and other languages for technicians.
- Set-up by description. The customer explains how they work and the system proposes the forms and steps.
- A controlled door for other companies’ AI, so a customer’s assistant can ask for a quote or an order status.

## Architecture: your CRM and field app on a proven ERP engine

Don’t write your own ledger, stock and GST engine. ERPNext has 15 years of work in it, and its stable code already holds stock revaluation, period locks, TDS, bank matching, BOMs and work orders. Its India Compliance app adds e-invoicing, e-way bills and GST returns.

*(Diagram in the original, transcribed.)* **You build the blue parts and run a proven engine below them.**

- Top, to build: Web app (office staff), Field app (works offline), Portal (customers).
- Below them, to build, "Your app": CRM and quotes; Service, dispatch; Live job margin; Industry packs.
- Below that, bought in, "Engine: ERPNext and India Compliance": Stock, purchasing; GST, e-invoice; Ledger, bank, TDS; Factory, job work.
- At the bottom, "One database per customer company": Company A, Company B, Company C.
- Beside "Your app", to build: AI gateway (limits, approvals, log, cost cap) and Messages (WhatsApp, calls).
- Beside the engine: Tally link (two-way, daily; to build) and Outside (tax, payments; not built).

| Decision | Choice | Why |
| --- | --- | --- |
| Engine | [Frappe Framework](https://github.com/frappe/frappe) (MIT licence) with [ERPNext](https://github.com/frappe/erpnext) and [India Compliance ](https://github.com/resilient-tech/india-compliance)(GPLv3), stable version 16 | Most of an auditor’s list already exists there |
| Your part | One app of your own on that framework, with your own web and mobile screens | Once the ERP edition is live, quote, stock and ledger share one database |
| Isolation | One database per customer company | One customer can be restored, moved or hosted abroad alone |
| Customisation | Fields, workflows, templates and packs stored as data. No code per customer | Upgrades stay possible |
| Shared services | AI gateway, message router and field sync. They hold routing data and logs, not business records | Keys, limits and costs in one place |
| Hosting | Managed servers in an Indian region | Buyers ask, and the books need daily backups in India (confirm with your accountant) |

**CRM side.** Every message, call and visit lands in an event log. The system matches it to a company, site and machine and suggests an update, and a person accepts it. Quotes read cost from the item list, so the margin floor works from day one.

**ERP side.** Stock and ledger change together, through the engine only. Invoice numbers come from the server. Periods lock from the first invoice. Whoever raises a purchase, write-off or bank change can’t approve it. Every day the system proves that stock equals its movements and that customer and supplier balances match the ledger.

**The other route.** Writing your own engine gives you full ownership and a single stack. It moves a solo ERP edition from about month 35 to month 45 at even odds, and probably further. Choose it only with a team and an accountant on it.

**Licences.** Hosting ERPNext as a service does not normally oblige you to publish your code. Installing it on a customer’s server means giving that customer the source under the same licence. Have a lawyer confirm before you start building.

## Timeline with Claude Pro

One full-time developer on Claude Pro needs about 9 months to a CRM on sale and about 3 years to a CRM plus ERP for equipment companies. Factory, distribution and rental packs, AI agents and the Gulf take that to about 4 years. Three people on Claude Max need about 5, 17 and 21 months.

*(Chart in the original, transcribed.)* **CRM plus ERP: about 35 months alone, 17 with three.** Months from the start, even odds to 80% odds.

| Edition | Alone, Pro | Alone, Max | Team of three |
| --- | --- | --- | --- |
| CRM edition on sale | 9 to 12 | 8 to 10 | 5 to 6 |
| Service edition: adds jobs, field app, contracts | 22 to 28 | 19 to 24 | 10 to 12 |
| ERP edition: adds stock, tax and books | 35 to 44 | 30 to 38 | 17 to 20 |
| Everything: factory, trade and rental packs, agents, Gulf | 49 to 63 | 42 to 54 | 21 to 26 |

Pure building is about 13 of the 35 months to the ERP edition. The rest is selling, support, server care, usage limits, holidays, pilots and two month-end closes. The team of three means two builders and one person on customers, counted from the day all three are working.

**You can deliver both sooner.** From about month 11 you can put your CRM on top of ERPNext’s standard screens and set clients up one at a time. First have the approval rules and the log of changed ledger rows working, a second engineer who has restored a company, and an accountant on each project. Your own ERP edition then replaces those screens step by step.

**Reality check.** One developer made 1,255 of the 1,259 code changes in [Frappe CRM’s](https://github.com/frappe/crm) first year, so a CRM on this framework by one person has been done. That version had no quotes and no AI. ERPNext itself took about 2,050 active developer-months.

### Stop-or-go gates for one builder

| Gate | Target, latest | Pass when | If not |
| --- | --- | --- | --- |
| Demand | Week 10, 14 | 40 conversations held, 3 firms signed for a pilot with a deposit | Change the segment. Don’t build the field app |
| CRM edition | Month 9, 12 | Privacy, restore test, AI limits and security test done before real data. 3 firms with 5 named people each use it daily for 4 weeks | Stop or change the segment |
| Service edition | Month 22, 28 | 3 customers pay for it, clean penetration test, 30 days of Tally matching with every difference explained | No ERP work |
| ERP edition | Month 35, 44 | Two month-ends match the old books, a year-end rehearsal is done, a chartered accountant signs | Customers stay on Tally |
| Factory and trade packs | Month 42 onward | 3 live customers for each pack | Drop the pack |

At each gate, check cash too. If savings plus income don’t reach the next gate’s latest date, stop building and take set-up projects first.

### Working with Claude

1. **Pro or Max.** Pro costs [$20 a month](https://support.claude.com/en/articles/8325606-what-is-the-pro-plan) and includes Claude Code, with a five-hour and a weekly limit. [Max costs $100](https://claude.com/pricing), with five times the usage and $100 of API credit a month. Our model says Max saves about four months to the ERP edition. That rests on an assumption, because Anthropic doesn’t publish hours. Start on Pro, note every hour lost to limits for four weeks, then decide. Many accounts get [double usage until 3 January 2027](https://support.claude.com/en/articles/19096155), so measure after that.
2. **Your product needs its own API account.** Pro includes no API credit, so the AI inside your product is billed separately from the first pilot.
3. **Write the spec and tests before the code.** For tax and stock, have an accountant write the expected numbers.
4. **One module per session.** Let a second session review each change without seeing the first one’s reasoning.
5. **Never paste customer data.** Use generated test data.
6. **Time your first five tasks.** If they take 30% longer than the estimate, move every date by 30%.

**If you are not a developer,** double the build time: about 18 months to the CRM edition and more than 5 years to the ERP edition. Bring in an engineer, or start by selling ERPNext set-ups. **If you only have evenings,** build the CRM edition alone. It takes about 18 months at 20 hours a week.

## Selling: the first ten customers, and the cash

On the guesses below, the product pays you no salary in its first three years. Plan for savings, set-up projects or outside money.

1. **List 200 named equipment companies** in your city and one industrial city nearby, turnover ₹5 to 50 crore. Use brand dealer lists, trade associations and IndiaMART.
2. **Hold 40 conversations in 10 weeks.** Ask to see the job register, the service-contract list and last month’s quotes.
3. **Sign three pilots** at ₹15,000 each for 90 days, set-up included, with ₹5,000 as a deposit now. Show each firm a working build every month until its pilot starts, around month 8. Refund anyone you keep waiting past month 11.
4. **Recruit two Tally partners or accountants** on a referral fee, and one service head at an equipment brand who can open its dealer network.
5. **Aim for 4 paying customers by month 12 and 10 by month 24.** Hire part-time support help at the fourth. Take CRM enquiries from other industries when they come, but don’t chase them until three customers pay for the Service edition.

### Prices to test in the interviews

| Staff | CRM a month | Service a month | ERP a month | Odoo Standard for everyone |
| --- | --- | --- | --- | --- |
| Up to 20 | ₹4,000 | ₹8,000 | ₹12,000 | ₹6,550 |
| Up to 40 | ₹6,000 | ₹10,000 | ₹15,000 | ₹13,100 |
| Up to 75 | ₹8,000 | ₹15,000 | ₹22,000 | ₹24,695 |
| One-off set-up | ₹25,000 | ₹50,000 | ₹1,00,000 | Partner project |

The Odoo column assumes a quarter of staff work in the office and the rest use light licences. Include 3,000 AI actions a month per customer, which cost you about $17.

### Cash check for one builder

| Month | Paying customers | Monthly fees | Set-up fees, spread | Running costs | Left for you a month |
| --- | --- | --- | --- | --- | --- |
| 12 | 4 on CRM | ₹24,000 | ₹6,000 | ₹50,000 | −₹20,000 |
| 24 | 5 on CRM, 5 on Service | ₹80,000 | ₹23,000 | ₹80,000 | ₹23,000 |
| 36 | 6 on CRM, 8 on Service, 2 on ERP | ₹1,46,000 | ₹31,000 | ₹1,70,000 | ₹7,000 |

Every figure here is a guess to replace after ten conversations. Fees use the 40-staff row. Costs are ₹2,500 a customer for hosting, messages and AI, ₹10,000 for tools, and support help of ₹25,000 that doubles by month 36. The accountant, second engineer, insurance and security tests grow from ₹5,000 to ₹70,000 a month. At that size it takes about 37 customers on the Service price to cover the costs and a salary of ₹1.5 lakh.

**To earn sooner,** set up plain ERPNext for clients. Odoo partners charge a reported ₹3 to 8 lakh for a small company, and this is the same kind of work on the engine you are learning. Each project costs you about a month of building.

## Review: what four critics rejected

The critics rejected draft 1 with 46 defects, then approved draft 2 with conditions. Those conditions are now in the plan. A check of the finished text found 20 lines that were wrong or contradicted each other, and those are corrected. All four now approve, with points left open for customers, an accountant, a lawyer and one vendor.

**The biggest change.** Draft 1 wrote its own ledger, stock and GST engine. Most of what the finance critic found missing already exists in ERPNext, so the plan switched to that engine.

**The most useful catch.** The timeline had been trimmed between two runs without saying so. The delivery critic found it. The dates here add the missing tasks and assume less building time. Restoring every original task size would add about six months to the ERP edition.

The critics, and the seven specialist roles behind the plan, were all Claude. The roles were market, CRM, ERP and finance, architecture, AI and security, field product, and delivery. The critics ran separately and had not seen the plan being made. No human expert has checked it. Full record: Review log

## Risks that remain, and your decisions

1. **Demand is unproven.** No buyer has been asked yet. The first gate exists for this.
2. **One person holds everything.** Train a stand-in before the first pilot. From the ERP edition on, a second engineer must review tax, ledger and security code.
3. **You depend on ERPNext.** Pin the stable version, patch monthly, and test every upgrade against your packs.
4. **Odoo or Zoho could ship a pack for the same trade.** Your defence is one trade done deeply, with references and fast set-up. AI is not a defence.
5. **Wrong tax or ledger entries cost customers money.** Accountant sign-off, a liability cap and insurance come before the first ERP customer.

**Your decisions**

- [ ] Engine: ERPNext underneath (recommended) or your own.
- [ ] Team: alone, or two builders and one person on customers.
- [ ] First segment: equipment companies, or an industry where you already know owners.
- [ ] Runway: how many months you can live without income from this product.

## Method and sources

Facts were looked up on 24 December 2026, and each one links to its source where it appears.

- **Read directly:** Eurostat and Indian government data, [Claude pricing](https://claude.com/pricing), and the source code of ERPNext, Frappe, India Compliance and the other open-source projects.
- **Read as search extracts, not full pages:** market shares, competitor prices, survey results and rule dates. Many come from vendor or reseller blogs. Check the vendor’s own page before you quote a price.
- **From general knowledge, not checked:** the table of how the leaders cover the job, the specialist rivals named without a price, and the Indian tax and company-law points listed in the architecture rules.
- **Our own estimates:** industry judgement scores, task sizes, prices, customer numbers and running costs.

The score and timeline models are simple enough to rebuild from the tables in the last tabs.
