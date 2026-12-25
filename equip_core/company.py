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
from importlib import import_module
from pathlib import Path

import frappe
import requests
from click import ClickException, echo
from filelock import FileLock, Timeout
from frappe.database import drop_user_and_database
from frappe.database.mariadb.setup_db import get_root_connection
from frappe.desk.page.setup_wizard.setup_wizard import setup_complete
from frappe.installer import _new_site, update_site_config
from frappe.utils import getdate, nowdate, strip_html
from frappe.utils.background_jobs import get_queue, get_queue_list
from frappe.utils.backups import new_backup
from frappe.utils.doctor import purge_pending_jobs
from frappe.utils.password import decrypt
from frappe.utils.scheduler import enable_scheduler
from india_compliance.gst_india.utils import validate_gstin
from packaging.version import InvalidVersion, Version

NAME = re.compile(r"(?=.{1,80}$)([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*")
# With these settings the web server refuses a company, nothing is scheduled in it, and the jobs that the
# engine queues for it wait in queues of its own, where only finish_jobs() finds them.
CLOSED = ("maintenance_mode", "allow_reads_during_maintenance", "bench_id")
# What a customer can set up to send something by itself whenever a record is saved.
SENDERS = ("Notification", "Webhook", "Flow Trigger")


def create(site, company_name, gstin=None):
	with locked(site):
		if os.path.exists(site):
			raise ClickException(f"{site} already exists.")
		store = snapshots(site)
		if store:
			raise ClickException(f"{site} has {len(store)} old backups. Restore it or choose another name.")
		enter("")
		try:
			gstin = validate_gstin(gstin)
		except frappe.ValidationError as error:
			raise ClickException(strip_html(str(error))) from None
		if store is None:
			restic(site, "init", check=True)
		with workplace(site):
			build(site, {}, install_apps=["equip_core"])
			set_up_for_india(company_name, gstin)
			finish_jobs(f"{site}_new")
			publish(site)
	try:
		backup(site)
	except Exception as error:
		message = f"{site} is ready, but its first backup failed. Run: bench backup-company {site}"
		raise ClickException(message) from error


def backup(site):
	"""Takes one snapshot. The database goes first, so a file that is added meanwhile does no harm. One that
	is deleted in these seconds will be reported as missing."""
	with locked(f"{site}.backup"):
		if not os.path.exists(f"{site}/site_config.json"):
			raise ClickException(f"There is no company {site}.")
		connect(site)
		labels = ",".join(f"{app}={version}" for app, version in versions_of_data().items())
		kept = {k: v for k, v in settings_of(site).items() if not k.startswith("db_") and k not in CLOSED}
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
def locked(name, wait=0):
	if not NAME.fullmatch(name):
		raise ClickException(f"{name} can't be a company name. Use a web address such as abc.example.in")
	try:
		lock = FileLock(f"{name}.lock").acquire(timeout=wait)
	except Timeout:
		raise ClickException(f"Another command is working on {name}.") from None
	with lock:
		yield


@contextmanager
def workplace(site):
	"""<site>_new exists only inside this block. Nobody can give a company such a name."""
	discard(f"{site}_new")
	try:
		yield
	finally:
		discard(f"{site}_new")


def discard(folder):
	"""Deletes an unfinished company with its database, but never a database that another folder names."""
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
	if os.path.exists(folder):
		shutil.rmtree(folder)


def build(site, kept, **options):
	"""Makes a closed company in <site>_new with a new database, empty or from a dump."""
	folder, database = f"{site}_new", f"_{secrets.token_hex(8)}"
	os.makedirs(folder, exist_ok=True)
	own = {"db_name": database, "db_user": database, "db_password": secrets.token_urlsafe(24)}
	closed = dict(zip(CLOSED, (1, 0, database), strict=True))
	write_settings(folder, kept | own | closed | {"db_type": "mariadb"})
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


def set_up_for_india(company_name, gstin):
	today = getdate()
	year = today.year if today.month >= 4 else today.year - 1
	result = setup_complete(
		{
			"language": "English",
			"country": "India",
			"timezone": "Asia/Kolkata",
			"currency": "INR",
			"company_name": company_name,
			"company_gstin": gstin,
			"chart_of_accounts": "India - Chart of Accounts",
			"fy_start_date": f"{year}-04-01",
			"fy_end_date": f"{year + 1}-03-31",
			"enable_audit_trail": 1,
		}
	)
	if result["status"] != "ok" or not frappe.db.exists("Company", company_name):
		raise ClickException(f"The books of {company_name!r} could not be made. Check its legal name.")
	frappe.db.set_single_value("Accounts Settings", "enable_immutable_ledger", 1)
	frappe.db.commit()


