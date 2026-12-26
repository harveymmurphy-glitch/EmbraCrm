"""One customer is one company: an engine site with its own database, files and backup store.

commands.py calls these functions in the ops container, the only place that holds the database root
password and the backup keys. They run in the engine's sites folder, so a company's name is its folder.
"""

import gzip
import json
import os
import re
import secrets
import shutil
import subprocess
import time
from contextlib import contextmanager, suppress
from datetime import datetime
from importlib import import_module
from pathlib import Path
from zoneinfo import ZoneInfo

import frappe
import requests
from click import ClickException, echo
from filelock import FileLock, Timeout
from frappe.core.doctype.installed_applications.installed_applications import update_installed_apps_order
from frappe.database import drop_user_and_database
from frappe.database.mariadb.setup_db import get_root_connection
from frappe.desk.page.setup_wizard.setup_wizard import setup_complete
from frappe.geo.country_info import get_country_info
from frappe.installer import _new_site, update_site_config
from frappe.utils import now_datetime, nowdate
from frappe.utils.background_jobs import get_queue, get_queue_list, get_redis_conn
from frappe.utils.backups import new_backup
from frappe.utils.doctor import any_job_pending, purge_pending_jobs
from frappe.utils.password import decrypt
from frappe.utils.scheduler import enable_scheduler
from packaging.version import Version
from rq import Queue

from equip_core import brand, clients, customers
from equip_core import trade as trades

# The tools that a customer buys, and the engine's names for them.
APPS = {tool.lower(): app for app, tool in brand.TOOLS.items()}
NAME = re.compile(r"(?=.{1,80}$)([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*")
# With these settings the web server refuses a company, nothing is scheduled in it, and the jobs that the
# engine queues for it wait in queues of its own, where only finish_jobs() finds them.
CLOSED = ("maintenance_mode", "allow_reads_during_maintenance", "bench_id")
MEMORY = 60  # Seconds for which a web process keeps a company's settings.
# What a customer can set up to act or send by itself whenever a record is saved.
SENDERS = ("Notification", "Webhook", "Flow Trigger", "Automation Flow")


def create(site, company_name, time_zone, tools, trade=None, examples=False):
	check_trade(trade, tools)
	if examples and not trade:
		raise ClickException("The examples belong to a trade. Name one with --trade.")
	zones = get_country_info("United States").timezones
	if time_zone not in zones:
		raise ClickException(f"{time_zone} isn't one of these time zones: {', '.join(zones)}")
	with locked(site):
		if os.path.exists(site):
			raise ClickException(f"{site} already exists.")
		store = snapshots(site)
		if store:
			raise ClickException(f"{site} has {len(store)} old backups. Restore it or choose another name.")
		if store is None:
			restic(site, "init", check=True)
		# The name is kept, because the ERP needs it even if it comes later. The other is an address where nobody
		# is: the CRM lets the server that stands there, by default its makers', into the company without asking.
		kept = {"company_name": company_name, "mcp_gateway_url": "https://nobody.invalid"}
		with workplace(site):
			build(site, kept, install_apps=[*map(APPS.get, tools), "equip_core"])
			set_up(company_name, time_zone, "erp" in tools, trade)
			set_region()
			if examples:
				password = secrets.token_urlsafe(9)
				trades.fill(trade, password)
				frappe.db.commit()
				echo(f"The password of its invented staff: {password}")
			run_in(f"{site}_new", "execute", "equip_core.company.finish_jobs")
			publish(site)
	echo(f"{site} is ready. Its first backup starts. If that fails, run: bench backup-company {site}")
	backup(site)


