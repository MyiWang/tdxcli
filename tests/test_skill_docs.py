"""技能文档守护测试：.agents/skills/tdxcli 与 CLI 命令树保持同步。

背景：market more-info 上线时 skill 没跟上，Agent 不知道有直接命令，拉 300 根 K 线自算 52 周高低
（提交 440197b）；finance 字典还因表格列数不一致整份渲染失败（提交 8dad98a）。
这里把「每条命令都有参考、参考覆盖全部参数、引用路径都存在、没有孤儿文件、表格列数一致」变成测试。
"""

import inspect
import re
from pathlib import Path

import typer

from tdxcli.app import app

SKILL = Path(__file__).resolve().parents[1] / ".agents" / "skills" / "tdxcli"
REFS = SKILL / "references"
COMMANDS = REFS / "commands"

REQUIRED_SECTIONS = ("## 语法", "## 参数", "## 输入", "## 输出", "## 示例", "## 已知行为")

# references/<目录>/<文件>.md（可含 <占位符>）
FILE_PATH_RE = re.compile(r"references/((?:[\w\-.<>]+/)*[\w\-.<>]+\.md)")
# 省略了 references/ 前缀的写法，如 `commands/market-kline.md`
BARE_PATH_RE = re.compile(r"(?<![\w/<])((?:conventions|commands|fields|call|constants|finance)/[\w\-.<>]+\.md)")


def leaf_commands():
    """(组名, 命令名, 回调函数)；顶层命令（call）的组名为空串。"""
    out = []
    for group in app.registered_groups:
        for cmd in group.typer_instance.registered_commands:
            out.append((group.name, cmd.name, cmd.callback))
    for cmd in app.registered_commands:
        out.append(("", cmd.name, cmd.callback))
    return out


def reference_path(group: str, name: str) -> Path:
    return COMMANDS / (f"{group}-{name}.md" if group else f"{name}.md")


def declared_params(callback):
    """(选项名列表, 位置参数名列表)。布尔开关的两半都算：--fill-data/--no-fill-data。"""
    options, arguments = [], []
    for pname, param in inspect.signature(callback).parameters.items():
        default = param.default
        if isinstance(default, typer.models.OptionInfo):
            for decl in default.param_decls:
                options.extend(decl.split("/"))
        elif isinstance(default, typer.models.ArgumentInfo):
            arguments.append(pname)
    return options, arguments


def all_skill_docs():
    return sorted(SKILL.rglob("*.md"))


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class TestCommandCoverage:
    def test_reference_file_per_command(self):
        for group, name, _ in leaf_commands():
            path = reference_path(group, name)
            assert path.is_file(), f"缺少命令参考: {path.relative_to(SKILL)}"

    def test_reference_covers_every_parameter(self):
        for group, name, callback in leaf_commands():
            text = read(reference_path(group, name))
            options, arguments = declared_params(callback)
            for opt in options:
                assert opt in text, f"{name} 的参考没写选项 {opt}"
            for arg in arguments:
                assert re.search(rf"^\|\s*`{arg}`\s*\|", text, re.M), \
                    f"{name} 的参数表没有位置参数 {arg} 这一行"

    def test_reference_follows_template(self):
        for group, name, _ in leaf_commands():
            text = read(reference_path(group, name))
            for section in REQUIRED_SECTIONS:
                assert section in text, f"{name} 的参考缺少小节「{section}」"

    def test_skill_index_lists_every_command(self):
        text = read(SKILL / "SKILL.md")
        for group, name, _ in leaf_commands():
            token = f"{group} {name}" if group else "call "
            assert token in text, f"SKILL.md 能力总表没有列出 {group} {name}".strip()

    def test_global_options_documented(self):
        text = read(REFS / "conventions" / "global-options.md")
        options, arguments = declared_params(app.registered_callback.callback)
        assert not arguments
        for opt in options:
            assert opt in text, f"global-options.md 没写全局选项 {opt}"


def referenced_files(text: str):
    """文本里引用到的技能文件（占位符路径展开为目录下全部文件）。"""
    files = set()
    for rel in FILE_PATH_RE.findall(text):
        if "<" in rel:
            directory = REFS / rel.rsplit("/", 1)[0]
            assert directory.is_dir(), f"占位符路径的目录不存在: references/{rel}"
            files.update(directory.glob("*.md"))
        else:
            files.add(REFS / rel)
    return files


class TestReferencesResolve:
    def test_referenced_paths_exist(self):
        for doc in all_skill_docs():
            for path in referenced_files(read(doc)):
                assert path.is_file(), f"{doc.name} 引用了不存在的文件 {path.relative_to(SKILL)}"

    def test_no_bare_reference_paths(self):
        # 路径一律写全 references/…，避免相对到哪一层说不清
        for doc in all_skill_docs():
            m = BARE_PATH_RE.search(read(doc))
            assert m is None, f"{doc.name} 的路径缺少 references/ 前缀: {m.group(1)}"

    def test_every_reference_reachable_from_skill(self):
        seen, frontier = set(), [SKILL / "SKILL.md"]
        while frontier:
            doc = frontier.pop()
            if doc in seen:
                continue
            seen.add(doc)
            frontier.extend(referenced_files(read(doc)) - seen)
        orphans = sorted(p.relative_to(SKILL).as_posix() for p in all_skill_docs() if p not in seen)
        assert not orphans, f"从 SKILL.md 出发引用不到的文件: {orphans}"


def _cells(line: str) -> int:
    """表格行的单元格数：行内代码与转义竖线不算分隔符。"""
    stripped = re.sub(r"`[^`]*`", "", line).replace("\\|", "")
    return stripped.count("|") - 1


def table_problems(text: str):
    """返回 (列数不一致的行号, 代码围栏未闭合)。"""
    bad, in_code, width = [], False, None
    for no, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            in_code = not in_code
            width = None
            continue
        if in_code:
            continue
        if line.strip().startswith("|"):
            if width is None:
                width = _cells(line)
            elif _cells(line) != width:
                bad.append(no)
        else:
            width = None
    return bad, in_code


class TestMarkdownWellFormed:
    def test_tables_have_consistent_columns(self):
        for doc in all_skill_docs():
            bad, unclosed = table_problems(read(doc))
            assert not bad, f"{doc.name} 表格列数不一致的行: {bad}"
            assert not unclosed, f"{doc.name} 的代码围栏没有闭合"
