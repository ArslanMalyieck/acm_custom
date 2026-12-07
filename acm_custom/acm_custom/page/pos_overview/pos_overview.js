frappe.pages['pos-overview'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'POS-overview',
		single_column: true
	});
}