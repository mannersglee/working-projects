"""Offline task export and local server."""
import argparse
from datetime import date
from http.server import ThreadingHTTPServer
from pathlib import Path
from ..config import TODO_FILE, TODO_EXPORT, TEMPLATE_DIR, HOST, TODO_PORT
from .export import generate

SERVER_HOST = HOST
SERVER_PORT = TODO_PORT
SERVER_ADDRESS = f"{SERVER_HOST}:{SERVER_PORT}"
TEMPLATE = TEMPLATE_DIR / "todo.html"


def serve(source: Path, output: Path, reference=None) -> None:
    from ..web.server import make_handler

    handler = make_handler(source, output, reference)
    with ThreadingHTTPServer((SERVER_HOST, SERVER_PORT), handler) as server:
        print(f"任务看板已启动：http://{SERVER_ADDRESS}/（Ctrl+C 停止）", flush=True)
        server.serve_forever()


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="读取 Markdown 任务列表，生成包含交互式甘特图的 HTML。")
    parser.add_argument("file", nargs="?", type=Path, default=TODO_FILE)
    parser.add_argument("-o", "--output", type=Path, help="输出路径，默认生成 dist/todo.html；自定义输入默认同名 .html。")
    parser.add_argument("--export", action="store_true", help="仅导出离线 HTML，不启动服务。")
    parser.add_argument(
        "--reference-date", type=date.fromisoformat, metavar="YYYY-MM-DD",
        help="月日按距离基准日期最近的年份解释，默认沿用旧图的基准日期或使用当天。",
    )
    args = parser.parse_args(argv)
    args.file = args.file.expanduser().resolve()
    try:
        output = (args.output or (TODO_EXPORT if args.file == TODO_FILE else args.file.with_suffix(".html"))).resolve()
        for protected in (args.file.resolve(), TEMPLATE.resolve()):
            if output == protected or (output.exists() and protected.exists() and output.samefile(protected)):
                parser.error("输出路径必须与 Markdown 输入和 HTML 模板不同。")

        tasks = generate(args.file, output, args.reference_date)
        print(f"已生成 {output}（{len(tasks)} 项任务）")
        if not args.export:
            serve(args.file, output, args.reference_date)
    except (OSError, ValueError) as error:
        parser.exit(1, f"操作失败：{error}\n")
    except KeyboardInterrupt:
        return


if __name__ == "__main__":
    main()
