// Business Income Statement - filters + Excel/PDF toolbar buttons
frappe.query_reports["Business Income Statement"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			reqd: 1,
			default: frappe.datetime.month_start()
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			reqd: 1,
			default: frappe.datetime.get_today()
		},
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			reqd: 1,
			default: frappe.defaults.get_user_default("Company")
		},
		{
			fieldname: "period_type",
			label: __("Breakdown"),
			fieldtype: "Select",
			options: "\nDaily\nWeekly\nMonthly\nQuarterly",
			default: "Monthly",
			description: __("Period columns - Daily / Weekly / Monthly / Quarterly. Empty = single total.")
		},
		{
			fieldname: "sales_accounts",
			label: __("Sales Accounts (semicolon separated - blank = all Income accounts)"),
			fieldtype: "Data"
		},
		{
			fieldname: "indirect_expense_accounts",
			label: __("Indirect Expense Accounts (semicolon separated - blank = all remaining Expense accounts)"),
			fieldtype: "Data"
		}
	],

	onload: function (report) {
		if (!report || !report.page || report.page.__bis_export_added) return;
		report.page.__bis_export_added = true;

		var module_path =
			"business_financial_report.business_financial_report.report.business_income_statement.business_income_statement.";

		function current_filters() {
			return report.get_filter_values ? report.get_filter_values() : {};
		}

		function download(method) {
			var url =
				frappe.urllib.get_full_url("/api/method/" + module_path + method) +
				"?filters=" +
				encodeURIComponent(JSON.stringify(current_filters()));
			window.open(url);
		}

		report.page.add_inner_button(__("Excel"), function () {
			download("download_excel");
		});

		report.page.add_inner_button(__("PDF"), function () {
			download("download_pdf");
		});
	}
};
