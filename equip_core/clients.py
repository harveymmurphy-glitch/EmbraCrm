"""Whom a deal is about, and who called. The CRM shows a deal under its organization, and without one under its number.
So a deal without an organization gets the person who buys as one, and that person has one file.

The CRM takes a typed name for whoever has it already, and a caller for whoever has the same phone number. The first is
right for firms, but people would be mixed up. Here a contact is known only by name and number together, and where the
name of a person is in the files already, the form asks."""

from pathlib import Path

import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.utils import escape_html

ORGANIZATION, DEAL = "CRM Organization", "CRM Deal"


def prepare():
	"""Runs when a company gets the CRM and after every migration."""
	if "crm" not in frappe.get_installed_apps():
		return
	field = {"fieldname": "is_person", "label": "Is a person", "fieldtype": "Check"}
	create_custom_fields({ORGANIZATION: [field]})
	doctype, name, script = "CRM Form Script", "Same name", Path(__file__).with_suffix(".js").read_text()
	if frappe.db.exists(doctype, name):
		frappe.db.set_value(doctype, name, "script", script)
	else:
		more = {"dt": DEAL, "view": "Form", "enabled": 1, "is_standard": 1}
		frappe.get_doc({"doctype": doctype, "name": name, "script": script} | more).insert()


@frappe.whitelist()
def create_deal(doc: dict) -> str:
	"""Saves what the CRM's form for a new deal sends, in the place of the CRM's own function."""
	deal = frappe.get_doc(doc | {"doctype": DEAL})
	deal.flags.somebody_else = doc.get("somebody_else")
	return deal.insert().name


@frappe.whitelist()
def question(doc: dict) -> list[str]:
	"""Whose files a new deal might belong to. The form asks before it saves."""
	frappe.has_permission(DEAL, "create", throw=True)
	deal = frappe.get_doc(doc | {"doctype": DEAL})
	return find_client(deal, deal.contact or known_contact(deal)).files


def on_new_deal(deal, method):
	"""Gives every new deal its client and its caller, however it is made."""
	chosen = next((row.contact for row in deal.contacts), deal.contact)
	contact = chosen or known_contact(deal)
	found = find_client(deal, contact)
	deal.organization = open_file(deal, found)
	if found.own_file and deal.flags.somebody_else and not chosen:
		contact = None  # Two people share a name and a phone.
	if not deal.contacts and (contact or deal.first_name or deal.last_name or number_of(deal)):
		deal.append("contacts", {"contact": contact or new_contact(deal), "is_primary": 1})
		deal._validate_links()  # copies the contact's name and numbers into the deal
	for row in deal.contacts:
		belong(row.contact, deal.organization)


def find_client(deal, contact):
	"""The client, or a name for a new one with the files that have this name already."""
	typed = words(deal.organization_name)
	if deal.organization:
		if typed and not same(typed, deal.organization):
			text = _("{0} is chosen from the list, and {1} is typed. Empty one of the two.")
			frappe.throw(text.format(escape_html(deal.organization), escape_html(typed)))
		return frappe._dict(client=deal.organization, files=[])
	if typed:
		name, home, more = typed, file_of(typed), {}
	else:
		field = deal.meta.get_field("organization_name")
		rule = field.mandatory_depends_on
		if rule and frappe.safe_eval(rule.removeprefix("eval:"), None, {"doc": deal.as_dict()}):
			# The CRM's form marks a field that is needed only sometimes, but saves without it.
			frappe.throw(_("{0} is required. {1}").format(_(field.label), _(field.description or "")))
		# Nobody has named a client, so it is the caller. The longest name says most, "Jane Roe" more than "Jane".
		full_name, firm = (
			contact and frappe.db.get_value("Contact", contact, ["full_name", "company_name"])
		) or (None, None)
		names = words(deal.first_name, deal.last_name), words(full_name), words(deal.lead_name)
		name, home = max(names, key=len) or number_of(deal) or deal.name or "", file_of(firm)
		more = {"is_person": 1, "own_file": home and same(home.name, name)}
	if home and not home.is_person:
		return frappe._dict(client=home.name, files=[])
	files = [] if not home or same(home.name, name) else [home.name]
	number, name = 1, name[:120]
	new_name = name
	while name and (known := frappe.db.exists(ORGANIZATION, new_name)):
		files.append(known)
		number += 1
		new_name = f"{name} ({number})"
	return frappe._dict(name=new_name, files=files, **more)


