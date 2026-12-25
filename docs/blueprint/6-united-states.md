# The United States in place of India

Status: DRAFT of 25 December 2026, waiting for the owner's approval. He wrote that day: "we need to make this program for US, not for India". Once approved, this part wins wherever it contradicts parts 1 to 5.

**What stays:** the engine, one database per customer company, the four editions, the AI that waits for approval, the order of the tasks, and the first gate: nobody has asked a buyer yet. **What changes:** tax, the link to the books, messages, law, language, rivals, prices and hosting. Building time stays about the same: tax invoices and the books link get simpler, sales tax and texting rules add work back.

Marks: (k) is general knowledge, not looked up. The laws below come partly from summaries by law firms and tax companies, read on 25 December 2026. Each task takes its rules from the official source again, and an accountant or a lawyer confirms them.

## What takes the place of what

| In parts 1 to 5 | In the United States | Tasks |
| --- | --- | --- |
| GST, HSN codes, e-invoice, e-way bill, GST returns | Sales tax of states, counties and cities. No e-invoice, no e-way bill (k) | T08, T37 |
| TDS on subcontractors | Form 1099-NEC once a year, form W-9 on file, 24% withheld when it is missing | T38, T46 |
| Advances, retention, measured bills | Deposits, retainage, progress billing on the usual application-for-payment form, lien waivers (k) | T38 |
| Tally on the customer's PC | QuickBooks Online through its web interface; QuickBooks Desktop by export and import | T06, T23, T31, T41 |
| WhatsApp inbox | Text messages, calls and email in one inbox. WhatsApp stays possible for those who ask | T09 |
| Hindi and English; Arabic later | English. Spanish for technicians comes with the field app | T14, T22, T65 |
| DPDP act, CERT-In | Privacy laws of the states, breach notices in every state (k), rules for texts, calls and marketing email | T05, T09, T15 |
| Hosting in an Indian region | Hosting and both backup stores in the United States | T02c |
| Rupees, April to March, metric, A4, 25/12/2026 | Dollars, calendar year, inches, pounds and gallons, Letter, 12/25/2026, AM and PM | US1 (done), T03, T08 |
| UPI and bank links | Cards and bank debits (ACH) through a payment company such as Stripe; bank feeds through Plaid, which the engine has | T26, T39 |
| Stage 5: Emirates and Saudi Arabia | Left out. If you go abroad, Canada is nearest (k) | T65 |

## The facts behind it

