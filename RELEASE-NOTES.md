# Virtuoso Release Notes

## v1.17.8 (2026-12-29) — Metathink, a Catfish that asks less, and a roadmap review you can challenge

### Ultrathink is now Metathink

- **You agree the question before it answers.** Put a question to `/virtuoso:metathink` and it
  stops for you four times: at the question and the plan, at the analysis, at one narrow
  question, and at the conclusion. Challenge any finding by its label, and it checks the
  evidence again, then redoes only what relied on it.
- **It recommends nothing until the end.** The analysis sets out every option the same way,
  with its sources and how sure it is.
- **"Just give me the answer" skips ahead**, at any point or in the first message, and the
  conclusion names what you hadn't accepted. Agents, other skills and tasks see no stops, and
  "diagnose, then fix" stops before the fix.
- **Why the new name:** Claude Code uses the word "ultrathink" for its own request for deeper
  reasoning on one turn. `/virtuoso:ultrathink` still works until the next major release; the
  bare word no longer starts the skill.

### roadmap-review

- **The three checkpoints now each settle something.** You agree the review's question after
  the audit, accept or challenge numbered findings after the assessment, and only then see a
  plan.
- **Every finding says what on file disagrees with it**, and each decision in the plan names
  the findings it relies on, so a challenge redoes only those.
- **A short review when little has changed.** The review offers it with its reasons, and you
  decide. "Just give me the plan" skips ahead, and never approves a change by itself.

### Catfish

- **It asks far less.** The first round is a full one; later rounds send at most five
  questions. In tests against the version before it, the middle run asked 5 questions instead
  of 26, with fewer false alarms.
- **It did not catch more problems in those tests:** 3 of 7, against 4 of 7 before. That gap
  is small enough to be chance.
- **It questions the plan across 27 domains**, and checks the evidence before it asks.
- **It wakes fresh.** Each round looks at the raw records before its own notes.
- **It follows each change to a result:** verified, no effect, made things worse, or not
  measurable.
- **A question log, if you want one.** Register the optional `questionLog` role, and the new
  `questions` command records each question, its answer and what came of it.
- It reports a stall as soon as it sees one, and reads refusal and retry logs as evidence.

### Catching lost time

- **The `virtuoso` skill** puts a watcher on each background job instead of polling it, tries
  one worker before going wide, and gives way to critical work that has a slot reserved.
- **`mid-dispatch-decision`** rules on a flaky test once per dispatch, and carries a correctness
  finding only with a test that shows it harmless.

### Cost records

- **Closing one dispatch no longer writes to the logs of others.** Missing cost records are
  filled in only by `timing --backfill`, which `/dispatch-closeout` runs.

### The change ledger's lock

- On Windows, a write no longer stops with an error while another writer's lock is being
  removed. A lock held for over a minute, such as by a sleeping laptop, can no longer be taken
  by a second writer that then uses the same id.

### Releasing

- `release.py` refuses to publish a file that holds a name from the development repository's
  private list, `--branch` releases a branch other than main, and `--skip-suite` leaves out
  the full test run and says so.
- Examples, test data and older release notes no longer carry details of real projects.

### Credits

The methods in Metathink and Catfish follow an essay by Felix Rieseberg. Each skill says which
methods come from it and which are additions.

## v1.17.7 (2026-11-24) — catfish covers every open issue and rescans each round

### catfish

- **Catfish now probes every open issue, not two to four.** It lists every issue worth
  probing, sorts them by topic, and reduces them to the fewest questions that answer them
  all. The owner gets one bullet per category, holding all of that category's questions.
- **Set-up targets the work.** Catfish scans the active work first, identifies the
  orchestrators, and has you choose which work is in scope before anything is sent. With
  several owners, each one gets only the questions about its own work.
- **Each round rescans.** At the start of every round it repeats the scan, and handles
  work that started, stopped, lost its owner or changed plan since the last round.
  Widening the scope stays your call.

## v1.17.6 (2026-11-24) — a stopped background task no longer blocks preserve-session, and fixes for the Claude plugin directory

### preserve-session

- **The `preserve-session` gate no longer jams on work that has already ended.** It
  refused sessions whose background work had long finished, because it accepted only one
  kind of evidence: a completion notice in the transcript. It now also accepts the host's
  own word that something ended:
  - a stop (`TaskStop`, or the earlier `KillShell`) that the host confirmed, or answered
    with "No task found" or "is not running". The gate follows the stop's task id back to
    the launch's result; before, it compared tool-use ids only;
  - the `[exited with code N]` or `[killed]` line the host appends to a background task's
    output file, for a task whose completion notice never reached the transcript;
  - a scheduled-job listing (`CronList`), taken after a check-in was created, that no
    longer shows it. Job ids are now also read from a creation result's text
    ("Scheduled one-shot task a1b2c3d4"), so check-ins scheduled several at a time can
    be paired. A creation the host refused is no longer counted as a holding.

  Anything else still counts as running: a stop that failed for another reason, an
  output file without its end line, or a check-in no listing has dropped. The skill now
  has the agent list scheduled jobs (read-only) before refusing on a check-in, and never
  stop or delete anything just to clear the gate.

### Fixes for the Claude plugin directory

The directory's automatic policy check refused v1.17.3. This release clears every finding
the plugin can clear itself. Nothing changes in what the plugin does.

- **The listing icon.** `.claude-plugin/icon.png` is the new conductor logo: a square PNG,
  1709 px a side, which the directory reads as the listing icon.
- **No SVG.** The alternate host's composer icon is now `assets/virtuoso-small.png`, the
  same rings drawn as a 512 px PNG. The directory accepts no SVG apart from the plugin's
  own icon.
- **Template frontmatter.** The close-out, epic charter, plan and state templates no
  longer open with frontmatter of their own. Each carries its keys in a labelled block,
  which `/epic` and `/dispatch-closeout` write as the opening frontmatter of the file they
  make. Every charter, plan, state and close-out file reads exactly as before.
- **Skill descriptions on one line.** Each skill's description is one quoted line instead
  of a folded block, in the same words.
- **The launcher's loop variable.** A variable named `pass` in `bin/virtuoso` read to the
  check as a password. It's now `round`, and the launcher behaves as before.

**Still waiting on Verified status.** The directory accepts command hooks, mods, a `bin/`
folder and scripts only from a Verified organization. The two findings about running or
downloading code point at those same hooks and launchers. Virtuoso's engine is those
parts, so they stay, and the listing waits on the Verified application.

## v1.17.5 (2026-11-24) — preserve a session before it is cleared, and epics as one register row

### Epics are one row that `/next-dispatch` pulls

- **`/epic` creates one epic row.** After writing the packet, `/epic` commits it to the
  default branch and runs the new `virtuoso_registry epic-row` command. That writes one
  `EPIC-<SLUG>` row with the charter's title, the earliest member's queue position, the
  prerequisites the members wait on from outside the set, and a link to the charter, and
  nests each member under it. It previews by default; `--apply` writes it. For an external
  register it emits one connector request per change. `/epic` no longer prints the kickoff
  itself; it hands off to `/next-dispatch`.
- **`/next-dispatch` pulls the epic row.** It runs the five readiness checks against the
  packet, then prints `launch.md` with a one-line goal as the kickoff, for the first
  session and every resume. It never dispatches a nested item on its own, and routes to
  `/epic` only for a `Path: epic` head item that has no charter yet.
- **Nested items stay real items.** They still satisfy other items' prerequisites and get
  their own close-outs, but are never next in line. Summary figures count their work once
  and the epic row once on the queue. Close-out retires each member and then the epic row;
  `epic-row --release` un-nests unfinished members when a run is aborted. Roadmap review
  re-orders the epic row as one item.
- **Two changes for existing projects.** `epic` is now a default writer of the work
  register; a project whose registry lists that role's writers explicitly must add `epic`.
  A register column named Parent, Parent item, or Member of now means "nested under this
  row" (`member_of`): items in a column with another meaning stop appearing in the queue.

### `preserve-session`

- **`preserve-session`: save a session before it is cleared.** Clearing a long session
  loses its temporary work; archiving it loses its name and settings. The new manual skill
  refuses while anything in the session still runs (a background command, a subagent, a
  scheduled check-in, an open dispatch or progress run) and offers compaction instead;
  when it cannot tell, it refuses. Otherwise it files every keeper in the registered home
  that owns its kind, writes one dated session record of what was kept, where, and what
  was dropped, verifies every destination, and only then prints `Safe to clear: run
  /clear`. It never clears, stops, deletes or pushes anything, and never changes a session
  setting. Its spine is a new `virtuoso_registry session` subcommand: `--gate`,
  `--inventory`, and `--record` (`--apply` to keep the record).
- **A new opt-in role, `sessionRecords`**, holds those records (append-only; writers
  `preserve-session` and `governance-sweep`). `virtuoso-init` offers it, and
  `governance-sweep` lists records older than 90 days as archive candidates.
- **A new actor, `preserve-session`**, is a default writer of `findings`, `issues`,
  `holdingBay` and `sessionRecords`, and of nothing else. **Existing layouts keep their
  writer lists:** a project that already registered those roles must add
  `preserve-session` to each one's `allowedWriters` before the skill can save there; until
  then the write is refused and the refusal names the entry to add.
- **A new holding state, `paused`**, holds a storyboard or plan stopped before alignment,
  with a `Not aligned — <the items still open>` verdict. `storyboard`, `write-plan` and
  `preserve-session` record it; `/storyboard <entry>` resumes it to `storyboarded` once
  aligned (never straight to `planned`); the next roadmap review reconciles it.

## v1.17.4 (2026-11-24) — neutral test fixtures

- **Test fixtures carry placeholder identifiers.** The monday snapshot-import fixtures
  and `test_snapshot_import.py` use neutral placeholders (`example-workspace.monday.com`, board
  `9876543210`). No behavior changes.

## v1.17.3 (2026-11-18) — Google Antigravity support, and effort in hours

### Any host, any model

Virtuoso no longer presents itself as a plugin for one vendor's tools. Its skills are
plain-language instructions and its tools are plain scripts and files, so they work with
any capable LLM agent. It is packaged for Claude Code, Codex and now Google Antigravity.

- **Google Antigravity (`agy` CLI, App and IDE).** A native manifest,
  `.antigravity-plugin/plugin.json`, is bumped with every release alongside the others.
  Install it with `agy plugin install <clone>/plugins/virtuoso`. All 20 skills and all 10
  agents load.
- **Antigravity hooks.** A root `hooks.json` runs the session-start check and the cost
  guards in Antigravity. The new `antigravity` host adapter reads the hook payloads and
  the transcripts Antigravity writes, including subagent runs. It was built from records
  captured with agy 1.5.11. The session-start check takes the workspace from the hook
  (`virtuoso_preflight.py --hook-input antigravity`).
  - Two things Antigravity cannot do are declared and skipped. It cannot hold a prompt,
    because a hook cannot tell a headless run from an interactive one. It cannot show a
    turn-end notice.
  - Antigravity caps each read at about 46 KB. On the default policy the big-read guard
    never fires there.
- **Agents declare `model: inherit`.** A vendor tier name made a host that does not know
  it skip the agent. Each agent's tier now comes only from the Agents column of
  `references/model-tiers.md`, and plan rows still show the tier's alias.
- **Every skill fits a 24 KB loader.** Antigravity reads only the first 24,000 bytes of a
  SKILL.md body. Ten long skills were condensed, and their detailed procedures, templates
  and tables moved into each skill's own `references/`. Every move left a handoff line at
  the point of use naming the file to read. Rules, gates, steps and section IDs are
  unchanged, and promoted rule text is byte-for-byte the same. `validate.py` now fails a
  body over the limit, and a test checks that every skill reference is linked from its
  skill.

### Effort in hours, beside the size word

A register can now size work two ways at once: the size word it has always used (XS to
XL, often an *LOE* column) and an hours estimate. When hours are present, every effort
figure uses them. The size word stays readable throughout, so older rows still count.

- **A second effort field.** `workRegister.fieldMappings.effort` keeps the size word.
  The new `effort_hours` names an hours column: a number, or a select whose labels are
  numbers (`0.5` … `40`). A column named *Hours* is recognized without mapping.
  `create-item` and the mutation handshake accept both, so a new row can be sized in
  hours when it is created.
- **Choose the basis.** `policy.roadmap.effortBasis` is `auto` (the default: hours when
  the register serves an hours field), `hours` or `size`. On hours, an item with only a
  size word counts its scale value as hours. That figure is then marked *inferred*
  rather than *measured*, and an item with neither is named as *not computable*.
- **`kpis` in hours.** `total-effort`, `completed-effort` and `percent-complete-by-effort`
  report their unit, kind, and how many items each source sized. A new `effort-basis`
  figure says which effort governs. Setting `policy.roadmap.maxItemHours` (for example
  40) adds `items-over-max-hours`, naming the open items to split before sizing.
- **Pace in hours.** On the hours basis, remaining, blocked, required and trailing
  rates are in hours a week, and the report names its `effortUnit`. Trailing hours come
  from the ledger's new *Hours* column first, then the register's hours, then a size
  word through the scale. Finished items that left the register therefore still count.
  When every completion in the window has an *Actual* duration, `actualHours` a week is
  shown alongside for comparison. The verdict compares estimated hours with estimated
  hours.
- **The ledger keeps hours.** `record-completion` writes the item's hours estimate to an
  optional *Hours* column (`effortHours`), beside Effort. *Estimate* and *Actual* remain
  the dispatch's own timing durations.
- **The skills show both.** `/roadmap-review` covers item cards (`M — 6 h`), register
  writes, the phase brief's buffer total, the pace basis, and items to split.
  `/roadmap-status`, `/next-dispatch`, `/write-plan`, `/dispatch-closeout` and
  `/virtuoso-init` name the unit and carry hours where the register has them. `combine`
  adds an epic's hours when every member has them.

A register with no hours field reads exactly as before, in points.

## v1.17.2 (2026-11-17) — every 3rd-party audit begins with its questions

A 3rd-party audit now starts by agreeing what it must answer. Nothing is packaged, scoped
or sent to an auditor until the questions are approved.

