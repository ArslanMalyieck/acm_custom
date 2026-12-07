# Copyright (c) 2026 - Business Financial Report app
# Business Income Statement - pure GL based, matchable with GL / Trial Balance.

import json

import frappe
from frappe import _
from frappe.utils import flt, fmt_money, getdate, add_days, add_months, formatdate, nowdate

METRICS = ["sales", "sales_return", "net_sales", "cogs", "gross_profit",
	"indirect_expenses", "net_income"]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	validate_filters(filters)

	buckets = get_buckets(filters)
	matrix = build_matrix(filters, buckets)

	currency = get_company_currency(filters.get("company"))

	html = render_html(filters, currency, buckets, matrix)

	# flat data (total column) for the standard print/export of the datatable
	columns = [
		{"label": _("Metric"), "fieldname": "metric", "fieldtype": "Data", "width": 220},
		{"label": _("Amount"), "fieldname": "amount", "fieldtype": "Currency", "width": 160},
	]
	data = []
	totals = matrix["Total"]
	for label, key in METRIC_LABELS:
		data.append({"metric": label, "amount": totals[key]})
	return columns, data, html


def validate_filters(filters):
	if not filters.get("from_date") or not filters.get("to_date"):
		frappe.throw(_("From Date and To Date are mandatory"))
	if not filters.get("company"):
		frappe.throw(_("Company is mandatory"))
	if getdate(filters["from_date"]) > getdate(filters["to_date"]):
		frappe.throw(_("From Date cannot be after To Date"))


def get_company_currency(company):
	return frappe.get_cached_value("Company", company, "default_currency") if company else None


def parse_name_list(text):
	if not text:
		return []
	return [x.strip() for x in text.split(";") if x.strip()]


# ---------------------------------------------------------------------------
# Period buckets
# ---------------------------------------------------------------------------
def get_buckets(filters):
	pt = (filters.get("period_type") or "").strip()
	fd = getdate(filters["from_date"])
	td = getdate(filters["to_date"])
	buckets = []

	if pt == "Daily":
		d = fd
		while d <= td:
			buckets.append({"label": str(d), "start": str(d), "end": str(d)})
			d = add_days(d, 1)
	elif pt == "Weekly":
		d = fd
		while d <= td:
			end = min(add_days(d, 6), td)
			buckets.append({"label": "W " + str(d), "start": str(d), "end": str(end)})
			d = add_days(end, 1)
	elif pt == "Quarterly":
		d = fd
		while d <= td:
			year = d.year
			quarter = (d.month - 1) // 3 + 1
			q_start_month = (quarter - 1) * 3 + 1
			start = getdate(f"{year}-{q_start_month:02d}-01")
			end_month = q_start_month + 2
			if end_month == 12:
				end = getdate(f"{year}-12-31")
			else:
				nm = end_month + 1
				end = add_days(getdate(f"{year}-{nm:02d}-01"), -1)
			start = max(start, fd)
			end = min(end, td)
			if start <= end:
				buckets.append({"label": f"{year}-Q{quarter}", "start": str(start), "end": str(end)})
			d = add_days(end, 1)
	elif pt == "Monthly":
		d = getdate(f"{fd.year}-{fd.month:02d}-01")
		while d <= td:
			end = min(add_days(add_months(d, 1), -1), td)
			buckets.append({"label": f"{d.year}-{d.month:02d}", "start": str(max(d, fd)), "end": str(end)})
			d = add_months(d, 1)
	else:
		buckets.append({"label": "Current Period", "start": str(fd), "end": str(td)})

	return buckets


