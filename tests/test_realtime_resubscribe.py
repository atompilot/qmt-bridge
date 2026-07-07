import asyncio
import importlib
import json
import sys
import types

from fastapi import WebSocketDisconnect


class FakeXtdata:
    def __init__(self):
        self.next_seq = 100
        self.subscriptions = []
        self.unsubscriptions = []

    def subscribe_quote(self, stock_code, period, callback):
        self.next_seq += 1
        self.subscriptions.append({
            "seq": self.next_seq,
            "stock_code": stock_code,
            "period": period,
            "callback": callback,
        })
        return self.next_seq

    def unsubscribe_quote(self, seq):
        self.unsubscriptions.append(seq)


class FakeWebSocket:
    def __init__(self, messages):
        self.messages = list(messages)
        self.accepted = False
        self.sent = []

    async def accept(self):
        self.accepted = True

    async def receive_text(self):
        if not self.messages:
            raise WebSocketDisconnect()
        return json.dumps(self.messages.pop(0))

    async def send_json(self, data):
        self.sent.append(data)


def load_realtime_module(fake_xtdata):
    xtquant_module = types.ModuleType("xtquant")
    xtquant_module.xtdata = fake_xtdata
    sys.modules["xtquant"] = xtquant_module
    sys.modules.pop("qmt_bridge.server.ws.realtime", None)
    return importlib.import_module("qmt_bridge.server.ws.realtime")


def test_realtime_websocket_updates_subscriptions_in_one_connection():
    fake_xtdata = FakeXtdata()
    realtime = load_realtime_module(fake_xtdata)
    ws = FakeWebSocket([
        {"stocks": ["000001.SZ", "600000.SH"], "period": "tick"},
        {"action": "subscribe", "stocks": ["300750.SZ"]},
        {"action": "unsubscribe", "stocks": ["600000.SH"]},
        {"action": "set", "stocks": ["000001.SZ"], "period": "1m"},
    ])

    asyncio.run(realtime.ws_realtime(ws))

    assert ws.accepted is True
    assert [
        (sub["stock_code"], sub["period"])
        for sub in fake_xtdata.subscriptions
    ] == [
        ("000001.SZ", "tick"),
        ("600000.SH", "tick"),
        ("300750.SZ", "tick"),
        ("000001.SZ", "1m"),
    ]
    assert fake_xtdata.unsubscriptions == [102, 101, 103, 104]


def test_realtime_websocket_reports_unsupported_action():
    fake_xtdata = FakeXtdata()
    realtime = load_realtime_module(fake_xtdata)
    ws = FakeWebSocket([
        {"action": "replace", "stocks": ["000001.SZ"]},
    ])

    asyncio.run(realtime.ws_realtime(ws))

    assert ws.sent == [{
        "type": "error",
        "error": "unsupported action: replace",
    }]
    assert fake_xtdata.subscriptions == []
    assert fake_xtdata.unsubscriptions == []
