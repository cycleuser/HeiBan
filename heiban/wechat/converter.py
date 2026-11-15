"""Markdown → 公众号可粘贴的 HTML。

几个关键约束决定了实现方式：

1. 公众号编辑器会丢掉 ``<style>``、``<script>``、``class`` 里的样式，
   所以每个元素的样式必须写成 ``style=""`` 内联属性；
2. ``<ul>``/``<ol>`` 的原生序号在粘贴时经常丢失，因此列表序号自己画成
   ``<span>``，而不是依赖 ``list-style``；
3. 公式不能靠 JS 渲染，转成内联 ``<svg>``（见 :mod:`math_renderer`）；
4. 代码高亮同样要内联，用 Pygments 直接输出带 ``style`` 的 ``<span>``。

转换流程：抽出公式 → markdown 解析 → 逐 token 输出内联样式 → 回填公式 SVG。
"""

from __future__ import annotations

import html
import math
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from markdown_it import MarkdownIt

from . import math_renderer
from .theme import DEFAULT_THEME, get_theme

# ---------------------------------------------------------------------------
# 公式抽取
# ---------------------------------------------------------------------------

_MATH_DISPLAY = re.compile(r"\$\$(.+?)\$\$|\\\[(.+?)\\\]", re.S)
_MATH_INLINE = re.compile(r"(?<!\\)\$(?!\$)(.+?)(?<!\\)\$|\\\((.+?)\\\)", re.S)

_PH = "@@HEIBANMATH%d@@"


@dataclass
class MathStore:
    """公式原文与渲染结果的登记表。"""

    texs: List[str] = field(default_factory=list)
    displays: List[bool] = field(default_factory=list)

    def add(self, tex: str, display: bool) -> str:
        self.texs.append(tex.strip())
        self.displays.append(display)
        return _PH % (len(self.texs) - 1)


def _protect_code_spans(text: str) -> Tuple[str, List[str]]:
    """把围栏代码块与行内代码先换成占位符，避免公式规则误伤。"""
    blocks: List[str] = []

    def stash(m: re.Match) -> str:
        blocks.append(m.group(0))
        return "@@HEIBANCODE%d@@" % (len(blocks) - 1)

    text = re.sub(r"^(`{3,}|~{3,})[^\n]*\n.*?\n\1\s*$", stash, text, flags=re.S | re.M)
    text = re.sub(r"`[^`\n]+`", stash, text)
    return text, blocks


def _restore_code_spans(text: str, blocks: List[str]) -> str:
    for i, b in enumerate(blocks):
        text = text.replace("@@HEIBANCODE%d@@" % i, b)
    return text


def extract_math(text: str, store: MathStore) -> str:
    """把正文里的公式换成占位符，原文记进 store。"""
    protected, code_blocks = _protect_code_spans(text)

    def disp(m: re.Match) -> str:
        tex = m.group(1) or m.group(2) or ""
        return "\n\n" + store.add(tex, True) + "\n\n"

    def inl(m: re.Match) -> str:
        tex = m.group(1) or m.group(2) or ""
        return store.add(tex, False)

    protected = _MATH_DISPLAY.sub(disp, protected)
    protected = _MATH_INLINE.sub(inl, protected)
    return _restore_code_spans(protected, code_blocks)


# ---------------------------------------------------------------------------
# 代码高亮
# ---------------------------------------------------------------------------


def highlight_code(code: str, lang: str, inline_bg: str = "#f6f8fa") -> str:
    """Pygments 高亮，输出带内联样式的 <span>。"""
    from pygments import highlight as pyg_highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import TextLexer, get_lexer_by_name

    try:
        lexer = get_lexer_by_name(lang) if lang else TextLexer()
    except Exception:
        lexer = TextLexer()

    formatter = HtmlFormatter(nowrap=True, style="default")
    body = pyg_highlight(code, lexer, formatter)

    # 把 class 换成 style：复用 Pygments 生成的一次性样式表
    css = HtmlFormatter(style="default").get_style_defs(".hl")
    rules = {}
    for line in css.splitlines():
        m = re.match(r"\.hl \.(\w+)\s*\{\s*(.+?)\s*\}", line.strip())
        if m:
            rules[m.group(1)] = m.group(2).rstrip(";")

    def repl(m: re.Match) -> str:
        cls = m.group(1)
        style = rules.get(cls, "")
        return '<span style="%s">' % style if style else "<span>"

    body = re.sub(r'<span class="(\w+)">', repl, body)
    return body


