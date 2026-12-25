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
override_whitelisted_methods = {"frappe.apps.get_apps": "equip_core.brand.get_apps"}
get_website_user_home_page = "equip_core.brand.start_page"
after_request = "equip_core.brand.stay_here"
