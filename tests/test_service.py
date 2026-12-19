"""Service 层测试：ErrorId 翻译、协议错误信封、分页聚合与护栏。"""

import pytest

from tdxcli.exceptions import TdxBusinessError
from tdxcli.service.base import BaseService
from tdxcli.service.market_service import MarketService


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

    def test_non_advancing_page_guard_raises(self):
        # 服务端忽略翻页参数（每页都返回 page0）→ 护栏终止循环；此时数据不完整，必须报错
        # 而不是把第一页当完整结果返回（exit 0 + 部分数据）
        page = {"has_more": True, "next_stock_page_index": 1, "stock_page_index": 0,
                "Value": {"A.SH": {"Close": [1]}}}
        dao = FakeDao([page] * 10)
        with pytest.raises(TdxBusinessError) as exc:
            BaseService(dao).call_paged("m", {})
        assert len(dao.calls) == 2  # 首页 + 一次重试（下标不前进即断），不会死循环
        assert "没有取完" in str(exc.value)
        assert exc.value.exit_code == 1

    def test_three_pages_merged(self):
        pages = [
            {"has_more": True, "next_stock_page_index": 1, "stock_page_index": 0,
             "Value": {"A.SH": {"Close": [1]}}},
            {"has_more": True, "next_stock_page_index": 2, "stock_page_index": 1,
             "Value": {"B.SZ": {"Close": [2]}}},
            {"has_more": False, "next_stock_page_index": 3, "stock_page_index": 2,
             "Value": {"C.SH": {"Close": [3]}}},
        ]
        out = BaseService(FakeDao(pages)).call_paged("m", {})
        assert sorted(out["Value"]) == ["A.SH", "B.SZ", "C.SH"]

    @staticmethod
    def _heavy_pages(codes: list, per_page: int = 3) -> list:
        """按网关实测形状造页：重请求每页只返回 per_page 只，next_stock_page_index 是股票下标。"""
        pages = []
        for start in range(0, len(codes), per_page):
            chunk = codes[start:start + per_page]
            last = start + per_page >= len(codes)
            pages.append({
                "ErrorId": "0", "KlinePaged": True,
                "KlineTotal": {c: 3900 for c in chunk},
                "Value": {c: {"Close": ["1"], "Date": ["20260104"], "ErrorId": "0"} for c in chunk},
                "has_more": not last, "next_stock_page_index": start + len(chunk),
                "stock_page_count": len(chunk), "stock_page_index": start,
                "stock_page_size": 100, "stock_total": len(codes),
            })
        return pages


