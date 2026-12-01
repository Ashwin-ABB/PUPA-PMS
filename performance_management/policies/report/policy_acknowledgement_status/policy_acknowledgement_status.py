import frappe
from frappe import _
from frappe.utils import cint
from frappe.utils.nestedset import get_descendants_of

from performance_management.policies.api import applies, departments_of, policy_targets


def execute(filters=None):
	filters = frappe._dict(filters or {})

	emp_filters = {"status": "Active"}
	if filters.department:
		emp_filters["department"] = ["in", [filters.department, *get_descendants_of("Department", filters.department)]]
	employees = frappe.get_all("Employee", filters=emp_filters, fields=["name", "employee_name", "department"], order_by="employee_name asc")

	policy_filters = {"is_active": 1}
	if filters.policy:
		policy_filters["name"] = filters.policy
	policies = frappe.get_all("Policy", filters=policy_filters, fields=["name", "title", "version", "all_departments"], order_by="title asc")
	targets = policy_targets()

	acks = {
		(r.employee, r.policy, cint(r.policy_version)): r
		for r in frappe.get_all(
			"Policy Acknowledgement",
			fields=["employee", "policy", "policy_version", "status", "opened_on", "accepted_on"],
		)
	}

	data = []
	counts = {"Accepted": 0, "Opened": 0, "Pending": 0}
	for emp in employees:
		mine = departments_of(emp.department)
		for policy in policies:
			if not applies(policy, targets, mine):
				continue
			ack = acks.get((emp.name, policy.name, cint(policy.version)))
			status = "Accepted" if ack and ack.status == "Accepted" else ("Opened" if ack else "Pending")
			if filters.status == "Pending" and status == "Accepted":
				continue
			if filters.status == "Accepted" and status != "Accepted":
				continue
			counts[status] += 1
			data.append(
				{
					"employee": emp.name,
					"employee_name": emp.employee_name,
					"department": emp.department,
					"policy": policy.title,
					"version": policy.version,
					"status": status,
					"opened_on": ack.opened_on if ack else None,
					"accepted_on": ack.accepted_on if ack else None,
				}
			)

	summary = [
		{"value": counts["Accepted"], "label": _("Accepted"), "datatype": "Int", "indicator": "Green"},
		{"value": counts["Opened"], "label": _("Opened, not accepted"), "datatype": "Int", "indicator": "Orange"},
		{"value": counts["Pending"], "label": _("Not opened"), "datatype": "Int", "indicator": "Red"},
	]
	return get_columns(), data, None, None, summary


def get_columns():
	def col(fieldname, label, fieldtype="Data", width=120, **kw):
		return {"fieldname": fieldname, "label": label, "fieldtype": fieldtype, "width": width, **kw}

	return [
		col("employee", _("Emp Code"), "Link", 100, options="Employee"),
		col("employee_name", _("Employee Name"), width=170),
		col("department", _("Department"), "Link", 150, options="Department"),
		col("policy", _("Policy"), width=220),
		col("version", _("Version"), "Int", 70),
		col("status", _("Status"), width=90),
		col("opened_on", _("Opened On"), "Datetime", 150),
		col("accepted_on", _("Accepted On"), "Datetime", 150),
	]
