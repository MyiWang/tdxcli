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

    def client_version(self):
        return None  # 预检 fake 通道无版本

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


class TestBatchPagination:
    """批量公式的批次分页变体（has_more_stock_batch，docs/08/12 实测）。"""

    def test_two_batches_top_level_keys_merged(self):
        # HTTP 网关实测形状：偏移量元数据 + 下一页偏移；翻页请求参数是 stock_batch_start_index
        b0 = {"ErrorId": "0", "StockBatchPaged": True, "has_more_stock_batch": True,
              "next_stock_batch_index": 2, "stock_batch_start_index": 0,
              "stock_batch_end_index": 2, "stock_batch_count": 2, "stock_total": 3,
              "000001.SZ": {"UP3": ["1"]}, "600519.SH": {"UP3": ["0"]}}
        b1 = {"ErrorId": "0", "StockBatchPaged": True, "has_more_stock_batch": False,
              "next_stock_batch_index": 3, "stock_batch_start_index": 2,
              "stock_batch_end_index": 3, "stock_batch_count": 1, "stock_total": 3,
              "688318.SH": {"UP3": ["1"]}}
        dao = FakeDao([b0, b1])
        out = BaseService(dao).call_paged("formula_process_mul_xg", {})
        assert sorted(out) == ["000001.SZ", "600519.SH", "688318.SH",
                               "ErrorId", "StockBatchPaged", "merged_pages"] or \
            all(k in out for k in ("000001.SZ", "600519.SH", "688318.SH"))
        assert out["has_more_stock_batch"] is False
        assert dao.calls[1][1]["stock_batch_start_index"] == 2
        # 网关不认 stock_batch_index（实测会重复返回第一页，超出 400 只的部分静默丢失）
        assert "stock_batch_index" not in dao.calls[1][1]

    def test_batch_beyond_400_all_returned(self):
        # 回归：快照批量 450 只，网关每批 400 只，两页合并后必须一只不少
        codes = [f"{i:06d}.SZ" for i in range(450)]
        b0 = {"ErrorId": "0", "StockBatchPaged": True, "has_more_stock_batch": True,
              "next_stock_batch_index": 400, "stock_batch_start_index": 0,
              "stock_batch_end_index": 400, "stock_batch_count": 400, "stock_total": 450,
              "Value": {c: {"Now": "1"} for c in codes[:400]}}
        b1 = {"ErrorId": "0", "StockBatchPaged": True, "has_more_stock_batch": False,
              "next_stock_batch_index": 450, "stock_batch_start_index": 400,
              "stock_batch_end_index": 450, "stock_batch_count": 50, "stock_total": 450,
              "Value": {c: {"Now": "1"} for c in codes[400:]}}
        dao = FakeDao([b0, b1])
        out = BaseService(dao).call_paged("get_market_snapshot_batch", {"stock_list": codes})
        assert len(out["Value"]) == 450
        assert out["merged_pages"] == 2
        assert dao.calls[1][1]["stock_batch_start_index"] == 400
        assert dao.calls[1][1]["stock_list"] == codes  # 翻页请求沿用原参数

    def test_batch_guard_on_stuck_index(self):
        batch = {"ErrorId": "0", "has_more_stock_batch": True,
                 "next_stock_batch_index": 1, "stock_batch_start_index": 0,
                 "000001.SZ": {"UP3": ["1"]}}
        dao = FakeDao([batch] * 10)
        out = BaseService(dao).call_paged("m", {})
        assert len(dao.calls) == 2  # 页码不前进即断
        assert out["000001.SZ"]["UP3"] == ["1"]
