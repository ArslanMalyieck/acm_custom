import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
    filters = filters or {}

    columns = get_columns()
    data = get_data(filters)

    return columns, data


# ================================
# COLUMNS
# ================================
def get_columns():
    return [
        {"label": _("Supplier"), "fieldname": "supplier", "fieldtype": "Link", "options": "Supplier", "width": 200},
        {"label": _("Supplier Name"), "fieldname": "supplier_name", "fieldtype": "Data", "width": 220},
        {"label": _("Total Purchase"), "fieldname": "total_purchase", "fieldtype": "Currency", "width": 150},
        {"label": _("Total Payment"), "fieldname": "total_payment", "fieldtype": "Currency", "width": 150},
        {"label": _("Outstanding"), "fieldname": "outstanding", "fieldtype": "Currency", "width": 150},
    ]


# ================================
# DATA (STABLE VERSION)
# ================================
def get_data(filters):
    values = {
        "company": filters.get("company"),
        "report_date": filters.get("report_date"),
    }

    supplier_filter = ""
    if filters.get("supplier"):
        supplier_filter = "AND s.name = %(supplier)s"
        values["supplier"] = filters.get("supplier")

    data = frappe.db.sql(
        f"""
        SELECT
            s.name AS supplier,
            s.supplier_name,

            -- Purchase Invoices
            COALESCE(SUM(CASE 
                WHEN ple.voucher_type = 'Purchase Invoice'
                THEN ple.amount
                ELSE 0 END), 0) AS total_purchase,

            -- Payments (Payment Entry + Journal Entry)
            COALESCE(SUM(CASE 
                WHEN ple.voucher_type IN ('Payment Entry', 'Journal Entry')
                THEN ABS(ple.amount)
                ELSE 0 END), 0) AS total_payment,

            -- Final Outstanding
            COALESCE(SUM(ple.amount), 0) AS outstanding

        FROM `tabSupplier` s

        LEFT JOIN `tabPayment Ledger Entry` ple
            ON ple.party = s.name
            AND ple.party_type = 'Supplier'
            AND ple.company = %(company)s
            AND ple.posting_date <= %(report_date)s
            AND ple.delinked = 0

        WHERE 1=1
        {supplier_filter}

        GROUP BY s.name, s.supplier_name

        ORDER BY outstanding DESC
        """,
        values,
        as_dict=1,
    )

    # Clean values
    for d in data:
        d.total_purchase = flt(d.total_purchase)
        d.total_payment = flt(d.total_payment)
        d.outstanding = flt(d.outstanding)

    return data