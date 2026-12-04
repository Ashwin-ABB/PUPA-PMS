import frappe

# Only these roles can see every Employee Checkin. Everyone else sees only their own.
# (HR User is not included. Add it here if those users should see all check-ins too.)
FULL_ACCESS_ROLES = {"System Manager", "HR Manager"}


def _full_access(user):
	return user == "Administrator" or bool(FULL_ACCESS_ROLES & set(frappe.get_roles(user)))


def _own_employee(user):
	return frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")


def employee_checkin_condition(user=None):
	"""SQL condition that limits Employee Checkin lists, reports and searches to the user's own check-ins."""
	user = user or frappe.session.user
	if _full_access(user):
		return ""
	own = _own_employee(user)
	if not own:
		return "1 = 0"
	return "`tabEmployee Checkin`.`employee` = {0}".format(frappe.db.escape(own))


def employee_checkin_permission(doc, ptype=None, user=None):
	"""Opening, editing or creating a single check-in: only your own. Admin and HR Manager are unchanged."""
	user = user or frappe.session.user
	if _full_access(user):
		return None
	if ptype == "create" and doc.get("device_id"):
		return None  # check-ins pushed by a biometric device belong to the device's own user
	own = _own_employee(user)
	if own and doc.get("employee") == own:
		return None  # yours: the normal role permissions decide
	return False
