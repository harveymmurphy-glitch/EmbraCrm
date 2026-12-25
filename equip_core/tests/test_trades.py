"""The two packs of data. First each file is held against the engine, then a home care agency works with its own.
The steps of TestAgency are one story and run in order. They take about four minutes."""

import json
import re

import frappe
import requests
from frappe.gettext.translate import get_catalog
from frappe.tests import IntegrationTestCase, UnitTestCase

from equip_core import commands, trade
from equip_core.tests import test_tools
from equip_core.tests.test_company import PASSWORD, WEB, finish, inside
from equip_core.tests.test_tools import CREATE_DEAL, WHERE, call, web

AGENCY = "agency.test.localhost"
OWNER = {"deal_owner": "ann@example.com"}
STAGES = ["New inquiry", "Called back", "Home visit booked", "Care plan offered", "Care started", "Not a fit"]
SALES_WORDS = re.compile(r"\b(deals?|leads?|organi[sz]ations?)\b", re.I)
LEAD = "crm.fcrm.doctype.crm_lead.crm_lead"


# What runs inside a company, see inside()


def look():
	people = {"link_doctype": "Customer", "parenttype": "Contact"}
	return {
		"clients": frappe.get_all("CRM Organization", pluck="name", order_by="name"),
		"requests": frappe.get_all(
			"CRM Deal", fields=["organization", "mobile_no"], order_by="creation", as_list=True
		),
		"callers": frappe.get_all(
			"Contact",
			{"mobile_no": ("is", "set")},
			["full_name", "company_name"],
			order_by="creation",
			as_list=True,
		),
		"emails": frappe.db.count("Email Queue"),
		"menu of the ERP": frappe._("Organization"),
		"stages": frappe.get_all("CRM Deal Status", pluck="name", order_by="position"),
		"customers": "erpnext" in frappe.get_installed_apps()
		and [
			[
				row.customer_name,
				row.customer_type,
				frappe.db.count("CRM Deal", {"erpnext_customer": row.name}),
			]
			for row in frappe.get_all(
				"Customer", ["name", "customer_name", "customer_type"], order_by="customer_name"
			)
		],
		"linked": "erpnext" in frappe.get_installed_apps() and frappe.db.count("Dynamic Link", people),
	}


def set_up_email():
	"""Without an account the engine would send nothing anyway."""
	account = {"doctype": "Email Account", "email_id": "office@example.com", "email_account_name": "Office"}
	account |= {"enable_outgoing": 1, "default_outgoing": 1, "smtp_server": "smtp.invalid", "password": "x"}
	account = frappe.get_doc(account)
	account.flags.ignore_validate = True
	account.insert()


class TestPacks(IntegrationTestCase):
	"""In the company of the development system that has both tools and no trade."""

	def test_every_name_in_a_pack_exists(self):
		texts = {message.id for message in get_catalog("crm")}
		for name in commands.TRADES:
			with self.subTest(name):
				pack = trade.read(name)
				records = pack["records"]
				self.assertLessEqual(set(pack["texts"]), texts)
				own = {(row["dt"], row["fieldname"]) for row in records["Custom Field"]}
				for doctype, field in self.fields_named_in(records):
					known = frappe.get_meta(doctype).has_field(field) or field in ("_assign", "modified")
					self.assertTrue(known or (doctype, field) in own, f"{doctype} has no {field}")
				for row in records["Property Setter"]:
					self.assertTrue(frappe.get_meta(row["doc_type"]).has_field(row["field_name"]), row)
				kinds = [row["type"] for row in records["CRM Deal Status"]]
				self.assertLessEqual({"Open", "Ongoing", "Won", "Lost"}, set(kinds))
				sources = {row["source_name"] for row in records["CRM Lead Source"]} | set(
					pack["examples"]["sources"]
				)
				stages = {row["deal_status"] for row in records["CRM Deal Status"]}
				for example in pack["examples"]["calls"]:
					self.assertIn(example["source"], sources)
					self.assertIn(example["status"], stages)

	def fields_named_in(self, records):
		for form in records["CRM Fields Layout"]:
			doctype = form["name"].rsplit("-", 1)[0]
			for section in form["layout"]:
				for column in section.get("columns", []):
					yield from ((doctype, field) for field in column["fields"])
		for view in records["CRM View Settings"]:
			named = [column["key"] for column in view.get("columns", [])] + view.get("kanban_fields", [])
			named += [view[key] for key in ("title_field", "column_field", "group_by_field") if key in view]
			yield from ((view["dt"], field) for field in named)
		for row in records["CRM Global Settings"]:
			if row["dt"] != "Data Import":
				yield from ((row["dt"], field) for field in row["json"])


