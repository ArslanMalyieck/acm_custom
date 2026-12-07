import frappe
from frappe.utils import flt

def execute(filters=None):
    if not filters:
        filters = {}

    columns = get_columns()
    data = get_data(filters)

    return columns, data

def get_columns():
    return [
        {"label": "Date", "fieldname": "posting_date", "fieldtype": "Date", "width": 120},
        {"label": "POS Profile", "fieldname": "pos_profile", "fieldtype": "Link", "options": "POS Profile", "width": 150},
        {"label": "Opening Balance (Cash)", "fieldname": "opening_cash", "fieldtype": "Currency", "width": 150},
        {"label": "Opening Balance (Bank)", "fieldname": "opening_bank", "fieldtype": "Currency", "width": 150},
        {"label": "Total Sales (Cash)", "fieldname": "cash_sales", "fieldtype": "Currency", "width": 150},
        {"label": "Total Sales (Bank)", "fieldname": "bank_sales", "fieldtype": "Currency", "width": 150},
        {"label": "Total Sales (Card)", "fieldname": "card_sales", "fieldtype": "Currency", "width": 150},
        {"label": "Total Deposits", "fieldname": "total_deposits", "fieldtype": "Currency", "width": 150},
        {"label": "Total Withdrawals", "fieldname": "total_withdrawals", "fieldtype": "Currency", "width": 150},
        {"label": "Closing Balance (Cash)", "fieldname": "closing_cash", "fieldtype": "Currency", "width": 150},
        {"label": "Closing Balance (Bank)", "fieldname": "closing_bank", "fieldtype": "Currency", "width": 150},
    ]

def get_data(filters):
    conditions = ""
    if filters.get("date"):
        conditions += f"AND si.posting_date = '{filters.get('date')}'"

    query = f"""
        SELECT 
            si.posting_date,
            si.pos_profile,
            (SELECT opening_balance FROM `tabPOS Opening Entry` WHERE pos_profile = si.pos_profile ORDER BY creation DESC LIMIT 1) AS opening_cash,
            (SELECT opening_balance FROM `tabPOS Opening Entry` WHERE pos_profile = si.pos_profile ORDER BY creation DESC LIMIT 1) AS opening_bank,
            SUM(CASE WHEN pm.mode_of_payment = 'Cash' THEN pm.amount ELSE 0 END) AS cash_sales,
            SUM(CASE WHEN pm.mode_of_payment = 'Bank' THEN pm.amount ELSE 0 END) AS bank_sales,
            SUM(CASE WHEN pm.mode_of_payment = 'Credit Card' THEN pm.amount ELSE 0 END) AS card_sales,
            (SELECT SUM(amount) FROM `tabGL Entry` WHERE account LIKE '%Cash%' AND posting_date = si.posting_date) AS total_deposits,
            (SELECT SUM(amount) FROM `tabGL Entry` WHERE account LIKE '%Withdrawals%' AND posting_date = si.posting_date) AS total_withdrawals,
            (SELECT SUM(balance) FROM `tabGL Entry` WHERE account LIKE '%Cash%' ORDER BY posting_date DESC LIMIT 1) AS closing_cash,
            (SELECT SUM(balance) FROM `tabGL Entry` WHERE account LIKE '%Bank%' ORDER BY posting_date DESC LIMIT 1) AS closing_bank
        FROM 
            `tabSales Invoice` si
        JOIN `tabSales Invoice Payment` pm ON si.name = pm.parent
        WHERE 
            si.is_pos = 1 {conditions}
        GROUP BY 
            si.posting_date, si.pos_profile;
    """

    data = frappe.db.sql(query, as_dict=True)
    return data
