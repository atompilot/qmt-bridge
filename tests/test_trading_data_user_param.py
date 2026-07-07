from qmt_bridge.server.models import ExportDataRequest, QueryDataRequest
from qmt_bridge.server.trading.manager import XtTraderManager


class FakeTrader:
    def __init__(self):
        self.calls = []

    def export_data(self, *args):
        self.calls.append(("export_data", args))
        return 0

    def query_data(self, *args):
        self.calls.append(("query_data", args))
        return []


def make_manager():
    manager = XtTraderManager(account_id="test-account")
    manager._account = object()
    manager._trader = FakeTrader()
    return manager


def test_export_and_query_data_requests_default_user_param_to_dict():
    export_req = ExportDataRequest(result_path="/tmp/export", data_type="deal")
    query_req = QueryDataRequest(result_path="/tmp/export", data_type="deal")

    assert export_req.user_param == {}
    assert query_req.user_param == {}
    assert export_req.user_param is not query_req.user_param


def test_export_data_passes_mapping_user_param_to_xtquant():
    manager = make_manager()

    manager.export_data("/tmp/export", "deal")
    manager.export_data("/tmp/export", "deal", user_param="")
    manager.export_data("/tmp/export", "deal", user_param={"foo": "bar"})

    assert [call[1][5] for call in manager._trader.calls] == [
        {},
        {},
        {"foo": "bar"},
    ]


def test_query_data_passes_mapping_user_param_to_xtquant():
    manager = make_manager()

    manager.query_data("/tmp/export", "deal")
    manager.query_data("/tmp/export", "deal", user_param="")
    manager.query_data("/tmp/export", "deal", user_param={"foo": "bar"})

    assert [call[1][5] for call in manager._trader.calls] == [
        {},
        {},
        {"foo": "bar"},
    ]
