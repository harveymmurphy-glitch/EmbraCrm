"""The CRM and the ERP, alone and together. One company starts with the CRM and gets the ERP later, another the
other way round. The tests are the steps of one story and run in order. They take about eight minutes."""

import os
import re
import time
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse

import frappe
import requests
from bs4 import BeautifulSoup
from frappe.boot import get_bootinfo
from frappe.email.email_body import get_formatted_html
from frappe.tests import IntegrationTestCase, UnitTestCase
from frappe.utils.password import get_decrypted_password, set_encrypted_password

from equip_core import brand, company
from equip_core.tests import test_company
from equip_core.tests.test_company import PASSWORD, WEB, finish, inside, kill, start

CARE = "care.test.localhost"
STORE = "store.test.localhost"
NAME = "Smith & Daughters Care LLC"
WHERE = ("--time-zone", "America/Chicago")
MAKERS = re.compile("frappe|erpnext", re.I)


def web(site, user=None):
	"""A browser, more or less: it keeps cookies and sends the page's token along."""
	browser = requests.Session()
	browser.headers["Host"] = site
	if user:
		answer = browser.post(f"{WEB}/api/method/login", {"usr": user, "pwd": PASSWORD})
		answer.raise_for_status()
		browser.start_page = answer.json()["home_page"]
	return browser


def call(browser, method, **arguments):
	answer = browser.post(f"{WEB}/api/method/{method}", json=arguments)
	answer.raise_for_status()
	return answer.json().get("message")


def hire():
	"""A salesperson, an administrator and somebody who has nothing to do with sales."""
	for name, role in (("ann", "Sales User"), ("omar", "System Manager"), ("bob", "Translator")):
		user = {
			"doctype": "User",
			"email": f"{name}@example.com",
			"first_name": name,
			"send_welcome_email": 0,
		}
		frappe.get_doc(user | {"roles": [{"role": role}], "new_password": PASSWORD}).insert()
	set_encrypted_password("User", "ann@example.com", "kept-secret", "api_secret")


def look():
	tools = frappe.get_installed_apps()
	erp = "erpnext" in tools
	return {
		"apps": tools,
		"noted": sorted(frappe.conf.data_versions),
		"tables of the ERP": frappe.db.table_exists("GL Entry", cached=False),
		"roles of the ERP": bool(frappe.db.exists("Role", "Stock User")),
		"tables of the CRM": frappe.db.table_exists("CRM Deal", cached=False),
		"date": frappe.utils.formatdate("2026-12-25"),
		"page": frappe.db.get_single_value("Print Settings", "pdf_page_size"),
		"time zone": frappe.db.get_single_value("System Settings", "time_zone"),
		"jobs from the future": frappe.db.count(
			"Scheduled Job Type", {"creation": (">", frappe.utils.now_datetime())}
		),
		"books": erp
		and frappe.db.get_value("Company", {}, ["name", "default_currency", "chart_of_accounts"]),
		"invented taxes": erp and frappe.db.count("Sales Taxes and Charges Template"),
		"immutable ledger": erp
		and frappe.db.get_single_value("Accounts Settings", "enable_immutable_ledger"),
		"demo data": frappe.db.get_default("crm_demo_data_created"),
	}


def records():
	return {
		"deals": frappe.get_all("CRM Deal", fields=["organization", "status"], order_by="creation"),
		"file": [frappe.get_doc("File", {"file_name": "care-plan.txt"}).get_content()],
		"password": get_decrypted_password("User", "ann@example.com", "api_secret"),
	}


def add_a_file():
	file = {"doctype": "File", "file_name": "care-plan.txt", "content": "mornings only", "is_private": 1}
	frappe.get_doc(file).insert()


