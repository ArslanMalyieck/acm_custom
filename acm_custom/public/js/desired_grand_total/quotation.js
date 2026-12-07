frappe.ui.form.on("Quotation", {
	refresh: function(frm) {
        // console.log("Delivery Note Form Loaded");
    }
});
frappe.ui.form.on('Quotation Item', {
    item_code: function(frm, cdt, cdn) {
        const item = locals[cdt][cdn];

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
                            frappe.model.set_value(cdt, cdn, 'warehouse', r.message.default_warehouse);
                            fetch_cost_price_and_calculate(item, frm, cdt, cdn);
                        } else {
                            frappe.msgprint(__('Default warehouse is not set in Stock Settings.'));
                        }
                    },
                });
            } else {
                fetch_cost_price_and_calculate(item, frm, cdt, cdn);
            }
        } else {
            frappe.msgprint(__('Please specify Item Code.'));
        }
    },

    rate: function(frm, cdt, cdn) {
        const item = locals[cdt][cdn];
        if (item.cost_price) {
            item.profit = (item.rate - item.cost_price).toFixed(2);
            item.profit_ratio = ((item.profit / item.cost_price) * 100).toFixed(2);
            frm.refresh_field("items");
        }
    },
});

// Function to fetch stock balance and FIFO rate
function fetch_cost_price_and_calculate(item, frm, cdt, cdn) {
    frappe.call({
        method: "erpnext.stock.utils.get_stock_balance",
        args: {
            item_code: item.item_code,
            warehouse: item.warehouse,
            company: frm.doc.company,
        },
        callback: function(stock_balance) {
            if (stock_balance.message && stock_balance.message > 0) {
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
                            voucher_type: ["in", ["Purchase Invoice", "Purchase Receipt", "Stock Entry","Stock Reconciliation"]],
                        },
                        fields: ["posting_date", "posting_time", "actual_qty", "valuation_rate"],
                        order_by: "posting_date desc, posting_time desc",
                        limit_page_length: 1,
                    },
                    callback: function(r) {
                        if (r.message && r.message.length > 0 && r.message[0].valuation_rate > 0) {
                            const entry = r.message[0];
                            set_cost_price_and_calculate(frm, item, cdt, cdn, entry.valuation_rate);
                        } else {
                            // Fallback to item price list or last purchase rate
                            fetch_from_price_list_or_last_purchase(item, frm, cdt, cdn);
                        }
                    },
                });
            } 
			// else {
            //     frappe.msgprint(__('Not enough stock available for this item.'));
            // }
        },
    });
}

// Function to fetch cost price from price list or last purchase rate
function fetch_from_price_list_or_last_purchase(item, frm, cdt, cdn) {
    frappe.call({
        method: "frappe.client.get_list",
        args: {
            doctype: "Item Price",
            filters: {
                item_code: item.item_code,
                buying: 1,
            },
            fields: ["price_list_rate"],
            order_by: "creation desc",
            limit_page_length: 1,
        },
        callback: function(price_data) {
            if (price_data.message && price_data.message.length > 0) {
                const price_list_rate = price_data.message[0].price_list_rate;
                set_cost_price_and_calculate(frm, item, cdt, cdn, price_list_rate);
            } else {
                fetch_last_purchase_rate(item, frm, cdt, cdn);
            }
        },
    });
}

// Function to fetch last purchase rate
function fetch_last_purchase_rate(item, frm, cdt, cdn) {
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
            if (last_purchase_data.message && last_purchase_data.message.last_purchase_rate > 0) {
                set_cost_price_and_calculate(frm, item, cdt, cdn, last_purchase_data.message.last_purchase_rate);
            } else {
                frappe.msgprint(__('No cost price could be determined for this item.'));
            }
        },
    });
}

// Function to set cost price and calculate profit and profit ratio
function set_cost_price_and_calculate(frm, item, cdt, cdn, cost_price) {
    frappe.model.set_value(cdt, cdn, 'cost_price', cost_price.toFixed(2));
    frappe.model.set_value(cdt, cdn, 'profit', (item.rate - cost_price).toFixed(2));
    frappe.model.set_value(cdt, cdn, 'profit_ratio', ((item.rate - cost_price) / cost_price * 100).toFixed(2));
    frm.refresh_field("items");
    update_total_cost_price(frm);
}
function update_total_cost_price(frm) {
    let total_cost_price = 0.0;

    (frm.doc.items || []).forEach(row => {
        if (row.cost_price && row.qty) {
            total_cost_price += (row.cost_price * row.qty);
        }
    });

    frm.set_value("total_cost_price", total_cost_price.toFixed(2));
    frm.refresh_field("total_cost_price");
}