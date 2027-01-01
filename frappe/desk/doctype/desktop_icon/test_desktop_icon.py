# Copyright (c) 2025, Frappe Technologies and Contributors
# See license.txt

import frappe
from frappe.desk.doctype.desktop_icon.desktop_icon import (
	create_desktop_icons_from_workspace,
	get_app_icon,
)
from frappe.patches.v17_0 import link_workspace_icons_to_app_icon_by_app
from frappe.tests import IntegrationTestCase

EXTRA_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]
IGNORE_TEST_RECORD_DEPENDENCIES = []  # eg. ["User"]

WORKSPACE = "Users"


class IntegrationTestDesktopIcon(IntegrationTestCase):
	def setUp(self):
		self.addCleanup(frappe.db.rollback)
		self.app_icon = frappe.db.get_value("Desktop Icon", {"app": "frappe", "icon_type": "App"}, "name")
		if not self.app_icon:
			self.skipTest("frappe has no App icon on this site")
		if not frappe.db.exists("Workspace", {"name": WORKSPACE, "public": 1}):
			self.skipTest(f"no public {WORKSPACE} workspace on this site")
		frappe.db.set_value("Desktop Icon", self.app_icon, "label", "Framework Under Another Label")
		frappe.db.delete("Desktop Icon", {"label": WORKSPACE, "icon_type": "Link"})

	def workspace_icon(self):
		return frappe.db.get_value(
			"Desktop Icon",
			{"label": WORKSPACE, "icon_type": "Link"},
			["hidden", "parent_icon"],
			as_dict=True,
		)

	def test_workspace_icon_is_parented_to_an_app_icon_labelled_otherwise(self):
		frappe.db.set_value("Desktop Icon", self.app_icon, "link", "/app/build")

		create_desktop_icons_from_workspace()

		icon = self.workspace_icon()
		self.assertEqual(icon.parent_icon, self.app_icon)
		self.assertFalse(icon.hidden)

	def test_workspace_icon_of_a_portal_app_labelled_otherwise_is_hidden(self):
		frappe.db.set_value("Desktop Icon", self.app_icon, "link", "/portal")

		create_desktop_icons_from_workspace()

		self.assertTrue(self.workspace_icon().hidden)

	def insert_unlinked_workspace_icon(self):
		frappe.get_doc(
			doctype="Desktop Icon",
			label=WORKSPACE,
			icon_type="Link",
			link_type="Workspace Sidebar",
			link_to=WORKSPACE,
			app="frappe",
		).insert(ignore_links=True)

	def test_patch_hides_the_icon_left_visible_for_a_portal_app(self):
		frappe.db.set_value("Desktop Icon", self.app_icon, "link", "/portal")
		self.insert_unlinked_workspace_icon()

		link_workspace_icons_to_app_icon_by_app.execute()

		self.assertTrue(self.workspace_icon().hidden)

	def test_patch_leaves_a_hand_made_icon_of_the_app_alone(self):
		frappe.db.set_value("Desktop Icon", self.app_icon, "link", "/portal")
		hand_made = frappe.get_doc(
			doctype="Desktop Icon",
			label="Framework Hand Made",
			icon_type="Link",
			link_type="Workspace Sidebar",
			link_to=WORKSPACE,
			app="frappe",
		).insert(ignore_links=True)

		link_workspace_icons_to_app_icon_by_app.execute()

		self.assertEqual(frappe.db.get_value("Desktop Icon", hand_made.name, "hidden"), 0)

	def test_patch_leaves_an_icon_named_for_a_workspace_that_is_not_public_alone(self):
		# label == link_to, as the generator leaves it, but no public Workspace of that name.
		# Mutation: drop ``or icon.label not in workspaces`` from the patch's guard.
		name = "Framework Missing Workspace"
		self.assertFalse(frappe.db.exists("Workspace", {"name": name, "public": 1}))
		frappe.db.set_value("Desktop Icon", self.app_icon, "link", "/portal")
		icon = frappe.get_doc(
			doctype="Desktop Icon",
			label=name,
			icon_type="Link",
			link_type="Workspace Sidebar",
			link_to=name,
			app="frappe",
		).insert(ignore_links=True)

		link_workspace_icons_to_app_icon_by_app.execute()

		self.assertEqual(frappe.db.get_value("Desktop Icon", icon.name, "hidden"), 0)
		self.assertFalse(frappe.db.get_value("Desktop Icon", icon.name, "parent_icon"))

	def test_patch_parents_the_icon_left_unparented_for_a_desk_app(self):
		frappe.db.set_value("Desktop Icon", self.app_icon, "link", "/app/build")
		self.insert_unlinked_workspace_icon()

		link_workspace_icons_to_app_icon_by_app.execute()

		icon = self.workspace_icon()
		self.assertEqual(icon.parent_icon, self.app_icon)
		self.assertFalse(icon.hidden)

	def test_patch_leaves_an_already_parented_icon_alone_on_a_second_run(self):
		frappe.db.set_value("Desktop Icon", self.app_icon, "link", "/app/build")
		self.insert_unlinked_workspace_icon()
		link_workspace_icons_to_app_icon_by_app.execute()
		modified = frappe.db.get_value("Desktop Icon", {"label": WORKSPACE, "icon_type": "Link"}, "modified")

		link_workspace_icons_to_app_icon_by_app.execute()

		self.assertEqual(
			frappe.db.get_value("Desktop Icon", {"label": WORKSPACE, "icon_type": "Link"}, "modified"),
			modified,
		)

	def test_get_app_icon_is_the_oldest_when_an_app_has_two_app_icons(self):
		twin = frappe.get_doc(
			doctype="Desktop Icon",
			label="Framework Twin",
			icon_type="App",
			link_type="External",
			link="/app/build",
			app="frappe",
		).insert(ignore_links=True)
		# creation decides, whatever order the rows come back in: age the twin below the original
		frappe.db.set_value("Desktop Icon", twin.name, "creation", "2000-01-01 00:00:00")

		self.assertEqual(get_app_icon("frappe"), twin.name)
