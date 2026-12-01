import re

import frappe
from frappe import _
from frappe.utils import cint, escape_html, now_datetime, time_diff_in_seconds
from frappe.utils.nestedset import get_ancestors_of


def _setting(fieldname, default):
	value = frappe.db.get_single_value("Policy Settings", fieldname)
	return default if value in (None, "") else value


def own_employee(user=None):
	employee = frappe.db.get_value(
		"Employee",
		{"user_id": user or frappe.session.user, "status": "Active"},
		["name", "employee_name", "department"],
		as_dict=True,
	)
	if not employee:
		frappe.throw(_("No active Employee record is linked to your user."))
	return employee


def departments_of(department):
	"""The employee's department and every department above it, so a policy for a parent department reaches its sub-departments."""
	if not department:
		return set()
	return {department, *get_ancestors_of("Department", department)}


def policy_targets():
	targets = {}
	for row in frappe.get_all("Policy Department", filters={"parenttype": "Policy"}, fields=["parent", "department"]):
		targets.setdefault(row.parent, set()).add(row.department)
	return targets


def applies(policy, targets, department_set):
	return bool(policy.all_departments or (targets.get(policy.name, set()) & department_set))


def applicable_policies(department):
	"""Active policies this department must accept, oldest first."""
	policies = frappe.get_all(
		"Policy",
		filters={"is_active": 1},
		fields=["name", "title", "version", "all_departments", "effective_date", "description"],
		order_by="effective_date asc, creation asc",
	)
	targets = policy_targets()
	mine = departments_of(department)
	return [p for p in policies if applies(p, targets, mine)]


def accepted_versions(employee):
	rows = frappe.get_all(
		"Policy Acknowledgement",
		filters={"employee": employee, "status": "Accepted"},
		fields=["policy", "policy_version"],
	)
	return {(r.policy, cint(r.policy_version)) for r in rows}


def pending_policies(employee, department):
	done = accepted_versions(employee)
	return [p for p in applicable_policies(department) if (p.name, cint(p.version)) not in done]


def _get_ack(employee, policy, version):
	name = frappe.db.get_value(
		"Policy Acknowledgement", {"employee": employee, "policy": policy, "policy_version": version}, "name"
	)
	return frappe.get_doc("Policy Acknowledgement", name) if name else None


def _assigned_policy(employee, policy):
	pol = frappe.get_doc("Policy", policy)
	if not pol.is_active or not any(p.name == pol.name for p in applicable_policies(employee.department)):
		frappe.throw(_("This policy is not assigned to you."), frappe.PermissionError)
	return pol


@frappe.whitelist()
def get_my_policies():
	"""The logged-in employee's policies, with where they stand on each."""
	employee = own_employee()
	acks = {
		(r.policy, cint(r.policy_version)): r
		for r in frappe.get_all(
			"Policy Acknowledgement",
			filters={"employee": employee.name},
			fields=["policy", "policy_version", "status", "opened_on", "accepted_on"],
		)
	}
	rows = []
	for p in applicable_policies(employee.department):
		ack = acks.get((p.name, cint(p.version)))
		status = "Accepted" if ack and ack.status == "Accepted" else ("Opened" if ack else "Not opened")
		rows.append(
			{
				"name": p.name,
				"title": p.title,
				"version": p.version,
				"description": p.description or "",
				"effective_date": str(p.effective_date or ""),
				"status": status,
				"accepted_on": str(ack.accepted_on) if ack and ack.accepted_on else "",
				"view_url": "/api/method/performance_management.policies.api.view_policy?policy=" + p.name,
			}
		)
	return {
		"employee": employee.employee_name,
		"department": employee.department,
		"policies": rows,
		"pending": sum(1 for r in rows if r["status"] != "Accepted"),
		"min_seconds": cint(_setting("min_seconds_before_accept", 10)),
	}


