from __future__ import annotations

from rich.console import Console
from rich.table import Table

from .digest import DigestEntry


def _window(entry: DigestEntry) -> str:
    return f"{entry.cluster.start.strftime('%H:%M:%S')}–{entry.cluster.end.strftime('%H:%M:%S')} UTC"


def render_table(entries: list[DigestEntry]) -> None:
    table = Table(title="On-call Digest")
    table.add_column("Severity")
    table.add_column("Alerts")
    table.add_column("Services")
    table.add_column("Window")
    table.add_column("Primary suspect")
    table.add_column("Owner")
    table.add_column("Summary")

    for e in entries:
        style = {"critical": "red", "warning": "yellow"}.get(e.severity, "white")
        table.add_row(
            f"[{style}]{e.severity}[/{style}]",
            str(len(e.cluster.alerts)),
            ", ".join(e.cluster.services),
            _window(e),
            e.primary_suspect,
            e.owner,
            e.summary,
        )
    Console().print(table)


def render_markdown(entries: list[DigestEntry]) -> str:
    lines = [
        "| Severity | Alerts | Services | Window | Primary suspect | Owner | Summary |",
        "|---|---|---|---|---|---|---|",
    ]
    for e in entries:
        lines.append(
            f"| {e.severity} | {len(e.cluster.alerts)} | {', '.join(e.cluster.services)} "
            f"| {_window(e)} | {e.primary_suspect} | {e.owner} | {e.summary} |"
        )
    return "\n".join(lines)