- **Step 0: Audit Questions Q&A.** The planner asks one question at a time: what decision
  the audit informs, why the audit is happening now, and what a yes or a no would change.
  It then drafts a one-sentence **primary question** and revises it until you confirm it.
  The old fixed question ("is this the right plan, in the right order, for the right
  reasons?") is now an option to offer, not the default.
- **Child questions, offered for approval.** Each one comes with why it bears on the
  primary question and what evidence would answer it, and the planner says whether
  together they cover the primary question. You approve, edit, drop or add questions. Step 1
  waits for your explicit approval of the full set.
- **A new deliverable, D0.** The approved set is saved as `AuditQuestions.N.YYYY-MM-DD.md`
  and bundled into `00_orientation_manifest.zip`. A question changed later is recorded as
  a dated amendment, with your approval.
- **The questions carry through.** The auditor prompt now uses your primary and child
  questions and requires an answer to each, with evidence. The orientation document lists
  them, the findings summary is organised by question, and any question the report leaves
  unanswered is raised with the auditor. The remediation plan and final decisions state
  the answers. The pipeline is now 7 steps and 6 deliverables.

## v1.17.1 (2026-11-12) — the progress band follows the dispatch or epic in hand

This release replaces v1.17.0's buffer bar. The band no longer shows how far through the
roadmap's build queue a project is; it shows how far the dispatch or epic this session is
running has come, milestone by milestone and step by step. Nothing to register: it works in
every project.

- **Two lines about the work in hand.**
  `██████████░░░░░░░░░░ Step 2/4      ( 50% complete; milestone ETA 12:22Z) Wire the CLI`
  over `░░░░░░░░░░░░░░░░░░░░ Milestone 0/2 (  0% complete; dispatch ETA —)       Core`.
  Line one's bar covers the current milestone's steps; line two's covers the run's
  milestones, which are the plan's phases (one where the plan has none). The status line
  reads `Step X/Y · Milestone X/Y`.
- **One row each, never wrapped.** Every line (both live lines, the stale lines and the end
  line) fits the terminal in this order: (1) the name is cut with `…`, down to nothing;
  (2) both bars shrink alike to 10 cells; (3) the labels are shortened (`complete`, then
  `milestone`/`dispatch`/`epic`, and on an end line `took`, `finished`, `stopped`,
  `Milestone`→`M`, `Step`→`S`), and the bars regrow into the room that frees. Values (the
  counts, percents, times, dates, durations and reasons) are never cut. A resize re-fits.
- **ETAs measured, never guessed.** Now plus the remaining items times the median time of
  the finished ones at that level; `ETA —` until two are finished. An ETA reads `12:29Z` on
  the same UTC day and `11-20 18:05Z` on a later one. A run is stale once it has had no feed
  for 30 minutes or twice its median finished step, whichever is longer (30 minutes until
  two steps are finished): both lines dim and show `no update since hh:mmZ`.
- **An end you can see.** `✓ COMPLETE (Milestone 2/2; finished 2026-11-13 12:31Z; took
  3h12m)`, only when the virtuoso skill's completion check passed; `■ STOPPED (Step 2/9 of
  Milestone 1/6; stopped 2026-11-13 12:40Z; halted)` for any other end. End lines carry the
  date because they persist across days. A cancelled step or milestone drops out of X/Y,
  so the percent measures the work that remains. The end line stays until the
  session's next run starts or `progress --clear` clears this session's band. A wait on a
  decision is not an end: the band stays live.
- **Each session sees only its own run, in its own colours.** One file per run in your own
  state folder (`~/.virtuoso/progress/`), never in a project; the plugin's hook points each
  session at the run it feeds. Each run takes a colour pair from a fixed palette by its id
  (`--colors` overrides it). An epic's later sessions reopen the same run and keep its pace.
- **Only the virtuoso skill feeds the band**, through `progress --run <ID>` with
  `--from-spec`, `--plan` or `--from-charter`, then `--step`, `--milestone`, `--complete
  --evidence` or `--stop <reason>`. Reopening with a changed plan updates the milestones.
  Writes go to a temporary file then a rename, under a lock, and never touch the registry.
  `next-dispatch`, `epic`, `dispatch-closeout` and the other v1.17.0 writers no longer touch
  it, and `roadmap-status` no longer reports band figures.
- **Milestones in every dispatch and epic.** A specification carries a `##### Milestones`
  table grouping its task rows, an epic charter a `## Milestones` table of outcome
  checkpoints. The readiness rubric is v1.3, with U11, *Milestones*, a closable gap like U10;
  the virtuoso skill derives milestones at kickoff where a ready specification has none.
  `progress --check-milestones` checks either table.
- **Removed.** The `progress` registry role, `progress --register`, the offers in
  `virtuoso-init` and `roadmap-review` (0.3b), the `progressFile` plugin option, and the
  v1.17.0 modes `--flag`, `--set`, `--drop`, `--prune-done`, `--drift`, `--deadline` and
  `--now`. A registry that still names the `progress` role stays valid: preflight reports it
  as a warning and never rewrites it. The old `Progress.json` is no longer read; delete it,
  and its role entry, when convenient.
- **Fixed.** On Windows a progress write could fail when another process was reading the
  run file at the same moment; the write now waits for the reader.

## v1.17.0 (2026-11-12) — the progress band: how far through the build queue, above the prompt

- **A progress band above the prompt.** Two lines in Claude Code show the queue as a bar
  (`Build queue ██████░░░░ 6/19 (32%)`), the days to a deadline, what is running now, what
  is next and when the file was last updated, with a short `Build 6/19` entry in the status
  line. The plugin ships the module and loads it in every session; it re-reads its file
  every 30 seconds and at the end of every turn, and draws nothing in a project that has not
  registered one. An optional `progressFile` setting overrides the registered path.
- **Opt-in `progress` role.** One JSON file (title, deadline, items with a state each),
  registered like any other role. `virtuoso_registry progress --register` previews the role
  and, with `--apply`, writes it through the same backed-up, validated, rolled-back write a
  repair uses and seeds an empty file. `virtuoso-init` and `roadmap-review` offer it once.
- **Skills flag deliverables and mark them done.** One command, never a hand edit, stamps
  the time from the clock and takes a lock so parallel sessions never lose each other's
  change: `progress --flag`, `--set`, `--drop`, `--prune-done`, `--deadline`, `--title` and
  `--now`. `roadmap-review` flags the dispatch buffer and starts each phase's bar fresh;
  `next-dispatch` and `virtuoso` mark an item active, `dispatch-closeout` marks it done,
  `mid-dispatch-decision` blocks and releases it, `epic` flags its items, and
  `adversarial-review`, `3rd-party-audit` and `governance-sweep` flag their own
  deliverables. The ad hoc path (`storyboard`, `write-plan`) does not write it: a held plan
  shows when it executes or is absorbed.
- **The band cannot lose a completion.** `--prune-done` refuses, naming the item, when a
  done item the work register holds has no terminal-ledger record. `progress --drift` is
  read-only and lists items the register closed that the band has not marked, the reverse,
  and band ids the register does not hold; `roadmap-status` reports it with the band's
  figures.

## v1.16.3 (2026-11-07) — catfish: a recurring challenger on a plan's owner

- **`catfish`: a curious, well-informed challenger on a plan's owner.** The new skill first
  asks who the owner is, who receives its reports, when the deadline falls, how often to
  check in, and what shape the questions should take. Then, every interval, it reviews the
  plan and its evidence, puts probing questions on the owner's waits and sequencing, tests
  the logic behind the model and effort level for each agent's work on whichever host it
  runs, follows up until the owner has decided each one, and reports the decisions. Future
  work with no model or effort level chosen gets them settled in that conversation. It
  stays read-only, takes no assignments, asks and never decides, and ends itself at the
  deadline.

## v1.16.2 (2026-10-29) — guards never block an unattended session

- **Guards never block an unattended session.** The cold-return, retry and big-read guards
  let every step through in a session running with permissions bypassed, or bound to a
  dispatch whose time log is open, and log an `unattended` receipt instead. A message from
  another session (`<cross-session-message>`), a side-sessions event or a CI-monitor event
  is no longer held as if it were typed.

## v1.16.1 (2026-10-24) — the turn-close guard, the footprint audit, and where a dispatch's time goes

- **A cold return waits for the turn to close.** The cold-return guard holds a typed prompt
  only when the transcript shows the previous turn closed (on Claude Code an `end_turn`
  reply or the Stop hook's summary, on Codex `task_complete`), and measures idle time from
  that close, so a prompt typed during a long reply that runs no command is no longer held.
  (VIR-055)
- **The disk footprint, audited and cleaned safely.** `virtuoso_registry footprint` lists
  the worktrees, clones, `temp` role scratch and pytest basetemps runs leave behind, one
  level deep in three named places, each sized and classed `in-flight`, `evidence`,
  `unique`, `redundant` or `regenerable`, with the free space. It writes nothing.
  `--remove PATH --apply` removes only a redundant or regenerable one, links first and
  never followed, and a worktree through `git worktree remove`; `--extract PATH --apply`
  saves a tree's unique commits as patches first. `governance-sweep` runs it as check 22,
  and `dispatch-closeout` records a run's own slice in the close-out's *Footprint* line.
  (VIR-054)
- **Where a dispatch's time goes.** `scripts/validate_pricing.py <close-outs dir>` reads every
  closed time log and prints, per dispatch, its rows' minutes, the measured actual, the
  unclocked gap inside its clocked span, minutes counted twice by overlapping rows, waits by
  reason, added rows' minutes, the share of sub-minute and burst-stamped rows, and the median
  of actual ÷ estimate; then it names the dominant cause of the calculable rows' shortfall in
  one `verdict:` line and the one proposed fix. Read-only; `--write` saves the report as
  `Validation.pricing.<date>.md`. (VIR-057)

## v1.16.0 (2026-10-23) — cost guards, `next-dispatch`, and one-paste kickoffs

**Upgrading from 1.15.0.** Follow [`docs/MIGRATION-1.16.md`](docs/MIGRATION-1.16.md): rename
`dispatch-kickoff` to `next-dispatch` in your workspace layout, then start a new session
(`/dispatch-kickoff` and the old layout name keep working for this release, with a warning
naming the fix). Cost guards are on by default; `policy-set guards.enabled --value-json false`
turns them off. New workspaces get a `changeLedger` role and existing ones are offered it;
`guardLog` is opt-in.

- **Cost guards and change measurement.** In a project with a Virtuoso registry, hooks hold
  a costly step once and let the identical step through: a cold return (with a
  `/compact keep …` line mid-dispatch, a handoff note outside one), a third identical failing
  command, a whole-file read over 64 KB in the main conversation. `cost` prices a dispatch
  in tokens and dollars at API prices, orchestration apart from each row, from a dated price
  catalogue; every figure carries its kind (`measured`, `inferred`, `estimated`) and `--why`.
  A change ledger dates every change; `results` gives a before/after verdict with its sample,
  range, trade-offs and confounders. Closed time logs are backfilled with their cost from the
  transcripts the host keeps. What was tried and failed is carried into the issue document,
  epic state and git hand-off. On Claude Code a turn can end with a one-line nudge to
  compact (once per context epoch) and, once a week, the guards' tally; `guards --context`
  reads the current context and a model switch's reload cost. **Upgrading from 1.15.0:** guards are on by default
  (`policy-set guards.enabled --value-json false` turns them off); new workspaces get a
  `changeLedger` role, existing ones are offered it; `guardLog` is opt-in. See the README's
  *Cost guards* and *Did it work?*. (VIR-051)

- **The held-plan template names one kickoff block.** A new held entry's `## Plan` note
  lists the kickoff as one block carrying its repository-reconciliation recipe, as
  `/write-plan` and `/next-dispatch` now print it. (VIR-053)

- **`timing --split` warns on a kindless repeat part.** A part added by a split that is a
  repeat task with no kind gets the same `note:` line (or `--json` warning) that `--open`
  and `--add` give, so no kindless repeat row reaches a log unannounced. (VIR-052)

- **The kickoff and its reconciliation recipe are one block.** `/next-dispatch` prints the
  kickoff, a `REPOSITORY RECONCILIATION — run this FIRST` label naming the shell, the
  filled recipe indented, and the halt line in one fence, so one paste gives the executing
  session everything it needs. A plan `/write-plan` holds carries the same one block.
  (VIR-049)

- **Dispatch sessions show Remote Control's state and prompt for it.** At dispatch start
  the virtuoso skill says whether the session's Remote Control is on, so you can follow and
  answer the dispatch from another device. When it is off, it prints the one step that
  turns it on; it switches it itself only when you asked for that in the session or the
  kickoff, and it never turns it off. A host with no switch gets one line saying so. The
  kickoff's `Session:` line names the state (`· Remote Control: on`, `off — <step>`, or
  `not offered by this host`), and each epic session does the same. (VIR-046)

- **A dispatch's session is named for the work when it starts.** Before implementation
  begins, the virtuoso skill titles the session `[DISPATCH-ID] — [short dispatch name]`
  by the first means the host offers: a session-title tool it calls itself, else a title
  command it prints for you to run, else the title as its first visible line. The
  `/next-dispatch` kickoff carries a `Session:` line that fixes the title in advance, and
  each epic session titles itself `[PACKET-ID]-S<n> — [phase name]`. (VIR-045)

- **`dispatch-kickoff` is now `next-dispatch`.** The skill that starts the next roadmap item
  is `/next-dispatch`, matching `virtuoso_registry next`. For this release
  `/dispatch-kickoff` prints that it is now `/next-dispatch` and runs it, and a workspace
  layout naming `dispatch-kickoff` (or `next-pointer`) keeps working with a preflight
  warning naming the fix. New projects write `next-dispatch`. `/dispatch-closeout` is
  unchanged. **Upgrading from 1.15.0:** follow
  [`docs/MIGRATION-1.16.md`](docs/MIGRATION-1.16.md). (VIR-050)

- **A workstream is one thing, whether stored by id or by name.** A structure whose workstream
  or deliverable is named like another one's id is refused, naming both, by `policy-set`,
  `structure --propose` and `--apply`, and the board; a name equal to its own id is fine.
  Under an approved structure the board reads a stored name as its id, so each workstream and
  deliverable shows one slicer value, labelled by name. (VIR-048)

- **A repeat task row with no kind is warned.** `timing --rows-from-spec`, `--open` and `--add`
  print one `note:` line per repeat-class row that carries no kind (a `warnings` list under
  `--json`), naming the kinds already in use, so the estimator can learn from every recurring
  task. Exit codes are unchanged. (VIR-044)

## v1.15.0 (2026-10-15) — dispatch vocabulary, workstreams and deliverables, any-tool registers

**Upgrading from 1.14.0.** Follow [`docs/MIGRATION-1.15.md`](docs/MIGRATION-1.15.md): rename
the skills your workspace layout names, then start a new session. Old names (`next-pointer`,
`pointer-closeout`, `lane`, `sprint_guards`, `timing --sprint`) keep working for this
release, each with a warning naming the fix.

- **The dispatch vocabulary.** `next-pointer` is now `dispatch-kickoff`, `pointer-closeout`
  is `dispatch-closeout`, and "sprint" is "dispatch" across skills, references, agents and
  templates; the printed block that starts a dispatch is its *kickoff*. `sprint_guards` is
  `dispatch_guards`, and `timing --sprint` is `timing --dispatch`. For this release a
  workspace layout that names the old skills keeps working, with a preflight warning naming
  the fix, and `sprint_guards` and `--sprint` keep working with one deprecation line. The
  slash commands do not: run `/dispatch-kickoff` and `/dispatch-closeout`, in a new session
  after upgrading. The registry roles `sprintQueue` and `sprintCatalog` keep their names.
  **Upgrading from 1.14.0:** follow [`docs/MIGRATION-1.15.md`](docs/MIGRATION-1.15.md).
  (VIR-004)
- Every skill, reference and template that lists the effort levels now names all five —
  `low / medium / high / xhigh / max` — matching the time log and the effort-levels skill.
  A contract test keeps a four-level list from coming back. (VIR-032)
- **Workstreams and deliverables.** `lane` is now `workstream`, and an item may also carry a
  `deliverable`; `policy.roadmap.workstreams` lists each workstream with its deliverables.
  For this release the old names keep working: a `Lane` column reads as `workstream` and is
  never renamed in your file, a `lane` mapping key maps across, `roadmap.lanes` is read with
  a warning, and `combine --lane` works with one deprecation line. See
  [`docs/MIGRATION-1.15.md`](docs/MIGRATION-1.15.md). (VIR-041)
