"""数学公式 → 内联 SVG。

思路和 doocs/md 一样：公众号编辑器会丢掉 ``<script>`` 与外部 CSS，
但能保留内联 ``<svg>``，所以每个公式在本地先渲染成 SVG，直接嵌进 HTML。

渲染用 Node + mathjax-full（``tools/mathjax`` 里装好了）。
Node 不可用时退回两条路：调用 HeiBan 已有的 LaTeX→PNG；再不行就保留原始 TeX 文本。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from functools import lru_cache
from typing import Dict, List, Optional, Sequence, Tuple

_HERE = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_MATHJAX_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "tools", "mathjax"))

# 一次调用渲染整批公式，避免每个公式启动一次 node
_JS = r"""
const fs = require('fs');
const {mathjax} = require('mathjax-full/js/mathjax.js');
const {TeX} = require('mathjax-full/js/input/tex.js');
const {SVG} = require('mathjax-full/js/output/svg.js');
const {liteAdaptor} = require('mathjax-full/js/adaptors/liteAdaptor.js');
const {RegisterHTMLHandler} = require('mathjax-full/js/handlers/html.js');
const {AllPackages} = require('mathjax-full/js/input/tex/AllPackages.js');

const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const tex = new TeX({packages: AllPackages});
const svg = new SVG({fontCache: 'none'});
const doc = mathjax.document('', {InputJax: tex, OutputJax: svg});

const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = jobs.map(([texStr, display]) => {
  try {
    const node = doc.convert(texStr, {display: !!display});
    let html = adaptor.outerHTML(node);
    // 只保留 <svg>...</svg>，去掉 mjx-container 外壳
    const m = html.match(/<svg[\s\S]*<\/svg>/);
    if (!m) return {ok: false, err: 'no svg'};
    let s = m[0];
    // ex 单位在公众号编辑器里常被判为无效，换算成 px（1ex ≈ 8px）
    s = s.replace(/width="([\d.]+)ex"/, (_, v) => 'width="' + (parseFloat(v) * 8).toFixed(1) + 'px"');
    s = s.replace(/height="([\d.]+)ex"/, (_, v) => 'height="' + (parseFloat(v) * 8).toFixed(1) + 'px"');
    const va = (s.match(/style="([^"]*)"/) || [null, ''])[1];
    s = s.replace(/\s*style="[^"]*"/, '');
    const style = 'max-width:100%;' + va;
    s = s.replace('<svg ', '<svg style="' + style + '" data-formula="' +
                  encodeURIComponent(texStr) + '" ');
    return {ok: true, svg: s};
  } catch (e) {
    return {ok: false, err: String(e && e.message || e)};
  }
});
fs.writeFileSync(process.argv[3], JSON.stringify(out));
"""


def _mathjax_dir() -> Optional[str]:
    d = os.environ.get("HEIBAN_MATHJAX_DIR") or _DEFAULT_MATHJAX_DIR
    if os.path.isdir(os.path.join(d, "node_modules", "mathjax-full")):
        return d
    return None


@lru_cache(maxsize=1)
def _node_available() -> bool:
    return shutil.which("node") is not None and _mathjax_dir() is not None


_CACHE: Dict[Tuple[str, bool], Dict] = {}


def clear_cache() -> None:
    _CACHE.clear()


def render_batch(formulas: Sequence[Tuple[str, bool]]) -> List[Dict]:
    """渲染一批公式。

    formulas: [(tex, 是否行间公式), ...]
    返回与输入等长的列表，每项形如 {"ok": True, "svg": "..."} 或 {"ok": False, "err": "..."}。
    """
    if not formulas:
        return []

    # 同一公式在一篇文章里常重复出现（比如 \\(x\\), \\(f(x)\\)），只渲染一次
    todo = [f for f in formulas if (f[0], bool(f[1])) not in _CACHE]
    todo = list(dict.fromkeys((t, bool(d)) for t, d in todo))
    if todo:
        _render_uncached(todo)
    return [_CACHE.get((t, bool(d)), {"ok": False, "err": "missing"}) for t, d in formulas]


def _render_uncached(formulas: Sequence[Tuple[str, bool]]) -> None:
    results = _render_node(formulas)
    for (t, d), r in zip(formulas, results):
        _CACHE[(t, bool(d))] = r


def _render_node(formulas: Sequence[Tuple[str, bool]]) -> List[Dict]:
    if not formulas:
        return []
    if not _node_available():
        return [{"ok": False, "err": "node 或 mathjax-full 不可用"} for _ in formulas]

    d = _mathjax_dir()
    assert d is not None
    with tempfile.TemporaryDirectory() as td:
        js_path = os.path.join(td, "render.js")
        in_path = os.path.join(td, "in.json")
        out_path = os.path.join(td, "out.json")
        with open(js_path, "w", encoding="utf-8") as f:
            f.write(_JS)
        with open(in_path, "w", encoding="utf-8") as f:
            json.dump([[t, bool(disp)] for t, disp in formulas], f)
        env = dict(os.environ)
        env["NODE_PATH"] = os.path.join(d, "node_modules")
        try:
            proc = subprocess.run(
                ["node", js_path, in_path, out_path],
                capture_output=True, timeout=180, env=env, cwd=d,
            )
        except Exception as exc:  # 超时或启动失败
            return [{"ok": False, "err": str(exc)} for _ in formulas]
        if proc.returncode != 0 or not os.path.exists(out_path):
            err = proc.stderr.decode("utf-8", "replace")[:200]
            return [{"ok": False, "err": err or "node 执行失败"} for _ in formulas]
        with open(out_path, encoding="utf-8") as f:
            return json.load(f)


def svg_to_png_data_uri(svg: str, scale: float = 3.0) -> Optional[str]:
    """SVG → PNG data URI。公众号偶尔会剥掉 <svg>，图片模式兜底。"""
    try:
        import cairosvg
    except Exception:
        return None
    try:
        png = cairosvg.svg2png(bytestring=svg.encode("utf-8"), scale=scale,
                               background_color="white")
    except Exception:
        return None
    if not png:
        return None
    import base64

    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


def png_to_wechat(data_uri: str, display: bool) -> str:
    if display:
        return (
            '<section style="text-align:center;margin:1em 0;">'
            '<img src="%s" style="max-width:100%%;vertical-align:middle;" />'
            "</section>" % data_uri
        )
    return '<img src="%s" style="max-width:100%%;vertical-align:middle;" />' % data_uri


def svg_to_wechat(svg: str, display: bool) -> str:
    """包一层公众号可接受的外壳：行间公式居中、行内公式与文字基线对齐。"""
    if display:
        return (
            '<section style="text-align:center;margin:1em 0;overflow-x:auto;">'
            + svg
            + "</section>"
        )
    return '<span style="vertical-align:middle;">' + svg + "</span>"


def fallback_png(tex: str, display: bool) -> Optional[str]:
    """Node 不可用时，退回已有的 LaTeX→PNG 管线，返回 <img> 标签。"""
    try:
        from ..render import render_latex  # type: ignore

        data = render_latex(tex)
    except Exception:
        return None
    if not data:
        return None
    import base64

    b64 = base64.b64encode(data).decode("ascii")
    style = "max-width:100%;" + ("display:block;margin:1em auto;" if display else "vertical-align:middle;")
    return '<img style="%s" src="data:image/png;base64,%s" />' % (style, b64)
