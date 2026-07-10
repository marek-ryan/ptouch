from __future__ import annotations

from rich.console import Console

from ptouch.printer import TapeInfo

console = Console()


def show_info(info: TapeInfo | None) -> None:
    if info is None:
        console.print("[red]no printer detected[/red]")
        return
    console.print(f"[bold]{info.model}[/bold]")
    console.print(
        f"tape: {info.media_mm}mm {info.tape_color}/{info.text_color}"
        f" ({info.media_type}), {info.tape_px}px printable"
    )
