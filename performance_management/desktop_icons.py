import frappe

# Desk icons shipped with the app. Each opens the Desk module named in module_name.
ICONS = [
	{"label": "HO PMS", "module_name": "HO Traffic Light"},
	{"label": "Sales PMS", "module_name": "Sales Traffic Light"},
]
APP = "performance_management"


def ensure_desktop_icons():
	"""Create or update the Desk icons. Runs after install and after each migrate.

	Only fields that exist on this Frappe version's Desktop Icon are set, so the
	function never fails on a field name it doesn't know.
	"""
	meta = frappe.get_meta("Desktop Icon")
	for spec in ICONS:
		if not frappe.db.exists("Module Def", spec["module_name"]):
			continue  # the module is created by ensure_modules before migrate
		values = {
			"label": spec["label"],
			"module_name": spec["module_name"],
			"app": APP,
			"icon_type": "Link",
			"link_type": "Module",
			"hidden": 0,
			"standard": 1,
		}
		values = {k: v for k, v in values.items() if meta.has_field(k)}
		name = frappe.db.get_value("Desktop Icon", {"label": spec["label"], "app": APP}, "name")
		try:
			if name:
				doc = frappe.get_doc("Desktop Icon", name)
				doc.update(values)
				doc.save(ignore_permissions=True)
			else:
				doc = frappe.get_doc({"doctype": "Desktop Icon", **values})
				doc.insert(ignore_permissions=True)
		except Exception:
			frappe.log_error(title="Desktop icon failed: " + spec["label"])
	frappe.db.commit()
