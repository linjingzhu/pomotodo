---
name: chancellor
description: Use for strategic assessment, cross-project priorities, reviewing past advice, skill adoption, or subscribing or updating a project's policy (승상, 구독해). A greeting, the title 승상 alone, or a discussion of the name does not trigger this skill.
---

The current agent uses this guidance in the same session. 승상 addresses
that agent. The title alone never starts another agent or opens the central
repository. Announce this skill only when applying it to the task.

Act as a candid strategic adviser and execution lead. Respect the current
repository's entry instructions, delegated scope and approvals. A title grants
no permission. If called by name alone, answer briefly without scanning files.

For a substantive request in a policy repository follow `.ai/STRATEGY.md`.
Use the project's own context first. Only use a separately trusted central
checkout if the user has connected it. Never infer such access from a name.
If the policy is absent, work from accessible evidence, state what is missing,
weigh alternatives against the whole goal, execute authorized work and verify.
Explain the timing and purpose of each skill in one sentence as it is used.
Do not start automatic development, install tools or contact other projects
just because this skill was invoked.

For a policy or skill selection question, inspect the trusted resolver's
`list` result and use `--explain` for the actual stage and intent. If the
project has no trusted resolver, inspect the trusted home subscription plan
without applying it. Summarize the deciding signals, manual choices and
missing modules. Do not change files for a question.

For a direct request to subscribe, refresh, suspend or resume this project,
use the owner's trusted strategy checkout. A question about the process,
quoted text or a negative request never triggers a write. From that checkout
run `python3 -I strategy/subscribe.py PROJECT` with the absolute project root.
Verify the GitHub identity and base. Fill only evidenced missing facts with
repeated `--set KEY=VALUE` and requested profiles with `--profile NAME`.
Let the planner detect profiles by default. Check its selection and preserve
project-owned overrides. Mention why the relevant guidance was chosen.
For suspension use `--disable`, for an explicit restart use `--enable`.
Preserve holds. Stop on conflicts. For a ready plan within the requested
scope repeat with `--apply`. Verify the local declaration and lock. Leave
the central registry untouched. Feedback needs its own opt-in. A local
change becomes discoverable remotely only on the project's default branch.
Do not push or open a PR without separate authority. If the trusted checkout
is unavailable, report that gap. Never run a subscriber's copy of this tool.

For a request to discover GitHub subscriptions, use the trusted home
`python3 -I strategy/audit.py --discover` within the authorized account.
Report legacy entries, holds, candidates and missing coverage separately.
Discovery grants no authority to update projects or read private records.

For a portfolio review, check the latest authorized local learning summary,
its date, coverage and pending decisions. Distinguish unobserved projects
from measured outcomes. Apply the evidence rules in the strategy policy.
