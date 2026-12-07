// frappe.ui.form.on("Delivery Note", {
// 	refresh: function(frm) {
//         // console.log("Delivery Note Form Loaded");
//     }
// });
// frappe.ui.form.on('Delivery Note Item', {
//     item_code: function(frm, cdt, cdn) {
//         const item = locals[cdt][cdn];

//         if (item.item_code) {
//             // Ensure warehouse is set
//             if (!item.warehouse) {
//                 frappe.call({
//                     method: "frappe.client.get_value",
//                     args: {
//                         doctype: "Stock Settings",
//                         fieldname: "default_warehouse",
//                     },
//                     callback: function(r) {
//                         if (r.message && r.message.default_warehouse) {
//                             frappe.model.set_value(cdt, cdn, 'warehouse', r.message.default_warehouse);
//                             fetch_cost_price_and_calculate(item, frm, cdt, cdn);
//                         } else {
//                             frappe.msgprint(__('Default warehouse is not set in Stock Settings.'));
//                         }
//                     },
//                 });
//             } else {
//                 fetch_cost_price_and_calculate(item, frm, cdt, cdn);
//             }
//         } else {
//             frappe.msgprint(__('Please specify Item Code.'));
//         }
//     },

//     rate: function(frm, cdt, cdn) {
//         const item = locals[cdt][cdn];
//         if (item.cost_price) {
//             item.profit = (item.rate - item.cost_price).toFixed(2);
//             item.profit_ratio = ((item.profit / item.cost_price) * 100).toFixed(2);
//             frm.refresh_field("items");
//         }
//     },
// });

// // Function to fetch stock balance and FIFO rate
// function fetch_cost_price_and_calculate(item, frm, cdt, cdn) {
//     frappe.call({
//         method: "erpnext.stock.utils.get_stock_balance",
//         args: {
//             item_code: item.item_code,
//             warehouse: item.warehouse,
//             company: frm.doc.company,
//         },
//         callback: function(stock_balance) {
//             if (stock_balance.message && stock_balance.message > 0) {
//                 // Fetch valuation rate from Stock Ledger Entry
//                 frappe.call({
//                     method: "frappe.client.get_list",
//                     args: {
//                         doctype: "Stock Ledger Entry",
//                         filters: {
//                             item_code: item.item_code,
//                             warehouse: item.warehouse,
//                             company: frm.doc.company,
//                             is_cancelled: 0,
//                             voucher_type: ["in", ["Purchase Invoice", "Purchase Receipt", "Stock Entry","Stock Reconciliation"]],
//                         },
//                         fields: ["posting_date", "posting_time", "actual_qty", "valuation_rate"],
//                         order_by: "posting_date desc, posting_time desc",
//                         limit_page_length: 1,
//                     },
//                     callback: function(r) {
//                         if (r.message && r.message.length > 0 && r.message[0].valuation_rate > 0) {
//                             const entry = r.message[0];
//                             set_cost_price_and_calculate(frm, item, cdt, cdn, entry.valuation_rate);
//                         } else {
//                             // Fallback to item price list or last purchase rate
//                             fetch_from_price_list_or_last_purchase(item, frm, cdt, cdn);
//                         }
//                     },
//                 });
//             } 
// 			// else {
//             //     frappe.msgprint(__('Not enough stock available for this item.'));
//             // }
//         },
//     });
// }

// // Function to fetch cost price from price list or last purchase rate
// function fetch_from_price_list_or_last_purchase(item, frm, cdt, cdn) {
//     frappe.call({
//         method: "frappe.client.get_list",
//         args: {
//             doctype: "Item Price",
//             filters: {
//                 item_code: item.item_code,
//                 buying: 1,
//             },
//             fields: ["price_list_rate"],
//             order_by: "creation desc",
//             limit_page_length: 1,
//         },
//         callback: function(price_data) {
//             if (price_data.message && price_data.message.length > 0) {
//                 const price_list_rate = price_data.message[0].price_list_rate;
//                 set_cost_price_and_calculate(frm, item, cdt, cdn, price_list_rate);
//             } else {
//                 fetch_last_purchase_rate(item, frm, cdt, cdn);
//             }
//         },
//     });
// }

// // Function to fetch last purchase rate
// function fetch_last_purchase_rate(item, frm, cdt, cdn) {
//     frappe.call({
//         method: "frappe.client.get_value",
//         args: {
//             doctype: "Item",
//             filters: {
//                 item_code: item.item_code,
//             },
//             fieldname: "last_purchase_rate",
//         },
//         callback: function(last_purchase_data) {
//             if (last_purchase_data.message && last_purchase_data.message.last_purchase_rate > 0) {
//                 set_cost_price_and_calculate(frm, item, cdt, cdn, last_purchase_data.message.last_purchase_rate);
//             } else {
//                 frappe.msgprint(__('No cost price could be determined for this item.'));
//             }
//         },
//     });
// }

