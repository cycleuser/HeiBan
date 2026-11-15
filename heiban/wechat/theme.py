"""公众号排版主题。

数值逐条对齐 doocs/md 的默认主题（``packages/shared/src/configs/theme-css/default.css``）：

- 正文 16px / 行高 1.75 / 字间距 0.1em
- 段落 ``margin: 1.5em 8px``，这是它看起来“松”的主要原因
- 一级标题居中带下划线，二级标题是**主色填充的徽章**
- 三级标题左侧竖线，四级以下用主色
- 列表 ``list-style: circle``、``padding-left: 1em``

公众号不认 ``<style>``，所以下面把 CSS 拆成逐元素的属性串，渲染时写进
``style=""``。要换主题只改 ``PRIMARY`` 等常量即可。
"""

from __future__ import annotations

from typing import Dict

FONT_STACK = (
    "-apple-system,BlinkMacSystemFont,'PingFang SC','Helvetica Neue',"
    "'Microsoft YaHei',sans-serif"
)


def _mk(primary: str, link: str, quote_bg: str, name: str) -> Dict[str, str]:
    """按 doocs/md 的默认排版生成一套内联样式。"""
    return {
        "name": name,
        "primary": primary,
        "container": (
            "font-family:%s;font-size:16px;line-height:1.75;text-align:left;"
            "color:#3f3f3f;word-break:break-word;" % FONT_STACK
        ),
        # 标题：h1 居中带下划线；h2 主色徽章；h3 左侧竖线
        "h1": (
            "display:table;padding:0 1em;margin:2em auto 1em;border-bottom:2px solid %s;"
            "font-size:1.2em;font-weight:bold;line-height:1.4;text-align:center;color:#3f3f3f;"
            % primary
        ),
        "h2": (
            "display:table;padding:0 0.2em;margin:4em auto 2em;background:%s;color:#fff;"
            "font-size:1.2em;font-weight:bold;line-height:1.4;text-align:center;" % primary
        ),
        "h3": (
            "padding-left:8px;border-left:3px solid %s;margin:2em 8px 0.75em 0;"
            "font-size:1.1em;font-weight:bold;line-height:1.2;color:#3f3f3f;" % primary
        ),
        "h4": "margin:2em 8px 0.5em;font-size:1em;font-weight:bold;color:%s;" % primary,
        "h5": "margin:1.5em 8px 0.5em;font-size:1em;font-weight:bold;color:%s;" % primary,
        "h6": "margin:1.5em 8px 0.5em;font-size:1em;color:%s;" % primary,
        # 正文
        "p": "margin:1.5em 8px;letter-spacing:0.1em;color:#3f3f3f;font-size:16px;line-height:1.75;",
        "strong": "font-weight:bold;color:%s;" % primary,
        "em": "font-style:italic;",
        "del": "color:rgba(63,63,63,0.55);text-decoration:line-through;",
        "link": "color:%s;text-decoration:none;" % link,
        # 引用
        "blockquote": (
            "padding:1em;border-left:4px solid %s;border-radius:6px;background:%s;"
            "margin:1em 8px;color:#3f3f3f;" % (primary, quote_bg)
        ),
        "blockquote_p": "margin:0;letter-spacing:0.1em;color:#3f3f3f;font-size:16px;line-height:1.75;",
        # 列表
        "ul": "list-style:none;padding-left:1em;margin-left:0;margin:0 8px;color:#3f3f3f;",
        "ol": "list-style:none;padding-left:1em;margin-left:0;margin:0 8px;color:#3f3f3f;",
        "li": "display:block;margin:0.2em 8px;color:#3f3f3f;font-size:16px;line-height:1.75;",
        "li_marker_ul": "",
        "li_marker_ol": "",
        # 行内代码
        "code_inline": (
            "font-family:Menlo,Consolas,Monaco,monospace;font-size:90%%;color:%s;"
            "background:rgba(15,76,129,0.08);padding:3px 5px;border-radius:4px;"
            "border:1px solid rgba(15,76,129,0.2);" % primary
        ),
        # 代码块
        "pre": (
            "font-size:90%%;overflow-x:auto;border-radius:8px;padding:0;line-height:1.5;"
            "margin:10px 8px;background:#f8f8f8;"
        ),
        "pre_code": (
            "display:block;padding:0.5em 1em 1em;overflow-x:auto;text-indent:0;"
            "font-family:Menlo,Consolas,Monaco,monospace;font-size:90%%;line-height:1.5;"
            "white-space:pre-wrap;word-break:break-all;color:inherit;background:none;"
        ),
        # 表格
        "table": "border-collapse:collapse;min-width:100%%;margin:0.5em 8px;color:#3f3f3f;",
        "th": (
            "border:1px solid rgba(63,63,63,0.15);padding:0.25em 0.5em;font-weight:bold;"
            "background:rgba(63,63,63,0.05);color:#3f3f3f;word-break:keep-all;"
        ),
        "td": "border:1px solid rgba(63,63,63,0.15);padding:0.25em 0.5em;color:#3f3f3f;word-break:keep-all;",
        "hr": "border:none;border-top:2px solid rgba(0,0,0,0.1);margin:1.5em 0;height:0.4em;",
        "img": "display:block;max-width:100%;margin:0.1em auto 0.5em;border-radius:4px;",
    }


