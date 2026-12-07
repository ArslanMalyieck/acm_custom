frappe.query_reports["Bank Account Summary"] = {
	"filters": [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			reqd: 1,
			default: frappe.defaults.get_user_default("Company")
		},
		{
			fieldname: "account",
			label: __("Bank Account Group"),
			fieldtype: "Link",
			options: "Account",
		}
	]
};
