"""Fits the CRM to a trade. A file in trades/ lists ordinary records of the engine: stages, fields, labels, forms and
lists. Written into a company they are the customer's, who can change them in the CRM's own settings."""

import json
import re
from pathlib import Path

import frappe
from frappe.gettext.translate import get_catalog
from frappe.model.naming import append_number_if_name_exists
from frappe.utils import add_days, now_datetime, nowdate

DEAL = "CRM Deal"


def read(trade):
	return json.loads(Path(__file__).with_name("trades").joinpath(f"{trade}.json").read_text())


def apply(trade):
	pack = read(trade)
	for doctype in pack["instead"]:
		for name in frappe.get_all(doctype, pluck="name"):
			frappe.delete_doc(doctype, name)
	write(pack["records"])
	# Everybody starts with the first of these lists, for each kind of record.
	for view in frappe.get_all("CRM View Settings", {"public": 1}, ["name", "dt"], order_by="name desc"):
		frappe.db.set_default(f"crm_default_view:{view.dt}", str(view.name))
	rename(pack["words"], pack["texts"])


def write(records):
	for doctype, rows in records.items():
		coded = [
			field.fieldname
			for field in frappe.get_meta(doctype).fields
			if field.fieldtype in ("Code", "JSON")
		]
		for row in rows:
			row |= {
				field: json.dumps(row[field]) for field in coded if isinstance(row.get(field), list | dict)
			}
			doc = frappe.get_doc(doctype, row["name"]) if "name" in row else frappe.new_doc(doctype)
			doc.update(row).save()


def fill(trade, password):
	"""Two people of the staff and some calls that they have taken, all invented, to show the CRM to others."""
	examples = read(trade)["examples"]
	for user in examples["staff"]:
		frappe.get_doc(user | {"doctype": "User", "send_welcome_email": 0, "new_password": password}).insert()
	write({"CRM Lead Source": [{"source_name": name} for name in examples["sources"]]})
	for call in examples["calls"]:
		frappe.set_user(call["deal_owner"])
		days, title = call.pop("task")
		call["start_wanted"] = add_days(nowdate(), call["start_wanted"])
		deal = frappe.call("crm.fcrm.doctype.crm_deal.crm_deal.create_deal", doc=call)
		task = {"doctype": "CRM Task", "title": title, "status": "Todo", "priority": "Medium"}
		task |= {"due_date": add_days(now_datetime(), days), "assigned_to": call["deal_owner"]}
		frappe.get_doc(task | {"reference_doctype": DEAL, "reference_docname": deal}).insert()
	frappe.set_user("Administrator")


def rename(words, texts):
	"""Says the trade's words in every text of the CRM. `texts` holds the ones that need more than a new word."""
	old = re.compile(rf"\b({'|'.join(words)})\b", re.IGNORECASE)

	def new(match):
		word = words[match[0].lower()]
		return word[0].upper() + word[1:] if match[0][0].isupper() else word

	for text in {message.id for message in get_catalog("crm") if isinstance(message.id, str)}:
		changed = texts.get(text, old.sub(new, text))
		if changed != text:
			row = {
				"doctype": "Translation",
				"language": "en",
				"source_text": text,
				"translated_text": changed,
			}
			frappe.get_doc(row).insert()


def note_new(doc, method):
	frappe.flags.setdefault("made_now", set()).add((doc.doctype, doc.name))


def find_client(deal, method):
	"""Runs before a new deal is saved. Where clients are people, each deal belongs to one, whom the CRM keeps as an
	organization. Two of them can have the same name. The CRM takes a typed name for whoever has it already, and one
	would get the other's file. Here that happens only if one of the callers is known from that file."""
	made_now = frappe.flags.pop("made_now", set())
	if not frappe.get_meta("CRM Organization").has_field("is_person"):
		return
	if deal.organization and deal.organization != deal.organization_name:
		if not deal.lead or frappe.form_dict.get("existing_organization"):
			return  # chosen from the list, in the form or while taking over an inquiry from the website
	caller = " ".join(filter(None, (deal.first_name, deal.last_name)))
	caller = caller or next((row.full_name for row in deal.contacts), None) or deal.mobile_no or deal.email
	client = deal.organization_name or deal.organization or deal.lead_name or caller
	callers = [row.contact for row in deal.contacts]
	if client and ("CRM Organization", client) not in made_now and not is_known(client, callers):
		client = append_number_if_name_exists("CRM Organization", client)
		row = {"doctype": "CRM Organization", "organization_name": client}
		frappe.get_doc(row).insert(ignore_permissions=True)
	deal.organization = client
	for caller in callers:
		if ("Contact", caller) in made_now or not frappe.db.get_value("Contact", caller, "company_name"):
			frappe.db.set_value("Contact", caller, "company_name", client)


def is_known(client, callers):
	files = frappe.get_all(DEAL, {"organization": client}, pluck="name")
	return frappe.db.exists("CRM Contacts", {"parent": ("in", files), "contact": ("in", callers)})
