import frappe

HR_ROLES = ("HR Manager", "System Manager")


def has_hr_access():
	"""Shows the HO PMS and Sales PMS tiles only to HR (and admins)."""
	return bool(set(HR_ROLES) & set(frappe.get_roles()))
