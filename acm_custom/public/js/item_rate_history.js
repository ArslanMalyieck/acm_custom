(function () {
	const RATE_HISTORY_DOCTYPES = [
		"Quotation",
		"Delivery Note",
		"Sales Invoice",
		"POS Invoice",
		"Purchase Invoice",
		"Purchase Receipt",
	];
	const RATE_HISTORY_CHILD_DOCTYPES = [
		"Quotation Item",
		"Delivery Note Item",
		"Sales Invoice Item",
		"POS Invoice Item",
		"Purchase Invoice Item",
		"Purchase Receipt Item",
	];

	function escapeHtml(value) {
		return frappe.utils.escape_html(String(value ?? ""));
	}

	function formatRate(value) {
		if (value === null || value === undefined || value === "") return "";
		try {
			return format_number(value);
		} catch (e) {
			return String(value);
		}
	}

	function showRateHistory(frm, row) {
		if (!row || !row.item_code) {
			frappe.msgprint(__("Please select an item row first."));
			return;
		}

		frappe.call({
			method: "acm_custom.api.get_item_rate_history",
			args: {
				item_code: row.item_code,
				company: frm.doc.company,
				exclude_doctype: frm.doc.doctype,
				exclude_name: frm.doc.name,
				limit: 4,
			},
			freeze: true,
			callback: function (r) {
				const rows = Array.isArray(r.message) ? r.message : [];
				let html = "";
				if (!rows.length) {
					html = `<p class="text-muted">${escapeHtml(__("No previous rate history found for this item."))}</p>`;
				} else {
					html = `
						<table class="table table-bordered table-condensed">
							<thead>
								<tr>
									<th>${escapeHtml(__("Date"))}</th>
									<th>${escapeHtml(__("Document Type"))}</th>
									<th>${escapeHtml(__("Document"))}</th>
									<th>${escapeHtml(__("Party"))}</th>
									<th class="text-right">${escapeHtml(__("Rate"))}</th>
									<th class="text-right">${escapeHtml(__("Qty"))}</th>
									<th>${escapeHtml(__("UOM"))}</th>
								</tr>
							</thead>
							<tbody>
								${rows
									.map(
										(history) => `
											<tr>
												<td>${escapeHtml(frappe.datetime.str_to_user(history.doc_date) || "")}</td>
												<td>${escapeHtml(history.doctype || "")}</td>
												<td>${escapeHtml(history.document || "")}</td>
												<td>${escapeHtml(history.party || "")}</td>
												<td class="text-right">${escapeHtml(formatRate(history.rate))}</td>
												<td class="text-right">${escapeHtml(formatRate(history.qty))}</td>
												<td>${escapeHtml(history.uom || "")}</td>
											</tr>`
									)
									.join("")}
							</tbody>
						</table>`;
				}

				const dialog = new frappe.ui.Dialog({
					title: `${__("Rate History")} — ${escapeHtml(row.item_code)}`,
					size: "large",
					fields: [{ fieldtype: "HTML", fieldname: "rate_history_html" }],
				});
				dialog.fields_dict.rate_history_html.$wrapper.html(html);
				dialog.show();
			},
		});
	}

	function addGridButton(frm) {
		const grid = frm.fields_dict.items && frm.fields_dict.items.grid;
		if (!grid) return;
		const label = __("Rate History");
		if (grid.custom_buttons && grid.custom_buttons[label]) return;

		grid.add_custom_button(label, function () {
			const selected = grid.get_selected_children();
			let row = selected[0];
			if (!row) {
				const rows = (frm.doc.items || []).filter((item) => item.item_code);
				row = rows[rows.length - 1];
			}
			showRateHistory(frm, row);
		}, "top");
	}

	function addFormButton(frm) {
		const label = __("Rate History");
		if (frm.custom_buttons && frm.custom_buttons[label]) return;
		frm.add_custom_button(label, function () {
			const grid = frm.fields_dict.items && frm.fields_dict.items.grid;
			const selected = grid ? grid.get_selected_children() : [];
			let row = selected[0];
			if (!row) {
				const rows = (frm.doc.items || []).filter((item) => item.item_code);
				row = rows[rows.length - 1];
			}
			showRateHistory(frm, row);
		});
	}

	function addRowButton(frm, cdt, cdn) {
		const grid = frm.fields_dict.items && frm.fields_dict.items.grid;
		const gridRow = grid && grid.grid_rows_by_docname && grid.grid_rows_by_docname[cdn];
		const field = gridRow && gridRow.grid_form && gridRow.grid_form.fields_dict.rate;
		if (!field || !field.$wrapper) return;
		if (field.$wrapper.find(".acm-rate-history-btn").length) return;

		$("<button type='button' class='btn btn-xs btn-default acm-rate-history-btn'></button>")
			.text(__("Rate History"))
			.appendTo(field.$wrapper)
			.on("click", function (event) {
				event.preventDefault();
				event.stopPropagation();
				showRateHistory(frm, locals[cdt] && locals[cdt][cdn]);
			});
	}

	RATE_HISTORY_DOCTYPES.forEach(function (doctype) {
		frappe.ui.form.on(doctype, {
			refresh: function (frm) {
				addGridButton(frm);
				addFormButton(frm);
			},
		});
	});

	RATE_HISTORY_CHILD_DOCTYPES.forEach(function (doctype) {
		frappe.ui.form.on(doctype, {
			form_render: function (frm, cdt, cdn) {
				addRowButton(frm, cdt, cdn);
			},
		});
	});
})();
