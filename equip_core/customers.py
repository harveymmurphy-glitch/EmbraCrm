"""What the CRM and the ERP of one company tell each other. An organization of the CRM and its customer in the ERP
are tied by a link, not by their names, because names get corrected and two people may share one."""

import re

import click
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.permissions import add_permission, update_permission_property

from equip_core.clients import DEAL, ORGANIZATION, belong, find_client, open_file


def connect():
	"""Runs once, when a company has got both tools."""
	# A trade may call the CRM's organizations something else, but the ERP has a menu of this name.
	frappe.db.delete("Translation", {"source_text": "Organization"})
	for role in ("Sales User", "Sales Manager"):
		# Read only. Without this the CRM lets every salesperson change and delete what the ERP sells.
		add_permission("Item", role)
		# Whoever shares a product of the CRM with himself would get the ERP's item with it, to change.
		update_permission_property("CRM Product", role, 0, "share", 0)
	# One switch in there lets the CRM's products rename the ERP's items, another sends customers to another server.
	update_permission_property("ERPNext CRM Settings", "Sales Manager", 0, "write", 0)
	field = {
		"fieldname": "customer",
		"label": "Customer in the ERP",
		"fieldtype": "Link",
		"options": "Customer",
	}
	create_custom_fields({ORGANIZATION: [field | {"read_only": 1}]})
	frappe.get_doc("CRM Settings").update({"enable_frappe_crm_data_synchronization": 1}).save()
	link = {
		"enabled": 1,
		"sync_products": 0,
		"erpnext_company": frappe.defaults.get_global_default("company"),
	}
	frappe.get_doc("ERPNext CRM Settings").update(link).save()
	for customer in frappe.get_all("Customer", pluck="name"):
		attempt(of_customer, "Customer", customer)
	won = frappe.get_all("CRM Deal Status", {"type": "Won"}, pluck="name")
	for deal in frappe.get_all(DEAL, {"status": ("in", won)}, pluck="name"):
		attempt(of_deal, DEAL, deal)


def attempt(work, doctype, name):
	"""One odd record must not keep a company from its second tool."""
	try:
		frappe.db.savepoint("one_record")
		work(frappe.get_doc(doctype, name))
	except Exception as error:
		frappe.db.rollback(save_point="one_record")
		click.echo(f"{doctype} {name} was left out: {error}", err=True)


def of_customer(customer):
	"""Makes the organization of a customer whom the ERP had first. Two of them may share a name."""
	number, name = 1, customer.customer_name
	while frappe.db.exists(ORGANIZATION, name):
		number += 1
		name = f"{customer.customer_name} ({number})"
	organization = {"doctype": ORGANIZATION, "organization_name": name, "customer": customer.name}
	organization |= {"is_person": customer.customer_type == "Individual"}
	frappe.get_doc(organization | {"address": customer.customer_primary_address}).insert()
	people = {"link_doctype": "Customer", "link_name": customer.name, "parenttype": "Contact"}
	for contact in frappe.get_all("Dynamic Link", people, pluck="parent"):
		belong(contact, name)


def of_deal(deal):
	"""The customer of the deal's organization. It is made if there is none, with the rights of the system: who may
	win a deal may not always make customers."""
	if not deal.organization:
		contact = next((row.contact for row in deal.contacts if row.is_primary), None)
		deal.db_set("organization", open_file(deal, find_client(deal, contact)))
	client = frappe.get_doc(ORGANIZATION, deal.organization)
	customer = client.customer or (not client.is_person and firm_in_erp(client.name))
	if not customer:
		# The number of a second "Mary Shaw (2)" doesn't belong on a bill.
		plain = re.sub(r" \(\d+\)$", "", client.name)
		name = plain if frappe.db.exists(ORGANIZATION, plain) else client.name
		new = {"doctype": "Customer", "customer_name": name}
		new["customer_type"] = "Individual" if client.is_person else "Company"
		customer = frappe.get_doc(new).insert(ignore_permissions=True).name
	if client.customer != customer:
		client.db_set("customer", customer)
	if deal.erpnext_customer != customer:
		deal.db_set("erpnext_customer", customer)
	for doctype, name in [*(("Contact", row.contact) for row in deal.contacts), ("Address", client.address)]:
		record = name and frappe.get_doc(doctype, name)
		if record and not record.has_link("Customer", customer):
			record.append("links", {"link_doctype": "Customer", "link_name": customer})
			record.save(ignore_permissions=True)
	return customer


def firm_in_erp(name):
	"""The bookkeeper may have entered the firm already. A person of that name is somebody else."""
	firm = frappe.db.get_value("Customer", {"customer_name": name, "customer_type": ("!=", "Individual")})
	if firm and not frappe.db.exists(ORGANIZATION, {"customer": firm}):
		return firm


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
			order.customer = of_deal(frappe.get_doc(DEAL, deal))
			order.customer_name = frappe.db.get_value("Customer", order.customer, "customer_name")


def on_rename(customer, method, old, new, merge=False):
	"""The engine keeps the organization's link up to date. The CRM's own note of the customer is a mere text."""
	if both():
		frappe.db.set_value(DEAL, {"erpnext_customer": old}, "erpnext_customer", new)


def on_trash(customer, method):
	"""Or nobody could delete a customer who was made by mistake."""
	if both():
		frappe.db.set_value(ORGANIZATION, {"customer": customer.name}, "customer", None)
		frappe.db.set_value(DEAL, {"erpnext_customer": customer.name}, "erpnext_customer", None)


@frappe.whitelist()
def of_quotation(quotation: str) -> str | None:
	"""The page of a new order asks for the customer behind the quote."""
	quote = frappe.get_doc("Quotation", quotation)
	quote.check_permission("read")
	if quote.crm_deal:
		deal = frappe.get_doc(DEAL, quote.crm_deal)
		deal.check_permission("read")
		return of_deal(deal)