# ---------------------------------------------------------------------------
# 渲染器
# ---------------------------------------------------------------------------

_BULLETS = ["•", "◦", "▪"]


class WeChatRenderer:
    """把 markdown-it token 流转成内联样式的 HTML。"""

    def __init__(self, theme: str = DEFAULT_THEME):
        self.t = get_theme(theme)
        self.md = MarkdownIt("gfm-like", {"breaks": True}).enable("table")
        self._list_stack: List[Dict] = []
        self._li_depth = 0
        self._pending_prefix = ""
        self._quote_depth = 0
        self.links: List[Tuple[str, str]] = []

    # -- helpers ---------------------------------------------------------
    def s(self, key: str) -> str:
        style = self.t.get(key, "")
        return ' style="%s"' % style if style else ""

    def render(self, markdown_text: str) -> str:
        tokens = self.md.parse(markdown_text)
        return self._blocks(tokens)

    # -- 行内 -------------------------------------------------------------

    def _inline_children(self, tok) -> str:
        out = []
        children = tok.children or []
        for i, t in enumerate(children):
            if t.type == "text":
                out.append(self._text(t.content))
            elif t.type == "code_inline":
                out.append("<code%s>%s</code>" % (self.s("code_inline"), html.escape(t.content)))
            elif t.type == "softbreak":
                out.append("<br/>")
            elif t.type == "hardbreak":
                out.append("<br/>")
            elif t.type == "strong_open":
                out.append("<strong%s>" % self.s("strong"))
            elif t.type == "strong_close":
                out.append("</strong>")
            elif t.type == "em_open":
                out.append("<em%s>" % self.s("em"))
            elif t.type == "em_close":
                out.append("</em>")
            elif t.type == "s_open":
                out.append("<del%s>" % self.s("del"))
            elif t.type == "s_close":
                out.append("</del>")
            elif t.type == "link_open":
                href = t.attrGet("href") or ""
                out.append('<a href="%s"%s>' % (html.escape(href), self.s("link")))
                self._pending_link = href
            elif t.type == "link_close":
                text = "".join(out).split(">")[-1]
                href = getattr(self, "_pending_link", "")
                if href:
                    self.links.append((text, href))
                out.append("</a>")
            elif t.type == "image":
                src = t.attrGet("src") or ""
                alt = t.content or ""
                out.append(
                    '<img src="%s" alt="%s"%s />'
                    % (html.escape(src), html.escape(alt), self.s("img"))
                )
            elif t.type == "html_inline":
                out.append(t.content)
            elif t.type == "math_inline":
                out.append(t.content)
            else:
                out.append(self._text(t.content))
        return "".join(out)

    def _text(self, raw: str) -> str:
        # MarkdownIt 的 text token 已做过实体转义，但占位符要原样保留
        return raw

    # -- 块级 -------------------------------------------------------------
    def _dispatch(self, tok) -> str:
        name = tok.type
        if name in ("heading_open",):
            level = tok.tag
            return "<%s%s>" % (level, self.s(level))
        if name == "heading_close":
            return "</%s>" % tok.tag
        if name == "paragraph_open":
            if self._li_depth:
                return ""
            if self._quote_depth:
                return "<p%s>" % self.s("blockquote_p")
            return "<p%s>" % self.s("p")
        if name == "paragraph_close":
            if self._li_depth:
                return ""
            return "</p>"
        if name == "blockquote_open":
            self._quote_depth += 1
            return "<blockquote%s>" % self.s("blockquote")
        if name == "blockquote_close":
            self._quote_depth = max(0, self._quote_depth - 1)
            return "</blockquote>"
        if name in ("bullet_list_open", "ordered_list_open"):
            ordered = name.startswith("ordered")
            self._list_stack.append({"ordered": ordered, "index": 0})
            return "<%s%s>" % ("ol" if ordered else "ul", self.s("ol" if ordered else "ul"))
        if name in ("bullet_list_close", "ordered_list_close"):
            info = self._list_stack.pop()
            return "</%s>" % ("ol" if info["ordered"] else "ul")
        if name == "list_item_open":
            info = self._list_stack[-1] if self._list_stack else {"ordered": False, "index": 0}
            if info["ordered"]:
                info["index"] += 1
                prefix = "%d. " % info["index"]
            else:
                prefix = "• "
            self._pending_prefix = prefix
            self._li_depth += 1
            return "<li%s>" % self.s("li")
        if name == "list_item_close":
            self._li_depth = max(0, self._li_depth - 1)
            return "</li>"
        if name in ("fence", "code_block"):
            lang = (tok.info or "").strip().split()[0] if tok.info else ""
            body = highlight_code(tok.content, lang)
            dots = "".join(
                '<span style="display:inline-block;width:9px;height:9px;border-radius:50%%;'
                'background:%s;margin-right:5px;"></span>' % c
                for c in ("#ff5f56", "#ffbd2e", "#27c93f")
            )
            label = (
                '<span style="margin-left:6px;font-size:12px;color:#8b949e;">%s</span>'
                % html.escape(lang)
                if lang
                else ""
            )
            return (
                '<section style="background:#f6f8fa;border-radius:6px;margin:1.2em 0;overflow:hidden;">'
                '<section style="padding:8px 12px;background:#eef1f4;">%s%s</section>'
                '<pre style="margin:0;"><code%s>%s</code></pre></section>'
                % (dots, label, self.s("pre_code"), body)
            )
        if name == "hr":
            return "<hr%s />" % self.s("hr")
        if name == "table_open":
            return '<section style="overflow-x:auto;"><table%s>' % self.s("table")
        if name == "table_close":
            return "</table></section>"
        if name == "thead_open":
            return "<thead>"
        if name == "thead_close":
            return "</thead>"
        if name == "tbody_open":
            return "<tbody>"
        if name == "tbody_close":
            return "</tbody>"
        if name == "tr_open":
            return "<tr>"
        if name == "tr_close":
            return "</tr>"
        if name == "th_open":
            return "<th%s>" % self.s("th")
        if name == "th_close":
            return "</th>"
        if name == "td_open":
            return "<td%s>" % self.s("td")
        if name == "td_close":
            return "</td>"
        if name == "html_block":
            return tok.content
        if name in ("math_block", "math_block_label"):
            return tok.content
        return ""

    def _blocks(self, tokens) -> str:
        out = []
        buf = []           # 待拼接的行内内容
        for tok in tokens:
            if tok.type == "inline":
                inner = self._inline_children(tok)
                if self._pending_prefix:
                    inner = self._pending_prefix + inner
                    self._pending_prefix = ""
                buf.append(inner)
            else:
                if buf and tok.type.endswith("_close"):
                    out.append("".join(buf)); buf = []
                out.append(self._dispatch(tok))
        if buf:
            out.append("".join(buf))
        return "".join(out)


