# Virtuoso

A model-agnostic agent plugin that packages a complete **governance & dispatch system**: a
planning surface that specifies and sequences work, hands dispatch-ready specifications to an
implementer, and closes the loop with terminal records, retrospectives, audits, and
documentation hygiene — driven by a **per-project governance registry** that each project
declares for itself.

Virtuoso's skills are plain-language instructions and its tools are plain scripts and files,
so the method applies to any capable LLM agent, whoever makes the model. It is packaged today
for the Claude Code, Codex and Google Antigravity hosts; host-specific conveniences (such as the progress band)
are added only where a host supports them, and nothing in the method depends on them.

## What it is

Virtuoso models a workflow between **roles**, never products:

| Role | What it does |
|---|---|
| **planner** | plans the roadmap, writes specifications, makes decisions, closes work out |
| **implementation agent** | executes a fully-specified item without inventing decisions |
| **reviewer** | reviews work against its specification |
| **repository operator** | performs the repository mutations the project's git policy permits |

Rename them in `policy.actors`. The same session may hold several roles at once; whether
they must be held by *different* actors is an optional project policy, not an assumption.

A specification must be complete because an incomplete one cannot be executed without
inventing the missing decisions — by anyone, at any capability. Virtuoso makes no claim
that one host or model is inherently more capable than another.

## Install

In Claude Code:

```
/plugin marketplace add gorillabrown/virtuoso
/plugin install virtuoso@virtuoso-marketplace
```

In Google Antigravity (`agy` CLI, App or IDE), install from a clone of the public repository:

```
git clone https://github.com/gorillabrown/virtuoso
agy plugin install ./virtuoso/plugins/virtuoso
```

Then register your project: `/virtuoso:virtuoso-init` in Claude Code, `/virtuoso-init` in
Antigravity.

## The governance registry

Everything resolves through one authority.

| Artifact | Role |
|---|---|
| `Virtuoso/workspace-layout.json` | **the machine manifest — the authority** |
| `Virtuoso.Governance.Readme.md` | a synchronized human view, with protected sections that are yours |

The manifest declares its own `schemaVersion` and the plugin range it works with. Every
registered role carries its full metadata:

```jsonc
"workRegister": {
  "path": "docs/work-register.csv",     // OR "external": "monday:board/1234567890"
  "provider": "csv",                    // markdown csv xlsx jsonl json directory snapshot
                                        // connector issue-tracker database external none
  "authority": "live",                  // live terminal mirror report evidence archive
                                        // reference unknown
  "mutability": "read-write",           // read-write append-only generated read-only immutable
  "owner": "roadmap-review",
  "allowedWriters": ["roadmap-review", "dispatch-closeout"],
  "validation": "csv-headers",
  "classification": "active",           // active | historical | unknown
  "origin": "authored",                 // authored | generated | unknown
  "generatedFrom": "",                  // for a derived artifact: its source role
  "generatedBy": ""                     // for a derived artifact: its registered generator
}
```

The rules every skill follows:

1. **Authority is declared, never inferred from a name.** A role called `sprintCatalog` is
   authoritative only if its `authority` says `live`.
2. **Resolve, never guess.** An unregistered role is an error naming the fix, not a fallback
   to a conventional path.
3. **A registered-but-absent target is reported**, never silently repointed at a lookalike.
4. **Write only where `allowedWriters` names you**, and never to an `archive`, `unknown`,
   `read-only`, or `immutable` role.
5. **Generated artifacts are regenerated, never hand-edited.**
6. **External identifiers are valid registrations** — a board, project, database, or service
   id is never reported as a missing file.
7. **Project extensions live under `x-`** and survive plugin upgrades verbatim.

### Project overlays

A project that needs a shipped skill, agent, or reference to behave differently registers an
optional, read-only `overlays` directory instead of forking the file. Inside it, a file at the
same relative path as a shipped one carries that project's additions — `skills/<skill>/SKILL.md`,
`agents/<Agent>.md`, `references/<file>.md` — and every skill and agent applies its own overlay
plus the overlay of any reference it reads. The one exception is
`references/registry-contract.md`: it defines what an overlay may do, so a project cannot
overlay it and thereby rewrite its own limits.

```jsonc
"overlays": { "path": "Virtuoso/overlays", "provider": "directory",
              "authority": "reference", "mutability": "read-only", "allowedWriters": [] }
```

