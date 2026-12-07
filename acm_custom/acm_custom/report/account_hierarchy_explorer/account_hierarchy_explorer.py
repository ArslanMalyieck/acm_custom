import frappe
from frappe import _


def execute(filters=None):
    filters = frappe._dict(filters or {})
    validate_filters(filters)
    columns = get_columns()
    data = get_data(filters)
    return columns, data


def validate_filters(filters):
    if not filters.company:
        frappe.throw(_("Company is mandatory"))
    if not filters.from_date or not filters.to_date:
        frappe.throw(_("From Date and To Date are mandatory"))


def get_columns():
    return [
        {"label": _("Account"), "fieldname": "account", "fieldtype": "Link",
         "options": "Account", "width": 320},
        {"label": _("Opening"), "fieldname": "opening", "fieldtype": "Currency", "width": 130},
        {"label": _("Debit"), "fieldname": "debit", "fieldtype": "Currency", "width": 130},
        {"label": _("Credit"), "fieldname": "credit", "fieldtype": "Currency", "width": 130},
        {"label": _("Closing"), "fieldname": "closing", "fieldtype": "Currency", "width": 130},
    ]


def get_account_dict(name):
    acc = frappe.db.get_value(
        "Account", name,
        ["name", "lft", "rgt", "is_group", "parent_account"], as_dict=True
    )
    if not acc:
        frappe.throw(_("Invalid Account: {0}").format(name))
    return acc


def get_selected_accounts(filters):
    """MultiSelectList value ko safely list mein convert karo (string ya JSON, dono handle)."""
    accounts = filters.get("accounts")
    if not accounts:
        return []
    if isinstance(accounts, str):
        try:
            accounts = frappe.parse_json(accounts)
        except Exception:
            accounts = [accounts]
    return [a for a in accounts if a]


def get_root_accounts(filters):
    """
    Order-independent rule:
    1) 'accounts' (multi-select) mein value ho -> yehi exact roots ban jate hain,
       chahe 'parent_account' filter mein kuch select ho ya na ho.
    2) Warna 'parent_account' select ho -> woh akela root.
    3) Warna -> company ke saare top-level accounts root bante hain.
    """
    selected = get_selected_accounts(filters)
    if selected:
        return [get_account_dict(a) for a in selected]

    if filters.get("parent_account"):
        return [get_account_dict(filters.parent_account)]

    return frappe.db.get_all(
        "Account",
        filters={"company": filters.company, "parent_account": ["in", ["", None]]},
        fields=["name", "lft", "rgt", "is_group", "parent_account"],
        order_by="lft asc",
    )


@frappe.whitelist()
def get_accounts_for_multiselect(doctype, txt, filters=None, page_length=20, **kwargs):
    """MultiSelectList ke liye options - company (aur agar diya ho to parent_account) se filter hoti hain."""
    filters = frappe.parse_json(filters) if isinstance(filters, str) else (filters or {})
    conditions = {"company": filters.get("company")}
    if filters.get("parent_account"):
        conditions["parent_account"] = filters.get("parent_account")

    accounts = frappe.db.get_all(
        "Account",
        filters=conditions,
        or_filters=[["name", "like", f"%{txt}%"], ["account_name", "like", f"%{txt}%"]],
        fields=["name"],
        limit=page_length,
        order_by="lft asc",
    )
    return [a.name for a in accounts]


def get_immediate_children(parent_account, company):
    return frappe.db.get_all(
        "Account",
        filters={"company": company, "parent_account": parent_account},
        fields=["name", "lft", "rgt", "is_group", "parent_account"],
        order_by="lft asc",
    )


def get_leaf_descendants(lft, rgt, company):
    """Nested set (lft/rgt) query - is group ke SAARE leaf descendants ek hi query mein."""
    return frappe.db.sql("""
        SELECT name
        FROM `tabAccount`
        WHERE lft >= %s AND rgt <= %s
            AND company = %s
            AND is_group = 0
    """, (lft, rgt, company), as_dict=True)


