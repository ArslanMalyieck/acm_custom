function acm_add_qr_button(frm, method) {
	frm.add_custom_button(__("Attach QR Code"), function () {
		frappe.call({
			method: method,
			args: { name: frm.doc.name },
			callback: function (r) {
				if (r.message) {
					frappe.msgprint(__("QR Code has been attached successfully."));
					frm.reload_doc();
				}
			},
		});
	});
}

frappe.ui.form.on("Sales Invoice", {
	refresh(frm) {
		acm_add_qr_button(frm, "acm_custom.overrides.sales_invoice.create_qr_code");
	},
});

frappe.ui.form.on("POS Invoice", {
	refresh(frm) {
		if (cint(frm.doc.docstatus) === 0 && !frm.doc.is_return) {
			frm.add_custom_button(
				__("Quotation"),
				function () {
					erpnext.utils.map_current_doc({
						method: "acm_custom.overrides.pos_invoice.make_sales_invoice",
						source_doctype: "Quotation",
						target: frm,
						setters: [
							{
								fieldtype: "Link",
								label: __("Customer"),
								options: "Customer",
								fieldname: "party_name",
								default: frm.doc.customer,
							},
						],
						get_query_filters: {
							docstatus: 1,
							status: ["!=", "Lost"],
							company: frm.doc.company,
						},
					});
				},
				__("Get Items From")
			);

			frm.add_custom_button(
				__("Delivery Note"),
				function () {
					erpnext.utils.map_current_doc({
						method: "acm_custom.overrides.pos_invoice.make_pos_invoice",
						source_doctype: "Delivery Note",
						target: frm,
						date_field: "posting_date",
						setters: {
							customer: frm.doc.customer || undefined,
						},
						get_query: function () {
							const filters = {
								docstatus: 1,
								company: frm.doc.company,
								is_return: 0,
							};
							if (frm.doc.customer) filters.customer = frm.doc.customer;
							return {
								query: "erpnext.controllers.queries.get_delivery_notes_to_be_billed",
								filters: filters,
							};
						},
					});
				},
				__("Get Items From")
			);
		}
		acm_add_qr_button(frm, "acm_custom.overrides.pos_invoice.create_qr_code");
	},
});

function acm_fetch_cost_price_and_calculate(item, frm, cdt, cdn) {
	frappe.call({
		method: "erpnext.stock.utils.get_stock_balance",
		args: {
			item_code: item.item_code,
			warehouse: item.warehouse,
			company: frm.doc.company,
		},
		callback: function (stock_balance) {
			if (stock_balance.message && stock_balance.message > 0) {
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
									"Stock Reconciliation",
								],
							],
						},
						fields: ["posting_date", "posting_time", "actual_qty", "valuation_rate"],
						order_by: "posting_date desc, posting_time desc",
						limit_page_length: 1,
					},
					callback: function (r) {
						if (r.message && r.message.length > 0 && r.message[0].valuation_rate > 0) {
							acm_set_cost_price_and_calculate(
								frm,
								item,
								cdt,
								cdn,
								r.message[0].valuation_rate
							);
						} else {
							acm_fetch_from_price_list_or_last_purchase(item, frm, cdt, cdn);
						}
					},
				});
			}
		},
	});
}

function acm_fetch_from_price_list_or_last_purchase(item, frm, cdt, cdn) {
	frappe.call({
		method: "frappe.client.get_list",
		args: {
			doctype: "Item Price",
			filters: { item_code: item.item_code, buying: 1 },
			fields: ["price_list_rate"],
			order_by: "creation desc",
			limit_page_length: 1,
		},
		callback: function (price_data) {
			if (price_data.message && price_data.message.length > 0) {
				acm_set_cost_price_and_calculate(
					frm,
					item,
					cdt,
					cdn,
					price_data.message[0].price_list_rate
				);
			} else {
				frappe.call({
					method: "frappe.client.get_value",
					args: {
						doctype: "Item",
						filters: { item_code: item.item_code },
						fieldname: "last_purchase_rate",
					},
					callback: function (last_purchase_data) {
						if (
							last_purchase_data.message &&
							last_purchase_data.message.last_purchase_rate > 0
						) {
							acm_set_cost_price_and_calculate(
								frm,
								item,
								cdt,
								cdn,
								last_purchase_data.message.last_purchase_rate
							);
						} else {
							frappe.msgprint(__("No cost price could be determined for this item."));
						}
					},
				});
			}
		},
	});
}

function acm_set_cost_price_and_calculate(frm, item, cdt, cdn, cost_price) {
	frappe.model.set_value(cdt, cdn, "cost_price", cost_price.toFixed(2));
	frappe.model.set_value(cdt, cdn, "profit", (item.rate - cost_price).toFixed(2));
	frappe.model.set_value(
		cdt,
		cdn,
		"profit_ratio",
		(((item.rate - cost_price) / cost_price) * 100).toFixed(2)
	);
	frm.refresh_field("items");
	acm_update_total_cost_price(frm);
}

function acm_update_total_cost_price(frm) {
	let total_cost_price = 0;
	(frm.doc.items || []).forEach(function (row) {
		if (row.cost_price && row.qty) {
			total_cost_price += row.cost_price * row.qty;
		}
	});
	frm.set_value("total_cost_price", total_cost_price.toFixed(2));
	frm.refresh_field("total_cost_price");
}

frappe.ui.form.on("POS Invoice Item", {
	item_code(frm, cdt, cdn) {
		const item = locals[cdt][cdn];
		if (!item.item_code) {
			frappe.msgprint(__("Please specify Item Code."));
			return;
		}
		if (!item.warehouse) {
			frappe.call({
				method: "frappe.client.get_value",
				args: {
					doctype: "Stock Settings",
					fieldname: "default_warehouse",
				},
				callback: function (r) {
					if (r.message && r.message.default_warehouse) {
						frappe.model.set_value(cdt, cdn, "warehouse", r.message.default_warehouse);
						acm_fetch_cost_price_and_calculate(item, frm, cdt, cdn);
					} else {
						frappe.msgprint(__("Default warehouse is not set in Stock Settings."));
					}
				},
			});
		} else {
			acm_fetch_cost_price_and_calculate(item, frm, cdt, cdn);
		}
	},

	rate(frm, cdt, cdn) {
		const item = locals[cdt][cdn];
		if (item.cost_price) {
			item.profit = (item.rate - item.cost_price).toFixed(2);
			item.profit_ratio = ((item.profit / item.cost_price) * 100).toFixed(2);
			frm.refresh_field("items");
		}
	},
});