def open_file(deal, found):
	if found.files and not deal.flags.somebody_else:
		ask(found.files[0])
	if found.client or not found.name:
		return found.client
	client = {"doctype": ORGANIZATION, "organization_name": found.name}
	if found.is_person:
		client["is_person"] = 1
	for field in ("website", "territory", "industry", "annual_revenue", "no_of_employees"):
		client[field] = deal.get(field)
	return frappe.get_doc(client).insert(ignore_permissions=True).name


def ask(name):
	text = _(
		"{0} is in your files already. If it is the same one, choose the name from the list. "
		"If not, tell the two apart, for example by a middle name."
	)
	frappe.throw(text.format(escape_html(name)))


def known_contact(person):
	"""The contact with the name and with one of the numbers of a deal or an inquiry."""
	first, last = words(person.first_name), words(person.last_name)
	phones = [phone for phone in (person.mobile_no, person.phone) if phone]
	sharing = frappe.get_all("Contact Phone", {"phone": ("in", phones)}, pluck="parent") if phones else []
	if person.email:
		sharing += frappe.get_all("Contact Email", {"email_id": person.email}, pluck="parent")
	if (first or last) and sharing:
		for contact in frappe.get_all(
			"Contact", {"name": ("in", sharing)}, ["name", "first_name", "last_name"], order_by="creation"
		):
			# One of the two may lack the last name.
			fits = not contact.last_name or not last or same(contact.last_name, last)
			if fits and same(contact.first_name, first):
				return contact.name


def new_contact(deal):
	contact = frappe.new_doc("Contact")
	# Without a name the engine would call him by the name of the client.
	contact.first_name = words(deal.first_name) or (None if deal.last_name else number_of(deal))
	contact.update({"last_name": words(deal.last_name), "salutation": deal.salutation, "gender": deal.gender})
	for phone, primary in ((deal.mobile_no, "is_primary_mobile_no"), (deal.phone, "is_primary_phone")):
		if phone:
			contact.append("phone_nos", {"phone": phone, primary: 1})
	if deal.email:
		contact.append("email_ids", {"email_id": deal.email, "is_primary": 1})
	return contact.insert(ignore_permissions=True).name


def file_of(name):
	return name and frappe.db.get_value(ORGANIZATION, name, ["name", "is_person"], as_dict=True)


def number_of(deal):
	return deal.mobile_no or deal.phone or deal.email


def words(*names):
	return " ".join(" ".join(filter(None, names)).split())


def same(one, other):
	return words(one).casefold() == words(other).casefold()


def belong(contact, client):
	if client and not frappe.db.get_value("Contact", contact, "company_name"):
		frappe.db.set_value("Contact", contact, "company_name", client)


def on_rename(client, method, old, new, merge=False):
	"""A contact holds the name as a mere text, by which the CRM finds a client's contacts."""
	frappe.db.set_value("Contact", {"company_name": old}, "company_name", new)


def on_trash(client, method):
	"""Or they would turn up again with the next client of that name."""
	frappe.db.set_value("Contact", {"company_name": client.name}, "company_name", None)


def on_web_form(form, method):
	"""A stranger's deal would open somebody's file, or tell him whose files there are. His inquiry does neither."""
	if form.doc_type == DEAL:
		frappe.throw(_("A form on a website makes leads. Your staff turn them into deals."))


class Inquiry:
	"""Extends the CRM's leads. On the way to a deal they follow the same rules."""

	def contact_exists(self, throw=True):
		return known_contact(self)

	def create_organization(self, existing_organization=None):
		self.organization = words(self.organization)
		file = not existing_organization and file_of(self.organization)
		if file and file.is_person:
			ask(file.name)
		return super().create_organization(existing_organization)
