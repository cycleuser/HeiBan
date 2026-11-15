"""本地预览服务：左右对照「原始 Markdown」与「公众号效果」。

为什么用本地服务而不是生成一个静态 HTML 文件：一篇 2000 行的讲义转出来的
HTML 有十几兆，三个主题各存一份就有几十兆，浏览器打开会卡。服务端只保留
一份转换结果并按需返回，页面本身很轻。

复制按钮的做法和 doocs/md 一致：把文章塞进一个 contenteditable 的临时
容器，选中后走 ``document.execCommand('copy')``。这条路径在点击事件里触发，
带用户激活，不会出现浏览器报的 "Clipboard write was blocked due to lack of
user activation"。
"""

from __future__ import annotations

import html
import json
import os
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from string import Template
from typing import Dict, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from .converter import convert_file
from .theme import DEFAULT_THEME, theme_names

_SHELL = Template("""<!DOCTYPE html>
<html lang="zh-CN"><head>
<meta charset="utf-8"/>
<title>${title} — 公众号排版对照</title>
<style>
  :root { --line:#e3e6ea; --bg:#f7f8fa; --ink:#222; --muted:#888; --brand:#07c160; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
         color:var(--ink); background:#fff; }
  header { position:sticky; top:0; z-index:10; display:flex; align-items:center; gap:12px;
           padding:10px 16px; background:#fff; border-bottom:1px solid var(--line); flex-wrap:wrap; }
  header h1 { font-size:15px; margin:0 auto 0 0; font-weight:600; }
  .stat { font-size:12px; color:var(--muted); }
  button, a.btn { font-size:13px; padding:5px 12px; border:1px solid var(--line); border-radius:6px;
           background:#fff; cursor:pointer; color:var(--ink); text-decoration:none; }
  button:hover, a.btn:hover { border-color:var(--brand); color:var(--brand); }
  button.active { background:var(--brand); border-color:var(--brand); color:#fff; }
  main { display:grid; grid-template-columns:1fr 1fr; height:calc(100vh - 52px); }
  section.pane { display:flex; flex-direction:column; min-width:0; }
  section.pane + section.pane { border-left:1px solid var(--line); }
  .pane-title { padding:6px 14px; font-size:12px; color:var(--muted); background:var(--bg);
                border-bottom:1px solid var(--line); }
  iframe { flex:1; width:100%; border:0; }
  #toast { position:fixed; left:50%; bottom:24px; transform:translateX(-50%);
           background:#333; color:#fff; padding:8px 16px; border-radius:6px; font-size:13px;
           opacity:0; transition:opacity .2s; pointer-events:none; }
  #toast.show { opacity:.92; }
</style></head>
<body>
<header>
  <h1>${title}</h1>
  <span class="stat">${stat}</span>
  <span class="stat" id="themes">主题：</span>
  <button data-theme="green" class="${a_green}">默认绿</button>
  <button data-theme="black" class="${a_black}">优雅黑</button>
  <button data-theme="minimal" class="${a_minimal}">极简</button>
  <span class="stat">公式：</span>
  <button data-mode="svg" class="${mode_svg}">SVG</button>
  <button data-mode="png" class="${mode_png}">图片</button>
  <button id="count">字数：开</button>
  <button id="copy">复制公众号 HTML</button>
  <a class="btn" id="dl" href="/download?theme=${theme}" download>下载 HTML</a>
</header>
<main>
  <section class="pane">
    <div class="pane-title">原始 Markdown 渲染（无排版处理）</div>
    <iframe id="left" src="/left"></iframe>
  </section>
  <section class="pane">
    <div class="pane-title">公众号效果（内联样式，可直接粘贴）</div>
    <iframe id="right" src="/right?theme=${theme}"></iframe>
  </section>
</main>
<div id="toast"></div>
<script>
let theme = "${theme}";
document.querySelectorAll("button[data-theme]").forEach(btn => {
  btn.addEventListener("click", () => {
    theme = btn.dataset.theme;
    document.querySelectorAll("button[data-theme]").forEach(b =>
      b.classList.toggle("active", b === btn));
    document.getElementById("right").src = "/right?theme=" + theme;
    document.getElementById("dl").href = "/download?theme=" + theme;
  });
});

function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg; t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 1800);
}

async function copyRich() {
  // 先取当前主题的 HTML 片段（点击事件里发起，带用户激活）
  const res = await fetch("/fragment?theme=" + theme);
  const fragment = await res.text();

  const holder = document.createElement("div");
  holder.contentEditable = "true";
  holder.style.position = "fixed";
  holder.style.left = "-99999px";
  holder.style.top = "0";
  holder.innerHTML = fragment;
  document.body.appendChild(holder);

  const range = document.createRange();
  range.selectNodeContents(holder);
  const sel = window.getSelection();
  sel.removeAllRanges();
  sel.addRange(range);

  let ok = false;
  try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
  sel.removeAllRanges();
  document.body.removeChild(holder);

  if (ok) {
    toast("已复制，去公众号编辑器里粘贴");
  } else if (navigator.clipboard && window.isSecureContext) {
    try {
      await navigator.clipboard.writeText(fragment);
      toast("已复制 HTML 源码（富文本复制被拒绝）");
    } catch (e) {
      toast("复制失败：" + e.message);
    }
  } else {
    toast("复制失败：浏览器不允许，请用「下载 HTML」");
  }
}

document.querySelectorAll("button[data-mode]").forEach(btn => {
  btn.addEventListener("click", async () => {
    await fetch("/mode?mode=" + btn.dataset.mode);
    document.querySelectorAll("button[data-mode]").forEach(b =>
      b.classList.toggle("active", b === btn));
    document.getElementById("right").src = "/right?theme=" + theme;
    toast("已切换到 " + btn.dataset.mode.toUpperCase() + " 公式，重新转换需要几秒");
  });
});

let showCount = true;
document.getElementById("count").addEventListener("click", async () => {
  showCount = !showCount;
  document.getElementById("count").textContent = "字数：" + (showCount ? "开" : "关");
  await fetch("/count?on=" + (showCount ? 1 : 0));
  document.getElementById("right").src = "/right?theme=" + theme;
});

document.getElementById("copy").addEventListener("click", copyRich);
</script>
</body></html>
""")


