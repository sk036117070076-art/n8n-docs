import csv


def write(path, text):
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_text(text, encoding="utf-8")
	return path


def test_extract_frontmatter_and_content(pageinfo, tmp_path):
	page = write(
		tmp_path / "page.md",
		"---\ntitle: Slack node\ncontentType: [howto, reference]\n---\n# Slack\n\nSome body text.\n",
	)

	frontmatter, content = pageinfo.extract_frontmatter_and_content(page)

	assert frontmatter == {"title": "Slack node", "contentType": ["howto", "reference"]}
	assert content == "# Slack\n\nSome body text."


def test_extract_frontmatter_without_frontmatter(pageinfo, tmp_path):
	page = write(tmp_path / "page.md", "\n# Just content\n")

	frontmatter, content = pageinfo.extract_frontmatter_and_content(page)

	assert frontmatter is None
	assert content == "# Just content"


def test_extract_frontmatter_with_invalid_yaml(pageinfo, tmp_path):
	page = write(tmp_path / "page.md", "---\ntitle: [unclosed\n---\nBody\n")

	frontmatter, content = pageinfo.extract_frontmatter_and_content(page)

	assert frontmatter is None
	assert content == "Body"


def test_count_words(pageinfo):
	assert pageinfo.count_words("") == 0
	assert pageinfo.count_words("one two  three\nfour\t five") == 5


def test_find_markdown_files_is_recursive(pageinfo, tmp_path):
	write(tmp_path / "top.md", "top")
	write(tmp_path / "nested" / "deep" / "inner.md", "inner")
	write(tmp_path / "nested" / "ignored.txt", "nope")

	found = pageinfo.find_markdown_files(str(tmp_path))

	assert sorted(found) == sorted([str(tmp_path / "top.md"), str(tmp_path / "nested" / "deep" / "inner.md")])


def test_save_to_csv_pads_content_type_columns(pageinfo, tmp_path):
	out = tmp_path / "pageinfo.csv"
	data = [
		["a.md", ["howto", "reference"], 10],
		["b.md", "howto", 20],
		["c.md", "", 0],
	]

	pageinfo.save_to_csv(data, str(out))

	with open(out, newline="", encoding="utf-8") as f:
		rows = list(csv.reader(f))

	assert rows[0] == ["Filename", "WordCount", "ContentType_1", "ContentType_2"]
	assert rows[1] == ["a.md", "10", "howto", "reference"]
	assert rows[2] == ["b.md", "20", "howto", ""]
	assert rows[3] == ["c.md", "0", "", ""]


def test_save_to_csv_with_only_scalar_content_types(pageinfo, tmp_path):
	out = tmp_path / "pageinfo.csv"

	pageinfo.save_to_csv([["a.md", "howto", 3]], str(out))

	with open(out, newline="", encoding="utf-8") as f:
		rows = list(csv.reader(f))

	assert rows == [["Filename", "WordCount", "ContentType_1"], ["a.md", "3", "howto"]]


def test_main_writes_csv_and_prints(pageinfo, tmp_path, monkeypatch, capsys):
	write(tmp_path / "with_type.md", "---\ncontentType: [howto, tutorial]\n---\nfour words in body\n")
	write(tmp_path / "no_type.md", "---\ntitle: Bare\n---\ntwo words\n")
	write(tmp_path / "plain.md", "no frontmatter here at all\n")
	monkeypatch.chdir(tmp_path)

	pageinfo.main(str(tmp_path), True)

	out = capsys.readouterr().out
	assert "contentType: howto, tutorial" in out
	assert "Word Count: 4" in out
	assert f"Results saved to {pageinfo.OUTPUT_CSV}" in out

	with open(tmp_path / pageinfo.OUTPUT_CSV, newline="", encoding="utf-8") as f:
		rows = {row[0].split("/")[-1]: row[1:] for row in list(csv.reader(f))[1:]}

	assert rows["with_type.md"] == ["4", "howto", "tutorial"]
	assert rows["no_type.md"] == ["2", "", ""]
	assert rows["plain.md"] == ["5", "", ""]


def test_main_without_markdown_files_writes_nothing(pageinfo, tmp_path, monkeypatch, capsys):
	monkeypatch.chdir(tmp_path)

	pageinfo.main(str(tmp_path), False)

	assert capsys.readouterr().out == ""
	assert not (tmp_path / pageinfo.OUTPUT_CSV).exists()


def test_main_without_print_only_reports_csv(pageinfo, tmp_path, monkeypatch, capsys):
	write(tmp_path / "page.md", "---\ncontentType: howto\n---\nbody\n")
	monkeypatch.chdir(tmp_path)

	pageinfo.main(str(tmp_path), False)

	out = capsys.readouterr().out
	assert out.strip() == f"Results saved to {pageinfo.OUTPUT_CSV}"