def rebuild(site, snapshot):
	"""Loads a snapshot into <site>_new, brings it up to the engine's version, returns what is wrong."""
	folder = f"{site}_new"
	found = [s for s in snapshots(site) or [] if snapshot in ("latest", s["short_id"], s["id"])]
	if not found:
		raise ClickException(f"{site} has no such backup.")
	engine = versions_of_engine()
	for app, version in (label.split("=") for label in found[-1]["tags"]):
		if Version(version) > Version(engine.get(app, "0")):
			raise ClickException(f"The backup needs {app} {version}. This engine has {engine.get(app)}.")
	fetch = (site, "restore", found[-1]["id"], "--target", folder)
	restic(*fetch, "--include=/backup", check=True)
	files = restic(*fetch, "--exclude=/backup")
	dump = os.path.abspath(f"{folder}/backup/db.sql")
	# The engine's loader drops every line with these words, also a customer's record. MariaDB reads \\D as D.
	subprocess.run(["sed", "-i", r"/^(/s/SQL SECURITY DEFINER/SQL SECURITY \\DEFINER/g", dump], check=True)
	build(site, json.loads(Path(folder, "backup/settings.json").read_text()), source_sql=dump)
	shutil.rmtree(f"{folder}/backup")
	# Emails waiting in the backup may have gone out since. A person looks before sending resumes.
	frappe.db.set_default("suspend_email_queue", 1)
	# Migrating and the queued jobs save records. A copy must not tell anyone, so on (1) becomes -1 for now.
	for sender in SENDERS:
		frappe.db.sql(f"update `tab{sender}` set enabled = -1 where enabled = 1")
	frappe.db.commit()
	subprocess.run(["bench", "--site", folder, "migrate"], check=True)
	finish_jobs(folder)
	connect(folder)
	for sender in SENDERS:
		frappe.db.sql(f"update `tab{sender}` set enabled = 1 where enabled = -1")
	enable_scheduler()
	frappe.db.commit()
	frappe.clear_cache()  # it remembers that there is nothing to send
	damage = problems(folder)
	if files.returncode:
		damage.append("Some files could not be fetched. restic names them above.")
	return damage


def versions_of_engine():
	return {app: import_module(app).__version__ for app in Path("apps.txt").read_text().split()}


def versions_of_data():
	"""After an engine update a company's data is still of the version before, until it is migrated. The
	company keeps a record of that. A record that no engine can have written is ignored."""
	recorded = dict(frappe.get_all("Installed Application", fields=["app_name", "app_version"], as_list=True))
	engine = versions_of_engine()
	versions = {app: engine[app] for app in frappe.get_installed_apps()}
	for app in versions:
		with suppress(InvalidVersion):
			versions[app] = str(min(Version(recorded.get(app) or engine[app]), Version(engine[app])))
	return versions


def finish_jobs(folder):
	"""Runs what the engine queued while it built the company, before the name <site>_new goes away. The queue
	library's own worker won't do, because it takes Ctrl-C for the end of its work."""
	enter(folder)
	queues = [get_queue(name) for name in get_queue_list()]
	while jobs := [job for queue in queues for job in queue.jobs]:
		for job in jobs:
			job.perform()
			job.delete()


def problems(folder):
	found = []
	tables = frappe.db.get_tables(cached=False)
	for doctype in frappe.get_all("DocType", {"issingle": 0, "is_virtual": 0}, pluck="name"):
		if f"tab{doctype}" not in tables:
			found.append(f"The table of {doctype} is missing.")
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
	"""The last step: the old company steps aside and the finished one takes its name. It is opened before
	that, because a rename needs no room on the disk and is never half done."""
	folder = f"{site}_new"
	with locked(f"{site}.backup", wait=600):
		write_settings(folder, {k: v for k, v in settings_of(folder).items() if k not in CLOSED})
		if os.path.exists(site):
			retire(site)
		os.rename(folder, site)


def retire(site):
	"""Shuts the old company's database and moves its folder aside. Nothing is deleted."""
	try:
		user = settings_of(site)["db_user"]
	except (OSError, ValueError, KeyError) as error:
		echo(f"The old settings can't be read ({error}), so the old database stays open.", err=True)
		user = "_unknown"
	os.makedirs("replaced", exist_ok=True)
	root = shut(user)
	try:
		purge_pending_jobs(site=site)
		os.rename(site, f"replaced/{site}-{time.strftime('%Y%m%d-%H%M%S')}")
	except BaseException:
		root.sql(f"alter user if exists `{user}`@`%` account unlock")
		raise


def shut(user):
	"""Locks a company's database user and ends its connections, which web processes keep open."""
	enter("")
	frappe.flags.root_login, frappe.flags.root_password = "root", os.environ["DB_ROOT_PASSWORD"]
	root = get_root_connection()
	root.sql(f"alter user if exists `{user}`@`%` account lock")
	root.sql(f"kill user `{user}`")
	return root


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


def write_settings(folder, settings):
	"""All at once, so that a kill or a power cut leaves either the old settings or the new ones."""
	draft = Path(folder, "site_config.json.draft")
	with open(draft, "w") as file:
		json.dump(settings, file, indent=1)
		file.flush()
		os.fsync(file.fileno())
	draft.rename(f"{folder}/site_config.json")
