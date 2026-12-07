# ACM Custom

Consolidated Frappe/ERPNext custom application for the ACM system.

This app replaces the following separate ACM applications and keeps their
customizations, doctypes, reports, pages, fixtures and integrations in one
maintainable app:

- `ar_pdf_export`
- `shop_bi_report`
- `business_financial_report`
- `desired_grand_total`
- `saudi_bnpl`

It also contains the customizations that were previously patched directly
into the ACM `erpnext`, `hrms`, `frappe` and `ksa_compliance` source trees.

## Tested Versions

| Component | Version |
| --- | --- |
| Frappe | 15.50.0 |
| ERPNext | 15.46.1 |
| HRMS | 15.36.0 |
| KSA Compliance | 0.39.4 |
| Python | 3.10+ |
| MariaDB | 10.11+ |

## Included Customizations

### Core doctype overrides

- `POS Invoice`
  - ACM fields: customer tax ID, invoice type, total cost price, POS item
    cost/profit fields
  - Delivery Note / Quotation item mapping
  - POS invoice QR code generation
  - ACM POS validations and payment restrictions
- `Sales Invoice`
  - QR code generation on submit
  - ACM validation changes
  - Flexible paid/write-off amount handling
- `Stock Reconciliation`
  - Synchronous submit/cancel for large reconciliations
- Accounts controller
  - POS Invoice support for advance entries

### Custom fields and property setters

All custom fields and property setters are shipped as fixtures:

- `Custom Field`
- `Property Setter`
- `Client Script`
- `Server Script`
- `Print Format`
- `Custom DocPerm`
- `Report` (ACM custom report definitions)

`acm_custom.source_fields.ensure_fields()` also creates the source-level ACM
fields only when they are missing. On a restored ACM database these fields
already exist as DocFields and are left untouched.

### Additional doctypes, reports and UI

- `Capacity`, `Model Year`, `Vehicle Make`, `Vehicle Owner`, `Vehicle Type`
- `POS Invoice type`
- ACM custom reports, including:
  - Stock Balance Custom
  - Customer Invoice Summary
  - Bank Account Summary
  - Bank Cash Summary
  - Saudi Vat
  - Trial Balance AlSafwa
  - Daily POS Cash & Bank Report
  - VAT Payable Summary
  - Account Hierarchy Explorer
  - POS Profile Daily Report
- ACM print formats and number cards
- CRM `POS Overview` page
- `/billing` standalone billing page
- `/roster` and `/hrms` standalone HR pages

### Merged application modules

- `acm_custom.ar_pdf_export` — branded PDF export button for selected reports
- `acm_custom.shop_bi_report` — multi-branch POS/Sales BI dashboard and daily
  branch snapshots
- `acm_custom.business_financial_report` — Business Financial Report and
  Business Income Statement
- `acm_custom.desired_grand_total` — desired grand total / item cost-profit
  calculations
- `acm_custom.saudi_bnpl` — BNPL provider, settlement, claim and ledger
  functionality

## Repository Structure

```text
acm_custom/
├── acm_custom/
│   ├── acm_custom/              # ACM core doctypes, reports, pages, cards
│   ├── ar_pdf_export/
│   ├── shop_bi_report/
│   ├── business_financial_report/
│   ├── desired_grand_total/
│   ├── saudi_bnpl/
│   ├── fixtures/                # Custom fields, property setters, scripts
│   ├── overrides/               # POS/Sales/Stock Reconciliation overrides
│   ├── public/                  # JS, billing and roster assets
│   ├── www/                     # billing.html, roster.html, hrms.html
│   ├── hooks.py
│   ├── setup.py
│   └── source_fields.py
├── pyproject.toml
├── README.md
└── license.txt
```

## Installation

> Always take a database and files backup before installing or uninstalling
> apps on a production site.

### 1. Add the app to the bench

```bash
bench get-app https://github.com/ArslanMalyieck/acm_custom.git
```

Or copy the app directory to `apps/acm_custom` and add it to `sites/apps.txt`.

### 2. Install on the site

If the old ACM apps are still installed, use `--force`. This is required
because the old apps already own the module definitions that `acm_custom`
takes over.

```bash
bench --site <site-name> install-app acm_custom --force
```

### 3. Run migrations

```bash
bench --site <site-name> migrate
bench build --app acm_custom
bench --site <site-name> clear-cache
```

### 4. Uninstall the old apps

After `acm_custom` is installed and migrated:

```bash
bench --site <site-name> uninstall-app ar_pdf_export --yes --no-backup
bench --site <site-name> uninstall-app shop_bi_report --yes --no-backup
bench --site <site-name> uninstall-app business_financial_report --yes --no-backup
bench --site <site-name> uninstall-app saudi_bnpl --yes --no-backup
bench --site <site-name> uninstall-app desired_grand_total --yes --no-backup
```

`acm_custom` claims the old module definitions during install/migrate, so
uninstalling the old apps does not delete the ACM custom doctypes or their
data.

### 5. Remove old app source directories

After uninstalling on the site, remove the old app directories and
`apps.txt` entries if they are no longer needed:

```text
apps/ar_pdf_export
apps/shop_bi_report
apps/business_financial_report
apps/desired_grand_total
apps/saudi_bnpl
```

## Verification

The app has been tested on a restored ACM database and verified against:

- 2,866 customers
- 5,033 Sales Invoices
- 7,895 POS Invoices
- 454 Payment Entries
- 93,294 GL Entries
- 819 Daily Branch Snapshots
- 2 BNPL Provider Accounts

Verified after installing `acm_custom` and uninstalling all old custom apps.

## Notes

- The POS Invoice payment restriction for the original ACM user has been kept
  from the source code. Review it before deploying to a different company.
- Debug-only changes from the source tree (for example the General Ledger
  debug header and Stock Reconciliation debug messages) were intentionally
  not ported.
- Custom fields are handled through fixtures. Source-level fields that already
  exist in the restored database are skipped by `ensure_fields()`.
- `acm_custom` requires `frappe`, `erpnext` and `hrms`.

## License

MIT