class TestPagingCompleteness:
    """issue #1：300 只全量日线时网关每页只返回 3 只，旧的固定 50 页上限只取回 150 只，
    还把 has_more 改成 false、exit 0。合并结果必须完整，取不完必须报错。"""

    def test_heavy_request_three_per_page_all_returned(self):
        codes = [f"{i:06d}.SH" for i in range(300)]
        dao = FakeDao(TestPagination._heavy_pages(codes))
        out = BaseService(dao).call_paged("get_market_data", {"stock_list": codes, "count": -1})
        assert sorted(out["Value"]) == sorted(codes)  # 300 只一只不少
        assert out["merged_pages"] == 100             # 100 页，远超旧的 50 页上限
        assert out["has_more"] is False               # 取完了，如实为 false
        assert out["stock_total"] == 300
        # 每次续页都带全量 stock_list 和上一页给的下一个股票下标
        assert len(dao.calls) == 100
        for i, (method, params) in enumerate(dao.calls):
            assert method == "get_market_data"
            assert params["stock_list"] == codes
            assert params.get("stock_page_index", 0) == i * 3

    def test_kline_total_merged_across_pages(self):
        # 每页的 KlineTotal 只带本页股票；合并后应覆盖全部股票，而不是只有第一页的 3 个键
        codes = [f"{i:06d}.SH" for i in range(9)]
        out = BaseService(FakeDao(TestPagination._heavy_pages(codes))).call_paged(
            "get_market_data", {"stock_list": codes})
        assert sorted(out["KlineTotal"]) == sorted(codes)
        assert len(out["Value"]) == 9

    def test_page_cap_is_stock_count(self):
        # 页数上限 = 请求的股票数：服务端每页至少消耗一个下标，N 只最多 N 页。
        # 这里服务端一直说还有更多（下标每页 +1），5 只股票取 5 页后必须停下并报错
        codes = [f"{i:06d}.SH" for i in range(5)]
        pages = [{"has_more": True, "next_stock_page_index": i + 1, "stock_page_index": i,
                  "Value": {c: {"Close": ["1"]}}} for i, c in enumerate(codes)]
        pages.append(dict(pages[-1]))  # 多备一页，断言不会被取到
        dao = FakeDao(pages)
        with pytest.raises(TdxBusinessError) as exc:
            BaseService(dao).call_paged("m", {"stock_list": codes})
        assert len(dao.calls) == 5
        assert "合并页数上限（5 页）" in str(exc.value)
        assert "取回 5 只（请求 5 只）" in str(exc.value)

    def test_page_cap_fallback_without_stock_list(self):
        # 请求里没有股票列表可数（如 get_stock_list）时用固定兜底值 50 页，护栏仍在
        pages = [{"has_more_stock_batch": True, "next_stock_batch_index": i + 1,
                  "Value": {f"{i:06d}.SH": {"Now": "1"}}} for i in range(60)]
        dao = FakeDao(pages)
        with pytest.raises(TdxBusinessError) as exc:
            BaseService(dao).call_paged("get_stock_list", {"market": "5"})
        assert len(dao.calls) == 50
        assert "合并页数上限（50 页）" in str(exc.value)
        assert "取回 50 只（请求清单未知）" in str(exc.value)

    def test_has_more_without_next_index_raises(self):
        # 首页就说还有更多却不给可用的下一页下标：一次请求后即报错，不返回部分数据
        page = {"has_more": True, "next_stock_page_index": None, "Value": {"A.SH": {"Close": [1]}}}
        dao = FakeDao([page, page])
        with pytest.raises(TdxBusinessError) as exc:
            BaseService(dao).call_paged("m", {"stock_list": ["A.SH", "B.SZ"]})
        assert len(dao.calls) == 1
        assert "next_stock_page_index=None 没有越过当前下标 0" in str(exc.value)
        assert "取回 1 只（请求 2 只）" in str(exc.value)

    def test_non_dict_later_page_raises(self):
        page0 = {"has_more": True, "next_stock_page_index": 1, "Value": {"A.SH": {"Close": [1]}}}
        with pytest.raises(TdxBusinessError) as exc:
            BaseService(FakeDao([page0, None])).call_paged("m", {"stock_list": ["A.SH", "B.SZ"]})
        assert "后续页返回的不是对象" in str(exc.value)


class TestMissingStocksWarning:
    """按请求清单核对返回结果：整个没出现的股票向 stderr 提示，stdout 不受影响。"""

    def test_kline_warns_absent_codes(self, capsys):
        raw = {"ErrorId": "0", "Value": {"A.SH": {"Close": ["1"]}}}
        BaseService(FakeDao([raw])).warn_missing_stocks(raw, ["A.SH", "B.SZ", "C.SH"])
        out, err = capsys.readouterr()
        assert out == ""
        assert err.strip() == "[警告] 请求 3 只，返回 1 只；未返回：B.SZ, C.SH"

    def test_all_present_is_silent(self, capsys):
        raw = {"Value": {"A.SH": {"Close": ["1"]}, "B.SZ": {"Value": []}}}  # 取不到数据的股票仍在 Value 里
        BaseService(FakeDao([raw])).warn_missing_stocks(raw, ["A.SH", "B.SZ"])
        assert capsys.readouterr().err == ""

    def test_duplicate_requests_counted_once(self, capsys):
        raw = {"Value": {"A.SH": {"Close": ["1"]}, "B.SZ": {"Close": ["2"]}}}
        BaseService(FakeDao([raw])).warn_missing_stocks(raw, ["A.SH", "B.SZ", "A.SH"])
        assert capsys.readouterr().err == ""

    def test_long_missing_list_is_truncated(self, capsys):
        codes = [f"{i:06d}.SH" for i in range(150)]
        raw = {"Value": {}}
        BaseService(FakeDao([raw])).warn_missing_stocks(raw, codes)
        err = capsys.readouterr().err
        assert "请求 150 只，返回 0 只；未返回：000000.SH, 000001.SH" in err
        assert err.rstrip().endswith("…（共 150 只）")
        assert "000020.SH" not in err  # 只列前 20 个

    def test_non_value_shape_is_silent(self, capsys):
        # 条件选股等只返回命中股票的形状没有 Value：核对不适用
        BaseService(FakeDao([{}])).warn_missing_stocks({"000001.SZ": {"UP3": ["1"]}}, ["000001.SZ", "600519.SH"])
        BaseService(FakeDao([{}])).warn_missing_stocks(None, ["000001.SZ"])
        assert capsys.readouterr().err == ""


