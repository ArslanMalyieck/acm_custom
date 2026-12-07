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
        {"label": "Account", "fieldname": "account", "fieldtype": "Link", "options": "Account", "width": 260},
        {"label": "Opening Debit", "fieldname": "opening_debit", "fieldtype": "Currency", "width": 140},
        {"label": "Opening Credit", "fieldname": "opening_credit", "fieldtype": "Currency", "width": 140},
        {"label": "Debit", "fieldname": "debit", "fieldtype": "Currency", "width": 140},
        {"label": "Credit", "fieldname": "credit", "fieldtype": "Currency", "width": 140},
        {"label": "Closing Debit", "fieldname": "closing_debit", "fieldtype": "Currency", "width": 140},
        {"label": "Closing Credit", "fieldname": "closing_credit", "fieldtype": "Currency", "width": 140},
    ]


def get_accounts(filters):

    if filters.get("account"):
        return [filters.get("account")]

    return frappe.get_all(
        "Account",
        filters={
            "company": filters.get("company"),
            "account_type": ["in", ["Bank", "Cash"]],
            "is_group": 0
        },
        pluck="name"
    )


def get_data(filters):

    accounts = get_accounts(filters)

    if not accounts:
        return []

    data = []

    for account in accounts:

        opening = frappe.db.sql("""
            SELECT
                SUM(debit) as debit,
                SUM(credit) as credit
            FROM `tabGL Entry`
            WHERE account=%s
            AND company=%s
            AND posting_date < %s
            AND docstatus = 1
            AND is_cancelled = 0
        """, (account, filters.company, filters.from_date), as_dict=1)[0]

        period = frappe.db.sql("""
            SELECT
                SUM(debit) as debit,
                SUM(credit) as credit
            FROM `tabGL Entry`
            WHERE account=%s
            AND company=%s
            AND posting_date BETWEEN %s AND %s
            AND docstatus = 1
            AND is_cancelled = 0
        """, (account, filters.company, filters.from_date, filters.to_date), as_dict=1)[0]

        opening_debit = flt(opening.debit)
        opening_credit = flt(opening.credit)

        debit = flt(period.debit)
        credit = flt(period.credit)

        # Calculate real balances
        opening_balance = opening_debit - opening_credit
        period_balance = debit - credit
        closing_balance = opening_balance + period_balance

        # Convert closing balance into Dr / Cr
        closing_debit = closing_balance if closing_balance > 0 else 0
        closing_credit = abs(closing_balance) if closing_balance < 0 else 0

        data.append({
            "account": account,
            "opening_debit": opening_debit,
            "opening_credit": opening_credit,
            "debit": debit,
            "credit": credit,
            "closing_debit": closing_debit,
            "closing_credit": closing_credit
        })

    return data