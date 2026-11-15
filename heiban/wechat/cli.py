"""命令行入口：``python -m heiban.wechat <file.md>``。"""

from __future__ import annotations

import argparse
import sys

from .server import serve


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="heiban.wechat",
        description="把 Markdown 转成公众号可粘贴的 HTML，并在浏览器里左右对照",
    )
    ap.add_argument("path", help="Markdown 文件路径")
    ap.add_argument("--port", type=int, default=0, help="端口，默认自动挑空闲端口")
    ap.add_argument("--no-open", action="store_true", help="不要自动打开浏览器")
    ap.add_argument("--math", choices=["svg", "png"], default="svg",
                    help="公式形式：svg（矢量，默认）或 png（图片，兼容性更好）")
    args = ap.parse_args(argv)
    serve(args.path, port=args.port, open_browser=not args.no_open, math_mode=args.math)
    return 0


if __name__ == "__main__":
    sys.exit(main())