def keep_books():
	"""What the customer has in the ERP before the CRM comes: an invoice and a tax of its own."""
	name = frappe.db.get_value("Company", {})
	account = {"company": name, "account_type": "Tax", "is_group": 0}
	tax = {"charge_type": "On Net Total", "account_head": frappe.db.get_value("Account", account)}
	tax |= {"description": "Travis County", "rate": 8.25}
	template = {"doctype": "Sales Taxes and Charges Template", "title": "Austin", "company": name}
	frappe.get_doc(template | {"taxes": [tax]}).insert()
	frappe.get_doc(
		{"doctype": "Item", "item_code": "Storage", "item_group": "Services", "is_stock_item": 0}
	).insert()
	frappe.get_doc({"doctype": "Customer", "customer_name": "Blue Ox Tools"}).insert()
	invoice = {"doctype": "Sales Invoice", "customer": "Blue Ox Tools", "company": name}
	frappe.get_doc(invoice | {"items": [{"item_code": "Storage", "qty": 2, "rate": 50}]}).insert().submit()


def books():
	rows = "select account, sum(debit), sum(credit) from `tabGL Entry` group by account order by account"
	return {
		"ledger": [[account, float(debit), float(credit)] for account, debit, credit in frappe.db.sql(rows)],
		"taxes": frappe.get_all("Sales Taxes and Charges Template", pluck="title"),
	}


