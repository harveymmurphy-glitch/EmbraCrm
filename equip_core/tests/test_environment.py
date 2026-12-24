from pathlib import Path

import frappe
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
