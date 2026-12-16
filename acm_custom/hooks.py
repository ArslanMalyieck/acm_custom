app_name = "acm_custom"
app_title = "ACM Custom"
app_publisher = "Metadaftr"
app_description = "ACM consolidated customizations"
app_email = "info@metadaftr.com"
app_license = "mit"
required_apps = ["frappe", "erpnext", "hrms"]

before_install = "acm_custom.setup.before_install"
after_install = "acm_custom.setup.after_install"
after_migrate = ["acm_custom.setup.after_migrate"]

app_include_js = [
	"/assets/acm_custom/js/ar_pdf_export/branded_button.js",
	"/assets/acm_custom/js/acm_custom_core.js",
	"/assets/acm_custom/js/item_rate_history.js",
]

doctype_js = {
	"Sales Invoice": "public/js/desired_grand_total/sales_invoice.js",
	"POS Invoice": "public/js/desired_grand_total/pos_invoice.js",
	"Delivery Note": "public/js/desired_grand_total/delivery_note.js",
	"Quotation": "public/js/desired_grand_total/quotation.js",
	"BNPL Provider Account": "public/js/saudi_bnpl/bnpl_provider_account.js",
}

scheduler_events = {
	"daily": [
		"acm_custom.shop_bi_report.tasks.take_daily_snapshot"
	]
}

_frappe_version = str(getattr(__import__("frappe"), "__version__", ""))
if _frappe_version.startswith("15"):
	override_doctype_class = {
		"POS Invoice": "acm_custom.overrides.classes.POSInvoice",
		"Sales Invoice": "acm_custom.overrides.classes.SalesInvoice",
		"Stock Reconciliation": "acm_custom.overrides.classes.StockReconciliation",
	}

fixtures = [
	{"dt": "Custom Field"},
	{"dt": "Property Setter"},
	{"dt": "Client Script"},
	{"dt": "Server Script"},
	{"dt": "Print Format"},
	{"dt": "Custom DocPerm"},
	{"dt": "Report"},
	{"dt": "Number Card"},
]