# ---------------------------------------------------------------------------
# Matrix from GL
# ---------------------------------------------------------------------------
def build_matrix(filters, buckets):
	p = {
		"company": filters.get("company"),
		"sales_accounts": parse_name_list(filters.get("sales_accounts")),
		"indirect_accounts": parse_name_list(filters.get("indirect_expense_accounts")),
	}
	company_cond = " AND gle.company = %(company)s"
	sales_filter = ""
	if p["sales_accounts"]:
		sales_filter = " AND gle.account IN %(sales_accounts)s"
	indirect_filter = ""
	if p["indirect_accounts"]:
		indirect_filter = " AND gle.account IN %(indirect_accounts)s"

	def bucket_metrics(start, end):
		q = frappe.db.sql(f"""
			SELECT
				SUM(CASE WHEN acc.root_type = 'Income' THEN gle.credit ELSE 0 END) AS sales,
				SUM(CASE WHEN acc.root_type = 'Income' THEN gle.debit ELSE 0 END) AS sales_return,
				SUM(CASE WHEN acc.name LIKE 'Cost of Goods Sold%%' THEN gle.debit - gle.credit ELSE 0 END) AS cogs,
				SUM(CASE WHEN acc.root_type = 'Expense'
					AND acc.name NOT LIKE 'Cost of Goods Sold%%'
					AND acc.name NOT LIKE 'Stock Adjustment%%'
					THEN gle.debit - gle.credit ELSE 0 END) AS indirect_expenses
			FROM `tabGL Entry` gle
			INNER JOIN `tabAccount` acc ON acc.name = gle.account
			WHERE gle.is_cancelled = 0
				AND gle.posting_date BETWEEN %(start)s AND %(end)s
				{company_cond}{sales_filter if False else ""}
			""", dict(p, start=start, end=end), as_dict=True)[0]
		out = {
			"sales": flt(q.sales),
			"sales_return": flt(q.sales_return),
			"cogs": flt(q.cogs),
			"indirect_expenses": flt(q.indirect_expenses),
		}
		out["net_sales"] = flt(out["sales"] - out["sales_return"])
		out["gross_profit"] = flt(out["net_sales"] - out["cogs"])
		out["net_income"] = flt(out["gross_profit"] - out["indirect_expenses"])
		return out

	matrix = {}
	for b in buckets:
		m = bucket_metrics(b["start"], b["end"])
		# apply optional account filters here (sales / indirect) - recalc via filtered queries
		if p["sales_accounts"]:
			q2 = frappe.db.sql(f"""
				SELECT SUM(CASE WHEN acc.root_type='Income' THEN gle.credit ELSE 0 END) sales,
				       SUM(CASE WHEN acc.root_type='Income' THEN gle.debit ELSE 0 END) ret
				FROM `tabGL Entry` gle
				INNER JOIN `tabAccount` acc ON acc.name=gle.account
				WHERE gle.is_cancelled=0 AND gle.posting_date BETWEEN %(start)s AND %(end)s
					{company_cond}{sales_filter}
			""", dict(p, start=b["start"], end=b["end"]), as_dict=True)[0]
			m["sales"] = flt(q2.sales)
			m["sales_return"] = flt(q2.ret)
			m["net_sales"] = flt(m["sales"] - m["sales_return"])
			m["gross_profit"] = flt(m["net_sales"] - m["cogs"])
			m["net_income"] = flt(m["gross_profit"] - m["indirect_expenses"])
		if p["indirect_accounts"]:
			q3 = frappe.db.sql(f"""
				SELECT SUM(gle.debit - gle.credit) ind
				FROM `tabGL Entry` gle
				WHERE gle.is_cancelled=0 AND gle.posting_date BETWEEN %(start)s AND %(end)s
					{company_cond}{indirect_filter}
			""", dict(p, start=b["start"], end=b["end"]), as_dict=True)[0]
			m["indirect_expenses"] = flt(q3.ind)
			m["net_income"] = flt(m["gross_profit"] - m["indirect_expenses"])
		matrix[b["label"]] = m

	# Total column
	tot = {k: 0.0 for k in METRICS}
	for label, m in matrix.items():
		for k in METRICS:
			tot[k] += flt(m[k])
	matrix["Total"] = tot
	return matrix


METRIC_LABELS = [
	("Sales", "sales"),
	("Sales Return", "sales_return"),
	("Net Sales", "net_sales"),
	("Cost of Goods Sold", "cogs"),
	("Gross Profit", "gross_profit"),
	("Indirect Expenses", "indirect_expenses"),
	("Net Income", "net_income"),
]


def money(v, currency):
	return fmt_money(flt(v), currency=currency)


