from __future__ import annotations

from dataclasses import dataclass

from .alerts import SEVERITY_RANK
from .catalog import Service, upstream_rank
from .cluster import Cluster


@dataclass
class DigestEntry:
    cluster: Cluster
    severity: str
    primary_suspect: str
    owner: str
    summary: str


def _cluster_severity(cluster: Cluster) -> str:
    return max((a.severity for a in cluster.alerts), key=lambda s: SEVERITY_RANK.get(s, 0))


def _primary_suspect(cluster: Cluster, services: dict[str, Service]) -> str:
    """Most upstream service in the cluster (fewest dependencies); earliest alert breaks ties."""
    candidates = sorted(cluster.alerts, key=lambda a: (upstream_rank(a.service, services), a.timestamp))
    return candidates[0].service


def build_digest(clusters: list[Cluster], services: dict[str, Service]) -> list[DigestEntry]:
    entries = []
    for cluster in clusters:
        severity = _cluster_severity(cluster)
        suspect = _primary_suspect(cluster, services)
        owner = services[suspect].owner if suspect in services else "unknown"
        duration_min = round((cluster.end - cluster.start).total_seconds() / 60, 1)
        summary = (
            f"{len(cluster.alerts)} alert(s) across {len(cluster.services)} service(s) "
            f"over {duration_min} min. Likely root cause: {suspect} (owner: {owner})."
        )
        entries.append(
            DigestEntry(cluster=cluster, severity=severity, primary_suspect=suspect, owner=owner, summary=summary)
        )
    return sorted(entries, key=lambda e: (SEVERITY_RANK.get(e.severity, 0), len(e.cluster.alerts)), reverse=True)
