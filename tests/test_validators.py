"""Controller 层校验器测试。"""

import pytest

from tdxcli.controller import validators as V
from tdxcli.exceptions import ParamError


class TestStockCode:
    def test_valid_normalized(self):
        assert V.stock_code("688318.SH") == "688318.SH"
        assert V.stock_code("000001.sz") == "000001.SZ"  # 后缀大写归一

    def test_invalid_bare_code(self):
        with pytest.raises(ParamError):
            V.stock_code("688318")

    def test_invalid_suffix(self):
        with pytest.raises(ParamError):
            V.stock_code("600000.XX")

    def test_empty(self):
        with pytest.raises(ParamError):
            V.stock_code("  ")

    def test_codes_multiple(self):
        assert V.stock_codes(["688318.SH", "000001.SZ"]) == ["688318.SH", "000001.SZ"]

    def test_codes_rejects_all_blank(self):
        with pytest.raises(ParamError):
            V.stock_codes(["", "  "])


class TestEnums:
    def test_period_ok(self):
        assert V.period("1d") == "1d"

    def test_period_bad(self):
        with pytest.raises(ParamError):
            V.period("3d")

    def test_dividend_ok(self):
        assert V.dividend("front") == "front"

    def test_dividend_bad(self):
        with pytest.raises(ParamError):
            V.dividend("qfq")

    def test_channel_ok(self):
        assert V.channel("tqcenter") == "tqcenter"

    def test_channel_bad(self):
        with pytest.raises(ParamError):
            V.channel("grpc")

    def test_fmt_bad(self):
        with pytest.raises(ParamError):
            V.fmt("xml")


class TestMisc:
    def test_date8_empty_allowed(self):
        assert V.date8("", "--start") == ""

    def test_date8_ok(self):
        assert V.date8("20260101", "--start") == "20260101"

    def test_date8_bad(self):
        with pytest.raises(ParamError):
            V.date8("2026-01-01", "--start")

    def test_count_minus_one_ok(self):
        assert V.count(-1) == -1

    def test_count_zero_bad(self):
        with pytest.raises(ParamError):
            V.count(0)

    def test_url_ok(self):
        assert V.url("http://192.168.1.5:17709/") == "http://192.168.1.5:17709/"

    def test_url_bad(self):
        with pytest.raises(ParamError):
            V.url("ftp://x")

    def test_timeout_bad(self):
        with pytest.raises(ParamError):
            V.timeout("abc")

    def test_market_ok(self):
        assert V.market("sh") == "SH"

    def test_method_bad(self):
        with pytest.raises(ParamError):
            V.method("1bad-name")

    def test_field_list(self):
        assert V.field_list("Open, Close ,,") == ["Open", "Close"]
        assert V.field_list("") == []

    def test_config_key_bad(self):
        with pytest.raises(ParamError):
            V.config_key("nope")

    def test_tqcenter_path_warns_but_saves(self, tmp_path, capsys):
        missing = tmp_path / "no_such_dir"
        assert V.tqcenter_path(str(missing)) == str(missing)
        assert "警告" in capsys.readouterr().out
