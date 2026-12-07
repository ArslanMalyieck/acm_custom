// Copyright (c) 2025, Frappe Technologies Pvt. Ltd. and contributors
// For license information, please see license.txt

frappe.query_reports["POS Profile Daily Report"] = {
	"filters": [
        {
            "fieldname": "company",
            "label": __("Company"),
            "fieldtype": "Link",
            "options": "Company",
            "reqd": 0
        },
		{
            "fieldname": "from_date",
            "label": __("From Date"),
            "fieldtype": "Date",
            "default": frappe.datetime.add_days(frappe.datetime.get_today(), -7),
            "reqd": 1
        },
        {
            "fieldname": "to_date",
            "label": __("To Date"),
            "fieldtype": "Date",
            "default": frappe.datetime.get_today(),
            "reqd": 1
        },
        {
            "fieldname": "pos_profile",
            "label": __("POS Profile"),
            "fieldtype": "Link",
            "options": "POS Profile",
            "reqd": 0
        }
	],
"onload": function(report) {
        report.page.add_inner_button(__('Refresh'), function() {
            report.refresh();
        });
    },
    "formatter": function(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        
        if (column.fieldname === "closing_cash" && data && data.closing_cash < 0) {
            value = `<span style='color:red;'>${value}</span>`;
        }
        if (column.fieldname === "closing_bank" && data && data.closing_bank < 0) {
            value = `<span style='color:red;'>${value}</span>`;
        }
        
        return value;
    }
};

