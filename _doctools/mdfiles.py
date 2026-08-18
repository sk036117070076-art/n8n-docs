#!/usr/bin/env python3
"""Shared helpers for scripts that work with the Markdown files in the docs."""
from pathlib import Path

def find_markdown_files(directory):
	"""Return a list of path objects for all markdown files in the given directory."""
	return list(Path(directory).rglob("*.[mM][dD]"))