- **The review proposes a structure, and you approve it.** `structure --propose` groups the
  active items into workstreams and deliverables and names the items it cannot place. It is
  read-only. `structure --apply` writes the approved structure to policy, then to the register:
  directly for a local register, or as a planned change for an external one. Roadmap review
  step C.2 proposes first and asks before writing anything. (VIR-042) The proposal also reports
  whether the register has columns to hold the structure (`registerColumns`), and the
  registry contract gives the steps to add and map them. (VIR-047)
- **The board shows the structure.** Once a structure is approved, the Roadmap tab opens
  grouped by workstream, then deliverable, with "Unassigned" last; grouping by pipeline state
  is still a click away. The Dashboard gains a Deliverable slicer, and blank values read
  "Unassigned" there and in the Completed tab. A project with no approved structure sees the
  same board as before. (VIR-043)
- **Any tool can hold the work register.** `/virtuoso-init` asks where the register lives
  before anything else, and preflight's `--mode create --register` takes a
  `--register-mappings` file for an external one. Every tool reads through one plain-rows
  contract, with worked conversions in the registry contract. The new `move-register` moves
  a register between tools in guided steps (a preview, `--plan`, `--confirm` per item,
  `--finish`), and `--abandon` backs out of a move. (VIR-037, VIR-038, VIR-039, VIR-040)
- **The terminal ledger is append-only to the byte.** Adding a record inserts one line and
  changes nothing else. Before, it rewrote the whole file: a UTF-8 byte-order mark was dropped,
  and every line was re-ended in the file's most common style, so a ledger with mixed line
  endings had older records rewritten. The records' content was never lost. (F-016)
- A development checkout's preflight no longer records itself as your installed plugin.
  Before, running a dev tree's preflight without `VIRTUOSO_HOME` re-pointed the launcher at
  unreleased code. (VIR-035, F-007)
- `validate_classes.py` reports whether the time log's task classes predict actual time,
  against fixed gates. Its first verdict was **no-go**, so class-aware forecasts were
  withdrawn. It runs any time as a report. (VIR-022)
- The release preflight gives the test suite 30 minutes, up from 10, which the suite had
  outgrown. (VIR-034, F-006)

## v1.14.0 (2026-10-10) — the board replaces the cockpit, and every step is sized and tracked

**Upgrading from 1.13.0.** Nothing is required. `Virtuoso/reports/planning-cockpit.html` is
no longer written; delete it when you like. `generate_cockpit` still works for this release
and runs `generate_board`. Specs, task rows and time logs written with four effort levels
stay valid; `xhigh` is now a fifth. Time logs written by 1.13.0 read unchanged.

- The planning cockpit is retired. The board shows its drift findings, recommendation and
  full provenance; `generate_cockpit` runs `generate_board` for one more release, then
  goes. An existing `Virtuoso/reports/planning-cockpit.html` is left alone: delete it when
  you like. (VIR-029)
- An epic's completion record is scope-checked before it merges: the launch template's
  *Completion only* lines diff the run branch against the default branch first, and the
  record commit names the same paths its `git add` staged. The record merge's own check
  is run and reported by `/pointer-closeout`, since the run cannot record a check of its
  last merge. Packets already scaffolded keep their text. (VIR-031)
- Every step says what model and effort it runs at. The effort scale gains `xhigh`
  (`low`, `medium`, `high`, `xhigh`, `max`); four-level specs and logs stay valid. Every
  agent declares `effort` beside its unchanged `model`, by tier, and
  `references/model-tiers.md` is the one table that maps an alias to a model. Plan rows
  print `[tier] {effort} ‹model›` on every row. `timing --summary` adds *Model* and *Effort*
  columns and, with `--json`, `byModelEffort`; `kpis` adds `row-error-by-model-effort`.
  (VIR-005)
- The time log is the run's plan. Setup is row 1 everywhere (zeus no longer says Task 0).
  Added rows carry their origin (`--add --origin review|audit` shows `RN` / `AN`); a row
  the run will not do is parked (`--park N --reason`, `◇`) and becomes a finding at the
  close-out; `--end N --evidence` records what proves a row. The status header counts per
  marker — `[6/10 ✓ · 1 ■ · 1 ✗ · 2 □ · 0 ◇]` — so blocked rows no longer count as done;
  `--status --compact` keeps long plans short; `timing --check` (exit 0, 1 findings, 2
  usage) runs after a compaction and before the close-out. Logs written earlier read
  unchanged. Rolling back to an earlier version reads a `park` event as unknown and skips
  it, so a parked row shows as not started. (VIR-006)
- The POSIX launcher no longer picks the Windows Store `python3` while another Python is
  installed. The Store alias can pass the launcher's run-check and still fail the real call
  (`Permission denied`), so any Python outside `WindowsApps` is tried first, and the alias
  only when nothing else runs. (F-005)

## v1.13.0 (2026-10-10) — a roadmap board, priced task lists, and close-outs that record themselves

The first release since 1.12.0. It carries the work noted earlier as 1.13.0 and 1.13.1,
which were never published.

**Upgrading from 1.12.0.** Specifications, effort levels and T-shirt sizes are unchanged,
and a dispatch with no time log closes out as before. Five things may need a moment:

- Session start may report `warning` instead of `ready` until `.gitignore` carries the
  lines the warning lists (*Git keeps what it should*, below).
- Run `governance-sweep` once: check 21 proposes a status record for every lesson whose
  prose says it closed (VIR-012).
- Add the *Effort* header and separator cell to an existing ledger's table to record
  effort points; without it, points read as before (VIR-013).
- A project whose `fieldMappings` declares only the columns it renames must now declare
  every column it writes; a board change to an unmapped field is refused at planning
  (VIR-010).
- Governance dates are the UTC calendar date, so a session near midnight may record the
  next day (VIR-009).

The planning cockpit is still written, with a banner pointing to the new board, and
retires in a later release.

### The board, the ceremonies, and the tooling behind them

- **Every project gets an interactive roadmap board.** One self-contained page,
  `roadmap-board.html` in the project root, registered as the `board` role: a Dashboard
  (KPI tiles with provenance, inline-SVG charts, slicers built from the data that
  cross-filter and live in the URL), a Roadmap tab laid out like a monday.com board (live
  work grouped In Flight → Conveyor → Blocked / Gated, every register column under its own
  header, a comment box and a copy button on every row — Shift-copy adds the spec and
  branch) and a Completed tab joining the register with the terminal ledger (mismatches
  marked *unreconciled*, corrections shown, Est. → Actual as durations). `/roadmap-review`
  D.7 runs `generate_board --create`: it registers the `board` and `boardComments` roles,
  creates the page and adds it to `.gitignore` once; `record-completion`,
  `/pointer-closeout`, `/next-pointer` (when the head changes) and `generate_cockpit`
  regenerate it. Row comments live in the browser and in `roadmap-board.comments.json`
  (sorted keys, one entry per item — commit it), which the generator embeds and B.3 reads
  through `board_comments`. Preflight prints a `board:` line (`current`, `stale`,
  `missing`, `not registered`) from file times alone — advice, never a block. The planning
  cockpit is still written, with a banner pointing to the board, and retires in a later
  release. Registers read `Impl Status`, `Written` and `Repo Spec` without
  `fieldMappings`, keep each column's own header, and read a Seq of `1,000` as 1000.
  (ROADMAP-BOARD)
- **The time log records what it can never backfill.** Rows carry `class`, `model`, `host`,
  `specRevision` and `group`; frontier rows a `timebox` priced as `timeboxed`; every wait a
  reason; an end the host's `tokens`; and `--split N` splits a row. Logs written before
  read unchanged, with the new fields `not recorded`. (VIR-020)
- **Every specification carries a priced task list.** `references/task-rows.md` defines
  the `##### Task list` table and its total line, chain and sum labelled apart, timeboxes
  kept out of both. `timing --rows-from-spec <spec> --item <ID>` prices it or exits 1
  naming what is missing; `timing --open --from-spec` opens the log from it, keeping its
  numbers and its written price (`writtenPredicted`, `writtenBasis`). The readiness rubric
  is v1.2: U10, *Task list*, a closable gap that never blocks a dispatch, and
  `dispatch-buffer-ready` still judges U9 alone. (VIR-021)
- **The board-change handshake records what really happened.** One plan per connector
  call, read back before every confirm. `mutation-confirm --partial --written <fields>`
  keeps the record outstanding until a plan for the rest supersedes it;
  `mutation-abandon --reason` closes a plan that will not be executed, and a resolved
  record says `succeeded` or `abandoned` (older records read as `succeeded`). Confirm needs
  only `--recovery-id`; `mutation-plan --fields-file` takes UTF-8 JSON from a file. A field
  the declared `fieldMappings` has no column for is refused at planning — a project that
  declares only the columns it renames must now declare every column it writes. `--json` output
  is ASCII-escaped, so Windows consoles never mangle it, and under Windows PowerShell 5.x
  the launcher quotes each argument itself, so JSON, paths with spaces and empty
  arguments reach Python intact. (VIR-010)
- **A second roadmap review on one date never overwrites the first.**
  `virtuoso_registry review --date <YYYY-MM-DD>` names the prefix a review writes under
  (`DATE`, then `DATE-2`…), an interrupted review to resume, and the previous review —
  latest by date, then run; a stray file is listed and skipped. Every governance date is
  now the UTC calendar date (`## Dates` in the registry contract). **Upgrading:** a
  session near midnight may now record the next calendar day. (VIR-009)
- **The reconciliation recipe prints ready to run.** `/next-pointer` (and `/write-plan`,
  which fills the same recipe) prints it in the host's shell, PowerShell on Windows and
  `sh` elsewhere. Every STOP is a check that halts the script, every expectation is
  asserted, and a fetch runs only behind a switch that is off by default.
- **`next` never names in-flight work as next.** It returns the first eligible item that is
  not in flight, lists the in-flight items apart (an `in flight:` line each), and names
  every prerequisite an active item cites that the register does not hold (a `missing
  prerequisite:` line each). `--json` carries `inFlight` and `missingPrerequisites` beside
  `item`. Eligibility is unchanged: a missing prerequisite still blocks until the terminal
  ledger says otherwise. (VIR-011)
- **A lesson status written as a list item counts.** `- **Status:** Promoted -> SR-12`
  (or `*`, `+`) reads exactly as the plain field line, for every lesson field, and
  `lessons --hygiene` gains **record**: a live lesson whose prose says it was promoted,
  retired or superseded with no status record saying so, with the `--record-status`
  command that records it. **Upgrading:** run `governance-sweep` once; check 21 proposes a
  status record for every lesson whose prose says it closed. (VIR-012)
- **The terminal ledger records effort points.** An optional `effort` field (markdown
  header *Effort*; CSV/JSONL `effort`, or the column `fieldMappings.effort` names) holds
  the item's size word as the register held it at close-out. `record-completion` writes
  it and reports `effortRecorded`; pace reads trailing points from the ledger first and the
  register second, so a board that archives finished cards can still compute points pace.
  New ledgers seed the column. **Upgrading:** add the *Effort* header and separator cell to
  an existing ledger's table (record rows stay as they are); without it, points read as
  before. (VIR-013)
