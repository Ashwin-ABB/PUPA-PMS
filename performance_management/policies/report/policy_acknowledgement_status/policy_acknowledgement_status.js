frappe.query_reports["Policy Acknowledgement Status"] = {
	filters: [
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department" },
		{ fieldname: "policy", label: __("Policy"), fieldtype: "Link", options: "Policy" },
		{ fieldname: "status", label: __("Show"), fieldtype: "Select", options: "\nPending\nAccepted" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "status" && data) {
			const colours = { Accepted: ["#bbf7d0", "#166534"], Opened: ["#fef08a", "#854d0e"], Pending: ["#fecaca", "#991b1b"] };
			const c = colours[data.status];
			if (c) {
				return '<div style="text-align:center;font-weight:600;background:' + c[0] + ";color:" + c[1] + ';">' + value + "</div>";
			}
		}
		return value;
	},
};