# ---------------------------------------------------------------------------
# 字数与阅读时间
# ---------------------------------------------------------------------------

_CJK_RANGES = ((0x3040, 0x309F), (0x4E00, 0x9FFF), (0xAC00, 0xD7A3), (0x20000, 0x2EBE0))


def count_words(text: str) -> int:
    """中日韩字符按字计，其余按空白分词，与 doocs/md 的 readingTime 一致。"""
    def is_cjk(ch: str) -> bool:
        return any(a <= ord(ch) <= b for a, b in _CJK_RANGES)

    words = 0
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if is_cjk(ch):
            words += 1
            i += 1
            # 跳过紧随其后的标点与空白
            while i < n and not (text[i].isalnum() or is_cjk(text[i])):
                i += 1
            continue
        if not ch.isspace():
            j = i
            while j < n and not text[j].isspace() and not is_cjk(text[j]):
                j += 1
            words += 1
            i = j
            continue
        i += 1
    return words


def reading_time_block(markdown_text: str, renderer, words_per_minute: int = 275) -> str:
    """顶部「字数 + 预计阅读时间」，样式与正文引用块一致。"""
    words = count_words(markdown_text)
    if not words:
        return ""
    minutes = max(1, math.ceil(round(words / words_per_minute, 2)))
    text = "字数 %d，阅读大约需 %d 分钟" % (words, minutes)
    return (
        '<blockquote%s><p%s>%s</p></blockquote>'
        % (renderer.s("blockquote"), renderer.s("blockquote_p"), text)
    )


