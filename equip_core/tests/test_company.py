"""The company commands, run as the operator runs them. They make and restore a real company, which takes
several minutes. The tests are the steps of one story and run in order."""

import io
import json
import os
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from contextlib import redirect_stderr, redirect_stdout, suppress
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import ClassVar
from unittest.mock import DEFAULT, Mock, patch

import frappe
import requests
from erpnext.controllers.accounts_controller import get_default_taxes_and_charges
from filelock import FileLock
from frappe.contacts.doctype.address.address import get_address_display
from frappe.installer import update_site_config
from frappe.tests import UnitTestCase
from frappe.utils.background_jobs import get_queue, get_redis_conn
from frappe.utils.password import get_decrypted_password, set_encrypted_password
from rq import Queue

from equip_core import company

SITE = "pumps.test.localhost"
NEW = f"{SITE}_new/site_config.json"
# The worker imports this file too, and there the operator's secrets are missing on purpose.
ROOT_PASSWORD = os.environ.get("DB_ROOT_PASSWORD")
NAME = "Smith & Sons Pumps LLC"
CREATE = ("create-company", SITE, "--name", NAME, "--time-zone", "America/Chicago", "--tool", "erp")
WEB = os.environ.get("WEB_SERVER")
PASSWORD = "Gusher-42-pump"
# The engine deletes every line of a dump that holds these words.
DUMP_WORDS = "/*!50013 DEFINER=x SQL SECURITY DEFINER */"
FORM = "SQL SECURITY DEFINER"  # a customer may call a form so
VISIT = """{% set here = {'doctype': 'ToDo', 'description': frappe.utils.get_url()} %}
{% set visit = frappe.get_doc(here).insert(ignore_permissions=True) %}<p>{{ visit.name }}</p>"""
# The kinds of record that let a customer's company send something by itself.
SENDERS = ("Notification", "Webhook", "Flow Trigger", "Automation Flow")
# Runs a command at a terminal, where the engine may ask questions. Nobody answers, so there is a time limit.
TERMINAL = (
	"timeout",
	"300",
	"python",
	"-c",
	"import os, pty, sys; sys.exit(os.waitstatus_to_exitcode(pty.spawn(sys.argv[1:])))",
)


def start(*command, before=(), **env):
	log = tempfile.TemporaryFile("w+")
	folder = frappe.utils.get_bench_path()
	options = {"cwd": folder, "env": os.environ | env, "start_new_session": True}
	process = subprocess.Popen([*before, "bench", *command], stdout=log, stderr=log, **options)
	process.log = log
	return process


def finish(process):
	process.wait()
	process.log.seek(0)
	process.output = process.log.read()
	return process


def wait_for(path, process):
	while not os.path.exists(path):
		if process.poll() is not None:
			raise AssertionError(finish(process).output)
		time.sleep(0.2)


def copy_database():
	"""The database of the copy that is being built, if there is one."""
	with suppress(FileNotFoundError):
		return company.settings_of(f"{SITE}_new")["db_name"]


def wait_for_copy(process, leftover=None):
	while (database := copy_database()) in (None, leftover):
		if process.poll() is not None:
			raise AssertionError(finish(process).output)
		time.sleep(0.2)
	return database


def queue_in_copy(database, function):
	"""Adds a job to the ones that the engine queues while it builds a copy."""
	queue = Queue(f"{database}:short", connection=get_redis_conn())
	job = (f"{SITE}_new", f"{__name__}.{function}", None, function, {}, "Administrator")
	queue.enqueue_call("frappe.utils.background_jobs.execute_job", args=job)


def kill(process):
	os.killpg(process.pid, signal.SIGKILL)
	process.wait()


def inside(function, site=SITE, module=__name__):
	"""Runs a function of a test file inside a company and returns its answer."""
	done = finish(start("--site", site, "execute", f"{module}.{function}"))
	if done.returncode:
		raise AssertionError(done.output)
	return json.loads(done.output.strip().splitlines()[-1]) if done.output.strip() else None


def database(folder=SITE, root=False):
	"""A connection as the company's own database user, or as root."""
	settings = company.settings_of(folder)
	user, password = ("root", ROOT_PASSWORD) if root else (settings["db_user"], settings["db_password"])
	return frappe.database.get_db(
		host=frappe.conf.db_host, user=user, password=password, cur_db_name=settings["db_name"]
	)


def sql(query, **where):
	db = database(**where)
	try:
		answer = db.sql(query)
		db.commit()
		return answer
	finally:
		db.close()


def traces():
	"""The databases, database users and job queues on the servers. A copy may leave none of its own behind."""
	queries = ("show databases", "select user from mysql.global_priv")
	names = [name for query in queries for (name,) in sql(query, folder="test.localhost", root=True)]
	queues = [queue for queue in Queue.all(connection=get_redis_conn()) if queue.count]
	return sorted(names + [queue.name for queue in queues if queue.name.startswith("_")])


