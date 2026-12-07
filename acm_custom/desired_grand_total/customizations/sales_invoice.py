import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

def create_sales_invoice_custom_fields():
    custom_fields = {
        "Sales Invoice": [
            {
                "fieldname": "section_break_101",
                "fieldtype": "Section Break",
                "label": "Adjustment Fields",
                "insert_after": "total_taxes_and_charges",
                "reqd": 0,
            },
            {
                "fieldname": "desired_grand_total",
                "label": "Desired Grand Total",
                "fieldtype": "Currency",
                "insert_after": "section_break_101",  # Inserted after the section break
                "reqd": 0,
                "description": "Enter the desired grand total.",
                "precision": 2
            },
            {
                "fieldname": "column_break_101",
                "fieldtype": "Column Break",
                "insert_after": "desired_grand_total",  # Inserted after the desired grand total field
            },
            {
                "fieldname": "reduction_percent",
                "label": "Reduction Percent",
                "fieldtype": "Percent",
                "insert_after": "column_break_101",  # Inserted after the column break
                "reqd": 0,
                "description": "Reduction percentage based on desired grand total."
            },
        ],
        "Delivery Note":[

           {
                "fieldname": "custom_branch",
                "fieldtype": "Link",
                "label": "Branch",
                "options": "Branch",
                "insert_after": "customer_name",
                "reqd": 1
            },
            {
                "fieldname": "total_cost_price",
                "fieldtype": "Float",
                "label": "Total cost price",
                "insert_after": "total_net_weight",
                "reqd": 0,
            }

        ],
        "Quotation":[
            {
                "fieldname": "total_cost_price",
                "fieldtype": "Float",
                "label": "Total cost price",
                "insert_after": "total_net_weight",
                "reqd": 0,
            }

        ],
        "POS Invoice": [  # Reuse the same fields for POS Invoice
            {
                "fieldname": "section_break_101",
                "fieldtype": "Section Break",
                "label": "Adjustment Fields",
                "insert_after": "total_taxes_and_charges",
                "reqd": 0,
            },
            {
                "fieldname": "desired_grand_total",
                "label": "Desired Grand Total",
                "fieldtype": "Currency",
                "insert_after": "section_break_101",  # Inserted after the section break
                "reqd": 0,
                "description": "Enter the desired grand total.",
                "precision": 2
            },
            {
                "fieldname": "column_break_101",
                "fieldtype": "Column Break",
                "insert_after": "desired_grand_total",  # Inserted after the desired grand total field
            },
            {
                "fieldname": "reduction_percent",
                "label": "Reduction Percent",
                "fieldtype": "Percent",
                "insert_after": "column_break_101",  # Inserted after the column break
                "reqd": 0,
                "description": "Reduction percentage based on desired grand total."
            }
        ],
        "Delivery Note Item": [  # Adding custom fields in Delivery Note Item child table
             {
                "fieldname": "section_break_profit_ratio",
                "fieldtype": "Section Break",
                "label": "Profit Ratio",
                "insert_after": "description",
                "reqd": 0,
            },
            {
                "fieldname": "cost_price",
                "label": "Cost Price",
                "fieldtype": "Float",
                "insert_after": "section_break_profit_ratio",
                "description": "The cost price of the item before markup."
            },
            {
                "fieldname": "profit",
                "label": "Profit",
                "fieldtype": "Float",
                "insert_after": "cost_price",
                "description": "The profit amount calculated as selling price minus cost price."
            },
            {
                "fieldname": "profit_ratio",
                "label": "Profit Ratio",
                "fieldtype": "Float",
                "insert_after": "profit",
                "description": "The percentage profit calculated based on cost and selling price."
            }
        ],
         "Quotation Item": [  # Adding custom fields in Delivery Note Item child table
             {
                "fieldname": "section_break_profit_ratio",
                "fieldtype": "Section Break",
                "label": "Profit Ratio",
                "insert_after": "description",
                "reqd": 0,
            },
            {
                "fieldname": "cost_price",
                "label": "Cost Price",
                "fieldtype": "Float",
                "insert_after": "section_break_profit_ratio",
                "description": "The cost price of the quoted item before markup."
            },
            {
                "fieldname": "profit",
                "label": "Profit",
                "fieldtype": "Float",
                "insert_after": "cost_price",
                "description": "The profit amount for this item in the quotation."
            },
            {
                "fieldname": "profit_ratio",
                "label": "Profit Ratio",
                "fieldtype": "Float",
                "insert_after": "profit",
                "description": "The percentage of profit in relation to the cost price."
            }
        ]
    }
    create_custom_fields(custom_fields, ignore_validate=True)
