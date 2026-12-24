# Review log

Four reviewers audited every draft. Each was a separate Claude agent, told to reject by default, that had not seen the plan being made. No human expert has reviewed it yet.

## Round 1: four rejections, 46 defects

| Reviewer | Why they rejected it | What changed |
| --- | --- | --- |
| Commercial, 11 defects | Judgement, not data, picked the industries. No Indian figures. Direct rivals missing. No rupee prices. No plan to win ten customers | Data-only ranks published and the ranking labelled a hypothesis. Indian company and factory figures added. Rupee prices showed Odoo is cheap, so the claim of a price edge was dropped. Customer plan, prices and cash check added |
| Finance and ERP, 12 defects | Ledger, period lock and edit log arrived after the first invoice. The Tally link ran one way, so balances went wrong. No rule for late or negative stock. Invoices created offline could be invalid. One person could raise and approve a purchase | The plan stopped writing its own ledger and adopted the ERPNext engine. Two-way Tally link, stock rules, server-side invoices, cut-over kit and approvals added |
| Architecture and security, 11 defects | One shared database could leak a customer’s prices to another. A supplier’s message could steer the AI. A retry could send an order twice. One customer could not be restored alone. One person held every key | One database per customer. AI limited to one customer and blocked from acting on outside text. Retry keys, restore targets, privacy and security before the first pilot |
| Delivery, 12 defects | Dates showed when code would finish, not when customers could use it. Fifteen tasks were missing. One gate could never pass. Holidays, selling and support were missing | Missing tasks, waits, holidays and wider error added. Gates got latest dates and consequences. A service edition was moved ahead of the ERP to earn sooner |

## Round 2: four approvals with conditions

| Reviewer | Conditions | Where they are met |
| --- | --- | --- |
| Commercial | Say plainly when Odoo is cheaper. State a set-up fee. Price by company size. Start with one trade. Don’t claim a full system before it ships. Show the cash | Competitors, Industries, Selling |
| Finance and ERP | Name an owner for every record in every edition. Write the job-margin rules. Keep copies of ledger rows the engine rewrites. Relabel features the engine doesn’t have. Correct the tax statements | Architecture rules, Feature list |
| Architecture and security | Drop the claim that separate databases stop every leak. Test caches and shared services. Patch monthly. Name the e-invoice gateway. Sign the Tally program. Keep GPL code out of phone and Windows apps. Train a stand-in | Architecture rules |
| Delivery | Admit that an earlier run had been trimmed. Add the missing tasks. Reset the gates. Add a cash stop. Check engine claims on the stable release | Timeline, Scores and estimates, Feature list |

## Round 3: check of the finished text

Three reviewers rejected the text and one approved it subject to corrections. All said the structure was sound. Between them they found 20 lines that were wrong or contradicted another line. The main ones:

- Parts taken from stock or a van had no cost, so service margin looked too high.
- The shortcut to deliver both products started before the controls it needs.
- The cash table left out the second engineer, accountant and insurance that the plan requires.
- The Service gate asked for more customers than the cash table expected.
- The three-year date was called the full ERP, although factory, distribution and rental come later.
- Odoo was called cheaper in general. That holds only against the ERP edition below about 65 staff.
- The text claimed the strictest dates, although some trimmed task sizes remained.

All were corrected.

## Round 4: final verdicts

| Reviewer | Verdict |
| --- | --- |
| Commercial | Approve with open points, once its corrections were made. It did not reread them |
| Finance and ERP | Approve with open points, after rereading the corrections |
| Architecture and security | Approve with open points, after rereading. It asked for three more line fixes, now made |
| Delivery | Approve with open points, once its corrections were made. It asked for no further round |

## Points still open

- **Customers:** will three firms pay a deposit, will they choose this over Odoo at these prices, and does set-up really take two weeks?
- **Accountant:** the tax and record-keeping points listed under Architecture rules.
- **Lawyer:** the open-source licences, the privacy law and breach-reporting times.
- **Vendors:** the price of the e-invoice gateway, and what an Odoo light user may do.
- **You:** how many hours of real work Claude Pro covers in a week. Measure it on the first five tasks.