class TestNonPositivePriceWarning:
    """issue #2：front 对现金分红做减法，长历史高分红股票的前段价格会穿过 0。"""

    @staticmethod
    def _raw(closes, code="600519.SH"):
        return {"ErrorId": "0", "Value": {code: {
            "Close": closes, "Open": closes, "High": closes, "Low": closes,
            "Date": ["2026010%d" % (i + 1) for i in range(len(closes))], "ErrorId": "0"}}}

    def test_front_negative_close_warns_on_stderr_only(self, capsys):
        raw = self._raw(["-338.80", "0.00", "1516.44"])
        MarketService(FakeDao([raw])).warn_nonpositive_prices(raw, "front")
        out, err = capsys.readouterr()
        assert out == ""
        assert err.startswith("[警告] front 复权后有 1 只股票出现 ≤0 的价格（600519.SH 8/12 个值）：tdx 的前复权对现金分红做减法")
        assert "--dividend none" in err

    def test_front_ratio_explains_it_behaves_as_front(self, capsys):
        raw = self._raw(["-1.5", "10"])
        MarketService(FakeDao([raw])).warn_nonpositive_prices(raw, "front_ratio")
        assert "把 front_ratio 当 front 处理" in capsys.readouterr().err

    def test_none_never_warns(self, capsys):
        raw = self._raw(["-338.80", "0.00"])
        MarketService(FakeDao([raw])).warn_nonpositive_prices(raw, "none")
        assert capsys.readouterr().err == ""

    def test_positive_prices_are_silent(self, capsys):
        raw = self._raw(["35.55", "1516.44", "0.01"])
        for dv in ("front", "front_ratio", "back", "back_ratio"):
            MarketService(FakeDao([raw])).warn_nonpositive_prices(raw, dv)
        assert capsys.readouterr().err == ""

    def test_empty_block_and_non_numeric_values_ignored(self, capsys):
        # 后缀写错的股票块里只有 ErrorId 和空的 Value，不应抛错也不应计入
        raw = {"Value": {"999999.SZ": {"ErrorId": "0", "Value": []},
                         "A.SH": {"Close": ["nan", "", None, "-2.0", "3"]}}}
        MarketService(FakeDao([raw])).warn_nonpositive_prices(raw, "back")
        err = capsys.readouterr().err
        assert "1 只股票" in err and "A.SH 1/2 个值" in err and "复权价格不应 ≤0" in err

    def test_listing_capped_at_five_stocks(self, capsys):
        blocks = {f"{i:06d}.SH": {"Close": ["-1", "2"]} for i in range(7)}
        MarketService(FakeDao([blocks])).warn_nonpositive_prices({"Value": blocks}, "front")
        err = capsys.readouterr().err
        assert "7 只股票" in err and "000004.SH" in err and "000005.SH" not in err and "等）" in err

    def test_tqcenter_dataframe_shape(self, capsys):
        # tqcenter 通道：{字段: DataFrame}，实测行是时间、列是股票
        class Frame:
            def __init__(self, values, columns, index):
                self.values, self.columns, self.index = values, columns, index

        columns = ["600519.SH", "000001.SZ"]
        dates = ["2001-08-27 00:00:00", "2026-12-18 00:00:00"]
        raw = {"Close": Frame([[-338.8, 5.35], [1516.44, 8.73]], columns, dates),
               "Open": Frame([[-340.5, 5.3], [1500.0, 8.7]], columns, dates)}
        MarketService(FakeDao([raw])).warn_nonpositive_prices(raw, "front")
        err = capsys.readouterr().err
        assert "1 只股票" in err and "600519.SH 2/4 个值" in err and "000001.SZ" not in err

    def test_dataframe_documented_orientation(self, capsys):
        # 文档写的是 index=股票、columns=时间：按同一判据自适应后结果一致
        class Frame:
            def __init__(self, values, columns, index):
                self.values, self.columns, self.index = values, columns, index

        rows = ["600519.SH", "000001.SZ"]
        dates = ["2001-08-27 00:00:00", "2026-12-18 00:00:00"]
        raw = {"Close": Frame([[-338.8, 1516.44], [5.35, 8.73]], dates, rows)}
        MarketService(FakeDao([raw])).warn_nonpositive_prices(raw, "front")
        err = capsys.readouterr().err
        assert "600519.SH 1/2 个值" in err


