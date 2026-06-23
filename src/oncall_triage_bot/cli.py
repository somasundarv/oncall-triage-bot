from __future__ import annotations

from pathlib import Path

import click

from .alerts import load_alerts
from .catalog import load_catalog
from .cluster import cluster_alerts
from .digest import build_digest
from .report import render_markdown, render_table


@click.command()
@click.option("--catalog", "catalog_path", required=True, type=click.Path(exists=True), help="Service catalog YAML.")
@click.option("--alerts", "alerts_path", required=True, type=click.Path(exists=True), help="Batch of alerts YAML.")
@click.option(
    "--window-minutes",
    default=10,
    show_default=True,
    type=int,
    help="Max gap between related alerts to stay in the same cluster.",
)
@click.option("--format", "fmt", type=click.Choice(["table", "markdown"]), default="table")
@click.option("--output", "output_path", type=click.Path(), default=None, help="Write markdown report to a file.")
@click.option("--fail-on-critical", is_flag=True, help="Exit 1 if any cluster's severity is critical.")
def main(
    catalog_path: str,
    alerts_path: str,
    window_minutes: int,
    fmt: str,
    output_path: str | None,
    fail_on_critical: bool,
) -> None:
    """Cluster a batch of alerts into incident digests and route each to a primary-suspect owner."""
    services = load_catalog(catalog_path)
    alerts = load_alerts(alerts_path)
    clusters = cluster_alerts(alerts, services, window_minutes=window_minutes)
    entries = build_digest(clusters, services)

    if fmt == "table":
        render_table(entries)
    else:
        markdown = render_markdown(entries)
        if output_path:
            Path(output_path).write_text(markdown + "\n")
        else:
            click.echo(markdown)

    if fail_on_critical and any(e.severity == "critical" for e in entries):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
