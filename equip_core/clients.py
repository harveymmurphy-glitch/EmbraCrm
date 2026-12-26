"""Whom a deal is about. The CRM shows a deal under its organization, and without one under its number."""

import re

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

ORGANIZATION, DEAL = "CRM Organization", "CRM Deal"


def prepare():
	field = {"fieldname": "is_person", "label": "Is a person", "fieldtype": "Check"}
	create_custom_fields({ORGANIZATION: [field]})


def note_new(doc, method):
	frappe.flags.setdefault("made_now", set()).add((doc.doctype, doc.name))


def find_client(deal, method=None):
	"""A deal without an organization gets the person who buys as one. So every page shows a name, and that person
	has one file. The CRM takes a typed name for whoever has it already. That is right for firms, but would mix up
	people: here a name leads to a person's file only if one of the callers is known from it."""
	made_now = frappe.flags.pop("made_now", set())
	client = deal.organization
	typed = client == deal.organization_name or (
		deal.lead and not frappe.form_dict.get("existing_organization")
	)
	if client and not (typed and frappe.db.get_value(ORGANIZATION, client, "is_person")):
		return  # a firm, or somebody chose from the list
	if not client:
		typed = False
		caller = " ".join(filter(None, (deal.first_name, deal.last_name)))
		caller = (
			caller or next((row.full_name for row in deal.contacts), None) or deal.mobile_no or deal.email
		)
		name = (deal.lead_name or caller or deal.name or "").strip()[:120]
		if not name:
			return  # nothing is known yet
		client = frappe.db.exists(ORGANIZATION, name) or name  # as it was written the first time
	callers = [row.contact for row in deal.contacts]
	old_callers = [contact for contact in callers if ("Contact", contact) not in made_now]
	if (ORGANIZATION, client) not in made_now and not is_known(client, old_callers):
		client = free_name(client)
		file = {"doctype": ORGANIZATION, "organization_name": client, "is_person": not typed}
		frappe.get_doc(file).insert(ignore_permissions=True)
	deal.organization = client
	for contact in callers:
		if contact not in old_callers:
			frappe.db.set_value("Contact", contact, "company_name", None)
		belong(contact, client)


def is_known(client, callers):
	"""Whether one of the callers belongs to this client or has called for this client before."""
	deals = frappe.get_all(DEAL, {"organization": client}, pluck="name")
	return frappe.db.exists("Contact", {"name": ("in", callers), "company_name": client}) or frappe.db.exists(
		"CRM Contacts", {"parenttype": DEAL, "parent": ("in", deals), "contact": ("in", callers)}
	)


def free_name(name):
	"""Names the second Mary Shaw “Mary Shaw (2)”."""
	number, free = 1, name
	while frappe.db.exists(ORGANIZATION, free):
		number += 1
		free = f"{name} ({number})"
	return free


def plain(name):
	"""That number doesn't belong on paper."""
	without = re.sub(r" \(\d+\)$", "", name)
	return without if frappe.db.exists(ORGANIZATION, without) else name


def belong(contact, client):
	if not frappe.db.get_value("Contact", contact, "company_name"):
		frappe.db.set_value("Contact", contact, "company_name", client)


def on_rename(client, method, old, new, merge=False):
	"""A contact holds the name as a mere text, by which the CRM finds a client's contacts."""
	frappe.db.set_value("Contact", {"company_name": old}, "company_name", new)
