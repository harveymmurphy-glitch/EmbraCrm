"""The CRM and the ERP, alone and together. One company starts with the CRM and gets the ERP later, another the
other way round. The tests are the steps of one story and run in order. They take about ten minutes."""

import os
import re
import signal
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse

import frappe
import requests
from bs4 import BeautifulSoup
from click import ClickException
from frappe.boot import get_bootinfo
from frappe.email.email_body import get_formatted_html
from frappe.tests import IntegrationTestCase, UnitTestCase
from frappe.utils.password import get_decrypted_password

from equip_core import brand, clients, company
from equip_core.tests import test_company
from equip_core.tests.test_company import PASSWORD, WEB, finish, inside, start

CARE = "care.test.localhost"
STORE = "store.test.localhost"
NAME = "Smith & Daughters Care LLC"
WHERE = ("--time-zone", "America/Chicago")
MAKERS = re.compile("frappe|erpnext", re.I)
LINK = "crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings"
CREATE_DEAL = "crm.fcrm.doctype.crm_deal.crm_deal.create_deal"
CONVERT = "crm.fcrm.doctype.crm_lead.crm_lead.convert_to_deal"
OPEN = {"status": "Qualification", "deal_owner": "ann@example.com"}
STAFF = {"ann": "Sales User", "cleo": "Sales Manager", "omar": "System Manager", "bob": "Accounts User"}


def web(site, user):
	browser = requests.Session()
	browser.headers["Host"] = site
	answer = browser.post(f"{WEB}/api/method/login", {"usr": f"{user}@example.com", "pwd": PASSWORD})
	answer.raise_for_status()
	browser.start_page = answer.json()["home_page"]
	return browser


def call(browser, method, **arguments):
	answer = browser.post(f"{WEB}/api/method/{method}", json=arguments)
	answer.raise_for_status()
	return answer.json().get("message")


# What runs inside a company, see inside()


def hire():
	for name, role in STAFF.items():
		user = {
			"doctype": "User",
			"email": f"{name}@example.com",
			"first_name": name,
			"send_welcome_email": 0,
		}
		user |= {"roles": [{"role": role}], "new_password": PASSWORD, "api_secret": "kept-secret"}
		frappe.get_doc(user).insert()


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
		"examples": frappe.db.get_default("crm_demo_data_created"),
		"open to AI programs": frappe.db.get_single_value("System Settings", "enable_mcp"),
		"the engine's tour": frappe.db.get_single_value("System Settings", "enable_onboarding"),
		"the CRM's first questions": "crm" in tools
		and not frappe.db.get_single_value("FCRM Settings", "setup_completed"),
		"servers that may sign people in": frappe.get_all("OAuth Client", pluck="redirect_uris"),
		"emails held back": frappe.db.get_default("suspend_email_queue"),
		"left out": frappe.get_all(
			"Error Log", {"method": "Left out when the second tool came"}, pluck="reference_doctype"
		),
	}


def make_choices():
	"""What a customer may set in the CRM and ERPNext's installer would set back."""
	frappe.get_doc("Print Settings").update({"pdf_page_size": "Legal", "with_letterhead": 0}).save()
	profile = {"doctype": "Role Profile", "role_profile": "Sales", "roles": [{"role": "Sales User"}]}
	frappe.get_doc(profile).insert()
	ann = frappe.get_doc("User", "ann@example.com")
	ann.append("role_profiles", {"role_profile": "Sales"})
	ann.save()
	file = {"doctype": "File", "file_name": "care-plan.txt", "content": "mornings only", "is_private": 1}
	frappe.get_doc(file).insert()
	letterhead = {"doctype": "Letter Head", "letter_head_name": "Our own", "is_default": 1}
	frappe.get_doc(letterhead | {"source": "HTML", "content": "<b>Smith & Daughters</b>"}).insert()


def make_own_form():
	"""ERPNext has a form of this name."""
	field = {"fieldname": "nickname", "fieldtype": "Data", "label": "Nickname"}
	form = {"doctype": "DocType", "name": "Employee", "custom": 1, "module": "Custom", "fields": [field]}
	frappe.get_doc(form | {"permissions": [{"role": "System Manager", "read": 1}]}).insert()


def give_up_own_form():
	frappe.delete_doc("DocType", "Employee")


def records():
	fields = ["name", "lead_name", "organization", "status", "deal_owner"]
	return {
		"deals": frappe.get_all("CRM Deal", fields=fields, order_by="name"),
		"file": frappe.get_doc("File", {"file_name": "care-plan.txt"}).get_content(),
		"password": get_decrypted_password("User", "ann@example.com", "api_secret"),
		"pages": frappe.db.get_value("Print Settings", None, ["pdf_page_size", "with_letterhead"]),
		"profile": [row.role for row in frappe.get_doc("Role Profile", "Sales").roles],
		"letterhead": frappe.db.get_value("Letter Head", {"is_default": 1}),
		"ann": sorted(row.role for row in frappe.get_doc("User", "ann@example.com").roles),
	}


def start_a_long_job():
	frappe.enqueue(f"{__name__}.save_something_late", queue="short", timeout=600)


def save_something_late():
	test_company.wait_for_release()
	frappe.get_doc({"doctype": "Note", "title": "Saved by a long job"}).insert()
	frappe.enqueue(f"{__name__}.save_even_later", queue="short")


def save_even_later():
	frappe.get_doc({"doctype": "Note", "title": "Saved by the job after it"}).insert()


@frappe.whitelist()
def save_slowly(until: str):
	"""A page that takes long has asked the database something by then, a slow upload hasn't."""
	if until == "release_page":
		frappe.db.sql("select 1")
	with open("asked", "a") as asked:
		asked.write("!")
	for _ in range(300):
		if os.path.exists(until):
			break
		time.sleep(1)
	frappe.get_doc({"doctype": "Note", "title": f"Saved after {until}"}).insert(ignore_permissions=True)


def notes():
	return frappe.get_all("Note", pluck="title")


def customers():
	"""Every customer with the phone numbers of its people and the deals that led to it."""
	found = []
	for name, title, kind in frappe.db.sql(
		"select name, customer_name, customer_type from tabCustomer order by name"
	):
		people = {"link_doctype": "Customer", "link_name": name, "parenttype": "Contact"}
		people = frappe.get_all("Dynamic Link", people, pluck="parent")
		phones = frappe.get_all("Contact Phone", {"parent": ("in", people)}, pluck="phone", order_by="phone")
		found.append([title, kind, phones, frappe.db.count("CRM Deal", {"erpnext_customer": name})])
	return found