def render_html(filters, currency, buckets, matrix):
	cols = [b["label"] for b in buckets] + ["Total"]

	rows_html = ""
	for label, key in METRIC_LABELS:
		bold = "font-weight:700;" if key in ("net_sales", "gross_profit", "net_income") else ""
		cells = "".join(
			f"<td style='text-align:right;{bold}'>{money(matrix[col][key], currency)}</td>"
			for col in cols
		)
		rows_html += f"<tr><td style='{bold}'>{label}</td>{cells}</tr>"

	head = "".join(f"<th style='text-align:right;'>{c}</th>" for c in cols)

	html = f"""
	<style>
		.bis-wrap {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; padding: 8px; }}
		.bis-table {{ width: 100%; border-collapse: collapse; font-size: 12px; background:#fff;
			border-radius:10px; overflow:hidden; box-shadow:0 1px 6px rgba(0,0,0,.08); }}
		.bis-table th {{ background:#343a40; color:#fff; padding:9px 10px; font-size:11px; text-align:left; }}
		.bis-table td {{ padding:7px 10px; border-bottom:1px solid #f1f3f5; }}
		.bis-table tr:hover {{ background:#f8f9fa; }}
		.basis-note {{ font-size:11px; color:#6c757d; background:#fffbe6; border:1px solid #ffe58f;
			border-radius:8px; padding:8px 12px; margin:10px 0 14px; line-height:1.6; }}
		h3 {{ margin: 6px 0 2px; }}
	</style>
	<div class="bis-wrap">
		<h3>Business Income Statement</h3>
		<div style="font-size:12px;color:#495057;">Company: <b>{filters.get('company') or '-'}</b>
			&nbsp;|&nbsp; {formatdate(filters.get('from_date'))} → {formatdate(filters.get('to_date'))}
			&nbsp;|&nbsp; Currency: {currency or '-'}</div>
		<div style="overflow-x:auto;">
			<table class="bis-table">
				<thead><tr><th>Metric</th>{head}</tr></thead>
				<tbody>{rows_html}</tbody>
			</table>
		</div>
	</div>
	"""
	return html


# ---------------------------------------------------------------------------
# Excel / PDF
# ---------------------------------------------------------------------------
def _build_payload(filters):
	filters = frappe._dict(filters or {})
	buckets = get_buckets(filters)
	matrix = build_matrix(filters, buckets)
	currency = get_company_currency(filters.get("company"))
	return buckets, matrix, currency


@frappe.whitelist()
def download_excel(filters=None):
	if isinstance(filters, str):
		filters = json.loads(filters) if filters else {}
	buckets, matrix, currency = _build_payload(filters)

	from openpyxl import Workbook
	from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
	import io

	wb = Workbook()
	ws = wb.active
	ws.title = "Income Statement"
	thin = Side(style="thin", color="D0D5DD")
	border = Border(left=thin, right=thin, top=thin, bottom=thin)
	hdr_fill = PatternFill("solid", fgColor="343A40")
	hdr_font = Font(color="FFFFFF", bold=True, size=10)
	money_fmt = "#,##0.00"

	ws.append(["Business Income Statement"])
	ws.cell(1, 1).font = Font(bold=True, size=14)
	ws.append([f"Company: {filters.get('company')} | {filters.get('from_date')} -> {filters.get('to_date')}"])
	ws.append([])

	cols = [b["label"] for b in buckets] + ["Total"]
	ws.append(["Metric"] + cols)
	hr = ws.max_row
	for c in range(1, len(cols) + 2):
		cell = ws.cell(hr, c)
		cell.fill = hdr_fill
		cell.font = hdr_font
		cell.border = border
	for label, key in METRIC_LABELS:
		ws.append([label] + [matrix[col][key] for col in cols])
		r = ws.max_row
		for c in range(1, len(cols) + 2):
			cell = ws.cell(r, c)
			cell.border = border
			if c > 1:
				cell.number_format = money_fmt
			if key in ("net_sales", "gross_profit", "net_income"):
				cell.font = Font(bold=True)
	for c in range(1, len(cols) + 2):
		ws.column_dimensions[ws.cell(1, c).column_letter].width = 22

	buf = io.BytesIO()
	wb.save(buf)
	buf.seek(0)
	frappe.local.response.filename = "Business-Income-Statement.xlsx"
	frappe.local.response.filecontent = buf.getvalue()
	frappe.local.response.type = "download"


@frappe.whitelist()
def download_pdf(filters=None):
	if isinstance(filters, str):
		filters = json.loads(filters) if filters else {}
	filters = frappe._dict(filters or {})
	buckets, matrix, currency = _build_payload(filters)
	from frappe.utils.pdf import get_pdf
	html = render_html(filters, currency, buckets, matrix)
	pdf = get_pdf(html, {
		"orientation": "Landscape",
		"margin-top": "8mm", "margin-bottom": "12mm",
		"margin-left": "6mm", "margin-right": "6mm",
	})
	frappe.local.response.filename = "Business-Income-Statement.pdf"
	frappe.local.response.filecontent = pdf
	frappe.local.response.type = "download"
