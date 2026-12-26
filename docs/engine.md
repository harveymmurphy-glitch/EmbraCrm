# Engine facts, read in the pinned source

Frappe 16.68.0, ERPNext 16.64.1. Read on 2026-12-25. Check a line again after an engine update. Paths are inside `apps/` of the engine.

**Companies (the engine calls one a site)**

- `bench new-site` gives every company a random database name, so a second restore can't land on the first one's database. `--source-sql` builds a company from a dump. `frappe/frappe/installer.py`
- A dump does not carry `encryption_key` from `site_config.json`. Without the old key, stored passwords can't be read, and the engine silently makes a new key. `frappe/frappe/utils/password.py`
- A company built from a dump starts with its scheduler off. `installer.py`, `_new_site`
- The set-up wizard runs from code: `frappe.desk.page.setup_wizard.setup_wizard.setup_complete(args)`. If `email` is given it makes that user a System Manager.
- `bench backup` makes a gzip dump and tar files. Copying to outside storage is no longer part of Frappe.

**For the United States** (found while building US1)

- ERPNext has a checked US chart of accounts, a US address form, and `regional/united_states/setup.py`, which adds `exempt_from_sales_tax` to Customer, Quotation, Sales Order and Sales Invoice, `irs_1099` to Supplier, and the IRS 1099 report and form. Bank feeds come through Plaid (`erpnext_integrations`).
- Every new company of the United States gets three invented sales taxes (4%, 6%, 6.25%), the 6% as the default for each new quote. `setup/setup_wizard/data/country_wise_tax.json`. `create-company` deletes them. A second company inside the same site would get them again (T48).
- There is no link to a sales tax service: the TaxJar one was taken out in version 15. `patches/v15_0/delete_taxjar_doctypes.py`
- Without a time zone the engine counts in Asia/Kolkata (`get_system_timezone` in `frappe/frappe/utils/data.py`). Everything installed before the zone is set carries Indian time stamps, and a scheduled job counts from its `creation`. `is_event_due` counts in local time, so on the night the clocks change it is an hour off.
- Times show in 24 hours only (`time_format` of System Settings): no AM and PM (T03).
- A setting written with `set_single_value` doesn't reach the screen's defaults; save the settings record instead.

**Switches that matter to our rules**

- Server scripts can be switched on only in `sites/common_site_config.json`, key `server_script_enabled`. Off when it is absent. `frappe/frappe/utils/safe_exec.py`
- `System Health Report` already checks scheduler, workers, queues, email, errors, database size and storage for one company. System Manager only.

**New in version 16, not in older documentation**

- Flow: AI agents inside Frappe (`Flow Provider`, `Flow Model`, `Flow Agent`, `Flow Run`, `Flow Trigger`). It does nothing until a System Manager enters a provider key. Its assistant can change records by itself, which breaks our AI rules, so no customer role may hold System Manager or Flow User. T10 must read it before writing any AI code.
- The rail at the left of the screen is the `Dock`; an app that extends another uses `mount_on` instead of its own app tile.
- Tests: `from frappe.tests import IntegrationTestCase, UnitTestCase`.

**Surprises met while building T02a**

- `frappe.init()` does nothing when a company is already open in the process. Call `frappe.destroy()` first, or you work on the wrong one.
- `setup_complete` answers "ok" also when the legal name is empty or was changed on the way, and then the company has no books.
- Work that the engine queues while it builds a company carries the name of that moment and fails after a rename. `bench_id` in `site_config.json` gives a company queues of its own.
- A dump is loaded through `sed`, which drops every line that ends a view's `SQL SECURITY DEFINER */`, a customer's record with these words included. `frappe/frappe/database/db_manager.py`
- Web processes keep a company's settings for up to 60 seconds. A request refused by maintenance mode can leave its database connection open, and `DROP DATABASE` then waits for ever. End the connections first.
- The tick "encrypt backups" in a company's System Settings changes what `new_backup` writes. `frappe/frappe/utils/backups.py`
- `maintenance_mode` still lets people read, unless `allow_reads_during_maintenance` is 0.

**What acts when a record is saved** (found by the auditors of T02a; needed again for T07, T09 and T10)

- From `Document.run_method`: notifications, webhooks, server scripts (off in our set-up), automations (`Automation Flow`). From `doc_events["*"]` in `frappe/hooks.py`: AI triggers (`Flow Trigger`), assignment rules, workflow actions, milestones, and in ERPNext service level agreements.
- While the engine migrates, webhooks, AI triggers and automations are silent. Notifications and assignment rules are not.
- Which notifications and webhooks are on is kept in the cache without an end date. After a change by SQL call `frappe.clear_cache()`.
- To write without setting anything off: `frappe.db.sql`, `frappe.db.bulk_insert`, `frappe.db.delete`, `frappe.db.set_single_value`. `frappe.db.set_default` does save a record.