Opt-in: `create` neither registers the role nor makes the directory, and an unregistered
role, an absent directory, and no matching file all mean "use the shipped file alone".
Lookup is case-exact on every filesystem, so an overlay cannot work on one platform and
silently vanish on another. An overlay adds to a shipped instruction and wins on conflict,
with one exception — it may not loosen a shared-contract safety rule (registry resolution,
read-only preflight, write permission, git safety, provenance, the issue contract), because
anyone who can write the project folder can write an overlay.

A project-specific rule has two halves: a **declaration** (a registry role or a `policy.*`
key — typed, validated, gate-able) and a **body** (prose in an overlay). A declaration with no
body is an identifier no ceremony can apply, and the plugin reports it. The corollary matters
as much: if a constraint can be a policy value or a mechanical check, make it one — an overlay
is applied at the agent's discretion, a policy value is enforced.

```sh
python <plugin>/scripts/virtuoso_registry.py --root . overlays
python <plugin>/scripts/virtuoso_registry.py --root . overlays --for agents/<Agent>.md
python <plugin>/scripts/virtuoso_registry.py --root . overlays --scaffold
```

`/virtuoso:project-profile` walks a project through both halves: it reports what is already
specific, interviews from a fixed catalogue, previews every change, writes only the policy
half, and emits the overlay half for you to save.

Full contract: [`plugins/virtuoso/references/registry-contract.md`](plugins/virtuoso/references/registry-contract.md).

## Four separate operations

```
check    read-only validation and discovery.       ZERO project writes, always.
adopt    register an established project in place. Never rewrites its documents.
create   initialize a new workspace.               Requires --authorize.
repair   preview repairs; apply only with --apply. Transactional, with verified backups.
```

Every invocation prints two parseable lines:

```
virtuoso-status: <status>
writes: <N>
```

| status | meaning | writes |
|---|---|---|
| `ready` | registered, valid, nothing to do | 0 |
| `warning` | usable; non-blocking findings | 0 |
| `repair-needed` | error-severity findings; a repair plan exists | 0 |
| `repair-preview` | a repair plan was produced, not applied | 0 |
| `repaired` | an approved repair was applied | ≥0 |
| `adoptable` | established project, not yet registered | 0 |
| `adopted` | adopt registered it in place | ≥1 |
| `created` | create initialized a new workspace | ≥1 |
| `none` | nothing here and nothing to adopt | 0 |
| `failed` | could not complete; nothing partial was written | 0 |

`--json` adds the full structured result. **The SessionStart hook runs `--mode check`**, so
starting, clearing, or compacting a session never creates, heals, vendors, or rewrites a
project file.

## Work-register providers

Roadmap ceremonies never open a register file. They ask a provider, and negotiate its
capabilities before planning work.

| Provider | Registration |
|---|---|
| local CSV | a path |
| local Markdown table | a path |
| spreadsheet | a path (needs `openpyxl`) |
| connector-backed task manager | an external identifier, e.g. `monday:board/1234567890` |
| issue tracker | an external identifier, e.g. `jira:project/ABC` |
| database | an external identifier, e.g. `postgres:table/public.work_items` |
| read-only snapshot | a path to a timestamped capture |

Capabilities: `list-active`, `read-sequence`, `read-status`, `write-status`,
`read-prerequisites`, `read-effort`, `store-spec-link`, `record-completion`, `next-eligible`,
`create-item`.

Three roles, deliberately separate:

- **`workRegister`** — the live work register, the only place item status is true;
- **`terminalLedger`** — the append-only record of finished work;
- **`sprintCatalog` / `sprintQueue`** — optional compatibility export and generated report.

**Field names and status words are yours.** Map them in
`policy.workRegister.fieldMappings` and `policy.workRegister.statusMappings`. Nothing
requires the literal words *Queued*, *In Flight*, or *Full Spec*.

Every derived figure states its provider, source, and snapshot time. A figure whose inputs
are missing is reported as **not computable** with the missing inputs named — never
approximated. Mutations are optimistically concurrent and idempotent; a cross-system
partial failure leaves a recovery record naming exactly what remains.

Bringing a **new** item into a register is itself a registered mutation, `create-item`:
planned against proof of absence in a fresh snapshot, separately authorized through
`policy.workRegister.creators`, idempotent across the gap before the snapshot shows the new
item, and never performed by calling a connector's raw create outside the handshake.

## Locating the plugin

Skill bodies cannot expand `${CLAUDE_PLUGIN_ROOT}`. Use the launcher, which resolves the
newest valid installed version from `~/.virtuoso/installs.json` — a record keyed **by plugin
version**, so two installed versions never overwrite each other's discovery state.

