import frappe
from frappe.utils import flt

def execute(filters=None):
    columns = get_columns(filters)
    accounts = get_payment_accounts(filters)
    data = get_data(filters, accounts)
    return columns, data

def get_columns(filters):
    """Define report columns"""
    columns = [
        {"label": "POS Profile", "fieldname": "pos_profile", "fieldtype": "Data", "width": 150},
        {"label": "Posting Date", "fieldname": "posting_date", "fieldtype": "Date", "width": 120},
        {"label": "Sales Amount", "fieldname": "sales_amount", "fieldtype": "Currency", "width": 120},
    ]
    
    for account in get_payment_accounts(filters):
        columns.append({"label": f"Opening Balance ({account})", "fieldname": f"opening_{account}", "fieldtype": "Currency", "width": 120})
        columns.append({"label": f"Payments Received ({account})", "fieldname": f"payments_{account}", "fieldtype": "Currency", "width": 120})
        columns.append({"label": f"Closing Balance ({account})", "fieldname": f"closing_{account}", "fieldtype": "Currency", "width": 120})
    
    return columns

def get_payment_accounts(filters):
    """Fetch all non-group cash and bank accounts used for payments, filtered by company if provided."""
    
    # Initialize base filters
    account_filters = {
        "account_type": ["in", ["Bank", "Cash"]],
        "is_group": 0  # Exclude group accounts
    }
    
    # Extract company from filters if provided
    company = filters.get("company") if filters else None
    if company:
        account_filters["company"] = company  # Apply company filter
    
    # Fetch accounts
    accounts = [d.name for d in frappe.get_all("Account", filters=account_filters, fields=["name"])]

    # Debugging Output
    frappe.msgprint(frappe.as_json(accounts))
    frappe.msgprint(frappe.as_json(company))

    return accounts

def get_data(filters, accounts):
    """Fetch report data dynamically based on POS profiles, ensuring structured order."""
    data = []
    
    # Fetch all POS Profiles and sort to ensure POS Jeddah comes first
    pos_profiles = frappe.get_all("POS Profile", fields=["name"])
    pos_profiles = sorted(pos_profiles, key=lambda x: x["name"] != "POS Jeddah")
    
    dates = frappe.db.sql(""" 
        SELECT DISTINCT posting_date FROM `tabGL Entry`
        WHERE company = %(company)s 
        AND posting_date BETWEEN %(from_date)s AND %(to_date)s
        ORDER BY posting_date
    """, {"company": filters.get("company"), "from_date": filters.get("from_date"), "to_date": filters.get("to_date")}, as_dict=True)
    
    for profile in pos_profiles:
        for date in dates:
            row = {"pos_profile": profile["name"], "posting_date": date["posting_date"]}
            
            for account in accounts:
                row[f"opening_{account}"] = get_opening_balance(profile["name"], date["posting_date"], account)
            
            row["sales_amount"] = get_sales_amount(profile["name"], date["posting_date"])
            
            total_received = 0
            for account in accounts:
                received = get_payments_received(profile["name"], date["posting_date"], account)
                row[f"payments_{account}"] = received
                total_received += received
            
            row["total_payments"] = total_received
            
            for account in accounts:
                row[f"closing_{account}"] = get_closing_balance(profile["name"], date["posting_date"], account)
            
            data.append(row)
    
    return data

def get_opening_balance(pos_profile, date, account):
    """Fetch the opening balance for a given POS profile, date, and account."""
    opening_balance = frappe.db.sql("""
        SELECT SUM(debit - credit) FROM `tabGL Entry`
        WHERE posting_date < %(date)s AND account = %(account)s
    """, {"date": date, "account": account}, as_list=True)
    return flt(opening_balance[0][0]) if opening_balance and opening_balance[0][0] else 0.0

def get_sales_amount(pos_profile, date):
    """Fetch total sales amount for a given POS profile and date, including returns."""
    # Fetch sales accounts for the POS profile
    sales_accounts = get_sales_accounts(pos_profile)
    
    # Sum the sales amount from all income accounts linked to sales
    sales = frappe.db.sql("""
    SELECT SUM(credit) FROM `tabGL Entry`
    WHERE posting_date = %(date)s AND account IN %(accounts)s
""", {"date": date, "accounts": tuple(sales_accounts)}, as_list=True)
    
    # Fetch returns accounts for the POS profile
    returns_accounts = get_returns_accounts(pos_profile)
    
    # Sum the returns amount from all income accounts linked to returns
    returns = frappe.db.sql("""
    SELECT SUM(debit) FROM `tabGL Entry`
    WHERE posting_date = %(date)s AND account IN %(accounts)s
""", {"date": date, "accounts": tuple(returns_accounts)}, as_list=True)
    
    total_sales = flt(sales[0][0]) if sales and sales[0][0] else 0.0
    total_returns = flt(returns[0][0]) if returns and returns[0][0] else 0.0

    # Return net sales amount (sales minus returns)
    return total_sales - total_returns

def get_sales_accounts(pos_profile):
    """Fetch sales accounts linked to the given POS profile."""
    return [d.income_account for d in frappe.get_all("POS Profile", filters={"name": pos_profile}, fields=["income_account"])]

def get_returns_accounts(pos_profile):
    """Fetch returns accounts linked to the given POS profile."""
    return [d.income_account for d in frappe.get_all("POS Profile", filters={"name": pos_profile}, fields=["income_account"])]

def get_payments_received(pos_profile, date, account):
    """Fetch payments received for the given POS profile, date, and account."""
    payments = frappe.db.sql("""
        SELECT SUM(credit) FROM `tabGL Entry`
        WHERE posting_date = %(date)s AND account = %(account)s
    """, {"date": date, "account": account}, as_list=True)
    return flt(payments[0][0]) if payments and payments[0][0] else 0.0

def get_closing_balance(pos_profile, date, account):
    """Calculate closing balance as Opening + Sales - Payments."""
    opening = get_opening_balance(pos_profile, date, account)
    received = get_payments_received(pos_profile, date, account)
    sales = get_sales_amount(pos_profile, date)
    return opening + sales - received
