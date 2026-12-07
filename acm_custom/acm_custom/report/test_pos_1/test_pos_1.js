// // Copyright (c) 2025, Frappe Technologies Pvt. Ltd. and contributors
// // For license information, please see license.txt

// frappe.query_reports["Test POS 1"] = {
// 	"filters": [
//         {
//             "fieldname": "company",
//             "label": __("Company"),
//             "fieldtype": "Link",
//             "options": "Company",
//             "reqd": 1,
//             "default": frappe.defaults.get_user_default("Company")
//         },
//         {
//             "fieldname": "from_date",
//             "label": __("From Date"),
//             "fieldtype": "Date",
//             "reqd": 1,
//             "default": frappe.datetime.add_days(frappe.datetime.get_today(), -7)
//         },
//         {
//             "fieldname": "to_date",
//             "label": __("To Date"),
//             "fieldtype": "Date",
//             "reqd": 1,
//             "default": frappe.datetime.get_today()
//         }
//     ],
    
//     "onload": function(report) {
//         report.page.add_inner_button(__("Download Excel"), function() {
//             let filters = report.get_values();
//             frappe.call({
//                 method: "frappe.desk.query_report.export_query",
//                 args: {
//                     report_name: "Daily Financial Summary",
//                     file_format_type: "Excel",
//                     filters: filters
//                 }
//             });
//         });
//     }
// };
frappe.query_reports["Test POS 1"] = {
	"filters": [
        {
            "fieldname": "company",
            "label": __("Company"),
            "fieldtype": "Link",
            "options": "Company",
            "reqd": 1,
            "default": frappe.defaults.get_user_default("Company")
        },
        {
            "fieldname": "from_date",
            "label": __("From Date"),
            "fieldtype": "Date",
            "default": frappe.datetime.get_today()
        },
        {
            "fieldname": "to_date",
            "label": __("To Date"),
            "fieldtype": "Date",
            "default": frappe.datetime.get_today()
        },
        {
            "fieldname": "mode_of_payment",
            "label": __("Mode of Payment"),
            "fieldtype": "Link",
            "options": "Mode of Payment"
        },
        {
            "fieldname": "pos_profile",
            "label": __("POS Profile"),
            "fieldtype": "Link",
            "options": "POS Profile"
        },
        {
            "fieldname": "amount",
            "label": __("Amount Greater Than"),
            "fieldtype": "Float",
            "default": 0.0
        },
        //  {
        //     "fieldname": "created_on",
        //     "label": __("Created On"),
        //     "fieldtype": "Date",
        //     "default": frappe.datetime.get_today()
        // },
    ],

    // "onload": function(report) {
    //     report.page.add_inner_button(__("Download Excel"), function() {
    //         let filters = report.get_values();
    //         frappe.call({
    //             method: "frappe.desk.query_report.export_query",
    //             args: {
    //                 report_name: "Test POS 1",  // ✅ fixed the wrong report name
    //                 file_format_type: "Excel",
    //                 filters: filters
    //             }
    //         });
    //     });
    // }
    onload: function(report) {
        // report.page.add_inner_button(__("Download Excel"), function() {
        //             let filters = report.get_values();
        //             frappe.call({
        //                 method: "frappe.desk.query_report.export_query",
        //                 args: {
        //                     report_name: "Test POS 1",  // ✅ fixed the wrong report name
        //                     file_format_type: "Excel",
        //                     filters: filters
        //                 }
        //             });
        //         });
        // example: setting default POS Profile from a custom logic
        // frappe.call({
        //     method: "frappe.client.get_value",
        //     args: {
        //         doctype: "User",
        //         filters: { name: frappe.session.user },
        //         fieldname: "default_pos_profile"
        //     },
        //     callback: function(r) {
        //         if (r.message) {
        //             report.set_filter_value("pos_profile", r.message.default_pos_profile);
        //         }
        //     }
        // });
    }
};