@frappe.whitelist()
def view_policy(policy):
	"""Shows the policy PDF to an employee it is assigned to."""
	employee = own_employee()
	pol = _assigned_policy(employee, policy)
	file_name = frappe.db.get_value("File", {"file_url": pol.policy_file}, "name")
	if not file_name:
		frappe.throw(_("The policy file could not be found."))
	frappe.local.response.filename = "%s.pdf" % pol.title
	frappe.local.response.filecontent = frappe.get_doc("File", file_name).get_content()
	frappe.local.response.type = "pdf"


@frappe.whitelist(methods=["POST"])
def mark_opened(policy):
	"""Called when the employee opens a policy: the first time is kept."""
	employee = own_employee()
	pol = _assigned_policy(employee, policy)
	if not _get_ack(employee.name, pol.name, cint(pol.version)):
		frappe.get_doc(
			{
				"doctype": "Policy Acknowledgement",
				"employee": employee.name,
				"department": employee.department,
				"policy": pol.name,
				"policy_version": cint(pol.version),
				"status": "Opened",
				"opened_on": now_datetime(),
			}
		).insert(ignore_permissions=True)
	return {"ok": 1}


@frappe.whitelist(methods=["POST"])
def accept_policy(policy):
	employee = own_employee()
	pol = _assigned_policy(employee, policy)
	ack = _get_ack(employee.name, pol.name, cint(pol.version))
	if not ack or not ack.opened_on:
		frappe.throw(_("Please open and read the policy first."))

	just_accepted = False
	if ack.status != "Accepted":
		wait = cint(_setting("min_seconds_before_accept", 10)) - time_diff_in_seconds(now_datetime(), ack.opened_on)
		if wait > 0:
			frappe.throw(_("Please read the policy first. You can accept it in {0} seconds.").format(int(wait) + 1))
		ack.status = "Accepted"
		ack.accepted_on = now_datetime()
		ack.save(ignore_permissions=True)
		just_accepted = True

	pending = pending_policies(employee.name, employee.department)
	if just_accepted and not pending:
		_notify_hr(employee)
	return {"pending": len(pending), "all_done": not pending}


def _hr_recipients():
	emails = [e.strip() for e in re.split(r"[,;\n]+", _setting("notify_emails", "")) if e.strip()]
	if emails:
		return emails
	users = frappe.get_all("Has Role", filters={"role": "HR Manager", "parenttype": "User"}, pluck="parent")
	return frappe.get_all(
		"User",
		filters={"name": ["in", users or [""]], "enabled": 1, "user_type": "System User"},
		pluck="email",
	)


def _notify_hr(employee):
	"""Tells HR that the employee has read and accepted every policy assigned to them."""
	try:
		recipients = [r for r in _hr_recipients() if r]
		if not recipients:
			return
		done = accepted_versions(employee.name)
		rows = ""
		for p in applicable_policies(employee.department):
			if (p.name, cint(p.version)) in done:
				ack = _get_ack(employee.name, p.name, cint(p.version))
				rows += "<tr><td>{0}</td><td style='text-align:center'>{1}</td><td>{2}</td></tr>".format(
					escape_html(p.title), p.version, ack.accepted_on if ack else ""
				)
		message = (
			"<p><b>{name}</b> ({emp}, {dept}) has read and accepted all the company policies assigned to them.</p>"
			"<table border='1' cellpadding='6' style='border-collapse:collapse'>"
			"<tr><th>Policy</th><th>Version</th><th>Accepted on</th></tr>{rows}</table>"
		).format(name=escape_html(employee.employee_name), emp=employee.name, dept=escape_html(employee.department or "-"), rows=rows)
		frappe.sendmail(
			recipients=recipients,
			subject=_("{0} has accepted all policies").format(employee.employee_name),
			message=message,
			reference_doctype="Employee",
			reference_name=employee.name,
		)
	except Exception:
		# a mail problem must never stop the employee from finishing
		frappe.log_error(title="Policy acceptance email failed")
