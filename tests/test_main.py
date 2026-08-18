import json
import urllib.parse

import pytest
import requests

import main

from conftest import FakeEnv

TEMPLATE_SEARCH_URL = "https://api.n8n.io/api/templates/search"


class FakeResponse:
	def __init__(self, payload, error=None):
		self._payload = payload
		self._error = error

	def raise_for_status(self):
		if self._error is not None:
			raise self._error

	def json(self):
		return self._payload


def workflow(id_, name, user_name="Jim"):
	return {"id": id_, "name": name, "user": {"name": user_name} if user_name else {}}


def fake_get(monkeypatch, payload=None, error=None):
	"""Patch requests.get in main and record the URLs it's called with."""
	calls = []

	def _get(url=None, *args, **kwargs):
		calls.append(url)
		if error is not None and payload is None:
			raise error
		return FakeResponse(payload, error)

	monkeypatch.setattr(main.requests, "get", _get)
	return calls


def macros_with_env(monkeypatch, no_template):
	if no_template is None:
		monkeypatch.delenv("NO_TEMPLATE", raising=False)
	else:
		monkeypatch.setenv("NO_TEMPLATE", no_template)
	env = FakeEnv()
	main.define_env(env)
	return env.macros


def test_define_env_registers_macros(macros):
	assert set(macros) == {"templatesWidget", "workflowDemo"}


def test_templates_widget_renders_three_templates(macros, monkeypatch):
	payload = {
		"workflows": [
			workflow(1, "Send Slack alerts"),
			workflow(2, "Sync Café data", user_name=None),
			workflow(3, "Backup to Drive"),
		]
	}
	calls = fake_get(monkeypatch, payload=payload)

	html = macros["templatesWidget"]("Slack", "slack")

	assert calls[0].startswith(TEMPLATE_SEARCH_URL)
	assert "rows=3" in calls[0]
	assert "search=Slack" in calls[0]
	assert html.count('class="n8n-templates-widget-template"') == 3
	assert "https://n8n.io/workflows/1-send-slack-alerts/" in html
	# Missing user names fall back to the community label
	assert "by n8n Community" in html
	# Slugs strip accents and non-word characters
	assert "https://n8n.io/workflows/2-sync-cafe-data/" in html
	assert 'href="https://n8n.io/integrations/slack/"' in html


def test_templates_widget_passes_row_count_and_encoded_title(macros, monkeypatch):
	calls = fake_get(monkeypatch, payload={"workflows": []})

	macros["templatesWidget"]("Google Drive", "google-drive", toLoad=5)

	assert "rows=5" in calls[0]
	assert "search=Google+Drive" in calls[0]


def test_templates_widget_special_cases_imap_trigger(macros, monkeypatch):
	calls = fake_get(monkeypatch, payload={"workflows": []})

	macros["templatesWidget"]("Email Trigger (IMAP)", "emailimap")

	assert "search=email+imap" in calls[0]


def test_templates_widget_falls_back_when_request_fails(macros, monkeypatch):
	fake_get(monkeypatch, error=requests.RequestException("boom"))

	html = macros["templatesWidget"]("Slack", "slack")

	assert html.startswith('<span class="n8n-templates-widget-more">')
	assert "Browse Slack integration templates" in html
	assert "n8n-templates-widget-template" not in html


def test_templates_widget_falls_back_on_http_error(macros, monkeypatch):
	fake_get(monkeypatch, payload={"workflows": []}, error=requests.HTTPError("404"))

	html = macros["templatesWidget"]("Slack", "slack")

	assert "search all templates" in html
	assert "n8n-templates-widget-template" not in html


def test_templates_widget_falls_back_with_too_few_workflows(macros, monkeypatch):
	fake_get(monkeypatch, payload={"workflows": [workflow(1, "One"), workflow(2, "Two")]})

	html = macros["templatesWidget"]("Slack", "slack")

	assert "Browse Slack integration templates" in html
	assert "n8n-templates-widget-template" not in html


def test_templates_widget_truncates_to_requested_rows(macros, monkeypatch):
	fake_get(
		monkeypatch,
		payload={"workflows": [workflow(i, f"Workflow {i}") for i in range(1, 6)]},
	)

	html = macros["templatesWidget"]("Slack", "slack", toLoad=3)

	assert html.count('class="n8n-templates-widget-template"') == 3
	assert "workflow-4" not in html


