import errno
import inspect
import re
import socket
from pathlib import Path

import frappe
import requests
import socketio
from frappe.model.document import Document
from frappe.tests import IntegrationTestCase
from frappe.utils.safe_exec import is_safe_exec_enabled


class TestEnvironment(IntegrationTestCase):
	def test_engine_versions_match_the_pins(self):
		pins = Path(frappe.get_app_path("equip_core")).parent / "dev" / "engine.txt"
		pinned = {app: tag for app, tag, _commit, _url in map(str.split, pins.read_text().splitlines())}
		running = {app: "v" + frappe.get_attr(f"{app}.__version__") for app in pinned}
		self.assertEqual(running, pinned)

	def test_company_has_every_app(self):
		self.assertEqual(frappe.get_installed_apps(), ["frappe", "erpnext", "india_compliance", "equip_core"])

	def test_server_scripts_are_off(self):
		self.assertFalse(is_safe_exec_enabled())

	def test_nothing_new_acts_on_a_saved_record(self):
		"""If an engine update adds a way, a company that is being restored may have to switch it off too, see
		SENDERS in company.py."""
		ways = re.findall(r"^\t\t(?:self\.)?(run_\w+)\(", inspect.getsource(Document.run_method), re.M)
		known = ["run_notifications", "run_webhooks", "run_server_script_for_doc_event", "run_automations"]
		self.assertEqual(ways, known)

	def test_operator_has_no_way_out(self):
		"""A restored company can hold messages that the customer sends by itself. They must not leave here."""
		with self.assertRaises(OSError) as refusal:
			socket.create_connection(("192.0.2.1", 80), timeout=5)
		self.assertEqual(refusal.exception.errno, errno.ENETUNREACH)

	def test_live_updates_reach_a_signed_in_user(self):
		site = frappe.local.site
		login = {"usr": "Administrator", "pwd": "admin"}
		answer = requests.post("http://bench:8000/api/method/login", login, headers={"Host": site})
		browser = {"Host": site, "Origin": f"http://{site}", "Cookie": f"sid={answer.cookies['sid']}"}
		with socketio.SimpleClient() as client:
			client.connect("http://bench:9000", headers=browser, namespace=f"/{site}")
			frappe.publish_realtime("equip_core_test", {"arrived": 1}, user="Administrator")
			self.assertEqual(client.receive(timeout=5), ["equip_core_test", {"arrived": 1}])