class TestMarketServiceWarningsWired:
    """Controller 经 run_and_render 走的是 call_paged，核对必须挂在取数之后才对所有入口生效。"""

    def test_kline_checks_request_list(self, capsys):
        page = {"has_more": False, "Value": {"A.SH": {"Close": ["1", "2"]}}}
        MarketService(FakeDao([page])).kline(stock_list=["A.SH", "B.SZ"])
        assert "未返回：B.SZ" in capsys.readouterr().err

    def test_snapshot_checks_request_list(self, capsys):
        page = {"ErrorId": "0", "Error": {"B.SZ": "get market snapshot failed"},
                "Value": {"A.SH": {"Now": "1"}}}
        MarketService(FakeDao([page])).snapshot(stock_list=["A.SH", "B.SZ"])
        assert "请求 2 只，返回 1 只；未返回：B.SZ" in capsys.readouterr().err

    def test_hook_fires_on_call_paged_directly(self, capsys):
        # run_and_render 的调用路径：Controller 拼好参数直接调 call_paged
        page = {"has_more": False, "Value": {"A.SH": {"Close": ["-1", "2"]}}}
        MarketService(FakeDao([page])).call_paged(
            "get_market_data", {"stock_list": ["A.SH", "B.SZ"], "dividend_type": "front"})
        err = capsys.readouterr().err
        assert "未返回：B.SZ" in err and "出现 ≤0 的价格" in err

    def test_paged_result_still_returned_unchanged(self, capsys):
        page = {"has_more": False, "Value": {"A.SH": {"Close": ["-1"]}}}
        out = MarketService(FakeDao([page])).call_paged(
            "get_market_data", {"stock_list": ["A.SH"], "dividend_type": "front"})
        capsys.readouterr()
        assert out["Value"]["A.SH"]["Close"] == ["-1"]  # 提示不改动数据

    def test_other_methods_and_passthrough_are_silent(self, capsys):
        # 透传 call 恰好一次请求、不做编排；其他方法（如条件选股只返回命中股票）不核对
        page = {"has_more": False, "Value": {"A.SH": {"Close": ["-1"]}}}
        svc = MarketService(FakeDao([page, page, page]))
        svc.call("get_market_data", {"stock_list": ["A.SH", "B.SZ"], "dividend_type": "front"})
        svc.call_paged("formula_process_mul_zb", {"stock_list": ["A.SH", "B.SZ"], "dividend_type": 1})
        svc.call_paged("get_market_snapshot_batch", {"stock_list": ["A.SH"]})
        assert capsys.readouterr().err == ""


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

    def test_batch_guard_on_stuck_index_raises(self):
        # 偏移量不前进 → 终止循环并报错，不把第一批当完整结果返回
        batch = {"ErrorId": "0", "has_more_stock_batch": True,
                 "next_stock_batch_index": 1, "stock_batch_start_index": 0,
                 "000001.SZ": {"UP3": ["1"]}}
        dao = FakeDao([batch] * 10)
        with pytest.raises(TdxBusinessError) as exc:
            BaseService(dao).call_paged("m", {})
        assert len(dao.calls) == 2  # 下标不前进即断
        assert "next_stock_batch_index=1 没有越过当前下标 1" in str(exc.value)