**More surprises**

- `bench migrate` queues a job that visits every published page, the customer's own templates included, unless it gets `--skip-search-index`.
- `frappe.db.table_exists` and `get_tables` answer from the cache unless they get `cached=False`. Loading a dump makes a lost `__Auth` again, and migrating makes some other lost tables again, empty and without a word. `frappe.db.updatedb(doctype)` makes one on purpose.
- Saving a form commits its record before its table is made. When making the table fails, the record stays, and saving it again says "Duplicate entry". `frappe/frappe/database/database.py`, `updatedb`
- Any signed-in user may add rows of defaults to his own User record, with a name of his choice.
- `Installed Applications` can be edited by a System Manager. `after_migrate` hooks run last in a migration.
- When a function called by `bench execute` fails, the last line is a `NameError`. The real error stands above it.
- Installing and migrating start an AI helper process (`flow serve`) in the container they run in. `flow_server_manager` in `common_site_config.json` hands it to a process manager instead. Read `frappe/frappe/flow/daemon/lifecycle.py` before T02c and T10.
- `rq` workers take Ctrl-C and SIGTERM for "stop after this job" and then end as if all went well.

**restic and rclone** (tried out on 2026-12-25 with restic 0.20.0 and rclone 1.76.1, for T02b)

- `restic forget --group-by host --keep-within 2d --keep-within-daily 35d --keep-within-monthly 1y --prune` keeps what the spec asks for. The spans count from the newest snapshot, not from today. Without `--group-by host` snapshots of an old folder are never thinned.
- Exit codes: 10 no store there, 11 the store is locked. `forget` locks the whole store; a backup beside it ends with 11 unless it gets `--retry-lock`.
- `restic unlock` clears the lock of a dead process on the same host name at once, of another host name after 30 minutes. In containers every container has a host name of its own.
- A restic outlives a killed parent, unless it is started with `setpriv --pdeathsig KILL`. A Python process that gets Ctrl-C tidies up; one that is killed by force doesn't. `timeout --signal=INT --kill-after=60` does both.
- A backup that is cut off has sent its packs but no index, so the next one sends all again. `restic repair index` cures that.
- A proof on the server that made the copy reads folder lists from restic's cache, even if they are gone from the store. `--no-cache` shows the truth.
- `restic copy` into a store that isn't there: first `restic init --from-repo … --copy-chunker-params`, or nothing is shared between the two. Tags, host and time of a snapshot are copied; its id is a new one.
- `rclone serve restic --append-only` refuses to delete or overwrite anything but locks (403). Junk under a new name is accepted; `restic snapshots` then complains but goes on.
- healthchecks.io tells a person only when a check changes its state.

**Frappe CRM 16.10.0, tried on 2026-12-26 beside our app in a throw-away system** (commit 3f710ff8, needs Frappe 16.63 or newer; in our engine since T03)

- `bench get-app` rewrites `apps.txt` and drops equip_core: write the list again.
- Brand: `FCRM Settings`, fields `brand_name`, `brand_logo`, `favicon`; also `disable_onboarding`, `setup_completed`, `enable_morning_digest` (on by default; the email names clients and their tasks), `currency`, `enable_forecasting` (makes value and date of a deal required).
- Stages: `CRM Deal Status` (`deal_status`, `position`, `probability`, `color`, `type` Open, Ongoing, On Hold, Won or Lost) and `CRM Lead Status`. The default ones can be deleted while unused. Lists: `CRM Lead Source`, `CRM Lost Reason`.
- Fields of a trade: Custom Fields on `CRM Deal`, then name them in the JSON of `CRM Fields Layout` "CRM Deal-Side Panel", "CRM Deal-Quick Entry" and "CRM Deal-Data Fields".
- Words of a trade: one `Translation` for each, language `en` ("Deals" to "Care requests"). The line "created this deal" in the history doesn't follow.
- One board for everybody: `CRM View Settings` with `type` kanban, `public` 1, `title_field`, `kanban_fields`, `kanban_columns`, `route_name` "Deals". `user` must be an empty text, not NULL, or nobody sees it. First view for all: `frappe.db.set_default("crm_default_view:CRM Deal", name)`.
- Link to the ERP in the same company: `ERPNext CRM Settings` (`enabled`, `erpnext_company`, `create_customer_on_status_change`, `deal_status`, `won_deal_status`, `lost_deal_status`, `default_deal_loss_reason`) and, in ERPNext's `CRM Settings`, `enable_frappe_crm_data_synchronization`. Without the second one a deal can't be won: error 417. Then "Won" makes the Customer, and "Create Quotation" stands on the deal.
- Rights: Sales User sees own and assigned deals, Sales Manager all (`crm/permissions/org_hierarchy.py`). Sales User may create, change and delete stages, lost reasons and public lists, and export.
- Its pages load `https://pulse.m.frappe.cloud/assets/pulse/js/pulse_client.js` even with `enable_telemetry` 0 (`frappe/ui/src/telemetry/pulse.ts`). A `Content-Security-Policy` header with `script-src 'self' 'unsafe-inline' 'unsafe-eval'` and `connect-src 'self'` stopped it, and board, record and dashboard worked on. Live updates need their own address in `connect-src`.
- It calls outside from the server for exchange rates (`crm/api/exchange_rate.py`), company look-up (`crm/domain_enrichment/`), lead import (`crm/lead_syncing/`) and telephony. All idle until set up, except exchange rates when a deal has a second currency.