def get_gl_totals(account_names, from_date, to_date, company):
    """Diye gaye leaf accounts ki GL Entry ka debit/credit sum, date range mein (period movement)."""
    if not account_names:
        return {}

    placeholders = ", ".join(["%s"] * len(account_names))
    rows = frappe.db.sql(f"""
        SELECT account, SUM(debit) as debit, SUM(credit) as credit
        FROM `tabGL Entry`
        WHERE account IN ({placeholders})
            AND company = %s
            AND posting_date BETWEEN %s AND %s
            AND is_cancelled = 0
        GROUP BY account
    """, (*account_names, company, from_date, to_date), as_dict=True)

    return {r.account: r for r in rows}


def get_opening_totals(account_names, from_date, company):
    """from_date se PEHLE ka accumulated balance - is se 'Opening' banta hai."""
    if not account_names:
        return {}

    placeholders = ", ".join(["%s"] * len(account_names))
    rows = frappe.db.sql(f"""
        SELECT account, SUM(debit) as debit, SUM(credit) as credit
        FROM `tabGL Entry`
        WHERE account IN ({placeholders})
            AND company = %s
            AND posting_date < %s
            AND is_cancelled = 0
        GROUP BY account
    """, (*account_names, company, from_date), as_dict=True)

    return {r.account: r for r in rows}


def get_data(filters):
    roots = get_root_accounts(filters)
    data = []
    for root in roots:
        data.extend(build_subtree(root, filters))
    return data


def build_subtree(account, filters, indent=0):
    """
    Recursive rule:
    - Group account -> Opening/Debit/Credit/Closing = uske pure subtree (nested set) ke
      leaf accounts ka rollup. Immediate children bhi tree mein add hote hain taake user
      aage expand kar sake.
    - Leaf account -> seedha uski apni GL Entry se Opening + period movement + Closing.
    - Opening = from_date se pehle ka accumulated debit-credit.
    - Closing = Opening + period Debit - period Credit.
    - Koi filter aage select na ho tab bhi ye recursion khud hi poori hierarchy cover kar leta hai.
    """
    rows = []

    if account.is_group:
        leaves = get_leaf_descendants(account.lft, account.rgt, filters.company)
        leaf_names = [l.name for l in leaves]

        totals_map = get_gl_totals(leaf_names, filters.from_date, filters.to_date, filters.company)
        opening_map = get_opening_totals(leaf_names, filters.from_date, filters.company)

        debit = sum(v.debit or 0 for v in totals_map.values())
        credit = sum(v.credit or 0 for v in totals_map.values())
        opening = sum((v.debit or 0) - (v.credit or 0) for v in opening_map.values())
        closing = opening + debit - credit

        rows.append({
            "account": account.name,
            "opening": opening,
            "debit": debit,
            "credit": credit,
            "closing": closing,
            "indent": indent,
            "is_group": 1,
            "parent_account": account.parent_account or "",
        })

        for child in get_immediate_children(account.name, filters.company):
            rows.extend(build_subtree(child, filters, indent + 1))
    else:
        totals_map = get_gl_totals([account.name], filters.from_date, filters.to_date, filters.company)
        opening_map = get_opening_totals([account.name], filters.from_date, filters.company)

        t = totals_map.get(account.name, frappe._dict({"debit": 0, "credit": 0}))
        o = opening_map.get(account.name, frappe._dict({"debit": 0, "credit": 0}))

        opening = (o.debit or 0) - (o.credit or 0)
        debit = t.debit or 0
        credit = t.credit or 0
        closing = opening + debit - credit

        rows.append({
            "account": account.name,
            "opening": opening,
            "debit": debit,
            "credit": credit,
            "closing": closing,
            "indent": indent,
            "is_group": 0,
            "parent_account": account.parent_account or "",
        })

    return rows