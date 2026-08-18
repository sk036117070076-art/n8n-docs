from pathlib import Path

import pytest


def write(path, text):
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_text(text)
	return path


@pytest.fixture
def docs_tree(tmp_path, monkeypatch):
	"""Build a repo-like tree (docs/, _snippets/, _doctools/) and chdir into _doctools."""
	write(tmp_path / "docs" / "index.md", "root index")
	write(tmp_path / "docs" / "integrations" / "index.md", "integrations index")
	write(tmp_path / "docs" / "integrations" / "slack.md", "slack page")
	write(tmp_path / "_snippets" / "note.md", "snippet")
	(tmp_path / "_doctools").mkdir()
	monkeypatch.chdir(tmp_path / "_doctools")
	return tmp_path


def test_find_markdown_files_matches_any_case(change_link_style, tmp_path):
	write(tmp_path / "lower.md", "a")
	write(tmp_path / "nested" / "UPPER.MD", "b")
	write(tmp_path / "mixed.Md", "c")
	write(tmp_path / "not-markdown.mdx", "d")

	found = {path.name for path in change_link_style.find_markdown_files(tmp_path)}

	assert found == {"lower.md", "UPPER.MD", "mixed.Md"}


@pytest.mark.parametrize(
	"file_path,expected",
	[
		("/integrations/slack.md", "/integrations/slack"),
		("/integrations/index.md", "/integrations"),
		("/index.md", "/"),
	],
)
def test_get_url_path_from_file_path(change_link_style, file_path, expected):
	assert change_link_style.get_url_path_from_file_path(Path(file_path)) == expected


def test_map_urls_to_files(change_link_style, tmp_path):
	docs = tmp_path / "docs"
	paths = [
		write(docs / "index.md", ""),
		write(docs / "integrations" / "index.md", ""),
		write(docs / "integrations" / "slack.md", ""),
	]

	assert change_link_style.map_urls_to_files(paths, docs) == {
		"/": "/index.md",
		"/integrations": "/integrations/index.md",
		"/integrations/slack": "/integrations/slack.md",
	}


def test_main_rewrites_links_in_docs_and_snippets(change_link_style, docs_tree):
	page = docs_tree / "docs" / "integrations" / "slack.md"
	page.write_text(
		"See [Slack](/integrations/slack/) and [anchor](/integrations/slack/#setup) "
		"and [no slash](/integrations/slack) and [index](/integrations/).\n"
	)
	snippet = docs_tree / "_snippets" / "note.md"
	snippet.write_text("Snippet link to [Slack](/integrations/slack/).\n")

	change_link_style.main(str(docs_tree / "docs"))

	assert page.read_text() == (
		"See [Slack](/integrations/slack.md) and [anchor](/integrations/slack.md#setup) "
		"and [no slash](/integrations/slack.md) and [index](/integrations/index.md).\n"
	)
	assert snippet.read_text() == "Snippet link to [Slack](/integrations/slack.md).\n"


def test_main_only_rewrites_known_absolute_link_targets(change_link_style, docs_tree):
	page = docs_tree / "docs" / "index.md"
	page.write_text(
		"[external](https://n8n.io/integrations/slack/) [unknown](/does/not/exist/) "
		"[image](../img/slack.png) `[code](/integrations/slack/)`\n"
	)

	# Link targets inside code spans are rewritten too
	change_link_style.main(str(docs_tree / "docs"))

	assert page.read_text() == (
		"[external](https://n8n.io/integrations/slack/) [unknown](/does/not/exist/) "
		"[image](../img/slack.png) `[code](/integrations/slack.md)`\n"
	)
