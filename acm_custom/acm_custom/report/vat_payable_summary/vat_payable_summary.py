import frappe
from frappe.utils import flt


def execute(filters=None):
    filters = filters or {}

    columns = get_columns()
    data = []

    # ==============================
    # GET VAT ACCOUNTS
    # ==============================
    vat_accounts = get_vat_accounts(filters.get("company"))
    if not vat_accounts:
        frappe.throw("No Tax Accounts found for this company")

    filters["vat_accounts"] = tuple(vat_accounts)

    summary = {
        "sales_vat": 0,
        "purchase_vat": 0,
        "expense_vat": 0,
        "je_vat": 0,
        "invoice_count": 0
    }

    # ==============================
    # SALES (WITH POS FILTER)
    # ==============================
    sales = get_sales_vat(filters)

    for d in sales:
        summary["sales_vat"] += flt(d.vat_amount)
        summary["invoice_count"] += 1

        data.append({
            "voucher_type": "Sales Invoice",
            "voucher_no": d.voucher_no,
            "pos_profile": d.pos_profile,
            "vat_amount": d.vat_amount,
            "type": "Output"
        })

    # ==============================
    # PURCHASE
    # ==============================
    purchases = get_purchase_vat(filters)

    for d in purchases:
        summary["purchase_vat"] += flt(d.vat_amount)

        data.append({
            "voucher_type": "Purchase Invoice",
            "voucher_no": d.voucher_no,
            "vat_amount": d.vat_amount,
            "type": "Input"
        })

    # ==============================
    # EXPENSE CLAIM
    # ==============================
    expenses = get_expense_vat(filters)

    for d in expenses:
        summary["expense_vat"] += flt(d.vat_amount)

        data.append({
            "voucher_type": "Expense Claim",
            "voucher_no": d.voucher_no,
            "vat_amount": d.vat_amount,
            "type": "Input"
        })

    # ==============================
    # JOURNAL ENTRY
    # ==============================
    je = get_je_vat(filters)

    for d in je:
        summary["je_vat"] += flt(d.vat_amount)

        data.append({
            "voucher_type": "Journal Entry",
            "voucher_no": d.voucher_no,
            "vat_amount": d.vat_amount,
            "type": "Adjustment"
        })

    # ==============================
    # TOTAL CALCULATION
    # ==============================
    total_output = summary["sales_vat"]
    total_input = summary["purchase_vat"] + summary["expense_vat"]

    vat_payable = total_output - total_input + summary["je_vat"]

    # ==============================
    # SUMMARY
    # ==============================
    data.append({})
    data.append({"voucher_type": "Total Output VAT", "vat_amount": total_output})
    data.append({"voucher_type": "Total Input VAT", "vat_amount": total_input})
    data.append({"voucher_type": "Journal Adjustments", "vat_amount": summary["je_vat"]})
    data.append({"voucher_type": "VAT Payable", "vat_amount": vat_payable})
    data.append({"voucher_type": "Total Invoices", "vat_amount": summary["invoice_count"]})

    return columns, data


# =========================================================
# VAT ACCOUNT FETCH
# =========================================================
def get_vat_accounts(company):
    return frappe.get_all(
        "Account",
        filters={
            "company": company,
            "account_type": "Tax"
        },
        pluck="name"
    )


# =========================================================
# SALES VAT (WITH POS PROFILE FILTER)
# =========================================================
def get_sales_vat(filters):
    conditions = get_conditions(filters, "si")

    return frappe.db.sql(f"""
        SELECT
            si.name as voucher_no,
            si.pos_profile,
            SUM(gle.credit - gle.debit) as vat_amount
        FROM `tabGL Entry` gle
        JOIN `tabSales Invoice` si ON si.name = gle.voucher_no
        WHERE gle.account IN %(vat_accounts)s
        AND si.docstatus = 1
        AND gle.posting_date BETWEEN %(from_date)s AND %(to_date)s
        {conditions}
        GROUP BY si.name
    """, filters, as_dict=1)


# =========================================================
# PURCHASE VAT
# =========================================================
def get_purchase_vat(filters):
    return frappe.db.sql("""
        SELECT
            pi.name as voucher_no,
            SUM(gle.debit - gle.credit) as vat_amount
        FROM `tabGL Entry` gle
        JOIN `tabPurchase Invoice` pi ON pi.name = gle.voucher_no
        WHERE gle.account IN %(vat_accounts)s
        AND pi.docstatus = 1
        AND gle.posting_date BETWEEN %(from_date)s AND %(to_date)s
        GROUP BY pi.name
    """, filters, as_dict=1)


# =========================================================
# EXPENSE CLAIM VAT
# =========================================================
def get_expense_vat(filters):
    return frappe.db.sql("""
        SELECT
            ec.name as voucher_no,
            SUM(gle.debit - gle.credit) as vat_amount
        FROM `tabGL Entry` gle
        JOIN `tabExpense Claim` ec ON ec.name = gle.voucher_no
        WHERE gle.account IN %(vat_accounts)s
        AND ec.docstatus = 1
        AND gle.posting_date BETWEEN %(from_date)s AND %(to_date)s
        GROUP BY ec.name
    """, filters, as_dict=1)


# =========================================================
# JOURNAL ENTRY VAT
# =========================================================
def get_je_vat(filters):
    return frappe.db.sql("""
        SELECT
            je.name as voucher_no,
            SUM(gle.debit - gle.credit) as vat_amount
        FROM `tabGL Entry` gle
        JOIN `tabJournal Entry` je ON je.name = gle.voucher_no
        WHERE gle.account IN %(vat_accounts)s
        AND je.docstatus = 1
        AND gle.posting_date BETWEEN %(from_date)s AND %(to_date)s
        GROUP BY je.name
    """, filters, as_dict=1)


# =========================================================
# CONDITIONS (POS FILTER FIXED)
# =========================================================
def get_conditions(filters, alias):
    conditions = ""

    if filters.get("company"):
        conditions += f" AND {alias}.company = %(company)s"

    if filters.get("pos_profile"):
        conditions += f" AND ({alias}.pos_profile = %(pos_profile)s)"

    return conditions


# =========================================================
# COLUMNS
# =========================================================
def get_columns():
    return [
        {"label": "Voucher Type", "fieldname": "voucher_type", "width": 150},
        {"label": "Voucher No", "fieldname": "voucher_no", "width": 150},
        {"label": "POS Profile", "fieldname": "pos_profile", "width": 150},
        {"label": "Type", "fieldname": "type", "width": 120},
        {"label": "VAT Amount", "fieldname": "vat_amount", "fieldtype": "Currency", "width": 150},
    ]