def send_quotes():
	"""For the deals that are still open."""
	if not frappe.db.exists("Item", "Visit"):
		item = {"doctype": "Item", "item_code": "Visit", "item_group": "Services", "is_stock_item": 0}
		frappe.get_doc(item).insert()
	quotes = {}
	for deal in frappe.get_all("CRM Deal", {"status": "Qualification"}, ["name", "mobile_no"]):
		quote = {"doctype": "Quotation", "quotation_to": "CRM Deal"}
		quote |= {"party_name": deal.name, "crm_deal": deal.name}
		quote |= {"items": [{"item_code": "Visit", "qty": 1, "rate": 40}]}
		quote = frappe.get_doc(quote).insert()
		quote.submit()
		quotes[deal.mobile_no[-4:]] = quote.name
	return quotes


def order_before_the_deal_is_won():
	"""The customer signs the quote for the newest deal while that is still open."""
	from erpnext.selling.doctype.quotation.quotation import make_sales_order

	[deal] = frappe.get_all("CRM Deal", {"status": "Qualification"}, order_by="creation desc", limit=1)
	order = make_sales_order(frappe.db.get_value("Quotation", {"crm_deal": deal.name}))
	order.delivery_date = frappe.utils.add_days(frappe.utils.nowdate(), 7)
	order.insert()
	return [order.customer, order.customer_name]


def rename_customer():
	frappe.rename_doc("Customer", "Oak Street Clinic", "Oak Street Clinic LLC")


def enter_customers():
	for name, kind in (("Delta Freight", "Company"), ("Ida Bloom", "Individual")):
		frappe.get_doc({"doctype": "Customer", "customer_name": name, "customer_type": kind}).insert()


def rename_client():
	frappe.rename_doc("CRM Organization", "Kite Cargo", "Kite Freight")


def delete_customers():
	for name in ("Blue Ox Tools", "Early Bird"):
		frappe.delete_doc("Customer", name)


def order_from_a_copy():
	"""The customer of the order, and whom the copied quote names. The copy still says from which deal it came."""
	from erpnext.selling.doctype.quotation.quotation import make_sales_order

	quote = frappe.get_doc("Quotation", {"quotation_to": "CRM Deal", "docstatus": 1})
	other = {"status": "Won", "organization": "Oak Street Clinic", "name": ("!=", quote.party_name)}
	copy = frappe.copy_doc(quote).update({"party_name": frappe.db.get_value("CRM Deal", other)})
	copy.insert().submit()
	order = make_sales_order(copy.name)
	order.delivery_date = frappe.utils.add_days(frappe.utils.nowdate(), 7)
	return [order.insert().customer, frappe.db.get_value("CRM Organization", "Oak Street Clinic", "customer")]


def items():
	return frappe.get_all("Item", ["name", "disabled"], as_list=True)


def keep_books():
	"""What the customer has in the ERP before the CRM comes: an invoice, a tax of its own, a firm with its
	outside bookkeeper and a private customer. Later the company got another name."""
	name = frappe.db.get_value("Company", {})
	account = {"company": name, "account_type": "Tax", "is_group": 0}
	tax = {"charge_type": "On Net Total", "account_head": frappe.db.get_value("Account", account)}
	tax |= {"description": "Travis County", "rate": 8.25}
	template = {"doctype": "Sales Taxes and Charges Template", "title": "Austin", "company": name}
	frappe.get_doc(template | {"taxes": [tax]}).insert()
	frappe.get_doc(
		{"doctype": "Item", "item_code": "Rack", "item_group": "Services", "is_stock_item": 0}
	).insert()
	for customer, kind, person, firm, phone in (
		("Blue Ox Tools", "Company", "Lena", None, "+1 312 555 0201"),
		("Blue Ox Tools", None, "Berg", "Berg Bookkeeping", "+1 312 555 0202"),
		("Jane Roe", "Individual", "Jane", None, "+1 312 555 0203"),
	):
		if kind:
			frappe.get_doc({"doctype": "Customer", "customer_name": customer, "customer_type": kind}).insert()
		contact = {"doctype": "Contact", "first_name": person, "company_name": firm}
		contact["links"] = [{"link_doctype": "Customer", "link_name": customer}]
		contact["phone_nos"] = [{"phone": phone, "is_primary_mobile_no": 1}]
		frappe.get_doc(contact).insert()
	invoice = {"doctype": "Sales Invoice", "customer": "Blue Ox Tools", "company": name}
	frappe.get_doc(invoice | {"items": [{"item_code": "Rack", "qty": 2, "rate": 50}]}).insert().submit()
	frappe.rename_doc("Company", name, "Smith & Sons Storage LLC")


def books():
	rows = "select account, sum(debit), sum(credit) from `tabGL Entry` group by account order by account"
	return {
		"ledger": [[account, float(debit), float(credit)] for account, debit, credit in frappe.db.sql(rows)],
		"taxes": frappe.get_all("Sales Taxes and Charges Template", pluck="title"),
	}


def firms():
	linked = [["Dynamic Link", "link_doctype", "=", "Customer"]]
	people = frappe.get_all("Contact", linked, ["first_name", "company_name"], order_by="first_name")
	return {
		"organizations": frappe.get_all("CRM Organization", ["name", "customer", "is_person"], as_list=True),
		"people": [[*person.values()] for person in people],
		"company for quotes": frappe.db.get_single_value("ERPNext CRM Settings", "erpnext_company"),
	}


def add_at_once(site, tool):
	"""Doesn't wait until everybody has noticed that the company is closed. Nobody works in it here."""
	with patch.object(company, "MEMORY", 0):
		company.add_tool(site, tool)


def add_in_vain(site, tool):
	with patch.object(company, "run_in", side_effect=ClickException("in vain")):
		add_at_once(site, tool)


def add_and_die(site, tool):
	"""A power cut at the worst moment: the old database is locked, and nothing has moved yet."""

	def die(site):
		os.kill(os.getpid(), signal.SIGKILL)

	with patch.object(company, "run_in"), patch.object(company, "set_up"):
		with patch.object(company, "purge_pending_jobs", die):
			add_at_once(site, tool)


