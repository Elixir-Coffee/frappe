import frappe
from frappe.desk.doctype.desktop_icon.desktop_icon import clear_every_users_desktop_icons, get_app_icon


def execute():
	"""Hide or parent the workspace icons generated while the App icon was looked up by label.

	Only apps whose App icon label differs from their `app_title` were affected, and only icons
	still as the generator left them are touched: visible, no parent, and named for the public
	public workspace they link to (`label == link_to`, and that workspace exists and is public).
	A hand-made icon of the same app keeps its place.

	Accepted residual: a hand-made icon that happens to carry the workspace's own name as its
	label and `link_to` is indistinguishable from a generated one and is treated as generated.

	The portal test (`link` not under `/app`, so `/desk` and `/lms` count as portal) is the
	generator's own rule in `create_desktop_icons_from_workspace`; keep the two identical.
	"""
	workspaces = set(frappe.get_all("Workspace", filters={"public": 1}, pluck="name"))
	changed = False
	for app_name in frappe.get_installed_apps():
		app_title = (frappe.get_hooks("app_title", app_name=app_name) or [None])[0]
		app_icon = get_app_icon(app_name)
		if not app_icon or frappe.db.get_value("Desktop Icon", app_icon, "label") == app_title:
			continue

		app_link = frappe.db.get_value("Desktop Icon", app_icon, "link") or ""
		portal_app = bool(app_link) and not app_link.startswith("/app")
		for icon in frappe.get_all(
			"Desktop Icon",
			filters={
				"app": app_name,
				"icon_type": "Link",
				"link_type": "Workspace Sidebar",
				"hidden": 0,
				"parent_icon": ("is", "not set"),
			},
			fields=["name", "label", "link_to"],
		):
			if icon.label != icon.link_to or icon.label not in workspaces:
				continue
			if portal_app:
				frappe.db.set_value("Desktop Icon", icon.name, "hidden", 1)
			elif icon.label == app_title and app_link:
				frappe.db.set_value("Desktop Icon", icon.name, "hidden", 1)
			else:
				frappe.db.set_value("Desktop Icon", icon.name, "parent_icon", app_icon)
			changed = True

	if changed:
		clear_every_users_desktop_icons()
