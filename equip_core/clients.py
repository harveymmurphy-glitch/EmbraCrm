"""Whom a deal is about. The CRM shows a deal under its organization, and without one under its number. So a deal
without an organization gets the person who buys as one, and that person has one file.

The CRM takes a typed name for whoever has it already, and a caller for whoever has the phone number already. That is
right for firms, but would mix up people. Here a known number with another name is another person, and somebody's file
is opened only by choosing it: where a name is taken, the CRM's form asks."""

import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.utils import escape_html

ORGANIZATION, DEAL = "CRM Organization", "CRM Deal"


def prepare():
	field = {"fieldname": "is_person", "label": "Is a person", "fieldtype": "Check"}
	create_custom_fields({ORGANIZATION: [field]})


def note_new(client, method):
	frappe.flags.setdefault("made_now", set()).add(client.name)


def on_new_deal(deal, method):
	find_caller(deal)
	find_client(deal)


def find_caller(deal):
	"""Gives a deal the contact of whoever called."""
	row = next(iter(deal.contacts), None)
	if not row or frappe.form_dict.get("existing_contact"):  # chosen from the list, for an inquiry
		return
	contact = frappe.get_doc("Contact", row.contact)
	if not (deal.first_name or deal.last_name):
		if not (contact.first_name or contact.last_name):
			# Or the engine calls him by the name of the client.
			contact.update({"first_name": contact.mobile_no or contact.email_id}).save(
				ignore_permissions=True
			)
	elif not is_called(contact, deal):
		contact = namesake(deal, contact)
	row.contact = contact.name
	for field in row.meta.fields:
		if field.fetch_from:  # what the engine has copied from the first contact
			row.set(field.fieldname, contact.get(field.fetch_from.split(".")[1]))


def namesake(deal, found):
	"""The contact with the caller's name among all who share this number or address, or a new one."""
	# The CRM keeps the number and the address of an inquiry to itself, but has found somebody by one of them.
	phone = deal.mobile_no or (deal.lead and found.mobile_no)
	email = deal.email or (deal.lead and not phone and found.email_id)
	sharing = (phone and frappe.get_all("Contact Phone", {"phone": phone}, pluck="parent")) or []
	sharing += (email and frappe.get_all("Contact Email", {"email_id": email}, pluck="parent")) or []
	for name in sharing:
		contact = frappe.get_doc("Contact", name)
		if is_called(contact, deal):
			return contact
	contact = frappe.new_doc("Contact").update({"first_name": deal.first_name, "last_name": deal.last_name})
	if phone:
		contact.append("phone_nos", {"phone": phone, "is_primary_mobile_no": 1})
	if email:
		contact.append("email_ids", {"email_id": email, "is_primary": 1})
	return contact.insert(ignore_permissions=True)


def is_called(contact, deal):
	"""Whether the names fit. Either of them may lack the last name."""
	last = not contact.last_name or not deal.last_name or same(contact.last_name, deal.last_name)
	return last and same(contact.first_name, deal.first_name)


def same(one, other):
	return (one or "").strip().casefold() == (other or "").strip().casefold()


def find_client(deal):
	made_now = frappe.flags.pop("made_now", ())
	name = deal.organization or deal.organization_name
	contact = next((row.contact for row in sorted(deal.contacts, key=lambda row: not row.is_primary)), None)
	if name:
		chosen = chosen_client(deal)
		if chosen and deal.organization_name and not same(chosen, deal.organization_name):
			text = _("{0} is chosen from the list, and {1} is typed. Empty one of the two.")
			frappe.throw(text.format(escape_html(chosen), escape_html(deal.organization_name)))
		if not chosen and name not in made_now and is_person(name):
			ask(name)
		client = frappe.db.exists(ORGANIZATION, name) or new_client(name)
	else:
		field = deal.meta.get_field("organization_name")
		needed = field.mandatory_depends_on
		if needed and frappe.safe_eval(needed.removeprefix("eval:"), None, {"doc": deal.as_dict()}):
			# The CRM's form marks a field that is needed only sometimes, but saves without it.
			frappe.throw(_("{0} is required").format(_(field.label)))
		# Nobody has named a client, so it is the caller. The longest name says most, "Jane Roe" more than "Jane".
		typed = " ".join(filter(None, (deal.first_name, deal.last_name)))
		known = contact and frappe.db.get_value("Contact", contact, "full_name")
		name = max(typed, known or "", deal.lead_name or "", key=len)
		name = (name or deal.mobile_no or deal.email or deal.name or "").strip()[:120]
		if not name:
			return  # nothing is known yet
		if frappe.db.exists(ORGANIZATION, name):
			ask(name)
		client = new_client(name, is_person=1)
	deal.organization = client
	for row in deal.contacts:
		belong(row.contact, client)


def chosen_client(deal):
	"""Whom somebody has chosen from the list. The deal alone doesn't tell that from a typed name that exists."""
	if deal.lead:
		return frappe.form_dict.get("existing_organization")
	if not deal.organization_name:
		return deal.organization
	request = getattr(frappe.local, "request", None)
	sent = (request and request.get_json(silent=True)) or {}
	return frappe.parse_json(sent.get("doc") or {}).get("organization")


def ask(name):
	text = _(
		"The name {0} is taken already. Is it the same person? Then switch on “{1}” and choose it there. "
		"Is it somebody else? Then add something that tells the two apart, such as “{0}, Oak Street”."
	)
	frappe.throw(text.format(escape_html(name), _("Choose Existing Organization")))


def is_person(client):
	return client and frappe.db.get_value(ORGANIZATION, client, "is_person")


def new_client(name, **more):
	client = {"doctype": ORGANIZATION, "organization_name": name}
	return frappe.get_doc(client | more).insert(ignore_permissions=True).name


def belong(contact, client):
	if not frappe.db.get_value("Contact", contact, "company_name"):
		frappe.db.set_value("Contact", contact, "company_name", client)


def on_rename(client, method, old, new, merge=False):
	"""A contact holds the name as a mere text, by which the CRM finds a client's contacts."""
	frappe.db.set_value("Contact", {"company_name": old}, "company_name", new)