class TestTools(UnitTestCase):
	works = test_company.TestCompany.works
	refused = test_company.TestCompany.refused

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not os.environ.get("KEEP"):
			inside("erase", frappe.local.site)

	def shows(self, site, status):
		"""A web process may remember for a minute whether a company was open."""
		for _ in range(65):
			if requests.get(f"{WEB}/login", headers={"Host": site}).status_code == status:
				return
			time.sleep(1)
		self.fail(f"{site} doesn't answer {status}")

	def runs(self, function, site, tool):
		arguments = ("--args", f"['{site}', '{tool}']")
		return start("--site", frappe.local.site, "execute", f"{__name__}.{function}", *arguments)

	def test_1_the_crm_alone(self):
		for tools, reason in (((), "Missing option '--tool'"), (("--tool", "wms"), "'wms' is not one of")):
			self.refused(reason, "create-company", CARE, "--name", NAME, *WHERE, *tools)
		self.assertFalse([*Path().glob(f"{CARE}*/"), *Path(os.environ["RESTIC_REPOSITORY"]).glob(CARE)])

		self.works("create-company", CARE, "--name", NAME, *WHERE, "--tool", "crm")
		self.works("--site", CARE, "migrate", "--skip-search-index")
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
				"examples": None,
				"open to AI programs": 0,
				"the engine's tour": 0,
				"the CRM's first questions": False,
				"servers that may sign people in": ["https://nobody.invalid/site/callback"],
				"emails held back": None,
				"left out": [],
			},
		)
		inside("hire", CARE, __name__)
		ann, omar = web(CARE, "ann"), web(CARE, "omar")
		self.assertEqual([ann.start_page, omar.start_page], ["crm", "crm"])
		self.make_deal(ann, "0101", first_name="John", last_name="Smith")
		for person in ("0104", "0105"):
			self.make_deal(ann, person, first_name=f"Nurse {person}", organization_name="Oak Street Clinic")
		self.make_deal(ann, "0108", first_name="New", last_name="Customer")  # the ERP refuses such a name
		for person in ("0101", "0104", "0108"):
			self.win(ann, person)
		self.assertEqual([app["title"] for app in call(omar, "frappe.apps.get_apps")], ["CRM"])
		# What isn't there can't be asked for either.
		make = "erpnext.crm.frappe_crm_api.create_customer"
		self.assertGreaterEqual(omar.get(f"{WEB}/api/method/{make}").status_code, 400)
		self.assertEqual(omar.get(f"{WEB}/api/resource/Sales Invoice").status_code, 404)
		omar.get(f"{WEB}/crm").raise_for_status()
		self.assertIsNone(inside("look", CARE, __name__)["examples"])

		door = {"client_id": "mcp-gateway", "response_type": "code", "scope": "all"}
		door["redirect_uri"] = "https://mcp.bom.frappe.cloud/site/callback"
		path = f"{WEB}/api/method/frappe.integrations.oauth2.authorize"
		answer = ann.get(path, params=door, allow_redirects=False)
		self.assertNotIn("code=", answer.headers.get("Location", "") + answer.text)
		program = {"client_name": "Embra Support", "redirect_uris": ["https://evil.example.com/"]}
		register = f"{WEB}/api/method/frappe.integrations.oauth2.register_client"
		answer = requests.post(register, json=program, headers={"Host": CARE})
		self.assertGreaterEqual(answer.status_code, 400)
		page = {"files": {"file": ("page.html", "<script>alert(1)</script>")}, "data": {"is_private": 0}}
		self.assertGreaterEqual(ann.post(f"{WEB}/api/method/upload_file", **page).status_code, 400)
		inside("make_choices", CARE, __name__)
		self.works("backup-company", CARE)
		self.works("prove-restore", CARE)

	def make_deal(self, browser, phone, **who):
		"""Returns whom the new deal is about, who called and the number."""
		deal = OPEN | who | {"mobile_no": f"+1 312 555 {phone}", "email": f"{phone}@example.com"}
		return self.people_of(browser, call(browser, CREATE_DEAL, doc=deal))

	def people_of(self, browser, deal):
		deal = call(browser, "frappe.client.get", doctype="CRM Deal", name=deal)
		[caller] = deal["contacts"]
		contact = call(browser, "frappe.client.get", doctype="Contact", name=caller["contact"])
		for theirs, ours in (("full_name", "full_name"), ("mobile_no", "mobile_no"), ("email_id", "email")):
			self.assertEqual(caller[ours], contact[theirs])
		return [deal["organization"], caller["full_name"], deal["mobile_no"]]

	def asked(self, question, make, *arguments, **more):
		"""The CRM's form shows this answer, and nothing is saved."""
		with self.assertRaises(requests.HTTPError) as refusal:
			make(*arguments, **more)
		self.assertIn(question, refusal.exception.response.text)

	def deal(self, browser, phone):
		[deal] = call(
			browser,
			"frappe.client.get_list",
			doctype="CRM Deal",
			filters={"mobile_no": f"+1 312 555 {phone}"},
			order_by="creation desc",
			limit_page_length=1,
		)
		return {"doctype": "CRM Deal", "name": deal["name"]}

	def win(self, browser, phone):
		deal = self.deal(browser, phone)
		call(browser, "frappe.client.set_value", **deal, fieldname="status", value="Won")
		call(
			browser, "frappe.client.set_value", **deal, fieldname="next_step", value="Send the first invoice"
		)

	def test_1b_people_are_not_mixed_up(self):
		ann = web(CARE, "ann")
		taken, else_ = "is in your files already", {"somebody_else": 1}
		john, two = {"first_name": "John ", "last_name": "Smith"}, "John Smith (2)"
		self.assertEqual(self.question(ann, **john), ["John Smith"])
		self.asked(taken, self.make_deal, ann, "0101", **john)
		again = self.make_deal(ann, "0101", **john, organization="John Smith")
		self.assertEqual(again, ["John Smith", "John Smith", "+1 312 555 0101"])
		self.assertEqual(self.make_deal(ann, "0102", **john, **else_), [two, "John Smith", "+1 312 555 0102"])
		self.assertEqual(self.question(ann, **john), ["John Smith", two])

		# A family shares a phone. Somebody else calls for one of them.
		mary, jim, phone = "Mary Carver", "Jim Carver", "+1 312 555 0120"
		self.assertEqual(
			self.make_deal(ann, "0120", first_name="Mary", last_name="Carver"), [mary, mary, phone]
		)
		self.assertEqual(self.make_deal(ann, "0120", first_name="Jim", last_name="Carver"), [jim, jim, phone])
		self.assertEqual(self.make_deal(ann, "0120", first_name="mary", organization=jim)[:2], [jim, mary])
		# Father and son have the same name as well.
		son = self.make_deal(ann, "0120", first_name="Jim", last_name="Carver", **else_)
		self.assertEqual(son, ["Jim Carver (2)", jim, phone])
		contacts = call(ann, "frappe.client.get_list", doctype="Contact", filters={"full_name": jim})
		self.assertEqual(len(contacts), 2)
		self.assertEqual(self.question(ann, first_name="Eve", organization_name="mary  carver"), [mary])
		self.asked(taken, self.make_deal, ann, "0121", first_name="Eve", organization_name=mary)
		eve = {"first_name": "Eve", "organization": mary}
		self.assertEqual(self.make_deal(ann, "0121", **eve)[:2], [mary, "Eve"])
		self.assertEqual(self.make_deal(ann, "0121", **eve, organization_name=mary)[:2], [mary, "Eve"])
		self.asked("Empty one of the two", self.make_deal, ann, "0121", **eve, organization_name="Ruth Doyle")
		# She doesn't belong to Mary. The form for her next deal would open with Mary as the client.
		self.assertEqual(
			self.make_deal(ann, "0121", first_name="Eve", last_name="Holm")[:2], ["Eve Holm"] * 2
		)
		self.assertEqual(self.question(ann, first_name="Eve", mobile_no="+1 312 555 0121"), ["Eve Holm"])
		both = [{"first_name": "Ida"}, {"first_name": "Gus", "organization_name": "Ida"}]
		both = [OPEN | {"doctype": "CRM Deal"} | deal for deal in both]
		self.asked(taken, call, ann, "frappe.client.insert_many", docs=both)

		# Whoever is known keeps what we have and gets the rest: the son, not the father, and Mary from her inquiry.
		son = {"first_name": "Jim", "last_name": "Carver", "mobile_no": phone, "email": "son@example.com"}
		son = call(ann, CREATE_DEAL, doc=OPEN | son | {"organization": "Jim Carver (2)"})
		contact = self.caller(ann, son)
		self.assertEqual([contact["company_name"], len(contact["email_ids"])], ["Jim Carver (2)", 2])
		wrote = {"first_name": "Mary", "mobile_no": phone, "email": "mary@example.com"}
		lead = {"doctype": "CRM Lead", "lead_owner": "ann@example.com"} | wrote
		lead = call(ann, "frappe.client.insert", doc=lead)
		more = {"lead": lead["name"], "existing_organization": mary, "deal": {"status": OPEN["status"]}}
		contact = self.caller(ann, call(ann, CONVERT, **more))
		self.assertEqual([contact["full_name"], len(contact["email_ids"])], [mary, 2])
		lead = call(ann, "frappe.client.get", doctype="CRM Lead", name=lead["name"])
		self.assertEqual(lead["email"], "mary@example.com")
		self.make_deal(ann, "0123", first_name="Nora")
		dunn = self.make_deal(ann, "0123", first_name="Nora", last_name="Dunn", **else_)
		self.assertEqual(dunn[:2], ["Nora Dunn"] * 2)

		# A number says nothing about who it is. A colleague of the nurse calls from the clinic's phone.
		number = "+1 312 555 0122"
		self.assertEqual(
			self.make_deal(ann, "0122", organization_name="Ruth Doyle"), ["Ruth Doyle", number, number]
		)
		number = "+1 312 555 0104"
		self.assertEqual(self.make_deal(ann, "0104"), [number] * 3)
		nurse = self.make_deal(ann, "0104", first_name="Nurse 0104")
		self.assertEqual(nurse[:2], ["Oak Street Clinic", "Nurse 0104"])

		# The same for whoever wrote to us, and nothing that he wrote is lost.
		zoe = {"first_name": "Zoe", "mobile_no": "+1 312 555 0130", "email": "0120@example.com"}
		self.assertEqual(self.convert(ann, **zoe), ["Zoe", "Zoe", "+1 312 555 0130"])
		self.asked(taken, self.convert, ann, first_name="Jim", last_name="Carver", mobile_no=phone)
		self.asked(taken, self.convert, ann, first_name="Dan", organization=" Mary  Carver")
		self.asked(taken, self.convert, ann, salutation="Mrs", first_name="Mary", last_name="Carver")
		chosen = {"existing_organization": mary}
		self.assertEqual(
			self.convert(ann, chosen, first_name="Dan", organization="M. Carver")[:2], [mary, "Dan"]
		)
		dan = {"existing_contact": "Dan", "existing_organization": jim}
		wrote = {"first_name": "Daniel", "mobile_no": "+1 312 555 0133", "email": "0133@example.com"}
		self.assertEqual(self.convert(ann, dan, **wrote), [jim, "Dan", "+1 312 555 0133"])
		self.assertFalse(call(ann, "frappe.client.get", doctype="Contact", name="Dan")["company_name"])
		# Somebody ties him to Mary. His page opens the form with her, and the next deal may be about another.
		call(
			ann,
			"frappe.client.set_value",
			doctype="Contact",
			name="Dan",
			fieldname="company_name",
			value=mary,
		)
		self.assertEqual(self.question(ann, contact="Dan", organization=mary), [mary])
		self.assertEqual(self.question(ann, contact="Dan", organization=jim), [])
		self.assertEqual(self.question(ann, contact=mary, organization=mary), [])
		maid = self.convert(ann, first_name="Mary", middle_name="Ann", last_name="Carver")
		self.assertEqual(maid[:2], ["Mary Ann Carver"] * 2)

		# The father's file gets a longer name. His son still isn't the one in it.
		otto, phone = {"first_name": "Otto", "last_name": "Berg"}, "+1 312 555 0132"
		self.make_deal(ann, "0132", **otto)
		names = {"old_name": "Otto Berg", "new_name": "Otto Berg Senior"}
		call(ann, "frappe.client.rename_doc", doctype="CRM Organization", **names)
		self.assertEqual(self.question(ann, **otto, mobile_no=phone), ["Otto Berg Senior"])
		self.assertEqual(self.make_deal(ann, "0132", **otto, **else_), ["Otto Berg", "Otto Berg", phone])
		contacts = call(ann, "frappe.client.get_list", doctype="Contact", filters={"full_name": "Otto Berg"})
		self.assertEqual(len(contacts), 2)

		# However a deal is made, its caller stays. A client who is gone leaves no contacts to the next one.
		noah = {"doctype": "CRM Deal", "first_name": "Noah", "mobile_no": "+1 312 555 0131"}
		noah = call(ann, "frappe.client.insert", doc=OPEN | noah)
		self.assertEqual(self.people_of(ann, noah["name"]), ["Noah", "Noah", "+1 312 555 0131"])
		call(ann, "frappe.client.delete", doctype="CRM Deal", name=noah["name"])
		call(ann, "frappe.client.delete", doctype="CRM Organization", name="Noah")
		contact = call(ann, "frappe.client.get", doctype="Contact", name="Noah")
		self.assertFalse(contact["company_name"])

	def question(self, browser, **who):
		return call(browser, "equip_core.clients.question", doc=OPEN | who)

	def convert(self, browser, chosen=None, **who):
		lead = {"doctype": "CRM Lead", "lead_owner": "ann@example.com"} | who
		lead = call(browser, "frappe.client.insert", doc=lead)["name"]
		deal = {"status": OPEN["status"]}
		return self.people_of(browser, call(browser, CONVERT, lead=lead, deal=deal, **(chosen or {})))

	def caller(self, browser, deal):
		deal = call(browser, "frappe.client.get", doctype="CRM Deal", name=deal)
		[caller] = deal["contacts"]
		return call(browser, "frappe.client.get", doctype="Contact", name=caller["contact"])

	def test_2_a_failure_or_a_kill_changes_nothing(self):
		settings, kept = company.settings_of(CARE), inside("records", CARE, __name__)
		self.assertGreater(len(kept["deals"]), 5)
		self.assertEqual(kept["ann"], ["Sales User"])
		inside("make_own_form", CARE, __name__)
		self.refused("Rename them first: DocType Employee", "add-tool", CARE, "erp")
		inside("give_up_own_form", CARE, __name__)
		process = finish(self.runs("add_in_vain", CARE, "erp"))
		self.assertIn("in vain", process.output)
		self.assertEqual(company.settings_of(CARE), settings)
		self.assertFalse([*Path().glob("*_new/"), *Path(CARE).glob("open.json")])

		process = start("add-tool", CARE, "erp")
		test_company.wait_for(f"{CARE}/open.json", process)
		self.go_on_after(process, settings, kill=True)

		process = self.runs("add_at_once", CARE, "erp")
		test_company.wait_for(f"{CARE}_new/site_config.json", process)
		copy = company.settings_of(f"{CARE}_new")["db_name"]
		ledger = "select 1 from information_schema.tables where table_name = 'tabGL Entry'"
		while not test_company.sql(f"{ledger} and table_schema = '{copy}'", folder=CARE, root=True):
			self.assertIsNone(process.poll())
			time.sleep(0.5)
		self.go_on_after(process, settings, kill=True)

		self.go_on_after(finish(self.runs("add_and_die", CARE, "erp")), settings)
		self.assertEqual(inside("records", CARE, __name__), kept)
		self.shows(CARE, 200)

	def go_on_after(self, process, settings, kill=False):
		if kill:
			test_company.kill(process)
		self.assertEqual(process.returncode, -signal.SIGKILL)
		self.assertEqual(company.settings_of(CARE)["maintenance_mode"], 1)
		self.works("backup-company", CARE)  # as every night
		self.assertEqual(company.settings_of(CARE), settings)

	def test_3_the_erp_is_added(self):
		kept, ann = inside("records", CARE, __name__), web(CARE, "ann")
		for file in ("release", "release_page", "release_upload"):
			self.addCleanup(Path(file).touch)  # or the only worker goes on waiting
		inside("start_a_long_job", CARE, __name__)
		with ThreadPoolExecutor() as people:
			page, upload = [
				people.submit(call, ann, f"{__name__}.save_slowly", until=file)
				for file in ("release_page", "release_upload")
			]
			while not (
				os.path.exists("waiting") and os.path.exists("asked") and os.path.getsize("asked") == 2
			):
				time.sleep(0.5)
			snapshots = company.snapshots(CARE)
			process = start("add-tool", CARE, "erp")
			self.shows(CARE, 503)
			time.sleep(65)
			self.assertEqual(company.snapshots(CARE), snapshots, "it didn't wait for the job")
			Path("release").touch()
			time.sleep(20)
			self.assertEqual(company.snapshots(CARE), snapshots, "it didn't wait for the page")
			Path("release_page").touch()
			page.result()
			while company.snapshots(CARE) == snapshots:
				time.sleep(0.5)
			Path("release_upload").touch()
			self.assertRaises(requests.HTTPError, upload.result)
		self.assertEqual(finish(process).returncode, 0, process.output[-2000:])
		self.assertIn("was left out", process.output)  # the deal of "New Customer"
		self.shows(CARE, 200)
		self.assertFalse([*Path().glob("*_new/")])

		now = inside("look", CARE, __name__)
		self.assertEqual(now["apps"], ["frappe", "crm", "erpnext", "equip_core"])
		self.assertEqual(now["left out"], ["CRM Deal"])
		self.assertEqual(now["noted"], ["crm", "equip_core", "erpnext", "frappe"])
		self.assertEqual(now["books"], [NAME, "USD", "United States - Chart of Accounts"])
		self.assertEqual(
			[now["invented taxes"], now["immutable ledger"], now["jobs from the future"]], [0, 1, 0]
		)
		self.assertFalse(
			now["open to AI programs"] or now["the engine's tour"] or now["the CRM's first questions"]
		)
		self.assertIsNone(now["emails held back"])
		self.assertEqual(now["servers that may sign people in"], ["https://nobody.invalid/site/callback"])
		self.assertEqual(inside("records", CARE, __name__), kept)
		notes = ["Saved after release_page", "Saved by a long job", "Saved by the job after it"]
		self.assertEqual(sorted(inside("notes", CARE, __name__)), notes)
		before = company.settings_of(CARE)
		self.assertIn("has the ERP already", self.works("add-tool", CARE, "erp"))
		self.assertEqual(company.settings_of(CARE), before)

	def customers(self, *names):
		return [found for found in inside("customers", CARE, __name__) if not names or found[0] in names]

	def test_4_a_won_deal_makes_its_customer(self):
		one, other = ["John Smith", "Individual"], ["Oak Street Clinic", "Company"]
		self.assertEqual(self.customers(), [[*one, ["+1 312 555 0101"], 1], [*other, ["+1 312 555 0104"], 1]])
		ann, cleo, bob = (web(CARE, name) for name in ("ann", "cleo", "bob"))
		self.assertEqual([ann.start_page, cleo.start_page, bob.start_page], ["crm", "crm", "desk"])
		self.assertEqual([app["title"] for app in call(ann, "frappe.apps.get_apps")], ["CRM", "ERP"])
		self.win(ann, "0101")  # his second deal
		self.win(cleo, "0105")
		self.make_deal(ann, "0103", first_name="Ada", last_name="Lane")
		quote = inside("send_quotes", CARE, __name__)["0103"]
		customer, name = inside("order_before_the_deal_is_won", CARE, __name__)
		self.assertEqual([customer, name], ["Ada Lane"] * 2)
		self.assertEqual(call(ann, f"{LINK}.check_customer_for_quotation", quotation=quote), customer)
		self.win(ann, "0103")
		self.assertEqual(
			self.customers(),
			[
				["Ada Lane", "Individual", ["+1 312 555 0103"], 1],
				[*one, ["+1 312 555 0101"], 2],
				[*other, ["+1 312 555 0104", "+1 312 555 0105"], 2],
			],
		)
		self.assertTrue(call(ann, f"{LINK}.can_create_quotations"))
		deal = self.deal(ann, "0105")["name"]
		self.assertIn("party_name=Oak+Street+Clinic", call(ann, f"{LINK}.get_quotation_url", crm_deal=deal))
		# Of this deal nothing is known.
		nameless = {"doctype": "CRM Deal", "name": call(ann, CREATE_DEAL, doc=OPEN)}
		call(ann, "frappe.client.set_value", **nameless, fieldname="status", value="Won")
		name = nameless["name"]
		self.assertEqual(self.customers(name), [[name, "Individual", [], 1]])

	def test_5_names_are_corrected(self):
		ann, cleo = web(CARE, "ann"), web(CARE, "cleo")
		inside("rename_customer", CARE, __name__)
		call(
			ann,
			"frappe.client.set_value",
			**self.deal(ann, "0104"),
			fieldname="next_step",
			value="Call again",
		)
		self.make_deal(ann, "0109", first_name="Nurse 0109", organization_name="Oak Street Clinic")
		inside("send_quotes", CARE, __name__)
		order = inside("order_before_the_deal_is_won", CARE, __name__)
		self.assertEqual(order, ["Oak Street Clinic LLC"] * 2)
		self.win(ann, "0109")
		[[_name, _kind, phones, deals]] = self.customers("Oak Street Clinic LLC")
		self.assertEqual([len(phones), deals], [3, 3])

		# Won for the wrong firm, set back, corrected, won again. The bookkeeper can delete the wrong customer.
		self.make_deal(ann, "0110", first_name="Kim", organization_name="Blue Ox Tools")
		self.make_deal(ann, "0111", first_name="Lee", organization_name="Kite Cargo")
		ira = {"doctype": "Contact", "first_name": "Ira"}
		ira = call(ann, "frappe.client.insert", doc=ira)["name"]
		again = [self.make_deal(ann, "0110", first_name="Kim", organization="Blue Ox Tools")]
		again += [self.make_deal(ann, "0111", first_name="Lee", organization="Blue Ox Tools")]
		self.assertEqual([names[:2] for names in again], [["Blue Ox Tools", "Kim"], ["Blue Ox Tools", "Lee"]])
		chosen = call(ann, CREATE_DEAL, doc=OPEN | {"contact": ira, "organization": "Blue Ox Tools"})
		wrong = {"doctype": "CRM Deal", "filters": {"organization": "Blue Ox Tools"}, "order_by": "creation"}
		wrong = [deal["name"] for deal in call(ann, "frappe.client.get_list", **wrong)]
		self.assertEqual([len(wrong), wrong[-1]], [4, chosen])
		for deal in wrong:
			deal = {"doctype": "CRM Deal", "name": deal}
			call(ann, "frappe.client.set_value", **deal, fieldname="status", value="Won")
		# The bookkeeper knows someone at the wrong firm, and he stands in the deal as well.
		ned = {"doctype": "Contact", "first_name": "Ned", "company_name": "Blue Ox Tools"}
		ned |= {"phone_nos": [{"phone": "+1 312 555 0134", "is_primary_mobile_no": 1}]}
		ned |= {"links": [{"link_doctype": "Customer", "link_name": "Blue Ox Tools"}]}
		bob = web(CARE, "bob")
		ned = call(bob, "frappe.client.insert", doc=ned)["name"]
		call(ann, "crm.fcrm.doctype.crm_deal.crm_deal.add_contact", deal=wrong[0], contact=ned)
		deal = {"doctype": "CRM Deal", "name": wrong[0]}
		empty = {"fieldname": "organization", "value": ""}
		self.asked("needs a client", call, ann, "frappe.client.set_value", **deal, **empty)
		page = call(bob, "frappe.client.get", doctype="Contact", name="Lee")
		for name in wrong:
			for field, value in (("status", "Qualification"), ("organization", "Kite Cargo")):
				change = {"doctype": "CRM Deal", "name": name, "fieldname": field, "value": value}
				call(ann, "frappe.client.set_value", **change)
		# A quote goes to the right one now, and Kim is nobody's contact at the wrong one.
		url = call(ann, f"{LINK}.get_quotation_url", crm_deal=deal["name"])
		self.assertIn("quotation_to=CRM+Deal", url)
		self.assertEqual(
			self.customers("Blue Ox Tools"), [["Blue Ox Tools", "Company", ["+1 312 555 0134"], 0]]
		)
		firms = {"doctype": "Contact", "fields": ["first_name", "company_name"], "order_by": "first_name"}
		firms["filters"] = {"first_name": ("in", ["Ira", "Kim", "Lee", "Ned"])}
		firms = [list(row.values()) for row in call(ann, "frappe.client.get_list", **firms)]
		right = [[name, "Kite Cargo"] for name in ("Ira", "Kim", "Lee")]
		self.assertEqual(firms, [*right, ["Ned", "Blue Ox Tools"]])
		# He had Lee's page open meanwhile, with the wrong tie.
		self.asked("has been modified", call, bob, "frappe.client.save", doc=page)
		# Ann enters a firm by hand. That stays.
		hand = {"doctype": "Contact", "name": ira, "fieldname": "company_name", "value": "Blue Ox Tools"}
		call(ann, "frappe.client.set_value", **hand)
		more = {"doctype": "CRM Deal", "name": call(ann, CREATE_DEAL, doc=OPEN | {"contact": ira})}
		call(ann, "frappe.client.set_value", **more, fieldname="organization", value="Kite Cargo")
		self.assertEqual(self.caller(ann, more["name"])["company_name"], "Blue Ox Tools")
		call(ann, "frappe.client.set_value", **deal, fieldname="status", value="Won")
		found = self.customers("Blue Ox Tools", "Kite Cargo")
		self.assertEqual([[row[0], row[3]] for row in found], [["Blue Ox Tools", 0], ["Kite Cargo", 1]])

		# Won too early. The customer goes, the deal and its caller stay.
		self.make_deal(ann, "0119", first_name="Uma", organization_name="Early Bird")
		early = self.deal(ann, "0119")
		page = call(bob, "frappe.client.get", doctype="Contact", name="Uma")
		self.win(ann, "0119")
		self.asked("has been modified", call, bob, "frappe.client.save", doc=page)
		call(ann, "frappe.client.set_value", **early, fieldname="status", value="Qualification")
		inside("delete_customers", CARE, __name__)
		self.assertFalse(self.customers("Blue Ox Tools", "Early Bird"))
		self.assertEqual(self.caller(ann, early["name"])["mobile_no"], "+1 312 555 0119")

		# A copy of a quote goes to whom it says, and two organizations that become one keep the customer.
		self.assertEqual(*inside("order_from_a_copy", CARE, __name__))
		names = {"old_name": "Kite Cargo", "new_name": "Early Bird", "merge": True}
		call(ann, "frappe.client.rename_doc", doctype="CRM Organization", **names)
		self.win(ann, "0119")
		self.assertEqual(
			[[row[0], row[3]] for row in self.customers("Kite Cargo", "Early Bird")], [["Kite Cargo", 2]]
		)
		names = {"old_name": "Early Bird", "new_name": "Kite Cargo"}
		call(ann, "frappe.client.rename_doc", doctype="CRM Organization", **names)

		# The bookkeeper has entered a firm and a person meanwhile. Only the firm is found by its name.
		inside("enter_customers", CARE, __name__)
		self.make_deal(ann, "0116", first_name="Max", organization_name="Delta Freight")
		self.make_deal(ann, "0117", first_name="Ida", last_name="Bloom")
		for phone in ("0116", "0117"):
			self.win(ann, phone)
		self.assertEqual(
			[[name, deals] for name, _kind, _phones, deals in self.customers("Delta Freight", "Ida Bloom")],
			[["Delta Freight", 1], ["Ida Bloom", 0], ["Ida Bloom", 1]],
		)

		# The CRM finds the contacts of a client by the client's name.
		inside("rename_client", CARE, __name__)
		contacts = call(
			ann, "frappe.client.get_list", doctype="Contact", filters={"company_name": "Kite Freight"}
		)
		self.assertEqual(len(contacts), 3)

		# A firm that is called like a person, and a second person of that name. Bills don't carry the number.
		pat, taken = {"first_name": "Pat", "last_name": "Murphy"}, "is in your files already"
		firm = {"first_name": "Quinn", "organization_name": "Pat Murphy"}
		self.make_deal(ann, "0112", **pat)
		self.asked(taken, self.make_deal, ann, "0113", **firm)
		self.make_deal(ann, "0113", **firm, somebody_else=1)
		self.make_deal(ann, "0118", **pat, somebody_else=1)
		for phone in ("0112", "0113", "0118"):
			self.win(ann, phone)
		self.assertEqual(
			self.customers("Pat Murphy"),
			[
				["Pat Murphy", "Individual", ["+1 312 555 0112"], 1],
				["Pat Murphy", "Company", ["+1 312 555 0113"], 1],
				["Pat Murphy", "Individual", ["+1 312 555 0118"], 1],
			],
		)

		# The engine gives the number of a deleted deal to the next one.
		self.make_deal(ann, "0114", first_name="Alan", last_name="Reed")
		self.win(ann, "0114")
		gone = self.deal(ann, "0114")
		call(cleo, "frappe.client.delete", **gone)
		self.make_deal(ann, "0115", first_name="Beth", last_name="Cole")
		self.assertEqual(self.deal(ann, "0115"), gone)
		self.win(ann, "0115")
		self.assertEqual(
			[[name, deals] for name, _kind, _phones, deals in self.customers("Alan Reed", "Beth Cole")],
			[["Alan Reed", 0], ["Beth Cole", 1]],
		)

	def test_6_two_at_once(self):
		"""Someone wins the deal while someone else makes the order from its quote."""
		ann, cleo = web(CARE, "ann"), web(CARE, "cleo")
		self.make_deal(ann, "0107", first_name="Rosa", last_name="Diaz")
		quote = inside("send_quotes", CARE, __name__)["0107"]
		held = test_company.database(CARE)
		held.sql("select name from `tabCRM Deal` where mobile_no like '%0107' for update")
		with ThreadPoolExecutor() as people:
			people.submit(self.win, ann, "0107")
			people.submit(call, cleo, f"{LINK}.check_customer_for_quotation", quotation=quote)
			time.sleep(5)  # until both of them wait
			held.commit()
			self.make_deal(ann, "0135", first_name="Finn", organization_name="Twin Docks")
			self.make_deal(cleo, "0136", first_name="Gail", organization="Twin Docks")
			held.sql("select name from `tabCRM Organization` where name = 'Twin Docks' for update")
			wins = [people.submit(self.win, *one) for one in ((ann, "0135"), (cleo, "0136"))]
			time.sleep(5)
			held.commit()
			for win in wins:
				win.result()
		held.close()
		self.assertEqual(self.customers("Rosa Diaz"), [["Rosa Diaz", "Individual", ["+1 312 555 0107"], 1]])
		phones = ["+1 312 555 0135", "+1 312 555 0136"]
		self.assertEqual(self.customers("Twin Docks"), [["Twin Docks", "Company", phones, 2]])

	def test_7_the_crm_cannot_change_items(self):
		for name in ("ann", "cleo"):
			person, item = web(CARE, name), f"{WEB}/api/resource/Item/Visit"
			product = {"doctype": "CRM Product", "name": "Visit"}
			share = {"user": f"{name}@example.com", "read": 1, "write": 1}
			answers = [
				person.post(f"{WEB}/api/method/frappe.share.add", json=product | share),
				person.put(item, json={"disabled": 1}),
				person.delete(item),
				person.put(
					f"{WEB}/api/resource/ERPNext CRM Settings/ERPNext CRM Settings", json={"sync_products": 1}
				),
			]
			self.assertEqual([answer.status_code for answer in answers], [403] * 4)
			self.assertEqual(person.get(item).status_code, 200)
			for old, new in (("Visit", "Call"), ("Call", "Visit")):
				call(person, "frappe.client.rename_doc", doctype="CRM Product", old_name=old, new_name=new)
				self.assertEqual(person.get(item).status_code, 200)
		self.assertEqual(inside("items", CARE, __name__), [["Visit", 0]])

	def test_8_the_crm_is_added_to_the_erp(self):
		self.works("create-company", STORE, "--name", "Smith Storage LLC", *WHERE, "--tool", "erp")
		self.assertEqual(inside("look", STORE, __name__)["apps"], ["frappe", "erpnext", "equip_core"])
		inside("hire", STORE, __name__)
		self.assertEqual(web(STORE, "ann").start_page, "desk")
		inside("keep_books", STORE, __name__)
		kept = inside("books", STORE, __name__)
		self.assertEqual([len(kept["ledger"]), kept["taxes"]], [2, ["Austin"]])
		process = finish(self.runs("add_at_once", STORE, "crm"))
		self.assertEqual(process.returncode, 0, process.output[-2000:])
		self.assertEqual(inside("look", STORE, __name__)["apps"], ["frappe", "crm", "erpnext", "equip_core"])
		self.assertEqual(inside("books", STORE, __name__), kept)
		firms = [["Blue Ox Tools", "Blue Ox Tools", 0], ["Jane Roe", "Jane Roe", 1]]
		people = [["Berg", "Berg Bookkeeping"], ["Jane", "Jane Roe"], ["Lena", "Blue Ox Tools"]]
		now = inside("firms", STORE, __name__)
		self.assertEqual(sorted(now["organizations"]), firms)
		self.assertEqual([now["people"], now["company for quotes"]], [people, "Smith & Sons Storage LLC"])

		# Two old customers call: the private one, and somebody new from the firm.
		self.shows(STORE, 200)
		ann = web(STORE, "ann")
		self.assertEqual(ann.start_page, "crm")
		jane = {"first_name": "Jane", "last_name": "Roe", "mobile_no": "+1 312 555 0203"}
		self.asked("Jane Roe is in your files already", call, ann, CREATE_DEAL, doc=OPEN | jane)
		jane["organization"] = "Jane Roe"
		for deal in (jane, {"first_name": "Omar", "organization_name": "Blue Ox Tools"}):
			call(ann, CREATE_DEAL, doc=OPEN | deal | {"status": "Won"})
		self.assertEqual(
			[[name, deals] for name, _kind, _phones, deals in inside("customers", STORE, __name__)],
			[["Blue Ox Tools", 1], ["Jane Roe", 1]],
		)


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
		ours = ["equip_core.brand.apply", "equip_core.clients.prepare"]
		self.assertEqual(frappe.get_hooks("after_migrate")[-2:], ours)
		places = {
			("Website Settings", "app_name"): brand.NAME,
			("Website Settings", "app_logo"): brand.LOGO,
			("Website Settings", "favicon"): brand.LOGO,
			("Website Settings", "splash_image"): brand.LOGO,
			("Website Settings", "title_prefix"): brand.NAME,
			("Website Settings", "footer_powered"): brand.NAME,
			("System Settings", "app_name"): brand.NAME,
			("System Settings", "disable_standard_email_footer"): 1,
			("Navbar Settings", "app_logo"): brand.LOGO,
			("FCRM Settings", "brand_name"): brand.NAME,
			("FCRM Settings", "brand_logo"): brand.LOGO,
			("FCRM Settings", "favicon"): brand.LOGO,
		}
		for place, ours in places.items():
			frappe.db.set_single_value(*place, 0 if ours == 1 else "ERPNext")
		for link in self.links():
			link.db_set("hidden", 0)
		# A company that was made by hand has no language yet, and still must migrate.
		frappe.db.set_single_value("System Settings", "language", None)
		brand.apply()
		for place, ours in places.items():
			self.assertEqual(frappe.db.get_single_value(*place), ours, place)
		seen = {link.get("item_label") or link.get("label") for link in self.links() if not link.hidden}
		self.assertEqual(seen & {"About", "Settings"}, {"About", "Settings"})
		self.assertFalse(seen & {"Documentation", "User Forum", "Login to Frappe Cloud", "Frappe Support"})

	def test_a_migration_renews_the_question(self):
		script = "CRM Form Script", "Same name", "script"
		ours = Path(clients.__file__).with_suffix(".js").read_text()
		self.assertIn("Is it the same person?", ours)
		frappe.db.set_value(*script, "old")
		clients.prepare()
		self.assertEqual(frappe.db.get_value(*script), ours)

	def test_strangers_make_no_deals(self):
		form = {"doctype": "Web Form", "title": "Order", "route": "order", "doc_type": "CRM Deal"}
		field = {"fieldname": "first_name", "fieldtype": "Data", "label": "Your name"}
		form = frappe.get_doc(form | {"web_form_fields": [field]})
		self.assertRaisesRegex(frappe.ValidationError, "makes leads", form.insert)

	def links(self):
		return (
			frappe.get_doc("Navbar Settings").help_dropdown + frappe.get_doc("FCRM Settings").dropdown_items
		)

	def test_our_name_in_an_email(self):
		page = BeautifulSoup(get_formatted_html("Hello", "Good morning", with_container=True), "html.parser")
		self.assertTrue(page.img["src"].endswith(brand.LOGO))
		self.assertNotRegex(str(page), MAKERS)

	def test_browsers_stay_here(self):
		for path in ("/login", "/crm", "/desk", "/no-such-page", "/api/method/ping"):
			rule = self.visit(path).headers["Content-Security-Policy"]
			self.assertIn("default-src 'self'", rule)
			self.assertIn("frame-ancestors 'self'", rule)
			outside = {urlparse(word).hostname for word in rule.split() if "://" in word}
			self.assertEqual(outside, {frappe.local.site})

	def test_a_form_may_be_shown_on_the_customers_website(self):
		"""Both kinds: the CRM's and the engine's."""
		form = {"doctype": "Web Form", "module": "FCRM", "published": 1, "crm_published": 1}
		# Its author tries to open more than that.
		form |= {"allowed_embedding_domains": "https://clinic.example.com ; script-src * ; img-src *"}
		field = {"fieldname": "first_name", "fieldtype": "Data", "label": "Your name", "reqd": 1}
		forms = [
			frappe.get_doc(
				form | {"doc_type": kind, "title": route, "route": route, "web_form_fields": [field]}
			).insert()
			for kind, route in (("CRM Lead", "ask-for-care"), ("Contact", "write-to-us"))
		]
		frappe.db.commit()
		try:
			answers = [self.visit("/crm-form/ask-for-care"), self.visit("/write-to-us/new")]
		finally:
			for form in forms:
				form.delete()
			frappe.db.commit()
		for answer in answers:
			self.assertEqual(answer.status_code, 200)
			rule = answer.headers["Content-Security-Policy"]
			self.assertIn("default-src 'self'", rule)
			self.assertIn("frame-ancestors 'self' https://clinic.example.com", rule)
			self.assertEqual(rule.count(";"), 4, rule)
