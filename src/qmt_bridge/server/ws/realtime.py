"""实时行情 WebSocket 端点 — /ws/realtime。

本模块提供实时行情数据的 WebSocket 推送服务。

使用流程：
1. 客户端建立 WebSocket 连接
2. 客户端发送 JSON 订阅请求：{"stocks": ["000001.SZ"], "period": "tick"}
3. 服务端通过 xtdata.subscribe_quote 订阅行情
4. xtdata 在后台线程中推送行情数据，通过 asyncio.run_coroutine_threadsafe
   桥接到 WebSocket 发送给客户端
5. 客户端可在连接内继续发送 subscribe/unsubscribe/set 消息更新订阅
6. 客户端断开连接时自动取消订阅

实时 K 线构建（REST 拉历史 + WS 推增量）：
    period 不仅支持 "tick"，也支持 "1m"/"5m"/"1d" 等 K 线周期。
    subscribe_quote(period="1m") 推送的是 xtdata 聚合好的分钟 K 线柱，
    而非原始 tick，客户端无需自行合成。

    客户端标准用法：
    1. 先调 REST GET /api/market/market_data_ex (period="1m") 拉取历史 K 线
    2. 再连本 WS 端点，订阅相同周期 {"stocks": [...], "period": "1m"}
    3. 收到推送后按时间戳与本地数组末尾比较：
       - 时间戳相同 → 更新最后一根（盘中未完结柱）
       - 时间戳更大 → 追加新柱
"""

import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from xtquant import xtdata

from ..helpers import _numpy_to_python

router = APIRouter()


@router.websocket("/ws/realtime")
async def ws_realtime(ws: WebSocket):
    """实时行情 WebSocket 端点。

    接受客户端的行情订阅请求，将 xtdata 推送的实时行情数据转发给客户端。
    支持订阅多只股票，支持 tick/1m/5m/1d 等多种周期。

    协议：
        客户端发送订阅请求 JSON::

            {"stocks": ["000001.SZ", "600000.SH"], "period": "tick"}
            {"action": "subscribe", "stocks": ["300750.SZ"]}
            {"action": "unsubscribe", "stocks": ["600000.SH"]}
            {"action": "set", "stocks": ["000001.SZ"], "period": "1m"}

        服务端持续推送行情数据 JSON，直到客户端断开连接。
    """
    await ws.accept()
    seq_by_stock: dict[str, int] = {}  # stock_code -> 订阅序列号
    current_period = "tick"
    loop = asyncio.get_event_loop()

    async def _send(data):
        """异步发送数据到 WebSocket 客户端（忽略发送失败）。"""
        try:
            await ws.send_json(data)
        except Exception:
            pass

    def on_data(data):
        """xtdata 行情回调 — 在 xtdata 后台线程中被调用。

        将 numpy/pandas 数据转换为原生 Python 类型后，
        通过 run_coroutine_threadsafe 投递到 asyncio 事件循环发送。
        """
        clean = _numpy_to_python(data)
        asyncio.run_coroutine_threadsafe(_send(clean), loop)

    def _unsubscribe(stock: str):
        seq = seq_by_stock.pop(stock, None)
        if seq is not None:
            xtdata.unsubscribe_quote(seq)

    def _subscribe(stock: str):
        if not stock or stock in seq_by_stock:
            return
        seq_by_stock[stock] = xtdata.subscribe_quote(
            stock_code=stock,
            period=current_period,
            callback=on_data,
        )

    def _set_subscription(stocks: list[str]):
        target = {stock for stock in stocks if stock}
        for stock in list(set(seq_by_stock) - target):
            _unsubscribe(stock)
        for stock in sorted(target - set(seq_by_stock)):
            _subscribe(stock)

    try:
        while True:
            msg = await ws.receive_text()
            payload = json.loads(msg)
            action = payload.get("action", "set")
            stocks: list[str] = payload.get("stocks", [])
            period: str = payload.get("period", current_period)

            if action not in {"set", "subscribe", "unsubscribe"}:
                await ws.send_json({
                    "type": "error",
                    "error": f"unsupported action: {action}",
                })
                continue

            if period != current_period:
                for stock in list(seq_by_stock):
                    _unsubscribe(stock)
                current_period = period

            if action == "set":
                _set_subscription(stocks)
            elif action == "subscribe":
                for stock in stocks:
                    _subscribe(stock)
            elif action == "unsubscribe":
                for stock in stocks:
                    _unsubscribe(stock)

    except WebSocketDisconnect:
        pass
    finally:
        # 清理：取消所有行情订阅
        for stock in list(seq_by_stock):
            _unsubscribe(stock)
