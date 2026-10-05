from __future__ import annotations

import argparse

from ptouch import __version__


def cmd_info(args: argparse.Namespace) -> None:
    from ptouch import display, printer

    display.show_info(printer.query_info())


def cmd_tui(args: argparse.Namespace) -> None:
    root = None
    if args.demo:
        from ptouch import demo

        root = demo.prepare()   # before the app reads any config or history
    from ptouch.tui.app import PtouchApp

    PtouchApp(demo_root=root).run()
    if root:
        print(f"demo files left in {root}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="ptouch", description="Brother P-touch label TUI")
    parser.add_argument("--version", action="version", version=f"ptouch {__version__}")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="sample labels and a pretend tape in a temp folder; prints are saved, not sent",
    )
    sub = parser.add_subparsers()

    p_info = sub.add_parser("info", help="show printer and tape status")
    p_info.set_defaults(func=cmd_info)

    parser.set_defaults(func=cmd_tui)
    args = parser.parse_args()
    args.func(args)
