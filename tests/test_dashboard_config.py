"""Dashboard configuration persistence tests."""

from __future__ import annotations

import importlib.util
import json
import sys
import types
from pathlib import Path


def _load_sidebar_module(monkeypatch):
    monkeypatch.setitem(sys.modules, "streamlit", types.SimpleNamespace())
    path = Path(__file__).resolve().parents[1] / "dashboard" / "_sidebar.py"
    spec = importlib.util.spec_from_file_location("dashboard_sidebar_for_test", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_dashboard_config_does_not_persist_api_key(tmp_path, monkeypatch):
    sidebar = _load_sidebar_module(monkeypatch)
    monkeypatch.setattr(sidebar, "_CONFIG_PATH", tmp_path / "dashboard_config.json")

    sidebar._save_config("127.0.0.1", 8000, "secret-api-key")

    saved = json.loads(sidebar._CONFIG_PATH.read_text(encoding="utf-8"))
    assert saved == {"host": "127.0.0.1", "port": 8000}
