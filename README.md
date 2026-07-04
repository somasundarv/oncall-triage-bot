# oncall-triage-bot

![CI](https://github.com/somasundarv/oncall-triage-bot/actions/workflows/ci.yml/badge.svg)

Collapses a noisy batch of alerts into a handful of incident digests, each
pointing at the likely root-cause service and the team that owns it. Built
around the classic on-call problem: one root cause (a degraded payment
provider, say) fans out into N separate pages across N dependent services,
and the on-call engineer has to manually figure out they're the same
incident before they can even start triaging.

This tool does that correlation step algorithmically — no LLM required.

## How it works

1. **Service catalog** (`catalog.py`) — services with an owning team,
   criticality tier, and `depends_on` (direct dependencies). This is the
   dependency graph used for correlation.
2. **Alerts** (`alerts.py`) — a flat batch of incoming alerts (id, timestamp,
   service, severity, summary, source), sorted chronologically.
3. **Clustering** (`cluster.py`) — greedy chronological pass: an alert joins
   the most recent open cluster if it's related (same service, or a direct
   dependency link in either direction) to a service already in that
   cluster, and falls within `--window-minutes` of that cluster's most
   recent alert. Otherwise it starts a new cluster.
4. **Digest** (`digest.py`) — for each cluster: severity = max severity of
   its alerts; primary suspect = the most upstream service in the cluster
   (fewest dependencies — the heuristic root-cause candidate), earliest
   alert breaking ties; owner = that service's team.

## Usage

```bash
pip install -e .

oncall-triage-bot \
  --catalog examples/service_catalog.yaml \
  --alerts examples/alerts.yaml \
  --format markdown
```

### Example

`examples/alerts.yaml` has 5 raw alerts: a payment-provider degradation that
cascades into checkout-service errors (4 alerts, 09:06–09:14), plus one
unrelated recommendation-engine warning two hours later. The catalog records
`checkout-service` as `depends_on: [payment-provider]`.

```
| Severity | Alerts | Services | Window | Primary suspect | Owner | Summary |
|---|---|---|---|---|---|---|
| critical | 4 | payment-provider, checkout-service | 09:06:30–09:14:00 UTC | payment-provider | payments-team | 4 alert(s) across 2 service(s) over 7.5 min. Likely root cause: payment-provider (owner: payments-team). |
| warning | 1 | recommendation-engine | 11:42:00–11:42:00 UTC | recommendation-engine | ml-platform-team | 1 alert(s) across 1 service(s) over 0.0 min. Likely root cause: recommendation-engine (owner: ml-platform-team). |
```

5 raw pages become 2 digest entries, and the critical one correctly points
at `payment-provider` (0 dependencies, most upstream) rather than
`checkout-service` (which fired the first alert someone would otherwise
chase).

Gate CI/ops tooling on severity:

```bash
oncall-triage-bot --catalog ... --alerts ... --fail-on-critical
```

## Input formats

```yaml
# service_catalog.yaml
services:
  - name: checkout-service
    owner: payments-team
    criticality: tier1
    depends_on: ["payment-provider"]
```

```yaml
# alerts.yaml
alerts:
  - id: PD-1001
    timestamp: "2026-03-04T09:06:30Z"
    service: payment-provider
    severity: critical
    summary: "Payment provider error rate above 10%"
    source: datadog
```

## Limitations

The clustering heuristic is intentionally simple: direct dependency links
only (no transitive graph walk), and a single sliding time window. Two
unrelated incidents that happen to share an upstream dependency within the
window could get merged. Good enough to demo noise reduction; not a
substitute for a real correlation engine in production.

## Development

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

## Roadmap

- Transitive dependency walk (not just direct links) for deeper service graphs.
- Pull alerts live from the PagerDuty Events API instead of a static YAML batch.
- Post digest entries directly to Slack/PagerDuty instead of printing a report.

## License

MIT