**Sales tax.** Forty-five states and Washington, D.C. have one (k). A seller from outside a state must register there once its sales pass a line, [$100,000 in most states, $500,000 in the largest](https://www.taxually.com/blog/economic-nexus-by-state). Whether repair and installation work is taxed [differs from state to state](https://www.avalara.com/us/en/blog/when-should-i-collect-sales-tax-on-my-services.html), and so do the rates within one state. Business customers often buy tax-free with a certificate, which the seller must keep.

- So we never write a rate or a rule into the product. The CRM edition takes one rate per state or county, entered by the customer's own accountant, plus "exempt" with the certificate attached.
- From the ERP edition on, a tax service works it out from the address. Prices seen: [TaxJar from $99 a month with its interface, Stripe Tax 50 cents a calculation](https://resources.rework.com/tools/erp-finance/best-sales-tax-software-2026). The engine's own link to such a service was taken out in version 15, so we build one.

**Subcontractors.** For payments made in 2026 the 1099-NEC is due [from $2,000 a year, no longer $600](https://www.irs.gov/node/134536). The line rises with inflation from 2027, so it is a setting. The engine has the report and the form.

**QuickBooks.** It is by far the most used bookkeeping program of small American firms (k). Intuit [no longer sells Desktop Pro and Premier to new customers](https://quickbooks.intuit.com/learn-support/en-us/other-questions/how-can-i-purchase-quickbooks-desktop-pro-2024/01/1345992) since 30 September 2024, but still sells Enterprise, and [keeps supporting Desktop 2024](https://www.withum.com/resources/is-quickbooks-desktop-going-away-what-businesses-need-to-know/). QuickBooks Online has an open web interface: writing is free, reading is free [up to 500,000 calls a month](https://developer.intuit.com/app/developer/qbo/docs/get-started/partner-faq) for all our customers together, and an app has to pass Intuit's review. So T23 is a link between two servers instead of a signed Windows program.

**Text messages.** Every company that texts from a program must [register itself and its purpose with the carriers](https://www.twilio.com/docs/messaging/compliance/a2p-10dlc), in its own name. Plan on [five to eight working days](https://learn.microsoft.com/en-us/azure/communication-services/concepts/sms/ten-digit-long-code-guidelines), more after a rejection. Marketing texts need written consent first. "STOP" must be obeyed [within ten business days at most](https://natlawreview.com/article/fcc-adopts-overhaul-tcpa-consent-revocation-rules-revoke-all-narrowed-exclusive-opt); the [rule itself](https://www.federalregister.gov/documents/2026/10/26/2026-21821/enhancing-the-ability-of-consumers-to-control-the-robocalls) changed on 25 November 2026. We obey at once. Some states allow a call to be recorded only when everybody on it agrees (k), so recording starts with an announcement or not at all.

**Privacy.** There is no single national law. [Twenty-four states have passed one, twenty are in force](https://www.clym.io/blog/us-privacy-law-comparison-map). Most [leave out employees and business contacts](https://fpf.org/wp-content/uploads/2026/12/FPF-2026-Anatomy-of-a-State-Comprehensive-Privacy-Law-Report-R2.pdf), and firms of our buyers' size fall below most lines; California's is [$26.6 million of yearly revenue, $28.5 million from 2027](https://captaincompliance.com/education/state-privacy-law-thresholds/). Consent, export and erasure (T05) stay in the plan, because a customer above a line will ask for them. What buyers will ask for first: a data-processing agreement, where the data lies, and later a SOC 2 report (k).

## Rivals, for the example company of 10 office staff and 30 technicians

| Product | Price seen | This company pays a month | Strong at | Leaves open |
| --- | --- | --- | --- | --- |
| Odoo Standard | [$31.10 a user, billed yearly](https://oec.sh/odoo-pricing/united-states.md), [$8.90 a light user](https://www.odoo.com/pricing-online) | $578 | Every app in one suite | A partner project, trade set-up, texting |
| ServiceTitan | Not published, [reported $245 to $500 a technician, set-up $5,000 to $50,000](https://resources.rework.com/ms/tools/field-service/servicetitan-vs-jobber) | $7,350 to $15,000 | Large heating, cooling and plumbing firms | Price, equipment sales, books |
| BuildOps | Not published, [reported $150 to $300 a user](https://resources.rework.com/ms/tools/field-service/buildops-vs-zuper-vs-servicetitan) | $6,000 to $12,000 | Commercial contractors | Price, stock, books |
| ServiceTrade | [Reported from $79 a technician](https://www.toolsforhumans.ai/alternatives/servicetitan) | From $2,370 | Commercial service and inspections | CRM for equipment sales, books |
| Housecall Pro | [$299 for 8 users, $35 for each more](https://resources.rework.com/ms/tools/field-service/servicetitan-vs-housecall-pro) | About $1,420 | Home services, quick start | Machines, contracts, job cost |

Many of these firms will run QuickBooks, a spreadsheet and a whiteboard instead (k). That is the first rival.

**What this means.** In India price was no edge. Here it is one: a Service edition below $1,000 a month is a fraction of what the specialists charge. But they are stronger than in India, most of all in heating, cooling and plumbing. Weigh trades where they are weak: compressors, pumps, generators, material handling, kitchen or laboratory equipment.

## Prices to test in the interviews

All of these are guesses. Forty conversations replace them.

| Staff | CRM a month | Service a month | ERP a month | One-off set-up |
| --- | --- | --- | --- | --- |
| Up to 20 | $199 | $499 | $899 | $1,500 |
| Up to 40 | $349 | $799 | $1,499 | $3,000 |
| Up to 75 | $549 | $1,299 | $2,299 | $6,000 |

At the Indian prices a firm of 40 would have paid ₹10,000 a month for the Service edition. At these it pays roughly seven times as much, so far fewer customers carry the business. Against that stand costs India didn't have: support during American office hours, insurance, a lawyer, and later a SOC 2 audit.

## How many buyers there are

Only rough figures so far. The census counted [104,776 plumbing, heating and cooling contractors](https://revenueranked.com/business/plumbing-heating-air-conditioning-contractors) in 2021, and [about 2,200 makers and dealers of heavy equipment with 20 to 99 employees](https://getsetanta.com/insights/journal/industrial-middle-us-industrial-companies-census-data) in 2022. Count your trade in [the census table](https://www.census.gov/data/tables/2022/econ/susb/2022-susb-annual.html) before you choose it. The line "turnover above ₹5 crore" becomes "15 to 75 staff"; no tax rule marks it here.

## What changes in the tasks

| Task | New content | Time |
| --- | --- | --- |
| T02c | Server and both backup stores in the United States | Same |
| T05 | Export, erasure, consent for texts and marketing, list of suppliers, a breach plan by state | Same |
| T08 | No HSN. Sales tax by entered rate, exemption certificates, American units | A little less |
| T09 | Texts, calls and email. Registration with the carriers for each customer. STOP and quiet hours | A little more |
| T14 | American English, help, onboarding. No Hindi | Less |
| T23, T31, T41 | QuickBooks Online: customers, items, invoices, payments, job as project or class; daily matching; cut-over from QuickBooks | A little less |
| T26 | E-signature under American law, card and ACH payment links | Same |
| T37 | A link to a sales tax service, exemption certificates, tax report by state | Less |
| T38 | Deposits, retainage, progress billing, 1099 | Same |
| T65 | Dropped, or Canada | Less |

Gates, their order and their targets stay. Money in them is in dollars. Proposed: three pilots at $500 each for 90 days, set-up included, $150 of it as a deposit.

## Decisions for the owner

1. The buyers: equipment companies with 15 to 75 staff that sell, install and service machines, now in the United States. Assumed yes.
2. Which states first? Sales tax and texting rules are checked for those by an accountant and a lawyer. One or two states are enough for the pilots.
3. Which company sells the product, and from where? The payment company, the contracts, the insurance and your own sales tax duty as a software seller depend on it. Ask an accountant.
4. Who answers customers between 8 am Eastern and 5 pm Pacific time? In India that is half past six in the evening to half past six in the morning, in winter.
5. The prices above, as a start for the interviews.
