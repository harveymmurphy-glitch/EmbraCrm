"""What the CRM and the ERP of one company tell each other. The engine can make a customer from a won deal too, but
it takes one of the same name. Two people called John Smith would share an account, its address and its bills."""

import frappe
from frappe.permissions import add_permission


def connect(company_name):
	"""Runs once, when a company has got both tools."""
	# A trade may call the CRM's organizations something else, but the ERP has a menu of this name.
	frappe.db.delete("Translation", {"source_text": "Organization"})
	# Read only. Without these two the engine lets every salesperson change and delete what the ERP sells.
	for role in ("Sales User", "Sales Manager"):
		add_permission("Item", role)
	frappe.get_doc("CRM Settings").update({"enable_frappe_crm_data_synchronization": 1}).save()
	frappe.get_doc("ERPNext CRM Settings").update({"enabled": 1, "erpnext_company": company_name}).save()
	won = frappe.get_all("CRM Deal Status", {"type": "Won"}, pluck="name")
	for deal in frappe.get_all("CRM Deal", {"status": ("in", won)}, pluck="name"):
		of_deal(frappe.get_doc("CRM Deal", deal))
	for firm in frappe.get_all(
		"Customer", {"customer_type": ("!=", "Individual")}, ["name", "customer_name"]
	):
		if not frappe.db.exists("CRM Organization", firm.customer_name):
			organization = {"doctype": "CRM Organization", "organization_name": firm.customer_name}
			frappe.get_doc(organization).insert()
		people = {"link_doctype": "Customer", "link_name": firm.name, "parenttype": "Contact"}
		for person in frappe.get_all("Dynamic Link", people, pluck="parent"):
			frappe.db.set_value("Contact", person, "company_name", firm.customer_name)


def of_deal(deal):
	"""The deal's customer. It is made if there is none, with the rights of the system: who may win a deal may
	not always make customers."""
	name = deal.erpnext_customer or frappe.db.exists("Customer", {"crm_deal": deal.name})
	client = deal.organization and frappe.get_cached_doc("CRM Organization", deal.organization)
	person = not client or client.get("is_person")
	if not name and client:
		earlier = {"organization": client.name, "erpnext_customer": ("is", "set")}
		name = frappe.db.get_value("CRM Deal", earlier, "erpnext_customer")
	if not name and not person:
		name = frappe.db.exists("Customer", {"customer_name": client.name})
	if not name:
		# Whom the deal is about comes before who called.
		caller = next((row.full_name for row in deal.contacts if row.is_primary), None)
		customer = {"customer_name": deal.organization or deal.lead_name or caller or deal.name}
		customer |= {"customer_type": "Individual" if person else "Company", "crm_deal": deal.name}
		name = frappe.get_doc({"doctype": "Customer"} | customer).insert(ignore_permissions=True).name
	if deal.erpnext_customer != name:
		deal.db_set("erpnext_customer", name)
	for row in deal.contacts:
		contact = frappe.get_doc("Contact", row.contact)
		if not contact.has_link("Customer", name):
			contact.append("links", {"link_doctype": "Customer", "link_name": name})
			contact.save(ignore_permissions=True)
	return name


def both():
	return {"crm", "erpnext"} <= set(frappe.get_installed_apps())


def on_deal(deal, method):
	if both() and frappe.db.get_value("CRM Deal Status", deal.status, "type") == "Won":
		of_deal(deal)


def on_order(order, method):
	"""An order can come before the deal is won. This runs before the engine looks for a customer by name."""
	if both() and not order.customer:
		quotes = [item.prevdoc_docname for item in order.items if item.prevdoc_docname]
		for deal in frappe.get_all(
			"Quotation", {"name": ("in", quotes), "crm_deal": ("is", "set")}, pluck="crm_deal"
		):
			order.customer = of_deal(frappe.get_doc("CRM Deal", deal))


@frappe.whitelist()
def of_quotation(quotation: str) -> str | None:
	"""The page of a new order asks for the customer behind the quote."""
	quote = frappe.get_doc("Quotation", quotation)
	quote.check_permission("read")
	if quote.crm_deal:
		deal = frappe.get_doc("CRM Deal", quote.crm_deal)
		deal.check_permission("read")
		return of_deal(deal)
