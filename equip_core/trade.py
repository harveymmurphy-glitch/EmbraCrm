"""Fits the CRM to a trade. A file in trades/ lists ordinary records of the engine: stages, fields, labels, forms and
lists. Written into a company they are the customer's, who can change them in the CRM's own settings."""

import json
import re
from pathlib import Path

import frappe
from frappe.gettext.translate import get_catalog
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

from equip_core.clients import DEAL, create_deal


def read(trade):
	return json.loads(Path(__file__).with_name("trades").joinpath(f"{trade}.json").read_text())


def apply(trade):
	pack = read(trade)
	for doctype in pack["instead"]:
		for name in frappe.get_all(doctype, pluck="name"):
			frappe.delete_doc(doctype, name)
	write(pack["records"])
	for row in pack["records"]["Property Setter"]:
		if row["property"] == "default":  # That alone reaches only what is made from now on.
			frappe.db.set_value(row["doc_type"], {"name": ("is", "set")}, row["field_name"], row["value"])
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


def on_stage(stage, method, old=None, new=None, merge=False):
	"""A saved board knows its stages by their names. Without this, deals in a renamed or a new one vanish from it."""
	stages = frappe.get_all(stage.doctype, ["name", "color"], order_by="position, creation")
	boards = {"dt": stage.doctype.removesuffix(" Status"), "type": "kanban", "column_field": "status"}
	for board in frappe.get_all("CRM View Settings", boards, ["name", "kanban_columns"]):
		columns = json.loads(board.kanban_columns or "[]")
		known = {new if column["name"] == old else column["name"]: column for column in columns}
		columns = [known.get(stage.name, {}) | stage for stage in stages]
		frappe.db.set_value("CRM View Settings", board.name, "kanban_columns", json.dumps(columns))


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
		deal = create_deal(call)
		task = {"doctype": "CRM Task", "title": title, "status": "Todo", "priority": "Medium"}
		due = add_to_date(now_datetime(), days=days, hours=2)
		task |= {"due_date": due, "assigned_to": call["deal_owner"]}
		frappe.get_doc(task | {"reference_doctype": DEAL, "reference_docname": deal}).insert()
	frappe.set_user("Administrator")


def rename(words, texts):
	"""Says the trade's words in every text of the CRM. `texts` holds the ones that need more than a new word. Such
	are sentences into which the CRM puts "deal" or "lead" by itself, after they were translated."""
	old = re.compile(rf"\b({'|'.join(words)})\b", re.IGNORECASE)

	def new(match):
		word = words[match[0].lower()]
		return word[0].upper() + word[1:] if match[0][0].isupper() else word

	for text in {message.id for message in get_catalog("crm") if isinstance(message.id, str)} | set(texts):
		changed = texts.get(text, old.sub(new, text))
		if changed != text:
			row = {
				"doctype": "Translation",
				"language": "en",
				"source_text": text,
				"translated_text": changed,
			}
			frappe.get_doc(row).insert()
