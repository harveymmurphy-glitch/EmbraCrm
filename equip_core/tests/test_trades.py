"""The two packs of data. First each file is held against the engine, then a home care agency works with its own.
The steps of TestAgency are one story and run in order. They take about four minutes."""

import json
import re
from pathlib import Path

import frappe
import requests
from frappe.gettext.translate import get_catalog
from frappe.tests import IntegrationTestCase, UnitTestCase

from equip_core import commands, trade
from equip_core.clients import DEAL
from equip_core.tests import test_tools
from equip_core.tests.test_company import WEB, finish, inside
from equip_core.tests.test_tools import CREATE_DEAL, WHERE, call, web

AGENCY, WAREHOUSE, HARBOR = (f"{name}.test.localhost" for name in ("agency", "warehouse", "harbor"))
INQUIRY = {"deal_owner": "ann@example.com", "status": "New inquiry"}
STAGES = ["New inquiry", "Called back", "Home visit booked", "Care plan offered", "Care started", "Not a fit"]
SALES_WORDS = re.compile(r"\b(deals?|leads?|organi[sz]ations?)\b", re.I)
LEAD = "crm.fcrm.doctype.crm_lead.crm_lead"


# What runs inside a company, see inside()


def look():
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
		"firms": frappe.get_all("CRM Organization", {"is_person": 0}, pluck="name"),
		"emails": frappe.db.count("Email Queue"),
		"notices by email": dict(
			frappe.get_all("Notification Settings", ["name", "enable_email_notifications"], as_list=True)
		),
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
				"Customer", ["name", "customer_name", "customer_type"], order_by="customer_name, creation"
			)
		],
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
		# The engine's list of texts lacks some.
		pages = Path(frappe.get_app_path("crm")).parent.joinpath("frontend", "src").rglob("*.vue")
		pages = "".join(page.read_text() for page in pages)
		for name in commands.TRADES:
			with self.subTest(name):
				pack = trade.read(name)
				records = pack["records"]
				composed = {f"New {doctype.removeprefix('CRM ')}" for doctype in records}
				unknown = set(pack["texts"]) - texts - composed
				self.assertEqual({text for text in unknown if f"'{text}'" not in pages}, set())
				own = {(row["dt"], row["fieldname"]) for row in records["Custom Field"] if "dt" in row}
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
	asked = test_tools.TestTools.asked
	people_of = test_tools.TestTools.people_of

	def take_call(self, **words):
		"""Returns whom the new request is about, who called and the number."""
		return self.people_of(self.ann, call(self.ann, CREATE_DEAL, doc=INQUIRY | words))

	def convert(self, chosen=None, **words):
		lead = {"doctype": "CRM Lead", "lead_owner": "ann@example.com"} | words
		lead = call(self.ann, "frappe.client.insert", doc=lead)["name"]
		more = {"deal": {"status": "New inquiry"}} | (chosen or {})
		return self.people_of(self.ann, call(self.ann, f"{LEAD}.convert_to_deal", lead=lead, **more))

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
		self.refused("has a CRM already", "add-tool", AGENCY, "crm", "--trade", "warehouse")
		inside("hire", AGENCY, test_tools.__name__)
		now = self.look()
		self.assertEqual(now["stages"], STAGES)
		# Those who were there before the pack, and those who came after it.
		self.assertLessEqual({"Administrator", "ann@example.com"}, set(now["notices by email"]))
		self.assertEqual(set(now["notices by email"].values()), {0})

	def test_2_first_day(self):
		views = {view["label"]: view for view in call(self.ann, "crm.api.views.get_views", doctype=DEAL)}
		[board] = [view for view in views.values() if view["is_default"]]
		self.assertEqual(
			[board["label"], board["type"], board["title_field"]], ["Board", "kanban", "organization"]
		)
		self.assertEqual([column["name"] for column in json.loads(board["kanban_columns"])], STAGES)
		form = "crm.fcrm.doctype.crm_fields_layout.crm_fields_layout.get_fields_layout"
		[tab] = call(self.ann, form, doctype=DEAL, type="Quick Entry")
		questions = [section["label"] for section in tab["sections"] if section.get("label")]
		asked = ["Who is calling?", "Who needs care?", "How did they find us?"]
		self.assertEqual(list(dict.fromkeys(questions)), asked)
		fields = [
			field
			for section in tab["sections"]
			for column in section["columns"]
			for field in column["fields"]
		]
		self.assertFalse([field["label"] for field in fields if SALES_WORDS.search(field["label"])])
		reasons = call(self.ann, "frappe.client.get_list", doctype="CRM Lost Reason")
		self.assertIn({"name": "No caregiver at that time"}, reasons)
		self.assertNotIn({"name": "Pricing"}, reasons)

	def test_3_a_call(self):
		megan = {"first_name": "Megan", "mobile_no": "+1 312 555 0101"}
		self.asked("Client's name is required", self.take_call, **megan)
		self.assertEqual(self.take_call(**megan, caller_is="The client")[:2], ["Megan"] * 2)
		[card] = [
			card
			for column in call(self.ann, "crm.api.doc.get_data", **self.board())["data"]
			for card in column["data"]
		]
		self.assertEqual([card["organization"], card["mobile_no"]], ["Megan", "+1 312 555 0101"])
		lost = {"doctype": DEAL, "name": card["name"], "fieldname": "status", "value": "Not a fit"}
		with self.assertRaises(requests.HTTPError):  # a reason is missing
			call(self.ann, "frappe.client.set_value", **lost)
		history = call(self.ann, "crm.api.activities.get_activities", name=card["name"])
		self.assertIn("created this care request", json.dumps(history))

	def board(self):
		view = {"view_type": "kanban", "group_by_field": "owner"}
		return {
			"doctype": DEAL,
			"filters": {},
			"order_by": "creation asc",
			"view": view,
			"column_field": "status",
			"title_field": "organization",
			"kanban_fields": json.dumps(["mobile_no"]),
			"kanban_columns": json.dumps([{"name": stage} for stage in STAGES]),
		}

	def test_4_who_is_who(self):
		mary, taken = "Mary Shaw", "is in your files already"
		tom = {"first_name": "Tom", "mobile_no": "+1 312 555 0102"}
		self.assertEqual(self.take_call(**tom, organization_name=mary)[:2], [mary, "Tom"])
		# He calls again after a year. Another family has a mother of the same name.
		self.asked(taken, self.take_call, **tom, organization_name=mary)
		self.assertEqual(self.take_call(**tom, organization=mary)[:2], [mary, "Tom"])
		dana, two = {"first_name": "Dana", "mobile_no": "+1 312 555 0103"}, "Mary Shaw (2)"
		self.asked(taken, self.take_call, **dana, organization_name=mary)
		self.assertEqual(self.take_call(**dana, organization_name=mary, somebody_else=1)[:2], [two, "Dana"])
		# One daughter, two parents. A case manager, two patients, one of them without a name so far.
		karen = {"first_name": "Karen", "last_name": "Doyle", "mobile_no": "+1 312 555 0104"}
		lisa = {"first_name": "Lisa", "mobile_no": "+1 312 555 0105", "caller_is": "Case manager"}
		for caller, client in ((karen, "Ruth Doyle"), (karen, "Paul Doyle"), (lisa, "Bill Hart")):
			self.assertEqual(self.take_call(**caller, organization_name=client)[0], client)
		self.asked("Client's name is required", self.take_call, **lisa)
		# The name was wrong.
		wrong = {"doctype": "CRM Organization", "old_name": "Ruth Doyle", "new_name": "Ruth Boyle"}
		call(self.ann, "frappe.client.rename_doc", **wrong)
		now = self.look()
		clients = [client for client, _phone in now["requests"][1:]]
		self.assertEqual(clients, [mary, mary, two, "Ruth Boyle", "Paul Doyle", "Bill Hart"])
		# Nobody belongs to a client for whom he called. His page opens the form for the next request without one.
		callers = ("Tom", "Dana", "Karen Doyle", "Lisa")
		self.assertEqual(now["callers"], [["Megan", "Megan"], *([name, None] for name in callers)])
		self.assertEqual(now["firms"], [])

	def test_5_an_inquiry_from_the_website(self):
		daughter = {"caller_is": "Daughter or son", "mobile_no": "+1 312 555 0106"}
		self.asked("Client's name is required", self.convert, first_name="Zoe", **daughter)
		iris = {"first_name": "Zoe", "organization": "Iris Long", **daughter}
		self.assertEqual(self.convert(**iris)[:2], ["Iris Long", "Zoe"])
		self.asked("is in your files already", self.convert, **iris)
		chosen = {"existing_organization": "Iris Long"}
		self.assertEqual(self.convert(chosen, **iris)[:2], ["Iris Long", "Zoe"])
		noah = {"first_name": "Noah", "mobile_no": "+1 312 555 0107", "caller_is": "The client"}
		self.assertEqual(self.convert(**noah)[:2], ["Noah"] * 2)

	def test_6_who_sends_us_clients(self):
		"""Whoever takes the call adds the new partner, and the manager sees it."""
		partner = {"doctype": "CRM Lead Source", "source_name": "Mercy Hospital"}
		call(self.ann, "frappe.client.insert", doc=partner)
		with self.assertRaises(requests.HTTPError):
			call(self.ann, "frappe.client.delete", doctype="CRM Lead Source", name="Doctor")
		self.take_call(first_name="Finn", organization_name="Ella Finn", source="Mercy Hospital")
		charts = call(web(AGENCY, "cleo"), "crm.api.dashboard.get_dashboard")
		[chart] = [chart["data"] for chart in charts if chart["name"] == "deals_by_source"]
		self.assertEqual(chart["title"], "Who sends us clients")
		self.assertIn({"source": "Mercy Hospital", "count": 1}, chart["data"])

	def test_7_names_not_numbers(self):
		found = call(self.ann, "crm.api.command_palette.search", query="Mary Shaw")["matches"]
		self.assertTrue(found)
		self.assertFalse([row for row in found if "CRM-DEAL" in row["title"]])

	def test_8_no_client_in_an_email(self):
		inside("set_up_email", AGENCY, __name__)
		[name] = call(
			self.ann, "frappe.client.get_list", doctype=DEAL, filters={"organization": "Paul Doyle"}
		)
		assign = {"doctype": DEAL, "name": name["name"], "assign_to": ["cleo@example.com"]}
		call(self.ann, "frappe.desk.form.assign_to.add", **assign)
		self.assertEqual(self.look()["emails"], 0)
		notices = {"doctype": "CRM Notification", "fields": ["notification_text"]}
		[notice] = call(web(AGENCY, "cleo"), "frappe.client.get_list", **notices)
		self.assertIn("Paul Doyle", notice["notification_text"])
		self.assertFalse(SALES_WORDS.search(notice["notification_text"]))

	def test_9_its_words(self):
		page = self.ann.get(f"{WEB}/crm").text
		for text, ours in (
			("Deals", "Care requests"),
			("Organizations", "Clients"),
			("Won deals", "Care started"),
			("CRM Lead Source", "Referral source"),
			("New Lead Source", "New referral source"),
		):
			self.assertIn(f"{json.dumps(text)}: {json.dumps(ours)}", page)
		self.assertEqual(self.look()["menu of the ERP"], "Client")

	def test_9b_the_board_follows_the_stages(self):
		cleo, stage = web(AGENCY, "cleo"), {"doctype": "CRM Deal Status"}

		def board():
			views = call(self.ann, "crm.api.views.get_views", doctype=DEAL)
			[board] = [view for view in views if view["label"] == "Board"]
			return [column["name"] for column in json.loads(board["kanban_columns"])]

		self.assertEqual(board(), STAGES)
		rename = {**stage, "old_name": "Called back", "new_name": "Phoned"}
		call(cleo, "frappe.client.rename_doc", **rename)
		hold = stage | {"deal_status": "On hold", "type": "On Hold", "position": 3, "color": "gray"}
		call(cleo, "frappe.client.insert", doc=hold)
		first, _called, visit, *rest = STAGES
		self.assertEqual(board(), [first, "Phoned", visit, "On hold", *rest])
		call(cleo, "frappe.client.delete", **stage, name="On hold")
		call(cleo, "frappe.client.rename_doc", **stage, old_name="Phoned", new_name="Called back")
		self.assertEqual(board(), STAGES)

	def test_a_the_erp_comes(self):
		before = self.look()
		process = finish(self.runs("add_at_once", AGENCY, "erp"))
		self.assertEqual(process.returncode, 0, process.output[-2000:])
		now = self.look()
		self.assertEqual(now["menu of the ERP"], "Organization")
		for kept in ("clients", "requests", "callers", "stages"):
			self.assertEqual(now[kept], before[kept])
		ann = web(AGENCY, "ann")
		won = {"doctype": DEAL, "fieldname": "status", "value": "Care started"}
		for client in ("Mary Shaw", "Mary Shaw (2)"):
			requests_ = call(ann, "frappe.client.get_list", doctype=DEAL, filters={"organization": client})
			for request in requests_:
				call(ann, "frappe.client.set_value", name=request["name"], **won)
		found = [["Mary Shaw", "Individual", 2], ["Mary Shaw", "Individual", 1]]
		self.assertEqual(self.look()["customers"], found)

	def test_b_a_warehouse(self):
		"""The other trade, with its invented staff and calls."""
		name = ("--name", "Lakeside Warehouse LLC", *WHERE)
		more = ("--tool", "crm", "--tool", "erp", "--trade", "warehouse", "--examples")
		password = re.search("staff: (.*)", self.works("create-company", WAREHOUSE, *name, *more))[1]
		now = inside("look", WAREHOUSE, __name__)
		self.assertEqual([now["stages"][0], now["stages"][-2:]], ["New inquiry", ["Won", "Lost"]])
		self.assertEqual([now["menu of the ERP"], now["emails"]], ["Organization", 0])
		self.assertEqual(now["customers"], [["Sunny Pet Supply", "Company", 1]])
		theirs = {"usr": "ann@example.com", "pwd": password}
		answer = requests.post(f"{WEB}/api/method/login", theirs, headers={"Host": WAREHOUSE})
		self.assertEqual(answer.status_code, 200)

	def test_c_a_trade_for_a_company_with_the_erp(self):
		name = ("--name", "Harbor Storage LLC", *WHERE)
		self.works("create-company", HARBOR, *name, "--tool", "erp")
		self.works("add-tool", HARBOR, "crm", "--trade", "warehouse")
		now = inside("look", HARBOR, __name__)
		self.assertEqual([now["stages"][0], now["menu of the ERP"]], ["New inquiry", "Organization"])
