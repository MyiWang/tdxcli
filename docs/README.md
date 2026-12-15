# docs —— 官方文档快照管理

本目录存放通达信 TdxQuant 官方文档（<https://help.tdx.com.cn/quant/>）的本地 Markdown 快照，
是 tdxcli 实现的唯一官方依据。快照按同步日期（YYMMDD）目录化管理：

```
docs/
├── README.md            # 本文件：快照登记与同步流程
├── implementing/
│   └── 261214/          # 当前实现基线快照（18 个章节目录，157 个 md）
└── archived/            # 已实现完毕的基线快照压缩包（zip），保留追溯
```

## 当前基线

| 项 | 值 |
|---|---|
| 快照目录 | `implementing/261214/` |
| 同步日期 | 2026-12-14 |
| 来源 | <https://help.tdx.com.cn/quant/> |
| 官方内容最新至 | 2026-12-11（内测版；正式版 tqcenter 1.3.6 见 2026-12-04 条目） |
| 导入 commit | `b7d566b`（feat: tdxcli Phase 1，157 个 md 一次性加入） |
| 归档状态 | 未归档（基线功能未全部实现完，留在 implementing/） |

## 同步流程（官方文档更新时）

1. **检测**：打开官方版本更新页
   <https://help.tdx.com.cn/quant/docs/markdown/mindoc-1cfsjkbf8f3is/TdxQuantVersion.html>，
   与本地 `implementing/261214/01_概述/05_版本更新说明.md` 的最新条目对比；官方出现新条目即需同步。
2. **导入**：抓取官方变更页面（快照内每个 md 头部保留 `> 来源:` 原 URL，可按图索骥），
   按原站结构放入新目录 `implementing/<同步YYMMDD>/`。
3. **回填**：核对版本页中「内测版」条目是否已转正出现具体 tqcenter 版本号；转正的接口
   回填 `tdxcli/capabilities.py` 注册表的 `min_version` 并去掉 beta 标记
   （登记规则见该模块 docstring：内测接口特殊标记、首个正式版前的接口不做版本预检）。
4. **评估实现**：diff 新旧快照，评估对 tdxcli 能力的影响（新函数 → 考虑内置命令或确认
   `call` 透传可用并补注册表；参数/返回变化 → 修对应 Service/View）。
5. **归档**：旧基线快照对应的功能全部实现完后，压缩为 `archived/<YYMMDD>.zip` 移入
   archived/，implementing/ 只保留最新基线。
6. **登记**：更新本文件的「当前基线」表。

## 引用约定

- 源码注释、skill 文档中的 `docs/NN_…` 章节号引用均指**当前基线快照**
  （`docs/implementing/<最新YYMMDD>/` 下同名目录）。
- 各快照 md 头部的 `> 来源:` 保留官方原文链接，`> 章节:` 为快照内章节归属，二者不做修改。