class SlowWeb(BaseHTTPRequestHandler):
	"""Stands in for a web server that notices a restored company only when it is asked for the third time."""

	asked: ClassVar = []

	def do_GET(self):
		self.asked.append(self.path)
		self.send_response(200)
		self.end_headers()
		self.wfile.write(json.dumps({"message": len(self.asked) > 2}).encode())


# The next functions run inside a company.


def make_form(name, **field):
	form = {"doctype": "DocType", "name": name, "module": "Core", "custom": 1}
	field = {"fieldname": "due", "label": "Due", "fieldtype": "Data"} | field
	frappe.get_doc(form | {"fields": [field], "permissions": [{"role": "System Manager"}]}).insert()


def make_records():
	note = {"doctype": "Note", "title": "Before the backup", "content": DUMP_WORDS, "public": 1}
	frappe.get_doc(note).insert()
	make_form(FORM)
	frappe.get_doc({"doctype": FORM, "due": "kept"}).insert()
	field = {"doctype": "Custom Field", "dt": "Note", "fieldname": "words", "label": "Words"}
	frappe.get_doc(field | {"fieldtype": "Data", "default": DUMP_WORDS}).insert()
	frappe.db.set_single_value("System Settings", "encrypt_backup", 1)
	for private in (0, 1):
		name = f"note-{private}.txt"
		frappe.get_doc(
			{"doctype": "File", "file_name": name, "content": name, "is_private": private}
		).insert()
	# A page that writes down where it is visited. The engine visits every page to build its search index.
	visit = {"doctype": "Web Template", "name": "Visit", "type": "Section", "template": VISIT}
	frappe.get_doc(visit).insert()
	page = {"doctype": "Web Page", "title": "Visit", "route": "visit", "published": 1}
	frappe.get_doc(
		page | {"content_type": "Page Builder", "page_blocks": [{"web_template": "Visit"}]}
	).insert()
	Path(frappe.get_site_path("private/backups/engine.txt")).write_text(
		"the engine keeps its own backups here"
	)
	set_encrypted_password("User", "Administrator", "kept-secret", "api_secret")
	update_site_config("max_file_size", 12345678)
	update_site_config("pause_scheduler", 1)
	update_site_config("backup", {"excludes": ["Note"]})
	user = {"doctype": "User", "email": "ann@example.com", "first_name": "Ann", "send_welcome_email": 0}
	frappe.get_doc(user | {"roles": [{"role": "Sales User"}], "new_password": PASSWORD}).insert()
	update_site_config("data_versions", frappe.conf.data_versions | {"erpnext": "16.0.0"})
	# Two that go off while a copy is made. The first when emails are held: nobody listens at its address, and
	# the engine keeps a log of that. The second when the engine migrates: nobody can divide by nought, and
	# the error log tells of it.
	address = {"request_url": "http://127.0.0.1:9", "request_method": "POST"}
	hook = {"doctype": "Webhook", "name": "Tell of settings", "webhook_doctype": "DefaultValue", "enabled": 1}
	frappe.get_doc(hook | address | {"webhook_docevent": "after_insert"}).insert()
	alert = {"doctype": "Notification", "name": "Tell everyone", "document_type": "Installed Applications"}
	content = {"channel": "System Notification", "subject": "x", "message": "{{ 1 / 0 }}"}
	recipients = {"event": "Save", "enabled": 1, "recipients": [{"receiver_by_role": "System Manager"}]}
	frappe.get_doc(alert | content | recipients).insert()


def read_records():
	paths = ("public/files/note-0.txt", "private/files/note-1.txt")
	return {
		"notes": frappe.get_all("Note", fields=["title", "content"]),
		"own form": frappe.get_all(FORM, pluck="due"),
		"files": [Path(frappe.get_site_path(path)).read_text() for path in paths],
		"secret": get_decrypted_password("User", "Administrator", "api_secret"),
		"settings": [frappe.conf.max_file_size, frappe.conf.pause_scheduler],
		"messages it tried to send": frappe.db.count("Error Log", {"reference_doctype": "Notification"})
		+ frappe.db.count("Webhook Request Log"),
		"scheduler": frappe.db.get_single_value("System Settings", "enable_scheduler"),
		"email held": frappe.db.get_default("suspend_email_queue"),
		"closed": [key for key in company.CLOSED if key in frappe.conf],
		"erpnext": frappe.conf.data_versions["erpnext"],
	}


def set_off_a_message():
	"""Saves the record that "Tell everyone" watches. Returns how many messages the company tried to send.
	In a copy that must be none, and the engine must not remember that there was nobody to tell."""
	frappe.get_single("Installed Applications").save()
	return frappe.db.count("Error Log", {"reference_doctype": "Notification"})


def save_and_start_another_job():
	set_off_a_message()
	frappe.enqueue(f"{__name__}.leave_a_tag")


def leave_a_tag():
	frappe.get_doc({"doctype": "Tag", "name": "Second job"}).insert()


def fail():
	raise RuntimeError("this job always fails")


