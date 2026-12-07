import frappe
from frappe.utils import flt

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data




def get_columns():
    """Define report columns."""
    return [
        {
  "label": "POS Profile",
  "fieldname": "pos_profile",
  "fieldtype": "Link",
  "options": "POS Profile",
  "width": 150
},
        {"label": "Account Name", "fieldname": "account_name", "fieldtype": "Data", "width": 200},
        {
  "label": "Mode of Payment",
  "fieldname": "mode_of_payment",
  "fieldtype": "Link",
  "options": "Mode of Payment",
  "width": 150
},
        {"label": "Opening Balance", "fieldname": "opening_balance", "fieldtype": "Currency", "width": 120},
        {"label": "Sales", "fieldname": "sales", "fieldtype": "Currency", "width": 120},
        {"label": "VAT Amount", "fieldname": "vat_amount", "fieldtype": "Currency", "width": 120},  # New column
        {"label": "Payments", "fieldname": "payments", "fieldtype": "Currency", "width": 120},
        {"label": "Closing Balance", "fieldname": "closing_balance", "fieldtype": "Currency", "width": 120}
    ]

# def get_data(filters):
#     """Fetch and structure the report data."""
#     data = []
    
#     pos_profiles = frappe.get_all("POS Profile", fields=["name"])
    
#     for profile in pos_profiles:
#         # Fetch linked accounts for this profile
#         accounts = get_linked_payment_accounts(profile["name"])
#         sales_account = get_sales_account(profile["name"])
        
#         for account in accounts:
#             mode_of_payment = account["mode_of_payment"]
#             account_name = account["account"]

#             # Fetch balances
#             opening_balance = get_opening_balance(account_name, filters)
#             sales = get_sales_amount( filters, profile["name"],mode_of_payment) if sales_account else 0.0
#             payments = get_payments_received(account_name, filters, mode_of_payment, profile["name"])

#             # Calculate closing balance
#             closing_balance = opening_balance + sales - payments

#             row = {
#                 "pos_profile": profile["name"],
#                 "account_name": account_name,
#                 "mode_of_payment": mode_of_payment,
#                 "opening_balance": opening_balance,
#                 "sales": sales,
#                 "payments": payments,
#                 "closing_balance": closing_balance
#             }
#             data.append(row)

#     return data
# def get_data(filters):

    """Fetch and structure the report data."""
    data = []
    
    pos_profiles = frappe.get_all("POS Profile", fields=["name"])
    
    for profile in pos_profiles:
        accounts = get_linked_payment_accounts(profile["name"])
        sales_account = get_sales_account(profile["name"])
        
        for account in accounts:
            mode_of_payment = account["mode_of_payment"]
            account_name = account["account"]

            opening_balance = get_opening_balance(account_name, filters)
            sales = get_sales_amount(filters, profile["name"], mode_of_payment) if sales_account else 0.0
            payments, vat_amount = get_payments_received(account_name, filters, mode_of_payment, profile["name"])

            closing_balance = opening_balance + sales - payments

            row = {
                "pos_profile": profile["name"],
                "account_name": account_name,
                "mode_of_payment": mode_of_payment,
                "opening_balance": opening_balance,
                "sales": sales,
                "payments": payments,
                "vat_amount": vat_amount,  # Add VAT column
                "closing_balance": closing_balance
            }
            data.append(row)

    return data
def get_data(filters):
    """Fetch and structure the report data."""
    data = []
    
    # Apply POS Profile filter if selected
    if filters.get("pos_profile"):
        pos_profiles = frappe.get_all("POS Profile", fields=["name"], filters={"name": filters.get("pos_profile")})
    else:
        pos_profiles = frappe.get_all("POS Profile", fields=["name"])
    
    for profile in pos_profiles:
        accounts = get_linked_payment_accounts(profile["name"])
        sales_account = get_sales_account(profile["name"])
        
        for account in accounts:
            mode_of_payment = account["mode_of_payment"]
            account_name = account["account"]

            # Apply Mode of Payment filter inside the loop
            if filters.get("mode_of_payment") and filters.get("mode_of_payment") != mode_of_payment:
                continue  # Skip if mode of payment doesn't match

            opening_balance = get_opening_balance(account_name, filters)
            sales = get_sales_amount(filters, profile["name"], mode_of_payment) if sales_account else 0.0
            payments, vat_amount = get_payments_received(account_name, filters, mode_of_payment, profile["name"])

            closing_balance = opening_balance + sales - payments

            # Apply Amount Filter
            if filters.get("amount") and sales <= filters.get("amount"):
                continue  # Skip if sales amount is not greater than given amount

            row = {
                "pos_profile": profile["name"],
                "account_name": account_name,
                "mode_of_payment": mode_of_payment,
                "opening_balance": opening_balance,
                "sales": sales,
                "payments": payments,
                "vat_amount": vat_amount,
                "closing_balance": closing_balance
            }
            data.append(row)

    return data

def get_linked_payment_accounts(pos_profile_name):
    """Fetch all payment accounts linked to a specific POS Profile by first retrieving the mode of payment, then fetching the linked accounts from the Mode of Payment document."""
    linked_accounts = []
    
    # Fetch all payment methods linked to the given POS Profile
    payment_methods = frappe.get_all("POS Payment Method", 
                                    filters={"parent": pos_profile_name}, 
                                    fields=["mode_of_payment"])
    
    for payment_method in payment_methods:
        mode_of_payment = payment_method["mode_of_payment"]
        
        # Fetch accounts linked to this mode of payment from the 'Mode of Payment' document
        accounts = frappe.get_all("Mode of Payment Account", 
                                  filters={"parent": mode_of_payment}, 
                                  fields=["default_account"])
        
        for account in accounts:
            linked_accounts.append({
                "account": account["default_account"],
                "mode_of_payment": mode_of_payment
            })
    
    return linked_accounts


