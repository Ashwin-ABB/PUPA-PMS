app_name = "performance_management"
app_title = "Performance Management"
app_publisher = "Pupa"
app_description = "KRA, KPI, PTS, ratings and traffic light scoring for staff performance"
app_email = "admin@example.com"
app_license = "mit"
required_apps = ["frappe", "hrms"]

after_install = "performance_management.install.ensure_defaults"
after_migrate = ["performance_management.install.ensure_defaults"]
before_migrate = ["performance_management.install.ensure_modules"]

# makes get_print_data() available to the coloured Sales Traffic Light print formats
jinja = {"methods": ["performance_management.sales_traffic_light.traffic_light.get_print_data"]}

# no check-in until every policy assigned to the employee is accepted
doc_events = {
	"Employee Checkin": {"validate": "performance_management.policies.checkin.validate_policies_accepted"},
}

# Employee Checkin: each employee sees only their own; System Manager and HR Manager see all
permission_query_conditions = {
	"Employee Checkin": "performance_management.permissions.employee_checkin_condition",
}

# Tiles on the home grid (one per workspace). Shown only to HR.
add_to_apps_screen = [
	{
		"name": "ho_pms",
		"logo": "/assets/performance_management/images/ho-pms.png",
		"title": "HO PMS",
		"route": "/desk/ho-pms",
		"has_permission": "performance_management.apps_screen.has_hr_access",
	},
	{
		"name": "sales_pms",
		"logo": "/assets/performance_management/images/sales-pms.png",
		"title": "Sales PMS",
		"route": "/desk/sales-pms",
		"has_permission": "performance_management.apps_screen.has_hr_access",
	},
]
