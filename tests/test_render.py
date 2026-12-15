"""View 层测试：五种数据形状识别与 table/json/csv 渲染。"""

import csv
import io
import json

from tdxcli.view import render as R


def _csv_of(raw, fields=None):
    buf = io.StringIO()
    tab = R._tabular(raw, fields)
    assert tab is not None
    headers, rows = tab
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


# docs/10 HTTP K线样本（含块内 ErrorId 标量）
KLINE_RAW = {
    "ErrorId": "0",
    "KlinePaged": True,
    "KlineTotal": {"688318.SH": 2},
    "Value": {
        "688318.SH": {
            "Amount": ["62455.38", "59548.38"],
            "Close": ["120.32", "117.84"],
            "Date": ["20260527", "20260528"],
            "Open": ["121.28", "120.30"],
            "ErrorId": "0",
        }
    },
}


class TestKlineShape:
    def test_headers_and_rows(self):
        headers, rows = R._tabular(KLINE_RAW, None)
        assert headers == ["code", "idx", "Amount", "Close", "Date", "Open"]
        assert len(rows) == 2
        assert rows[0] == ["688318.SH", 0, "62455.38", "120.32", "20260527", "121.28"]

    def test_fields_filter(self):
        headers, rows = R._tabular(KLINE_RAW, ["Date", "Close"])
        assert headers == ["code", "idx", "Date", "Close"]
        assert rows[1] == ["688318.SH", 1, "20260528", "117.84"]

    def test_fields_unknown_keeps_all(self):
        headers, _ = R._tabular(KLINE_RAW, ["Nope"])
        assert "Amount" in headers


class TestRecordShape:
    RAW = {
        "ErrorId": "0",
        "StockBatchPaged": True,
        "Value": {
            "600000.SH": {"Now": "9.07", "Volume": "517592", "Buyp": ["9.07", "9.06"]},
            "688318.SH": {"Now": "80.52", "Volume": "59628", "Buyp": ["80.50"]},
        },
    }
    RAW3 = {
        "Value": {
            "A.SH": {"Now": "1", "Volume": "10"},
            "B.SZ": {"Now": "2", "Volume": "20"},
            "C.SH": {"Now": "3", "Volume": "30"},
        },
    }

    def test_transposed_single_stock(self):
        headers, rows = R._tabular({"Value": {"A.SH": {"Now": "1", "Open": "2"}}}, None)
        assert headers == ["field", "A.SH"]
        assert ("Now", "1") in [tuple(r) for r in rows]

    def test_transposed_two_stocks(self):
        headers, rows = R._tabular(self.RAW, None)
        assert headers == ["field", "600000.SH", "688318.SH"]
        by_field = {r[0]: r for r in rows}
        assert by_field["Now"] == ["Now", "9.07", "80.52"]
        assert by_field["Buyp"] == ["Buyp", "9.07|9.06", "80.50"]  # 短列表拍平

    def test_long_format_many_stocks(self):
        headers, rows = R._tabular(self.RAW3, None)
        assert headers == ["code", "Now", "Volume"]
        assert len(rows) == 3
        assert rows[0] == ["A.SH", "1", "10"]

    def test_fields_filter_transposed(self):
        headers, rows = R._tabular(self.RAW, ["Now"])
        assert headers == ["field", "600000.SH", "688318.SH"]
        assert [r[0] for r in rows] == ["Now"]

    def test_toplevel_dict_of_dicts(self):
        headers, rows = R._tabular({"A.SH": {"Now": "1"}}, None)
        assert headers == ["field", "A.SH"]