def get_sales_account(pos_profile_name):
    """Fetch the sales account linked to a POS Profile."""
    sales_account = frappe.db.get_value("POS Profile", pos_profile_name, "income_account")
    return sales_account

def get_opening_balance(account, filters):
    """Calculate the opening balance before the 'from_date'."""
    balance = frappe.db.sql(""" 
        SELECT SUM(debit - credit) 
        FROM `tabGL Entry` 
        WHERE posting_date < %(from_date)s AND account = %(account)s 
    """, {"from_date": filters.get("from_date"), "account": account}, as_list=True)
    return flt(balance[0][0]) if balance and balance[0][0] else 0.0

# def get_sales_amount(sales_account, filters):
#     """Fetch total sales from the sales account."""
#     sales = frappe.db.sql("""
#         SELECT SUM(credit) 
#         FROM `tabGL Entry`
#         WHERE posting_date BETWEEN %(from_date)s AND %(to_date)s 
#         AND account = %(sales_account)s
#     """, {"from_date": filters.get("from_date"), "to_date": filters.get("to_date"), "sales_account": sales_account}, as_list=True)
#     return flt(sales[0][0]) if sales and sales[0][0] else 0.0
def get_sales_amount(filters, pos_profile, mode_of_payment):
    """Fetch sales proportionally distributed based on mode of payment from POS invoices."""
    
    sales = frappe.db.sql("""
        SELECT SUM(si.net_total * (sip.amount / total_payment.total)) AS sales_amount
        FROM `tabSales Invoice Payment` sip
        JOIN `tabPOS Invoice` si ON sip.parent = si.name
        JOIN (
            SELECT parent, SUM(amount) AS total
            FROM `tabSales Invoice Payment`
            GROUP BY parent
        ) total_payment ON sip.parent = total_payment.parent
        WHERE si.posting_date BETWEEN %(from_date)s AND %(to_date)s
        AND si.pos_profile = %(pos_profile)s
        AND sip.mode_of_payment = %(mode_of_payment)s
        AND sip.amount > 0  -- Ensuring we only consider positive payment amounts
    """, {
        "from_date": filters.get("from_date"), 
        "to_date": filters.get("to_date"),
        "pos_profile": pos_profile,
        "mode_of_payment": mode_of_payment
    }, as_list=True)

    return flt(sales[0][0]) if sales and sales[0][0] else 0.0

# def get_payments_received(account, filters):
#     """Fetch payments received against the account."""
#     payments = frappe.db.sql("""
#         SELECT SUM(credit) 
#         FROM `tabGL Entry`
#         WHERE posting_date BETWEEN %(from_date)s AND %(to_date)s 
#         AND account = %(account)s
#     """, {"from_date": filters.get("from_date"), "to_date": filters.get("to_date"), "account": account}, as_list=True)
#     return flt(payments[0][0]) if payments and payments[0][0] else 0.0
# def get_payments_received(account, filters, mode_of_payment, pos_profile):
#     """Fetch payments received from Sales Invoices based on mode of payment and POS profile."""
#     payments = frappe.db.sql("""
#         SELECT SUM(sip.amount)
#         FROM `tabSales Invoice Payment` sip
#         JOIN `tabSales Invoice` si ON si.name = sip.parent
#         WHERE si.posting_date BETWEEN %(from_date)s AND %(to_date)s
#         AND si.pos_profile = %(pos_profile)s
#         AND sip.mode_of_payment = %(mode_of_payment)s
#     """, {
#         "from_date": filters.get("from_date"),
#         "to_date": filters.get("to_date"),
#         "pos_profile": pos_profile,
#         "mode_of_payment": mode_of_payment
#     }, as_list=True)

#     return flt(payments[0][0]) if payments and payments[0][0] else 0.0
def get_payments_received(account, filters, mode_of_payment, pos_profile):
    """Fetch payments received from Sales Invoices based on mode of payment and POS profile, including VAT amount."""
    
    payments = frappe.db.sql("""
        SELECT 
            SUM(sip.amount) AS total_payment,
            SUM(
                CASE 
                    WHEN stc.account_head LIKE 'VAT%%' THEN stc.tax_amount * (sip.amount / total_payment.total)
                    ELSE 0
                END
            ) AS vat_amount
        FROM `tabSales Invoice Payment` sip
        JOIN `tabSales Invoice` si ON si.name = sip.parent
        JOIN (
            SELECT parent, SUM(amount) AS total
            FROM `tabSales Invoice Payment`
            GROUP BY parent
        ) total_payment ON sip.parent = total_payment.parent
        LEFT JOIN `tabSales Taxes and Charges` stc ON stc.parent = si.name
        WHERE si.posting_date BETWEEN %(from_date)s AND %(to_date)s
        AND si.pos_profile = %(pos_profile)s
        AND sip.mode_of_payment = %(mode_of_payment)s
    """, {
        "from_date": filters.get("from_date"),
        "to_date": filters.get("to_date"),
        "pos_profile": pos_profile,
        "mode_of_payment": mode_of_payment
    }, as_list=True)

    if payments and payments[0]:
        total_payment = flt(payments[0][0]) if payments[0][0] else 0.0
        vat_amount = flt(payments[0][1]) if payments[0][1] else 0.0
    else:
        total_payment = 0.0
        vat_amount = 0.0

    return total_payment, vat_amount
