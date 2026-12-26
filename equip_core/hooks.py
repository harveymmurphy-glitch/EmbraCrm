app_name = "equip_core"
app_title = "Embra"
app_publisher = "Embra Technologies"
app_description = "CRM and ERP, alone or together"
app_license = "gpl-3.0"

after_migrate = [
	# A backup says of which versions its data is.
	"equip_core.company.note_versions",
	"equip_core.brand.apply",
]
extend_bootinfo = "equip_core.brand.boot"
override_whitelisted_methods = {
	"frappe.apps.get_apps": "equip_core.brand.get_apps",
	"crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings.check_customer_for_quotation": "equip_core.customers.of_quotation",
}
doc_events = {
	"CRM Deal": {
		"before_insert": "equip_core.clients.find_client",
		"on_update": "equip_core.customers.on_deal",
	},
	"CRM Organization": {
		"after_insert": "equip_core.clients.note_new",
		"after_rename": "equip_core.clients.on_rename",
	},
	"Contact": {"after_insert": "equip_core.clients.note_new"},
	"Customer": {
		"after_rename": "equip_core.customers.on_rename",
		"on_trash": "equip_core.customers.on_trash",
	},
	"Quotation": {"validate": "equip_core.customers.on_quote"},
	"Sales Order": {"before_insert": "equip_core.customers.on_order"},
}
get_website_user_home_page = "equip_core.brand.start_page"
after_request = "equip_core.brand.stay_here"
