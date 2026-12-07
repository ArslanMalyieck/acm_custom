frappe.query_reports["Account Hierarchy Explorer"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1,
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.year_start(),
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
		{
			fieldname: "parent_account",
			label: __("Parent / Group Account (optional)"),
			fieldtype: "Link",
			options: "Account",
			get_query: function () {
				var company = frappe.query_report.get_filter_value("company");
				return {
					filters: { company: company, is_group: 1 },
				};
			},
		},
		{
			fieldname: "accounts",
			label: __("Specific Account(s) (optional)"),
			fieldtype: "MultiSelectList",
			get_data: function (txt) {
				return frappe.call({
					method:
						"erpnext.accounts.report.account_hierarchy_explorer.account_hierarchy_explorer.get_accounts_for_multiselect",
					args: {
						doctype: "Account",
						txt: txt,
						filters: {
							company: frappe.query_report.get_filter_value("company"),
							parent_account: frappe.query_report.get_filter_value("parent_account"),
						},
					},
				}).then((r) => (r.message || []).map((v) => ({ value: v, description: "" })));
			},
		},
	],

	// Tree mode: koi extra cascading filter nahi chahiye - user khud row expand
	// karke agli hierarchy level dekh sakta hai, chahe filter mein kuch select ho ya na ho.
	tree: true,
	name_field: "account",
	parent_field: "parent_account",
	initial_depth: 1,

	formatter: function (value, row, column, data, default_formatter) {
		if (column.fieldname === "account" && data && data.account) {
			let company = frappe.query_report.get_filter_value("company");
			let from_date = frappe.query_report.get_filter_value("from_date");
			let to_date = frappe.query_report.get_filter_value("to_date");

			// Note: default_formatter ko yahan call NAHI kar rahe - warna wo khud
			// Account form ka <a> bana deta hai aur nested links ki wajah se
			// click Account form par chala jata hai, General Ledger par nahi.
			return `<a href="#" onclick="event.preventDefault(); event.stopPropagation();
				frappe.set_route('query-report', 'General Ledger', {
					company: '${company}',
					account: '${data.account}',
					from_date: '${from_date}',
					to_date: '${to_date}'
				});">${data.account}</a>`;
		}

		return default_formatter(value, row, column, data);
	},
};