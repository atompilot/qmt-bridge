import pandas as pd

from qmt_bridge.server.helpers import _numpy_to_python
from qmt_bridge.server.models import QueryDataRequest
from qmt_bridge.server.trading.manager import _normalize_user_param


def test_numpy_to_python_converts_dataframe_to_records():
    df = pd.DataFrame(
        [
            {
                "account_id": "8886921016",
                "stock_code": "159949.SZ",
                "traded_amount": 946.5,
            }
        ]
    )

    assert _numpy_to_python(df) == [
        {
            "account_id": "8886921016",
            "stock_code": "159949.SZ",
            "traded_amount": 946.5,
        }
    ]


def test_query_data_request_accepts_dict_user_param():
    req = QueryDataRequest(
        account_id="8886921016",
        result_path=r"C:\dev\qmt-bridge\deal-2y.csv",
        data_type="deal",
        start_time="20240611",
        end_time="20260611",
        user_param={},
    )

    assert req.user_param == {}


def test_normalize_user_param_accepts_legacy_empty_string():
    assert _normalize_user_param("") == {}
    assert _normalize_user_param("{}") == {}
    assert _normalize_user_param({"foo": "bar"}) == {"foo": "bar"}
