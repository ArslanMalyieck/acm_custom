frappe.ui.form.on('Sales Invoice', {
    desired_grand_total: function (frm) {
		// Fetch the conversion rate and the invoice currency
		let conversion_rate = frm.doc.conversion_rate || 1; // Default to 1 if no conversion rate is set
		let currency = frm.doc.currency || frappe.sys_defaults.currency; // Use default currency if not set

		// Fetch tax rate from the taxes table or set to 0 if no taxes
		let tax_rate = 0;
		if (frm.doc.taxes && frm.doc.taxes.length > 0) {
			frm.doc.taxes.forEach(tax => {
				if (tax.rate) {
					tax_rate += tax.rate / 100;
				}
			});
		}

		// Handle cases where tax_rate is zero
		if (tax_rate === 0) {
			frappe.msgprint(__('No taxes are applied or tax rate is zero. Calculation will proceed without taxes.'));
		}

		// Ensure there's a valid desired_grand_total
		if (frm.doc.desired_grand_total) {
			// Calculate the new net total in the base currency
			let new_net_total_base = tax_rate > 0 
				? frm.doc.desired_grand_total / (1 + tax_rate) 
				: frm.doc.desired_grand_total;

			// Convert the net total to the base currency
			let new_net_total = new_net_total_base / conversion_rate;

			// Calculate the original net total in the base currency
			let original_net_total_base = frm.doc.net_total; // Total before tax
			if (!original_net_total_base || original_net_total_base === 0) {
				frappe.msgprint(__('Please ensure the items total is set.'));
				return;
			}

			// Calculate the reduction percentage
			let reduction_percent = ((original_net_total_base - new_net_total) / original_net_total_base) * 100;

			// Update the reduction_percent field
			frm.set_value('reduction_percent', reduction_percent.toFixed(2));

			// Prompt for confirmation before proceeding
			frappe.confirm(
				__('The reduction percent is calculated as {0}%. Do you want to adjust item rates accordingly?', [reduction_percent.toFixed(2)]),
				function () {
					// If user confirms, adjust item prices proportionally
					frm.doc.items.forEach(item => {
						let original_rate = item.rate; // Original item rate in the invoice currency
						let new_rate = original_rate * (1 - reduction_percent / 100);
						frappe.model.set_value(item.doctype, item.name, 'rate', new_rate.toFixed(2));
					});

					frm.refresh_field('items');
					frappe.msgprint(__('Item rates have been updated successfully.'));
				},
				function () {
					// If user cancels, do nothing
					frappe.msgprint(__('No changes were made to item rates.'));
				}
			);
		}
	}
});
frappe.ui.form.on('Sales Invoice Item', {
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

// Unified function to fetch stock balance and FIFO rate
function fetch_cost_price_and_calculate(item, frm, cdt, cdn) {
    // frappe.msgprint(__('Item Code: {0}', [item.item_code]));
    // frappe.msgprint(__('Warehouse: {0}', [item.warehouse]));
    // frappe.msgprint(__('Company: {0}', [frm.doc.company]));

    frappe.call({
        method: "erpnext.stock.utils.get_stock_balance",
        args: {
            item_code: item.item_code,
            warehouse: item.warehouse,
            company: frm.doc.company,
        },
        callback: function(stock_balance) {
            if (stock_balance.message && stock_balance.message > 0) {
                // Fetch the most recent non-cancelled valuation rate from specific voucher types
                frappe.call({
                    method: "frappe.client.get_list",
                    args: {
                        doctype: "Stock Ledger Entry",
                        filters: {
                            item_code: item.item_code,
                            warehouse: item.warehouse,
                            company: frm.doc.company,
                            is_cancelled: 0, // Ensure the entry is not cancelled
                            voucher_type: ["in", ["Purchase Invoice", "Purchase Receipt", "Stock Entry"]],
                        },
                        fields: ["posting_date", "posting_time", "actual_qty", "valuation_rate"],
                        order_by: "posting_date desc, posting_time desc",
                        limit_page_length: 1, // Get the latest entry
                    },
                    callback: function(r) {
                        if (r.message && r.message.length > 0) {
                            const entry = r.message[0];
                            if (entry.valuation_rate > 0) {
                                frappe.model.set_value(cdt, cdn, 'cost_price', entry.valuation_rate.toFixed(2));
                                frappe.model.set_value(cdt, cdn, 'profit', (item.rate - entry.valuation_rate).toFixed(2));
                                frappe.model.set_value(cdt, cdn, 'profit_ratio', ((item.profit / entry.valuation_rate) * 100).toFixed(2));
                                frm.refresh_field("items");
                            }
                            //  else {
                            //     frappe.msgprint(__('Valuation rate is not available for this item.'));
                            // }
                        } 
                        // else {
                        //     frappe.msgprint(__('No Stock Ledger Entries found for this item with the specified criteria.'));
                        // }
                    },
                });
            } 
            // else {
            //     frappe.msgprint(__('Not enough stock available for this item.'));
            // }
        },
    });
}



// Function to calculate cost price based on FIFO
function calculate_cost_price(item, frm, fifo_entries, cdt, cdn) {
    let remaining_qty = item.qty;
    let total_cost = 0;

    fifo_entries.forEach(entry => {
        if (remaining_qty <= 0) return;

        const qty_to_use = Math.min(entry.actual_qty, remaining_qty);
        total_cost += qty_to_use * entry.valuation_rate;
        remaining_qty -= qty_to_use;
    });

    // if (remaining_qty === 0) {
        frappe.model.set_value(cdt, cdn, 'cost_price', (total_cost / item.qty).toFixed(2));
        frappe.model.set_value(cdt, cdn, 'profit', (item.rate - (total_cost / item.qty)).toFixed(2));
        frappe.model.set_value(cdt, cdn, 'profit_ratio', ((item.profit / item.cost_price) * 100).toFixed(2));
    // } else {
    //     frappe.msgprint(__('Insufficient stock to fulfill the quantity. Remaining: {0}', [remaining_qty]));
    // }
}
