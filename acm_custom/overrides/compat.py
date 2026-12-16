import frappe
from frappe.utils import cint

try:
	from erpnext.stock.doctype.serial_no.serial_no import get_delivery_note_serial_no
except ImportError:
	def get_delivery_note_serial_no(item_code, qty, delivery_note):
		serial_nos = frappe.db.sql_list(
			"""select name from `tabSerial No`
			where item_code = %(item_code)s and delivery_document_no = %(delivery_note)s
			and sales_invoice is null limit %(qty)s""",
			{"item_code": item_code, "delivery_note": delivery_note, "qty": cint(qty)},
		)
		return "\n".join(serial_nos) if serial_nos else ""
