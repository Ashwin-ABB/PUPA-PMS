import frappe
from frappe import _

from performance_management.pms_pages import HR_ROLES

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/sales-pms"
		raise frappe.Redirect
	if not set(HR_ROLES) & set(frappe.get_roles()):
		frappe.throw(_("This page is for HR only."), frappe.PermissionError)
	context.no_cache = 1