class TestHttpWrappedShapes:
    """HTTP 网关的两类包装（2026-12-15 实测），此前都只能降级为 JSON。"""

    MORE_INFO = {"ErrorId": "0", "Value": {"HisHigh": "116.61", "HisLow": "52.41", "Zsz": "206.00"}}
    SCAN = {
        "688318.SH": {"DIF": ["-1.65", "-1.67"], "DEA": ["-1.94", "-1.88"]},
        "ErrorId": "0", "StockBatchPaged": True, "has_more_stock_batch": False,
        "next_stock_batch_index": 1, "stock_batch_count": 1,
        "stock_batch_start_index": 0, "stock_batch_end_index": 1, "stock_total": 1,
    }

    def test_value_wrapped_flat_dict_is_key_value_table(self):
        headers, rows = R._tabular(self.MORE_INFO, ["HisHigh", "HisLow"])
        assert headers == ["key", "value"]
        assert [tuple(r) for r in rows] == [("HisHigh", "116.61"), ("HisLow", "52.41")]

    def test_value_wrapped_flat_dict_all_fields(self):
        _, rows = R._tabular(self.MORE_INFO, None)
        assert [r[0] for r in rows] == ["HisHigh", "HisLow", "Zsz"]

    def test_scan_stocks_mixed_with_page_meta_is_kline_shape(self):
        headers, rows = R._tabular(self.SCAN, ["DEA"])
        assert headers == ["code", "idx", "DEA"]
        assert rows == [["688318.SH", 0, "-1.94"], ["688318.SH", 1, "-1.88"]]

    def test_xg_no_match_still_falls_back_to_json(self):
        raw = {k: v for k, v in self.SCAN.items() if not k.endswith(".SH")}
        assert R._tabular(raw, None) is None

    def test_formula_info_keeps_json_fallback(self):
        # Para/Line 是字典列表，不属于扁平字段字典
        raw = {"ErrorId": "0", "Value": {"acCode": "MACD", "Para": [{"ParaName": "SHORT"}], "LineNum": 3}}
        assert R._tabular(raw, None) is None

    def test_scan_csv_and_table_end_to_end(self, capsys):
        R.render(self.SCAN, "csv", fields=["DEA"])
        lines = capsys.readouterr().out.strip().splitlines()
        assert lines[0] == "code,idx,DEA"
        assert len(lines) == 3
        R.render(self.MORE_INFO, "table", fields=["HisHigh"])
        out = capsys.readouterr()
        assert "降级" not in out.err and "HisHigh" in out.out


class TestColumnarShape:
    def test_trading_dates(self):
        raw = {"Date": ["20260101", "20260102"], "ErrorId": "0"}
        headers, rows = R._tabular(raw, None)
        assert headers == ["Date"]
        assert rows == [["20260101"], ["20260102"]]

    def test_fields_filter(self):
        raw = {"Date": ["d1", "d2"], "Time": ["t1", "t2"], "ErrorId": "0"}
        headers, rows = R._tabular(raw, ["Time"])
        assert headers == ["Time"]
        assert rows == [["t1"], ["t2"]]


class TestScalarDictShape:
    def test_stock_info(self):
        raw = {"Name": "财富趋势", "XsFlag": "2", "Fz": ["570", "690"], "ErrorId": "0"}
        headers, rows = R._tabular(raw, None)
        assert headers == ["key", "value"]
        pairs = {r[0]: r[1] for r in rows}
        assert pairs["Name"] == "财富趋势"
        assert pairs["Fz"] == "570|690"  # 列表拍平进 value 列

    def test_errorid_hidden(self):
        _, rows = R._tabular({"Name": "x", "ErrorId": "0"}, None)
        assert "ErrorId" not in {r[0] for r in rows}

    def test_tech_keys_hidden(self):
        raw = {"Name": "x", "has_more": False, "stock_total": 1}
        _, rows = R._tabular(raw, None)
        assert {r[0] for r in rows} == {"Name"}

    def test_fields_filter(self):
        _, rows = R._tabular({"Name": "x", "XsFlag": "2"}, ["XsFlag"])
        assert [r[0] for r in rows] == ["XsFlag"]


