"""Whom a deal is about, and who called. The CRM shows a deal under its organization, and without one under its number.
So a deal without an organization gets the person who buys as one, and that person has one file.

The CRM takes a typed name for whoever has it already, and a caller for whoever has the same phone number. The first is
right for firms, but people would be mixed up. Here a contact is known only by name and number together, and where the
name of a person is in the files already, the form asks."""

import re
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
	person = {"fieldname": "is_person", "label": "Is a person", "fieldtype": "Check"}
	mark = {
		"fieldname": "company_by_deal",
		"label": "Company Name from a deal",
		"fieldtype": "Data",
		"hidden": 1,
	}
	create_custom_fields({ORGANIZATION: [person], "Contact": [mark]})
	ours = Path(__file__).parent
	save_script(DEAL, "Same name", (ours / "clients.js").read_text())
	empty = (ours / "empty.js").read_text()
	for doctype in (DEAL, "CRM Lead", ORGANIZATION, "CRM Task", "FCRM Note", "CRM Call Log", "Address"):
		script = empty.replace("CRMRecord", doctype.replace(" ", "")).replace("CRM Record", doctype)
		save_script(doctype, f"Empty form: {doctype}", script)


def save_script(doctype, name, script):
	if frappe.db.exists("CRM Form Script", name):
		frappe.db.set_value("CRM Form Script", name, "script", script)
	else:
		more = {"dt": doctype, "view": "Form", "enabled": 1, "is_standard": 1}
		frappe.get_doc({"doctype": "CRM Form Script", "name": name, "script": script} | more).insert()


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
	chosen = chosen_contact(deal)
	files = find_client(deal, chosen).files
	client = file_of(deal.organization)
	if client and client.is_person and chosen:
		# The page of a caller opens the form with the client to whom somebody has tied him. This may be another one.
		who = frappe.db.get_value("Contact", chosen, ["full_name", "company_name"], as_dict=True)
		if who.company_name == client.name and not same(plain(client.name), who.full_name):
			files = [client.name]
	return files


def on_new_deal(deal, method):
	"""Gives every new deal its client and its caller, however it is made."""
	if deal.lead:
		# As if everything that the lead says had been typed into the form for a new deal.
		lead = frappe.get_doc("CRM Lead", deal.lead)
		deal.first_name = words(lead.first_name, lead.middle_name)
		for field in ("mobile_no", "phone", "email"):
			deal.set(field, lead.get(field))
		if not deal.organization:
			deal.organization_name = lead.organization
	deal.set("contacts", [row for row in deal.contacts if row.contact])
	chosen = chosen_contact(deal)
	deal.organization = open_file(deal, find_client(deal, chosen))
	if chosen or deal.first_name or deal.last_name or number_of(deal):
		known = chosen or known_caller(deal)
		contact = chosen if chosen and not number_of(deal) else save_contact(deal, known)
		if contact not in [row.contact for row in deal.contacts]:
			deal.set("contacts", [{"contact": contact, "is_primary": 1}])
		deal._validate_links()  # copies the contact's name and numbers into the deal
	for row in deal.contacts:
		belong(row.contact, deal.organization, by_deal=True)


def chosen_contact(deal):
	return next((row.contact for row in deal.contacts), deal.contact)


def find_client(deal, chosen_contact):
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
		# Nobody has named a client, so it is the caller. The longer name says more, "Jane Roe" more than "Jane".
		contact = (
			frappe.db.get_value("Contact", chosen_contact, ["full_name", "company_name"], as_dict=True)
			if chosen_contact
			else next(iter(known_contacts(deal)), None)
		) or frappe._dict()
		names = words(deal.first_name, deal.last_name), words(contact.full_name)
		name = max(names, key=len) or words(deal.lead_name) or number_of(deal) or deal.name or ""
		home, more = file_of(contact.company_name), {"is_person": 1}
	if home and not home.is_person:
		return frappe._dict(client=home.name, files=[])
	files = [home.name] if home else []
	number, name = 1, name[:130]
	new_name = name
	while name and (known := frappe.db.exists(ORGANIZATION, new_name)):
		if known not in files:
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


def known_contacts(deal):
	"""The contacts with the caller's name and one of the numbers. One of the two may lack the last name."""
	first, last = words(deal.first_name), words(deal.last_name)
	phones = [phone for phone in (deal.mobile_no, deal.phone) if phone]
	sharing = frappe.get_all("Contact Phone", {"phone": ("in", phones)}, pluck="parent") if phones else []
	if deal.email:
		sharing += frappe.get_all("Contact Email", {"email_id": deal.email}, pluck="parent")
	if not sharing or not (first or last):
		return []
	fields = ["name", "first_name", "last_name", "full_name", "company_name"]
	return [
		contact
		for contact in frappe.get_all("Contact", {"name": ("in", sharing)}, fields, order_by="creation")
		if same(contact.first_name, first)
		and (not contact.last_name or not last or same(contact.last_name, last))
	]