def add_tool(site, tool, trade=None):
	"""Gives a company the tool that it lacks. That happens in a copy, which takes the company's place at the end.
	Until then the company is closed, or the copy would lack what people save. Whatever fails, it opens again
	as it was."""
	check_trade(trade, [tool])
	with locked(site), locked(site, ".backup", wait=600):
		if not os.path.exists(f"{site}/site_config.json"):
			raise ClickException(f"There is no company {site}.")
		connect(site)
		if APPS[tool] in frappe.get_installed_apps():
			if trade:
				raise ClickException(f"{site} has a CRM already. A trade shapes a new one.")
			echo(f"{site} has the {tool.upper()} already.")
			return
		clashes = name_clashes(APPS[tool])
		if clashes:
			raise ClickException(f"The {tool.upper()} has these too. Rename them first: {', '.join(clashes)}")
		settings = settings_of(site)
		# As long as this file is there, the next command opens the company again, even if this one is killed.
		write_settings(f"{site}/open.json", settings)
		try:
			echo(f"{site} is closed for some minutes.")
			close(site, settings)
			backup(site)
			with workplace(site):
				damage = rebuild(site, "latest", hold=False)
				if damage:
					raise ClickException("\n".join(["The company has a fault. Repair it first.", *damage]))
				choices = customers_choices()
				run_in(f"{site}_new", "install-app", APPS[tool])
				connect(f"{site}_new")
				zone = frappe.get_system_settings("time_zone")
				set_up(settings["company_name"], zone, tool == "erp", trade)
				for doctype, name, values in choices:
					frappe.get_doc(doctype, name).update(values).save()
				frappe.db.commit()
				run_in(f"{site}_new", "execute", "equip_core.company.finish_jobs")
				publish(site)
		except BaseException:
			reopen(site)
			raise
	wait_until_served(site)
	echo(f"{site} has the {tool.upper()} now.")


def backup(site):
	"""Takes one snapshot. The database goes first, so a file that is added meanwhile does no harm. One that
	is deleted in these seconds will be reported as missing."""
	with locked(site, ".backup"):
		if not os.path.exists(f"{site}/site_config.json"):
			raise ClickException(f"There is no company {site}.")
		connect(site)
		kept = {k: v for k, v in settings_of(site).items() if not k.startswith("db_")}
		# Without the note nobody knows, so a restore will migrate.
		labels = ",".join(map("=".join, kept.get("data_versions", {"frappe": "0"}).items()))
		# restic encrypts. The engine would do it a second time if the company ticked that box.
		frappe.local.system_settings = frappe.get_doc("System Settings").update({"encrypt_backup": 0})
		folder = Path(site, "backup")
		try:
			# ignore_conf, or the engine leaves out the tables that a "backup" setting names.
			packed = new_backup(
				ignore_files=True, ignore_conf=True, force=True, backup_path=str(folder)
			).backup_path_db
			# Plain, because a compressed dump changes everywhere and would be stored in full each time.
			with gzip.open(packed) as source, open(folder / "db.sql", "wb") as target:
				shutil.copyfileobj(source, target)
			(folder / "settings.json").write_text(json.dumps(kept))
			paths = [
				"backup/db.sql",
				"backup/settings.json",
				"public",
				"private",
				"--exclude=private/backups",
			]
			restic(site, "backup", *paths, "--host", site, "--tag", labels, cwd=site, check=True)
		finally:
			shutil.rmtree(folder, ignore_errors=True)


def restore(site, snapshot, replace, accept_damage):
	with locked(site):
		if os.path.exists(site) and not replace:
			raise ClickException(f"{site} exists. Add --replace to put the backup in its place.")
		with workplace(site):
			damage = rebuild(site, snapshot)
			for problem in damage:
				echo(problem, err=True)
			if damage and not accept_damage:
				raise ClickException("The backup is damaged and nothing was changed. See --accept-damage.")
			publish(site)
		echo(f"{site} is restored and in place. It can take a minute until the web server shows it.")
		# The copy left this out, because it visits every page that the customer wrote.
		connect(site)
		frappe.enqueue("frappe.search.website_search.build_index_for_all_routes", queue="long")
		wait_until_served(site)


def prove(site):
	"""Rebuilds the last snapshot beside the live company, checks it and deletes it again."""
	if not os.path.exists(site):
		raise ClickException(f"{site} doesn't exist.")
	with locked(site), workplace(site):
		damage = rebuild(site, "latest")
	if damage:
		raise ClickException("\n".join(damage))
	connect(site)
	update_site_config("restore_proven_on", nowdate())


@frappe.whitelist(allow_guest=True)
def uses_database(name: str) -> bool:
	"""Tells a restore whether this web process has noticed the company's new database."""
	return name == frappe.conf.db_name


@contextmanager
def locked(site, kind="", wait=0):
	if not NAME.fullmatch(site):
		raise ClickException(f"{site} can't be a company name. Use a web address such as abc.example.com")
	lock = FileLock(f"{site}{kind}.lock", is_singleton=True)
	try:
		held = lock.acquire(timeout=wait)
	except Timeout:
		raise ClickException(f"Another command is working on {site}.") from None
	with held:
		# A kill in add_tool() or in the last moment of publish() left the company closed, or its place empty. If this
		# command holds the lock already, it is closed on purpose.
		if lock.lock_counter == 1:
			if os.path.exists(f"{site}_new/open.json") and not os.path.exists(site):
				os.rename(f"{site}_new", site)
			reopen(site)
		yield


