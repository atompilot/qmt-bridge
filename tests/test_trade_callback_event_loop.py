import asyncio

from fastapi import FastAPI

from qmt_bridge.server import app as app_module
from qmt_bridge.server.config import Settings
from qmt_bridge.server.trading import manager as manager_module


class FakeCallback:
    def __init__(self):
        self.loop = None

    def set_event_loop(self, loop):
        self.loop = loop


class FakeXtTraderManager:
    def __init__(self, mini_qmt_path: str = "", account_id: str = ""):
        self.mini_qmt_path = mini_qmt_path
        self.account_id = account_id
        self._callback = FakeCallback()
        self.connected = False
        self.disconnected = False

    def connect(self):
        self.connected = True

    def disconnect(self):
        self.disconnected = True


def test_lifespan_sets_trade_callback_event_loop(monkeypatch):
    monkeypatch.setattr(
        app_module,
        "get_settings",
        lambda: Settings(
            trading_enabled=True,
            mini_qmt_path="/tmp/mini-qmt",
            trading_account_id="test-account",
        ),
    )
    monkeypatch.setattr(manager_module, "XtTraderManager", FakeXtTraderManager)

    async def run_lifespan():
        app = FastAPI()
        async with app_module._lifespan(app):
            manager = app.state.trader_manager
            assert manager.connected is True
            assert manager._callback.loop is asyncio.get_running_loop()
        assert manager.disconnected is True

    asyncio.run(run_lifespan())