def read_settings():
	today = frappe.utils.nowdate()
	this_year = {"year_start_date": ("<=", today), "year_end_date": (">=", today)}
	company = frappe.db.get_value("Company", {}, ["name", "country", "default_currency", "chart_of_accounts"])
	address = {"address_line1": "200 Congress Ave", "city": "Austin", "state": "TX", "pincode": "78701"}
	return {
		"company": company,
		"year": [
			d.strftime("%d %b")
			for d in frappe.db.get_value("Fiscal Year", this_year, ["year_start_date", "year_end_date"])
		],
		"time zone": frappe.db.get_single_value("System Settings", "time_zone"),
		# The engine queues this one, so it shows that queued work was finished before the company opened.
		"time zone of the operator": frappe.db.get_value("User", "Administrator", "time_zone"),
		"date": frappe.utils.formatdate("2026-12-25"),
		"date on the screen": frappe.db.get_default("date_format"),
		"unit": frappe.db.get_default("stock_uom"),
		"jobs from the future": frappe.db.count(
			"Scheduled Job Type", {"creation": (">", frappe.utils.now_datetime())}
		),
		"page": frappe.db.get_single_value("Print Settings", "pdf_page_size"),
		"address": get_address_display(address | {"country": "United States"}),
		"immutable ledger": frappe.db.get_single_value("Accounts Settings", "enable_immutable_ledger"),
		"tax on a new quote": get_default_taxes_and_charges(
			"Sales Taxes and Charges Template", company=company[0]
		)["taxes_and_charges"],
		"tax accounts": frappe.get_all(
			"Account", {"account_type": "Tax", "is_group": 0}, pluck="account_name"
		),
	}


def wait_for_release():
	"""Ctrl-C can't stop it, just as it can't stop a long database query."""
	signal.signal(signal.SIGINT, signal.SIG_IGN)
	Path("waiting").touch()
	while not os.path.exists("release"):
		time.sleep(1)


def keep_the_worker_busy():
	"""There is only one. So every job that comes after this one has to wait."""
	frappe.enqueue(f"{__name__}.wait_for_release", queue="short")


def queue_a_job():
	return [frappe.enqueue("frappe.ping", queue="short").id]


def interrupted_swap():
	"""Ctrl-C at the worst moment: the old company is locked and nothing has moved yet."""
	root = company.database_root()

	def query(statement):
		if statement.startswith("kill"):
			raise KeyboardInterrupt
		return root.sql(statement)

	with patch.object(company, "database_root", return_value=Mock(sql=query)), suppress(KeyboardInterrupt):
		company.retire(SITE)


def set_a_trap():
	"""From now on it fails to save a default, such as the one that holds back emails. A copy must not notice,
	because it saves nothing."""
	rule = {
		"doctype": "Assignment Rule",
		"name": "Trap",
		"document_type": "DefaultValue",
		"rule": "Round Robin",
	}
	days = [
		{"day": day} for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
	]
	who = {"assign_condition": "True", "users": [{"user": "Administrator"}], "assignment_days": days}
	frappe.db.delete("DefaultValue", {"defkey": "suspend_email_queue"})
	frappe.get_doc(rule | who).insert()
	# Someone may use that name for a default of his own.
	frappe.db.sql(
		"insert into tabDefaultValue (name, parent) values ('suspend_email_queue', 'Administrator')"
	)


def make_a_form_that_fails():
	"""The engine keeps the record of a form when it can't make its table. An everyday slip: a default that is
	no date."""
	with suppress(frappe.db.OperationalError):
		make_form("Due Sheet", fieldtype="Date", default="Tomorrow")
	return [frappe.db.exists("DocType", "Due Sheet"), frappe.db.table_exists("Due Sheet", cached=False)]


def emails_are_held():
	return [frappe.db.get_default("suspend_email_queue")]


def erase():
	"""Removes what an earlier run of these tests left behind."""
	for folder in Path("replaced").glob("*.test.localhost*/"):
		folder.rename(f"{folder.name}_old")
	for folder in Path().glob("*.test.localhost*/"):
		with suppress(ValueError):  # the tests damage the settings of companies that have no database
			company.discard(str(folder))
		shutil.rmtree(folder, ignore_errors=True)
	for file in ("release", "release_page", "release_upload", "waiting", "asked"):
		Path(file).unlink(missing_ok=True)
	for store in Path(os.environ["RESTIC_REPOSITORY"]).glob("*.test.localhost"):
		shutil.rmtree(store)


