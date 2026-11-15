"""公众号转换的单元测试。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from heiban.wechat.converter import convert_markdown, extract_math, MathStore
from heiban.wechat.theme import THEMES, theme_names


def test_inline_styles_applied():
    html, stats = convert_markdown("# 标题\n\n正文段落。\n")
    assert 'style="' in html
    assert "<h1" in html and "标题" in html
    assert stats["math"] == 0


def test_display_math_becomes_block():
    html, stats = convert_markdown("设 $x$ 满足\n\n\\[\na=b\n\\]\n")
    assert stats["math"] == 2
    # 行间公式被包成居中的 section，而不是塞在 <p> 里
    assert '<section style="text-align:center' in html
    assert "<p><section" not in html


def test_lists_have_custom_markers():
    html, _ = convert_markdown("- 甲\n- 乙\n\n1. 一\n2. 二\n")
    assert "•" in html          # 无序列表自绘圆点
    assert ">1.<" in html or "1." in html
    assert "list-style:none" in html


def test_table_inline_styles():
    html, _ = convert_markdown("| a | b |\n|---|---|\n| 1 | 2 |\n")
    assert "<table" in html and "<th" in html and "<td" in html


def test_code_block_highlighted():
    html, _ = convert_markdown("```python\ndef f(x):\n    return x\n```\n")
    assert "<pre" in html and "<code" in html
    assert "style=" in html


def test_math_extraction_protects_code():
    store = MathStore()
    text = "行内 $x$ 与代码 `$y$` 以及\n\n```\n$z$\n```\n"
    out = extract_math(text, store)
    assert len(store.texs) == 1 and store.texs[0] == "x"
    assert "`$y$`" in out


def test_themes():
    assert set(theme_names()) == {"default", "green", "black", "minimal"}
    assert "plain" in THEMES and "plain" not in theme_names()


def test_reading_time_block():
    html, stats = convert_markdown("这是一段中文，用来测试字数。\n\n再来一句。\n")
    assert "阅读大约需" in html
    assert stats["words"] >= 10
    html2, _ = convert_markdown("文字", show_reading_time=False)
    assert "阅读大约需" not in html2


def test_link_footnotes():
    html, stats = convert_markdown("见 [文档](https://example.com)。\n")
    assert "参考链接" in html and "example.com" in html


def test_svg_is_self_contained():
    """公众号编辑器会剥掉 <defs>/<use>，SVG 必须自包含。"""
    html, stats = convert_markdown("行内 $x^2$。\n\n\\[\na=b\n\\]\n")
    assert stats["math_ok"] == 2
    assert "<use" not in html and "<defs" not in html
    assert 'style="max-width:100%;' in html


def test_svg_uses_px_units():
    """ex 单位在公众号里常被判为无效，统一换算成 px。"""
    html, _ = convert_markdown("$x$")
    import re

    assert 'width="' in html
    assert not re.search(r'(width|height)="[\d.]+ex"', html)


def test_soft_line_break_kept():
    """单换行要保留成 <br>，否则题干里的 (1)(2)(3) 会挤成一行。"""
    html, _ = convert_markdown("(1) 第一项\n(2) 第二项\n")
    assert "<br" in html


def test_png_math_mode():
    html, stats = convert_markdown("$a$ 和 $b$", math_mode="png")
    assert "data:image/png;base64," in html
    assert stats["math_ok"] == 2