THEMES: Dict[str, Dict[str, str]] = {
    # 经典蓝（doocs/md 默认主题 + 默认主色 #0F4C81）
    "default": _mk("#0F4C81", "#576b95", "rgba(15,76,129,0.06)", "经典蓝"),
    # 翡翠绿
    "green": _mk("#009874", "#576b95", "rgba(0,152,116,0.06)", "翡翠绿"),
    # 优雅黑
    "black": _mk("#2b2b2b", "#576b95", "rgba(43,43,43,0.05)", "优雅黑"),
    # 极简：去掉背景与边框
    "minimal": {
        **_mk("#3f3f3f", "#576b95", "transparent", "极简"),
        "h1": "margin:2em auto 1em;font-size:1.2em;font-weight:bold;text-align:center;color:#3f3f3f;",
        "h2": "margin:3em auto 1.5em;font-size:1.2em;font-weight:bold;text-align:left;color:#3f3f3f;",
        "h3": "margin:2em 8px 0.75em 0;font-size:1.1em;font-weight:bold;color:#3f3f3f;",
        "blockquote": "padding:0 1em;border-left:3px solid #ddd;margin:1em 8px;color:#555;",
        "code_inline": (
            "font-family:Menlo,Consolas,Monaco,monospace;font-size:90%;background:#f4f4f4;"
            "padding:1px 4px;border-radius:3px;color:#c7254e;"
        ),
        "pre": "font-size:90%;overflow-x:auto;margin:10px 8px;background:#f8f8f8;border-radius:4px;",
    },
    # 仅供左侧“原始渲染”对照，不参与主题切换
    "plain": {
        "name": "原始",
        "primary": "#000",
        "container": "font-family:%s;font-size:16px;line-height:1.75;" % FONT_STACK,
        "h1": "", "h2": "", "h3": "", "h4": "", "h5": "", "h6": "",
        "p": "margin:1em 0;",
        "strong": "font-weight:bold;",
        "em": "font-style:italic;",
        "del": "text-decoration:line-through;",
        "link": "",
        "blockquote": "border-left:3px solid #ddd;color:#666;padding-left:12px;",
        "blockquote_p": "",
        "ul": "padding-left:1.6em;list-style:disc;",
        "ol": "padding-left:1.6em;list-style:decimal;",
        "li": "", "li_marker_ul": "", "li_marker_ol": "",
        "code_inline": "font-family:Menlo,monospace;background:#f4f4f4;padding:1px 4px;",
        "pre": "background:#f7f7f7;padding:10px;overflow-x:auto;",
        "pre_code": "font-family:Menlo,monospace;font-size:13px;white-space:pre-wrap;",
        "table": "border-collapse:collapse;",
        "th": "border:1px solid #ccc;padding:6px 10px;",
        "td": "border:1px solid #ccc;padding:6px 10px;",
        "hr": "border:none;border-top:1px solid #ddd;",
        "img": "max-width:100%;",
    },
}

DEFAULT_THEME = "default"


def get_theme(name: str) -> Dict[str, str]:
    return THEMES.get(name, THEMES[DEFAULT_THEME])


def theme_names():
    """用户可选主题（plain 只在内部做对照用）。"""
    return [k for k in THEMES if k != "plain"]