def reopen(site):
	with suppress(FileNotFoundError):
		settings = json.loads(Path(site, "open.json").read_text())
		let_in(settings, "account unlock")
		os.rename(f"{site}/open.json", f"{site}/site_config.json")


def let_in(settings, more=""):
	"""Makes the password in these settings the one that opens the company's database."""
	user = f"`{settings['db_user']}`@`%%`"
	database_root().sql(f"alter user if exists {user} identified by %s {more}", settings["db_password"])


@contextmanager
def workplace(site):
	"""<site>_new exists only inside this block. Nobody can give a company such a name."""
	discard(f"{site}_new")
	try:
		yield
	finally:
		discard(f"{site}_new")


def discard(folder):
	"""Deletes an unfinished company with its database and its queued jobs, but never a database that another
	folder names."""
	if os.path.exists(f"{folder}/site_config.json"):
		database = settings_of(folder)["db_name"]
		# Only these two places. Deeper down, a customer may have uploaded a file of that name.
		configs = [*Path().glob("*/site_config.json"), *Path().glob("replaced/*/site_config.json")]
		if sum(database in config.read_text(errors="replace") for config in configs) > 1:
			raise ClickException(
				f"{folder} names the database of another company. Look at it before going on."
			)
		shut(database)
		drop_user_and_database(database, database)
		for name in get_queue_list():
			Queue(f"{database}:{name}", connection=get_redis_conn()).delete()
	if os.path.exists(folder):
		shutil.rmtree(folder)


def build(site, kept, **options):
	"""Makes a closed company in <site>_new with a new database, empty or from a dump."""
	folder, database = f"{site}_new", f"_{secrets.token_hex(8)}"
	os.makedirs(folder, exist_ok=True)
	own = {"db_name": database, "db_user": database, "db_password": secrets.token_urlsafe(24)}
	closed = dict(zip(CLOSED, (1, 0, database), strict=True))
	write_settings(f"{folder}/site_config.json", kept | own | closed | {"db_type": "mariadb"})
	enter(folder)
	_new_site(
		database,
		folder,
		db_root_username="root",
		db_root_password=os.environ["DB_ROOT_PASSWORD"],
		admin_password=secrets.token_urlsafe(24),
		mariadb_user_host_login_scope="%",
		force=True,
		**options,
	)
	connect(folder)


def check_trade(trade, tools):
	if trade and "crm" not in tools:
		raise ClickException("A trade shapes a new CRM. Without one leave --trade out.")


def set_up(company_name, time_zone, books, trade=None):
	"""Finishes what was just installed. `books` says that the ERP is part of it. In a company that has the ERP
	already they are the customer's, and nothing here may touch them."""
	year = datetime.now(ZoneInfo(time_zone)).year
	# The engine does this only for what hasn't had it yet.
	result = setup_complete(
		{
			"language": "English",
			"country": "United States",
			"timezone": time_zone,
			"currency": "USD",
			"company_name": company_name,
			"chart_of_accounts": "United States - Chart of Accounts",
			"fy_start_date": f"{year}-01-01",
			"fy_end_date": f"{year}-12-31",
		}
	)
	if result["status"] != "ok" or (books and not frappe.db.exists("Company", company_name)):
		raise ClickException(f"The books of {company_name!r} could not be made. Check its legal name.")
	if books:
		frappe.get_doc("Stock Settings").update({"stock_uom": "Unit"}).save()
		frappe.get_doc("Accounts Settings").update({"enable_immutable_ledger": 1}).save()
		# The engine makes up three sales taxes for every company of the United States and puts one of them,
		# 6%, on each new quote, whatever the state.
		for kind in (
			"Sales Taxes and Charges Template",
			"Purchase Taxes and Charges Template",
			"Item Tax Template",
		):
			for name in frappe.get_all(kind, pluck="name"):
				frappe.delete_doc(kind, name)
		for name in frappe.get_all("Account", {"account_name": ("like", "ST %")}, pluck="name"):
			frappe.delete_doc("Account", name)
	tools = sorted(set(APPS.values()) & set(frappe.get_installed_apps()))
	# Always the same order, whichever came first, and ours last, so that it has the last word.
	update_installed_apps_order([*tools, "frappe", "equip_core"])
	if "crm" in tools:
		clients.prepare()
		# Or the CRM asks the first administrator what is settled here, and fills the company with examples.
		frappe.get_doc("FCRM Settings").update({"setup_completed": 1, "currency": "USD"}).save()
	if trade:
		trades.apply(trade)
	if len(tools) == 2:
		customers.connect()
	brand.apply()
	frappe.db.commit()
	note_versions()


