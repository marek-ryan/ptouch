from __future__ import annotations

import argparse

from ptouch import __version__


def cmd_info(args: argparse.Namespace) -> None:
    from ptouch import display, printer

    display.show_info(printer.query_info())


def cmd_tui(args: argparse.Namespace) -> None:
    from ptouch.tui.app import PtouchApp

    PtouchApp().run()


def main() -> None:
    parser = argparse.ArgumentParser(prog="ptouch", description="Brother P-touch label TUI")
    parser.add_argument("--version", action="version", version=f"ptouch {__version__}")
    sub = parser.add_subparsers()

    p_info = sub.add_parser("info", help="show printer and tape status")
    p_info.set_defaults(func=cmd_info)

    parser.set_defaults(func=cmd_tui)
    args = parser.parse_args()
    args.func(args)
