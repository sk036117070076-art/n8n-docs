import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

if str(REPO_ROOT) not in sys.path:
	sys.path.insert(0, str(REPO_ROOT))


def _load_module(name, path):
	spec = importlib.util.spec_from_file_location(name, path)
	module = importlib.util.module_from_spec(spec)
	sys.modules[name] = module
	spec.loader.exec_module(module)
	return module


@pytest.fixture(scope="session")
def pageinfo():
	return _load_module("pageinfo", REPO_ROOT / "_doctools" / "pageinfo.py")


@pytest.fixture(scope="session")
def change_link_style():
	return _load_module("change_link_style", REPO_ROOT / "_doctools" / "change_link_style.py")


class FakeEnv:
	"""Minimal stand-in for the mkdocs-macros env object passed to define_env."""

	def __init__(self):
		self.macros = {}

	def macro(self, func):
		self.macros[func.__name__] = func
		return func


@pytest.fixture
def macros(monkeypatch):
	"""Return the macros registered by main.define_env, with templates enabled."""
	monkeypatch.delenv("NO_TEMPLATE", raising=False)
	import main

	env = FakeEnv()
	main.define_env(env)
	return env.macros