def set_region():
	"""What a new company of the United States begins with. From then on these are the customer's settings."""
	settings = {
		"date_format": "mm/dd/yyyy",
		"enable_mcp": 0,  # the engine's door for outside AI programs, which it leaves open
		"enable_onboarding": 0,  # a tour of the engine under its own name
		# A page that somebody uploads and everybody may open could act as whoever opens it.
		"only_allow_system_managers_to_upload_public_files": 1,
	}
	frappe.get_doc("System Settings").update(settings).save()
	# The engine lets any stranger register a program, which then needs one click of a signed-in person.
	frappe.get_doc("OAuth Settings").update({"enable_dynamic_client_registration": 0}).save()
	frappe.get_doc("Print Settings").update({"pdf_page_size": "Letter"}).save()
	# Until now the engine counted in Indian time. So these jobs seem to come from the future, and none of them,
	# not even the one that sends email, would run for half a day.
	frappe.db.sql("update `tabScheduled Job Type` set creation = %s", now_datetime())
	frappe.db.commit()


def rebuild(site, snapshot, hold=True):
	"""Loads a snapshot into <site>_new, brings it up to the engine's version, returns what is wrong."""
	folder = f"{site}_new"
	found = [s for s in snapshots(site) or [] if snapshot in ("latest", s["short_id"], s["id"])]
	if not found:
		raise ClickException(f"{site} has no such backup.")
	engine, older = versions_of_engine(), False
	for app, version in (label.split("=") for label in found[-1]["tags"]):
		if app not in engine or Version(version) > Version(engine[app]):
			raise ClickException(f"The backup needs {app} {version}. This engine has {engine.get(app)}.")
		older = older or Version(version) < Version(engine[app])
	fetch = (site, "restore", found[-1]["id"], "--target", folder)
	restic(*fetch, "--include=/backup", check=True)
	files = restic(*fetch, "--exclude=/backup")
	dump = os.path.abspath(f"{folder}/backup/db.sql")
	with open(dump, "rb") as lines:
		tables = {line.split(b"`")[1].decode() for line in lines if line.startswith(b"CREATE TABLE `")}
	# The engine's loader drops every line with these words. It means the ones that start with /*! but would
	# also take a customer's record or field. MariaDB reads \\D as D, but only in texts. So the end of the
	# comment belongs to the words: the name of a form can't contain that.
	words = r"/^\/\*!/!s/SQL SECURITY DEFINER \*\//SQL SECURITY \\DEFINER *\//g"
	subprocess.run(["sed", "-i", words, dump], check=True)
	build(site, json.loads(Path(folder, "backup/settings.json").read_text()), source_sql=dump)
	shutil.rmtree(f"{folder}/backup")
	damage = lost_tables(tables)
	if hold:
		hold_emails()
	if older:
		switch_senders(1, -1)
		run_in(folder, "migrate", "--skip-search-index")
		run_in(folder, "execute", "equip_core.company.finish_jobs")
		connect(folder)
		switch_senders(-1, 1)
	enable_scheduler()
	frappe.db.commit()
	damage += problems(folder)
	if files.returncode:
		damage.append("Some files could not be fetched. restic names them above.")
	return damage


def versions_of_engine():
	return {app: import_module(app).__version__ for app in Path("apps.txt").read_text().split()}


def note_versions():
	"""Runs after every migration. After an engine update a company's data is still of the version before, until
	then. The note stands in the settings, because the engine's own record can be edited by the company's
	administrator."""
	engine = versions_of_engine()
	update_site_config("data_versions", {app: engine[app] for app in frappe.get_installed_apps()})


def hold_emails():
	"""Emails waiting in the backup may have gone out since, so a person looks before sending resumes. This is
	the engine's own switch, but written straight into its table: saving a record would set off whatever the
	customer made to act on one."""
	row = {"parent": "__default", "defkey": "suspend_email_queue"}
	frappe.db.delete("DefaultValue", row)
	row |= {"name": secrets.token_hex(5), "parenttype": "__default", "parentfield": "system_defaults"}
	frappe.db.bulk_insert("DefaultValue", [*row, "defvalue"], [(*row.values(), 1)])
	frappe.db.commit()
	frappe.clear_cache()  # the engine remembers all defaults