# ---------------------------------------------------------------------------
# 顶层接口
# ---------------------------------------------------------------------------


def convert_markdown(
    text: str,
    theme: str = DEFAULT_THEME,
    *,
    with_math: bool = True,
    link_footnotes: bool = True,
    math_mode: str = "svg",
    show_reading_time: bool = True,
) -> Tuple[str, Dict]:
    """返回 (html 片段, 统计信息)。"""
    plain_text = text
    store = MathStore()
    body_md = extract_math(text, store)

    renderer = WeChatRenderer(theme)
    body = renderer.render(body_md)

    def _unwrap_display(m: re.Match) -> str:
        idx = int(m.group(2))
        if idx < len(store.displays) and store.displays[idx]:
            return _PH % idx
        return m.group(0)

    body = re.sub(r"<p[^>]*>\s*(@@HEIBANMATH(\d+)@@)\s*</p>", _unwrap_display, body)

    stats = {"math": len(store.texs), "math_ok": 0, "math_failed": 0, "links": len(renderer.links)}

    if store.texs and with_math:
        results = math_renderer.render_batch(list(zip(store.texs, store.displays)))
        pieces: Dict[int, str] = {}
        for i, (res, disp) in enumerate(zip(results, store.displays)):
            if res.get("ok"):
                if math_mode == "png":
                    uri = math_renderer.svg_to_png_data_uri(res["svg"])
                    pieces[i] = (
                        math_renderer.png_to_wechat(uri, disp)
                        if uri
                        else math_renderer.svg_to_wechat(res["svg"], disp)
                    )
                else:
                    pieces[i] = math_renderer.svg_to_wechat(res["svg"], disp)
                stats["math_ok"] += 1
            else:
                png = math_renderer.fallback_png(store.texs[i], disp)
                pieces[i] = png or (
                    '<code%s>%s</code>' % (renderer.s("code_inline"), html.escape(store.texs[i]))
                )
                stats["math_failed"] += 1

        def _sub(m: re.Match) -> str:
            return pieces.get(int(m.group(1)), m.group(0))

        # 一次性替换，避免在 10MB 的字符串上逐个 replace
        body = re.sub(r"@@HEIBANMATH(\d+)@@", _sub, body)

    if link_footnotes and renderer.links:
        body += _link_footnotes(renderer.links, renderer)

    if show_reading_time:
        body = reading_time_block(plain_text, renderer) + body

    container = '<section%s>' % renderer.s("container")
    body = container + body + "</section>"
    stats["words"] = count_words(plain_text)
    return body, stats


def _link_footnotes(links: List[Tuple[str, str]], renderer: WeChatRenderer) -> str:
    """文末参考链接，做法同 doocs/md：正文里给上标编号，末尾统一列出。"""
    seen: Dict[str, int] = {}
    items = []
    for text, href in links:
        if href in seen:
            continue
        seen[href] = len(seen) + 1
        items.append((seen[href], text.strip() or href, href))
    if not items:
        return ""
    parts = ['<hr%s />' % renderer.s("hr")]
    parts.append('<p%s><strong%s>参考链接</strong></p>' % (renderer.s("p"), renderer.s("strong")))
    for idx, text, href in items:
        parts.append(
            '<p style="margin:0.3em 0;font-size:14px;color:#888;line-height:1.7;">'
            "[%d] %s：<a href=\"%s\"%s>%s</a></p>"
            % (idx, html.escape(text), html.escape(href), renderer.s("link"), html.escape(href))
        )
    return "".join(parts)


def convert_file(path: str, theme: str = DEFAULT_THEME, *, with_math: bool = True,
                 math_mode: str = "svg", show_reading_time: bool = True):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    # 去掉 markdown 顶部的元信息块（Title: / Date: 之类），公众号不需要
    text = re.sub(r"\A(?:[A-Za-z]+:\s.*\n)+\s*", "", text)
    return convert_markdown(text, theme, with_math=with_math, math_mode=math_mode,
                            show_reading_time=show_reading_time)
