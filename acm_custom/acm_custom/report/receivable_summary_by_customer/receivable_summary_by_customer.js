// Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
// For license information, please see license.txt

frappe.query_reports["Receivable Summary by Customer"] = {
	"filters": [
        {
            "fieldname": "company",
            "label": __("Company"),
            "fieldtype": "Link",
            "options": "Company",
            "default": frappe.defaults.get_user_default("Company"),
            "reqd": 1
        },
        {
            "fieldname": "report_date",
            "label": __("Report Date"),
            "fieldtype": "Date",
            "default": frappe.datetime.get_today(),
            "reqd": 1
        },
        {
            "fieldname": "customer",
            "label": __("Customer"),
            "fieldtype": "Link",
            "options": "Customer"
        }
    ],

    "onload": function(report) {
        // optional: you can do something on load
        console.log("Customer Receivable Summary Loaded");
    },

    "formatter": function(value, row, column, data, default_formatter) {
        // highlight overdue
        value = default_formatter(value, row, column, data);
        if (column.fieldname === "outstanding" && data.outstanding > 0) {
            value = `<span style="color:red; font-weight:bold;">${value}</span>`;
        }
        return value;
    }
};