def known_caller(deal):
	"""Father and son may share a name and a phone. Whoever has a file of his own isn't the one in the other file."""
	client, typed = deal.organization, words(deal.first_name, deal.last_name)
	for contact in sorted(known_contacts(deal), key=lambda contact: contact.company_name != client):
		home = file_of(contact.company_name)
		for_himself = any(same(plain(client), name) for name in (typed, contact.full_name))
		if contact.company_name == client or not (home and home.is_person and for_himself):
			return contact.name


def save_contact(deal, known):
	"""The caller's contact with everything that was typed. One who is known keeps what we have and gets the rest."""
	contact = frappe.get_doc("Contact", known) if known else frappe.new_doc("Contact")
	if not known:
		# Without a name the engine would call him by the name of the client.
		contact.first_name = words(deal.first_name) or (None if deal.last_name else number_of(deal))
		contact.update({"salutation": deal.salutation, "gender": deal.gender, "designation": deal.job_title})
	contact.last_name = contact.last_name or words(deal.last_name)
	for phone, primary in ((deal.mobile_no, "is_primary_mobile_no"), (deal.phone, "is_primary_phone")):
		if phone and phone not in [row.phone for row in contact.phone_nos]:
			first = not any(row.get(primary) for row in contact.phone_nos)
			contact.append("phone_nos", {"phone": phone, primary: int(first)})
	if deal.email and deal.email not in [row.email_id for row in contact.email_ids]:
		contact.append("email_ids", {"email_id": deal.email, "is_primary": int(not contact.email_ids)})
	return contact.save(ignore_permissions=True).name


def file_of(name):
	return name and frappe.db.get_value(ORGANIZATION, name, ["name", "is_person"], as_dict=True)


def number_of(deal):
	return deal.mobile_no or deal.phone or deal.email


def words(*names):
	return " ".join(" ".join(filter(None, names)).split())


def same(one, other):
	return words(one).casefold() == words(other).casefold()


def plain(name):
	return re.sub(r" \(\d+\)$", "", name or "")


def belong(contact, client, by_deal=False):
	"""Whoever has no firm yet gets the client, if that is a firm or himself. A deal doesn't tie him to somebody else
	for whom he calls, or the form for his next deal would open with that one as its client."""
	file = file_of(client)
	who = frappe.db.get_value("Contact", contact, ["full_name", "company_name"], as_dict=True)
	for_another = by_deal and file and file.is_person and not same(plain(client), who.full_name)
	if file and not who.company_name and not for_another:
		# The mark tells what a deal has filled in from what somebody has entered.
		company = {"company_name": client, "company_by_deal": client if by_deal else None}
		frappe.db.set_value("Contact", contact, company)


def on_deal(deal, method):
	"""Somebody has found out that the deal is about another client. What it has told its people goes with it."""
	wrong = (deal.get_doc_before_save() or {}).get("organization")
	if not wrong or wrong == deal.organization:
		return
	if not deal.organization:
		text = _("This needs a client. Choose the right one in the place of {0}.")
		frappe.throw(text.format(escape_html(wrong)))
	for contact in only_here(deal, wrong):
		told = {"name": contact, "company_name": wrong, "company_by_deal": wrong}
		frappe.db.set_value("Contact", told, {"company_name": None, "company_by_deal": None})
		belong(contact, deal.organization, by_deal=True)


def only_here(deal, client):
	"""The contacts of the deal who have no other deal with this client."""
	for row in deal.contacts:
		others = {"contact": row.contact, "parenttype": DEAL, "parent": ("!=", deal.name)}
		others = frappe.get_all("CRM Contacts", others, pluck="parent")
		if not frappe.db.exists(DEAL, {"name": ("in", others), "organization": client}):
			yield row.contact


def on_rename(client, method, old, new, merge=False):
	"""A contact holds the name as a mere text, by which the CRM finds a client's contacts."""
	for field in ("company_name", "company_by_deal"):
		frappe.db.set_value("Contact", {field: old}, field, new)


def on_trash(client, method):
	"""Or they would turn up again with the next client of that name."""
	on_rename(client, method, client.name, None)


def on_web_form(form, method):
	"""A stranger's deal would open somebody's file, or tell him whose files there are. His inquiry does neither."""
	if form.doc_type == DEAL:
		frappe.throw(_("A form on a website makes leads. Your staff turn them into deals."))


class Inquiry:
	"""Extends the CRM's leads. The CRM would look for the contact and the organization by itself, and overwrite the lead
	with what it finds. Here it takes only what somebody has chosen, and on_new_deal() does the rest."""

	def create_contact(self, existing_contact=None, throw=True):
		return existing_contact

	def create_organization(self, existing_organization=None):
		return existing_organization