**A tool that comes later** (T03, 2026-12-26)

- `maintenance_mode` stops new requests and new jobs, not those that have begun. A request or job holds a database connection until it ends, so `information_schema.processlist` shows whether somebody still works. A connection that is cut makes itself anew, with a transaction half done: wait, don't kill.
- A scheduled job that meets a closed company is refused, isn't marked as done and runs later. `bench_id` in a company's settings gives it a queue of its own, but jobs which others add there afterwards are never read.
- `install-app erpnext` replaces a DocType, report, print format or page of the customer that has the same name, sets print settings, the default letterhead and the role profiles of its own names back, and turns the tour (`enable_onboarding`) on. Nothing else of a company changed: compared before and after, all tables.
- A web process with `developer_mode` keeps the list of a company's apps for as long as it lives.
- `/api/method/frappe.integrations.oauth2.register_client` lets any stranger register a program, `OAuth Settings` switches it off. `allowed_embedding_domains` of a web form goes into `Content-Security-Policy` as it is typed, semicolons and further rules included.
- Files under `/files` and `/assets` are sent by the web server itself and pass no `after_request`: a public HTML file runs in our name. For now only administrators may upload public files (`System Settings`); the web server of T02c must send `/files` as an attachment or with a rule that runs nothing.

**Frappe CRM and people without a firm** (T03 and T07, 2026-12-26)

- Start page, boards, lists and notices call a deal by its `organization`; `lead_name` stands in only in notices, notes and calls. Search looks at organization, email and mobile.
- `crm.fcrm.doctype.crm_deal.crm_deal.create_deal` puts a typed organization name on the organization that has it already, and takes an existing contact whose phone or email is exactly the same.
- So does its conversion of a lead, which also overwrites the lead with the found contact's name and numbers. `extend_doctype_class` in `hooks.py` puts methods of ours before those of the CRM's class.
- The form for a new deal shows the server's errors at its very end, out of sight on a laptop. A `CRM Form Script` with `onBeforeCreate()` can ask before (`this.createDialog`, `this.call`, `this.throwError`). Its `this.doc` can't be sent as it is; copy the fields one by one.
- `before_insert` runs after the links were checked and their fields copied. Whoever changes a link there calls `_validate_links()` again, or the deal keeps the name and the number of the wrong contact.
- Deal numbers are given again after a deletion. Its link to ERPNext finds a customer by that number or by the organization's name (`erpnext_crm_settings.py` in the CRM, `erpnext/crm/frappe_crm_api.py`), so both can lead to a stranger's account.
- `CRM Product` with `sync_products` on changes, renames and shares the ERP's items.
- Shared lists that aren't `public` save themselves on any change by anybody. A phone opens the first list that is marked as default, in the order leads, deals, contacts, organizations.
- Start pages and dashboard are records of `CRM Dashboard`: "Home - Agent Default", "Home - Manager Default", "Manager Dashboard".
- A contact's page opens the form for a new deal with the text in `company_name` as its client. For new records of one kind all forms share one document in the page's memory, which is never emptied: what was typed or chosen for the last record stands in the next form, a chosen organization unseen. A form script gets `onLoad` once, some time after the first of these forms has opened, and `onBeforeCreate` each time. Its `getMeta()` returns nothing while the fields are still on their way; `this.doc.__v_raw` holds all values. A click beside a form closes it, except the one for notes.
- Saving a contact reads every linked record again (`set_link_title`), without a lock. A record that another request has just made isn't seen, and the save fails.
- In the short form the names of the sections matter: `contact_section`, `contact_details_section`, `organization_section`, `organization_details_section` drive its two switches.
- Only its makers can change: the button "Enrich", dates like "25 Dec, 04:07 pm", amounts like "$ 2,800.00", the legend of "Sales trend".
