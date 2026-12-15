"""--output/-o 输出到文件测试：文件内容 / 编码 / stdout 保持干净 / 坏路径。"""

import csv
import json

import pytest
from typer.testing import CliRunner

from tdxcli.app import app
from tdxcli.exceptions import ParamError, TdxcliError
from tdxcli.view.render import render

runner = CliRunner()

KLINE_RAW = {
    "ErrorId": "0",
    "Value": {"688318.SH": {"Close": ["57.55"], "Date": ["20261214"], "ErrorId": "0"}},
}


def exit_code(result) -> int:
    exc = result.exception
    if isinstance(exc, SystemExit):
        return exc.code if isinstance(exc.code, int) else 0
    if isinstance(exc, TdxcliError):
        return exc.exit_code
    return result.exit_code


class TestRenderToFile:
    def test_json_file(self, tmp_path):
        out = tmp_path / "out.json"
        render(KLINE_RAW, "json", output=str(out))
        data = json.loads(out.read_text(encoding="utf-8"))
        assert data["Value"]["688318.SH"]["Close"] == ["57.55"]

    def test_csv_file_bom_for_excel(self, tmp_path):
        out = tmp_path / "out.csv"
        render(KLINE_RAW, "csv", output=str(out))
        raw_bytes = out.read_bytes()
        assert raw_bytes.startswith(b"\xef\xbb\xbf")  # utf-8-sig BOM，Excel 直开不乱码
        rows = list(csv.reader(out.read_text(encoding="utf-8-sig").splitlines()))
        assert rows[0] == ["code", "idx", "Close", "Date"]
        assert rows[1][:3] == ["688318.SH", "0", "57.55"]

    def test_table_file_no_terminal_truncation(self, tmp_path):
        out = tmp_path / "out.txt"
        raw = {"Value": {"688318.SH": {
            "Close": ["57.55"], "Date": ["20261214"],
            "SomeVeryLongFieldName": ["1.0"], "ErrorId": "0"}}}
        render(raw, "table", output=str(out))
        text = out.read_text(encoding="utf-8")
        assert "SomeVeryLongFieldName" in text  # 落盘固定宽度，不按终端 80 列截断
        assert "57.55" in text

    def test_stdout_untouched_when_file(self, tmp_path, capsys):
        out = tmp_path / "out.json"
        render(KLINE_RAW, "json", output=str(out))
        assert capsys.readouterr().out == ""  # 终端/管道不产生输出

    def test_bad_dir_exit_2(self, tmp_path):
        with pytest.raises(ParamError):
            render(KLINE_RAW, "json", output=str(tmp_path / "no_such_dir" / "a.json"))

    def test_csv_fallback_goes_into_file(self, tmp_path, capsys):
        out = tmp_path / "out.csv"
        render([1, {"mixed": 1}], "csv", output=str(out))  # 混合列表无法成表
        # 降级 JSON 也落盘；文件编码随打开时的 fmt（csv=utf-8-sig），读取时剥 BOM
        data = json.loads(out.read_text(encoding="utf-8-sig"))
        assert data == [1, {"mixed": 1}]
        assert "降级" in capsys.readouterr().err


class TestCliOutputOption:
    @pytest.fixture
    def fake_dao(self, monkeypatch):
        holder = {}

        def _factory(channel=None, url=None, timeout=None):
            class D:
                calls = []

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

    def test_kline_to_csv_file(self, fake_dao, tmp_path):
        out = tmp_path / "k.csv"
        fake_dao["responses"] = [KLINE_RAW]
        result = runner.invoke(app, ["--format", "csv", "--output", str(out),
                                     "market", "kline", "688318.SH", "--count", "1"])
        assert exit_code(result) == 0
        rows = list(csv.reader(out.read_text(encoding="utf-8-sig").splitlines()))
        assert "Close" in rows[0]
        assert result.output == ""  # stdout 干净

    def test_output_requires_format_default_table(self, fake_dao, tmp_path):
        out = tmp_path / "t.txt"
        fake_dao["responses"] = [KLINE_RAW]
        result = runner.invoke(app, ["--output", str(out),
                                     "market", "kline", "688318.SH", "--count", "1"])
        assert exit_code(result) == 0
        assert "Close" in out.read_text(encoding="utf-8")

    def test_bad_output_dir_exit_2(self, fake_dao, tmp_path):
        fake_dao["responses"] = [KLINE_RAW]
        result = runner.invoke(app, ["--output", str(tmp_path / "nope" / "a.json"),
                                     "market", "kline", "688318.SH"])
        assert exit_code(result) == 2
