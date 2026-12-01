import frappe
from frappe import _
from frappe.model.document import Document


class PolicyAcknowledgement(Document):
	def validate(self):
		existing = frappe.db.exists(
			"Policy Acknowledgement",
			{
				"employee": self.employee,
				"policy": self.policy,
				"policy_version": self.policy_version,
				"name": ["!=", self.name or ""],
			},
		)
		if existing:
			frappe.throw(_("{0} already has a record for this version of {1}: {2}").format(self.employee, self.policy, existing))
