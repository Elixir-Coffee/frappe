from werkzeug.wrappers import Response

import frappe
from frappe import _
from frappe.permissions import handle_does_not_exist_error
from frappe.utils.error import log_error_snapshot
from frappe.website.page_renderers.error_page import ErrorPage
from frappe.website.page_renderers.not_found_page import NotFoundPage
from frappe.website.page_renderers.not_permitted_page import NotPermittedPage
from frappe.website.page_renderers.redirect_page import RedirectPage
from frappe.website.path_resolver import PathResolver


def get_response(path=None, http_status_code=200) -> Response:
	"""Resolves path and renders page"""
	path = path or frappe.local.request.path
	endpoint = path

	try:
		path_resolver = PathResolver(path, http_status_code)
		endpoint, renderer_instance = path_resolver.resolve()
		return renderer_instance.render()

	except Exception as e:
		return handle_exception(e, endpoint, path, http_status_code)


@handle_does_not_exist_error
def handle_exception(e, endpoint, path, http_status_code):
	if isinstance(e, frappe.Redirect):
		return RedirectPage(endpoint or path, e.http_status_code).render()

	# The request's code is 200 unless a caller says otherwise, and `code or 404` keeps a 200:
	# a renderer that raised PageDoesNotExistError answered the Not Found page with status 200,
	# so a missing /file/ was cached and indexed as a page (PR-Foundry/framework#368). Only an
	# error code the caller passed in explicitly survives; anything else is the exception's own.
	error_code = http_status_code if http_status_code and http_status_code >= 400 else None

	if isinstance(e, frappe.PermissionError):
		return NotPermittedPage(endpoint, error_code or 403, exception=e).render()

	if isinstance(e, frappe.PageDoesNotExistError):
		return NotFoundPage(endpoint, error_code or 404).render()

	if isinstance(e, frappe.DoesNotExistError):
		return ErrorPage(
			exception=e,
			title=_("Not Found"),
			message=_("The resource you are looking for is not available"),
		).render()

	page = ErrorPage(exception=e)
	# A rendered error page is a handled exception, so app.py's ">= 500 -> log" rule never
	# sees it and the real fault went unrecorded. Log BEFORE rendering, so a broken error
	# page cannot replace it in the Error Log either (PR-Foundry/framework#267).
	if page.http_status_code >= 500:
		log_error_snapshot(e)
	return page.render()


def get_response_content(path=None, http_status_code=200) -> str:
	response = get_response(path, http_status_code)
	return str(response.data, "utf-8")


def get_response_without_exception_handling(path=None, http_status_code=200) -> Response:
	"""Resolves path and renders page.

	Note: This doesn't do any exception handling and assumes you'll implement the exception
	handling that's required."""
	path = path or frappe.local.request.path

	path_resolver = PathResolver(path, http_status_code)
	_endpoint, renderer_instance = path_resolver.resolve()
	return renderer_instance.render()
