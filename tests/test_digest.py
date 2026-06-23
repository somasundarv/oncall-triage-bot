from pathlib import Path

from oncall_triage_bot.alerts import load_alerts
from oncall_triage_bot.catalog import load_catalog
from oncall_triage_bot.cluster import cluster_alerts
from oncall_triage_bot.digest import build_digest

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def test_end_to_end_example_fixtures_produce_two_clusters():
    services = load_catalog(EXAMPLES / "service_catalog.yaml")
    alerts = load_alerts(EXAMPLES / "alerts.yaml")
    clusters = cluster_alerts(alerts, services, window_minutes=10)
    entries = build_digest(clusters, services)

    assert len(entries) == 2
    assert sum(len(e.cluster.alerts) for e in entries) == 5

    storm = next(e for e in entries if e.severity == "critical")
    assert storm.primary_suspect == "payment-provider"
    assert storm.owner == "payments-team"
    assert len(storm.cluster.alerts) == 4
    assert set(storm.cluster.services) == {"payment-provider", "checkout-service"}

    lone = next(e for e in entries if e.severity == "warning")
    assert lone.primary_suspect == "recommendation-engine"
    assert lone.owner == "ml-platform-team"
    assert len(lone.cluster.alerts) == 1


def test_entries_sorted_by_severity_then_alert_count_descending():
    services = load_catalog(EXAMPLES / "service_catalog.yaml")
    alerts = load_alerts(EXAMPLES / "alerts.yaml")
    clusters = cluster_alerts(alerts, services, window_minutes=10)
    entries = build_digest(clusters, services)

    assert entries[0].severity == "critical"
    assert entries[-1].severity == "warning"
