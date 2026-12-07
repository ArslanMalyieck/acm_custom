import frappe

def execute(filters=None):
	columns = [
		{
			"label": "Account",
			"fieldname": "account",
			"fieldtype": "Data",
			"width": 300
		},
		{
			"label": "Latest Balance",
			"fieldname": "balance",
			"fieldtype": "Currency",
			"width": 200
		}
	]

	company = filters.get("company")
	account = filters.get("account")

	if not account or not company:
		return columns, []

	# Get child accounts (if selected is a group), otherwise use the selected one
	child_accounts = frappe.get_all(
		"Account",
		filters={"parent_account": account, "company": company, "is_group": 0},
		fields=["name"]
	)

	account_names = [acc.name for acc in child_accounts] or [account]

	# Sum debit - credit across selected accounts
	balance_data = frappe.db.sql("""
		SELECT
			%(account)s AS account,
			SUM(debit - credit) AS balance
		FROM `tabGL Entry`
		WHERE account IN %(accounts)s
		  AND company = %(company)s
	""", {
		"account": account,
		"accounts": tuple(account_names),
		"company": company
	}, as_dict=True)

	return columns, balance_data



# import frappe

# def execute(filters=None):
# 	columns = [
# 		{
# 			"label": "Account Group",
# 			"fieldname": "account",
# 			"fieldtype": "Data",
# 			"width": 300
# 		},
# 		{
# 			"label": "Total Balance",
# 			"fieldname": "balance",
# 			"fieldtype": "Currency",
# 			"width": 200
# 		}
# 	]

# 	company = filters.get("company")
# 	account_group = filters.get("account")

# 	if not company or not account_group:
# 		return columns, []

# 	# Get all child accounts under this group
# 	child_accounts = frappe.get_all(
# 		"Account",
# 		filters={"parent_account": account_group, "company": company, "is_group": 0},
# 		fields=["name"]
# 	)

# 	account_names = [acc.name for acc in child_accounts] or [account_group]

# 	# Calculate total balance for the group
# 	result = frappe.db.sql("""
# 		SELECT
# 			%(account_group)s AS account,
# 			SUM(debit - credit) AS balance
# 		FROM `tabGL Entry`
# 		WHERE account IN %(accounts)s AND company = %(company)s
# 	""", {
# 		"account_group": account_group,
# 		"accounts": tuple(account_names),
# 		"company": company
# 	}, as_dict=True)

# 	return columns, result


























































# # ✅ Add this for use in Workspace Custom Block
# @frappe.whitelist()
# def get_total_bank_balance(company, account):
# 	if not company or not account:
# 		return 0

# 	child_accounts = frappe.get_all(
# 		"Account",
# 		filters={"parent_account": account, "company": company, "is_group": 0},
# 		pluck="name"
# 	)

# 	account_names = child_accounts or [account]

# 	result = frappe.db.sql("""
# 		SELECT SUM(debit - credit) FROM `tabGL Entry`
# 		WHERE account IN %(accounts)s AND company = %(company)s
# 	""", {
# 		"accounts": tuple(account_names),
# 		"company": company
# 	})

# 	return result[0][0] if result and result[0][0] else 0
