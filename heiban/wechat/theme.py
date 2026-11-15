"""公众号排版主题。

公众号编辑器只认元素上的内联样式，``<style>`` 标签会被丢掉，
所以这里把每个元素的 CSS 属性写成字符串，渲染时直接塞进 ``style=""``。

主题结构参考 doocs/md 的三套：默认绿、优雅黑、极简；
每个主题给出正文容器样式，以及逐元素的属性表。
"""

from __future__ import annotations

from typing import Dict

# 元素 -> style 字符串
THEMES: Dict[str, Dict[str, str]] = {
    "green": {
        "container": (
            "font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Helvetica Neue',"
            "'Microsoft YaHei',sans-serif;font-size:16px;color:#333;line-height:1.8;"
            "letter-spacing:0.02em;word-break:break-word;padding:0 4px;"
        ),
        "h1": (
            "font-size:22px;font-weight:bold;color:#1a1a1a;text-align:center;"
            "margin:1.6em 0 1em;padding-bottom:0.4em;border-bottom:2px solid #07c160;"
        ),
        "h2": (
            "font-size:19px;font-weight:bold;color:#07c160;margin:1.6em 0 0.8em;"
            "padding-left:10px;border-left:4px solid #07c160;line-height:1.4;"
        ),
        "h3": "font-size:17px;font-weight:bold;color:#1a1a1a;margin:1.3em 0 0.6em;",
        "h4": "font-size:16px;font-weight:bold;color:#444;margin:1.1em 0 0.5em;",
        "h5": "font-size:15px;font-weight:bold;color:#555;margin:1em 0 0.4em;",
        "h6": "font-size:15px;font-weight:bold;color:#666;margin:1em 0 0.4em;",
        "p": "margin:0.9em 0;font-size:16px;line-height:1.8;color:#333;",
        "strong": "font-weight:bold;color:#07a050;",
        "em": "font-style:italic;",
        "del": "text-decoration:line-through;color:#999;",
        "link": (
            "color:#576b95;text-decoration:none;border-bottom:1px solid #576b95;"
        ),
        "code_inline": (
            "font-family:Menlo,Consolas,Monaco,monospace;font-size:14px;color:#c7254e;"
            "background:#f6f7f9;padding:2px 5px;border-radius:3px;margin:0 2px;"
        ),
        "pre": (
            "background:#f6f8fa;border-radius:6px;padding:14px 16px;overflow-x:auto;"
            "font-size:13.5px;line-height:1.6;margin:1.2em 0;"
        ),
        "pre_code": "font-family:Menlo,Consolas,Monaco,monospace;font-size:13.5px;"
                    "line-height:1.6;white-space:pre;color:#24292e;",
        "blockquote": (
            "border-left:4px solid #dfe2e5;background:#f8f9fa;color:#666;"
            "padding:10px 16px;margin:1.2em 0;font-size:15.5px;border-radius:0 4px 4px 0;"
        ),
        "ul": "margin:0.8em 0;padding-left:1.6em;list-style:none;",
        "ol": "margin:0.8em 0;padding-left:1.6em;list-style:none;",
        "li": "margin:0.4em 0;font-size:16px;line-height:1.8;",
        "li_marker_ul": "display:inline-block;width:1.1em;margin-left:-1.1em;color:#07c160;",
        "li_marker_ol": "display:inline-block;width:1.8em;margin-left:-1.8em;color:#07c160;",
        "table": "border-collapse:collapse;width:100%;margin:1.2em 0;font-size:15px;",
        "th": (
            "border:1px solid #e1e4e8;background:#f6f8fa;padding:8px 10px;"
            "font-weight:bold;text-align:center;color:#1a1a1a;"
        ),
        "td": "border:1px solid #e1e4e8;padding:8px 10px;color:#333;",
        "hr": "border:none;border-top:1px solid #e1e4e8;margin:2em 0;",
        "img": "max-width:100%;display:block;margin:1em auto;border-radius:4px;",
    },
    "black": {
        "container": (
            "font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Helvetica Neue',"
            "'Microsoft YaHei',sans-serif;font-size:16px;color:#2b2b2b;line-height:1.85;"
            "letter-spacing:0.02em;word-break:break-word;padding:0 4px;"
        ),
        "h1": (
            "font-size:22px;font-weight:bold;color:#111;text-align:center;"
            "margin:1.6em 0 1em;padding:0.35em 0;border-top:2px solid #2b2b2b;"
            "border-bottom:2px solid #2b2b2b;"
        ),
        "h2": (
            "font-size:19px;font-weight:bold;color:#111;margin:1.7em 0 0.9em;"
            "padding-bottom:0.3em;border-bottom:1px solid #d0d0d0;"
        ),
        "h3": "font-size:17px;font-weight:bold;color:#222;margin:1.3em 0 0.6em;",
        "h4": "font-size:16px;font-weight:bold;color:#333;margin:1.1em 0 0.5em;",
        "h5": "font-size:15px;font-weight:bold;color:#444;margin:1em 0 0.4em;",
        "h6": "font-size:15px;font-weight:bold;color:#555;margin:1em 0 0.4em;",
        "p": "margin:0.95em 0;font-size:16px;line-height:1.85;color:#2b2b2b;",
        "strong": "font-weight:bold;color:#000;",
        "em": "font-style:italic;",
        "del": "text-decoration:line-through;color:#aaa;",
        "link": "color:#2b6cb0;text-decoration:none;border-bottom:1px dotted #2b6cb0;",
        "code_inline": (
            "font-family:Menlo,Consolas,Monaco,monospace;font-size:14px;color:#333;"
            "background:#f0f0f0;padding:2px 5px;border-radius:3px;"
        ),
        "pre": "background:#f5f5f5;border-left:3px solid #2b2b2b;padding:14px 16px;"
               "overflow-x:auto;font-size:13.5px;line-height:1.6;margin:1.2em 0;",
        "pre_code": "font-family:Menlo,Consolas,Monaco,monospace;font-size:13.5px;"
                    "line-height:1.6;white-space:pre;color:#2b2b2b;",
        "blockquote": "border-left:3px solid #2b2b2b;background:#fafafa;color:#555;"
                      "padding:10px 16px;margin:1.2em 0;font-size:15.5px;",
        "ul": "margin:0.8em 0;padding-left:1.6em;list-style:none;",
        "ol": "margin:0.8em 0;padding-left:1.6em;list-style:none;",
        "li": "margin:0.4em 0;font-size:16px;line-height:1.85;",
        "li_marker_ul": "display:inline-block;width:1.1em;margin-left:-1.1em;color:#2b2b2b;",
        "li_marker_ol": "display:inline-block;width:1.8em;margin-left:-1.8em;color:#2b2b2b;",
        "table": "border-collapse:collapse;width:100%;margin:1.2em 0;font-size:15px;",
        "th": "border:1px solid #ddd;background:#f5f5f5;padding:8px 10px;"
              "font-weight:bold;text-align:center;",
        "td": "border:1px solid #ddd;padding:8px 10px;",
        "hr": "border:none;border-top:1px dashed #bbb;margin:2em 0;",
        "img": "max-width:100%;display:block;margin:1em auto;",
    },
    "minimal": {
        "container": (
            "font-family:'PingFang SC','Microsoft YaHei',sans-serif;font-size:16px;"
            "color:#333;line-height:1.9;word-break:break-word;padding:0 4px;"
        ),
        "h1": "font-size:21px;font-weight:bold;margin:1.5em 0 0.9em;text-align:center;",
        "h2": "font-size:18px;font-weight:bold;margin:1.5em 0 0.8em;",
        "h3": "font-size:16.5px;font-weight:bold;margin:1.2em 0 0.6em;",
        "h4": "font-size:16px;font-weight:bold;margin:1em 0 0.5em;",
        "h5": "font-size:16px;font-weight:bold;margin:1em 0 0.4em;",
        "h6": "font-size:16px;font-weight:bold;margin:1em 0 0.4em;",
        "p": "margin:0.9em 0;font-size:16px;line-height:1.9;",
        "strong": "font-weight:bold;",
        "em": "font-style:italic;",
        "del": "text-decoration:line-through;color:#999;",
        "link": "color:#3b6ea5;text-decoration:none;",
        "code_inline": "font-family:Menlo,monospace;font-size:14px;background:#f4f4f4;"
                       "padding:1px 4px;border-radius:2px;",
        "pre": "background:#f7f7f7;padding:12px 14px;overflow-x:auto;margin:1.2em 0;",
        "pre_code": "font-family:Menlo,monospace;font-size:13.5px;white-space:pre;",
        "blockquote": "border-left:2px solid #ccc;padding-left:14px;color:#666;margin:1.2em 0;",
        "ul": "margin:0.8em 0;padding-left:1.5em;list-style:disc;",
        "ol": "margin:0.8em 0;padding-left:1.5em;list-style:decimal;",
        "li": "margin:0.35em 0;line-height:1.9;",
        "li_marker_ul": "",
        "li_marker_ol": "",
        "table": "border-collapse:collapse;width:100%;margin:1.2em 0;font-size:15px;",
        "th": "border-bottom:1px solid #ddd;padding:6px 8px;text-align:left;",
        "td": "border-bottom:1px solid #eee;padding:6px 8px;",
        "hr": "border:none;border-top:1px solid #eee;margin:1.8em 0;",
        "img": "max-width:100%;display:block;margin:1em auto;",
    },
}

# 对照用的“原始渲染”：全部留空，交给浏览器默认样式
THEMES["plain"] = {
    "container": "",
    "h1": "", "h2": "", "h3": "", "h4": "", "h5": "", "h6": "",
    "p": "", "strong": "", "em": "", "del": "", "link": "",
    "code_inline": "", "pre": "", "pre_code": "",
    "blockquote": "border-left:3px solid #ddd;color:#666;padding-left:12px;",
    "ul": "padding-left:1.6em;list-style:disc;",
    "ol": "padding-left:1.6em;list-style:decimal;",
    "li": "", "li_marker_ul": "", "li_marker_ol": "",
    "table": "border-collapse:collapse;",
    "th": "border:1px solid #ccc;padding:6px 10px;",
    "td": "border:1px solid #ccc;padding:6px 10px;",
    "hr": "border:none;border-top:1px solid #ddd;",
    "img": "max-width:100%;",
}

DEFAULT_THEME = "green"


def get_theme(name: str) -> Dict[str, str]:
    return THEMES.get(name, THEMES[DEFAULT_THEME])


def theme_names():
    """可供用户选择的主题（plain 只在内部做对照用，不列出来）。"""
    return [k for k in THEMES if k != "plain"]
