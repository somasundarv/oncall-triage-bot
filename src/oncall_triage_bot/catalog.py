from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Service:
    name: str
    owner: str
    criticality: str
    depends_on: list[str] = field(default_factory=list)


def load_catalog(path: str | Path) -> dict[str, Service]:
    data = yaml.safe_load(Path(path).read_text())
    services = {}
    for entry in data["services"]:
        svc = Service(
            name=entry["name"],
            owner=entry.get("owner", "unknown"),
            criticality=entry.get("criticality", "tier3"),
            depends_on=entry.get("depends_on", []),
        )
        services[svc.name] = svc
    return services


def related(a: str, b: str, services: dict[str, Service]) -> bool:
    """True if a and b are the same service, or directly dependency-linked in either direction."""
    if a == b:
        return True
    svc_a = services.get(a)
    svc_b = services.get(b)
    if svc_a and b in svc_a.depends_on:
        return True
    if svc_b and a in svc_b.depends_on:
        return True
    return False


def upstream_rank(name: str, services: dict[str, Service]) -> int:
    """Fewer dependencies = more upstream = more likely root cause. Unknown services rank last."""
    svc = services.get(name)
    if svc is None:
        return 10_000
    return len(svc.depends_on)
