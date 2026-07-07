"""Shared test fixtures for QMT Bridge."""

from __future__ import annotations

import sys
import types

import pytest


class FakeXtData:
    """Small xtdata stub used by app wiring tests."""

    def get_sector_list(self):
        return ["测试板块"]


class FakeXtQuantTrader:
    def __init__(self, path, session_id):
        self.path = path
        self.session_id = session_id
        self.callback = None

    def register_callback(self, callback):
        self.callback = callback

    def start(self):
        return None

    def connect(self):
        return 0

    def subscribe(self, account):
        return 0

    def stop(self):
        return None


class FakeStockAccount:
    def __init__(self, account_id):
        self.account_id = account_id


@pytest.fixture(autouse=True)
def fake_xtquant(monkeypatch):
    """Install a fake xtquant package before server modules are imported."""
    xtquant = types.ModuleType("xtquant")
    xtdata = FakeXtData()
    xtquant.xtdata = xtdata

    xttrader = types.ModuleType("xtquant.xttrader")
    xttrader.XtQuantTrader = FakeXtQuantTrader

    xttype = types.ModuleType("xtquant.xttype")
    xttype.StockAccount = FakeStockAccount

    monkeypatch.setitem(sys.modules, "xtquant", xtquant)
    monkeypatch.setitem(sys.modules, "xtquant.xtdata", xtdata)
    monkeypatch.setitem(sys.modules, "xtquant.xttrader", xttrader)
    monkeypatch.setitem(sys.modules, "xtquant.xttype", xttype)

    yield xtquant
