import frappe
from frappe import _
from frappe.utils import cint

from performance_management.policies.api import _setting, pending_policies


def validate_policies_accepted(doc, method=None):
	"""Employee Checkin hook: no check-in until every policy assigned to the employee is accepted."""
	if not doc.is_new() or doc.get("device_id"):  # biometric devices push their own check-ins
		return
	if frappe.flags.in_import or frappe.flags.in_patch or frappe.flags.in_install:
		return
	if not cint(_setting("enforce_before_checkin", 1)):
		return
	if "System Manager" in frappe.get_roles():
		return

	employee = frappe.db.get_value("Employee", doc.employee, ["name", "department"], as_dict=True)
	if not employee:
		return
	pending = pending_policies(employee.name, employee.department)
	if pending:
		frappe.throw(
			_("You must read and accept {0} company policies before you can check in. Open {1}").format(
				len(pending), '<a href="/policies">/policies</a>'
			),
			title=_("Policies pending"),
		)