def test_templates_widget_falls_back_when_workflow_is_malformed(macros, monkeypatch):
	fake_get(
		monkeypatch,
		payload={
			"workflows": [
				workflow(1, "One"),
				{"id": 2, "user": {"name": "Jim"}},  # no name key
				workflow(3, "Three"),
			]
		},
	)

	html = macros["templatesWidget"]("Slack", "slack")

	assert "Browse all Slack integration templates" in html
	assert "n8n-templates-widget-template" not in html


def test_templates_widget_placeholder_when_templates_disabled(monkeypatch):
	macros = macros_with_env(monkeypatch, "1")

	html = macros["templatesWidget"]("Slack", "slack")

	assert html == '<div class="n8n-templates-widget"><p>Template widget placeholder.</p></div>'


def test_workflow_demo_placeholder_when_templates_disabled(monkeypatch):
	macros = macros_with_env(monkeypatch, "1")

	assert macros["workflowDemo"]("file:///anything.json") == (
		"<div class='n8n-workflow-preview'><p>Workflow preview placeholder.</p></div>"
	)


def test_workflow_demo_with_remote_url(macros, monkeypatch):
	nodes = [{"name": "Start"}]
	connections = {"Start": {}}
	payload = {
		"id": 42,
		"name": "My Workflow!",
		"workflow": {"nodes": nodes, "connections": connections, "settings": {}},
	}
	calls = fake_get(monkeypatch, payload=payload)

	html = macros["workflowDemo"]("https://api.n8n.io/api/templates/workflows/42")

	assert calls == ["https://api.n8n.io/api/templates/workflows/42"]
	assert "https://n8n.io/workflows/42-my-workflow/" in html
	assert "View template details" in html
	embedded = json.loads(urllib.parse.unquote(html.split("workflow='")[1].split("'>")[0]))
	# Only nodes and connections are embedded, not other workflow keys
	assert embedded == {"nodes": nodes, "connections": connections}


def test_workflow_demo_with_local_file(macros, monkeypatch, tmp_path):
	workflow_dir = tmp_path / "docs" / "_workflows" / "integrations"
	workflow_dir.mkdir(parents=True)
	nodes = [{"name": "Set"}]
	connections = {"Set": {}}
	(workflow_dir / "demo.json").write_text(
		json.dumps({"nodes": nodes, "connections": connections, "pinData": {}})
	)
	monkeypatch.setattr(main.os.path, "dirname", lambda _path: str(tmp_path))

	html = macros["workflowDemo"]("file:///integrations/demo.json")

	assert "href='/_workflows/integrations/demo.json'" in html
	assert "View workflow file" in html
	embedded = json.loads(urllib.parse.unquote(html.split("workflow='")[1].split("'>")[0]))
	assert embedded == {"nodes": nodes, "connections": connections}


def test_workflow_demo_requires_a_url_scheme(macros):
	with pytest.raises(ValueError, match="URL scheme"):
		macros["workflowDemo"]("integrations/demo.json")


@pytest.mark.parametrize(
	"name,expected_slug",
	[
		("Simple Title", "simple-title"),
		("Ärger with Ümlauts", "arger-with-umlauts"),
		("100% & <coffee>", "100percent-and-lesscoffeegreater"),
		("Trailing spaces   ", "trailing-spaces"),
		("Dash-separated words", "dash-separated-words"),
		("Emoji ☕ removed", "emoji-removed"),
	],
)
def test_slugify_via_workflow_urls(macros, monkeypatch, name, expected_slug):
	fake_get(
		monkeypatch,
		payload={"id": 7, "name": name, "workflow": {"nodes": [], "connections": {}}},
	)

	html = macros["workflowDemo"]("https://example.com/workflow.json")

	assert f"https://n8n.io/workflows/7-{expected_slug}/" in html


def test_slugify_rejects_non_strings(macros, monkeypatch):
	fake_get(monkeypatch, payload={"id": 7, "name": 7, "workflow": {"nodes": [], "connections": {}}})

	with pytest.raises(ValueError, match="string argument expected"):
		macros["workflowDemo"]("https://example.com/workflow.json")
