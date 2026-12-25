"""Our name and logos in the places where the engine shows its own, and what a browser may load. Change the
name or a logo here, then run: bench --site all migrate"""

import frappe
from frappe import apps

NAME = "Embra"
IMAGES = "/assets/equip_core/images"
LOGO = f"{IMAGES}/embra.png"  # no SVG, because mail programs do not show those
# What a customer buys, by the engine's name for it.
TOOLS = {"crm": "CRM", "erpnext": "ERP"}
RULE = "Content-Security-Policy"


def apply():
	"""Writes them into a company: when it is made, gets a second tool or is migrated."""
	website = {"app_name": NAME, "app_logo": LOGO, "favicon": LOGO, "splash_image": LOGO}
	settings = {
		"Website Settings": website | {"title_prefix": NAME, "footer_powered": NAME},
		"Navbar Settings": {"app_logo": LOGO},
		"System Settings": {"app_name": NAME, "disable_standard_email_footer": 1},
	}
	if "crm" in frappe.get_installed_apps():
		settings["FCRM Settings"] = {"brand_name": NAME, "brand_logo": LOGO, "favicon": LOGO}
	for doctype, values in settings.items():
		doc = frappe.get_doc(doctype).update(values)
		for link in doc.get("help_dropdown") or doc.get("dropdown_items") or []:
			# The makers' own help, forum, support and cloud pages. "About" stays and names them.
			if link.is_standard and (
				(link.route or "").startswith("http") or link.get("name1") == "login_to_fc"
			):
				link.hidden = 1
		doc.flags.ignore_mandatory = True  # what else is missing there is not our business
		doc.save()


def boot(bootinfo):
	for app in bootinfo.app_data:
		if tool := TOOLS.get(app["app_name"]):
			app.update(app_title=tool, app_logo_url=f"{IMAGES}/{tool.lower()}.svg")


@frappe.whitelist()
def get_apps() -> list[dict]:
	"""The engine's list of tools for the menu, with our names."""
	return [
		app | {"title": TOOLS[app["name"]], "logo": f"{IMAGES}/{TOOLS[app['name']].lower()}.svg"}
		for app in apps.get_apps()
		if app["name"] in TOOLS
	]


def start_page(user):
	"""Whoever may use the CRM starts there, everybody else where the engine thinks best."""
	return next(("crm" for app in apps.get_apps() if app["name"] == "crm"), None)


def stay_here(request, response):
	"""Forbids browsers to load, ask or send anything beyond this server. The CRM, for one, takes a script from
	its maker's server into every page, and whoever controls that script could read every record."""
	headers = frappe.local.response_headers
	# A form that a customer shows in its own website says which websites those are. Whatever else its author has
	# written behind them would loosen this rule.
	frames = (headers.get(RULE) or response.headers.get(RULE) or "frame-ancestors 'self'").partition(";")[0]
	# In development, live updates come from a port of their own.
	live = f"{request.host.partition(':')[0]}:{frappe.conf.socketio_port}"
	headers[RULE] = (
		"default-src 'self' 'unsafe-inline' 'unsafe-eval' data: blob:; "
		f"connect-src 'self' http://{live} ws://{live}; base-uri 'self'; form-action 'self'; {frames}"
	)
