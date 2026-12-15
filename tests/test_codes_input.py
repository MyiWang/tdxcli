"""--codes-file / stdin 代码输入测试（绕开命令行长度限制）。"""

import pytest
from typer.testing import CliRunner

from tdxcli.app import app
from tdxcli.controller.common import read_codes, resolve_codes
from tdxcli.exceptions import ParamError, TdxcliError

runner = CliRunner()


def exit_code(result) -> int:
    exc = result.exception
    if isinstance(exc, SystemExit):
        return exc.code if isinstance(exc.code, int) else 0
    if isinstance(exc, TdxcliError):
        return exc.exit_code
    return result.exit_code


class TestReadCodes:
    def test_file_lines(self, tmp_path):
        f = tmp_path / "codes.txt"
        f.write_text("# 注释行\n688318.SH\n\n000001.SZ\n", encoding="utf-8")
        assert read_codes(str(f)) == ["688318.SH", "000001.SZ"]

    def test_inline_separators(self, tmp_path):
        f = tmp_path / "codes.txt"
        f.write_text("688318.SH,000001.SZ 600519.SH，601318.SH\n", encoding="utf-8")
        assert read_codes(str(f)) == ["688318.SH", "000001.SZ", "600519.SH", "601318.SH"]

    def test_bom_tolerated(self, tmp_path):
        f = tmp_path / "codes.txt"
        f.write_text("688318.SH\n", encoding="utf-8-sig")  # 写入带 BOM（PowerShell 常见）
        assert read_codes(str(f)) == ["688318.SH"]

    def test_stdin(self, monkeypatch):
        import io
        import sys
        monkeypatch.setattr(sys, "stdin", io.StringIO("688318.SH\n000001.SZ\n"))
        assert read_codes("-") == ["688318.SH", "000001.SZ"]

    def test_missing_file_is_param_error(self, tmp_path):
        # 回归：此前 FileNotFoundError 直接冒出原始 traceback（exit 1），应为干净的 exit 2
        with pytest.raises(ParamError):
            read_codes(str(tmp_path / "no-such-file.txt"))

    def test_non_utf8_file_is_param_error(self, tmp_path):
        f = tmp_path / "codes_gbk.txt"
        f.write_bytes("600000.SH\n浦发银行\n".encode("gbk"))  # 含非 ASCII 的 GBK 文件
        with pytest.raises(ParamError):
            read_codes(str(f))

    def test_resolve_mutually_exclusive(self):
        with pytest.raises(ParamError):
            resolve_codes(["688318.SH"], "some_file.txt")

    def test_resolve_empty(self):
        with pytest.raises(ParamError):
            resolve_codes([], "")


class TestCliCodesFile:
    @pytest.fixture
    def fake_dao(self, monkeypatch):
        holder = {}

        def _factory(channel=None, url=None, timeout=None):
            class D:
                def __init__(self):
                    self.calls = []

                def post(self, method, params):
                    self.calls.append((method, params))
                    return holder["responses"].pop(0)

                def client_version(self):
                    return None  # 预检 fake 通道无版本

                def close(self):
                    pass

            dao = D()
            holder["dao"] = dao
            return dao

        monkeypatch.setattr("tdxcli.controller.common.create_dao", _factory)
        holder["responses"] = []
        return holder

    def test_kline_from_file(self, fake_dao, tmp_path):
        f = tmp_path / "codes.txt"
        f.write_text("688318.SH\n000001.SZ\n", encoding="utf-8")
        fake_dao["responses"] = [{"ErrorId": "0", "Value": {}}]
        result = runner.invoke(app, ["--format", "json", "market", "kline",
                                     "--codes-file", str(f), "--count", "1"])
        assert exit_code(result) == 0
        assert fake_dao["dao"].calls[0][1]["stock_list"] == ["688318.SH", "000001.SZ"]

    def test_kline_from_stdin_pipe(self, fake_dao):
        fake_dao["responses"] = [{"ErrorId": "0", "Value": {}}]
        result = runner.invoke(app, ["--format", "json", "market", "kline",
                                     "--codes-file", "-", "--count", "1"],
                               input="688318.SH\n")
        assert exit_code(result) == 0
        assert fake_dao["dao"].calls[0][1]["stock_list"] == ["688318.SH"]

    def test_both_sources_exit_2(self, fake_dao, tmp_path):
        f = tmp_path / "codes.txt"
        f.write_text("688318.SH\n", encoding="utf-8")
        result = runner.invoke(app, ["market", "kline", "000001.SZ",
                                     "--codes-file", str(f)])
        assert exit_code(result) == 2

    def test_call_params_json_from_stdin(self, fake_dao):
        fake_dao["responses"] = [{"ErrorId": "0"}]
        result = runner.invoke(app, ["call", "get_market_data", "--params-json", "-"],
                               input='{"stock_list":["688318.SH"],"count":5}')
        assert exit_code(result) == 0
        assert fake_dao["dao"].calls[0][1] == {"stock_list": ["688318.SH"], "count": 5}
