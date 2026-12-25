app_name = "equip_core"
app_title = "Equip Core"
app_publisher = "Equip Core"
app_description = "CRM and ERP for equipment companies"
app_license = "gpl-3.0"

required_apps = ["erpnext", "india_compliance"]

# A backup says of which versions its data is.
after_migrate = "equip_core.company.note_versions"