- **Numbered Lessons headings pass, and two ceremony rules say what they meant.** The
  lessons gate and the outcome reader accept `## 7. Lessons` and `##### 4. Lessons applied`
  (a close-out's `## 7. Lessons applied` is still not its Lessons section). The staging
  catch-all (virtuoso, Worktree Governance Staging, Rule 1) now names agent files, their
  overlays and project agent briefs. roadmap-review B.3 defines forward, sideways and
  backward, and scores delivered work only; added scope is listed, not scored. (VIR-014)
- **A connector's raw page imports as the snapshot in one step.**
  `snapshot --import <page> --columns <columns>` reads an items page keyed by column id
  (`items[].column_values`, one page or a list of them) with the board's column list, so
  nobody hand-builds rows. It refuses a partial read (`has_more` on the last page), a page
  from another board, and a raw page without `--columns`, and reports column drift on every
  import: one `[DRIFT]` line per declared column the board lacks or board column nothing
  maps. A *Depends On* placeholder (`None`, `-`, `—`, `n/a`) means no prerequisite. The
  skills refresh before `create-item`, at roadmap review and at close-out. (VIR-003)
- **The POSIX launcher runs a Python that actually runs.** It tries `python3`, then
  `python`, by running each (`-c 'import sys'`), so a `python3` that resolves but cannot
  run — the Windows Store alias under Git Bash — is skipped and `python` is used. When
  neither runs it exits 1: `virtuoso: no Python that runs: tried python3, python.` (F-003;
  VIR-026)
- **An external register's close-out appends its ledger record with one command.**
  `record-completion --ledger-only` appends the terminal record — next `TR-NNN`, date,
  result, evidence, estimate, actual and the register snapshot's Effort — and reads it
  back, without writing the register; the mutation handshake closes the item as before.
  It previews without `--apply`, a second run is a no-op, a local register refuses it, and
  it opens a recovery record only when the record does not read back. Without the flag, the
  refusal for an external register names it. `/pointer-closeout` Step 3 runs it where it
  used to append the row by hand. (VIR-027)
- **An epic's completion record reaches the default branch.** The launch template's
  completion protocol commits done.md, charter.md, state.md and journal.md as one
  docs-only commit after the code merge, and, when the run merged its own code, merges it
  with `--no-ff` and checks that the merge touches only the packet directory (GIT WORK →
  *Completion only*). `/pointer-closeout` Step 1 checks that done.md is on the default
  branch with `sprint_guards artifacts-exist` before it crosses. (VIR-028)
- **A superseded recovery record says so.** A record a later plan replaced — a partial
  write finished by a follow-up plan, or a failed creation replaced by its retry — resolves
  with outcome `superseded` (beside `succeeded` and `abandoned`), its reason naming the
  replacing plan. Records written earlier that carry `supersededBy` read as `superseded`;
  none is rewritten. The README's `virtuoso_registry.py` row lists `mutation-abandon`.
  (VIR-030)
- **`delayed-start` blocks only the deferred task.** It starts a wait that leaves the
  session free — the host's scheduler, a scheduled wake-up or a background timer,
  whichever the host offers — carries on with other work, shows the task blocked until its
  time on the task plan, and pauses everything only when asked. (VIR-015)

### Every task row predicts its time, and learns from what it took

- **A time log per dispatch.** When the virtuoso skill first lists a dispatch's tasks, it
  opens `Timing.<sprint-id>.jsonl` in the `closeOuts` role with
  `virtuoso_registry timing --open`. Each row's start, waits on the owner, and end are
  stamped by the machine clock. No flag accepts a typed time. A row's working time is
  end − start − waits. Waiting on the owner never counts, and a row the clock could not
  measure says `not measured`.
- **Each row is priced when it is listed.** A row is priced from the measured rows of
  past dispatches: its kind's median over at least 3 runs (`@merge-slot`, `@fix-round`),
  else its tier and effort's, else its own estimate, labelled `estimated`.
  `timing --kinds` lists the kind names in use. A step added mid-run takes the next
  number and shows as `+N`.
- **The header replaces the status bar.** `timing --status` prints
  `[D/N rows done = P%] Remaining M (sequential rows …; row p parallel, excluded) →
  est. finish HH:MM local (±HH:MM) · HH:MM UTC. Now: …`, so the lead never sums
  minutes.
- **The close-out, the ledger and `kpis` read the log.** `timing --summary` gives the
  close-out's `## Time` table and its `runtime:`. With `--json` it gives the ledger's
  Estimate (the first listing's total) and Actual (the measured total), which gives
  `effort-calibration` its first real inputs. A row over 3× its prediction is flagged as
  a possible unseen wait until the owner confirms it (`--confirm N`). `kpis` adds
  `row-error`, `total-error` and `added-share`.

### Git keeps what it should

- **Recovery records are no longer mistaken for faults.** `sprint_guards created-files`
  marks an untracked file under `Virtuoso/.recovery/` as `commit: a recovery record, never
  remove or ignore`. `pointer-closeout` explains why: a confirmed write marks its record
  resolved and keeps it, and that trail is what stops an external write from repeating.
  Only `virtuoso_registry recovery` says whether anything is outstanding.
- **New workspaces ignore machine-local state.** `--mode create` adds
  `/Virtuoso/.backups/`, the sweep quarantine (`/Virtuoso/.quarantine/` by default) and
  the `temp` role (`/Project Documentation/3 temp/` by default) to `.gitignore`. It adds
  only the lines that are missing. `adopt` still writes no `.gitignore`.
- **Preflight checks what git ignores.** `check`, `adopt` and `create` ask git, read-only,
  how it treats those paths. `local-state-not-ignored` lists the missing ignore lines;
  `recovery-records-ignored` flags a `.recovery` folder that is ignored and must be
  committed. Nothing is reported outside a git repository.
- **Documented.** `registry-contract.md` has a new *What git versions* table.

## v1.12.0 (2026-09-28) — one skill executes, and an epic combines what the roadmap holds

**Upgrading from 1.11.0.** One change, and only if your project registered the
`holdingBay` role: add `virtuoso` to its `allowedWriters`. Until you do, the virtuoso
skill's `in-flight` record is refused, and the skill stops and names this fix. An entry
already recorded `in-flight` by `write-plan` under 1.11.0 still checks clean, so its
close-out runs as before. No schema version, policy default, or rubric changed.
`/epic` can now charter a set of roadmap items as one run, with no `Path` marker and no
holding bay. A roadmap written before 1.11 has no `Path` fields, and the next
`/roadmap-review` adds them. Every command now writes UTF-8.

### Scope, plan, execute: one skill each

The ad hoc path is three steps, and only the last one executes.

- **`/storyboard` scopes, and nothing else.** It holds a question-and-answer scoping
  conversation that ends in an approved **draft stub** (formerly the *skeleton*). It never
  writes a specification, never edits code, and never starts the work, however small.
  Run on its own in another chat, it still ends at the draft stub. The step that ends it
  now hands the draft stub to `/write-plan`, and its red flags name the "it's small, I'll
  just do it" trap.
- **`/write-plan` plans, and nothing else.** It writes the full specification and now
  works out each item's **exact slot in roadmap order**: after which item, before which,
  and why. The review applies that slot in its C.3 and C.4. `roadmap-review` stays the
  only roadmap writer. Step 8 is now a hand-off: to the virtuoso skill in this session,
  to the virtuoso skill in another session through a kickoff prompt, to the review, or a
  withdrawal. It no longer records `in-flight`, runs the reconciliation recipe, or
  loads the executor mid-step.
- **The virtuoso skill is the only skill that executes.** Before the first edit on a
  written plan, it runs a **conflict check**: upstream prerequisites, in-flight work on
  the same edit sites, roadmap order, downstream specifications this run will make
  stale, and drift since the plan was written. For a held plan it runs the
  **held-plan intake**: it reads the entry's state, records `in-flight` itself, runs the
  recipe, and returns a stopped run to `planned`.
- **The holding bay enforces it.** Only `virtuoso` may record `in-flight`, and it may
  record `planned` only out of `in-flight`. `holding --record` refuses `write-plan`
  starting a run. The message that names the role to register is now built from the
  role's defaults, so it cannot fall behind them.

### Epics combine items already on the roadmap

1.11 let `/epic` charter only an item a review had marked `Path: epic`. That closed the
route a real run had taken. The run combined several items that were already specified
and placed, and ran them together unattended: serialized where they edited the same file,
under one Definition of Done. None of those items was epic-scale on its own, so no review
would ever mark one of them. The combination was not a new idea, so it did not need a
storyboard either. 1.11 had nowhere to put that combining judgement.

- **`/epic <ITEM-ID> <ITEM-ID> …`**, or **`/epic --lane <lane> <from>-<to>`**, charters a
  combination (the epic skill's new Step 1b). A single item marked `Path: epic` is still
  Step 1a, unchanged.
- **`virtuoso_registry combine`** does the mechanical half of the decision, read-only. It
  checks that each item is in the register, not terminal, blocked or in flight, has a
  written specification, is not an epic on its own, and is not already in a charter. It
  checks that each prerequisite is done or in the set, and that the snapshot is fresh.
  It reads the files each specification's *Edit sites* and *Staging plan* name. It then
  returns the serial order, the lanes that can run side by side, every ordering edge with
  its reason ("shared files: src/checkout/gateway.py"), and the effort in points. An item
  whose files cannot be read runs serially with everything, because an unknown overlap
  is not a known absence. Exit 0 means combinable, and 1 means a blocking finding stands.
- The epic skill makes the judgement the command cannot. It re-runs each item's
  readiness, looks for overlap that does not share a file (one interface changed through
  two files), and checks that the items make one outcome. The charter lists the items
  under `items:`, in serial order. It carries each item's *Done when* rows and one row
  proving that they pass together. The packet is named `EPIC-<SLUG>`, and each session's
  sprint identifier is `[PACKET-ID]-S<n>`.
- **An item in a combined run is left to that run.** `next` reports `inEpicPacket` when
  an active charter names the head item, and `/next-pointer` stops there.
  `/roadmap-review` does not re-specify the item. `/pointer-closeout`'s new section
  *Combined epics* closes the run in one crossing: one report, then one terminal record
  and one register close per item, in serial order.
- **`/roadmap-review` adds `Path` to items already on the roadmap.** It marks an item
  that is epic-scale on its own `Path: epic`, which closes the gap 1.11 left in roadmaps
  that predate the field. Dispatch-sized items keep their path, and `/epic` combines them.

### A board's snapshot is built by the plugin, and never names a subitem as the head

A register kept on a board or tracker is read through a snapshot the host builds, and
hand-built snapshots went wrong in two ways. They aged past their window and were read
anyway. They also flattened a card's subitems, such as an owner decision, into the work
list, so `next` named a decision row as the head card.

- **`snapshot --import <rows>`** builds the snapshot. The host reads the register with its
  connector and writes the rows, keyed by the register's own column names. The import
  maps them through `fieldMappings` and `statusMappings`, exactly as a CSV row is read,
  and stamps the read time (`--taken-at`, the file's `takenAt`, or now). It writes only
  the snapshot role `policy.workRegister.snapshot` names, or `--out`.
- **A subitem is never a card.** A row whose parent column holds a value (`Parent`,
  `Parent Item`, `parent_id`, or `--parent-column`) is kept out of the list and reported.
  The snapshot reader skips an item carrying `parent`, whoever built the snapshot. Rows
  without an identifier are skipped, two rows under one identifier are refused, and a
  status outside the vocabulary is named.
- **A stale snapshot is refreshed before it is acted on.** `next` prints `[STALE]` with the
  refresh command. `/next-pointer` refreshes the snapshot before it names the head, and
  otherwise reports the external-register finding as a gap. `combine` refuses a stale
  snapshot.

### A lesson is linked to its item by more than an identifier in its heading

The close-out gate knew which item taught a lesson only from the identifier in the
lesson's heading, `(ITEM-ID, date)`. A heading that described the item in words, such
as "checkout follow-ups epic" in place of `EPIC-CHECKOUT-FOLLOW-UPS`, left the lesson
linked to nothing. The catalog is append-only, so the heading could never be corrected.

- **`lessons --record-link <ID> --item <ITEM-ID>`** appends a link record under the
  lesson's identifier. The record carries no status, so the lesson's status is
  unchanged. It previews first, refuses an actor the role does not allow, does nothing
  when the lesson is already linked, and reads the record back. An `**Item:**` field in
  a new entry links it too.
- **A heading that names the item in words still links, by name**, when every word of
  a word-built identifier appears in it, with or without the leading kind word (`EPIC`,
  `FU`). The gate passes with a `lesson-linked-by-name` warning that names the link
  record to append. An identifier with a digit in it is a code, and never matches by
  name.
- A close-out that names only lessons from other items now fails with a message naming
  where each was recorded. `--item` accepts several identifiers, so a combined epic's
  close-out counts a lesson from the packet or from any item it closes.
  `lessons --item <ITEM-ID>` lists an item's lessons and how each is linked.

### An epic's packet carries its git work, and a goal line follows the kickoff prompt

Row D6 of the execution-paths contract said an epic carries a repository-reconciliation
recipe, but the epic skill never filled one. The kickoff prompt said only to leave "a
committed or clearly-journaled checkpoint". So every session of a run worked out its own
branch, sync, and commit rules, and no session remembered what the last one decided.

- **The git work is filled at scaffold time** from `policy.git` and the detected
  repository, the way `/next-pointer` fills its recipe. It names the remote (or none),
  the default branch, the run's branch from `branchNameTemplate`, and the base commit,
  and it keeps only the steps the policy permits. It stays inside the five files: the
  recipe in launch.md's kickoff prompt, the branch and commit rules in the charter's
  Constraints, and the run's branch and base in state.md's Working set.
- **The recipe covers a multi-session run.** The first session reconciles and creates
  the branch. Every later session verifies the branch rather than creating it again,
  compares the tree with the last journal entry's new **Git** line, and reports a moved
  base. It halts on divergence instead of rebasing. Each checkpoint stages exact paths,
  and commits or pushes only as the policy allows. The walk-away preflight settles
  network operations for the whole run, because an unattended session cannot answer an
  approval prompt.
- **One paste carries both.** Step 5 prints the kickoff prompt with the git work and the
  epic's instructions together. It is still the same prompt for every session.
- **A goal line for `/goal`** follows at once, in its own block, and launch.md records
  it. It is one line: the charter's outcome, done only when every Definition-of-Done row
  passes fresh and `done.md` is written. It names the one other clean stop, every front
  blocked on a recorded BLOCKER(USER), so `/goal` does not keep a blocked run going.

### Every command writes UTF-8

On Windows, a piped or redirected stream uses the legacy code page. `lessons --open`,
`protected --json`, and any output holding an arrow or a non-Latin file name died with
`UnicodeEncodeError: 'charmap' …` unless `PYTHONIOENCODING=utf-8` was set. Every entry
point now sets UTF-8 on stdout and stderr itself: the preflight, the registry helper,
the sprint guards, the report builder, and the cockpit.

## v1.11.0 (2026-09-24) — three paths to execution, one destination

**Upgrading from 1.10.2.** The ad hoc path needs the opt-in `holdingBay` role:
`/storyboard` prints the entry to add, and you choose the directory. Two behaviours change.
`/epic` now starts only from a roadmap item marked `Path: epic`, and `/next-pointer` routes
such items to it. An outcome stated ad hoc goes to `/storyboard` first, and the next roadmap
review places it.

- **`/virtuoso:storyboard`** is the ad hoc way in, and its one job is alignment. It sizes
  the work out loud and investigates before it asks. It asks one bounded question at a
  time, through six lenses: outcome, placement, touchpoints, externalities, upstream,
  and downstream. It writes back what you said apart from what it assumed, with an impact
  map, and walks concrete *frames* of the finished work, including one where something
  goes wrong. It proposes approaches and a skeleton, and records an *Aligned* verdict
  only when every assumption is resolved and you approve. The result is held, never put
  on the roadmap.
- **`/virtuoso:write-plan`** continues from the storyboard, and always starts there. With
  no storyboard it runs `/storyboard`. With one, it re-anchors and checks for drift, and
  any question about intent goes back to the storyboard. It writes D.5.2 specifications
  against the shared rubric and the lessons check, then runs next-pointer's readiness
  audit, pre-flight, and repository reconciliation. After that it asks: execute now
  under the virtuoso skill, execute from another session, hold for review, or withdraw.
  It never writes the roadmap or the register.
- **The holding bay** (`holdingBay`, opt-in) keeps one file per piece of ad hoc work.
  Each file has a trail of states that only the owning ceremony may move, through
  `virtuoso_registry holding --record`: `storyboarded`, `planned`, `in-flight`,
  `executed`, `absorbed`, and `withdrawn`. `holding --open` lists what the next review
  must reconcile, and `holding --check` validates an entry. Provisional item identifiers
  are `HB-<n>`, never reused.
- **`/roadmap-review`** empties the holding bay at every review. Work that already ran
  becomes a completed item, through pointer-closeout's recording crossing. Planned and
  storyboarded work comes onto the roadmap as specifications, stubs, or `Path: epic`
  items, or is withdrawn with a reason. Only work in flight carries over.
- **`/pointer-closeout`** closes a held plan in held-plan mode: the evidence and lessons
  are written now, and the register and terminal ledger wait for the absorbing review.
- **`/epic`** pulls from the master roadmap, and every session runs under the virtuoso
  skill. **`/next-pointer`** routes `Path: epic` items to it, and every pointer carries an
  origin line.
- **`references/execution-paths.md`** is the one home for the contract that all three
  paths must meet before execution starts.
- **Retirement records go to the close-out ceremony, and the docs now say so.**
  roadmap-review A.4 and roadmap-status's straggler migration said they could append a
  retirement's terminal record when `policy.terminalLedger.correctionWriters` named them.
  The ledger has always checked `writers` for such a record, because a retirement
  corrects nothing, so under the defaults the append was refused. Both ceremonies now
  gate on `writers` and route the record to `/pointer-closeout`, whose new section
  *Retirement records routed here* covers each case: a completion never closed out, a
  close-out missing only its record, and a dissolution. `record-completion` now refuses
  a non-writer before it previews, so a preview no longer promises an append that
  `--apply` would refuse. No policy default changed.

## v1.10.2 (2026-09-24) — a privacy policy

**Upgrading from 1.10.1.** Nothing to change.

- **`PRIVACY.md`** states what Virtuoso stores and where. It collects nothing and sends
  nothing to its author or anyone else. The files it creates stay in your project, and
  outside the project it keeps only `~/.virtuoso/installs.json` and two launcher scripts.
  In use it makes no network requests of its own. The policy names the only two paths to
  the network, both under your control: pushing to your own remote, if your git policy
  allows it, and an external work register, through your host's connector.
- The release carries `PRIVACY.md` to the public repository. The alternate host's plugin
  page links it, in place of the repository host's general privacy statement, and the
  README points to it.

## v1.10.1 (2026-09-24) — what hosts load, and where releases come from

**Upgrading from 1.10.0.** Nothing to change: no schema, policy or rubric change. If your
project overlays the agent memory guide, move the overlay from `agents/AGENT_MEMORY_GUIDE.md`
to `references/agent-memory-guide.md`. Until you do, session start reports the old one as
`overlay-orphan`.

### What hosts load is what they expect

- **The agent memory guide moved to `references/agent-memory-guide.md`.** Hosts load every
  file under `agents/` as an agent, so the guide appeared as an eleventh agent with no
  frontmatter, and `claude plugin validate` warned about it. The six agents that cite it
  point at the new path.
- **`delayed-start` describes itself without placeholder tags.** A skill description may
  not contain XML tags, and to a host `<time>` and `<clock time>` are tags. The triggers
  are now examples: "start at 3pm" and "kick off at 9:30".
- **`validate.py` checks the frontmatter hosts load.** Every file under `agents/` must open
  with frontmatter that declares a name and a description. Every skill needs a name of at
  most 64 lowercase letters, digits and single hyphens, with no hyphen at either end and
  no reserved word. Its description must be non-empty, at most 1,024 characters, and free
  of `<` and `>`: an upload refuses a tag even inside backticks. The command-line plugin
  validator checks none of the skill rules.

### Releases publish to the public repository

The public repository now carries finished releases only. `release.py` gains step 5,
**publish**: the release tree, and nothing else, becomes one commit on the public
repository's `main`, tagged `vX.Y.Z`.
- A repeat run changes nothing.
- A tag already pointing elsewhere stops the release; a published tag is never moved.
- The public `main` is never force-pushed.
- `release.py --public-tree` previews the tree and how it differs from the public `main`,
  and `--dry-run` prints the same preview.

This is the first release published this way, so the public repository also drops the
development documents it used to carry.

### Also

- **The release sweep no longer reports the plugin-root bridge.** 1.4 retired
  `~/.virtuoso/plugin-root`, and nothing reads it. The sweep still printed it, either at a
  stale version or as "absent (will be written by the next hook run)", and both were false.
- **The alternate host's plugin page lists `Lifecycle hooks`,** for the session hook the
  plugin ships, beside Interactive, Read and Write.
- **Every listing describes Virtuoso as a living roadmap**: the marketplace entry, both
  manifests, and the alternate host's tagline and description.

## v1.10.0 (2026-09-23) — the learning loop, hardened

**Upgrading from 1.8.2.** This release ships two bodies of work: the learning loop (the
next section, built as 1.9.0 and never released on its own) and the loop hardening below.
**Additive; registry schema stays at v2. The readiness rubric moves to v1.1** — its new
universal check U9, *Lessons applied*, means a specification that passed under v1.0 may
need one more section before it is dispatch-ready again (the next `/roadmap-review`
re-checks the buffer). New workspaces also get a `findings` role and effort columns in the
ledger; existing manifests stay valid without them.

1.9.0 closed the learning loop at three checked links. The analysis that followed graded
all twenty-one hand-offs in the loop — six mechanical, five partly, eight prose, two
missing — and ranked eighteen gaps. This release closes them. Wherever a person had to
remember, a command now answers; wherever an output had no reader, it has one.

### The catalog tidies itself

- **`lessons --hygiene`** — `governance-sweep`'s new check 21 — proposes what to
  **merge** (live lessons recording one pattern), **retire** (observations older than
  `policy.lessons.staleAfterDays`, default 180, that no close-out ever applied),
  **tidy** (entries missing fields) and **repair** (a reused id).
- **`lessons --candidates`** computes promotion for `roadmap-review` D.4: a pattern that
  recurred, or a lesson applied and held in two close-outs; revision for one that failed
  twice.
- **`lessons --record-status`** is the one write: a Promoted / Retired / Superseded
  record appended for an allowed writer, previewed first, read back after. Nothing is
  ever edited.
- A close-out's **"No new lesson — reason" names what was examined** — a lesson, rule or
  item — whenever there is anything to examine (`lesson-reason-unanchored`).
- **`kpis` has a `learning` group**: live-count, lesson-yield, held-rate, promotion-rate,
  time-to-apply, repeated-trap-rate, effort-calibration — each with its sources, or
  *not computable* naming the missing input.

### Prose links made mechanical

- **`record-completion`** performs the close-out crossing's ledger append and register
  close for a local project, in order, verified, with a recovery record on partial
  failure. Before, those writes were done by hand.
- **Standing rules are paired** with their definitions in `policy.standingRules.source`
  (`standing-rule-unpaired`), checked at session start, and Zeus reads them from that one
  source instead of `CLAUDE.md`.
- **`roadmap-integrity:`** is printed — the fifth machine line, from one read of the
  roadmap — so the four ceremonies that act on it are no longer reading a line that did not
  exist. It decodes before judging, so a UTF-16 roadmap from PowerShell is `ok`.
- **Policy is checked at every load**: a hand-edited value of the wrong type is a
  `policy-invalid` warning, not a silently ignored setting.

### Every output has a reader

- **`findings`** is a default role: the sweep, the adversarial review and the agents record
  there, and `roadmap-review` B.3 reads every open finding — and its own previous
  lessons-applied — into the next plan.
- **Effort calibration** is measured: optional `effortEstimate` / `effortActual` ledger
  fields (`record-completion --estimate --actual`), `kpis effort-calibration`, and
  `effort-levels` sizing by the project's figure instead of a fixed one.
- **`dispatch-buffer-ready`** counts the buffer items a gate would actually pass, beside
  `dispatch-buffer-filled`, which counts what the register says.

### Close-out reviews every file it made

**`sprint_guards created-files --base <ref>`** classifies every file a dispatch created or
left changed — committed, temporary, untracked, uncommitted. `pointer-closeout` drafts
the report's new *Files Created* dispositions from it in Wave 1, removes the confirmed
temporaries, and re-runs it at Step 6. The sprint guards also read v2 registries now; they
had silently needed a v1 `paths` map.

### Said what they do

- Default writers match the skill bodies (`virtuoso` → issues and close-outs,
  `3rd-party-audit` → roadmap and lessons, `governance-sweep` → lessons).
- `mid-dispatch-decision` step 6d writes the `## Decision` block it always promised, and
  the close-out reads it.
- Nothing names a skill, agent or case the plugin does not ship (`write-spec`, "Case C",
  `athena`, `solon`, `herodotus`); the validator checks every reference.
- `epic` resolves an opt-in `epics` role and never a conventional path.
- No other project's residue in the shipped agents; the validator scans for it. The memory
  guide states the memory / lessons / findings boundary once.
- Promoted rules are hashed: an anchor now proves the rule beneath it, not just a marker.

### Close-out: acceptance and evidence reconciliation

Step 1 of the close-out
crossing said to verify completion evidence. It did not say how to read a result that is not
a pass, how much evidence a given integrity property is worth, or which tree the evidence is
about. That left the three misreadings a close-out is most likely to make: applying a
superseded gate, attributing an inherited baseline failure to the candidate — or excusing a
real regression as inherited, by inference rather than evidence — and publishing a tree other
than the one that was tested.

#### One section, not a seventh step

`pointer-closeout` gains **Acceptance and evidence reconciliation**, placed after Step 1. It
governs how the six steps read evidence; the transactional ordering and every confirmation
the crossing requires are unchanged.

Before verifying anything, the ceremony identifies the currently authorized acceptance
contract, published mid-execution amendments included — superseded criteria stay visible in
the history and are not applied as current gates. It never amends those criteria during
close-out: criteria that conflict with superior governance, a known-red baseline, or the
delivered scope stop the crossing and route a concrete amendment for owner approval and
independent review.

#### Failure classification

Every non-pass result is classified before completion evidence is judged to hold:

| Classification | Effect |
|---|---|
| In-scope regression | Completion is blocked |
| Inherited baseline failure | Preserved, routed to a separate bounded issue through the issue contract, covered only by an authorized amendment |
| Admission or custody failure | Completion is blocked even if test assertions passed |
| Infrastructure failure | Repaired or rerun — never recorded as a product failure |
| Authorized exclusion | Reported explicitly; the excluded population is never described as passed |

An inherited failure needs evidence, not inference: reproduce it at the accepted baseline
where practical, compare the candidate's relevant dependency surface, and confirm the
protected inputs did not move.

#### Evidence proportional to the property being proved

Commit and tree identities for tracked-content identity, exact-path diffs for implementation
scope, `virtuoso_registry repo` for checkout drift, `virtuoso_registry protected` for the
protected-file inventory — rather than repeatedly hashing whole repositories, standing up
independent repositories where one identity proves the point, or rerunning an accepted final
test to produce a fresher summary. Evidence reduction is never invented at close-out: a
binding gate changes through the project's amendment and review process first.

#### The tested tree is the published tree

Completion evidence names the exact integrated commit and tree — the candidate diff matches
the authorized manifest, the tested tree equals the tree selected for publication, the local,
tracking and authoritative remote references agree, and nothing unreviewed landed between
acceptance and publication. A later governance-only commit does not retroactively invalidate
a recorded implementation acceptance; the close-out distinguishes the two rather than blurring
them. Where protected inputs exist their integrity properties are recorded either side of the
accepted test session, because a passing test result cannot override protected-state drift.

#### Also

- **Close only what was verified.** A parent epic, program, milestone or release closes on its
  own completion conditions, never on a child's. Remaining dependencies, inherited defects,
  authorized exclusions and unresolved owner decisions are recorded without being converted
  into completion claims.
- **Aggregates leave the close-out vocabulary.** "All tests passed" is not sayable while any
  tested or excluded population carries a known failure; the two populations are named
  separately, alongside what failed, what was excluded under authority, what remained
  unchanged, what was published, and what remains open.
- **Terminal operations are verified through their source** — item retirement, ledger entry,
  worktree completion, lane/lock/merge-slot release, remote publication, recovery state — by
  the exact recorded holder, branch, item and revision identities.
- **Retrospective lessons prefer reconciliation to duplication.** An inefficient or invalid
  gate is sorted into a one-time specification correction, a repeated workflow pattern, an
  existing rule needing reconciliation, or a new candidate standing rule — the last promoted
  only at the project's repetition threshold.
- Seven anchors added to `scripts/skill_rules.py` hold these rules in the skill body, so
  `validate.py` fails if a later edit drops one. **34 rules** are now held this way, and
  `pointer-closeout` joins the skills covered, and each rule's text is hashed like the rest.

### Plugin pages

Both hosts and the marketplace describe the plugin the same way — one description naming
the learning loop, `displayName`, author, keywords; the marketplace entry gains `category`
and `tags`; the alternate host's page gains its `interface` block (tagline, three prompt
chips, information panel, icons). A test holds the three equal.

Tests: 875 passed, 3 skipped (Linux).

## v1.10.0, continued — the learning loop (built as 1.9.0; first released in 1.10.0)

**Additive. Registry schema stays at v2. The readiness rubric moves to v1.1.** The rubric
has one new universal check, U9 *Lessons applied*, so a specification that passed under
v1.0 may need one more section before it is dispatch-ready again.

Virtuoso's ceremonies did new work well and learned from it badly. A close-out could end
with a "Learned" line in prose and nothing appended anywhere; the roadmap review consulted
lessons only after its specifications were drafted and rubric-passed; the dispatch pointer
and the epic charter never consulted them at all; and the ceremonies that did reach for
lessons named a project's file by name, against the registry rule. A lesson recorded at
close-out and never applied was learned once and paid for twice. This release makes the
loop a standard practice with a mechanical half at each link.

### One shape, append-only

A lesson is an entry in the registered `lessons` role under `<prefix>-NNN`
(`policy.lessons.idPrefix`, default `SRL`), with `Verdict`, `Evidence`, `Recommendation`,
`Applies to` — the field the next author matches against new work — and `Status`. A status
is never edited: promoting or retiring a lesson appends a status record under the same
identifier, and the latest one is current. `virtuoso_registry lessons [--open]` lists
lessons and which are live.

### Close-out records, or says why not

Every `pointer-closeout` report carries a *Lessons* section naming the lessons the dispatch
appended, or `No new lesson — <reason>`, plus how each lesson the specification applied
turned out. The crossing's verify step runs `lessons --check <report> --closeout --item
<ID>`; a report that fails is not a finished close-out. An unfilled template fails it too:
`[reason]` is a placeholder, not a reason.

### Specifications apply: rubric U9

`roadmap-review` reads the live lessons before drafting (D.3.0), every new specification
carries *Lessons applied*, and `lessons --check` must pass before it is saved. The lessons
review then re-checks every existing dispatch-ready specification against lessons recorded
since it was written. `next-pointer` reads the live lessons, runs the check, folds them in
as a closable gap, and prints them with the pointer. Live lessons a specification leaves
uncited are listed, so declining one is a judgement rather than an omission. The
specification format the review ships (D.5.2) ends with the `##### Lessons applied`
heading the check reads, so a specification shaped like the template passes the gate
instead of failing it.

### Epics apply too

The charter template carries *Lessons applied*; the epic skill reads the live lessons while
sharpening the Definition of Done, and each that bears becomes a constraint, a guard, or an
escalation trigger. An epic ends through `pointer-closeout`, so what it taught reaches the
role instead of staying in a journal.

### Fixed along the way

- The shared contract block in all sixteen skills, and two ceremonies besides, restated
  the rubric's version and count — the exact thing the rubric forbids. They now point at
  what the rubric declares, and a test keeps it so.
- `SpecRetro.Lessons_Learned.md` and `LESSONS_LEARNED.md` were named by filename in five
  skills and agents. Each now resolves the registered role.
- The promotion rules said to *edit* an earlier entry's status, which the role's
  append-only mutability forbids.

Tests: 775 passed, 3 skipped (Linux).

## v1.8.2 (2026-09-23) — no silent zero in the trailing rate

The first real run of 1.8.1 read a project's live board and reported "0 completions,
BEHIND" although work had been completed in those four weeks. The required side
was right; the trailing side read a source that held no completion
at all — a board that keeps only live items, or a ledger in another column layout — and turned
that into a rate of zero.

A source with no recorded completion now makes the trailing rate **not computable**, naming the
source and, when it holds records, the result words it found instead. A project whose ledger
has completions, just none in the window, still reads zero and behind, because that is true.
The text form of `kpis` now also prints the trailing rate's source.

### A ledger in the project's own columns

The cause, once traced, was the ledger's layout. The project's terminal ledger is a CSV with its
own column names; the reader accepted
only `recordId`, `itemId`, `completed`, `result`, so every field read blank.
`policy.terminalLedger.fieldMappings` now names the column for each ledger field, and the
documented human headers (`Record`, `Item`, `Completed`, …) are recognized without one.

The same trace found a write-side defect: an append to such a CSV wrote the six fields in the
plugin's own order under the project's wider header, which would have shifted a
close-out's values into the wrong columns. An append now lays its row out under the file's own
header, and is refused — naming the missing columns — when the file has no column for the item,
the date or the result.

## v1.8.1 (2026-09-23) — deadline support

**Additive. Registry schema stays at v2, and nothing a project already has changes meaning.**
One behaviour to know: preflight now prints a fourth machine line, so anything that read
`--json` output by skipping a fixed number of lines must read from the first line beginning
`{` instead.

A project owner set a date, and the plugin had nowhere to put it. There was no deadline key. `finish_line:` looked like one
and is only a marker discovery uses to recognize a roadmap. The review's pace line read "not
computable: no dated deadline exists", so the operator derived pace by hand. The date was then
headed for the roadmap, the assessment, the phase brief, memory, the epic charters, and the
board — six copies to keep in step, and nothing to say which one was right.

### A deadline is a declaration with a body

The date lives in one place, `policy.roadmap.deadlines.<id>`, written through `policy-set`:
a `date` and the `owner` who set it, and optionally a `label`, the `finishLine` it dates, the
`scope` of work that counts, and when it was `recorded`. Deadlines are keyed by an id you
choose, so `policy-set roadmap.deadlines.<id>` adds one without restating the others,
`…<id>.date` moves one date, and `--value-json null` withdraws one. A malformed date, a
missing owner, or a misspelled field is refused before anything is written.

The **body** is the roadmap heading `finishLine` names — the section that says what done
means. It is matched the way every pairing body is, and reported when it is missing:
`deadline-unanchored` (info) when a deadline names no finish line, and
`deadline-finish-line-missing` (warning) when it names one the roadmap does not define. That
turns the question the operator had to guess at — *which* finish line is the
date for? — into a field the owner answers once.

Everything else points at the policy rather than copying it. The roadmap defines; reviews and
briefings cite the computed pace as of their own date; memory, charters and boards do not
carry the date at all.

### Pace, computed rather than derived

`kpis` now reports pace against every declared deadline, from the same snapshot as its other
figures and as of that snapshot's date. For each one:

- **remaining** work in scope, in items and points, and the **blocked** share of it
- the **required** rate — remaining ÷ weeks to the date
- the **trailing** rate — distinct items completed over `policy.roadmap.pace.trailingWeeks`
  (default 4), read from the terminal ledger with corrections applied, broken down by the
  result words the ledger records
- a **verdict** per unit — `ahead`, `on track` or `behind` by `policy.roadmap.pace.tolerance`
  (default ±10%), `met` when nothing remains, `overdue` when the date has arrived — with the
  worse unit as the headline
- the **projected finish** at the trailing rate

A figure the data cannot support is *not computable*, with its missing inputs named: an
undatable completion, an unsized item, a completed item that has left the register (for points
only), a scope that matches nothing. None of these ever becomes a zero, and an empty scope is
never "met".

The acceptance test reproduces a pace derived by hand. Its trailing rate of 3.00 items a
week includes two "completed (qualified)" records, because
the status vocabulary counts any result beginning "completed" as completed; the breakdown
(`completed ×10, completed (qualified) ×2`) keeps the strict 2.50 readable.

### Every session knows its deadlines

Preflight prints `deadlines:` beside `overlays:`, in every mode and through `--quiet`:
`deadlines: first-release 2027-01-01 (100 days); 1 finding`, or `none declared`, or
`not registered`. It carries dates and days only. Pace needs the work register, which may
be external, and session start never reads one.

### Where it shows

- **`roadmap-review`** reads pace in B.2 instead of deriving it, records a date the owner sets
  or moves through `policy-set`, and must answer a behind or overdue verdict in its plan:
  reduce scope, resequence, release blocked work, or take a moved date to the owner.
- **`roadmap-status`** and **`next-pointer`** read pace live, not from the last assessment.
- **`project-profile`** asks for the date, its owner, its finish line and its scope.
- **The cockpit** shows Deadline and Pace tiles, and a behind or overdue verdict becomes the
  recommendation when nothing more urgent is.

### `policy-set` reads its write back

Every `--apply` now re-reads the manifest from disk and confirms the value landed, printing
`verified: read back from disk`. The plugin never reverts a successful `policy-set` — it
restores its backup only when the write itself or the re-validation after it fails — and the
session-start line would show a deadline that something else later removed.

### Fixed

- **`roadmap.effortScale` could not be set.** `roadmap-review` documents it and `kpis` reads
  it, but it was never a declared key, so `policy-set` refused it as unknown. Points-based pace
  depends on it. The docs-contract test missed it because it only matched keys spelled
  `policy.x.y`; it now also checks every policy table.

### Not in this release

Pace in the XLSX register report; deadlines in the generated governance README; validating
every policy value at session start (today only `policy-set` validates, so a hand-edited
invalid `git.policy` goes unreported — a pre-existing gap); per-scope trailing rates; velocity
multipliers.

Tests: 702 passed, 3 skipped (Linux); CI green on `ubuntu-latest` and `windows-latest`.

## v1.8.0 (2026-09-17) — project specificity

**Additive. No breaking changes; registry schema stays at v2.** v1.7.0 gave projects a place
to put prose. This release establishes the architecture around it, because one mechanism was
not enough and the plugin was already inviting project rules it had nowhere to keep.

Virtuoso has three kinds of project specificity. **Location** — where this project's register,
ledger and issues are — is a registry role. **Value** — dispatch buffer, branch template,
status words, git policy — is a `policy.*` key. **Behavior** — what this project additionally
requires, in prose — is an overlay. The first two were finished; the third was not.

### The pairing rule

Every project-specific thing has two halves. A **declaration** in a role or a `policy.*` key is
typed and validated, so the machinery can count it and gate on it. A **body** in an overlay is
prose only an agent reads. A declaration with no body is an identifier no ceremony can apply;
a body with no declaration is prose no gate consults.

The corollary binds the plugin as much as a project: **if a constraint can be a policy value or
a mechanical check, make it one.** An overlay is applied at the agent's discretion; a policy
value is enforced. A dispatch buffer is a value. "Migrations need a data-loss analysis" is
prose. Shipping the first as the second because prose is easier is how you get a tidy way to
write rules nobody enforces.

### References are overlayable

`policy.rubric.extensions` declared readiness checks by id and gave them nowhere to be
defined. `references/readiness-rubric.md` is the natural home, and 1.7.0 overlays covered only
`skills/` and `agents/`; a skill overlay half-worked, because `roadmap-review` reads the same
policy key and would never have seen it.

`references/` is now a mirror root. One file is excluded — `references/registry-contract.md`,
which defines what an overlay may do, so overlaying it would let a project rewrite the rules
governing its own overlay. That is a bootstrap argument, not a judgement about the file, and it
is the only exclusion. Attempting it reports `overlay-not-overlayable` and says why, rather
than claiming the file mirrors nothing when it plainly exists.

The clause in every skill and agent is **v2**: it now covers the overlay of any shipped file
the reader reads, including a reference it is sent to. Under v1 a reference overlay would have
had nobody to read it.

### Pairing checks

A declared identifier with no prose body is now reported, at session start, on the project that
has it:

| finding | meaning |
|---|---|
| `pairing-body-missing` | the id is declared and nothing defines it |
| `pairing-body-stub` | a section exists but is empty, or still the scaffold's placeholder |
| `overlay-unreadable` | the overlay's bytes are not decodable as text; re-save it as UTF-8 |
| `pairing-mirror-unregistered` | ids are declared with no `overlays` role to hold them |

A body is a depth 2–4 heading that **starts with** the id, on one line, outside any code
fence, with prose under it. Anchoring is the point: `## Why we dropped db-migration`
discusses a check and must not satisfy it, and `## db-migration-rollback` is a different
id. Case is not: `## Deployment` defines `deployment`, because the id is an identifier and
the heading is prose a person writes. Findings are warnings or information, never
errors — an undefined check is the project's to write, and no repair the plugin could run
would write it. `validate.py` rejects a pairing naming a policy key with no documented
default, a file the plugin does not ship, or one the exclusion covers.

### Writing the declaration half

`virtuoso_registry.py --actor <ceremony> policy-set <key> --value-json <json>` previews a
policy change; `--apply` writes it. It runs on the same transaction `repair` does — the
candidate registry is validated before anything is touched, the manifest is backed up, and
a registry that would not reload cleanly is rolled back. It refuses a key the plugin does
not document, because a key no ceremony reads is configuration that looks live and is
inert.

This is what `project-profile` Phase 4 uses. Before it existed, the only way to set a
policy value was to hand-edit the manifest, which every ceremony is forbidden to do.

It refuses a value whose **type** differs from the documented default's, not only an
undocumented key. A string where `rubric.extensions` wants a list was stored happily and
then ignored — the project had declared a readiness check that no ceremony could read and
that session start never mentioned. A declaration that looks live and is inert is the exact
failure the pairing rule exists to prevent, and the key check stopped one field short of it.

**Backup directories are now unique.** They are stamped to the second, so two applies inside
one second shared a directory: the second copied the first apply's output over the pristine
original, and the state before either write was unrecoverable. One key per invocation makes
chaining the normal shape, so this was reliable rather than unlucky. `repair` shared the
defect and is fixed with it. Each set also records the `--actor` that asked, so a restore can
answer who changed something and not only what happened.

### `project-profile`, the sixteenth skill

A front door. It reports what is already specific about a project, interviews from a fixed
catalogue where every question maps to exactly one declaration, previews both halves, and then
writes only the machine-readable one — through the existing previewed, backed-up repair path.

**It never writes a project's overlays.** They are registered read-only precisely so no
ceremony edits what a project authored, and that sentence has no exception clause. The
skeleton is emitted instead: `overlays --scaffold` prints it, and with `--for` the output is
exactly that file's content, so the operator's own redirect is the whole write.

A scaffolded section carries a placeholder and is reported as `pairing-body-stub` until real
prose replaces it. The first end-to-end run showed why: without it, saving the skeleton cleared
the very warning that produced the skeleton, and a project could go green with nothing written.
A gate its own remedy satisfies is not a gate.

Adding the sixteenth skill required **no change to `validate.py`** — the clause check
enumerates the skills folder rather than a list, which is what that design was for.

## v1.7.0 (2026-09-16) — project overlays

**Additive. No breaking changes; registry schema stays at v2.** A project that needed a
shipped skill or agent to behave differently had one option: copy the whole file into its
own tree and edit it. The fork then drifted from the plugin in both directions — the plugin
gained rules the fork never saw, the fork gained rules the plugin never saw — and both
loaded at once, so the agent read two contradictory copies of the same instruction and
followed whichever it hit first. The existing overlay mechanism covered exactly one skill,
by telling the caller to paste extra rules into a dispatch prompt, which saved nothing.

An **overlay** replaces the fork. The project registers one optional, read-only directory;
inside it, a file at the same relative path as a shipped file carries only that project's
additions. The shipped file stays the plugin's. Nothing is duplicated.

### The `overlays` role

```jsonc
"overlays": { "path": "Virtuoso/overlays", "provider": "directory",
              "authority": "reference", "mutability": "read-only", "allowedWriters": [] }
```

- **Opt-in.** `overlays` is deliberately absent from `CREATE_ROLE_ORDER`, so `create`
  neither registers the role nor lays down a directory a project never asked for.
- **Read-only by the machinery already here.** Registering it `read-only` with no
  `allowedWriters` means the guard that already refuses writes to a read-only role refuses
  these too. No new write path was added, because none should exist: overlays are the
  project's files.
- **Case-exact on every filesystem.** Lookup compares each path segment against the names
  the filesystem reports rather than trusting a case-folding existence check, so
  `skills/Epic/SKILL.md` can no longer resolve on Windows and macOS and then silently
  resolve to nothing on Linux. A case-only mismatch is reported everywhere.
- **Only `skills/` and `agents/` are addressable.** An overlay elsewhere mirrors nothing and
  is reported rather than quietly ignored.
- **Bounded.** An overlay adds to a shipped instruction and wins on conflict, with one
  exception: it may not loosen a shared-contract safety rule — registry resolution,
  read-only preflight, write permission, git safety, provenance, or the issue contract.
  Anyone who can write the project folder can write an overlay; without that floor, that is
  also permission to switch off the plugin's own guards. This narrows what an overlay can
  do relative to a plain "the overlay wins" rule, deliberately.

### Reading them

`virtuoso_registry.py overlays` lists what applies, what is inert, and why.
`overlays --for <path>` resolves one shipped file's overlay; "there is no overlay" is an
answer with exit 0, not a failure. Both are queries and neither creates the directory.

Overlay findings are informational or warnings, never errors: an overlay problem is the
project's to fix and must not turn a working registry into one reporting `repair-needed`,
because repair has nothing to propose for a file the project owns.

### The clause, in every skill and agent

All 15 skills and all 10 agents carry the same anchored clause telling them to read their
own overlay. `validate.py` enumerates both rosters **from the folders on disk**, not from a
list kept in the validator — so a sixteenth skill cannot ship without the clause, and the
clause has one home (`tools/governance/overlays.py`) that CI compares shipped bodies
against, so "present" and "still says the same thing" are one check.

### A status line that always says something

Preflight now prints a third parseable line beside `virtuoso-status:` and `writes:`, in
every mode, surviving `--quiet`:

```
overlays: not registered
overlays: registered but absent (<path>)
overlays: registered, none present (<path>)
overlays: 2 applied (<path>); 3 finding(s)
```

It states a result even when there is nothing to report. Printing nothing would have been
indistinguishable from an all-clear — which is exactly how a project ends up believing its
overlays are in force while nothing is reading them. The published two-line contract is
unchanged; callers that parse it keep working.

### Release integrity

- **Every install surface is bumped together.** `plugins/virtuoso/.codex-plugin/plugin.json`
  is a shipped manifest, declared in `.version-bump.json`, so a release advertises one
  version everywhere. A dev clone's repository-root `.codex-plugin/` is a different
  directory — local WIP, never published — and stays ignored; the pattern is anchored so
  the two cannot be confused. `validate.py` fails
  when two install surfaces disagree, and checks every hook file under `hooks/` — again by
  scanning the folder — for a read-only `SessionStart`.
- **The release commit stages what the bumper wrote.** `release.py` derived its dirty-tree
  tripwire from `.version-bump.json` but staged a hand-listed pair, so a newly declared
  manifest would be bumped and then left out of the release commit. Staging now uses the
  same derived set the tripwire checks.
- **Agent memory names are audited against disk *and* git's index.** A memory directory
  spelled with the wrong case reads back as correct on Windows and macOS and resolves to
  nothing on Linux, where the agent then starts every session with an empty memory and says
  so to no one. Git's index records the spelling it was given, so it catches a case-only
  rename the filesystem hides; the filesystem catches what was never added. The audit found
  a live gap: `Hippocrates` declared persistent memory and documented no location for it.

## v1.6.0 (2026-09-08) — governed work-item creation

**Additive. No breaking changes; registry schema stays at v2.** A specification on disk is
not a work item: until the live register carries a row for it, no ceremony can queue,
sequence, or dispatch it. The plugin governed every change to a registered item but not the
act that brings one into existence. A ceremony holding an approved specification for an
unregistered item had no registered operation to promote it, and the only path left was the
host connector's raw create — outside authorization, recovery, evidence, and revision
handling. That is the escape hatch the provider architecture exists to close.

### `create-item`

A tenth provider capability, declared at the interface. Local CSV, Markdown-table, and
spreadsheet registers append a row; a read-only snapshot withdraws it; an external register
plans it through the same handshake as `set-status`.

- **Absence is the concurrency guard.** An external creation is planned only against a
  snapshot that is present and not stale, and only when the id is absent from it — terminal
  items included. The plan carries `expectedAbsent`, `snapshotTakenAt`, the project's own
  column names (`projectFields`), the defaults applied, preconditions for the host, and
  postconditions for the ceremony.
- **Creation is not an update.** An identical re-issue is a no-op that returns the existing
  item; a conflicting one is refused by field name (`duplicate-item`).
- **A new item enters the pipeline.** Status and specification state default to the
  project's spelling of `queued` / `stub`; a status word outside the project's vocabulary is
  refused rather than written as something no ceremony can read.
- **Separately authorized.** `policy.workRegister.creators` names who may create (unset:
  every `allowedWriters` entry). A writer entitled to change items is not thereby entitled
  to add them.
- **Idempotent across the refresh gap.** The recovery trail refuses a second plan under an
  idempotency key whose creation was already confirmed, even before the snapshot shows the
  new item. A failed attempt may be retried with a verify-first precondition; the superseded
  record is resolved with a pointer to its replacement, never deleted. Recovery record ids
  no longer collide when two records for one item land in the same second.
- **The crossing ends readable.** `mutation-confirm --provider-id` records the identifier the
  external system assigned; a successful creation names its next step — refresh the
  canonical snapshot.

### Command-line surface

`virtuoso_registry.py create-item` for local registers (a write, and it says so);
`mutation-plan` and `mutation-confirm` accept `--operation create-item`; `mutation-confirm`
gains `--provider-id`; `provider --json` reports `mayCreate` and, for external registers,
`plannedOperations`.

### Documentation and tests

`references/registry-contract.md` gains *Bringing a new item into existence*; the roadmap
review's D.5.3 distinguishes creating an item from updating one; the
documentation-to-code contract test covers the new subcommand; the provider contract,
crossing, and CLI suites gain creation cases.

## v1.5.1 (2026-08-26) — terminal ledger authority and recoverable external mutations

Shipped without a release-notes entry; recorded here from the commit history. External
mutation contracts became executable — `mutation-plan` / `mutation-confirm` with durable
recovery records and revision checks; a terminal ledger may be registered beneath an
archive directory when its authority is `terminal` and its mutability `append-only`;
registry repair no longer corrupts CRLF registries; the release pipeline accepts either
valid dry-run lineage, negotiates writer authorization, and authorizes fresh workspace
probes.

## v1.5.0 (2026-08-26) — promoted-rule enforcement

**Additive. No breaking changes; registry schema stays at v2.** A rule promoted into a
project's lessons catalog produces documentation, not enforcement — execution paths read skill
bodies at session start, never the catalog. This release gives promoted rules machinery.

### Rule anchors, enforced by CI

`scripts/skill_rules.py` carries a manifest of required rule anchors, and `validate.py` fails
when a registered anchor leaves its skill body. **27 rules** are held this way across
`virtuoso`, `epic`, `adversarial-review`, `effort-levels` and `governance-sweep`. Removing any
one of them turns CI red.

Anchors carry **plugin-neutral identifiers**. A consuming project maps a tag back to its own
catalogue in its own records; no project's rule numbers enter shipped content.

### Sprint guards

`scripts/sprint_guards.py`, 23 tests, three subcommands that exit 0 clean / 1 on a finding /
2 on a resolution error, so a caller branches on the code rather than parsing prose:

| Subcommand | Enforces |
|---|---|
| `staging-sweep` | A resident governance-staging memo is an open obligation, verified against its target documents rather than its own claims |
| `artifacts-exist` | A named deliverable is present on the merged branch — asks the object database, not the filesystem, because a worktree-only artifact looks present until the worktree is removed |
| `unpushed` | Commits not on the upstream at burst end; returns "no upstream" distinctly from "nothing to push" |

### Rules landed in skill bodies

Worker-output validation (a "completed" message is not evidence) · orchestrator owns runs past
the sub-agent timeout · safety rules inlined into worker prompts rather than left behind a
pointer · tier by blast radius, not by cheapness · mechanical acceptance criteria and the
red-base procedure · close-out as an artifact with its own task · staging-memo lifecycle ·
task boundaries are commit boundaries · lane declaration and the merge-slot procedure ·
instrument positive-control · identity-not-counts · cite-a-searchable-anchor · fork-surface ·
re-derive-don't-restate · enforcement-not-disclosure · content-not-presence.

### Also

- The close-out template gains the **Mid-Dispatch Decisions** section that two producer skills
  already named as a migration destination but which did not exist.
- Measurement routing: a run whose output is a distribution routes to an agent permitted to
  interpret, never to the test runner. *The tell is the output shape, not the vocabulary* — a
  detector tuned to retired words will certify a clean bill on an intact defect.
- `bin/` launchers pinned to LF so the byte-for-byte drift check survives checkout on Windows.

### Notes

Two `test_registry_preservation.py` failures (repair path, user-authored readme) remain open
from v1.4.0 and are tracked as follow-on. `validate.py` — the CI gate — is green.

## v1.4.0 (2026-08-25) — source-of-truth redesign

**Breaking changes, despite the minor version number.** Plugin 1.3.6 → 1.4.0; the
**registry schema moves 1 → 2**; several bundled scripts are removed. Migration itself is
non-destructive and previewed — see [`docs/MIGRATION-1.4.md`](docs/MIGRATION-1.4.md) for the
full removed-and-changed tables.

### Release-blocking safety

- **A genuinely read-only preflight.** `--mode check` performs discovery and validation with
  **zero project writes**, in every project state. The SessionStart hook now runs it, so
  starting, clearing, or compacting a session can no longer create, heal, vendor, or rewrite
  a project file.
- **Four separate operations.** `check` (validate), `adopt` (register in place), `create`
  (initialize, requires `--authorize`), `repair` (preview, then `--apply`). Adoption against
  an already-registered project behaves exactly like `check` — it never silently heals.
- **The human registry is never regenerated from a template.** Only the plugin's own
  generated region is refreshed; user prose, tables, labels, comments, ordering, line
  endings, and extension sections are preserved byte-for-byte. A registry with no generated
  region is user-authored: the plugin reads it, reports divergence, and offers only an
  additive append behind an approved repair.
- **Repair is previewable and transactional.** The preview names the proposed paths, semantic
  changes, files affected, and backup location, and writes nothing. The apply validates the
  reconstruction before any write, backs every existing target into a hash-verified set, and
  restores on any failure — leaving the original registry and manifest intact.
- **Verifiable backups.** Each entry records source, destination, byte count, SHA-256,
  timestamp, and operation, with a manifest that restores and verifies independently.
- **One complete status contract**, documented and tested: `ready`, `warning`,
  `repair-needed`, `repair-preview`, `repaired`, `adoptable`, `adopted`, `created`, `none`,
  `failed` — plus `--json` for the full structured result.
- **No global unversioned plugin pointer.** `~/.virtuoso/installs.json` is keyed by plugin
  version, and version-agnostic launchers (`virtuoso`, `virtuoso.ps1`) resolve the newest
  valid install. Two installed versions can no longer overwrite each other's discovery state.

### Governance registry redesign

- **One authority.** `Virtuoso/workspace-layout.json` holds the structured configuration;
  `Virtuoso.Governance.Readme.md` is a synchronized view with protected user sections.
  Divergence produces a diagnostic, never an overwrite.
- **A versioned schema** with a declared plugin-compatibility range.
- **Full role metadata**: path or external identifier, provider type, authority level,
  mutability, owning ceremony, allowed writers, validation method, presence, active/historical
  classification, and authored/generated origin.
- **Seven authority classifications**: live, terminal, mirror, report, evidence, archive,
  reference — plus `unknown` for conservative migration.
- **Authority is never inferred from a role name.** A role called `sprintCatalog` is
  authoritative only when the project says so.
- **External identifiers are valid registrations.** A board, project, database, or service id
  is validated by shape and never reported as a missing filesystem path.
- **Protected `x-` extension namespaces** survive plugin upgrades verbatim.
- **Registered paths are validated before use**: root escapes, unsafe absolute paths, archive
  paths claiming live authority, malformed external identifiers, and role/type mismatches are
  all rejected.
- **A registered-but-absent target is reported**, never repointed at a lookalike.
- **Conservative migration.** Unknown legacy roles stay unknown; the legacy local catalog
  migrates as a read-only compatibility mirror, not as the live register.

### Work-register provider architecture

- **A provider interface** with negotiated capabilities: list active, read sequence, read and
  write status, read prerequisites, read effort, store specification links, record
  completion, find the next eligible item.
- **Implementations** for local CSV, local Markdown, spreadsheet, read-only snapshot, and
  external registers (connector-backed task manager, issue tracker, database).
- **Three distinct roles**: the live work register, the append-only terminal ledger, and any
  optional compatibility export. The local CSV catalog is now optional.
- **Configurable field and status mappings.** Nothing requires the literal vocabulary
  *Queued*, *In Flight*, *Blocked*, *Completed*, *Stub*, or *Full Spec*.
- **Provenance on every derived metric**, and **"not computable"** with the missing inputs
  named rather than a fabricated figure.
- **Offline operation** through timestamped snapshots that are marked stale past a
  configurable window.
- **Optimistic concurrency**, **idempotent cross-system updates**, and **recovery records**
  that name exactly what remains after a partial failure.

### Ceremonies

- Roadmap Review works through the configured provider and touches a compatibility export
  only when it is registered, generated, and writable.
- Roadmap Status is **read-only by default**; corrections require an explicitly approved
  phase and a role this ceremony is registered to write.
- Next Pointer determines the next item through the provider — the absence of any particular
  file is no longer a hard stop — leads with descriptive names, and reports readiness as five
  separate findings: specification, prerequisite, repository, external-register, and
  execution-environment.
- Pointer Close-Out performs an ordered transactional crossing: verify evidence, create the
  artifact, append the terminal record, persist locally, close the item in the live register,
  verify every result — with a recovery record on any partial failure.
- The terminal ledger is **append-only** with configurable writers; corrections are new
  records referencing prior ones, and history is never reordered, rewritten, or deleted.
- The dispatch buffer, the phase/stage/lane hierarchy, and where specifications are stored
  are all project policy. Standing-rule identifiers and branch conventions come from policy;
  none are hardcoded. Issue escalation is provider-aware.
- **One shared, versioned readiness rubric** (`references/readiness-rubric.md`, v1.0), split
  into eight universal checks plus project-declared extensions. The two ceremonies that used
  to carry divergent copies now read the same file.

### Governance sweep

- Structural authority resolves through the registry; a directory readme is authoritative
  only when the project declares it so.
- Configurable scan boundaries (include/exclude, ignored directories, symlinks, file-size
  ceilings, binary policy) and protected path classes that can never enter a mutation plan.
- **Quarantine before deletion** by default, with irreversible actions moved to the end.
- Backup manifests that restore and verify; retention policy; backup and quarantine
  directories excluded from future sweeps.
- Source-and-derived artifact relationships, regeneration instead of hand-editing,
  document-type verification adapters, registered generation and validation commands,
  tested-before-documented command repair, immutable-hash verification, and exact repository
  scope in the completion report.

### Git and portability

- The universal "the planner never mutates git" rule is replaced by a configurable policy
  ladder: read-only, prepare-no-stage, explicit-path-stage, explicit-path-commit, push.
- Separation of duties is an optional project policy, tied to no product.
- The default branch and remote are **detected**; a repository with **no remote** is
  supported; branch cleanup is maintenance, not a dispatch prerequisite; a stale lock is
  reported, never deleted; network operations are explicit; and the plugin is worktree-aware.
- Product-, vendor-, and model-specific names are gone from shipped content. Actors are
  configurable roles; routing uses vendor-neutral task tiers; readiness never rests on a
  claim that one host or model is superior.
- A host-neutral launcher in both POSIX-shell and PowerShell forms; package resources resolve
  relative to the installed plugin; runtime dependencies are declared and checked; fixtures
  and comments carry no project's names, thresholds, or directory assumptions.

### Tooling

- The planning cockpit reads the configured authoritative provider instead of requiring a
  generated spreadsheet.
- The retired recalculation script is removed — bundled copy, tests, vendoring, and the
  visualizer's recommendation.
- Generated workbooks are presentation outputs; nothing reads one as operational truth.
- Close-out path resolution fails loudly on a malformed registry instead of falling back to a
  conventional directory, and is read-only unless `--prepare` is passed.

### Validation

216 tests and an expanded structural validator now cover byte-for-byte preservation, registry
round-tripping, authority precedence, external identifiers, read-only hooks, repair previews,
transactional failure, idempotency, cross-platform launchers, repository states, the provider
contract, documentation-to-code agreement, and migration fixtures for the older schema.

## v1.2.1 (2026-07-02)

### Added

- **Governance registry — `Virtuoso.Governance.Readme.md`.** A new project-root authority
  that maps every required governance role (roadmap, sprint catalog, lessons, close-outs,
  issues, reviews, outside audits) to its *actual* path in whatever layout the project uses,
  marking each present or absent. The preflight engine generates it idempotently on
  create/adopt/heal, and `Virtuoso/workspace-layout.json` is its machine-readable mirror.

### Changed

- **All six governance gate skills now read the registry first.** `/roadmap-status`,
  `/next-pointer`, `/roadmap-review`, `/pointer-closeout`, `/mid-dispatch-decision`, and
  `/3rd-party-audit` resolve every document through `Virtuoso.Governance.Readme.md`, defer to
  the paths it lists, and **never create a parallel or competing document for a role already
  registered.** On registry/disk divergence the rule is to repoint the registry, not fork a
  rival. A contract test enforces that every gate skill references the registry.

### Fixed

- **Established projects are no longer seeded over with an empty roadmap.** Preflight
  discovery previously recognized only `Project Documentation/` trees, so a project whose
  governance lives elsewhere (a root `ROADMAP.md`, a `docs/governance/` tree) was treated as
  bare and given a fresh empty template — which the skills then tried to reconcile against the
  real roadmap, improvising parallel plumbing. Discovery now finds the live roadmap across
  root, `docs/`, and `docs/governance/` layouts, adopts the project in place, and anchors
  every registry role to the real governance home instead of a phantom default path.

## v1.2.0 (2026-07-02)

### Changed

- **`sprint-catalog.csv` is now the source of truth for sprint/KPI data**, replacing
  `sprint-queue.xlsx`'s Dashboard + Catalog tabs across `/roadmap-status`,
  `/next-pointer`, `/roadmap-review`, and `/virtuoso-init`. All KPIs (totals, %
  complete, buffer health, phase progress) are computed catalog-direct from the CSV
  at read time — there is no cache to go stale, and no `recalc.py` step to run.
  Root cause: a companion xlsx's Dashboard tab is fed by Power Query, which only
  recomputes when a human opens the workbook in Excel; force-writing it headlessly
  via openpyxl (the old `recalc.py` path) fights that refresh and produces
  internally-contradictory cached values.
- `sprint-queue.xlsx` is now optional and, where a project keeps one, strictly a
  generated, human-facing report — written from the CSV via `build_sprint_queue.py`,
  never read back by any skill.
- `/virtuoso-init` seeds new workspaces with `sprint-catalog.csv` (header row only)
  instead of the `sprint-queue.xlsx` template.
- `pointer-closeout` documents the CSV as the authoritative catalog location, with
  `sprint-queue.xlsx` / `sprint-queue.md` named only as legacy/optional companions.

### Known gap

- `tools/roadmap_visualizer/workbook.py` (feeding the planning-cockpit generator)
  still reads `sprint-queue.xlsx` via openpyxl rather than `sprint-catalog.csv`;
  migrating it is tracked as follow-up work. Until then, treat the cockpit's
  sprint-level figures as secondary to the CSV-computed figures reported directly
  by `/roadmap-status` and `/next-pointer`.

## v1.1.7 (2026-06-30)

### Added

- **cwd-independent cockpit launcher.** `scripts/generate_cockpit.py` pins its own import
  root so the roadmap planning cockpit runs from any working directory (and for an installed
  plugin), fixing the previous `python -m tools.roadmap_visualizer.generate` command that
  only worked from `plugins/virtuoso/`. `/roadmap-review` now regenerates the cockpit as its
  final step (D.7) via the `~/.virtuoso/plugin-root` bridge; there is no standalone command.
- **`conftest.py`** pins the test import root so `tools.roadmap_visualizer` resolves
  regardless of the directory pytest is invoked from.

### Changed

- **CI runs the full test suite.** The `Tests` step now runs `pytest plugins/virtuoso/`
  instead of two hand-picked files, so the roadmap-visualizer suite (and every other
  previously-ungated test) actually gates merges. The green check is now honest.
- Removed the standalone "Roadmap planning cockpit" command/section from the README — the
  visualizer is invoked only from within `/roadmap-review`.

### Fixed

- `.gitignore` now excludes the `skills.zip` build artifact so it cannot be committed by
  accident.

## v1.1.6 (2026-06-30)

### Added

- **Adopt an established project in place.** The preflight gained `--mode adopt`: when a
  project already maintains its own documentation tree (`Project Documentation/` or
  `2. Project Documentation/` with a `1 governance` / `2 operational` subtree) but has no
  `Virtuoso/` marker, `adopt` lays down only a thin `Virtuoso/` control dir whose
  `workspace-layout.json` **points at the existing roadmap** (under any name, e.g.
  `MyProject_Roadmap.md`). Nothing is moved or duplicated, and no parallel `Roadmap.md` is
  seeded. It prints a parseable `virtuoso-status: ready|adopted|none` line.
- **Roadmap discovery.** Both `adopt` and `create` now discover an existing roadmap and
  sprint-queue anywhere under the documentation root (preferring the live, non-archived
  copy with roadmap structural markers) and record those real paths in the manifest,
  instead of assuming `1 governance/Roadmap.md`.
- **Roadmap integrity guard.** `--check-roadmap PATH` sanity-checks a roadmap before a
  heavyweight rewrite and exits `0` ok / `2` warn (empty or unusually large) / `3` fail
  (null bytes, non-UTF-8, or missing). `/roadmap-review` runs it as a pre-rewrite gate and
  stops on a corrupt roadmap rather than rewriting it.

### Changed

- **Governance gate skills now adopt instead of bailing.** `roadmap-review`,
  `roadmap-status`, `next-pointer`, `pointer-closeout`, `mid-dispatch-decision`, and
  `3rd-party-audit` call `--mode adopt` and branch on the printed status, so an
  established project is brought under management in place rather than reporting "no
  workspace" and routing to `/virtuoso-init` (which would have scaffolded a parallel tree).
- `virtuoso-init` documents adoption and its `create` flow is now adoption-aware (points
  at an existing roadmap rather than seeding a new one).

### Fixed

- **No more parallel roadmap.** An established roadmap kept under a non-default name or in
  `2 operational/` is no longer shadowed by a freshly seeded `1 governance/Roadmap.md`.

## v1.1.5 (2026-06-30)

### Added

- **Roadmap visualizer** (`tools/roadmap_visualizer/`) — renders the roadmap +
  sprint-queue Dashboard to HTML, with manifest-aware workspace discovery and a
  staleness check that flags a drifted Excel Dashboard cache and routes it to
  `/roadmap-review`.
- **Workspace layout manifest.** `virtuoso-init` now offers a layout choice
  (plugin-only vs. canonical `Virtuoso/Project Documentation/`) and the preflight
  writes `Virtuoso/workspace-layout.json`. Skills resolve workspace paths from that
  manifest (`roadmap`, `sprintQueue`, `closeOuts`, `issues`, `outsideAudits`,
  `reference`, `scripts`) instead of hard-coded flat paths, falling back to the
  legacy layout for older projects.

### Changed

- **Preflight** gained `--mode detect|create` and `--layout plugin-only|canonical`,
  generating and respecting the workspace manifest (idempotent, non-destructive).
- Skills (`roadmap-review`, `roadmap-status`, `next-pointer`, `pointer-closeout`,
  `mid-dispatch-decision`, `3rd-party-audit`, `virtuoso`, `virtuoso-init`) now read
  the manifest as the source of truth for workspace paths.

### Fixed

- **Removed duplicate slash-menu entries.** The 10 `commands/*.md` wrappers each only
  re-invoked their matching skill, so every name appeared twice — once bare
  (`/roadmap-review`) and once namespaced (`/virtuoso:roadmap-review`). Skills are
  invoked directly via the `virtuoso:` namespace, so the wrappers were removed; the
  structural validator now treats `commands/` as optional.

## v1.1.4 (2026-06-30)

### Fixed

- **Relaxed the git posture in `next-pointer` (and clarified `git-handoff`).** The
  skills were conflating "Cowork doesn't *commit*" with "no git at all, even reads,"
  and quarantining the dispatch's git reconciliation into a read-only handoff packet.
  Now:
  - **Read-only git (`status`/`log`/`diff`/`show`) is always available** in every
    project — no project gates reads. Legacy mutating-handoff conventions (e.g.
    `git-handoff`) govern only *state-changing* commands; "no commits" never means
    "no git at all."
  - **The enrichment commit rides with the sprint.** The dispatch pointer's git
    reconciliation recipe lands the finalized spec as step 0 of the sprint (per the
    project's Git Workflow), instead of a separate pre-dispatch hand-off that could
    deadlock. Cowork still authors-but-doesn't-certify its own commit (separation of
    duties); the sprint's implementer (or the user) commits it.
  - `git-handoff` now states explicitly that even when the legacy packet is
    requested, read-only git stays available for verification.

## v1.1.3 (2026-06-29)

### Fixed

- **Eliminated duplicate skill registration.** The plugin now lives in a subdirectory
  (`plugins/virtuoso/`) with `marketplace.json` at the repo root pointing to it
  (`"source": "./plugins/virtuoso"`), matching the documented marketplace layout. Previously
  the plugin sat at the repo root (`"source": "."`), so the cloned marketplace directory was
  itself a plugin directory and Claude Code loaded every skill twice — once namespaced
  (`virtuoso:roadmap-review`) and once unprefixed (`roadmap-review`). Internal
  `${CLAUDE_PLUGIN_ROOT}` / vendored-script paths are unaffected (they resolve relative to the
  plugin directory, which moved as one unit). **Install commands are unchanged.**

### Upgrade note

- To clear the duplicate locally, fully reset the marketplace rather than a plain update:
  `/plugin marketplace remove virtuoso-marketplace`, then `/plugin marketplace add gorillabrown/virtuoso`
  and `/plugin install virtuoso@virtuoso-marketplace`. A plain `/plugin update` may leave the old
  root-plugin clone in place.

## v1.1.2 (2026-06-29)

Integration-correctness pass — **Phase 1 of the v1.2.0 integration design**
([docs/virtuoso/specs/2026-06-29-v1.2.0-integration-design.md](docs/virtuoso/specs/2026-06-29-v1.2.0-integration-design.md)).
Closes the lifecycle loop, reconciles conflicting load-bearing rules, and adds a structured
issue-handoff contract.

### Fixed

- **Git ownership reconciled; legacy `git-handoff` no longer mandated.** `pointer-closeout`
  now persists per the project's Git Workflow (Cowork never mutates git; the user or a
  dispatched executor commits; Cowork verifies read-only) instead of invoking the
  LEGACY/MANUAL-ONLY `git-handoff` skill, which disclaimed sprint-closeout use. (BC-1/BC-2)
- **Orchestrator naming unified to `Zeus`.** `zeus.md` no longer calls the orchestrator
  "CLI" (which contradicted the skill body and the README). It is rewritten as a lean,
  project-agnostic protocol — project-specific calibration bands, worktree scripts, absolute
  paths, and SRL/memo references removed; two clearly-marked illustrative blocks retained —
  with a Cowork/CLI ↔ Zeus vocabulary bridge. (BC-3/F17)

### Added

- **Closed the planning loop.** `pointer-closeout` runs a mandatory buffer-depletion check
  after elevating the conveyor belt — if fewer than 5 dispatch-ready specs remain (or the new
  head is a stub), it recommends `/roadmap-review`. The executor (`virtuoso`) is now
  bookended: its close-out names `/pointer-closeout`, and its spec source is `/next-pointer`.
  (BC-4/BC-5)
- **Structured issue-handoff contract (`virtuoso` → `mid-dispatch-decision`).** Every
  stop/hold/block/elevation is rendered in a fixed 7-field format (tl;dr, executive summary,
  evidence, possible causes, likely solutions, confidence 1–10, exported path) and saved as
  `Virtuoso/Issues/Issue.<id>.<date>.md`; `mid-dispatch-decision` now expects that path as
  its primary input. New `Virtuoso/Issues/` workspace directory.

### Notes

Phases 2–4 of the integration design (authoring-modifier wiring, the Ideas + `/reconcile`
skills, governance-sweep roadmap/queue hygiene, and shared-reference de-duplication) ship in
v1.2.0.

## v1.1.1 (2026-06-29)

### Fixed

- **Orchestrator renamed `codex-parent` → `Zeus`** in the `virtuoso` skill, matching the
  `zeus.md` orchestration protocol and the capitalized deity worker roster. The orchestrator
  (the parent agent that owns the plan, integration, decisions, and close-out) now shows as
  `Zeus` in task plans, the routing tree, narration, and the worker-utilization summary.

## v1.1.0 (2026-06-29)

Sprint-queue **v2** workbook support. The roadmap workbook was restructured; Virtuoso's
data engine, skills, and bundled template now match it.

### Changed

- **`sprint-queue.xlsx` v2 structure** — three sheets (`Dashboard`, `DATA.sprint-catalog`,
  `Variables`). The Catalog is a 20-column Excel table (`sprint_catalog`) with five
  formula-driven computed columns (Priority, Done?, PhaseRank, SizeRank, SortKey) that
  auto-rank the conveyor belt; the Dashboard carries a Status-Distribution doughnut chart and
  an auto-ranked "Next Up" queue.
- **`recalc.py` rewritten** — reads the Catalog by **header name** (column-order independent)
  and auto-detects the data sheet, so it is robust to the rename and the added `Notes` column.
  New Dashboard cell map (`B11–B18` pipeline incl. `Superseded`, `B21–B26` effort); LOE points
  span eight sizes (XS 0.5 … XL 20); status vocabulary adds `Superseded`/`Pivot` and matches
  `Completed*`. Validated against real data (reproduces every cached KPI); preserves the chart
  and tables on save.
- **Skills remapped to v2** — `roadmap-status`, `next-pointer`, and `roadmap-review` use the
  new Dashboard cells and the `DATA.sprint-catalog` layout. Buffer health, full-specs-queued,
  and phase progress (no longer Dashboard cells) are computed from the Catalog.
- **Bundled template refreshed** — `sprint-queue.template.xlsx` is the clean v2 workbook
  (chart, tables, and live formulas intact).

### Removed

- **`build_sprint_queue.py`** — the bundled `.xlsx` is the single source of truth for the
  template; the generator and its preflight/test/doc wiring are gone.

### Migration

- `/virtuoso-init` never overwrites an existing `sprint-queue.xlsx`. A project still on the
  old two-sheet workbook keeps it and will mismatch the v2 cell map — recreate it from the new
  template (or re-point your data) to adopt v2. New projects get v2 automatically.

## v1.0.0 (2026-06-29)

First public release. Virtuoso packages a complete Cowork-style governance & dispatch
system — roadmap planning, sprint execution discipline, close-outs, mid-run decisions,
external audits, and documentation hygiene — as a single installable Claude Code plugin,
backed by a self-healing per-project workspace.

### What's included

- **14 skills**, **10 commands**, and a **SessionStart hook**.
  - Execution & planning: `virtuoso`, `roadmap-review`, `roadmap-status`, `next-pointer`.
  - Close-out & decisions: `pointer-closeout`, `mid-dispatch-decision`.
  - Governance & audits: `governance-sweep`, `3rd-party-audit`.
  - Reasoning modifiers: `ultrathink`, `effort-levels`, `adversarial-review`.
  - Utilities: `delayed-start`, `git-handoff` (legacy/manual), `virtuoso-init`.
- **Self-healing `Virtuoso/` workspace** — `Roadmap.md`, `sprint-queue.xlsx`, lessons
  catalog, workflow-reference index, and review/close-out/audit folders, created and healed
  idempotently and never overwritten.
- **Bundled, dependency-light scripts** — `recalc.py` (pure-Python Dashboard KPI recalc,
  no Excel/LibreOffice required) and `virtuoso_preflight.py`.
- **Agent roster** — a dispatchable `agents/` roster (`Aristotle`, `Hercules`, `Hermes`,
  `Hippocrates`, `Plato`, `MarcusAurelius`, `Socrates`, `Pythagoras`, `Archimedes`, `Hesiod`)
  with the shared `AGENT_MEMORY_GUIDE.md`, plus the `zeus` orchestration protocol at
  `skills/virtuoso/references/zeus.md` (read by the virtuoso skill, not dispatched). The
  legacy single-dimension analysis agents were folded into `Plato` / `Hippocrates` /
  `MarcusAurelius` / `Aristotle`; superseded older agents were archived. All agent
  absolute paths were de-hardcoded to `<project-root>/…`.

### Robustness (incorporating learnings from obra/superpowers)

- **Skill bodies no longer depend on `${CLAUDE_PLUGIN_ROOT}`.** That variable resolves only
  inside hooks/MCP, never in skill or command markdown. The SessionStart hook now records
  the plugin's path to `~/.virtuoso/plugin-root`, and preflight vendors the bundled scripts
  into `Virtuoso/scripts/`, so every in-skill script call is workspace-relative and robust.
- **SessionStart hook scoped** to `startup|clear|compact` (was `*`), `async: false`.
- **Authoring fixes from the build:** the `3rd Party Audit SKILL.md` filename normalized;
  `delayed-start` frontmatter added; `pointer-closeout` absolute paths removed; dangling
  `WORKFLOW_REFERENCE.md §` citations repointed to the `effort-levels` / `3rd-party-audit`
  skills (with a generated index in the workspace).
- **Description hygiene:** `next-pointer` and `adversarial-review` descriptions trimmed under
  the 1024-char frontmatter limit, preserving all trigger phrases and manual-invocation
  gating.

### Tooling

- `scripts/validate.py` — structural validator (frontmatter, manifests, no absolute paths,
  no dangling refs, no `${CLAUDE_PLUGIN_ROOT}/` in skill bodies, command↔skill mapping).
- `scripts/bump_version.py` — version sync across manifests (`--check` / `--audit` / bump),
  driven by `.version-bump.json`.
- **GitHub Actions CI** runs the validator, version check, and the Python test suites
  (`recalc`, `virtuoso_preflight`) on every push and PR.

### Install

```
/plugin marketplace add gorillabrown/virtuoso
/plugin install virtuoso@virtuoso-marketplace
/virtuoso-init
```

### Known follow-ups (post-1.0)

- Split the largest skills' heavy reference detail into `references/` for token efficiency.
- Add behavioral/triggering evals (in the spirit of superpowers' eval harness).
- Optional Windows polyglot hook dispatcher for graceful no-op when Python/bash is absent.
- Reassess the Cowork/CLI vocabulary vs. true multi-harness support.
