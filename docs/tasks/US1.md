# US1 The system for the United States instead of India

The owner, 2026-12-25: "we need to make this program for US, not for India". Risk: normal. It changes what a new company starts with; it computes no tax and moves no money. Owner: ERP and finance lead. Expected: fewer lines than before in `equip_core/`, about ten changed lines in `dev/`.

**What the operator can do.** `bench create-company abc.example.com --name "ABC Pumps LLC" --time-zone America/Chicago` makes a US company: US dollars, the US chart of accounts, a calendar year, its own time zone, dates as 12/25/2026, Letter paper, items counted in "Unit" (the engine's "Nos" is Indian usage), corrections only by new entries (immutable ledger). The rest of T02a stays as it is.

**What goes.** The India Compliance app and its Python packages, `--gstin`, the Indian set-up, and its tests. No customer has it yet, so nothing needs moving; a development system made before is thrown away once with `docker compose -f dev/compose.yaml down -v`.

**Features used.** ERPNext's own US chart (`accounts/doctype/account/chart_of_accounts/verified/us_chart_of_accounts.json`), its US address form, and what it adds for US companies: "exempt from sales tax" on customers, quotes, orders and invoices, "1099 reporting" on suppliers, the 1099 report and form (`regional/united_states/setup.py`).

**Rules**

1. The time zone has no default: a wrong one would date every document and reminder wrong without a word. It must be one of the engine's time zones of the United States.
2. No tax is made up. The engine gives every new US company three invented sales tax templates (4%, 6%, 6.25%) and puts 6% on each new quote, whatever the state. They are deleted. Which tax applies comes with T08, from US2.
3. The engine counts in Indian time until a company's time zone is set. So its scheduled jobs would seem to come from the future, and nothing, not even email, would run in the first half day. Their time stamps are put right.
4. The engine's code stays untouched, as always.

**Acceptance tests**

1. Create: country, currency, chart, year and time zone as above; a date shows as 12/25/2026, a page is Letter, a new item counts in "Unit"; no scheduled job comes from the future; a new quote has no tax; a US address prints as "Austin, TX 78701" without the country; the ledger is immutable.
2. Refused before anything is made: no time zone, one outside the United States, one that doesn't exist.
3. Work that the engine queues while it makes the company is finished before the company opens.
4. `dev/setup.sh` from nothing, `dev/test_setup.sh` and `dev/test.sh` pass; `frappe`, `erpnext` and `equip_core` are the only apps; nothing of our own names India, GST, rupees or an Indian place any more, except the history in docs/.