class _Store:
    """缓存每个主题的转换结果。"""

    def __init__(self, path: str, math_mode: str = "svg"):
        self.path = path
        self.math_mode = math_mode
        self.show_count = True
        self.title = os.path.splitext(os.path.basename(path))[0]
        self.cache: Dict[str, Tuple[str, Dict, float]] = {}
        self.plain: Optional[Tuple[str, Dict, float]] = None
        self.lock = threading.Lock()

    def get(self, theme: str, refresh: bool = False):
        with self.lock:
            if not refresh and theme in self.cache:
                return self.cache[theme]
            t0 = time.time()
            body, stats = convert_file(self.path, theme, math_mode=self.math_mode,
                                       show_reading_time=self.show_count)
            stats["seconds"] = round(time.time() - t0, 2)
            self.cache[theme] = (body, stats, time.time())
            return self.cache[theme]

    def get_plain(self):
        with self.lock:
            if self.plain is None:
                t0 = time.time()
                # plain 主题不做任何内联样式，仅用于左侧对照
                from .converter import convert_markdown  # 局部导入避免循环

                with open(self.path, encoding="utf-8") as f:
                    text = f.read()
                body, stats = convert_markdown(text, "plain", show_reading_time=False)
                stats["seconds"] = round(time.time() - t0, 2)
                self.plain = (body, stats, time.time())
            return self.plain


def _wrap(body: str, title: str, background: str = "#fff") -> str:
    return (
        '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"/>'
        '<meta name="viewport" content="width=device-width,initial-scale=1"/>'
        "<title>%s</title></head>"
        '<body style="margin:0;background:%s;">'
        '<div style="max-width:720px;margin:0 auto;padding:24px 20px;">%s</div>'
        "</body></html>" % (html.escape(title), background, body)
    )


def make_handler(store: _Store):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):  # 静音
            pass

        def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)
            theme = (qs.get("theme") or [DEFAULT_THEME])[0]
            if theme not in theme_names():
                theme = DEFAULT_THEME
            mode = (qs.get("mode") or [store.math_mode])[0]
            if mode in ("svg", "png") and mode != store.math_mode:
                store.math_mode = mode
                store.cache.clear()

            if parsed.path == "/":
                stats = {}
                body, st, _ = store.get(theme)
                stats = st
                page = _SHELL.substitute(
                    title=html.escape(store.title),
                    stat="公式 %d 个 · 转换 %.2fs · 主题 %s"
                    % (stats.get("math", 0), stats.get("seconds", 0), theme),
                    theme=theme,
                    a_green="active" if theme == "green" else "",
                    a_black="active" if theme == "black" else "",
                    a_minimal="active" if theme == "minimal" else "",
                    mode_svg="active" if store.math_mode == "svg" else "",
                    mode_png="active" if store.math_mode == "png" else "",
                )
                self._send(200, page.encode("utf-8"))
            elif parsed.path == "/left":
                body, st, _ = store.get_plain()
                self._send(200, _wrap(body, store.title + "（原始）").encode("utf-8"))
            elif parsed.path == "/right":
                body, st, _ = store.get(theme)
                self._send(200, _wrap(body, store.title).encode("utf-8"))
            elif parsed.path == "/fragment":
                body, st, _ = store.get(theme, refresh="refresh" in qs)
                self._send(200, body.encode("utf-8"))
            elif parsed.path == "/download":
                body, st, _ = store.get(theme)
                page = _wrap(body, store.title)
                self.send_response(200)
                data = page.encode("utf-8")
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header(
                    "Content-Disposition",
                    'attachment; filename="%s.html"' % store.title.replace('"', ""),
                )
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            elif parsed.path == "/count":
                on = (qs.get("on") or ["1"])[0] == "1"
                store.show_count = on
                store.cache.clear()
                self._send(200, b"ok", "text/plain; charset=utf-8")
            elif parsed.path == "/mode":
                m = (qs.get("mode") or ["svg"])[0]
                if m in ("svg", "png"):
                    store.math_mode = m
                    store.cache.clear()
                self._send(200, b"ok", "text/plain; charset=utf-8")
            elif parsed.path == "/stats":
                body, st, _ = store.get(theme)
                self._send(200, json.dumps(st, ensure_ascii=False).encode("utf-8"),
                           "application/json; charset=utf-8")
            else:
                self._send(404, b"not found", "text/plain; charset=utf-8")

    return Handler


def serve(path: str, port: int = 0, open_browser: bool = True,
          math_mode: str = "svg") -> None:
    """启动预览服务；port=0 时自动挑一个空闲端口。"""
    store = _Store(path, math_mode=math_mode)
    handler = make_handler(store)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    actual = httpd.server_address[1]
    url = "http://127.0.0.1:%d/" % actual
    print("预览地址：%s" % url)
    print("文件：%s" % path)
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    finally:
        httpd.server_close()
