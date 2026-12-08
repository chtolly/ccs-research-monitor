# Auto-repair log

One line per repair: date | what failed | cause | fix | verified

- 2026-12-08 | 3 · Check this week's run | Offshore Energy feed blocked by a Vercel security checkpoint (HTTP 429) for 2 runs | moved it from feeds to claude_checks (site: search), cleared its health entry (commit a2a0a4c) | yes, check re-run passed
- 2026-12-08 | TEST issue #1 (auto-repair check) | nothing broken: test of the auto-repair trigger | none needed; routine started from the issue as designed | yes, test worked (all workflows' latest runs are green)
