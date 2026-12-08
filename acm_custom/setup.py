import frappe

CLAIMED_MODULES = [
	"AR PDF Export",
	"Shop BI Report",
	"Business Financial Report",
	"Desired Grand Total",
	"Saudi BNPL",
]

SOURCE_FIELDS = {
	"POS Invoice": ["customer_tax_id", "invoice_type", "total_cost_price"],
	"POS Invoice Item": ["section_break_50fl", "cost_price", "profit", "profit_ratio"],
	"Quotation": ["internal_refrance"],
	"Stock Reconciliation Item": ["item_cost_price"],
}


def before_install():
	# The original ACM source tree carried these as DocFields. Convert them to
	# Custom Fields delivered by this app, so every custom field is fixture-owned.
	for doctype, fieldnames in SOURCE_FIELDS.items():
		for fieldname in fieldnames:
			frappe.db.delete("DocField", {"parent": doctype, "fieldname": fieldname})
	frappe.clear_cache()


def claim_modules():
	for module in CLAIMED_MODULES:
		if frappe.db.exists("Module Def", module):
			frappe.db.set_value("Module Def", module, "app_name", "acm_custom")
	installed = frappe.get_single("Installed Applications")
	if "acm_custom" not in [row.app_name for row in installed.installed_applications]:
		from acm_custom import __version__

		installed.append(
			"installed_applications",
			{
				"app_name": "acm_custom",
				"app_version": __version__,
				"git_branch": "main",
			},
		)
		installed.save(ignore_permissions=True)
	frappe.clear_cache()


def after_install():
	from acm_custom.ar_pdf_export.install import after_install as ar_after_install
	from acm_custom.shop_bi_report.setup.install import after_install as shop_after_install
	from acm_custom.source_fields import ensure_fields

	ar_after_install()
	shop_after_install()
	ensure_fields()
	claim_modules()
	frappe.clear_cache()


def after_migrate():
	from acm_custom.ar_pdf_export.install import after_install as ar_after_install
	from acm_custom.saudi_bnpl.setup import after_migrate as saudi_after_migrate
	from acm_custom.source_fields import ensure_fields

	ar_after_install()
	saudi_after_migrate()
	ensure_fields()
	claim_modules()
	frappe.clear_cache()