class TestCompany(UnitTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.arguments, cls.known_in_a_copy, cls.watching = set(), set(), True
		threading.Thread(target=cls.watch_processes, daemon=True).start()
		if not os.environ.get("KEEP"):
			inside("erase", site=frappe.local.site)

	@classmethod
	def watch_processes(cls):
		"""Collects the command line of every process that runs during the story, and what those that work in
		a copy find in their environment."""
		while cls.watching:
			for process in Path("/proc").glob("[0-9]*"):
				with suppress(OSError):
					command = (process / "cmdline").read_text()
					cls.arguments.add(command)
					if "_new\0migrate" in command or "finish_jobs" in command:
						cls.known_in_a_copy.add((process / "environ").read_text())
			time.sleep(0.05)

	def works(self, *command, **env):
		done = finish(start(*command, **env))
		self.assertEqual(done.returncode, 0, done.output[-2000:])
		return done.output

	def refused(self, reason, *command, **options):
		done = finish(start(*command, **options))
		self.assertNotEqual(done.returncode, 0, done.output[-2000:])
		self.assertTrue(reason in done.output, done.output[-2000:])

	def last_snapshot(self):
		return company.snapshots(SITE)[-1]["short_id"]

	def labels(self, **older):
		versions = company.versions_of_engine() | older
		return sorted(f"{app}={version}" for app, version in versions.items() if app != "crm")

	def test_0_password_is_random_and_never_shown(self):
		shown = io.StringIO()
		with (
			patch.multiple(company, _new_site=DEFAULT, enter=DEFAULT, connect=DEFAULT) as engine,
			redirect_stdout(shown),
			redirect_stderr(shown),
		):
			company.build("secret.test.localhost", {})
			company.build("secret.test.localhost", {})
		passwords = [call.kwargs["admin_password"] for call in engine["_new_site"].call_args_list]
		self.assertNotEqual(*passwords)
		self.assertGreaterEqual(min(map(len, passwords)), 32)
		shown.write(Path("secret.test.localhost_new/site_config.json").read_text())
		self.assertFalse([password for password in passwords if password in shown.getvalue()])
		shutil.rmtree("secret.test.localhost_new")

	def test_0_what_runs_in_a_copy_has_limits(self):
		with patch.object(company.subprocess, "run") as run:
			company.run_in("copy", "migrate")
		limits = run.call_args.kwargs
		self.assertTrue(limits["check"])
		self.assertLessEqual(limits["timeout"], 2 * 3600)
		self.assertIn("PATH", limits["env"])
		self.assertFalse([name for name in limits["env"] if name.startswith(("RESTIC_", "DB_ROOT"))])

	def test_0_first_backup_fails(self):
		"""The company stays, and the operator has read what to do."""
		steps = (
			"enter",
			"restic",
			"workplace",
			"build",
			"set_up",
			"set_region",
			"run_in",
			"publish",
		)
		with (
			patch.multiple(
				company, snapshots=DEFAULT, backup=DEFAULT, **dict.fromkeys(steps, DEFAULT)
			) as did,
			redirect_stdout(io.StringIO()) as shown,
			suppress(KeyboardInterrupt),
		):
			did["snapshots"].return_value = None
			did["backup"].side_effect = KeyboardInterrupt
			company.create("new.test.localhost", "X", "America/Chicago", ["crm"])
		did["publish"].assert_called_once_with("new.test.localhost")
		self.assertIn("is ready", shown.getvalue())
		self.assertIn("bench backup-company new.test.localhost", shown.getvalue())

	def test_1_create(self):
		before = traces()
		process = start(*CREATE)
		wait_for(NEW, process)
		time.sleep(8)
		kill(process)
		self.refused("could not be made", *CREATE[:3], "", *CREATE[4:])
		self.assertFalse([*Path().glob(f"{SITE}*/")])
		self.assertEqual(traces(), before)

		self.works(*CREATE, before=TERMINAL)
		[first] = company.snapshots(SITE)
		self.assertEqual(sorted(first["tags"]), self.labels())
		# It has a database, and no job is left waiting under the name it had while it was made.
		self.assertEqual({*traces()} - {*before}, {company.settings_of(SITE)["db_name"]})
		self.assertEqual(
			inside("read_settings"),
			{
				"company": [NAME, "United States", "USD", "United States - Chart of Accounts"],
				"year": ["01 Jan", "31 Dec"],
				"time zone": "America/Chicago",
				"time zone of the operator": "America/Chicago",
				"date": "12/25/2026",
				"date on the screen": "mm/dd/yyyy",
				"unit": "Unit",
				"jobs from the future": 0,
				"page": "Letter",
				"address": "200 Congress Ave<br>\nAustin, TX 78701<br>\n",
				"immutable ledger": 1,
				"tax on a new quote": None,
				"tax accounts": ["Sales Tax Payable"],
			},
		)
		other = company.settings_of(frappe.local.site)["db_name"]
		with self.assertRaisesRegex(Exception, "denied"):
			sql(f"select name from `{other}`.tabUser")
		answer = requests.post(
			f"{WEB}/api/method/login", {"usr": "Administrator", "pwd": "admin"}, headers={"Host": SITE}
		)
		self.assertEqual(answer.status_code, 401)

		self.refused("already exists", *CREATE)
		for name in (
			"Pumps.localhost",
			"../x.localhost",
			"pumps",
			f"{SITE}_new",
			"a..b",
			"a-.localhost",
			"a.localhost/b",
		):
			self.refused("can't be a company name", "create-company", name, *CREATE[2:])
		longest = "a" * 70 + ".localhost"
		for kind in ("", ".backup"):
			with company.locked(longest, kind):
				os.remove(f"{longest}{kind}.lock")
		wrong = ("create-company", "wrong.test.localhost", "--name", "X")
		self.refused("Missing option '--time-zone'", *wrong, "--tool", "erp")
		for zone in ("Europe/London", "America/Nowhere", "Chicago"):
			reason = f"{zone} isn't one of these time zones: America/"
			self.refused(reason, *wrong, "--tool", "erp", "--time-zone", zone)
		self.refused("store doesn't answer", *wrong, *CREATE[4:], RESTIC_REPOSITORY="/dev/null")
		self.assertFalse([*Path().glob("wrong*/")])

	def test_2_backup(self):
		inside("make_records")
		# A kill in the last moment of a swap leaves the company closed. The next command opens it.
		opened = company.settings_of(SITE)
		os.rename(f"{SITE}/site_config.json", f"{SITE}/open.json")
		company.write_settings(f"{SITE}/site_config.json", opened | {"maintenance_mode": 1})
		self.works("backup-company", SITE)
		self.assertEqual(company.settings_of(SITE), opened)
		self.assertFalse(os.path.exists(f"{SITE}/open.json"))
		names = company.restic(SITE, "ls", "latest", capture_output=True).stdout.splitlines()
		for name in (
			"backup/db.sql",
			"backup/settings.json",
			"public/files/note-0.txt",
			"private/files/note-1.txt",
		):
			self.assertIn(f"/{name}", names)
		self.assertFalse([name for name in names if "backups/" in name])
		self.assertFalse([*Path(SITE).glob("backup"), *Path(SITE).glob("**/*.sql*")])
		self.assertIn("erpnext=16.0.0", company.snapshots(SITE)[-1]["tags"])
		kept = json.loads(
			company.restic(SITE, "dump", "latest", "/backup/settings.json", capture_output=True).stdout
		)
		self.assertEqual(kept["encryption_key"], company.settings_of(SITE)["encryption_key"])
		self.assertFalse([key for key in kept if key.startswith("db_")])

		self.refused("Name a company", "backup-company")
		self.refused("There is no company", "backup-company", "unknown.test.localhost")
		self.assertFalse(os.path.exists("unknown.test.localhost"))
		self.refused("restic backup failed", "backup-company", SITE, RESTIC_PASSWORD_FILE="/etc/hostname")
		self.assertFalse(os.path.exists(f"{SITE}/backup"))

		# The locks lie beside the companies, because every command runs in a container of its own.
		with FileLock(f"{SITE}.backup.lock"):
			self.refused("Another command is working", "backup-company", SITE)
		with FileLock(f"{SITE}.lock"):
			for command in (CREATE, ("restore-company", SITE, "--replace"), ("prove-restore", SITE)):
				self.refused("Another command is working", *command)

		for folder in ("broken.test.localhost", "skipped.test.localhost_new"):
			os.mkdir(folder)
			Path(folder, "site_config.json").write_text('{"db_name": ')
		before = len(company.snapshots(SITE))
		done = finish(start("backup-company", "--all"))
		self.assertNotEqual(done.returncode, 0)
		self.assertIn("broken.test.localhost", done.output)
		self.assertNotIn("skipped", done.output)
		self.assertEqual(len(company.snapshots(SITE)), before + 1)
		own = {
			SITE: {NAME, "Before the backup"},
			"dev.localhost": {"Demo Pumps LLC"},
		}
		for site, texts in own.items():
			dump = company.restic(site, "dump", "latest", "/backup/db.sql", capture_output=True).stdout
			self.assertEqual({text for text in set.union(*own.values()) if text in dump}, texts)
		shutil.rmtree("skipped.test.localhost_new")

	def test_3_restore_what_was_lost(self):
		"""The damaged settings of broken.test.localhost are still there and must not stop it."""
		good, before = self.last_snapshot(), traces()
		senders = "select name from tabNotification where enabled = 1 order by name"
		sending = sql(senders)
		sql("insert into tabNote (name, title) values ('later', 'After the backup')")
		again = ("restore-company", SITE, "--replace")
		self.refused("Add --replace", "restore-company", SITE)
		self.refused("no such backup", *again, "--snapshot", "00000000")
		self.refused("no such backup", "restore-company", "unknown.test.localhost")
		self.refused("store can't be used", *again, RESTIC_PASSWORD_FILE="/etc/hostname")
		self.refused("file too large", *again, before=("prlimit", "--fsize=3000000"))

		# The company's administrator can edit the engine's record of its versions. The label doesn't care.
		sql("update `tabInstalled Application` set app_version = '99.0.0'")
		self.works("backup-company", SITE)
		self.assertEqual(sorted(company.snapshots(SITE)[-1]["tags"]), self.labels(erpnext="16.0.0"))
		noted = company.settings_of(SITE)
		without = {key: value for key, value in noted.items() if key != "data_versions"}
		company.write_settings(f"{SITE}/site_config.json", without)
		self.works("backup-company", SITE)
		self.assertEqual(company.snapshots(SITE)[-1]["tags"], ["frappe=0"])
		company.write_settings(f"{SITE}/site_config.json", noted)
		for newer in ("erpnext=99.0.0", "hrms=16.0.0", "hrms=0"):
			company.restic(SITE, "tag", "--set", f"frappe=16.0.0,{newer}", self.last_snapshot(), check=True)
			self.refused(f"needs {newer.replace('=', ' ')}", *again)

		with tempfile.TemporaryDirectory() as copy:
			company.restic(SITE, "restore", good, "--target", copy, check=True)
			os.truncate(f"{copy}/backup/db.sql", os.path.getsize(f"{copy}/backup/db.sql") // 2)
			company.restic(SITE, "backup", ".", "--tag", "frappe=16.0.0", cwd=copy, check=True)
		self.refused("You have an error in your SQL syntax", *again)
		self.assertIn(("After the backup",), sql("select title from tabNote"))
		self.assertFalse([*Path().glob("*_new/")])
		self.assertEqual(traces(), before)

		# The server is lost while a restore swaps the folders: moved away, a leftover, and no database.
		database = company.settings_of(SITE)["db_name"]
		os.makedirs("replaced", exist_ok=True)
		os.rename(SITE, f"replaced/{SITE}-lost")
		sql(f"drop database `{database}`", folder=f"replaced/{SITE}-lost", root=True)
		os.mkdir(f"{SITE}_new")
		Path(NEW).write_text('{"db_name": "_leftover", "db_user": "_leftover"}')
		self.refused("old backups", *CREATE)
		process = start("restore-company", SITE, "--snapshot", good)
		queue_in_copy(wait_for_copy(process, "_leftover"), "save_and_start_another_job")
		self.assertEqual(finish(process).returncode, 0, process.output)
		self.assertEqual(
			inside("read_records"),
			{
				"notes": [{"title": "Before the backup", "content": DUMP_WORDS}],
				"own form": ["kept"],
				"files": ["note-0.txt", "note-1.txt"],
				"secret": "kept-secret",
				"settings": [12345678, 1],
				"messages it tried to send": 0,
				"scheduler": 1,
				"email held": "1",
				"closed": [],
				"erpnext": frappe.get_attr("erpnext.__version__"),
			},
		)
		self.assertIn(("Tell everyone",), sending)
		self.assertEqual(sql(senders), sending)
		self.assertEqual(inside("set_off_a_message"), 1)
		self.assertEqual(sql("select name from tabTag"), (("Second job",),))
		self.assertFalse(os.path.exists(f"{SITE}/backup"))
		for name in ("another", company.settings_of(SITE)["db_name"]):
			asked = {"params": {"name": name}, "headers": {"Host": SITE}}
			answer = requests.get(f"{WEB}/api/method/equip_core.company.uses_database", **asked)
			self.assertEqual(answer.json()["message"], name != "another")

		# The customer's page was visited once: in the company, not in the copy.
		visits = "select description from tabToDo"
		for _ in range(60):
			if sql(visits):
				break
			time.sleep(1)
		[(address,)] = sql(visits)
		self.assertNotIn("_new", address)
		self.sign_in_and_save("Saved after the first restore")
		shutil.rmtree("broken.test.localhost")

	def sign_in_and_save(self, title):
		"""Works as a user of the company through the web server. Returns the titles that were there."""
		web = requests.Session()
		web.headers["Host"] = SITE
		web.post(f"{WEB}/api/method/login", {"usr": "ann@example.com", "pwd": PASSWORD}).raise_for_status()
		notes = web.get(f"{WEB}/api/resource/Note", params={"fields": '["title"]', "limit_page_length": 0})
		web.post(f"{WEB}/api/resource/Note", json={"title": title}).raise_for_status()
		return sorted(note["title"] for note in notes.json()["data"])

	def test_4_replace(self):
		# Two more ways to send by itself. Being switched on is all that a copy looks at.
		for sender in SENDERS[1:]:
			sql(f"insert into `tab{sender}` (name, enabled) values ('Tell everyone', 1)")
		switched_on = [f"select name from `tab{sender}` where enabled = 1" for sender in SENDERS]
		old = company.settings_of(SITE)
		old["data_versions"]["erpnext"] = "16.0.0"
		company.write_settings(f"{SITE}/site_config.json", old)
		self.works("backup-company", SITE)
		self.sign_in_and_save("Saved after the backup")

		# One of the copy's queued jobs fails.
		process = start("restore-company", SITE, "--replace")
		queue_in_copy(wait_for_copy(process), "fail")
		self.assertNotEqual(finish(process).returncode, 0)
		self.assertIn("this job always fails", process.output)
		self.assertIn("Nothing was changed", process.output)
		self.assertEqual(company.settings_of(SITE), old)

		# Ctrl-C while the copy's queued jobs run, the last thing before the swap.
		process = start("restore-company", SITE, "--replace")
		queue_in_copy(wait_for_copy(process), "wait_for_release")
		wait_for("waiting", process)
		for query in switched_on:
			self.assertFalse(sql(query, folder=f"{SITE}_new"))
		# The copy is as good as finished now, and still nobody gets into it.
		answer = requests.get(f"{WEB}/login", headers={"Host": f"{SITE}_new"})
		self.assertEqual(answer.status_code, 503)
		os.killpg(process.pid, signal.SIGINT)
		self.assertNotEqual(finish(process).returncode, 0)
		self.assertFalse([*Path().glob("*_new/")])

		# The swap fails: the new settings can't be written, then the old folder can't be moved.
		swap = ("--site", SITE, "execute", "equip_core.company.publish", "--args", f"['{SITE}']")
		os.makedirs(f"{SITE}_new/open.json.draft")
		company.write_settings(NEW, old | {"maintenance_mode": 1})
		self.refused("Is a directory", *swap)
		os.rmdir(f"{SITE}_new/open.json.draft")
		Path("replaced").chmod(0o555)
		self.refused("Permission denied", *swap)
		Path("replaced").chmod(0o755)
		self.assertEqual(company.settings_of(f"{SITE}_new")["maintenance_mode"], 1)
		shutil.rmtree(f"{SITE}_new")
		inside("interrupted_swap", site=frappe.local.site)
		retire = (
			"--site",
			SITE,
			"execute",
			"equip_core.company.retire",
			"--args",
			"['ghost.test.localhost']",
		)
		for settings in ({}, None):
			os.mkdir("ghost.test.localhost")
			if settings is not None:
				company.write_settings("ghost.test.localhost/site_config.json", settings)
			self.assertIn("old settings can't be read", self.works(*retire))
			self.assertFalse(os.path.exists("ghost.test.localhost"))
			shutil.rmtree(max(Path("replaced").glob("ghost*")))
		self.assertEqual(company.settings_of(SITE), old)

		inside("keep_the_worker_busy")
		[job], [job_of_another] = inside("queue_a_job"), inside("queue_a_job", site=frappe.local.site)
		web_process = database()
		web_process.sql("select 1")
		running_backup = FileLock(f"{SITE}.backup.lock", thread_local=False)
		running_backup.acquire()
		its_end = threading.Timer(45, running_backup.release)
		its_end.start()
		self.works("restore-company", SITE, "--replace", before=TERMINAL)
		self.assertFalse(its_end.is_alive(), "it did not wait for the backup")
		for query in switched_on:
			self.assertIn(("Tell everyone",), sql(query))
		with self.assertRaisesRegex(Exception, "gone away|Lost connection|locked"):
			web_process.sql("select 1")

		self.assertEqual(
			self.sign_in_and_save("Saved after the second restore"),
			["Before the backup", "Saved after the first restore"],
		)
		self.assertTrue(self.known_in_a_copy)
		for known in self.known_in_a_copy:
			self.assertNotIn("DB_ROOT_PASSWORD", known)
			self.assertNotIn("RESTIC_", known)
		waiting = get_queue("short").job_ids
		self.assertNotIn(job, waiting)
		self.assertIn(job_of_another, waiting)
		Path("release").touch()
		kept = max(Path("replaced").glob(f"{SITE}-2*"))
		self.assertEqual(company.settings_of(kept), old)
		self.assertEqual(kept.stat().st_dev, Path("test.localhost").stat().st_dev)
		self.assertIn(("Saved after the backup",), sql("select title from tabNote", folder=kept, root=True))
		with self.assertRaisesRegex(Exception, "locked"):
			sql("select 1", folder=kept)

	def test_5_prove(self):
		self.works("backup-company", SITE)  # the first one of the engine's own versions
		live, replaced, before = company.settings_of(SITE), sorted(Path("replaced").iterdir()), traces()
		notes = self.sign_in_and_save("Not in the backup")

		# An unfinished copy that names a live or a replaced database must never lead to its deletion.
		for other in (SITE, max(Path("replaced").glob(f"{SITE}-2*"))):
			os.mkdir(f"{SITE}_new")
			shutil.copy(f"{other}/site_config.json", NEW)
			self.refused("names the database of another company", "prove-restore", SITE)
			shutil.rmtree(f"{SITE}_new")

		process = start("prove-restore", SITE)
		wait_for(NEW, process)
		time.sleep(5)
		kill(process)
		leftover = copy_database()
		process = start("prove-restore", SITE)
		wait_for_copy(process, leftover)
		self.works("backup-company", SITE)
		self.assertIsNone(process.poll(), "the backup did not run during the proof")
		frappe.cache.flushall()
		# Nobody gets into the copy at any moment.
		answers = set()
		while process.poll() is None:
			answers.add(requests.get(f"{WEB}/login", headers={"Host": f"{SITE}_new"}).status_code)
			time.sleep(0.5)
		self.assertTrue(answers)
		self.assertNotIn(200, answers)
		self.assertEqual(finish(process).returncode, 0, process.output)
		self.assertNotIn("Migrating", process.output)
		self.assertFalse([*Path().glob("*_new/")])
		self.assertEqual(company.settings_of(SITE), live | {"restore_proven_on": frappe.utils.nowdate()})
		self.assertEqual(sorted(Path("replaced").iterdir()), replaced)
		self.assertEqual(traces(), before)
		self.assertEqual(
			self.sign_in_and_save("Saved after the proof"), sorted([*notes, "Not in the backup"])
		)

		inside("set_a_trap")
		self.assertEqual(inside("make_a_form_that_fails"), ["Due Sheet", False])
		for table in ("tabMilestone", "tabWebhook"):
			sql(f"drop table `{table}`")
		sql("insert into `tabGL Entry` (name, debit, credit) values ('odd', 5, 0)")
		sql("update __Auth set password = 'broken' where encrypted = 1")
		os.remove(f"{SITE}/public/files/note-0.txt")
		os.remove(f"{SITE}/private/files/note-1.txt")
		proven_long_ago = company.settings_of(SITE) | {"restore_proven_on": "2000-01-01"}
		company.write_settings(f"{SITE}/site_config.json", proven_long_ago)
		# The store loses the part that holds a file of its own.
		Path(SITE, "public/files/lost.txt").write_bytes(os.urandom(100_000))
		parts = set(Path(os.environ["RESTIC_REPOSITORY"], SITE, "data").glob("*/*"))
		company.restic(SITE, "backup", "public/files/lost.txt", cwd=SITE, check=True)
		parts = set(Path(os.environ["RESTIC_REPOSITORY"], SITE, "data").glob("*/*")) - parts
		max(parts, key=lambda part: part.stat().st_size).unlink()
		self.works("backup-company", SITE)
		done = finish(start("prove-restore", SITE))
		self.assertNotEqual(done.returncode, 0)
		damage = (
			"table of Milestone",
			"table of Webhook",
			"table of Due Sheet is missing",
			"Invalid default value for 'due'",
			"differ by 5",
			"api_secret",
			"note-0.txt is missing",
			"note-1.txt is missing",
			"could not be fetched",
		)
		for problem in damage:
			self.assertIn(problem, done.output)
		self.assertFalse([*Path().glob("*_new/")])
		self.assertEqual(traces(), before)
		self.assertEqual(company.settings_of(SITE)["restore_proven_on"], "2000-01-01")

		# The checks read these tables themselves, and the engine makes some of them again without a word.
		damaged = self.last_snapshot()
		for table in ("tabFile", "tabGL Entry", "__Auth", "tabSeries"):
			sql(f"drop table `{table}`")
		self.works("backup-company", SITE)
		done = finish(start("prove-restore", SITE))
		self.assertNotEqual(done.returncode, 0)
		for table in ("table of File", "table of GL Entry", "table __Auth", "table tabSeries"):
			self.assertIn(f"{table} is missing.", done.output)

		# The folder is there but its database is gone.
		sql(f"drop database `{company.settings_of(SITE)['db_name']}`", root=True)
		sql(f"drop user `{company.settings_of(SITE)['db_user']}`@`%`", folder="test.localhost", root=True)
		before = company.settings_of(SITE)
		again = ("restore-company", SITE, "--replace", "--snapshot", damaged)
		self.refused("nothing was changed", *again)
		self.assertEqual(company.settings_of(SITE), before)
		Path(SITE, "site_config.json").write_text('{"db_name": ')
		web = HTTPServer(("127.0.0.1", 0), SlowWeb)
		threading.Thread(target=web.serve_forever, daemon=True).start()
		slow = {"WEB_SERVER": f"http://127.0.0.1:{web.server_port}"}
		process = start(*again, "--accept-damage", **slow)
		while not SlowWeb.asked and process.poll() is None:
			time.sleep(0.1)
		process.log.seek(0)
		self.assertIn("is restored and in place", process.log.read(), "it should say so before it waits")
		self.assertEqual(finish(process).returncode, 0, process.output)
		for problem in (*damage, "old settings can't be read"):
			self.assertIn(problem, process.output)
		self.assertEqual(len(SlowWeb.asked), 3)
		self.assertIn(company.settings_of(SITE)["db_name"], SlowWeb.asked[-1])
		company.wait_until_served(SITE)
		self.assertEqual(inside("emails_are_held"), ["1"])
		self.sign_in_and_save("Saved after the damaged restore")

		type(self).watching = False
		secrets = [ROOT_PASSWORD, os.environ["RESTIC_REPOSITORY"]]
		secrets.append(Path(os.environ["RESTIC_PASSWORD_FILE"]).read_text().strip())
		self.assertTrue([line for line in self.arguments if "mariadb-dump" in line])
		self.assertFalse([line for line in self.arguments if any(secret in line for secret in secrets)])
		if not os.environ.get("KEEP"):
			inside("erase", site=frappe.local.site)