// // Function to set cost price and calculate profit and profit ratio
// function set_cost_price_and_calculate(frm, item, cdt, cdn, cost_price) {
//     frappe.model.set_value(cdt, cdn, 'cost_price', cost_price.toFixed(2));
//     frappe.model.set_value(cdt, cdn, 'profit', (item.rate - cost_price).toFixed(2));
//     frappe.model.set_value(cdt, cdn, 'profit_ratio', ((item.rate - cost_price) / cost_price * 100).toFixed(2));
//     frm.refresh_field("items");
//     update_total_cost_price(frm);
// }
// function update_total_cost_price(frm) {
//     let total_cost_price = 0.0;

//     (frm.doc.items || []).forEach(row => {
//         if (row.cost_price && row.qty) {
//             total_cost_price += (row.cost_price * row.qty);
//         }
//     });

//     frm.set_value("total_cost_price", total_cost_price.toFixed(2));
//     frm.refresh_field("total_cost_price");
// }
frappe.ui.form.on("Delivery Note", {

    refresh: function(frm) {
        // console.log("Delivery Note Form Loaded");

        // Apply branch COGS account when opening existing document
        if (frm.doc.custom_branch) {
            set_branch_cogs_accounts(frm);
        }
    },

    custom_branch: function(frm) {
        // Branch changed -> update COGS account for all item rows
        set_branch_cogs_accounts(frm);
    }
});


frappe.ui.form.on("Delivery Note Item", {

    item_code: function(frm, cdt, cdn) {

        const item = locals[cdt][cdn];

        // ---------------------------------------------------------
        // BRANCH BASED COGS ACCOUNT
        // ---------------------------------------------------------

        set_branch_cogs_account_for_row(frm, cdt, cdn);


        // ---------------------------------------------------------
        // EXISTING COST PRICE LOGIC
        // ---------------------------------------------------------

        if (item.item_code) {

            // Ensure warehouse is set
            if (!item.warehouse) {

                frappe.call({
                    method: "frappe.client.get_value",
                    args: {
                        doctype: "Stock Settings",
                        fieldname: "default_warehouse",
                    },

                    callback: function(r) {

                        if (r.message && r.message.default_warehouse) {

                            frappe.model.set_value(
                                cdt,
                                cdn,
                                "warehouse",
                                r.message.default_warehouse
                            );

                            fetch_cost_price_and_calculate(
                                item,
                                frm,
                                cdt,
                                cdn
                            );

                        } else {

                            frappe.msgprint(
                                __("Default warehouse is not set in Stock Settings.")
                            );

                        }
                    },
                });

            } else {

                fetch_cost_price_and_calculate(
                    item,
                    frm,
                    cdt,
                    cdn
                );
            }

        } else {

            frappe.msgprint(
                __("Please specify Item Code.")
            );
        }
    },


    rate: function(frm, cdt, cdn) {

        const item = locals[cdt][cdn];

        if (item.cost_price) {

            item.profit = (
                item.rate - item.cost_price
            ).toFixed(2);

            item.profit_ratio = (
                (item.profit / item.cost_price) * 100
            ).toFixed(2);

            frm.refresh_field("items");
        }
    },


    items_add: function(frm, cdt, cdn) {

        // If a new row is added and branch is already selected,
        // apply branch COGS account when item is available.
        set_branch_cogs_account_for_row(frm, cdt, cdn);
    }
});


// ================================================================
// BRANCH → COGS ACCOUNT MAPPING
// ================================================================

function get_branch_cogs_account(branch) {

    if (!branch) {
        return null;
    }

    const branch_cogs_map = {

        "acm khaims":
            "Cost of Goods Sold Alsafwa Khamis - ACM",

        "acm tabuk":
            "Cost of Goods Sold Alsafwa Tabuk - ACM",

        "acm jeddah kilo6":
            "Cost of Goods Sold Alsafwa Jeddah - ACM",

        "acm dammam":
            "Cost of Goods Sold Alsafwa Dammam - ACM",

        "acm riyadh":
            "Cost of Goods Sold Alsafwa Riyadh - ACM",

        "acm store":
            "Cost of Goods Sold ACM Store - ACM",

        "acm shop":
            "Cost of Goods Sold ACM Shop - ACM"
    };

    return branch_cogs_map[
        branch.trim().toLowerCase()
    ] || null;
}


// ================================================================
// SET COGS FOR ALL ITEMS
// ================================================================

function set_branch_cogs_accounts(frm) {

    if (!frm.doc.custom_branch) {
        return;
    }

    const cogs_account = get_branch_cogs_account(
        frm.doc.custom_branch
    );

    if (!cogs_account) {

        frappe.msgprint(
            __("No COGS account is mapped for Branch: {0}", [
                frm.doc.custom_branch
            ])
        );

        return;
    }

    (frm.doc.items || []).forEach(function(row) {

        if (row.item_code) {

            frappe.model.set_value(
                row.doctype,
                row.name,
                "expense_account",
                cogs_account
            );
        }
    });

    frm.refresh_field("items");
}


// ================================================================
// SET COGS FOR ONE ITEM ROW
// ================================================================

function set_branch_cogs_account_for_row(frm, cdt, cdn) {

    if (!frm.doc.custom_branch) {
        return;
    }

    const cogs_account = get_branch_cogs_account(
        frm.doc.custom_branch
    );

    if (!cogs_account) {
        return;
    }

    const row = locals[cdt][cdn];

    if (row && row.item_code) {

        frappe.model.set_value(
            cdt,
            cdn,
            "expense_account",
            cogs_account
        );
    }
}


