import frappe
from frappe.utils import flt


def execute(filters=None):
    filters = filters or {}
    columns = get_columns()
    data = get_data(filters)
    return columns, data


# =========================
# Columns
# =========================
def get_columns():
    return [
        {"label": "Item Code", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 150},
        {"label": "Item Name", "fieldname": "item_name", "fieldtype": "Data", "width": 180},
        {"label": "Warehouse", "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 180},
        {"label": "Balance Qty", "fieldname": "qty", "fieldtype": "Float", "width": 120},
        {"label": "Valuation Rate", "fieldname": "valuation_rate", "fieldtype": "Currency", "width": 150},
        {"label": "Stock Value", "fieldname": "stock_value", "fieldtype": "Currency", "width": 150},
    ]


# =========================
# Data Logic
# =========================
def get_data(filters):
    conditions = ""
    values = {}

    if filters.get("company"):
        conditions += " AND sle.company = %(company)s"
        values["company"] = filters.get("company")

    if filters.get("to_date"):
        conditions += " AND sle.posting_date <= %(to_date)s"
        values["to_date"] = filters.get("to_date")

    if filters.get("warehouse"):
        conditions += " AND sle.warehouse = %(warehouse)s"
        values["warehouse"] = filters.get("warehouse")

    if filters.get("item_code"):
        conditions += " AND sle.item_code = %(item_code)s"
        values["item_code"] = filters.get("item_code")

    # =========================
    # MAIN QUERY
    # =========================
    data = frappe.db.sql(f"""
        SELECT 
            sle.item_code,
            i.item_name,
            sle.warehouse,

            -- latest qty
            (
                SELECT sle2.qty_after_transaction
                FROM `tabStock Ledger Entry` sle2
                WHERE sle2.item_code = sle.item_code
                AND sle2.warehouse = sle.warehouse
                AND sle2.is_cancelled = 0
                {" AND sle2.posting_date <= %(to_date)s" if filters.get("to_date") else ""}
                ORDER BY sle2.posting_date DESC, sle2.posting_time DESC, sle2.creation DESC
                LIMIT 1
            ) AS qty,

            -- latest valuation rate
            (
                SELECT sle3.valuation_rate
                FROM `tabStock Ledger Entry` sle3
                WHERE sle3.item_code = sle.item_code
                AND sle3.warehouse = sle.warehouse
                AND sle3.is_cancelled = 0
                {" AND sle3.posting_date <= %(to_date)s" if filters.get("to_date") else ""}
                ORDER BY sle3.posting_date DESC, sle3.posting_time DESC, sle3.creation DESC
                LIMIT 1
            ) AS valuation_rate

        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabItem` i ON i.name = sle.item_code
        WHERE sle.is_cancelled = 0
        {conditions}
        GROUP BY sle.item_code, sle.warehouse
    """, values, as_dict=1)

    # =========================
    # Clean Data (Remove Negative & Zero)
    # =========================
    clean_data = []
    total_value = 0

    for row in data:
        row.qty = flt(row.qty)
        row.valuation_rate = flt(row.valuation_rate)

        # ❌ Remove negative and zero stock
        if row.qty <= 0:
            continue

        row.stock_value = row.qty * row.valuation_rate
        total_value += row.stock_value

        clean_data.append(row)

    # =========================
    # Total Row
    # =========================
    clean_data.append({
        "item_code": "TOTAL",
        "item_name": "",
        "warehouse": "",
        "qty": "",
        "valuation_rate": "",
        "stock_value": total_value
    })

    return clean_data