class TestListShape:
    def test_scalar_list(self):
        headers, rows = R._tabular(["a", "b"], None)
        assert headers == ["value"]
        assert rows == ["a", "b"]

    def test_dict_list_long_table(self):
        # formula_get_all 样本：[{acCode, acName, isSys}, ...]
        raw = [{"acCode": "MA", "acName": "均线", "isSys": 1},
               {"acCode": "MACD", "acName": "平滑异同平均线", "isSys": 1}]
        headers, rows = R._tabular(raw, None)
        assert headers == ["acCode", "acName", "isSys"]
        assert rows[1] == ["MACD", "平滑异同平均线", 1]

    def test_table_scalar_rows_not_split_by_char(self, capsys):
        # 回归：tqcenter 通道交易日为标量列表，"20261210" 不得被逐字符拆成 8 列
        R.render(["20261210", "20261211"], "table")
        out = capsys.readouterr().out
        assert "20261210" in out.replace(" ", "")
        assert "│ 2 │ 0 │ 2 │" not in out  # 逐字符拆列的特征

    def test_csv_scalar_rows_not_split_by_char(self, capsys):
        R.render(["20261210", "20261211"], "csv")
        lines = capsys.readouterr().out.strip().splitlines()
        assert lines == ["value", "20261210", "20261211"]

    def test_unknown_shape_returns_none(self):
        assert R._tabular([1, {"mixed": 1}], None) is None  # 混合列表
        assert R._tabular(42, None) is None


class FakeDataFrame:
    """模拟 pandas DataFrame 的鸭子类型（values 二维列表 + index/columns）。"""

    def __init__(self, values, index, columns):
        self.values = values
        self.index = index
        self.columns = columns

    def to_dict(self, orient=None):
        return {"index": list(self.index), "columns": list(self.columns),
                "data": [list(r) for r in self.values]}


class TestDataFrameKlineShape:
    # tqcenter 1.3.6 实测方向：index=时间, columns=股票（与文档描述相反）
    RAW = {
        "Close": FakeDataFrame([[58.03, 12.1], [57.55, 11.96]],
                               ["2026-12-11", "2026-12-14"],
                               ["688318.SH", "000001.SZ"]),
        "Open": FakeDataFrame([[58.5, 12.1], [58.7, 12.06]],
                              ["2026-12-11", "2026-12-14"],
                              ["688318.SH", "000001.SZ"]),
    }

    def test_transposed_axis(self):
        headers, rows = R._tabular(self.RAW, ["Close"], )
        assert headers == ["code", "idx", "Date", "Close"]
        # 行序按股票分组；值按转置后的轴取
        assert rows[0] == ["688318.SH", 0, "2026-12-11", 58.03]
        assert rows[1] == ["688318.SH", 1, "2026-12-14", 57.55]
        assert rows[2] == ["000001.SZ", 0, "2026-12-11", 12.1]

    def test_documented_axis(self):
        # 文档方向：index=股票(1只), columns=时间(2天) → values 为 1×2
        raw = {
            "Close": FakeDataFrame([[58.03, 57.55]],
                                   ["688318.SH"], ["20261211", "20261214"]),
        }
        headers, rows = R._tabular(raw, None)
        assert rows == [
            ["688318.SH", 0, "20261211", 58.03],
            ["688318.SH", 1, "20261214", 57.55],
        ]

    def test_fields_filter(self):
        headers, rows = R._tabular(self.RAW, ["Close"])
        assert headers == ["code", "idx", "Date", "Close"]

    def test_mixed_shapes_fall_through(self):
        # DataFrame 与标量混合 → 非 DataFrame 形状，不命中
        raw = {"Close": self.RAW["Close"], "Name": "x"}
        assert R._df_kline_shape(raw, None) is None

    def test_json_output_uses_split_orient(self, capsys):
        R.render(self.RAW, "json")
        data = json.loads(capsys.readouterr().out)
        assert data["Close"]["index"] == ["2026-12-11", "2026-12-14"]
        assert data["Close"]["columns"] == ["688318.SH", "000001.SZ"]


class TestRenderOutput:
    def test_json_lossless(self, capsys):
        R.render(KLINE_RAW, "json")
        data = json.loads(capsys.readouterr().out)
        assert data["Value"]["688318.SH"]["Close"] == ["120.32", "117.84"]

    def test_csv_output(self, capsys):
        R.render(KLINE_RAW, "csv", fields=["Date", "Close"])
        lines = capsys.readouterr().out.strip().splitlines()
        assert lines[0] == "code,idx,Date,Close"
        assert len(lines) == 3

    def test_table_falls_back_to_json(self, capsys):
        R.render([1, {"mixed": 1}], "table")  # 混合列表无法成表
        err = capsys.readouterr().err
        assert "JSON" in err

    def test_bad_format_raises(self):
        import pytest
        from tdxcli.exceptions import ParamError
        with pytest.raises(ParamError):
            R.render({}, "xml")
