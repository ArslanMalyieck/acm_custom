import frappe

CLAIMED_MODULES = [
	"AR PDF Export",
	"Shop BI Report",
	"Business Financial Report",
	"Desired Grand Total",
	"Saudi BNPL",
]


def claim_modules():
	for module in CLAIMED_MODULES:
		if frappe.db.exists("Module Def", module):
			frappe.db.set_value("Module Def", module, "app_name", "acm_custom")
	installed = frappe.get_single("Installed Applications")
	if "acm_custom" not in [row.app_name for row in installed.installed_applications]:
		installed.append("installed_applications", {"app_name": "acm_custom"})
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
