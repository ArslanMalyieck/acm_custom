# Copyright (c) 2026
# License: GNU GPL v3

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate


def execute(filters=None):
    filters = frappe._dict(filters or {})

    if not filters.get("company"):
        filters.company = frappe.db.get_single_value("Global Defaults", "default_company")

    if not filters.get("report_date"):
        filters.report_date = nowdate()

    columns = get_columns()
    data = get_data(filters)

    return columns, data


def get_columns():

    return [
        {
            "label": _("Customer"),
            "fieldname": "party",
            "fieldtype": "Link",
            "options": "Customer",
            "width": 200,
        },
        {
            "label": _("Customer Name"),
            "fieldname": "customer_name",
            "fieldtype": "Data",
            "width": 220,
        },
        {
            "label": _("Invoiced Amount"),
            "fieldname": "invoiced",
            "fieldtype": "Currency",
            "width": 150,
        },
        {
            "label": _("Paid Amount"),
            "fieldname": "paid",
            "fieldtype": "Currency",
            "width": 150,
        },
        {
            "label": _("Credit Note"),
            "fieldname": "credit_note",
            "fieldtype": "Currency",
            "width": 150,
        },
        {
            "label": _("Outstanding Amount"),
            "fieldname": "outstanding",
            "fieldtype": "Currency",
            "width": 150,
        },
        {
            "label": _("Currency"),
            "fieldname": "currency",
            "fieldtype": "Link",
            "options": "Currency",
            "width": 90,
        },
    ]


def get_data(filters):

    company_currency = frappe.get_cached_value(
        "Company", filters.company, "default_currency"
    )

    conditions = " WHERE ple.company = %(company)s "
    conditions += " AND ple.posting_date <= %(report_date)s "

    if filters.get("customer"):
        conditions += " AND ple.party = %(customer)s "

    # fetch receivable accounts
    receivable_accounts = frappe.get_all(
        "Account",
        filters={"company": filters.company, "account_type": "Receivable"},
        pluck="name",
    )

    if not receivable_accounts:
        return []

    conditions += " AND ple.account IN %(accounts)s "

    query = f"""
        SELECT
            ple.party,

            SUM(
                CASE
                    WHEN ple.amount > 0
                    THEN ple.amount
                    ELSE 0
                END
            ) as invoiced,

            SUM(
                CASE
                    WHEN ple.amount < 0
                    AND ple.voucher_type IN ('Payment Entry','Journal Entry')
                    THEN ABS(ple.amount)
                    ELSE 0
                END
            ) as paid,

            SUM(
                CASE
                    WHEN ple.amount < 0
                    AND ple.voucher_type = 'Sales Invoice'
                    THEN ABS(ple.amount)
                    ELSE 0
                END
            ) as credit_note,

            SUM(ple.amount) as outstanding

        FROM `tabPayment Ledger Entry` ple

        {conditions}

        GROUP BY ple.party
        ORDER BY ple.party
    """

    data = frappe.db.sql(
        query,
        {
            "company": filters.company,
            "report_date": filters.report_date,
            "customer": filters.get("customer"),
            "accounts": tuple(receivable_accounts),
        },
        as_dict=True,
    )

    # add customer names
    customers = [d.party for d in data]

    if customers:
        customer_details = frappe.get_all(
            "Customer",
            filters={"name": ["in", customers]},
            fields=["name", "customer_name"],
        )

        customer_map = {d.name: d.customer_name for d in customer_details}

        for row in data:
            row.customer_name = customer_map.get(row.party)
            row.currency = company_currency

            row.invoiced = flt(row.invoiced)
            row.paid = flt(row.paid)
            row.credit_note = flt(row.credit_note)
            row.outstanding = flt(row.outstanding)

    return data