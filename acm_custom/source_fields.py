import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


SOURCE_FIELDS = {
	"POS Invoice": [
		{
			"fieldname": "customer_tax_id",
			"label": "Customer Tax Id",
			"fieldtype": "Data",
			"insert_after": "customer_name",
			"fetch_from": "customer.tax_id",
			"allow_on_submit": 1,
			"ignore_user_permissions": 1,
			"in_filter": 1,
			"in_list_view": 1,
			"in_preview": 1,
			"in_standard_filter": 1,
			"allow_in_quick_entry": 1,
		},
		{
			"fieldname": "invoice_type",
			"label": "Invoice Type",
			"fieldtype": "Link",
			"options": "POS Invoice type",
			"insert_after": "return_against",
			"default": "Cash / نقدي",
			"fetch_if_empty": 1,
			"allow_on_submit": 1,
		},
		{
			"fieldname": "total_cost_price",
			"label": "Total cost price",
			"fieldtype": "Float",
			"insert_after": "base_net_total",
		},
	],
	"POS Invoice Item": [
		{
			"fieldname": "section_break_50fl",
			"label": "Cost / Profit",
			"fieldtype": "Section Break",
			"insert_after": "description",
		},
		{
			"fieldname": "cost_price",
			"label": "Cost Price",
			"fieldtype": "Float",
			"insert_after": "section_break_50fl",
		},
		{
			"fieldname": "profit",
			"label": "Profit",
			"fieldtype": "Float",
			"insert_after": "cost_price",
		},
		{
			"fieldname": "profit_ratio",
			"label": "Profit Ratio",
			"fieldtype": "Float",
			"insert_after": "profit",
		},
	],
	"Quotation": [
		{
			"fieldname": "internal_refrance",
			"label": "Internal Refrance",
			"fieldtype": "Data",
			"insert_after": "customer_name",
		}
	],
	"Stock Reconciliation Item": [
		{
			"fieldname": "item_cost_price",
			"label": "Item Cost Price",
			"fieldtype": "Data",
			"insert_after": "item_name",
			"fetch_from": "item_code.last_purchase_rate",
		}
	],
}


def ensure_fields():
	missing = {}
	for doctype, fields in SOURCE_FIELDS.items():
		meta = frappe.get_meta(doctype)
		to_create = [d for d in fields if not meta.get_field(d["fieldname"])]
		if to_create:
			missing[doctype] = to_create
	if missing:
		create_custom_fields(missing, update=True)
		frappe.clear_cache()
