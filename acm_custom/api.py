import frappe
from frappe.utils import flt


RATE_DOCTYPES = {
	"Quotation": {
		"item_doctype": "Quotation Item",
		"date_field": "transaction_date",
		"time_field": "creation",
		"party_field": "party_name",
	},
	"Delivery Note": {
		"item_doctype": "Delivery Note Item",
		"date_field": "posting_date",
		"time_field": "posting_time",
		"party_field": "customer",
	},
	"Sales Invoice": {
		"item_doctype": "Sales Invoice Item",
		"date_field": "posting_date",
		"time_field": "posting_time",
		"party_field": "customer",
	},
	"POS Invoice": {
		"item_doctype": "POS Invoice Item",
		"date_field": "posting_date",
		"time_field": "posting_time",
		"party_field": "customer",
	},
	"Purchase Invoice": {
		"item_doctype": "Purchase Invoice Item",
		"date_field": "posting_date",
		"time_field": "posting_time",
		"party_field": "supplier",
	},
	"Purchase Receipt": {
		"item_doctype": "Purchase Receipt Item",
		"date_field": "posting_date",
		"time_field": "posting_time",
		"party_field": "supplier",
	},
}


@frappe.whitelist()
def get_item_rate_history(item_code, company=None, exclude_doctype=None, exclude_name=None, limit=4):
	if not item_code:
		return []

	try:
		limit = int(limit or 4)
	except (TypeError, ValueError):
		limit = 4
	limit = max(1, min(limit, 10))

	rows = []
	for parent_doctype, config in RATE_DOCTYPES.items():
		if not frappe.has_permission(parent_doctype, "read"):
			continue

		conditions = ["i.item_code = %s", "p.docstatus = 1", "i.parenttype = %s"]
		params = [item_code, parent_doctype]
		if company:
			conditions.append("p.company = %s")
			params.append(company)
		if exclude_doctype == parent_doctype and exclude_name and not str(exclude_name).startswith("new-"):
			conditions.append("p.name != %s")
			params.append(exclude_name)

		query = f"""
			SELECT
				p.name AS document,
				'{parent_doctype}' AS doctype,
				p.{config['date_field']} AS doc_date,
				p.{config['time_field']} AS doc_time,
				p.{config['party_field']} AS party,
				i.item_code,
				i.item_name,
				i.rate,
				i.qty,
				i.uom
			FROM `tab{config['item_doctype']}` i
			INNER JOIN `tab{parent_doctype}` p ON p.name = i.parent
			WHERE {' AND '.join(conditions)}
			ORDER BY p.{config['date_field']} DESC, p.{config['time_field']} DESC
			LIMIT %s
		"""
		params.append(limit)
		try:
			rows.extend(frappe.db.sql(query, params, as_dict=True))
		except Exception:
			frappe.log_error(title="Item Rate History Query Error")
			continue

	rows.sort(
		key=lambda row: (
			str(row.get("doc_date") or ""),
			str(row.get("doc_time") or ""),
		),
		reverse=True,
	)
	for row in rows[:limit]:
		row["rate"] = flt(row.get("rate"))
		row["qty"] = flt(row.get("qty"))
	return rows[:limit]