class TestTools(UnitTestCase):
	works = test_company.TestCompany.works
	refused = test_company.TestCompany.refused

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not os.environ.get("KEEP"):
			inside("erase", frappe.local.site)

	def opens(self, site):
		return requests.get(f"{WEB}/login", headers={"Host": site}).status_code

	def test_1_the_crm_alone(self):
		for tools, reason in (((), "Missing option '--tool'"), (("--tool", "wms"), "'wms' is not one of")):
			self.refused(reason, "create-company", CARE, "--name", NAME, *WHERE, *tools)
		self.assertFalse([*Path().glob(f"{CARE}*/"), *Path(os.environ["RESTIC_REPOSITORY"]).glob(CARE)])

		self.works("create-company", CARE, "--name", NAME, *WHERE, "--tool", "crm")
		self.assertEqual(
			inside("look", CARE, __name__),
			{
				"apps": ["frappe", "crm", "equip_core"],
				"noted": ["crm", "equip_core", "frappe"],
				"tables of the ERP": False,
				"roles of the ERP": False,
				"tables of the CRM": True,
				"date": "12/25/2026",
				"page": "Letter",
				"time zone": "America/Chicago",
				"jobs from the future": 0,
				"books": False,
				"invented taxes": False,
				"immutable ledger": False,
				"demo data": None,
			},
		)
		inside("hire", CARE, __name__)
		inside("add_a_file", CARE, __name__)
		ann, omar = web(CARE, "ann@example.com"), web(CARE, "omar@example.com")
		self.assertEqual([ann.start_page, omar.start_page], ["crm", "crm"])
		for client in ("R. Doyle", "I. Shaw"):
			deal = {"organization_name": client, "first_name": client, "status": "Qualification"}
			deal["deal_owner"] = "ann@example.com"
			call(ann, "crm.fcrm.doctype.crm_deal.crm_deal.create_deal", doc=deal)
		self.assertEqual([app["title"] for app in call(omar, "frappe.apps.get_apps")], ["CRM"])
		# What isn't there can't be asked for either.
		self.assertGreaterEqual(
			omar.get(f"{WEB}/api/method/erpnext.crm.frappe_crm_api.create_customer").status_code, 400
		)
		self.assertEqual(omar.get(f"{WEB}/api/resource/Sales Invoice").status_code, 404)
		for person in (ann, omar):
			person.get(f"{WEB}/crm").raise_for_status()
		self.assertIsNone(inside("look", CARE, __name__)["demo data"])
		self.works("backup-company", CARE)
		self.works("prove-restore", CARE)
		self.works("--site", CARE, "migrate", "--skip-search-index")

	def test_2_a_kill_before_the_backup_changes_nothing(self):
		before = company.settings_of(CARE)
		process = start("add-tool", CARE, "erp")
		test_company.wait_for(f"{CARE}/open.json", process)
		time.sleep(1)
		kill(process)
		self.assertEqual(company.settings_of(CARE)["maintenance_mode"], 1)
		self.works("backup-company", CARE)
		self.assertEqual(company.settings_of(CARE), before)

	def adds_at_once(self, site, tool):
		"""Without the minute in which every web process notices that the company is closed."""
		arguments = ("--args", f"['{site}', '{tool}']")
		return start("--site", frappe.local.site, "execute", f"{__name__}.add_at_once", *arguments)

	def test_3_a_kill_after_the_backup_can_be_undone(self):
		kept = inside("records", CARE, __name__)
		self.assertEqual(len(kept["deals"]), 2)
		process = self.adds_at_once(CARE, "erp")
		while not test_company.sql("show tables like 'tabGL Entry'", folder=CARE):
			self.assertIsNone(process.poll(), process.poll() is not None and finish(process).output)
			time.sleep(0.5)
		kill(process)
		[way_back] = re.findall(r"Then run: bench (.*)", finish(process).output)
		# The nightly backup comes along before the operator does.
		self.works("backup-company", CARE)
		self.assertEqual(self.opens(CARE), 503)
		self.works(*way_back.split())
		self.assertEqual(self.opens(CARE), 200)
		self.assertEqual(inside("look", CARE, __name__)["apps"], ["frappe", "crm", "equip_core"])
		self.assertEqual(inside("records", CARE, __name__), kept)

	def test_4_the_erp_is_added(self):
		kept = inside("records", CARE, __name__)
		self.works("add-tool", CARE, "erp")
		self.assertEqual(self.opens(CARE), 200)
		now = inside("look", CARE, __name__)
		self.assertEqual(now["apps"], ["frappe", "crm", "erpnext", "equip_core"])
		self.assertEqual(now["noted"], ["crm", "equip_core", "erpnext", "frappe"])
		self.assertEqual(now["books"], [NAME, "USD", "United States - Chart of Accounts"])
		self.assertEqual(
			[now["invented taxes"], now["immutable ledger"], now["jobs from the future"]], [0, 1, 0]
		)
		self.assertEqual(inside("records", CARE, __name__), kept)
		before = company.settings_of(CARE)
		self.assertIn("has the ERP already", self.works("add-tool", CARE, "erp"))
		self.assertEqual(company.settings_of(CARE), before)

		ann, bob = web(CARE, "ann@example.com"), web(CARE, "bob@example.com")
		self.assertEqual([ann.start_page, bob.start_page], ["crm", "desk"])
		self.assertEqual([app["title"] for app in call(ann, "frappe.apps.get_apps")], ["CRM", "ERP"])
		first, second = sorted(
			deal["name"] for deal in call(ann, "frappe.client.get_list", doctype="CRM Deal")
		)
		change = {"doctype": "CRM Deal", "name": first}
		call(ann, "frappe.client.set_value", **change, fieldname="status", value="Won")
		call(ann, "frappe.client.set_value", **change, fieldname="next_step", value="Send the first invoice")
		self.assertEqual(inside("customers", CARE, __name__), [["R. Doyle", first]])
		link = "crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings"
		self.assertTrue(call(ann, f"{link}.can_create_quotations"))
		self.assertIn(f"party_name={second}", call(ann, f"{link}.get_quotation_url", crm_deal=second))

	def test_5_the_crm_is_added_to_the_erp(self):
		self.works("create-company", STORE, "--name", "Smith Storage LLC", *WHERE, "--tool", "erp")
		self.assertEqual(inside("look", STORE, __name__)["apps"], ["frappe", "erpnext", "equip_core"])
		inside("hire", STORE, __name__)
		self.assertEqual(web(STORE, "ann@example.com").start_page, "desk")
		inside("keep_books", STORE, __name__)
		kept = inside("books", STORE, __name__)
		self.assertEqual([len(kept["ledger"]), kept["taxes"]], [2, ["Austin"]])
		process = finish(self.adds_at_once(STORE, "crm"))
		self.assertEqual(process.returncode, 0, process.output[-2000:])
		self.assertEqual(inside("look", STORE, __name__)["apps"], ["frappe", "crm", "erpnext", "equip_core"])
		self.assertEqual(inside("books", STORE, __name__), kept)
		self.assertEqual(web(STORE, "ann@example.com").start_page, "crm")


def add_at_once(site, tool):
	with patch.object(company.time, "sleep"):
		company.add_tool(site, tool)


def customers():
	return [list(row) for row in frappe.db.sql("select customer_name, crm_deal from tabCustomer")]


