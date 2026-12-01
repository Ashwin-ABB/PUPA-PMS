import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class Policy(Document):
	def validate(self):
		if self.policy_file and not self.policy_file.lower().endswith(".pdf"):
			frappe.throw(_("Please upload the policy as a PDF file."))
		if not self.all_departments and not self.departments:
			frappe.throw(_("Tick All Departments, or add at least one department."))
		if not self.is_new() and self.has_value_changed("policy_file"):
			# a new file is a new version: everyone has to read and accept it again
			self.version = cint(self.version) + 1