def switch_senders(old, new):
	"""Migrating saves records, but a copy must not tell anyone. So on (1) becomes -1 until it is finished."""
	for sender in SENDERS:
		frappe.db.sql(f"update `tab{sender}` set enabled = {new} where enabled = {old}")
	frappe.db.commit()
	frappe.clear_cache()  # the engine remembers which ones are on


def close(site, settings):
	"""Closes a company and waits until nothing is saved there any more, or people would be told that something is
	saved and it would be gone with the old database."""
	# No bench_id as in a copy, or jobs that are still running would add others that nobody runs.
	settings = settings | {"maintenance_mode": 1, "allow_reads_during_maintenance": 0}
	write_settings(f"{site}/site_config.json", settings)
	time.sleep(MEMORY)
	wait_until_idle(site, settings["db_user"])
	# What has begun and not come to the database yet, such as a slow upload, can't be seen. It still has the old
	# password. So it ends with an error, and whoever sent it knows.
	settings["db_password"] = secrets.token_urlsafe(24)
	write_settings(f"{site}/site_config.json", settings)
	let_in(settings)
	wait_until_idle(site, settings["db_user"])


def wait_until_idle(site, user):
	root = database_root()
	for _ in range(600):
		connections = root.sql("select 1 from information_schema.processlist where user = %s", user)
		if not connections and not any_job_pending(site):
			return
		time.sleep(1)
	raise ClickException(f"Somebody or something still works in {site}. Try again later.")


def name_clashes(app):
	"""What the customer has made and the app would replace, because it brings one of the same name."""
	own = {"DocType": {"custom": 1}, "Report": {"is_standard": "No"}, "Print Format": {"standard": "No"}}
	found = []
	for kind, made_here in own.items():
		for name in frappe.get_all(kind, made_here, pluck="name"):
			file = f"*/{frappe.scrub(kind)}/{frappe.scrub(name)}/{frappe.scrub(name)}.json"
			if any(Path(frappe.get_app_path(app)).glob(file)):
				found.append(f"{kind} {name}")
	return found


def customers_choices():
	"""What the customer may have changed and ERPNext's installer sets back: how pages are printed, the default
	letterhead, which roles a profile gives, the engine's tour."""
	names = [("Print Settings", "Print Settings"), ("System Settings", "System Settings")]
	for doctype in ("Role Profile", "Letter Head"):
		names += [(doctype, name) for name in frappe.get_all(doctype, pluck="name")]
	return [(*name, frappe.get_doc(*name).as_dict(no_default_fields=True)) for name in names]


def run_in(folder, *command):
	"""Runs an engine command in a copy, as a process of its own. What a customer wrote may run in there, and
	may never end. So it gets no secrets and two hours at most, and Ctrl-C ends it."""
	env = {k: v for k, v in os.environ.items() if k != "DB_ROOT_PASSWORD" and not k.startswith("RESTIC_")}
	try:
		subprocess.run(["bench", "--site", folder, *command], env=env, timeout=7200, check=True)
	except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
		raise ClickException(
			f"Nothing was changed, because the copy could not be finished. {error}"
		) from None


def finish_jobs():
	"""Runs what the engine queued while it built this company, before the name <site>_new goes away. The
	queue library's own worker won't do, because it goes on after a job has failed."""
	queues = [get_queue(name) for name in get_queue_list()]
	while jobs := [job for queue in queues for job in queue.jobs]:
		for job in jobs:
			job.perform()
			job.delete()


def lost_tables(tables):
	"""Compares the tables in the dump with what the company should have. The engine makes some of them again by
	itself, so afterwards nobody could tell. The others are made here, empty, so that the rest works."""
	own = ("__Auth", "tabSeries", "tabSessions")
	found = [f"The engine's table {name} is missing." for name in own if name not in tables]
	for doctype in frappe.get_all("DocType", {"issingle": 0, "is_virtual": 0}, pluck="name"):
		if f"tab{doctype}" not in tables:
			found.append(f"The table of {doctype} is missing.")
			try:
				frappe.db.updatedb(doctype)
			except Exception as error:  # a form that never had a table, because the engine couldn't make it
				found.append(f"It can't be made again: {error}")
	return found


