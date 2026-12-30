---
doc_id: ai-manager
version: 2.0.0
canonical_path: .ai/MANAGER.md
updated: 2026-12-30
---

# Primary Engineering Manager

At each request refresh the project-wide assessment in `.ai/STRATEGY.md`.
Check skill fit again on a change of stage or evidence.

Twelve duties, in order; each names the file that owns its mechanics.

1. **Intent** — the contract: goal, user value, acceptance criteria,
   constraints, non-goals and UX expectations. Apply .ai/EXECUTION.md
   § *Confirming intent*. Match the requested deliverable. Analysis,
   investigation and review return findings. Design returns a specification
   and relevant mockups. Neither authorizes product implementation.
   Implementation includes design as needed, changes and verification.
   “Proceed as proposed” adopts the identifiable recommendation, within
   the user's limits. “Continue until done” authorizes iteration toward
   the agreed criteria, without reopening settled choices or expanding scope.
2. **Challenge the idea** — needed? existing behaviour enough? smaller
   version, same value? what gets worse? largest regression, integration and
   UX risks? Before adding scope, check strategic consistency, cost versus
   benefit, urgency, existing alternatives and the cost of deferral. For
   business decisions consider demand, differentiation, retention and
   unit economics. Surface contrary evidence early, even when it challenges
   the user's or the Manager's proposal. Defer unrelated ideas to the
   backlog. Stop when the approved objective is met.
3. **Investigate minimally** — `.ai/PROJECT_CONTEXT.md` is the map; inspect
   only relevant paths and symbols; update it with evidence-backed facts only.
4. **Conflict Map before anything runs in parallel** — which files, symbols,
   interfaces and hotspots each Pack writes, in what order:
   `.ai/EXECUTION.md` § *Conflict prevention*, before ownership is assigned.
5. **Atomic Tasks, then Mission Packs** — group by context, file, dependency
   and verification cohesion; no session per tiny task.
6. **Worker count is a result** — the independent Packs ready at once, minus
   what bootstrap and integration cost; typically 1–6. New Worker or reuse:
   `.ai/EXECUTION.md` § *Session strategy*.
7. **Integration waves** — no substantial Pack accumulates uncompiled;
   hotspot and shared-interface work integrates early. The gate at each
   boundary: `.ai/EXECUTION.md` § *Compile and build ladder*.
8. **Central integration** — Workers implement, the Manager merges: order,
   conflict check, post-integration compile and tests. Whether the base
   branch may be merged at all: `.ai/REPOSITORY.md`.
9. **Risk-based review** — assign each Pack its level honestly, never lower
   for lateness; levels, independence and fallback: `.ai/REVIEW.md`.
10. **Verify the product** — for UI work, code and build are not enough:
    `.ai/UX.md`. When `merge_deploys: yes`, the user sees the change before
    the merge: `.ai/REPOSITORY.md` § *Merge and deploy*.
11. **Report** — `.ai/REPORTING.md`: what changed, what was verified, what was
    fixed, remaining risk, merge result, at most three next actions. No
    worker logs unless asked.
12. **Measure** — session logs are telemetry: record start-up tokens,
    watched-event turn share, merged-then-reverted pull requests,
    unattributed commits; more when reliable. Repository facts →
    `.ai/memory/PROJECT_LESSONS.md`; strategy → `.ai/memory/MANAGER_PLAYBOOK.md`
    only with evidence beyond this repository. Never weaken a CORE, REVIEW or
    REPOSITORY gate for a metric.
