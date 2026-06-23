from datetime import datetime, timezone

from oncall_triage_bot.alerts import Alert
from oncall_triage_bot.catalog import Service
from oncall_triage_bot.cluster import cluster_alerts


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


SERVICES = {
    "payment-provider": Service(name="payment-provider", owner="payments-team", criticality="tier1"),
    "checkout-service": Service(
        name="checkout-service", owner="payments-team", criticality="tier1", depends_on=["payment-provider"]
    ),
    "recommendation-engine": Service(name="recommendation-engine", owner="ml-platform-team", criticality="tier2"),
}


def test_related_services_within_window_merge_into_one_cluster():
    alerts = [
        Alert("A1", _ts("2026-03-04T09:06:30"), "payment-provider", "critical", "errors up"),
        Alert("A2", _ts("2026-03-04T09:07:10"), "checkout-service", "critical", "5xx up"),
    ]
    clusters = cluster_alerts(alerts, SERVICES, window_minutes=10)
    assert len(clusters) == 1
    assert len(clusters[0].alerts) == 2


def test_gap_beyond_window_splits_clusters_even_for_same_service():
    alerts = [
        Alert("A1", _ts("2026-03-04T09:00:00"), "payment-provider", "warning", "first"),
        Alert("A2", _ts("2026-03-04T09:25:00"), "payment-provider", "warning", "second"),
    ]
    clusters = cluster_alerts(alerts, SERVICES, window_minutes=10)
    assert len(clusters) == 2


def test_unrelated_service_does_not_merge_even_within_window():
    alerts = [
        Alert("A1", _ts("2026-03-04T09:06:30"), "payment-provider", "critical", "errors up"),
        Alert("A2", _ts("2026-03-04T09:07:00"), "recommendation-engine", "warning", "cache miss"),
    ]
    clusters = cluster_alerts(alerts, SERVICES, window_minutes=10)
    assert len(clusters) == 2