// ================================================================
// FETCH STOCK BALANCE AND FIFO RATE
// ================================================================

function fetch_cost_price_and_calculate(
    item,
    frm,
    cdt,
    cdn
) {

    frappe.call({

        method: "erpnext.stock.utils.get_stock_balance",

        args: {
            item_code: item.item_code,
            warehouse: item.warehouse,
            company: frm.doc.company,
        },

        callback: function(stock_balance) {

            if (
                stock_balance.message &&
                stock_balance.message > 0
            ) {

                // Fetch valuation rate from Stock Ledger Entry

                frappe.call({

                    method: "frappe.client.get_list",

                    args: {
                        doctype: "Stock Ledger Entry",

                        filters: {
                            item_code: item.item_code,
                            warehouse: item.warehouse,
                            company: frm.doc.company,
                            is_cancelled: 0,

                            voucher_type: [
                                "in",
                                [
                                    "Purchase Invoice",
                                    "Purchase Receipt",
                                    "Stock Entry",
                                    "Stock Reconciliation"
                                ]
                            ],
                        },

                        fields: [
                            "posting_date",
                            "posting_time",
                            "actual_qty",
                            "valuation_rate"
                        ],

                        order_by:
                            "posting_date desc, posting_time desc",

                        limit_page_length: 1,
                    },

                    callback: function(r) {

                        if (
                            r.message &&
                            r.message.length > 0 &&
                            r.message[0].valuation_rate > 0
                        ) {

                            const entry = r.message[0];

                            set_cost_price_and_calculate(
                                frm,
                                item,
                                cdt,
                                cdn,
                                entry.valuation_rate
                            );

                        } else {

                            // Fallback to Item Price
                            // or Last Purchase Rate

                            fetch_from_price_list_or_last_purchase(
                                item,
                                frm,
                                cdt,
                                cdn
                            );
                        }
                    },
                });
            }

            // else {
            //     frappe.msgprint(
            //         __('Not enough stock available for this item.')
            //     );
            // }
        },
    });
}


// ================================================================
// FETCH COST FROM ITEM PRICE
// ================================================================

function fetch_from_price_list_or_last_purchase(
    item,
    frm,
    cdt,
    cdn
) {

    frappe.call({

        method: "frappe.client.get_list",

        args: {

            doctype: "Item Price",

            filters: {
                item_code: item.item_code,
                buying: 1,
            },

            fields: [
                "price_list_rate"
            ],

            order_by: "creation desc",

            limit_page_length: 1,
        },

        callback: function(price_data) {

            if (
                price_data.message &&
                price_data.message.length > 0
            ) {

                const price_list_rate =
                    price_data.message[0].price_list_rate;

                set_cost_price_and_calculate(
                    frm,
                    item,
                    cdt,
                    cdn,
                    price_list_rate
                );

            } else {

                fetch_last_purchase_rate(
                    item,
                    frm,
                    cdt,
                    cdn
                );
            }
        },
    });
}


// ================================================================
// FETCH LAST PURCHASE RATE
// ================================================================

function fetch_last_purchase_rate(
    item,
    frm,
    cdt,
    cdn
) {

    frappe.call({

        method: "frappe.client.get_value",

        args: {

            doctype: "Item",

            filters: {
                item_code: item.item_code,
            },

            fieldname: "last_purchase_rate",
        },

        callback: function(last_purchase_data) {

            if (
                last_purchase_data.message &&
                last_purchase_data.message.last_purchase_rate > 0
            ) {

                set_cost_price_and_calculate(
                    frm,
                    item,
                    cdt,
                    cdn,
                    last_purchase_data.message.last_purchase_rate
                );

            } else {

                frappe.msgprint(
                    __("No cost price could be determined for this item.")
                );
            }
        },
    });
}


// ================================================================
// SET COST PRICE + PROFIT
// ================================================================

function set_cost_price_and_calculate(
    frm,
    item,
    cdt,
    cdn,
    cost_price
) {

    frappe.model.set_value(
        cdt,
        cdn,
        "cost_price",
        cost_price.toFixed(2)
    );

    frappe.model.set_value(
        cdt,
        cdn,
        "profit",
        (item.rate - cost_price).toFixed(2)
    );

    frappe.model.set_value(
        cdt,
        cdn,
        "profit_ratio",
        (
            (item.rate - cost_price) /
            cost_price *
            100
        ).toFixed(2)
    );

    frm.refresh_field("items");

    update_total_cost_price(frm);
}


// ================================================================
// TOTAL COST PRICE
// ================================================================

function update_total_cost_price(frm) {

    let total_cost_price = 0.0;

    (frm.doc.items || []).forEach(function(row) {

        if (row.cost_price && row.qty) {

            total_cost_price +=
                row.cost_price * row.qty;
        }
    });

    frm.set_value(
        "total_cost_price",
        total_cost_price.toFixed(2)
    );

    frm.refresh_field("total_cost_price");
}