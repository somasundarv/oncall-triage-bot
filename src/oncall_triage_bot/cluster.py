from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .alerts import Alert
from .catalog import Service, related


@dataclass
class Cluster:
    alerts: list[Alert] = field(default_factory=list)

    @property
    def services(self) -> list[str]:
        seen: list[str] = []
        for a in self.alerts:
            if a.service not in seen:
                seen.append(a.service)
        return seen

    @property
    def start(self) -> datetime:
        return min(a.timestamp for a in self.alerts)

    @property
    def end(self) -> datetime:
        return max(a.timestamp for a in self.alerts)


def cluster_alerts(
    alerts: list[Alert], services: dict[str, Service], window_minutes: int = 10
) -> list[Cluster]:
    """Greedy chronological clustering.

    An alert joins the most recently-touched open cluster if it's related (same
    service, or a direct dependency link) to a service already in that cluster,
    and falls within `window_minutes` of that cluster's most recent alert. This
    is a simple heuristic for "these alerts are probably the same incident", not
    a guarantee — see README limitations.
    """
    window = timedelta(minutes=window_minutes)
    clusters: list[Cluster] = []

    for alert in alerts:
        joined = None
        for cluster in reversed(clusters):
            if alert.timestamp - cluster.end > window:
                continue
            if any(related(alert.service, svc, services) for svc in cluster.services):
                joined = cluster
                break
        if joined is None:
            clusters.append(Cluster(alerts=[alert]))
        else:
            joined.alerts.append(alert)

    return clusters
