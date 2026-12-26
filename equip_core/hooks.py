app_name = "equip_core"
app_title = "Embra"
app_publisher = "Embra Technologies"
app_description = "CRM and ERP, alone or together"
app_license = "gpl-3.0"

after_migrate = [
	# A backup says of which versions its data is.
	"equip_core.company.note_versions",
	"equip_core.brand.apply",
	"equip_core.clients.prepare",
]
extend_bootinfo = "equip_core.brand.boot"
extend_doctype_class = {
	"CRM Lead": "equip_core.clients.Inquiry",
	"Customer": "equip_core.customers.Account",
}
override_whitelisted_methods = {
	"frappe.apps.get_apps": "equip_core.brand.get_apps",
	"crm.fcrm.doctype.crm_deal.crm_deal.create_deal": "equip_core.clients.create_deal",
	"crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings.check_customer_for_quotation": "equip_core.customers.of_quotation",
}
doc_events = {
	"CRM Deal": {
		"before_insert": "equip_core.clients.on_new_deal",
		"on_update": ["equip_core.clients.on_deal", "equip_core.customers.on_deal"],
	},
	"CRM Organization": {
		"before_rename": "equip_core.customers.on_merge",
		"after_rename": "equip_core.clients.on_rename",
		"on_trash": "equip_core.clients.on_trash",
	},
	**dict.fromkeys(
		("CRM Deal Status", "CRM Lead Status"),
		dict.fromkeys(("on_update", "after_rename", "after_delete"), "equip_core.trade.on_stage"),
	),
	"Customer": {"after_rename": "equip_core.customers.on_rename"},
	"Sales Order": {"before_insert": "equip_core.customers.on_order"},
	"Web Form": {"validate": "equip_core.clients.on_web_form"},
}
get_website_user_home_page = "equip_core.brand.start_page"
after_request = "equip_core.brand.stay_here"
