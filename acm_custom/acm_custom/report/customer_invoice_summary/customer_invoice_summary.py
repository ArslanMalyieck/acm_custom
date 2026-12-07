"""
Customer Invoice Summary - Script Report
==========================================

Customer-wise: invoice count, Net Total, VAT/Tax Amount, Grand Total for
01-01-2025 to 31-12-2025 (default, overridable). Return invoices (is_return=1)
are included in the same aggregation — ERPNext stores their amounts as
negative, so they net (plus/minus) automatically against normal invoices
without any special-case logic.

Place this file at:
  <your_app>/<your_app>/<module>/report/customer_invoice_summary/customer_invoice_summary.py
"""

import frappe
from frappe import _
from frappe.utils import flt, cint, getdate


def execute(filters=None):
	filters = frappe._dict(filters or {})
	validate_filters(filters)

	data = get_data(filters)
	columns = get_columns()
	summary = get_report_summary(data)

	return columns, data, None, None, summary


def validate_filters(filters):
	if not filters.get("company"):
		frappe.throw(_("Company is mandatory"))
	if not filters.get("from_date"):
		filters.from_date = "2025-01-01"
	if not filters.get("to_date"):
		filters.to_date = "2025-12-31"
	if getdate(filters.from_date) > getdate(filters.to_date):
		frappe.throw(_("From Date cannot be greater than To Date"))


def get_conditions(filters):
	conditions = (
		" AND si.company = %(company)s"
		" AND si.posting_date >= %(from_date)s"
		" AND si.posting_date <= %(to_date)s"
	)
	values = {
		"company": filters.company,
		"from_date": filters.from_date,
		"to_date": filters.to_date,
	}

	if filters.get("customer"):
		conditions += " AND si.customer = %(customer)s"
		values["customer"] = filters.customer

	if filters.get("customer_group"):
		conditions += " AND si.customer_group = %(customer_group)s"
		values["customer_group"] = filters.customer_group

	if filters.get("territory"):
		conditions += " AND si.territory = %(territory)s"
		values["territory"] = filters.territory

	return conditions, values


def get_data(filters):
	conditions, values = get_conditions(filters)

	# NOTE: no "is_return" filter here on purpose — return invoices carry
	# negative base_net_total / base_grand_total in ERPNext, so including
	# them in the same SUM() nets them against normal invoices automatically.
	rows = frappe.db.sql(f"""
		SELECT
			si.customer                     AS customer,
			si.customer_name                AS customer_name,
			SUM(CASE WHEN si.is_return = 0 THEN 1 ELSE 0 END) AS invoice_count,
			SUM(CASE WHEN si.is_return = 1 THEN 1 ELSE 0 END) AS return_count,
			SUM(si.base_net_total)           AS net_total,
			SUM(si.total_taxes_and_charges)  AS vat_amount,
			SUM(si.base_grand_total)         AS grand_total,
			MAX(si.posting_date)             AS last_invoice_date
		FROM `tabSales Invoice` si
		WHERE si.docstatus = 1 {conditions}
		GROUP BY si.customer
		ORDER BY grand_total DESC
	""", values, as_dict=1)

	return rows


def get_columns():
	return [
		{"label": _("Customer"), "fieldname": "customer", "fieldtype": "Link",
			"options": "Customer", "width": 180},
		{"label": _("Customer Name"), "fieldname": "customer_name", "fieldtype": "Data", "width": 180},
		{"label": _("Invoices"), "fieldname": "invoice_count", "fieldtype": "Int", "width": 90},
		{"label": _("Returns"), "fieldname": "return_count", "fieldtype": "Int", "width": 90},
		{"label": _("Net Total"), "fieldname": "net_total", "fieldtype": "Currency", "width": 150},
		{"label": _("VAT Amount"), "fieldname": "vat_amount", "fieldtype": "Currency", "width": 140},
		{"label": _("Grand Total"), "fieldname": "grand_total", "fieldtype": "Currency", "width": 150},
		{"label": _("Last Invoice Date"), "fieldname": "last_invoice_date", "fieldtype": "Date", "width": 130},
	]


def get_report_summary(data):
	total_invoices = sum(cint(d.invoice_count) for d in data)
	total_returns = sum(cint(d.return_count) for d in data)
	total_net = sum(flt(d.net_total) for d in data)
	total_vat = sum(flt(d.vat_amount) for d in data)
	total_grand = sum(flt(d.grand_total) for d in data)

	return [
		{"value": total_invoices, "label": _("Total Invoices"), "datatype": "Int"},
		{"value": total_returns, "label": _("Total Returns"), "datatype": "Int"},
		{"value": total_net, "label": _("Total Net Total"), "datatype": "Currency"},
		{"value": total_vat, "label": _("Total VAT Amount"), "datatype": "Currency"},
		{"value": total_grand, "label": _("Total Grand Total (Net of Returns)"), "datatype": "Currency", "indicator": "Green"},
		{"value": len(data), "label": _("Active Customers"), "datatype": "Int"},
	]