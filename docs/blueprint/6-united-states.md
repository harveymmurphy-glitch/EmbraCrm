# The United States in place of India

Status: facts of 25 December 2026. The owner wrote that day: "we need to make this program for US, not for India". This part says what takes the place of India's tax, books, messages and law, and wins there over parts 1 to 5. Buyers, the choice of CRM, health data, prices and the order of work stand in part 7.

Marks: (k) is general knowledge, not looked up. The laws below come partly from summaries by law firms and tax companies, read on 25 December 2026. Each task takes its rules from the official source again, and an accountant or a lawyer confirms them.

## What takes the place of what

| In parts 1 to 5 | In the United States | Tasks |
| --- | --- | --- |
| GST, HSN codes, e-invoice, e-way bill, GST returns | Sales tax of states, counties and cities. No e-invoice, no e-way bill (k) | T08, T37 |
| TDS on subcontractors | Form 1099-NEC once a year, form W-9 on file, 24% withheld when it is missing | T38, T46 |
| Advances, retention, measured bills | Deposits, retainage, progress billing on the usual application-for-payment form, lien waivers (k) | T38 |
| Tally on the customer's PC | QuickBooks Online through its API, program to program; QuickBooks Desktop by export and import | T06, T23, T31, T41 |
| WhatsApp inbox | Text messages, calls and email in one inbox. WhatsApp stays possible for those who ask | T09 |
| Hindi and English; Arabic later | English. Spanish for technicians comes with the field app | T14, T22, T65 |
| DPDP act, CERT-In | Privacy laws of the states, breach notices in every state (k), rules for texts, calls and marketing email | T05, T09, T15 |
| Hosting in an Indian region | Hosting and both backup stores in the United States | T02c |
| Rupees, April to March, metric, A4, 25/12/2026 | Dollars, calendar year, inches, pounds and gallons, Letter, 12/25/2026, AM and PM | US1 (done), T03, T08 |
| UPI and bank links | Cards and bank debits (ACH) through a payment company such as Stripe; bank feeds through Plaid, which the engine has | T26, T39 |
| Stage 5: Emirates and Saudi Arabia | The Emirates come second, right after the United States: part 7. Saudi Arabia is left out | T65 |

## The facts behind it

**Sales tax.** Forty-five states and Washington, D.C. have one (k). A seller from outside a state must register there once its sales pass a line, [$100,000 in most states, $500,000 in the largest](https://www.taxually.com/blog/economic-nexus-by-state). Whether repair and installation work is taxed [differs from state to state](https://www.avalara.com/us/en/blog/when-should-i-collect-sales-tax-on-my-services.html), and so do the rates within one state. Business customers often buy tax-free with a certificate, which the seller must keep.

- So we never write a rate or a rule into the product. The CRM edition takes one rate per state or county, entered by the customer's own accountant, plus "exempt" with the certificate attached.
- From the ERP edition on, a tax service works it out from the address. Prices seen: [TaxJar from $99 a month with its API, Stripe Tax 50 cents a sale](https://resources.rework.com/tools/erp-finance/best-sales-tax-software-2026). The engine's own link to such a service was taken out in version 15, so we build one.

**Subcontractors.** For payments made in 2026 the 1099-NEC is due [from $2,000 a year, no longer $600](https://www.irs.gov/node/134536). The line rises with inflation from 2027, so it is a setting. The engine has the report and the form.

**QuickBooks.** It is by far the most used bookkeeping program of small American firms (k). Intuit [no longer sells Desktop Pro and Premier to new customers](https://quickbooks.intuit.com/learn-support/en-us/other-questions/how-can-i-purchase-quickbooks-desktop-pro-2024/01/1345992) since 30 September 2024, but still sells Enterprise, and [keeps supporting Desktop 2024](https://www.withum.com/resources/is-quickbooks-desktop-going-away-what-businesses-need-to-know/). QuickBooks Online has an open API: writing is free, reading is free [up to 500,000 calls a month](https://developer.intuit.com/app/developer/qbo/docs/get-started/partner-faq) for all our customers together, and an app has to pass Intuit's review. So T23 is a link between two servers instead of a signed Windows program.

**Text messages.** Every company that texts from a program must [register itself and its purpose with the carriers](https://www.twilio.com/docs/messaging/compliance/a2p-10dlc), in its own name. Plan on [five to eight working days](https://learn.microsoft.com/en-us/azure/communication-services/concepts/sms/ten-digit-long-code-guidelines), more after a rejection. Marketing texts need written consent first. "STOP" must be obeyed [within ten business days at most](https://natlawreview.com/article/fcc-adopts-overhaul-tcpa-consent-revocation-rules-revoke-all-narrowed-exclusive-opt); the [rule itself](https://www.federalregister.gov/documents/2026/10/26/2026-21821/enhancing-the-ability-of-consumers-to-control-the-robocalls) changed on 25 November 2026. We obey at once. Some states allow a call to be recorded only when everybody on it agrees (k), so recording starts with an announcement or not at all.

**Privacy.** There is no single national law. [Twenty-four states have passed one, twenty are in force](https://www.clym.io/blog/us-privacy-law-comparison-map). Most [leave out employees and business contacts](https://fpf.org/wp-content/uploads/2026/12/FPF-2026-Anatomy-of-a-State-Comprehensive-Privacy-Law-Report-R2.pdf), and smaller firms fall below most lines; California's is [$26.6 million of yearly revenue, $28.5 million from 2027](https://captaincompliance.com/education/state-privacy-law-thresholds/). Consent, export and erasure (T05) stay in the plan, because a customer above a line will ask for them. What buyers will ask for first: a data-processing agreement, where the data lies, and later a SOC 2 report (k).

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
| T65 | The Emirates: server there, Arabic, VAT, e-invoicing. No Saudi rules | Less |

Gates, their order and their targets stay. Money in them is in dollars. Proposed: three pilots at $500 each for 90 days, set-up included, $150 of it as a deposit.
