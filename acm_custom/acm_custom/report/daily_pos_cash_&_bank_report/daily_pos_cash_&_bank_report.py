import frappe
from frappe.utils import flt, nowdate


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
    date = filters.get("date") or nowdate()
    conditions = ["si.is_pos = 1", "si.posting_date = %s", "si.docstatus = 1"]
    params = [date]

    if filters.get("pos_profile"):
        conditions.append("si.pos_profile = %s")
        params.append(filters.get("pos_profile"))

    if filters.get("company"):
        conditions.append("si.company = %s")
        params.append(filters.get("company"))

    query = """
        SELECT
            si.posting_date,
            si.pos_profile,
            (
                SELECT IFNULL(SUM(d.opening_amount), 0)
                FROM `tabPOS Opening Entry Detail` d
                INNER JOIN `tabMode of Payment` mop ON mop.name = d.mode_of_payment
                WHERE d.parent = (
                    SELECT poe.name
                    FROM `tabPOS Opening Entry` poe
                    WHERE poe.pos_profile = si.pos_profile
                        AND poe.docstatus = 1
                        AND poe.posting_date <= si.posting_date
                    ORDER BY poe.posting_date DESC, poe.creation DESC
                    LIMIT 1
                )
                AND mop.type = 'Cash'
            ) AS opening_cash,
            (
                SELECT IFNULL(SUM(d.opening_amount), 0)
                FROM `tabPOS Opening Entry Detail` d
                INNER JOIN `tabMode of Payment` mop ON mop.name = d.mode_of_payment
                WHERE d.parent = (
                    SELECT poe.name
                    FROM `tabPOS Opening Entry` poe
                    WHERE poe.pos_profile = si.pos_profile
                        AND poe.docstatus = 1
                        AND poe.posting_date <= si.posting_date
                    ORDER BY poe.posting_date DESC, poe.creation DESC
                    LIMIT 1
                )
                AND mop.type = 'Bank'
            ) AS opening_bank,
            SUM(CASE WHEN pm.type = 'Cash' THEN pm.amount ELSE 0 END) AS cash_sales,
            SUM(
                CASE
                    WHEN pm.type = 'Bank'
                        AND (pm.mode_of_payment LIKE '%%Card%%' OR pm.mode_of_payment LIKE '%%Credit%%')
                    THEN pm.amount ELSE 0
                END
            ) AS card_sales,
            SUM(
                CASE
                    WHEN pm.type = 'Bank'
                        AND NOT (pm.mode_of_payment LIKE '%%Card%%' OR pm.mode_of_payment LIKE '%%Credit%%')
                    THEN pm.amount ELSE 0
                END
            ) AS bank_sales,
            (
                SELECT IFNULL(SUM(gl.debit), 0)
                FROM `tabGL Entry` gl
                WHERE gl.posting_date = si.posting_date
                    AND gl.company = si.company
                    AND gl.is_cancelled = 0
                    AND (gl.account LIKE '%%Cash%%' OR gl.account LIKE '%%Bank%%')
            ) AS total_deposits,
            (
                SELECT IFNULL(SUM(gl.credit), 0)
                FROM `tabGL Entry` gl
                WHERE gl.posting_date = si.posting_date
                    AND gl.company = si.company
                    AND gl.is_cancelled = 0
                    AND (gl.account LIKE '%%Cash%%' OR gl.account LIKE '%%Bank%%')
            ) AS total_withdrawals,
            (
                SELECT IFNULL(SUM(gl.debit - gl.credit), 0)
                FROM `tabGL Entry` gl
                WHERE gl.posting_date <= si.posting_date
                    AND gl.company = si.company
                    AND gl.is_cancelled = 0
                    AND gl.account LIKE '%%Cash%%'
            ) AS closing_cash,
            (
                SELECT IFNULL(SUM(gl.debit - gl.credit), 0)
                FROM `tabGL Entry` gl
                WHERE gl.posting_date <= si.posting_date
                    AND gl.company = si.company
                    AND gl.is_cancelled = 0
                    AND gl.account LIKE '%%Bank%%'
            ) AS closing_bank
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Payment` pm
            ON pm.parent = si.name AND pm.parenttype = 'Sales Invoice'
        WHERE {conditions}
        GROUP BY si.posting_date, si.pos_profile
        ORDER BY si.posting_date DESC, si.pos_profile
    """.format(conditions=" AND ".join(conditions))

    return frappe.db.sql(query, params, as_dict=True)
