"""Safety-oriented app wiring tests."""

from fastapi.testclient import TestClient


def _build_app(settings):
    from qmt_bridge.server.app import create_app
    from qmt_bridge.server.config import reset_settings

    reset_settings(settings)
    return create_app(settings)


def test_data_routes_require_api_key_when_data_auth_enabled():
    from qmt_bridge.server.config import Settings

    app = _build_app(Settings(require_auth_for_data=True, api_key="secret"))

    with TestClient(app) as client:
        response = client.get("/api/sector/list")

    assert response.status_code == 401


def test_data_routes_accept_api_key_when_data_auth_enabled():
    from qmt_bridge.server.config import Settings

    app = _build_app(Settings(require_auth_for_data=True, api_key="secret"))

    with TestClient(app) as client:
        response = client.get("/api/sector/list", headers={"X-API-Key": "secret"})

    assert response.status_code == 200
    assert response.json() == {"sectors": ["测试板块"]}


def test_l2_thousand_websocket_is_registered():
    from qmt_bridge.server.config import Settings

    app = _build_app(Settings())

    route_paths = {getattr(route, "path", None) for route in app.routes}

    assert "/ws/l2_thousand" in route_paths


def test_openapi_version_matches_package_version():
    from qmt_bridge import __version__
    from qmt_bridge.server.config import Settings

    app = _build_app(Settings())

    assert app.version == __version__


def test_trading_callback_receives_main_event_loop():
    from qmt_bridge.server.config import Settings

    app = _build_app(
        Settings(
            trading_enabled=True,
            mini_qmt_path="/tmp/qmt",
            trading_account_id="123456",
        )
    )

    with TestClient(app):
        callback = app.state.trader_manager._callback

    assert callback._loop is not None
