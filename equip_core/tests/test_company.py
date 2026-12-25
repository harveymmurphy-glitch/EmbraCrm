"""The company commands, run as the operator runs them. They make and restore a real company, which takes
several minutes. The tests are the steps of one story and run in order."""

import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

import frappe
import requests
from frappe.tests import UnitTestCase
from frappe.utils.background_jobs import get_queue
from frappe.utils.password import get_decrypted_password, set_encrypted_password

from equip_core import company

SITE = "pumps.test.localhost"
NEW = f"{SITE}_new/site_config.json"
# The worker imports this file too, and there these are missing on purpose.
SECRETS = [os.environ.get("DB_ROOT_PASSWORD"), os.environ.get("RESTIC_PASSWORD")]
CREATE = ("create-company", SITE, "--name", "Test Pumps Pvt Ltd", "--gstin", "27AABCD1234E1Z8")
WEB = os.environ.get("WEB_SERVER")
PASSWORD = "Kirloskar-42-pump"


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


def kill(process):
	os.killpg(process.pid, signal.SIGKILL)
	process.wait()


def inside(function, site=SITE):
	"""Runs a function of this file inside a company and returns its answer."""
	done = finish(start("--site", site, "execute", f"{__name__}.{function}"))
	if done.returncode:
		raise AssertionError(done.output)
	return json.loads(done.output.strip().splitlines()[-1]) if done.output.strip() else None


def sql(query, folder=SITE, root=False):
	"""Runs a query as the company's own database user, or as root."""
	settings = company.settings_of(folder)
	user, password = ("root", SECRETS[0]) if root else (settings["db_user"], settings["db_password"])
	db = frappe.database.get_db(
		host=frappe.conf.db_host, user=user, password=password, cur_db_name=settings["db_name"]
	)
	try:
		answer = db.sql(query)
		db.commit()
		return answer
	finally:
		db.close()


# The next functions run inside a company.


def make_records():
	frappe.get_doc({"doctype": "Note", "title": "Before the backup"}).insert()
	for private in (0, 1):
		name = f"note-{private}.txt"
		frappe.get_doc(
			{"doctype": "File", "file_name": name, "content": name, "is_private": private}
		).insert()
	set_encrypted_password("User", "Administrator", "kept-secret", "api_secret")
	user = {"doctype": "User", "email": "asha@example.com", "first_name": "Asha", "send_welcome_email": 0}
	frappe.get_doc(user | {"roles": [{"role": "Sales User"}], "new_password": PASSWORD}).insert()
	frappe.db.set_value("Installed Application", {"app_name": "erpnext"}, "app_version", "16.0.0")


def read_records():
	paths = ("public/files/note-0.txt", "private/files/note-1.txt")
	return {
		"notes": sorted(frappe.get_all("Note", pluck="title")),
		"files": [Path(frappe.get_site_path(path)).read_text() for path in paths],
		"secret": get_decrypted_password("User", "Administrator", "api_secret"),
		"scheduler": frappe.db.get_single_value("System Settings", "enable_scheduler"),
		"email held": frappe.db.get_default("suspend_email_queue"),
		"closed": [key for key in company.CLOSED if key in frappe.conf],
		"erpnext": frappe.db.get_value("Installed Application", {"app_name": "erpnext"}, "app_version"),
	}


def read_settings():
	books = frappe.get_doc("Accounts Settings")
	return {
		"company": frappe.db.get_value("Company", {}, ["name", "country", "default_currency", "gstin"]),
		"year": [
			d.strftime("%d %b")
			for d in frappe.db.get_value("Fiscal Year", {}, ["year_start_date", "year_end_date"])
		],
		"time zone": frappe.db.get_single_value("System Settings", "time_zone"),
		"audit trail": books.enable_audit_trail,
		"immutable ledger": books.enable_immutable_ledger,
	}


def wait_for_release():
	while not os.path.exists("release"):
		time.sleep(1)


def queue_two_jobs():
	"""The first keeps the only worker busy, so the second is still waiting when the company is replaced."""
	frappe.enqueue(f"{__name__}.wait_for_release", queue="short")
	return [frappe.enqueue("frappe.ping", queue="short").id]


def erase():
	"""Removes what an earlier run of these tests left behind."""
	for folder in Path("replaced").glob("*.test.localhost*/"):
		folder.rename(f"{folder.name}_old")
	for folder in Path().glob("*.test.localhost*/"):
		company.discard(str(folder))
	Path("release").unlink(missing_ok=True)
	for site in (SITE, "broken.test.localhost"):
		shutil.rmtree(Path(os.environ["RESTIC_REPOSITORY"], site), ignore_errors=True)