class TestAgency(UnitTestCase):
	works = test_tools.TestTools.works
	refused = test_tools.TestTools.refused
	runs = test_tools.TestTools.runs

	def take_call(self, **words):
		return call(self.ann, CREATE_DEAL, doc=OWNER | {"status": "New inquiry"} | words)

	def look(self):
		return inside("look", AGENCY, __name__)

	def setUp(self):
		if not self._testMethodName.startswith("test_1"):
			self.ann = web(AGENCY, "ann")

	def test_1_a_new_agency(self):
		inside("erase", frappe.local.site, test_tools.test_company.__name__)
		name = ("--name", "Sunrise Home Care LLC", *WHERE)
		for more, reason in (
			(("--tool", "crm", "--trade", "bakery"), "'bakery' is not one of"),
			(("--tool", "erp", "--trade", "home-care"), "A trade shapes a new CRM"),
			(("--tool", "crm", "--examples"), "The examples belong to a trade"),
		):
			self.refused(reason, "create-company", AGENCY, *name, *more)
		self.refused("A trade shapes a new CRM", "add-tool", "test.localhost", "erp", "--trade", "home-care")
		self.works("create-company", AGENCY, *name, "--tool", "crm", "--trade", "home-care")
		inside("hire", AGENCY, test_tools.__name__)
		self.assertEqual(self.look()["stages"], STAGES)

	def test_2_first_day(self):
		views = {
			view["label"]: view for view in call(self.ann, "crm.api.views.get_views", doctype="CRM Deal")
		}
		[board] = [view for view in views.values() if view["is_default"]]
		self.assertEqual(
			[board["label"], board["type"], board["title_field"]], ["Board", "kanban", "organization"]
		)
		self.assertEqual([column["name"] for column in json.loads(board["kanban_columns"])], STAGES)
		form = "crm.fcrm.doctype.crm_fields_layout.crm_fields_layout.get_fields_layout"
		[tab] = call(self.ann, form, doctype="CRM Deal", type="Quick Entry")
		self.assertEqual(
			list(dict.fromkeys(section["label"] for section in tab["sections"] if section.get("label"))),
			["Who is calling?", "Who needs care?", "How did they find us?"],
		)
		labels = [
			field["label"]
			for section in tab["sections"]
			for column in section["columns"]
			for field in column["fields"]
		]
		self.assertFalse([label for label in labels if SALES_WORDS.search(label)])
		reasons = call(self.ann, "frappe.client.get_list", doctype="CRM Lost Reason", pluck="name")
		self.assertIn("No caregiver at that time", reasons)
		self.assertNotIn("Pricing", reasons)

	def test_3_a_call(self):
		name = self.take_call(first_name="Megan", mobile_no="+1 312 555 0101")
		[card] = [
			card
			for column in call(self.ann, "crm.api.doc.get_data", **self.board())["data"]
			for card in column["data"]
		]
		self.assertEqual(
			[card["name"], card["organization"], card["mobile_no"]], [name, "Megan", "+1 312 555 0101"]
		)
		lost = {"doctype": "CRM Deal", "name": name, "fieldname": "status", "value": "Not a fit"}
		with self.assertRaises(requests.HTTPError):  # a reason is missing
			call(self.ann, "frappe.client.set_value", **lost)
		history = call(self.ann, "crm.api.activities.get_activities", name=name)
		self.assertIn("created this care request", json.dumps(history))

	def board(self):
		view = {"view_type": "kanban", "group_by_field": "owner"}
		return {
			"doctype": "CRM Deal",
			"filters": {},
			"order_by": "creation asc",
			"view": view,
			"column_field": "status",
			"title_field": "organization",
			"kanban_fields": json.dumps(["mobile_no"]),
			"kanban_columns": json.dumps([{"name": stage} for stage in STAGES]),
		}

	def test_4_two_people_of_one_name(self):
		mary = {"organization_name": "Mary Shaw"}
		self.take_call(first_name="Tom", mobile_no="+1 312 555 0102", **mary)
		self.take_call(first_name="Tom", mobile_no="+1 312 555 0102", **mary)  # he calls again
		self.take_call(first_name="Dana", mobile_no="+1 312 555 0103", **mary)  # another family
		self.take_call(
			first_name="Mary", last_name="Shaw", mobile_no="+1 312 555 0104"
		)  # a third one, for herself
		self.take_call(
			first_name="Eve", mobile_no="+1 312 555 0105", organization="Mary Shaw"
		)  # chosen from the list
		now = self.look()
		self.assertEqual(
			now["requests"][1:],
			[
				["Mary Shaw", "+1 312 555 0102"],
				["Mary Shaw", "+1 312 555 0102"],
				["Mary Shaw-1", "+1 312 555 0103"],
				["Mary Shaw-2", "+1 312 555 0104"],
				["Mary Shaw", "+1 312 555 0105"],
			],
		)
		self.assertEqual(now["clients"], ["Mary Shaw", "Mary Shaw-1", "Mary Shaw-2", "Megan"])
		self.assertEqual(
			now["callers"],
			[
				["Megan", "Megan"],
				["Tom", "Mary Shaw"],
				["Dana", "Mary Shaw-1"],
				["Mary Shaw", "Mary Shaw-2"],
				["Eve", "Mary Shaw"],
			],
		)

	def test_5_an_inquiry_from_the_website(self):
		for person, chosen in (("Mary", {}), ("Iris", {"existing_organization": "Megan"})):
			lead = {
				"doctype": "CRM Lead",
				"first_name": person,
				"last_name": "Shaw",
				"lead_owner": "ann@example.com",
			}
			lead = call(
				self.ann,
				"frappe.client.insert",
				doc=lead | {"mobile_no": f"+1 312 555 01{len(person)}{len(chosen)}"},
			)
			call(
				self.ann,
				f"{LEAD}.convert_to_deal",
				lead=lead["name"],
				deal={"status": "New inquiry"},
				**chosen,
			)
		self.assertEqual([row[0] for row in self.look()["requests"][-2:]], ["Mary Shaw-3", "Megan"])

	def test_6_names_not_numbers(self):
		found = call(self.ann, "crm.api.command_palette.search", query="Mary Shaw")["matches"]
		self.assertTrue(found)
		self.assertFalse([row for row in found if "CRM-DEAL" in row["title"]])

	def test_7_no_client_in_an_email(self):
		inside("set_up_email", AGENCY, __name__)
		name = self.take_call(first_name="Paul", mobile_no="+1 312 555 0106")
		assign = {"doctype": "CRM Deal", "name": name, "assign_to": ["cleo@example.com"]}
		call(self.ann, "frappe.desk.form.assign_to.add", **assign)
		self.assertEqual(self.look()["emails"], 0)

	def test_8_its_words(self):
		page = self.ann.get(f"{WEB}/crm").text
		for text, ours in (
			("Deals", "Care requests"),
			("Organizations", "Clients"),
			("Won deals", "Care started"),
		):
			self.assertIn(f"{json.dumps(text)}: {json.dumps(ours)}", page)
		self.assertEqual(self.look()["menu of the ERP"], "Client")

	def test_9_the_erp_comes(self):
		before = self.look()
		process = finish(self.runs("add_at_once", AGENCY, "erp"))
		self.assertEqual(process.returncode, 0, process.output[-2000:])
		now = self.look()
		self.assertEqual(now["menu of the ERP"], "Organization")
		for kept in ("clients", "requests", "callers", "stages"):
			self.assertEqual(now[kept], before[kept])
		ann = web(AGENCY, "ann")
		for request in call(
			ann, "frappe.client.get_list", doctype="CRM Deal", pluck="name", limit_page_length=20
		):
			call(
				ann,
				"frappe.client.set_value",
				doctype="CRM Deal",
				name=request,
				fieldname="status",
				value="Care started",
			)
		found = self.look()["customers"]
		self.assertEqual(
			found,
			[
				["Mary Shaw", "Individual", 3],
				["Mary Shaw-1", "Individual", 1],
				["Mary Shaw-2", "Individual", 1],
				["Mary Shaw-3", "Individual", 1],
				["Megan", "Individual", 2],
				["Paul", "Individual", 1],
			],
		)
		self.assertEqual(PASSWORD, test_tools.PASSWORD)