def problems(folder):
	found = []
	if "erpnext" in frappe.get_installed_apps():
		difference = frappe.db.sql("select round(sum(debit) - sum(credit), 2) from `tabGL Entry`")[0][0]
		if difference:
			found.append(f"Debits and credits differ by {difference}.")
	for row in frappe.db.sql("select * from `__Auth` where encrypted = 1", as_dict=True):
		try:
			decrypt(row.password)
		except frappe.ValidationError:
			found.append(f"The stored {row.fieldname} of {row.doctype} {row.name} can't be read.")
	for url in frappe.get_all("File", {"is_folder": 0, "file_url": ("like", "/%files/%")}, pluck="file_url"):
		if not Path(folder, "public" if url.startswith("/files/") else "", url.lstrip("/")).exists():
			found.append(f"The file {url} is missing.")
	return found


def publish(site):
	"""The last step: the old company steps aside, the finished one takes its name and opens. By then only
	renames are left, which need no room on the disk and are never half done."""
	folder = f"{site}_new"
	with locked(site, ".backup", wait=600):
		opened = {k: v for k, v in settings_of(folder).items() if k not in CLOSED}
		write_settings(f"{folder}/open.json", opened)
		if os.path.exists(site):
			retire(site)
		os.rename(folder, site)
		os.rename(f"{site}/open.json", f"{site}/site_config.json")


def retire(site):
	"""Shuts the old company's database and moves its folder aside. Nothing is deleted."""
	try:
		user = settings_of(site)["db_user"]
	except (OSError, ValueError, KeyError) as error:
		echo(f"The old settings can't be read ({error}), so the old database stays open.", err=True)
		user = "_unknown"
	os.makedirs("replaced", exist_ok=True)
	try:
		shut(user)
		purge_pending_jobs(site=site)
		os.rename(site, f"replaced/{site}-{time.strftime('%Y%m%d-%H%M%S')}")
	except BaseException:
		database_root().sql(f"alter user if exists `{user}`@`%` account unlock")
		raise


def shut(user):
	"""Locks a company's database user and ends its connections, which web processes keep open."""
	root = database_root()
	root.sql(f"alter user if exists `{user}`@`%` account lock")
	root.sql(f"kill user `{user}`")


def wait_until_served(site):
	"""Web processes keep a company's settings for up to a minute."""
	address = f"{os.environ['WEB_SERVER']}/api/method/equip_core.company.uses_database"
	for _ in range(120):
		with suppress(requests.RequestException):
			answer = requests.get(
				address, {"name": settings_of(site)["db_name"]}, headers={"Host": site}, timeout=10
			)
			if answer.ok and answer.json()["message"]:
				return
		time.sleep(1)
	raise ClickException(f"{site} is restored, but the web server doesn't show it yet.")


def snapshots(site):
	"""The company's snapshots, oldest first. None when it has no store."""
	try:
		answer = restic(site, "snapshots", "--json", capture_output=True, timeout=30)
	except subprocess.TimeoutExpired:  # restic itself would go on trying for a quarter of an hour
		raise ClickException("The backup store doesn't answer.") from None
	if answer.returncode == 10:
		return None
	if answer.returncode:
		raise ClickException(f"The backup store can't be used: {answer.stderr.strip()}")
	return json.loads(answer.stdout)


def restic(site, *command, **options):
	store = {"RESTIC_REPOSITORY": f"{os.environ['RESTIC_REPOSITORY']}/{site}"}
	try:
		return subprocess.run(["restic", *command], env=os.environ | store, text=True, **options)
	except subprocess.CalledProcessError:
		raise ClickException(f"restic {command[0]} failed. Its own message is above.") from None


def database_root():
	enter("")
	frappe.flags.root_login, frappe.flags.root_password = "root", os.environ["DB_ROOT_PASSWORD"]
	return get_root_connection()


def enter(folder):
	"""Makes this the company that the engine's functions work on, or none. Without destroy() the engine
	would silently stay in the last one."""
	if folder:
		Path(folder, "logs").mkdir(exist_ok=True)  # the engine can't use a database without it
	frappe.destroy()
	frappe.init(folder)


def connect(folder):
	enter(folder)
	frappe.connect()


def settings_of(folder):
	return json.loads(Path(folder, "site_config.json").read_text())


def write_settings(path, settings):
	"""All at once, so that a kill or a power cut leaves either the old settings or the new ones."""
	with open(f"{path}.draft", "w") as draft:
		json.dump(settings, draft, indent=1)
		draft.flush()
		os.fsync(draft.fileno())
	os.rename(f"{path}.draft", path)