class TestCompany(UnitTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not os.environ.get("KEEP"):
			inside("erase", site=frappe.local.site)

	def works(self, *command, **env):
		done = finish(start(*command, **env))
		self.assertEqual(done.returncode, 0, done.output[-2000:])
		return done.output

	def refused(self, reason, *command, **options):
		done = finish(start(*command, **options))
		self.assertNotEqual(done.returncode, 0, done.output[-2000:])
		self.assertIn(reason, done.output[-2000:])

	def last_snapshot(self):
		return company.snapshots(SITE)[-1]["short_id"]

	def test_1_create(self):
		process = start(*CREATE)
		wait_for(NEW, process)
		time.sleep(8)
		kill(process)
		self.assertFalse(os.path.exists(SITE))

		# The next try works. Its store fails after the first check, and we watch every process's arguments.
		tools = tempfile.mkdtemp()
		Path(tools, "restic").write_text(
			'#!/bin/sh\n[ "$1" != backup ] && exec /usr/local/bin/restic "$@"\nexit 1\n'
		)
		Path(tools, "restic").chmod(0o755)
		process, arguments = start(*CREATE, PATH=f"{tools}:{os.environ['PATH']}"), set()
		while process.poll() is None:
			for command in Path("/proc").glob("[0-9]*/cmdline"):
				try:
					arguments.add(command.read_text())
				except OSError:
					pass
			time.sleep(0.05)
		self.assertIn(f"Run: bench backup-company {SITE}", finish(process).output)
		self.assertGreater(len(arguments), 5)
		self.assertFalse([line for line in arguments if any(secret in line for secret in SECRETS)])
		self.works("backup-company", SITE)
		self.assertEqual(len(company.snapshots(SITE)), 1)

		self.assertEqual(
			inside("read_settings"),
			{
				"company": ["Test Pumps Pvt Ltd", "India", "INR", "27AABCD1234E1Z8"],
				"year": ["01 Apr", "31 Mar"],
				"time zone": "Asia/Kolkata",
				"audit trail": 1,
				"immutable ledger": 1,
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
			self.refused("can't be a company name", "create-company", name, "--name", "X")
		wrong = ("create-company", "wrong.test.localhost", "--name", "X")
		self.refused("GSTIN", *wrong, "--gstin", "27AABCD1234E1Z9")
		self.refused("store doesn't answer", *wrong, RESTIC_REPOSITORY="/dev/null")
		self.assertFalse([*Path().glob("wrong*/")])

	def test_2_backup(self):
		inside("make_records")
		self.works("backup-company", SITE)
		names = company.restic(SITE, "ls", "latest", capture_output=True).stdout.splitlines()
		for name in ("/db.sql", "/settings.json", "/public/files/note-0.txt", "/private/files/note-1.txt"):
			self.assertIn(name, names)
		self.assertFalse([name for name in names if "backups/" in name])
		self.assertFalse([*Path(SITE).glob("**/*.sql*"), *Path(SITE).glob("settings.json")])
		kept = json.loads(
			company.restic(SITE, "dump", "latest", "/settings.json", capture_output=True).stdout
		)
		self.assertEqual(kept["encryption_key"], company.settings_of(SITE)["encryption_key"])
		self.assertFalse([key for key in kept if key.startswith("db_")])

		both = [finish(process) for process in (start("backup-company", SITE), start("backup-company", SITE))]
		self.assertEqual(sorted(process.returncode for process in both), [0, 1])
		self.assertIn("Another command is working", both[0].output + both[1].output)

		for folder in ("broken.test.localhost", "skipped.test.localhost_new"):
			os.mkdir(folder)
			Path(folder, "site_config.json").write_text('{"db_name": "_none", "db_password": "x"}')
		before = len(company.snapshots(SITE))
		done = finish(start("backup-company", "--all"))
		self.assertNotEqual(done.returncode, 0)
		self.assertIn("broken.test.localhost", done.output)
		self.assertNotIn("skipped", done.output)
		self.assertEqual(len(company.snapshots(SITE)), before + 1)
		for site, name in ((SITE, "Test Pumps Pvt Ltd"), ("dev.localhost", "Demo Pumps Pvt Ltd")):
			dump = company.restic(site, "dump", "latest", "/db.sql", capture_output=True).stdout
			self.assertEqual([n for n in ("Test Pumps Pvt Ltd", "Demo Pumps Pvt Ltd") if n in dump], [name])
		shutil.rmtree("broken.test.localhost")
		shutil.rmtree("skipped.test.localhost_new")

	def test_3_restore_what_was_lost(self):
		good = self.last_snapshot()
		sql("insert into tabNote (name, title) values ('later', 'After the backup')")
		again = ("restore-company", SITE, "--replace")
		self.refused("Add --replace", "restore-company", SITE)
		self.refused("no such backup", *again, "--snapshot", "00000000")
		self.refused("no such backup", "restore-company", "unknown.test.localhost")
		self.refused("store can't be used", *again, RESTIC_PASSWORD="wrong")
		self.refused("", *again, before=("prlimit", "--fsize=300000"))

		sql("update `tabInstalled Application` set app_version = '99.0.0' where app_name = 'erpnext'")
		self.works("backup-company", SITE)
		self.refused("needs erpnext 99.0.0", *again)

		with tempfile.TemporaryDirectory() as copy:
			company.restic(SITE, "restore", good, "--target", copy, check=True)
			os.truncate(f"{copy}/db.sql", os.path.getsize(f"{copy}/db.sql") // 2)
			company.restic(SITE, "backup", ".", "--tag", "frappe=16.0.0", cwd=copy, check=True)
		self.refused("", *again)
		self.assertIn(("After the backup",), sql("select title from tabNote"))
		self.assertFalse([*Path().glob("*_new/")])

		# The server is lost while a restore swaps the folders: moved away, a leftover, and no database.
		database = company.settings_of(SITE)["db_name"]
		os.makedirs("replaced", exist_ok=True)
		os.rename(SITE, f"replaced/{SITE}-lost")
		sql(f"drop database `{database}`", folder=f"replaced/{SITE}-lost", root=True)
		os.mkdir(f"{SITE}_new")
		Path(NEW).write_text('{"db_name": "_leftover", "db_user": "_leftover"}')
		self.refused("old backups", *CREATE)
		self.works("restore-company", SITE, "--snapshot", good)
		self.assertEqual(
			inside("read_records"),
			{
				"notes": ["Before the backup"],
				"files": ["note-0.txt", "note-1.txt"],
				"secret": "kept-secret",
				"scheduler": 1,
				"email held": "1",
				"closed": [],
				"erpnext": frappe.get_attr("erpnext.__version__"),
			},
		)
		self.sign_in_and_save("Saved after the first restore")

	def sign_in_and_save(self, title):
		web = requests.Session()
		web.headers["Host"] = SITE
		web.post(f"{WEB}/api/method/login", {"usr": "asha@example.com", "pwd": PASSWORD}).raise_for_status()
		web.post(f"{WEB}/api/resource/Note", json={"title": title}).raise_for_status()

	def test_4_replace(self):
		self.works("backup-company", SITE)
		self.sign_in_and_save("Saved after the backup")
		[job] = inside("queue_two_jobs")
		self.assertIn(job, get_queue("short").job_ids)
		old = company.settings_of(SITE)
		process = start("restore-company", SITE, "--replace")
		wait_for(NEW, process)
		self.refused("Another command is working", "restore-company", SITE, "--replace")
		self.assertEqual(finish(process).returncode, 0, process.output)

		self.assertEqual(
			inside("read_records")["notes"], ["Before the backup", "Saved after the first restore"]
		)
		self.sign_in_and_save("Saved after the second restore")
		self.assertIsNone(get_queue("short").fetch_job(job))
		Path("release").touch()
		kept = max(Path("replaced").glob(f"{SITE}-2*"))
		self.assertEqual(company.settings_of(kept), old)
		self.assertEqual(kept.stat().st_dev, Path("test.localhost").stat().st_dev)
		self.assertIn(("Saved after the backup",), sql("select title from tabNote", folder=kept, root=True))
		with self.assertRaisesRegex(Exception, "locked"):
			sql("select 1", folder=kept)

	def test_5_prove(self):
		process = start("prove-restore", SITE)
		wait_for(NEW, process)
		time.sleep(5)
		kill(process)
		process = start("prove-restore", SITE)
		wait_for(NEW, process)
		self.works("backup-company", SITE)
		self.assertEqual(finish(process).returncode, 0, process.output)
		self.assertEqual(company.settings_of(SITE)["restore_proven_on"], frappe.utils.nowdate())
		self.sign_in_and_save("Saved after the proof")

		sql("drop table `tabMilestone`")
		sql("insert into `tabGL Entry` (name, debit, credit) values ('odd', 5, 0)")
		sql("update __Auth set password = 'broken' where encrypted = 1")
		os.remove(f"{SITE}/private/files/note-1.txt")
		self.works("backup-company", SITE)
		done = finish(start("prove-restore", SITE))
		self.assertNotEqual(done.returncode, 0)
		damage = ("table of Milestone", "differ by 5", "api_secret", "note-1.txt is missing")
		for problem in damage:
			self.assertIn(problem, done.output)
		self.assertFalse([*Path().glob("*_new/")])

		# The folder is there but its database is gone.
		sql(f"drop database `{company.settings_of(SITE)['db_name']}`", root=True)
		sql(f"drop user `{company.settings_of(SITE)['db_user']}`@`%`", folder="test.localhost", root=True)
		before = company.settings_of(SITE)
		self.refused("nothing was changed", "restore-company", SITE, "--replace")
		self.assertEqual(company.settings_of(SITE), before)
		output = self.works("restore-company", SITE, "--replace", "--accept-damage")
		for problem in damage:
			self.assertIn(problem, output)
		self.sign_in_and_save("Saved after the damaged restore")
		if not os.environ.get("KEEP"):
			inside("erase", site=frappe.local.site)