class TestBrand(IntegrationTestCase):
	"""In the company of the development system that has both tools."""

	def visit(self, path):
		return requests.get(f"{WEB}{path}", headers={"Host": frappe.local.site})

	def test_our_name_on_the_way_in(self):
		page = BeautifulSoup(self.visit("/login").text, "html.parser")
		pictures = [tag.get("src") or tag.get("href") for tag in page.select("img, link[rel*=icon]")]
		self.assertEqual(set(pictures), {brand.LOGO})
		self.assertIn(brand.NAME, page.title.text)
		self.assertNotRegex(page.get_text(), MAKERS)
		self.assertEqual(self.visit(brand.LOGO).headers["Content-Type"], "image/png")

	def test_our_name_inside(self):
		self.assertIn("equip_core.brand.boot", frappe.get_hooks("extend_bootinfo"))
		bootinfo = get_bootinfo()
		brand.boot(bootinfo)
		tools = {app["app_name"]: app for app in bootinfo.app_data}
		listed = {app["name"]: app for app in brand.get_apps()}
		for engine_name, name in brand.TOOLS.items():
			logo = f"{brand.IMAGES}/{name.lower()}.svg"
			tool = tools[engine_name]
			self.assertEqual([tool["app_title"], tool["app_logo_url"]], [name, logo])
			self.assertEqual([listed[engine_name]["title"], listed[engine_name]["logo"]], [name, logo])
			self.assertEqual(self.visit(logo).status_code, 200)

	def test_a_migration_puts_it_back(self):
		self.assertEqual(frappe.get_hooks("after_migrate")[-1], "equip_core.brand.apply")
		places = (
			("Website Settings", "app_logo"),
			("Navbar Settings", "app_logo"),
			("FCRM Settings", "brand_logo"),
		)
		for place in places:
			frappe.db.set_single_value(*place, "/assets/erpnext/images/erpnext-logo.svg")
		links = (
			frappe.get_doc("Navbar Settings").help_dropdown + frappe.get_doc("FCRM Settings").dropdown_items
		)
		for link in links:
			link.db_set("hidden", 0)
		brand.apply()
		for place in places:
			self.assertEqual(frappe.db.get_single_value(*place), brand.LOGO)
		links = (
			frappe.get_doc("Navbar Settings").help_dropdown + frappe.get_doc("FCRM Settings").dropdown_items
		)
		seen = {link.get("item_label") or link.get("label") for link in links if not link.hidden}
		self.assertEqual(seen & {"About", "Settings"}, {"About", "Settings"})
		self.assertFalse(seen & {"Documentation", "User Forum", "Login to Frappe Cloud", "Frappe Support"})

	def test_our_name_in_an_email(self):
		page = BeautifulSoup(get_formatted_html("Hello", "Good morning", with_container=True), "html.parser")
		self.assertTrue(page.img["src"].endswith(brand.LOGO))
		self.assertNotRegex(str(page), MAKERS)

	def test_browsers_stay_here(self):
		for path in ("/login", "/crm", "/desk", "/no-such-page", "/api/method/ping"):
			rule = self.visit(path).headers["Content-Security-Policy"]
			self.assertIn("default-src 'self'", rule)
			self.assertIn("frame-ancestors 'self'", rule)
			self.assertEqual(
				{urlparse(word).hostname for word in rule.split() if "://" in word}, {frappe.local.site}
			)

	def test_a_form_may_be_shown_on_the_customers_website(self):
		form = {
			"doctype": "Web Form",
			"title": "Ask for care",
			"route": "ask-for-care",
			"doc_type": "CRM Lead",
		}
		form |= {
			"module": "FCRM",
			"crm_published": 1,
			"allowed_embedding_domains": "https://clinic.example.com",
		}
		field = {"fieldname": "first_name", "fieldtype": "Data", "label": "Your name", "reqd": 1}
		form = frappe.get_doc(form | {"web_form_fields": [field]}).insert()
		frappe.db.commit()
		try:
			answer = self.visit("/crm-form/ask-for-care")
		finally:
			form.delete()
			frappe.db.commit()
		self.assertEqual(answer.status_code, 200)
		rule = answer.headers["Content-Security-Policy"]
		self.assertIn("default-src 'self'", rule)
		self.assertIn("frame-ancestors 'self' https://clinic.example.com", rule)
