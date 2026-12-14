"""Service 层测试：ErrorId 翻译、协议错误信封、分页聚合与护栏。"""

import pytest

from tdxcli.exceptions import TdxBusinessError
from tdxcli.service.base import BaseService


class FakeDao:
    """脚本化 DAO：按序返回预设响应，记录收到的请求。"""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def post(self, method, params):
        self.calls.append((method, params))
        return self.responses.pop(0)

    def close(self):
        pass


class TestErrorTranslation:
    def test_errorid_not_zero_raises(self):
        svc = BaseService(FakeDao([{"ErrorId": "5", "Msg": "无数据"}]))
        with pytest.raises(TdxBusinessError) as exc:
            svc.call("x", {})
        assert exc.value.error_id == "5"

    def test_errorid_zero_ok(self):
        svc = BaseService(FakeDao([{"ErrorId": "0", "Value": 1}]))
        assert svc.call("x", {})["Value"] == 1

    def test_missing_errorid_ok(self):
        svc = BaseService(FakeDao([{"Date": ["20260101"]}]))
        assert svc.call("x", {})["Date"] == ["20260101"]

    def test_protocol_error_envelope_raises(self):
        raw = {"id": 1, "error": {"code": -32601, "message": "MCP不支持该tqcenter方法名"}}
        svc = BaseService(FakeDao([raw]))
        with pytest.raises(TdxBusinessError) as exc:
            svc.call("get_version", {})
        assert "-32601" in str(exc.value)


class TestPagination:
    def test_no_pagination_fields_single_call(self):
        raw = {"ErrorId": "0", "Value": {"A.SH": {"Close": [1]}}}
        dao = FakeDao([raw])
        out = BaseService(dao).call_paged("m", {})
        assert out["Value"]["A.SH"]["Close"] == [1]
        assert len(dao.calls) == 1

    def test_two_pages_merged(self):
        page0 = {"has_more": True, "next_stock_page_index": 1, "stock_page_index": 0,
                 "Value": {"A.SH": {"Close": [1]}}}
        page1 = {"has_more": False, "next_stock_page_index": None, "stock_page_index": 1,
                 "Value": {"B.SZ": {"Close": [2]}}}
        dao = FakeDao([page0, page1])
        out = BaseService(dao).call_paged("m", {"count": 5})
        assert sorted(out["Value"]) == ["A.SH", "B.SZ"]
        assert out["has_more"] is False
        assert out["merged_pages"] == 2
        # 第二次请求带上了翻页参数
        assert dao.calls[1][1]["stock_page_index"] == 1
        assert dao.calls[1][0] == dao.calls[0][0] == "m"

    def test_non_advancing_page_guard(self):
        # 服务端忽略翻页参数（每页都返回 page0）→ 护栏应终止循环而不是死循环
        page = {"has_more": True, "next_stock_page_index": 1, "stock_page_index": 0,
                "Value": {"A.SH": {"Close": [1]}}}
        dao = FakeDao([page] * 10)
        out = BaseService(dao).call_paged("m", {})
        assert len(dao.calls) == 2  # 首页 + 一次重试（页码未前进即断）
        assert out["Value"]["A.SH"]["Close"] == [1]

    def test_three_pages_merged(self):
        pages = [
            {"has_more": True, "next_stock_page_index": 1, "stock_page_index": 0,
             "Value": {"A.SH": {"Close": [1]}}},
            {"has_more": True, "next_stock_page_index": 2, "stock_page_index": 1,
             "Value": {"B.SZ": {"Close": [2]}}},
            {"has_more": False, "next_stock_page_index": None, "stock_page_index": 2,
             "Value": {"C.SH": {"Close": [3]}}},
        ]
        out = BaseService(FakeDao(pages)).call_paged("m", {})
        assert sorted(out["Value"]) == ["A.SH", "B.SZ", "C.SH"]