```sh
# Unix-like shell
"$HOME/.virtuoso/bin/virtuoso" virtuoso_preflight --root . --mode check
```

```powershell
# Windows PowerShell
& "$HOME/.virtuoso/bin/virtuoso.ps1" virtuoso_preflight --root . --mode check
```

`VIRTUOSO_PLUGIN_ROOT` overrides both. If neither resolves, the plugin says it could not be
located rather than guessing a path.

## Command-line surface

| Script | Purpose |
|---|---|
| `virtuoso_preflight.py` | check / adopt / create / repair, plus `--check-document` |
| `virtuoso_registry.py` | read-only queries: `roles`, `resolve`, `overlays` (incl. `--scaffold`), `provider`, `items`, `next`, `combine`, `kpis` (`--why`), `cost` (`--dispatch`, `--last`, `--why`), `results` (`--why`), `changes`, `guards` (`--tried`), `closeout`, `lessons`, `holding`, `repo`, `recovery`; and the explicit writers `snapshot` (incl. `--import`), `closeout --prepare`, `lessons --record-status` / `--record-link`, `holding --record`, `changes --record` / `--undo`, `guards --copy`, `create-item`, `mutation-plan`, `mutation-confirm`, `mutation-abandon` |
| `virtuoso_registry.py footprint` | the disk footprint: worktrees, clones, `temp` role scratch and pytest basetemps, sized and classified (read-only; `--dispatch ID` for one run); `--remove PATH` and `--extract PATH` preview, and `--apply` removes a redundant or regenerable one or writes a git tree's unique commits as patches |
| `virtuoso_guard.py` | the cost-guard hook entry (the plugin's hooks run it; it acts only in a Virtuoso project) |
| `generate_board.py` | the roadmap board (--create registers and creates it), read from the configured provider |
| `build_register_report.py` | the generated spreadsheet report (declared generated roles only) |
| `validate.py` | structural validation of the plugin itself |

Every command writes UTF-8 to stdout and stderr, whatever the console's code page, so a
Windows shell that pipes or redirects the output needs no `PYTHONIOENCODING`.

## Cost guards

In a project with a Virtuoso registry, the plugin's hooks catch waste as it happens. Each
guard holds a costly step **once**, says what it costs and the ways on, and lets the
identical step through when you send it again. Any error, missing capability or headless
run lets the step through. An unattended session never holds: one running with permissions
bypassed, or bound to a dispatch whose time log is open, lets every step through and logs an
`unattended` receipt instead, so the cost still shows in `guards`; a cost hold never replaces an issue-document stop, a git-safety
rule or a write permission. Guard state lives in your own `~/.virtuoso/guard/`; the project
is never written by a hook.

| Guard | What it does |
|---|---|
| Cold return | Holds a typed message once after the conversation's cache has expired on a large context, with its re-read price. Messages the host injects (task notifications, messages from other sessions) are never held. With one open time log in the project it offers a ready-to-paste `/compact keep …` line, never a fresh start; otherwise, a handoff note for `/clear` |
| Retry | Denies once the same failing command after it failed twice with nothing changed, in workers too |
| Big read | Denies once a whole-file read over 64 KB in the top-level session: read a range, or read again |
| Waits and resumes | `timing --resume` records what a wait past the cache lifetime costs; `--end` fills the row's tokens |
| Tried and failed | What was tried and dropped, read from the transcript, carried into the issue document, epic state and git hand-off (`guards --tried`) |
| Model changes | `cost` prices a top-level model change; the skill rule is to change models at worker boundaries |
| Compaction | Phase gates print a `/compact keep …` line above 75% of the context |

`cost --dispatch <id>` prices a dispatch — orchestration apart, each row beside its time —
in tokens and dollars at API prices (`policy.cost.units`: `both`, `tokens` or `dollars`).
Every figure says what kind of number it is (`measured`, `inferred`, `estimated`); a model
with no price card is *not computable*, never approximated. Turn any guard off with
`policy-set guards.<name>.enabled --value-json false` (or all of them, `guards.enabled`).

Time logs older than dispatch bindings get their cost from `timing --backfill`, which
`/dispatch-closeout` runs at close-out; a dispatch's own timing writes touch only its own log.

## Did it work?

Every change that matters is dated in the **change ledger** — a policy set, a lesson's
status, a new plugin version, or one recorded by hand (`changes --record`, `--undo`).
`results [CH-NNN]` puts the work after a change against the work before it: cost per
measured row (or, for a lesson, the share of time on rows the plan missed), a minimum
sample before any verdict, the range when baselines disagree, trade-offs and confounders
named. Time logs that predate this release get their cost **backfilled** by `timing --backfill`
from the transcripts your host still keeps, so there is a baseline from the start.

## Three paths to execution, one destination

| Path | Opens | May start |
|---|---|---|
| **Ad hoc** | `/storyboard` (scope) → `/write-plan` (plan) → the `virtuoso` skill (execute) | any time, for work that is not on the roadmap |
| **Roadmap dispatch** | `/next-dispatch` → the `virtuoso` skill | after a roadmap review has placed the item |
| **Roadmap epic** | `/epic` → the `virtuoso` skill, every session | after a roadmap review has placed the item as `Path: epic`, or on a combination of specified roadmap items that `/epic` checks and charters as one run |

Every path delivers the same thing to execution. That means work aligned with you, a
specification that passes the shared readiness rubric, and awareness of the project and
codebase around it (verified edit sites, impact on other work, lessons applied). The work
runs under the `virtuoso` skill, the only skill that executes, and closes through
`/dispatch-closeout`. `/storyboard` only scopes, and `/write-plan` only plans. Neither
starts the work. The ad hoc path never writes the roadmap. Its plans wait in an opt-in `holdingBay` role until the next
`/roadmap-review` absorbs them onto the master roadmap, whether they ran or not. The contract:
[`execution-paths.md`](plugins/virtuoso/references/execution-paths.md).

## Skills

Invoked through the plugin namespace, e.g. `/virtuoso:roadmap-review`.

| Skill | Slash | Purpose |
|-------|-------|---------|
| `virtuoso` | — | Multi-step execution discipline; the only skill that executes |
| `storyboard` | `/virtuoso:storyboard` | Scope ad hoc work with you to a draft stub; never plans or executes |
| `write-plan` | `/virtuoso:write-plan` | Turn the draft stub into a full, dispatch-ready plan with its roadmap slot; hand off to Virtuoso or hold |
| `epic` | `/virtuoso:epic` | Launch materials for a multi-session run: an epic-scale roadmap item, or a combination of roadmap items serialized where they share files |
| `roadmap-review` | `/virtuoso:roadmap-review` | Heavyweight roadmap recalibration |
| `roadmap-status` | `/virtuoso:roadmap-status` | Read-only status briefing |
| `next-dispatch` | `/virtuoso:next-dispatch` | Finalize and dispatch the next item |
| `dispatch-closeout` | `/virtuoso:dispatch-closeout` | The transactional close-out crossing |
| `mid-dispatch-decision` | `/virtuoso:mid-dispatch-decision` | Decide when a dispatch pauses mid-run |
| `governance-sweep` | `/virtuoso:governance-sweep` | 3-phase doc hygiene: discover → approve → fix |
| `3rd-party-audit` | `/virtuoso:3rd-party-audit` | External audit lifecycle |
| `metathink` | `/virtuoso:metathink` | Agree the question, challenge the analysis, then get the conclusion; straight through under another skill or agent |
| `effort-levels` | — | Effort sizing (modifier) |
| `adversarial-review` | — | Structured red-team review (modifier) |
| `git-handoff` | — | Hand-off packet for a session that cannot mutate the repository |
| `preserve-session` | `/virtuoso:preserve-session` | Save a settled session before it is cleared: file every keeper in its registered home, write a verified session record, then say it is safe to clear |
| `delayed-start` | `/virtuoso:delayed-start` | Defer execution to a clock time or delay |
| `catfish` | `/virtuoso:catfish` | Put a curious, well-informed challenger on a plan's owner: it wakes fresh at each interval or costly step, questions the work across 27 domains with the evidence attached, and follows each change to its result, while the owner keeps every decision |
| `virtuoso-init` | `/virtuoso:virtuoso-init` | Register a project, or initialize a workspace |
| `project-profile` | `/virtuoso:project-profile` | Establish what makes this project different — declarations and their bodies |

## Shared references

One home each, so nothing can drift apart:

| Reference | What it settles |
|---|---|
| [`registry-contract.md`](plugins/virtuoso/references/registry-contract.md) | roles, providers, capabilities, the status contract |
| [`readiness-rubric.md`](plugins/virtuoso/references/readiness-rubric.md) | the single versioned readiness rubric (v1.0) |
| [`git-policy.md`](plugins/virtuoso/references/git-policy.md) | the git policy ladder, detection, and the universal safety rules |
| [`actors-and-interaction.md`](plugins/virtuoso/references/actors-and-interaction.md) | actor roles and the interaction adapter |
| [`execution-paths.md`](plugins/virtuoso/references/execution-paths.md) | the three paths to execution and the one destination they share |

## Git behaviour is project policy

`policy.git.policy` picks one rung of the ladder: `read-only`, `prepare-no-stage`,
`explicit-path-stage`, `explicit-path-commit`, `push`. The default branch and remote are
**detected**, never assumed; a repository with **no remote** is fully supported; branch
cleanup is maintenance, not a dispatch prerequisite; a stale index lock is **reported**,
never removed automatically; and the plugin is worktree-aware, so a dirty primary tree does
not invalidate a clean dedicated execution worktree.

Under every policy: inspect first, stage exact paths, preserve unrelated work, no
destructive flags, and no force-push without explicit authorization.

## Agents

A dispatchable roster in `plugins/virtuoso/agents/`, routed by **task tier** — a property of
the task, not a ranking of whoever runs it:

| Agent | Task tier | Role |
|-------|-----------|------|
| `Aristotle` | cross-cutting | Lead — investigation, cross-system work, root cause |
| `Hercules` | bounded | Single-domain implementation |
| `Hermes` | mechanical | Prescribed changes (config, renames, repository operations) |
| `Hippocrates` | mechanical | Test execution and coverage-gap reporting |
| `Plato` | bounded | Code-quality review |
| `MarcusAurelius` | bounded | Documentation, compliance, drift detection |
| `Socrates` | bounded | Measurement and tuning specialist |
| `Pythagoras` | bounded | Data-integrity auditing |
| `Archimedes` | bounded | Display and statistics auditing |
| `Hesiod` | cross-cutting | Behavioural KPI evaluation |

`skills/virtuoso/references/zeus.md` is the orchestration protocol the `virtuoso` skill
reads; it is not a dispatchable subagent. The specialist agents read their commands from the
project's **registered commands**, so they carry no project's script names, sample sizes, or
thresholds of their own.

## External prerequisites (optional)

- **`anthropic-skills`** — `docx` and `xlsx`, for document and spreadsheet mechanics.
- **`product-management`** — `write-spec` and `roadmap-update`, used by `roadmap-review`.

## Requirements

- Python 3.12+ with the standard library for the registry, the providers, and the CLI.
- `openpyxl` only for the spreadsheet provider and the generated report. It is a **declared**
  dependency: when it is absent, those capabilities are withdrawn with a message naming it,
  never an import error mid-ceremony.

## Upgrading from 1.17.7

- The deep-reasoning skill is now `metathink`; its rules moved with it.
- Some hosts use its earlier name as their own request for deeper reasoning on one turn, so the bare word no longer starts the skill.
- The earlier command, `/virtuoso:ultrathink`, still works until the next major release.

## Upgrading from 1.15

Virtuoso 1.16 renames the skill that starts the next roadmap item: `dispatch-kickoff` is now
`next-dispatch` (`/next-dispatch`). `/dispatch-kickoff` and a workspace layout naming
`dispatch-kickoff` keep working for this release, with a warning that names the fix. See
[`docs/MIGRATION-1.16.md`](docs/MIGRATION-1.16.md).

1.16 also adds the cost guards, on by default (turn them off with
`policy-set guards.enabled --value-json false`), and two roles: `changeLedger`, created for
new workspaces and offered to existing ones by `changes` / `results` with the entry to add,
and the opt-in `guardLog`. `timing --backfill` records the cost of closed time logs once
they have settled for 24 hours (as of the next release, it is the only way it runs).

## Upgrading from 1.14

Virtuoso 1.15 renames the dispatch vocabulary: the skills `dispatch-kickoff` and
`dispatch-closeout`, `dispatch_guards`, and `timing --dispatch`. The old names keep working
for this release, with a warning that names the fix. See
[`docs/MIGRATION-1.15.md`](docs/MIGRATION-1.15.md). (`dispatch-kickoff` is itself
`next-dispatch` from 1.16; see *Upgrading from 1.15*.)

## Upgrading from 1.3.x

Virtuoso 1.4 carries breaking changes despite the minor version number: the registry schema
moves 1 → 2 and several bundled scripts are removed. See
[`docs/MIGRATION-1.4.md`](docs/MIGRATION-1.4.md). Migration itself is non-destructive and
previewed; unknown legacy roles stay unclassified, and the legacy local catalog migrates as
a read-only compatibility mirror rather than being reinterpreted as authoritative.

## Privacy

Virtuoso collects nothing and sends nothing to its author or anyone else: everything it
creates stays in your project and its repository. See [`PRIVACY.md`](PRIVACY.md).

## License

MIT
