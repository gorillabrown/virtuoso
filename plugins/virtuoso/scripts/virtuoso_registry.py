#!/usr/bin/env python3
"""Registry and work-register operations for ceremonies.

Query subcommands create nothing and heal nothing as a side effect (item 86).
The commands that write say so explicitly: `snapshot`, `closeout --prepare`,
`create-item` (appends a new item to a LOCAL register), `progress` with a change flag
(the progress band's file, stamped from the clock), `mutation-plan` (opens
durable recovery before a host connector write), `mutation-confirm` (records
the connector result and resolves recovery only on success), `timing`
(appends clock-stamped events to a dispatch's time log in the closeOuts role), and
`move-register --plan --apply` / `--confirm` / `--finish --apply` (the move record, a
local target's rows, and the repointed manifest with its backup and snapshot).

Subcommands:
  roles                     list every registered role and how it resolves
  resolve <role>            print one role's absolute path or external identifier
  overlays [--for PATH]     the project's overlays for shipped skills, agents, references
           [--scaffold]     print an overlay skeleton to stdout (writes nothing)
  policy-set <key> --value-json V   set one policy value (preview; --apply writes)
  provider [--role R]       describe the provider serving a role, and its capabilities
  items [--all]             list work items from the work register
  next                      the next eligible work item
  combine --items ID ...    whether roadmap items combine into one epic run: each
          --workstream W [--from N] [--to M]   live and specified, prerequisites done or
                            in the set, shared files serialized; the serial order,
                            the workstreams, the effort (read-only)
  kpis                      derived metrics, each with its provenance, and pace
                            against every declared deadline
  closeout --item ID --date D   resolve close-out artifact paths (read-only)
  review [--date D]         where a roadmap review writes its records: the prefix,
                            an interrupted review to resume, the previous review
                            (read-only)
  lessons [--open]          the registered lessons and their status (read-only)
          --check PATH      check a spec's Lessons applied (rubric U9), or with
                            --closeout a close-out's Lessons section
          --hygiene         what to merge, retire, tidy, record or repair (governance-sweep)
          --candidates      lessons that have earned promotion or revision
          --record-status ID --status S   append a status record (--apply writes)
          --record-link ID --item ITEM    append a link record (--apply writes)
          --item ITEM       only the lessons recorded from ITEM, and how each is linked
  holding [--open]          the held ad hoc plans awaiting roadmap review (read-only)
          --check PATH      check one held plan's structure and trail
          --next-id         the next provisional item identifier (HB-<n>)
          --record ENTRY --state S   append a trail row (--apply writes)
  questions                 the catfish's question log: its open questions
          --append FILE     check a JSON list of events; --apply writes all, or none
          --due [--date D]  checks due, held questions, and unanswered ones with their age
          --note            the note left before the last sleep, and nothing else
          --coverage ROUND  the domains that round neither asked about nor read for
          --totals          questions by answer, and changes by their latest result
          --check           every line that breaks a rule
          --log PATH        a log outside a project that registers no questionLog
  timing --dispatch ID      a dispatch's time log (Timing.<ID>.jsonl in closeOuts):
          --open|--add --rows-file PATH   the first listing, or rows added mid-run
          --start|--wait|--resume|--end N  row N, stamped by the clock (a write)
          --status          each row's state and measured working minutes
  timing --backfill   the cost of closed time logs that predate dispatch bindings (a write)
  progress [--run R] [--session S]   what the band shows (read-only)
          --run R --plan FILE | --from-spec PATH [--item ID] | --from-charter PATH
                  [--title T] [--colors A,B]   open or resume a run (virtuoso only)
          --run R --milestone ID | --step ID [--label L] --state S   move one item
          --run R --complete --evidence TEXT | --stop REASON   end and archive it
          --clear [--session S]   remove this session's end line
          --check-milestones PATH [--item ID] [--charter]   rubric U11 (read-only)
  repo [--expect PATHS]     read-only repository state and readiness finding
  footprint [--dispatch ID] the disk footprint: worktrees, clones, temp-role scratch and
                            pytest basetemps, each sized and classified (read-only)
          --remove PATH     remove one redundant or regenerable candidate (preview;
                            --apply removes)
          --extract PATH    write a git tree's unique commits and uncommitted work as
                            patches under the temp role (preview; --apply writes)
  deps                      check the project's declared runtime dependencies
  protected                 hash every protected file (immutable-hash verification)
  snapshot --out PATH       capture a timestamped snapshot of the work register
           --import ROWS    build the snapshot from rows a host connector read: the
                            project's mappings applied, subitems kept out, stamped
           --columns PATH   with a connector's raw items page as ROWS: the board's
                            column list; prints [DRIFT] per unmatched column
  recovery                  list unresolved partial-failure recovery records
  record-completion         append the terminal record and close the item in a LOCAL
                            register, in order, then verify (preview; --apply writes)
           --ledger-only    EXTERNAL register: append and verify the terminal record
                            only; the mutation handshake closes the item
  create-item               bring a new item into a LOCAL register (a write)
  epic-row --packet P       put an epic run on the belt as one row: the epic row, with
                            the combination's members nested under it (preview;
                            --apply writes a LOCAL register, or emits the handshake)
  mutation-plan            emit a revision-aware host connector instruction
                            (operations: set-status, store-spec-link,
                            record-completion, create-item)
  mutation-confirm          durably record the host connector result (succeeded,
                            failed, or partial --written FIELDS)
  mutation-abandon          resolve a plan that will not be executed, with --reason
  move-register --to T --mappings FILE   move the work register to another tool or
                            file (T: <scheme>:<id>, csv, markdown, xlsx, or a path): the
                            open items it would create and the finished items that stay
                            in the ledger only (preview; writes nothing)
           --plan [--apply]  the move record, every open item pending, and one create
                            instruction per item (a local target: its rows, written)
           --confirm ID --provider-id P --recovery-id R   one item created, read back
           --finish --recovery-id R [--snapshot ROWS] [--apply]   compare the new
                            register with the record; on a match, back up the manifest
                            and repoint it, write the snapshot, resolve the record

Exit codes: 0 ok; 3 the query could not be answered (unregistered role, missing
provider, malformed configuration) — always with a message naming the fix.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.governance import (  # noqa: E402
    backup as backup_mod, combine as combine_mod, epicrow as epicrow_mod,
    holding as holding_mod,
    learning as learning_mod,
    footprint as footprint_mod, lessons as lessons_mod, move as move_mod,
    overlays as overlays_mod,
    policy as policy_mod, providers,
    registry as registry_mod, repair as repair_mod, schema, structure as structure_mod,
    textio, timing as timing_mod,
)
from tools.governance.errors import CapabilityError, GovernanceError, RoleNotRegistered  # noqa: E402
from tools.governance import dependencies, integrity, repostate  # noqa: E402
from tools.governance import guards as guards_mod, session as session_mod  # noqa: E402
from tools.governance.providers import (  # noqa: E402
    base as provider_base, kpi, ledger as ledger_mod, mapping as provider_mapping, recovery,
    snapshot_provider,
)

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EXIT_OK = 0
EXIT_UNANSWERABLE = 3

#: The planned mutations an external register accepts through the handshake.
MUTATION_OPERATIONS = ("set-status", "store-spec-link", "record-completion", "create-item")


def _load(root: str) -> registry_mod.Registry:
    return registry_mod.load(root)


def _emit(payload, as_json: bool, renderer=None) -> int:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    elif renderer is not None:
        print(renderer())
    else:
        print(payload)
    return EXIT_OK


def cmd_roles(args) -> int:
    reg = _load(args.root)
    rows = providers.describe_all(reg, actor=args.actor)
    if args.as_json:
        return _emit({"roles": rows, "schemaVersion": reg.schema_version}, True)
    width = max((len(r["role"]) for r in rows), default=4)
    for row in rows:
        print("%-*s  %-10s %-10s %-11s %-9s %s"
              % (width, row["role"], row["provider"], row["authority"],
                 row["mutability"], row["presence"], row["target"]))
    return EXIT_OK


def cmd_resolve(args) -> int:
    reg = _load(args.root)
    print(reg.resolve(args.role))
    return EXIT_OK


def _write_bytes_to_stdout(content: str) -> None:
    """Write ``content`` to stdout as UTF-8, whatever the console's encoding is.

    The documented workflow is ``... --scaffold --for <path> > <path>``, so this
    stdout is a file the plugin will later read back. A Windows console defaults
    to a legacy code page, and the text layer would then encode the scaffold's
    own punctuation into bytes no reader can decode -- the operator saves a
    correct overlay and is told the section does not exist.
    """
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is None:              # a replaced stdout (capture); text is all there is
        sys.stdout.write(content)
        return
    sys.stdout.flush()
    buffer.write(content.encode("utf-8"))
    buffer.flush()


def cmd_overlays(args) -> int:
    """Resolve the project's overlays for shipped skills and agents. Read-only.

    Always answers. An unregistered role, an absent directory, and no matching file
    are three different messages and all of them are a result — printing nothing
    would be indistinguishable from "everything is applied".
    """
    reg = _load(args.root)
    status = overlays_mod.audit(reg, PLUGIN_ROOT)

    if args.scaffold:
        if args.for_path:
            mirror = overlays_mod.mirror_path(args.for_path)
            # Prefer the seeded skeleton when the audit already knows what this file
            # is missing, so --for and the full plan never disagree about one path.
            seeded = dict(overlays_mod.scaffold_plan(reg, status))
            content = (seeded.get(mirror) or overlays_mod.scaffold(reg, mirror)) if mirror else ""
            if not content:
                print("--for %r is not a shipped file that may carry an overlay"
                      % args.for_path, file=sys.stderr)
                return EXIT_UNANSWERABLE
            # Exactly the file's content, so `... > <path>` is the whole write.
            _write_bytes_to_stdout(content)
            return EXIT_OK
        plan = overlays_mod.scaffold_plan(reg, status)
        if not plan:
            print("nothing to scaffold (%s)" % status.line())
            print("Every declared identifier already has a body. Use --for <path> to "
                  "scaffold an overlay for a specific shipped file.")
            return EXIT_OK
        root = status.root or "<overlays>"
        for mirror, content in plan:
            # Named, not written: re-run with --for <mirror> and redirect.
            print("# ==== %s ====" % os.path.join(root, *mirror.split("/")))
            _write_bytes_to_stdout(content)
            print()
        return EXIT_OK

    if args.for_path:
        mirror = overlays_mod.mirror_path(args.for_path)
        if not mirror:
            print("--for %r is not a usable mirror path: give a path relative to the plugin "
                  "root, such as skills/<skill>/SKILL.md or agents/<Agent>.md"
                  % args.for_path, file=sys.stderr)
            return EXIT_UNANSWERABLE
        overlay = overlays_mod.find(reg, PLUGIN_ROOT, mirror)
        payload = {"mirror": mirror, "overlay": overlay.as_dict() if overlay else None,
                   "safetyFloor": list(overlays_mod.SAFETY_FLOOR), "line": status.line()}
        if args.as_json:
            return _emit(payload, True)
        if overlay is None:
            print("no overlay for %s (%s)" % (mirror, status.line()))
            return EXIT_OK
        print(overlay.path)
        return EXIT_OK

    if args.as_json:
        return _emit(status.as_dict(), True)

    print(status.line())
    for overlay in status.overlays:
        print("  %-10s %s" % ("applies" if overlay.mirrors_shipped_file else "inert",
                              overlay.mirror))
    for finding in status.findings:
        print("  [%s] %s" % (finding.severity, finding.message))
    if status.applied:
        print("\nan overlay may not loosen these shared-contract rules: %s"
              % ", ".join(overlays_mod.SAFETY_FLOOR))
    return EXIT_OK


def cmd_provider(args) -> int:
    reg = _load(args.root)
    selection = (providers.work_register(reg, actor=args.actor) if args.role == "workRegister"
                 else providers.for_role(reg, args.role, actor=args.actor))
    return _emit(selection.as_dict(), args.as_json,
                 lambda: json.dumps(selection.as_dict(), indent=2, ensure_ascii=True))


def cmd_items(args) -> int:
    reg = _load(args.root)
    selection = providers.work_register(reg, actor=args.actor)
    snap = selection.provider.snapshot()
    items = snap.items if args.all else [i for i in snap.items if not i.is_terminal]
    payload = {"items": [i.as_dict() for i in items], "provenance": snap.provenance(),
               "selection": selection.as_dict()}
    if args.as_json:
        return _emit(payload, True)
    for item in items:
        print("%-4s %-12s %-10s %-9s %s"
              % (item.sequence if item.sequence is not None else "-", item.id,
                 item.status, item.written_status or "-", item.title))
    if snap.stale:
        print("\n[STALE] %s" % snap.stale_reason)
    print("\nsource: %s via %s, snapshot %s"
          % (snap.source, snap.provider, snap.taken_at))
    return EXIT_OK


def _active_charters(reg) -> tuple[dict, str]:
    """``({item id: packet}, where)`` for the active epic charters in the registered
    ``epics`` role; no role means no packet can claim an item."""
    try:
        epics = reg.resolve("epics")
    except RoleNotRegistered:
        return {}, "no epics role is registered; no packet can claim an item"
    return (combine_mod.active_charters(epics),
            os.path.relpath(epics, reg.root).replace(os.sep, "/"))


def _epic_members(reg) -> dict:
    """``{member: epic row}`` from every combination charter in the ``epics`` role."""
    try:
        return combine_mod.epic_members(reg.resolve("epics"))
    except RoleNotRegistered:
        return {}


def cmd_next(args) -> int:
    reg = _load(args.root)
    selection = providers.work_register(reg, actor=args.actor)
    item = selection.provider.next_eligible()
    in_flight = selection.provider.in_flight()
    missing = selection.provider.missing_prerequisites()
    snap = selection.provider.snapshot()
    payload = {"item": item.as_dict() if item else None,
               "inFlight": [i.as_dict() for i in in_flight],
               "missingPrerequisites": missing,
               "provenance": snap.provenance(), "selection": selection.as_dict()}
    claimed, epics_dir = _active_charters(reg)
    packet = claimed.get(item.id, "") if item else ""
    launch = "%s/%s/launch.md" % (epics_dir, packet) if packet else ""
    if packet:
        payload["inEpicPacket"] = packet
        payload["epicLaunch"] = launch
    if args.as_json:
        return _emit(payload, True)
    for flight in in_flight:
        print("  in flight:     %s — %s" % (flight.id, flight.title or "(untitled)"))
    if item is None:
        print("no eligible item: every active item is blocked or waiting on a prerequisite")
        _print_missing_prerequisites(missing)
        return EXIT_OK
    print("%s — %s" % (item.title or "(untitled)", item.id))
    if packet:
        print("  in epic run:   %s — dispatch the epic from its packet: the kickoff is the "
              "prompt in %s, never a dispatch of one item on its own" % (packet, launch))
    print("  sequence:      %s" % (item.sequence if item.sequence is not None else "unsequenced"))
    print("  status:        %s (%s)" % (item.status, item.raw_status or "—"))
    print("  specification: %s" % (item.written_status or "unknown"))
    print("  prerequisites: %s" % (", ".join(item.prerequisites) or "none"))
    print("  effort:        %s" % (item.effort or "unrecorded"))
    if "effort_hours" in snap.fields:
        print("  hours:         %s" % (item.effort_hours or "unrecorded"))
    _print_missing_prerequisites(missing)
    if snap.stale:
        print("\n[STALE] %s. Refresh the snapshot before naming this the head: read the "
              "register with the host's connector, then `snapshot --import <rows>`."
              % snap.stale_reason)
    print("\nsource: %s via %s, snapshot %s" % (snap.source, snap.provider, snap.taken_at))
    return EXIT_OK


def _print_missing_prerequisites(missing: dict) -> None:
    for item_id, gone in missing.items():
        for prerequisite in gone:
            print("  missing prerequisite: %s (named by %s) — not in the register; check "
                  "the terminal ledger" % (prerequisite, item_id))


def cmd_changes(args) -> int:
    """The change ledger: list it, record a change made by hand, or record an undo.
    Writes preview unless ``--apply``; only an actor the changeLedger role allows writes."""
    from tools.governance import changes as changes_mod
    reg = _load(args.root)
    path = changes_mod.path_for(reg)
    if path is None:
        raise GovernanceError(
            "no `changeLedger` role is registered, so no change is recorded and every "
            "`results` figure is not computable. Register one in %s: %s"
            % (schema.MANIFEST_RELPATH, _CHANGES_ENTRY))
    skipped = []
    lines = changes_mod.load(path, skipped)
    if not (args.record or args.undo):
        in_force = changes_mod.in_force(lines)
        payload = {"ledger": os.path.relpath(path, args.root).replace(os.sep, "/"),
                   "changes": lines, "inForce": sorted(c["id"] for c in in_force.values()),
                   "skipped": skipped}
        return _emit(payload, args.as_json, lambda: "\n".join(
            ["%s  %s  %-14s %-24s %s -> %s%s" % (
                l["id"], l.get("effectiveFrom", ""), l.get("kind", ""), l.get("subject", ""),
                json.dumps(l.get("from")), json.dumps(l.get("to")),
                "   in force" if l["id"] in payload["inForce"] else "") for l in lines]
            or ["no change recorded yet in %s" % payload["ledger"]]))
    actor = args.actor or ""
    if not actor or not reg.writable(changes_mod.ROLE, actor):
        raise GovernanceError("%s may not write the changeLedger role (allowedWriters in %s)"
                              % (actor or "(no --actor)", schema.MANIFEST_RELPATH))
    if args.undo:
        target = changes_mod.find(lines, args.undo)
        if target is None or target.get("action") != "apply":
            raise GovernanceError("%s is not a recorded change to undo" % args.undo)
        if target["id"] not in {c["id"] for c in changes_mod.in_force(lines).values()}:
            raise GovernanceError("%s is not in force, so there is nothing to undo" % args.undo)
        entry = dict(changes_mod.line(target.get("kind", "manual"), target.get("subject", ""),
                                      target.get("to"), target.get("from"), actor,
                                      action="undo", note=args.note), undoes=target["id"])
    else:
        if not args.subject:
            raise GovernanceError("--record needs --subject: what changed")
        entry = changes_mod.line(args.kind, args.subject,
                                 _json_value(args.from_json, "--from-json") if args.from_json
                                 else None,
                                 _json_value(args.to_json, "--to-json") if args.to_json
                                 else None, actor, note=args.note,
                                 scope={"hosts": list(args.host or []), "agents": []})
    if not args.apply:
        return _emit({"preview": entry, "ledger": path}, args.as_json, lambda: (
            "preview — append to %s (run again with --apply):\n%s"
            % (path, json.dumps(entry, indent=2, ensure_ascii=True))))
    blocked = changes_mod.ready(reg)
    if blocked:
        raise GovernanceError(blocked)
    written = changes_mod.append(path, entry)
    return _emit(written, args.as_json, lambda: "recorded %s: %s %s" % (
        written["id"], written["action"], written["subject"]))


def cmd_results(args) -> int:
    """Did a change work? Its runs after against its runs before, with the sample it
    still needs, the trade-offs and the confounders. Read-only."""
    from tools.governance import changes as changes_mod, cost as cost_mod, results as results_mod
    reg = _load(args.root)
    path = changes_mod.path_for(reg)
    if path is None:
        raise GovernanceError(
            "no `changeLedger` role is registered, so no change has a date to split the work "
            "at and every `results` figure is not computable. Register one in %s: %s"
            % (schema.MANIFEST_RELPATH, _CHANGES_ENTRY))
    lines = changes_mod.load(path)
    chosen = [l for l in lines if l.get("action") == "apply"]
    if args.change:
        chosen = [l for l in chosen if l.get("id") == args.change]
        if not chosen:
            raise GovernanceError("%s is not a recorded change" % args.change)
    project_policy = policy_mod.load(reg.policy)
    unit = cost_mod.units(reg.policy if isinstance(reg.policy, dict) else None)
    records = results_mod.dispatch_facts(reg.resolve("closeOuts"),
                                         since=_results_since(chosen))
    found = [results_mod.judge(change, records, lines, unit=unit,
                               minimum=project_policy.get("results.minimum"),
                               no_effect=project_policy.get("results.noEffect", 0.10))
             for change in chosen]
    payload = {"results": found, "units": unit}
    return _emit(payload, args.as_json, lambda: results_mod.render(found, unit, why=args.why))


def _role_entry(role: str, path: str = "<file>.jsonl") -> str:
    """The manifest entry a project adds to register ``role``, from the role's defaults, so
    the message cannot fall behind them."""
    return '"%s": ' % role + json.dumps(dict([("path", path)] + [
        (key, schema.DEFAULT_ROLES[role][key])
        for key in ("provider", "authority", "mutability", "owner", "allowedWriters")]))


_QUESTIONS_ENTRY = _role_entry("questionLog")


def _question_log(args) -> tuple[str, str, registry_mod.Registry]:
    """The project, its question log and its registry. An unregistered project's log is a
    file outside it, named with ``--log``."""
    from tools.governance import questions as questions_mod
    if not os.path.isdir(args.root):
        raise GovernanceError("there is no folder %s to watch" % args.root)
    root = questions_mod.project_root(args.root)
    reg = _load(root)
    registered = questions_mod.ROLE in reg.roles
    if args.log is not None:
        if not args.log.strip():
            raise GovernanceError("--log names no file")
        path = questions_mod.plain(args.log)
        if registered:
            raise GovernanceError("this project keeps its question log at %s (the questionLog "
                                  "role): leave out --log" % reg.resolve(questions_mod.ROLE))
        home = root if questions_mod.inside(path, root) else questions_mod.project_of(path)
        if home:
            raise GovernanceError(
                "%s is inside the project %s, which didn't ask for a log here: name a file "
                "outside every project, or register the `questionLog` role in %s: %s"
                % (path, home, schema.MANIFEST_RELPATH, _QUESTIONS_ENTRY))
        return root, path, reg
    if not registered:
        raise GovernanceError(
            "no `questionLog` role is registered. Name a log outside this project with --log "
            "PATH, or register the role in %s: %s" % (schema.MANIFEST_RELPATH, _QUESTIONS_ENTRY))
    return root, reg.resolve(questions_mod.ROLE), reg


def cmd_questions(args) -> int:
    """The catfish's question log. Only the catfish writes it, only with ``--append
    --apply``, and every event is checked before any is written."""
    for name in ("append", "coverage", "date"):
        if getattr(args, name) is not None and not getattr(args, name).strip():
            raise GovernanceError("--%s was given nothing" % name)
    try:
        return _questions(args)
    except OSError as exc:                             # never exit 1: nothing was judged
        raise GovernanceError("the question log can't be used right now: %s" % exc)


def _questions(args) -> int:
    from tools.governance import questions as questions_mod
    root, path, reg = _question_log(args)
    skipped: list[str] = []
    if args.append is not None:
        actor = args.actor or ""
        allowed = actor == questions_mod.WRITER if args.log is not None else \
            reg.writable(questions_mod.ROLE, actor)
        if not allowed:
            raise GovernanceError("%s may not write the question log: its writer is %s"
                                  % (actor or "(no --actor)", questions_mod.WRITER))
        with open(args.append, encoding="utf-8-sig") as handle:
            try:
                events = json.load(handle)
            except ValueError as exc:
                raise GovernanceError("%s is not JSON: %s" % (args.append, exc))
        if not isinstance(events, list) or not events:
            raise GovernanceError("%s must hold a JSON list with at least one event"
                                  % args.append)
        questions_mod.state(questions_mod.load(path, skipped), skipped)
        for note in skipped:
            print("skipped: %s" % note, file=sys.stderr)
        entries, problems = questions_mod.append_all(path, events, root, apply=args.apply,
                                                      written_from=args.append)
        payload = {"log": path, "written": bool(args.apply and entries), "events": entries,
                   "problems": problems}
        if problems:
            _emit(payload, args.as_json, lambda: "refused, nothing written:\n"
                  + questions_mod.render_problems(problems))
            return EXIT_CHECK_FAILED
        return _emit(payload, args.as_json, lambda: "%s %s:\n%s" % (
            "wrote to" if args.apply else "preview, run again with --apply to write to", path,
            "\n".join("  %-9s %s" % (e["event"], e.get("id", "")) for e in entries)))
    if args.check:
        if not os.path.isfile(path):
            raise GovernanceError("there is no question log at %s to check" % path)
        problems = questions_mod.verify(path, root, skipped)
        _emit({"log": path, "problems": problems, "skipped": skipped}, args.as_json,
              lambda: "\n".join(skipped + [questions_mod.render_problems(problems)]
                                if problems or skipped else ["every line follows the rules"]))
        wrong = skipped or any(p["severity"] == "error" for p in problems)
        return EXIT_CHECK_FAILED if wrong else EXIT_OK
    lines = questions_mod.load(path, skipped)
    # The note is opened before the log, so nothing about a question may show beside it.
    questions = {} if args.note else questions_mod.state(lines, skipped)
    for note in skipped:
        print("skipped: %s" % note, file=sys.stderr)
    if not os.path.isfile(path):
        print("note: there is no question log at %s yet" % path, file=sys.stderr)
    if args.note:
        note = questions_mod.latest_note(lines)
        return _emit(note, args.as_json, lambda: questions_mod.render_note(note))
    if args.coverage is not None:
        missing = questions_mod.coverage(lines, args.coverage)
        _emit({"round": args.coverage, "missing": missing}, args.as_json, lambda: "\n".join(
            "%2d %s: no question and nothing read" % (n, questions_mod.DOMAINS[n - 1])
            for n in missing) or "every domain was asked about, read for or left out on purpose")
        return EXIT_CHECK_FAILED if missing else EXIT_OK
    now = questions_mod.timing.now()
    day = now.astimezone().date()
    if args.date is not None:
        day = questions_mod.iso_date(args.date)
        if day is None:
            raise GovernanceError("--date is a date like 2026-12-31, not %s" % args.date)
    if args.due:
        found = questions_mod.due(questions, now, day)
        return _emit(found, args.as_json, lambda: questions_mod.render_due(found))
    if args.totals:
        counts = questions_mod.totals(questions, day)
        return _emit(counts, args.as_json, lambda: questions_mod.render_totals(counts))
    waiting = [q for q in questions.values()
               if q["state"] in (questions_mod.HELD, questions_mod.OPEN)]
    return _emit({"log": path, "questions": waiting}, args.as_json,
                 lambda: questions_mod.render_open(questions))


_CHANGES_ENTRY = _role_entry("changeLedger")


def cmd_guards(args) -> int:
    """A dispatch's cost guards: the receipts its sessions kept, what it tried and dropped
    (``--tried``, for the issue document, epic state and git hand-off), and — for
    ``dispatch-closeout`` — copying the receipts into the ``guardLog`` role (``--copy``;
    preview unless ``--apply``)."""
    from tools.governance import guards as guards_mod
    if args.context:
        found = guards_mod.context_now(args.dispatch, args.model or "")
        if not found["computable"]:
            return _emit(found, args.as_json, lambda: "not computable (missing: %s)"
                         % "; ".join(found["missing"]))
        reload = found.get("reload")
        return _emit(found, args.as_json, lambda: "%s: context %s tokens on %s (measured, %s)%s"
                     % (args.dispatch, found["tokens"], found["model"], found["at"],
                        "; switching to %s rewrites it: ~%s (estimated)" % (
                            reload["model"], reload["text"]) if reload else ""))
    if args.tried:
        found = guards_mod.tried_and_failed(args.dispatch)
        return _emit(found, args.as_json, lambda: "\n".join(
            ["Tried and failed (%s):" % args.dispatch]
            + (["- %s" % d for d in found["dropped"]] or ["- nothing recorded"])
            if found["computable"] else
            ["not computable (missing: %s)" % "; ".join(found["missing"])]))
    found = guards_mod.dispatch_receipts(args.dispatch)
    held = [r for r in found if r.get("event") == "hold"]
    payload = {"dispatch": args.dispatch, "receipts": found, "holds": len(held),
               "kept": sum(1 for r in held if r.get("kept"))}
    if not args.copy:
        return _emit(payload, args.as_json, lambda: "%s: %d hold(s), %d kept (never sent again)"
                     % (args.dispatch, payload["holds"], payload["kept"]))
    reg = _load(args.root)
    actor = args.actor or ""
    try:
        path = reg.resolve("guardLog")
    except RoleNotRegistered:
        raise GovernanceError("no `guardLog` role is registered, so this dispatch's guard "
                              "figures are not computable in the project. Register one in %s: "
                              "%s" % (schema.MANIFEST_RELPATH, _GUARD_LOG_ENTRY))
    if not reg.writable("guardLog", actor):
        raise GovernanceError("%s may not write the guardLog role (allowedWriters in %s)"
                              % (actor or "(no --actor)", schema.MANIFEST_RELPATH))
    have = set()
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            have = {line.strip() for line in handle}
    new = [json.dumps(dict(r, dispatch=args.dispatch), ensure_ascii=True, sort_keys=True)
           for r in found]
    new = [line for line in new if line not in have]  # copying twice adds nothing
    if not args.apply:
        return _emit(dict(payload, toCopy=len(new)), args.as_json, lambda: (
            "preview — append %d receipt(s) to %s (run again with --apply)" % (len(new), path)))
    if new:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("\n".join(new) + "\n")
    return _emit(dict(payload, copied=len(new)), args.as_json,
                 lambda: "copied %d receipt(s) into %s" % (len(new), path))


_GUARD_LOG_ENTRY = _role_entry("guardLog")


def cmd_progress(args) -> int:
    """The progress band: the milestones and steps of the dispatch or epic a session runs.

    The band's files live in the user's own state folder, never in a working tree, and no
    mode reads or writes the registry. Only the ``virtuoso`` skill feeds a run:
    ``--plan``/``--from-spec``/``--from-charter`` open or resume it from its plan,
    ``--milestone`` and ``--step`` move one item, ``--complete`` and ``--stop`` end and archive
    it. ``--clear`` removes this session's end line. ``--check-milestones`` reads a plan's
    milestones (rubric U11). With no mode, prints what a run or every running run shows.
    """
    from tools.governance import progress as progress_mod
    if args.check_milestones:
        return _progress_check(args)
    if args.clear:
        return _progress_clear(args)
    feeds = [name for name, value in (
        ("--plan", args.plan), ("--from-spec", args.from_spec),
        ("--from-charter", args.from_charter), ("--milestone", args.milestone),
        ("--step", args.step), ("--complete", args.complete),
        ("--stop", args.stop is not None)) if value]
    if not feeds:
        return _progress_read(args)
    if len(feeds) > 1:
        raise GovernanceError("one change at a time: %s" % ", ".join(feeds))
    if not args.run:
        raise GovernanceError("%s needs --run <dispatch or epic id>" % feeds[0])
    if (args.actor or "") != "virtuoso":
        raise CapabilityError("only the virtuoso skill feeds the progress band "
                              "(--actor virtuoso); got %s" % (args.actor or "no --actor"))
    root = os.path.abspath(args.root or ".")
    moment = progress_mod.now()
    try:
        abandoned = progress_mod.abandon_stale(moment)
        if feeds[0] in ("--plan", "--from-spec", "--from-charter"):
            colors = [c.strip() for c in args.colors.split(",")] if args.colors else None
            if colors is not None and len(colors) != 2:
                raise GovernanceError("--colors takes two colour names: <first>,<second>")
            outcome = progress_mod.open_run(args.run, args.title or "", _progress_plan(args),
                                            root, moment, colors,
                                            "epic" if args.from_charter else "dispatch")
            subject = args.run
        elif args.milestone:
            outcome = progress_mod.set_milestone(args.run, args.milestone, _state(args), root,
                                                 moment, args.label or "")
            subject = "%s milestone %s" % (args.run, args.milestone)
        elif args.step:
            outcome = progress_mod.set_step(args.run, args.step, _state(args), root, moment,
                                            args.label or "")
            subject = "%s step %s" % (args.run, args.step)
        elif args.complete:
            outcome = progress_mod.end_run(args.run, "complete", root, moment,
                                           evidence=args.evidence or "")["state"]
            subject = args.run
        else:
            outcome = progress_mod.end_run(args.run, "stopped", root, moment,
                                           reason=args.stop)["state"]
            subject = args.run
    except progress_mod.ProgressError as exc:
        raise GovernanceError(str(exc))
    payload = {"subject": subject, "outcome": outcome, "abandoned": abandoned}
    return _emit(payload, args.as_json, lambda: "%s %s%s" % (
        subject, outcome, " (archived abandoned: %s)" % ", ".join(abandoned) if abandoned else ""))


def _state(args) -> str:
    from tools.governance import progress as progress_mod
    if args.state not in progress_mod.STATES:
        raise GovernanceError("--state is one of %s" % ", ".join(progress_mod.STATES))
    return args.state


def _progress_plan(args):
    """The milestones a run opens with: a plan file the skill wrote (derived at kickoff when
    the specification has none), a specification's, or an epic charter's."""
    from tools.governance import milestones as milestones_mod
    where = lambda p: p if os.path.isabs(p) else os.path.join(args.root or ".", p)
    if args.plan:
        try:
            with open(where(args.plan), encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError) as exc:
            raise GovernanceError("cannot read %s: %s" % (args.plan, exc))
        return data.get("milestones") if isinstance(data, dict) else data
    path = args.from_spec or args.from_charter
    text = textio.read_text(where(path))
    if text is None:
        raise GovernanceError("cannot read %s" % path)
    if args.from_spec:
        return milestones_mod.from_spec(text, args.item or "")
    return milestones_mod.from_charter(text)


def _progress_read(args) -> int:
    """What a run shows (``--run``), or what every running run and this session show."""
    from tools.governance import progress as progress_mod
    moment = progress_mod.now()
    shown = {}
    try:
        if args.session:
            state, doc = progress_mod.session_run(args.session)
            if doc:
                shown[doc["run"]["id"]] = dict(progress_mod.summary(doc, moment, state == "ended",
                                                                    args.width),
                                               state=state)
        else:
            folder = os.path.join(progress_mod.store_dir(), "runs")
            names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
            for name in names:
                if name.endswith(".json"):
                    doc = progress_mod.read(os.path.join(folder, name))
                    if isinstance(doc, dict) and (not args.run or doc["run"]["id"] == args.run):
                        shown[doc["run"]["id"]] = dict(progress_mod.summary(doc, moment,
                                                                            width=args.width),
                                                       state="running")
            if args.run and args.run not in shown:
                doc = progress_mod.read(progress_mod.archive_path(args.run))
                if isinstance(doc, dict):
                    shown[args.run] = dict(progress_mod.summary(doc, moment, True), state="ended")
    except (ValueError, OSError, progress_mod.ProgressError) as exc:
        raise GovernanceError("the progress store cannot be read: %s" % exc)
    return _emit({"store": progress_mod.store_dir(), "runs": shown}, args.as_json, lambda: (
        "\n".join("%s\n  %s" % (rid, r["end"]) if "end" in r else
                  "%s\n  %s\n  %s" % (rid, r["line1"], r["line2"])
                  for rid, r in shown.items()) or "no run is being tracked"))


def _progress_clear(args) -> int:
    """Remove a session's end line. Run from a Claude Code session, the plugin's hook clears
    that session's line as the command runs (the hook knows the session; the command cannot),
    so this only reports it; ``--session`` clears the one named."""
    from tools.governance import progress as progress_mod
    moment = progress_mod.now()
    if args.session:
        try:
            cleared = progress_mod.clear_session(args.session, moment)
        except progress_mod.ProgressError as exc:
            raise GovernanceError(str(exc))
        return _emit({"session": args.session, "cleared": cleared}, args.as_json, lambda: (
            "cleared the end line of session %s" % args.session if cleared
            else "session %s has no end line to clear" % args.session))
    return _emit({"session": None, "cleared": "by the hook"}, args.as_json, lambda: (
        "the plugin's hook clears this session's end line as the command runs; a session "
        "still running its run keeps it. Outside a hooked session, pass --session <id>"))


def _progress_check(args) -> int:
    """Read-only (rubric U11): the milestones a specification or charter carries, or what
    is missing or wrong in them. Exit 0 prints them; a refusal names the fix."""
    from tools.governance import milestones as milestones_mod
    path = args.check_milestones
    text = textio.read_text(path if os.path.isabs(path) else os.path.join(args.root or ".", path))
    if text is None:
        raise GovernanceError("cannot read %s" % path)
    found = (milestones_mod.from_charter(text) if args.charter
             else milestones_mod.from_spec(text, args.item or ""))
    return _emit({"milestones": found}, args.as_json, lambda: "\n".join(
        "%s — %s (%d step%s): %s" % (m["id"], m["name"], len(m["steps"]),
                                    "" if len(m["steps"]) == 1 else "s", m["doneWhen"])
        for m in found))


def cmd_cost(args) -> int:
    """What dispatches cost, in tokens and dollars at API prices. Read-only: transcripts
    are found through dispatch bindings, never guessed; a figure that cannot be found is
    *not computable*, naming what is missing."""
    from tools.governance import cost as cost_mod, costreport
    reg = _load(args.root)
    unit = cost_mod.units(reg.policy if isinstance(reg.policy, dict) else None)
    directory = reg.resolve("closeOuts")
    if args.dispatch:
        report = costreport.dispatch_cost(directory, args.dispatch)
        report["units"] = unit
        return _emit(report, args.as_json,
                     lambda: costreport.render_dispatch(report, unit, why=args.why))
    if args.last < 1:
        print("error: --last is a count of dispatches, 1 or more", file=sys.stderr)
        return 2
    report = costreport.recent(directory, args.last, unit=unit)
    report["units"] = unit
    return _emit(report, args.as_json,
                 lambda: costreport.render_recent(report, unit, why=args.why))


def cmd_kpis(args) -> int:
    reg = _load(args.root)
    project_policy = policy_mod.load(reg.policy)
    selection = providers.work_register(reg, actor=args.actor)
    snap = selection.provider.snapshot()
    metrics = kpi.compute(
        snap,
        effort_scale=project_policy.get("roadmap.effortScale"),
        dispatch_buffer=project_policy.dispatch_buffer,
        spec_ready=_spec_ready(reg, project_policy),
        effort_basis=project_policy.effort_basis,
        max_item_hours=project_policy.max_item_hours,
    )
    metrics.pace, metrics.invalid_deadlines = providers.pace_for(reg, snap)
    metrics.learning, metrics.learning_provenance = _learning_metrics(reg, project_policy)
    applied = _applied(reg, project_policy)
    payload = dict(metrics.as_dict(), applied=applied)
    return _emit(payload, args.as_json, lambda: metrics.render(why=args.why) + (
        "\n\napplied — changes in force, with their verdict so far\n" + "\n".join(
            "  %s  %-24s %s" % (a["change"], a["subject"], a["verdict"]) for a in applied)
        if applied else ""))


def _results_since(changes_list):
    """The earliest moment any of these changes' baselines can reach: 30 days before the
    oldest. Logs that ended before it are never read."""
    import datetime as _dt
    from tools.governance import results as results_mod
    moments = [results_mod._moment(str(c.get("effectiveFrom") or c.get("at")))
               for c in changes_list]
    moments = [m for m in moments if m]
    return min(moments) - _dt.timedelta(days=30) if moments else None


def _applied(reg, project_policy) -> list[dict]:
    """Every change in force and its ``results`` verdict so far: a finding or lesson with
    a change in force leaves the open lists for this block. Empty without a ledger."""
    from tools.governance import changes as changes_mod, cost as cost_mod, results as results_mod
    path = changes_mod.path_for(reg)
    if path is None:
        return []
    lines = changes_mod.load(path)
    in_force = [c for c in changes_mod.in_force(lines).values()
                if c.get("kind") != "plugin-version"]
    if not in_force:
        return []
    try:
        records = results_mod.dispatch_facts(reg.resolve("closeOuts"),
                                             since=_results_since(in_force))
    except RoleNotRegistered:
        records = []
    except Exception:                                 # kpis never breaks on a cost read
        records = []
    unit = cost_mod.units(reg.policy if isinstance(reg.policy, dict) else None)
    return [{"change": c["id"], "subject": c.get("subject"), "kind": c.get("kind"),
             "verdict": results_mod.judge(
                 c, records, lines, unit=unit,
                 minimum=project_policy.get("results.minimum"),
                 no_effect=project_policy.get("results.noEffect", 0.10))["verdict"]}
            for c in in_force]


#: Rubric checks whose gap a gate closes itself, by adding what is missing (U10: the task
#: list, references/task-rows.md; U11: the milestones, which the virtuoso skill can also
#: derive at kickoff). A closable gap never makes a written specification unready, so the
#: buffer judges U9 alone; a check taken out of here counts against it.
CLOSABLE_CHECKS = ("U10", "U11")


def _task_list_ready(text: str, item: str = "") -> bool:
    """U10, unless it is closable: the specification's task list parses."""
    if "U10" in CLOSABLE_CHECKS:
        return True
    try:
        timing_mod.spec_rows(text, item)
    except GovernanceError:
        return False
    return True


def _spec_ready(reg, project_policy):
    """A judge of whether an item's specification passes U9, for the buffer figure —
    or the reason no judge is possible here. U10's gap is closable and never counts."""
    prefix = project_policy.lesson_prefix
    try:
        lessons_path = reg.resolve("lessons")
    except RoleNotRegistered:
        return "a registered lessons role (U9 checks specifications against it)"
    recorded = lessons_mod.parse(textio.read_text(lessons_path) or "", prefix)
    storage = str(project_policy.get("roadmap.specStorage", "inline"))
    if storage == "external":
        return "specifications in a readable store (policy.roadmap.specStorage is external)"
    if storage == "inline":
        try:
            roadmap = textio.read_text(reg.resolve("roadmap")) or ""
        except RoleNotRegistered:
            return "a registered roadmap holding the specifications"

        def judge(item):
            result = lessons_mod.check(roadmap, recorded, prefix, item=item.id)
            if any(f["code"] == lessons_mod.ITEM_MISSING for f in result.findings):
                return None
            return result.passed and _task_list_ready(roadmap, item.id)
        return judge

    def judge_file(item):
        link = (item.spec_link or "").strip()
        if not link or "://" in link:
            return None
        text = textio.read_text(link if os.path.isabs(link) else os.path.join(reg.root, link))
        return None if text is None else (lessons_mod.check(text, recorded, prefix).passed
                                          and _task_list_ready(text))
    return judge_file


def _learning_metrics(reg, project_policy):
    """The loop-health figures and where they came from. No lessons role: each
    figure is not computable, naming the role."""
    prefix = project_policy.lesson_prefix
    try:
        path = reg.resolve("lessons")
    except RoleNotRegistered:
        from tools.governance.providers.kpi import Metric
        provenance = {}
        return ([Metric(name, computable=False, missing_inputs=["a registered lessons role"])
                 for name in LEARNING_METRICS] + _timing_figures(reg, provenance), provenance)
    recorded = lessons_mod.parse(textio.read_text(path) or "", prefix)
    outcomes, closeouts = _lesson_outcomes(reg, prefix)
    figures = learning_mod.metrics(recorded, outcomes)
    provenance = {"lessons": os.path.relpath(path, reg.root).replace(os.sep, "/"),
                  "closeOuts": closeouts, "closeOutsRead": outcomes.closeouts,
                  "asOf": _today().isoformat()}
    figures.append(_effort_calibration(reg, provenance))
    figures.extend(_timing_figures(reg, provenance))
    return figures, provenance


def _timing_figures(reg, provenance):
    """How far off the row predictions were, from the closed time logs in closeOuts."""
    try:
        directory = reg.resolve("closeOuts")
    except RoleNotRegistered:
        return [kpi.Metric(name, computable=False, missing_inputs=["a registered closeOuts role"])
                for name in timing_mod.TIMING_METRICS + (timing_mod.PAIR_METRIC,)]
    provenance["timeLogs"] = os.path.relpath(directory, reg.root).replace(os.sep, "/")
    provenance["timeLogsClosed"] = len(timing_mod.closed_logs(directory))
    return timing_mod.figures(directory) + [timing_mod.starting_load(directory)]


def _effort_calibration(reg, provenance):
    try:
        book = providers.terminal_ledger(reg)
    except GovernanceError:
        return kpi.Metric("effort-calibration", computable=False,
                          missing_inputs=["a local terminal ledger"])
    provenance["ledger"] = os.path.relpath(book.path, reg.root).replace(os.sep, "/")
    return learning_mod.effort_calibration(book.records())


LEARNING_METRICS = ("live-count", "lesson-yield", "held-rate", "promotion-rate",
                    "time-to-apply", "repeated-trap-rate")


def cmd_closeout(args) -> int:
    """Resolve close-out artifact paths.

    Read-only unless --prepare is given (item 86), and *fails loudly* on a present-
    but-invalid registry rather than falling back to a conventional Close-Outs
    directory (item 85).
    """
    reg = _load(args.root)
    if not reg.manifest_present:
        print("no governance registry at %s/%s. Close-out locations are resolved through "
              "the registry — run virtuoso_preflight.py --mode adopt or --mode create "
              "--authorize first." % (args.root, schema.MANIFEST_RELPATH), file=sys.stderr)
        return EXIT_UNANSWERABLE
    blocking = [f for f in reg.findings if f.severity == "error"]
    if blocking:
        print("the governance registry is present but invalid; refusing to guess a close-out "
              "location. Run virtuoso_preflight.py --mode repair to preview a fix.\n  "
              + "\n  ".join(f.message for f in blocking), file=sys.stderr)
        return EXIT_UNANSWERABLE

    project_policy = policy_mod.load(reg.policy)
    closeout_dir = reg.resolve("closeOuts")   # RoleNotRegistered surfaces as exit 3
    lessons = ""
    try:
        lessons = reg.resolve("lessons")
    except RoleNotRegistered:
        pass
    try:
        ledger_path = reg.resolve("terminalLedger")
    except RoleNotRegistered:
        ledger_path = ""

    template = str(project_policy.get("issues.filenameTemplate", "Issue.{item-id}.{date}.md"))
    report = os.path.join(closeout_dir, "CloseOut.%s.%s.md" % (args.item, args.date))
    payload = {
        "closeOutDirectory": closeout_dir,
        "closeOutReport": report,
        "lessons": lessons,
        "terminalLedger": ledger_path,
        "nextLessonId": _next_lesson_id(lessons, args.lesson_prefix
                                        or project_policy.lesson_prefix),
        "issueFilenameTemplate": template,
        "prepared": False,
    }
    if args.prepare:
        os.makedirs(closeout_dir, exist_ok=True)
        payload["prepared"] = True
    if args.as_json:
        return _emit(payload, True)
    for key, value in payload.items():
        print("%s=%s" % (key, value))
    return EXIT_OK


def _next_lesson_id(lessons: str, prefix: str) -> str:
    """The next lesson identifier. A missing or unregistered lessons document yields
    the first identifier; nothing is created here."""
    text = textio.read_text(lessons) if lessons else None
    numbers = [int(n) for n in re.findall(r"%s-(\d+)" % re.escape(prefix), text or "")]
    return "%s-%03d" % (prefix, (max(numbers) + 1) if numbers else 1)


EXIT_CHECK_FAILED = 1


REVIEW_KINDS = ("audit", "assessment", "plan", "lessons-applied", "phase-brief")
_REVIEW_RECORD = re.compile(r"(\d{4}-\d{2}-\d{2})(?:-([2-9]|[1-9]\d+))?-(%s)\.md"
                            % "|".join(re.escape(kind) for kind in REVIEW_KINDS))


def _review_prefix(date: str, run: int) -> str:
    return date if run == 1 else "%s-%d" % (date, run)


def cmd_review(args) -> int:
    """Where a roadmap review writes its records, so a second review on one date never
    overwrites the first. Read-only.

    ``prefix`` is the date when no record carries it, else ``DATE-N`` for the next free
    run (an unnumbered set is run 1). ``resume`` names the date's latest set when it has
    no phase brief — an interrupted review, which a ceremony finishes under that prefix
    instead; an unfinished set a later complete run replaced is not resumed.
    ``previous`` is the latest set before the one this review writes, ordered by date,
    then run, and ``previousComplete`` the latest such set with a phase brief (the one
    whose lessons-applied a review reads when ``previous`` was interrupted). An entry
    whose name is not ``DATE[-N]-<kind>.md`` (N ≥ 2) is skipped and listed, never an
    error. ``--date`` defaults to today's UTC date. Exit 0, or 3 without a usable
    registry or a ``roadmapReviews`` role, or with a malformed ``--date``.
    """
    reg = _load(args.root)
    if not reg.manifest_present:
        print("no governance registry at %s/%s; the reviews directory is resolved through "
              "it" % (args.root, schema.MANIFEST_RELPATH), file=sys.stderr)
        return EXIT_UNANSWERABLE
    blocking = [f for f in reg.findings if f.severity == "error"]
    if blocking:
        print("the governance registry is present but invalid; refusing to guess a reviews "
              "directory.\n  " + "\n  ".join(f.message for f in blocking), file=sys.stderr)
        return EXIT_UNANSWERABLE
    date = args.date or _today().isoformat()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise GovernanceError("--date is YYYY-MM-DD, not %r" % date)
    import datetime as _dt
    try:
        _dt.date.fromisoformat(date)
    except ValueError:
        raise GovernanceError("--date %s is not a calendar date" % date)
    directory = reg.resolve("roadmapReviews")   # RoleNotRegistered surfaces as exit 3
    sets, skipped = {}, []
    names = sorted(os.listdir(directory)) if os.path.isdir(directory) else []
    for name in names:
        match = _REVIEW_RECORD.fullmatch(name)
        if match is None or not os.path.isfile(os.path.join(directory, name)):
            skipped.append(name + ("/" if os.path.isdir(os.path.join(directory, name)) else ""))
            continue
        key = (match.group(1), int(match.group(2) or 1))
        sets.setdefault(key, []).append(name)
    def finished(key):
        return any(name.endswith("-phase-brief.md") for name in sets[key])

    def described(key):
        return {"prefix": _review_prefix(*key), "date": key[0], "run": key[1],
                "files": sets[key]} if key else {}

    runs = sorted(run for day, run in sets if day == date)
    prefix = _review_prefix(date, runs[-1] + 1 if runs else 1)
    resumed = runs[-1] if runs and not finished((date, runs[-1])) else None
    resume = _review_prefix(date, resumed) if resumed else ""
    current = (date, resumed or (runs[-1] + 1 if runs else 1))
    earlier = sorted(key for key in sets if key < current)
    complete = [key for key in earlier if finished(key)]
    payload = {"reviewDirectory": directory, "date": date, "prefix": prefix,
               "resume": resume, "previous": described(earlier[-1] if earlier else None),
               "previousComplete": described(complete[-1] if complete else None),
               "skipped": skipped}
    previous = payload["previous"]
    if args.as_json:
        return _emit(payload, True)
    for key in ("reviewDirectory", "date", "prefix", "resume"):
        print("%s=%s" % (key, payload[key]))
    for label in ("previous", "previousComplete"):
        print("%s=%s" % (label, payload[label].get("prefix", "")))
        for name in payload[label].get("files", []):
            print("  %s" % name)
    for name in skipped:
        print("skipped=%s (not DATE[-N]-<kind>.md)" % name)
    return EXIT_OK


def _today():
    """Today's governance date: the UTC calendar date (references/registry-contract.md,
    Dates)."""
    import datetime as _dt
    return _dt.date.fromisoformat(ledger_mod.utc_today())


def _lesson_outcomes(reg, prefix):
    """``(Outcomes, closeOuts path or "")`` — every close-out report the registry
    holds, read for what it says about lessons. No closeOuts role: no outcomes."""
    try:
        directory = reg.resolve("closeOuts")
    except RoleNotRegistered:
        return learning_mod.Outcomes(), ""
    return (learning_mod.load_outcomes(directory, prefix),
            os.path.relpath(directory, reg.root).replace(os.sep, "/"))


def _record_lesson_status(args, reg, path, source, recorded, text) -> int:
    """Append one status record — the only way a lesson is promoted, retired or
    superseded. Previews unless ``--apply``; refuses an actor the role does not
    allow, an unknown or closed lesson, and a status that says nothing."""
    actor = getattr(args, "actor", "") or ""
    if not actor:
        raise GovernanceError("--record-status needs --actor: the ceremony recording it")
    if not reg.writable("lessons", actor):
        raise GovernanceError("%s may not write the lessons role (allowedWriters in %s)"
                              % (actor, schema.MANIFEST_RELPATH))
    problem = learning_mod.status_problem(recorded, args.record_status, args.status)
    if problem:
        raise GovernanceError(problem)
    if args.date:
        import datetime as _dt
        try:
            _dt.date.fromisoformat(args.date)
        except ValueError:
            raise GovernanceError("--date is a day, YYYY-MM-DD, not %r" % args.date)
    record = learning_mod.status_record(args.record_status, args.status,
                                        args.item or actor, args.date or _today().isoformat())
    if not args.apply:
        print("preview — append to %s (run again with --apply):\n\n%s" % (source, record))
        return EXIT_OK
    from tools.governance import changes as changes_mod
    blocked = changes_mod.ready(reg)
    if blocked:
        raise GovernanceError("%s, so this status could not be recorded when it took effect; "
                              "nothing was written" % blocked)
    previous = next((l for l in recorded if l.id == args.record_status), None)
    after = _append_lesson_record(reg, path, source, record)
    recorded_now = after.get(args.record_status)
    if recorded_now is None or recorded_now.status != args.status.strip():
        raise GovernanceError("the record was appended but does not read back as the "
                              "current status of %s; inspect %s" % (args.record_status, source))
    day = args.date or _today().isoformat()
    try:
        changes_mod.record_automatic(reg, changes_mod.line(
            "lesson", args.record_status, previous.status if previous else None,
            recorded_now.status, actor, effective_from="%sT00:00:00Z" % day,
            note="status record dated %s" % day))
    except Exception as exc:
        raise GovernanceError(
            "the status of %s was recorded in %s, but the change ledger line was not (%s). "
            "Record it by hand so `results` can split the work at it: `changes --record "
            "--kind lesson --subject %s --apply`" % (args.record_status, source, exc,
                                                     args.record_status))
    print("recorded %s: %s (%s)" % (args.record_status, recorded_now.status, source))
    return EXIT_OK


def _append_lesson_record(reg, path, source, record) -> dict:
    """Append ``record`` to the lessons document in its own line ending and return
    the catalog read back, by id. Never rewrites a byte already there."""
    raw = textio.read_bytes(path) or b""
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        raise GovernanceError("%s is not UTF-8 text; convert it before appending" % source)
    eol = "\r\n" if b"\r\n" in raw else "\n"
    lead = "" if not raw or raw.endswith(b"\n") else eol
    with open(path, "ab") as handle:
        handle.write((lead + eol + record.replace("\n", eol)).encode("utf-8"))
    return {l.id: l for l in lessons_mod.parse(textio.read_text(path) or "",
                                               policy_mod.load(reg.policy).lesson_prefix)}


def _record_lesson_link(args, reg, path, source, recorded) -> int:
    """Append one link record: the lesson came from ``--item``, though its heading does
    not name it by identifier. Previews unless ``--apply``; a lesson already linked to
    the item by identifier or link record is a no-op that writes nothing."""
    actor = getattr(args, "actor", "") or ""
    if not actor:
        raise GovernanceError("--record-link needs --actor: the ceremony recording it")
    if not reg.writable("lessons", actor):
        raise GovernanceError("%s may not write the lessons role (allowedWriters in %s)"
                              % (actor, schema.MANIFEST_RELPATH))
    problem = learning_mod.link_problem(recorded, args.record_link, args.item)
    if problem:
        raise GovernanceError(problem)
    item = args.item.strip()
    lesson = next(l for l in recorded if l.id == args.record_link)
    already = lesson.link_to(item)
    if already in (lessons_mod.LINK_IDENTIFIER, lessons_mod.LINK_RECORD):
        print("%s is already linked to %s (by %s); nothing to append" % (lesson.id, item, already))
        return EXIT_OK
    record = learning_mod.link_record(lesson.id, item, args.date or _today().isoformat())
    if not args.apply:
        print("preview — append to %s (run again with --apply):\n\n%s" % (source, record))
        return EXIT_OK
    after = _append_lesson_record(reg, path, source, record)
    linked = after.get(lesson.id)
    if linked is None or linked.link_to(item) != lessons_mod.LINK_RECORD \
            or linked.status != lesson.status:
        raise GovernanceError("the link record was appended but does not read back as a link "
                              "from %s to %s; inspect %s" % (lesson.id, item, source))
    print("linked %s to %s (%s)" % (lesson.id, item, source))
    return EXIT_OK


def cmd_lessons(args) -> int:
    """The learning loop's read side. Lists the registered lessons with their current
    status, or checks a specification (rubric U9) or a close-out against them.

    Read-only, except ``--record-status`` and ``--record-link`` with ``--apply``, which
    append one record. Exit 0 when the listing or the check passes, 1 when a check
    fails, 3 when there is no lessons role to read.
    """
    reg = _load(args.root)
    project_policy = policy_mod.load(reg.policy)
    prefix = project_policy.lesson_prefix
    try:
        path = reg.resolve("lessons")
    except RoleNotRegistered:
        raise GovernanceError(
            "no `lessons` role is registered, so there is nowhere a lesson is recorded and "
            "nothing a specification can apply. Register one in %s (virtuoso-init "
            "creates it)." % schema.MANIFEST_RELPATH)
    text = textio.read_text(path)
    source = os.path.relpath(path, args.root).replace(os.sep, "/")
    notes = [] if text is not None else [
        "the registered lessons document %s does not exist yet" % source]
    recorded = lessons_mod.parse(text or "", prefix)

    if args.check:
        target = args.check if os.path.isabs(args.check) else os.path.join(args.root, args.check)
        document = textio.read_text(target)
        if document is None:
            raise GovernanceError("%s cannot be read" % args.check)
        result = lessons_mod.check(document, recorded, prefix, item=args.item,
                                   closeout=args.closeout,
                                   standing_rules=project_policy.get("standingRules.ids") or ())
        payload = dict(result.as_dict(), document=args.check, lessons=source, prefix=prefix,
                       notes=notes)
        if args.as_json:
            _emit(payload, True)
        else:
            what = ("close-out lessons" if args.closeout
                    else "U9 lessons applied%s" % (" (%s)" % args.item if args.item else ""))
            print("%s: %s" % (what, "PASS" if result.passed else "FAIL"))
            if result.cited:
                print("  cited: %s" % ", ".join(result.cited))
            for finding in result.findings:
                print("  [%s] %s: %s" % (finding["severity"], finding["code"],
                                         finding["message"]))
            for note in notes:
                print("  note: %s" % note)
            print("  lessons: %s (prefix %s)" % (source, prefix))
        return EXIT_OK if result.passed else EXIT_CHECK_FAILED

    if args.record_status:
        return _record_lesson_status(args, reg, path, source, recorded, text)
    if args.record_link:
        return _record_lesson_link(args, reg, path, source, recorded)
    if args.hygiene or args.candidates:
        outcomes, closeouts = _lesson_outcomes(reg, prefix)
        if args.hygiene:
            report = learning_mod.hygiene(
                recorded, outcomes, today=_today(),
                stale_after_days=int(project_policy.get("lessons.staleAfterDays", 180) or 0))
            payload = dict(report, source=source, closeOuts=closeouts,
                           closeOutsRead=outcomes.closeouts, notes=notes)
            if args.as_json:
                return _emit(payload, True)
            print("lessons hygiene: %s (%d lessons, %d close-outs read)"
                  % (source, len(recorded), outcomes.closeouts))
            for group in report["duplicates"]:
                print("  merge    keep %s; supersede %s — %s" % (
                    group["keep"], ", ".join(group["supersede"]), group["why"]))
            for entry in report["stale"]:
                print("  retire   %s — recorded %s (%d days), never applied in a close-out"
                      % (entry["id"], entry["recorded"], entry["ageDays"]))
            for entry in report["incomplete"]:
                print("  tidy     %s — missing %s" % (entry["id"], ", ".join(entry["missing"])))
            for entry in report["unrecorded"]:
                print('  record   %s — prose says "%s"; %s' % (
                    entry["id"], entry["claims"],
                    "run: %s" % entry["command"] if entry["command"]
                    else "%s — route to the user" % entry["problem"]))
            for entry in report["malformed"]:
                print("  repair   %s — %s" % (entry["id"], entry["why"]))
            if not any(report[k] for k in ("duplicates", "stale", "incomplete", "malformed",
                                           "unrecorded")):
                print("  clean — nothing to merge, retire, tidy, record or repair")
            return EXIT_OK
        found = learning_mod.candidates(recorded, outcomes)
        payload = {"candidates": found, "source": source, "closeOuts": closeouts,
                   "closeOutsRead": outcomes.closeouts, "notes": notes}
        if args.as_json:
            return _emit(payload, True)
        print("promotion candidates: %d (%d close-outs read)" % (len(found), outcomes.closeouts))
        for entry in found:
            print("  %-9s %-16s %s" % (entry["id"], entry["action"], entry["why"]))
        return EXIT_OK

    shown = [lesson for lesson in recorded if lesson.live or not args.open]
    if args.item:
        shown = [lesson for lesson in shown if lesson.link_to(args.item)]
    live = sum(1 for lesson in recorded if lesson.live)
    rows = []
    for lesson in shown:
        row = lesson.as_dict()
        if args.item:
            row["linkedBy"] = lesson.link_to(args.item)
        rows.append(row)
    payload = {"lessons": rows, "source": source,
               "prefix": prefix, "live": live, "closed": len(recorded) - live, "notes": notes}
    if args.item:
        payload["item"] = args.item
    if args.as_json:
        return _emit(payload, True)
    print("%d lesson(s) in %s: %d live, %d closed%s%s"
          % (len(recorded), source, live, len(recorded) - live,
             " (showing live only)" if args.open else "",
             " (showing %d recorded from %s)" % (len(shown), args.item) if args.item else ""))
    for lesson in shown:
        print("  %-9s %-6s %s" % (lesson.id, "live" if lesson.live else "closed", lesson.title))
        if args.item:
            print("            linked by: %s" % lesson.link_to(args.item))
        if lesson.applies_to:
            print("            applies to: %s" % lesson.applies_to)
        if not lesson.live or lesson.status != lessons_mod.DEFAULT_STATUS:
            print("            status: %s" % lesson.status)
    for note in notes:
        print("note: %s" % note)
    return EXIT_OK


_HOLDING_ENTRY = _role_entry("holdingBay", "<directory>")


def _holding_directory(reg) -> str:
    try:
        path = reg.resolve("holdingBay")
    except RoleNotRegistered:
        raise GovernanceError(
            "no `holdingBay` role is registered, so no ad hoc plan can be held and there is "
            "nothing to reconcile. Register one in %s (you choose the directory): %s"
            % (schema.MANIFEST_RELPATH, _HOLDING_ENTRY))
    spec = reg.role("holdingBay")
    if spec is not None and spec.is_external:
        raise GovernanceError("the holdingBay role %r is external; the holding bay is a "
                              "directory of held-plan files" % path)
    return path


def _holding_entries(root: str, directory: str) -> list:
    entries = []
    for path in holding_mod.entry_paths(directory):
        text = textio.read_text(path)
        entry = holding_mod.load(path, text or "", root)
        if text is None:
            entry.problems.insert(0, {"code": holding_mod.MARKER_MISSING, "severity": "error",
                                      "message": "not readable as text"})
        entries.append(entry)
    return entries


def _held_path(root: str, directory: str, name: str) -> str:
    """The held-plan file an ``--record`` or ``--check`` argument names: an entry id
    (the file stem) or a path."""
    if name.endswith(".md") or os.sep in name or "/" in name:
        return name if os.path.isabs(name) else os.path.join(root, name)
    return os.path.join(directory, name + ".md")


def _record_holding(args, reg, directory) -> int:
    """Append one trail row — the only way a held plan changes state. Previews unless
    ``--apply``; refuses an actor the role or the state does not allow, an illegal
    move, and a state the entry does not yet carry the content for."""
    actor = getattr(args, "actor", "") or ""
    if not actor:
        raise GovernanceError("--record needs --actor: the ceremony recording the move")
    if not reg.writable("holdingBay", actor):
        raise GovernanceError("%s may not write the holdingBay role (allowedWriters in %s)"
                              % (actor, schema.MANIFEST_RELPATH))
    path = _held_path(args.root, directory, args.record)
    text = textio.read_text(path)
    if text is None:
        raise GovernanceError("%s cannot be read as a held plan" % args.record)
    entry = holding_mod.load(path, text, args.root)
    date = args.date or _today().isoformat()
    problems = holding_mod.record_problems(entry, args.state, actor, args.note, date)
    if problems:
        raise GovernanceError("cannot record %s on %s:\n%s" % (
            args.state, entry.id, "\n".join("  [%s] %s" % (p["code"], p["message"])
                                             for p in problems)))
    row = holding_mod.trail_row(date, args.state.strip().lower(), actor, args.note)
    if not args.apply:
        print("preview — append to the trail of %s (run again with --apply):\n\n%s"
              % (entry.path, row))
        return EXIT_OK
    textio.write_if_changed(path, holding_mod.append_row(text, entry, row))
    after = holding_mod.load(path, textio.read_text(path) or "", args.root)
    if after.state != args.state.strip().lower():
        raise GovernanceError("the row was appended but %s does not read back as %s; "
                              "inspect %s" % (entry.id, args.state, entry.path))
    return _emit({"entry": after.as_dict(), "recorded": row}, args.as_json,
                 lambda: "recorded %s: %s -> %s (%s)" % (after.id, entry.state, after.state,
                                                       after.path))


def cmd_holding(args) -> int:
    """The holding bay's read side, and the one way a held plan changes state.

    Lists the held ad hoc plans with their state (``--open``: only those the next
    roadmap review must still reconcile), checks one (``--check``), names the next
    provisional item identifier (``--next-id``), or appends one trail row
    (``--record ENTRY --state S``, previewed unless ``--apply``).

    Exit 0 ok, 1 when a check fails, 3 when no holdingBay role is registered.
    """
    reg = _load(args.root)
    directory = _holding_directory(reg)
    source = os.path.relpath(directory, args.root).replace(os.sep, "/")

    if args.record:
        if not args.state:
            raise GovernanceError("--record needs --state: one of %s"
                                  % ", ".join(holding_mod.STATES))
        return _record_holding(args, reg, directory)

    if args.check:
        path = _held_path(args.root, directory, args.check)
        text = textio.read_text(path)
        if text is None:
            raise GovernanceError("%s cannot be read" % args.check)
        entry = holding_mod.load(path, text, args.root)
        passed = not entry.problems
        if args.as_json:
            _emit(dict(entry.as_dict(), passed=passed), True)
        else:
            print("held plan %s: %s (state %s)" % (entry.id, "PASS" if passed else "FAIL",
                                                  entry.state))
            for problem in entry.problems:
                print("  [%s] %s: %s" % (problem["severity"], problem["code"],
                                         problem["message"]))
        return EXIT_OK if passed else EXIT_CHECK_FAILED

    entries = _holding_entries(args.root, directory)
    texts = [textio.read_text(path) or "" for path in holding_mod.entry_paths(directory)]
    upcoming = holding_mod.next_id(texts)
    if args.next_id:
        return _emit({"nextId": upcoming, "source": source}, args.as_json, lambda: upcoming)

    shown = [entry for entry in entries if entry.open or not args.open]
    open_count = sum(1 for entry in entries if entry.open)
    notes = [] if os.path.isdir(directory) else [
        "the registered holding bay %s does not exist yet — nothing is held" % source]
    payload = {"entries": [entry.as_dict() for entry in shown], "source": source,
               "open": open_count, "closed": len(entries) - open_count, "nextId": upcoming,
               "notes": notes}
    if args.as_json:
        return _emit(payload, True)
    print("%d held plan(s) in %s: %d open, %d closed%s"
          % (len(entries), source, open_count, len(entries) - open_count,
             " (showing open only)" if args.open else ""))
    for entry in shown:
        print("  %-12s %-32s %s" % (entry.state, entry.id, entry.title))
        detail = [entry.size or "size ?"]
        if entry.items:
            detail.append("items " + ", ".join(entry.items))
        if entry.since:
            detail.append("since " + entry.since)
        print("               %s" % " · ".join(detail))
        for problem in entry.problems:
            print("               [%s] %s" % (problem["code"], problem["message"]))
    for note in notes:
        print("note: %s" % note)
    return EXIT_OK


def _session_gate(args) -> int:
    result = session_mod.gate(args.root, args.marker)
    if args.as_json:
        print(json.dumps(result.as_dict(), indent=2, ensure_ascii=True))
        return result.code
    if result.code == session_mod.GATE_CLEAR:
        print("gate: nothing running in this session (%s, %s)" % (result.host, result.transcript))
    elif result.code == session_mod.GATE_RUNNING:
        print("gate: still running in this session — nothing is saved until it settles:")
        for held in result.running:
            print("  %-18s %s  %s" % (held["kind"], held["id"], held["detail"]))
    else:
        print("gate: cannot tell (%s) — treated as running: %s" % (result.case, result.reason))
    return result.code


def _session_inventory(args) -> int:
    located = session_mod.locate(args.marker)
    if located.code != session_mod.GATE_CLEAR:
        payload = {"code": session_mod.GATE_UNKNOWN, "reason": located.reason,
                   "case": located.case}
        print(json.dumps(payload, indent=2) if args.as_json
              else "inventory: cannot tell (%s): %s" % (located.case, located.reason))
        return session_mod.GATE_UNKNOWN
    edited = session_mod.session_edits(located.host, located.transcript)
    try:
        found = session_mod.inventory(args.root, edited,
                                      session_mod._first_stamp(located.transcript))
    except LookupError as exc:
        raise GovernanceError("inventory: %s" % exc)
    found["shared"] = session_mod.shared_paths(
        found["repository"], found["uncommitted"] + found["untracked"], located.transcript)
    if found["shared"]:
        found["notes"].append("also named by another recent session, so never staged here: "
                              "%s" % ", ".join(found["shared"]))
    try:
        import dispatch_guards
        found["unpushed"] = dispatch_guards.unpushed_count(found["repository"])
    except ImportError:
        found["unpushed"] = None
    if found["unpushed"] is None:
        found["notes"].append("unpushed: no upstream is configured for HEAD")
    try:
        report = footprint_mod.audit(_footprint_context(args))
        found["leftovers"] = [{"path": c["path"], "class": c["class"]}
                              for c in report["candidates"]]
    except (GovernanceError, OSError, ValueError) as exc:
        found["leftovers"] = None
        found["notes"].append("leftovers outside the tree: not computable (%s)" % exc)
    found["stage"] = session_mod.stage_paths(found)
    found["transcript"], found["host"] = located.transcript, located.host
    if args.as_json:
        return _emit(found, True)
    print("inventory: %s (%s); base %s" % (located.transcript, located.host,
                                           found["base"] or "not computable"))
    for label in ("uncommitted", "untracked", "committed", "outside"):
        values = found[label]
        print("  %-12s %s" % (label + ":", "not computable" if values is None
                              else ", ".join(values) or "none"))
    print("  %-12s %s" % ("others:", (", ".join(found["others"]) + " — not edited in this "
                                      "transcript (another session's, or changed by a command "
                                      "here): left alone, never staged")
                          if found["others"] else "none"))
    print("  %-12s %s" % ("unpushed:", "no upstream" if found["unpushed"] is None
                          else found["unpushed"]))
    print("  %-12s %s" % ("leftovers:", "not computable" if found["leftovers"] is None
                          else len(found["leftovers"])))
    for note in found["notes"]:
        print("note: %s" % note)
    return EXIT_OK


def _session_record(args) -> int:
    if args.actor != session_mod.ACTOR:
        raise GovernanceError("session --record runs as --actor %s only" % session_mod.ACTOR)
    reg = _load(args.root)
    role = session_mod.ROLE
    spec = reg.role(role)
    if spec is None or spec.is_external or not reg.writable(role, args.actor):
        why = ("no `%s` role is registered" % role if spec is None else
               "the `%s` role is external" % role if spec.is_external else
               "%s may not write the `%s` role (allowedWriters)" % (args.actor, role))
        message = ("%s, so no session record can be kept and nothing is safe to clear. "
                   "Register it in %s (you choose the directory): %s"
                   % (why, schema.MANIFEST_RELPATH, session_mod.role_entry()))
        print(json.dumps({"code": session_mod.RECORD_NO_ROLE, "reason": message}, indent=2)
              if args.as_json else message)
        return session_mod.RECORD_NO_ROLE
    directory = reg.resolve(role)
    if not os.path.isdir(directory):
        message = ("the `%s` role is registered at %s, but that directory does not exist; "
                   "create it, then run again" % (role, os.path.relpath(directory, args.root)))
        print(json.dumps({"code": session_mod.RECORD_NO_ROLE, "reason": message}, indent=2)
              if args.as_json else message)
        return session_mod.RECORD_NO_ROLE
    text = textio.read_text(args.record)
    if text is None:
        raise GovernanceError("%s cannot be read as a session record" % args.record)
    rec = session_mod.parse_record(text)
    # Safe to clear only if nothing started running since Step 1: the gate runs again on
    # the record's own marker, and the session it resolves is the one whose note drops.
    gated = None
    try:
        gated = session_mod.gate(args.root, session_mod.check_marker(rec.fields.get("marker", "")))
    except ValueError as exc:
        rec.problems.append(str(exc))
    if gated is not None and gated.code != session_mod.GATE_CLEAR:
        rec.problems.append("the gate no longer passes (%s): %s" % (
            gated.case or "running", gated.reason or ", ".join(
                "%s %s" % (h["kind"], h["id"]) for h in gated.running)))
    elif gated is not None and rec.fields.get("session") != gated.session:
        rec.problems.append("the record names session %r, but its marker is in session %r"
                            % (rec.fields.get("session"), gated.session))
    checked = [dict(item, problem=session_mod.verify(args.root, reg, item["dest"]))
               for item in rec.items]
    unverified = [c for c in checked if c["problem"]]
    secrets = session_mod.credentials(text)
    refused = bool(rec.problems or unverified or secrets)
    payload = {"record": args.record, "items": checked, "problems": rec.problems,
               "credentials": secrets, "safe": False, "written": None}
    if refused:
        payload["code"] = session_mod.RECORD_REFUSED
        if args.as_json:
            print(json.dumps(payload, indent=2, ensure_ascii=True))
        else:
            print("record: not safe to clear — fix each line, then run again:")
            for problem in rec.problems:
                print("  format: %s" % problem)
            for item in unverified:
                print("  unverified: %s -> %s (%s)" % (item["item"], item["dest"],
                                                       item["problem"]))
            for line in secrets:
                print("  credential: %s — never copy one into a document" % line)
        return session_mod.RECORD_REFUSED
    if not args.apply:
        payload["code"] = EXIT_OK
        if args.as_json:
            print(json.dumps(payload, indent=2, ensure_ascii=True))
        else:
            print("preview — %d destination(s) verified; run again with --apply to keep the "
                  "record in %s" % (len(checked), os.path.relpath(directory, args.root)))
        return EXIT_OK
    name = session_mod.record_name(rec.title, _dt_now())
    target = os.path.join(directory, name)
    if os.path.exists(target):
        raise GovernanceError("%s already exists; session records are append-only" % target)
    body = session_mod.with_verified(text, rec)
    with open(target, "x", encoding="utf-8", newline="") as handle:
        handle.write(body)
    if textio.read_text(target) != body:
        raise GovernanceError("%s was written but does not read back as written; inspect "
                              "it before clearing" % target)
    guards_mod.drop_handoff(args.root, gated.session)
    try:
        written = os.path.relpath(target, args.root).replace(os.sep, "/")
    except ValueError:                      # another drive
        written = target
    payload.update(code=EXIT_OK, safe=True, written=written)
    if args.as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        print("record kept: %s (%d destination(s) verified)" % (payload["written"],
                                                                len(checked)))
        print(session_mod.SAFE_LINE)
    return EXIT_OK


def _dt_now():
    import datetime
    return datetime.datetime.now()


def cmd_session(args) -> int:
    """Preserve a session before it is cleared: ``--gate`` (is anything still running?),
    ``--inventory`` (this session's files apart from another's), ``--record FILE``
    (verify every destination a session record names; ``--apply`` keeps it and says
    safe to clear).

    Exit 0 clear / safe, 1 running or refused, 3 cannot tell or no sessionRecords role.
    """
    chosen = [flag for flag, on in (("--gate", args.gate), ("--inventory", args.inventory),
                                    ("--record", bool(args.record))) if on]
    if len(chosen) != 1:
        raise GovernanceError("session needs exactly one of --gate, --inventory, --record FILE")
    if not args.record:
        try:
            session_mod.check_marker(args.marker)
        except ValueError as exc:
            raise GovernanceError(str(exc))
        return _session_gate(args) if args.gate else _session_inventory(args)
    return _session_record(args)


_TIMING_WRITES = ("open", "add", "start", "wait", "resume", "end", "confirm", "split",
                  "timebox_reached", "park")


def _skipped_logs(skipped: list) -> None:
    for problem in skipped:
        print("note: a time log was left out of the history: %s" % problem, file=sys.stderr)


def _transcript_figures(dispatch: str, action: str, events: list, row_id,
                        has_tokens: bool = False) -> dict:
    """What a bound dispatch's transcript adds to a time-log event (G3, G6):
    ``open`` its starting load; ``resume`` the cold return a wait past the cache's lifetime
    will cost; ``end`` the row's tokens when ``--tokens`` was not given. Nothing for an
    unbound dispatch, and never a failure of the write."""
    try:
        from tools.governance import costreport, hosts as hosts_mod
        binding = hosts_mod.read_binding(dispatch)
        adapter = hosts_mod.adapter((binding or {}).get("host", ""))
        if not binding or adapter is None:
            return {}
        facts = adapter.read_transcript(binding.get("transcript") or "")
        last = facts.last_call
        if action == "open":
            return {"startingLoad": {"tokens": last.usage.context, "kind": "measured"}} \
                if last else {}
        rows = {r.id: r for r in timing_mod.rows(events)}
        row = rows.get(row_id)
        if row is None:
            return {}
        if action == "resume":
            if not row.waits or last is None:
                return {}
            began = row.waits[-1][0]
            minutes, how = adapter.lifetime(facts)
            idle = (timing_mod.now() - began).total_seconds() / 60
            if not minutes or idle < minutes * (1 - 1 / 12):
                return {}
            reason = (row.wait_reasons[-1] if row.wait_reasons else "")
            usd = cost_mod_price(last.usage.context, last, minutes)
            return {"coldReturn": {"tokens": last.usage.context, "usd": usd,
                                   "kind": "inferred",
                                   "waiting": "away" if reason in ("owner", "session-ended")
                                   else "tool", "idleMinutes": round(idle),
                                   "lifetimeKind": how}}
        if action == "end" and not has_tokens and row.started is not None:
            start = timing_mod.stamp(row.started)
            calls = []
            for path, description, task_name in adapter.subagents(binding["transcript"], facts):
                if hosts_mod.spawn_row(description, task_name) == row_id:
                    calls += [c for c in adapter.read_transcript(path).calls
                              if costreport._within(c, start, "", True)]
            if calls:
                return {"tokens": sum(c.usage.total for c in calls), "tokensKind": "measured",
                        "tokensFrom": "transcript"}
    except Exception:
        return {}
    return {}


def cost_mod_price(tokens: int, call, minutes: int):
    from tools.governance import cost as cost_mod, hosts as hosts_mod
    usage = hosts_mod.Usage(cache_write_1h=tokens) if minutes == 60 else hosts_mod.Usage(
        cache_write_5m=tokens)
    return cost_mod.price(usage, call.model, (call.time or "")[:10]).usd


def _after_write(reg, actor: str) -> None:
    """What a timing write does inside its own write and on its own authorization: note
    a new plugin version in the change ledger. It never fails the write, and it never
    touches another dispatch's log."""
    try:
        from tools.governance import changes as changes_mod
        changes_mod.record_plugin_version(reg, actor)
    except Exception as exc:
        print("note: the plugin version was not recorded: %s" % exc, file=sys.stderr)


def _backfill(directory: str, as_json: bool, project: str = "", current: str = "", *,
              explicit: bool = False) -> list:
    """Record the cost of closed time logs that predate dispatch bindings. Its one
    caller is ``timing --backfill`` (``explicit``): no other write runs it. Returns what
    ``backfill.run`` did, and never raises."""
    try:
        from tools.governance import backfill
        done = backfill.run(directory, project=project, current=current)
    except Exception as exc:
        print("note: the cost backfill did not run: %s" % exc, file=sys.stderr)
        return []
    if as_json:
        return done
    if explicit:
        for entry in done:
            if entry.get("computable") is not None:   # a log it wrote
                print("recorded: %s" % os.path.relpath(
                    os.path.join(directory, timing_mod.log_name(entry["dispatch"])),
                    project or os.getcwd()).replace(os.sep, "/"))
        if not done:
            print("note: no closed time log waits for a cost backfill", file=sys.stderr)
    if not done:
        return done
    priced = [d for d in done if d.get("computable")]
    marked = [d for d in done if d.get("computable") is False]
    errors = [d for d in done if d.get("error")]
    deferred = [d for d in done if d.get("deferred")]
    if priced or marked:
        print("note: cost backfilled for %d closed time log(s); %d had no transcript left "
              "(marked not computable once)" % (len(priced), len(marked)), file=sys.stderr)
    for entry in errors:
        print("note: the cost backfill could not record %s (left for a later write): %s"
              % (entry["dispatch"], entry["error"]), file=sys.stderr)
    if deferred:
        print("note: the cost backfill ran out of time; %d log(s) wait for the next write"
              % len(deferred), file=sys.stderr)
    return done


def _kindless_notes(warnings: list, as_json: bool) -> None:
    """Each kindless-repeat warning as a ``note:`` line on stderr; under ``--json`` the
    payload carries them as ``warnings`` instead."""
    if not as_json:
        for warning in warnings:
            print("note: %s" % warning, file=sys.stderr)


def _read_spec(path: str) -> str:
    text = textio.read_text(path)
    if text is None:
        raise GovernanceError("%s cannot be read" % path)
    return text


def _timing_rows_from_spec(args, directory: str) -> int:
    """A specification's task list, priced from the history as ``--open`` would price
    it, with its total line — or, exit 1, what the task list is missing."""
    text = _read_spec(args.do_rows_from_spec)
    skipped = []
    past = timing_mod.history(directory, skipped)
    _skipped_logs(skipped)
    try:
        priced = timing_mod.price_rows(timing_mod.spec_rows(text, args.item), past)
    except GovernanceError as exc:
        _emit({"ready": False, "missing": str(exc)}, args.as_json,
              lambda: "task list: NOT READY — %s" % exc)
        return EXIT_CHECK_FAILED
    total = timing_mod.total_line(priced)
    warnings = timing_mod.kindless_warnings(priced, timing_mod.kinds(past))
    _kindless_notes(warnings, args.as_json)
    payload = {"ready": True, "rows": priced, "total": total}
    if warnings:
        payload["warnings"] = warnings
    return _emit(payload, args.as_json,
                 lambda: "\n".join(["%d. %s [%s]%s — %s" % (
                     row["id"], row["title"], row["class"],
                     " @%s" % row["kind"] if row.get("kind") else "",
                     "%s (%s)" % (timing_mod.duration(row["predicted"]), row["basis"]))
                     for row in priced] + ["Total: " + total]))


def _timing_check(path: str, args) -> int:
    """``timing --check``: exit 0 clean, 1 with findings (an unreadable log is one), 2 when
    there is no log for the dispatch to check."""
    if not os.path.isfile(path):
        print("error: no time log for dispatch %s at %s" % (args.dispatch, path), file=sys.stderr)
        return 2
    try:
        findings = timing_mod.check_log(timing_mod.load(path))
    except GovernanceError as exc:
        findings = ["the log cannot be read: %s" % exc]
    _emit({"log": path, "findings": findings}, args.as_json,
          lambda: "\n".join(["timing --check %s: %s" % (args.dispatch, "clean" if not findings
                                                        else "%d finding(s)" % len(findings))]
                            + ["- %s" % finding for finding in findings]))
    return EXIT_CHECK_FAILED if findings else EXIT_OK


def cmd_timing(args) -> int:
    """A dispatch's time log: open it from the first task listing, record each row's
    start, wait, resume and end from the machine clock, and read its status.

    Every write needs an ``--actor`` that may write the ``closeOuts`` role. No flag
    takes a time or a duration. Exit 0 ok, 3 when refused (no ``closeOuts`` role, an
    actor that may not write it, no open log, an unknown row, a second start).
    ``--rows-from-spec`` reads a specification's task list (rubric U10): exit 0 prints
    the priced rows and their total line, exit 1 names what is missing.
    ``--backfill`` records the cost of other dispatches' closed, settled logs; it takes
    no ``--dispatch``, needs the same ``--actor``, and no other timing write runs it.
    """
    if args.sprint_alias:
        print("timing --sprint is deprecated: use --dispatch; the old flag goes in the next "
              "major release", file=sys.stderr)
        args.dispatch = args.dispatch or args.sprint_alias
    reg = _load(args.root)
    chosen = {name: getattr(args, "do_" + name, None)
              for name in _TIMING_WRITES + ("status", "kinds", "summary", "rows_from_spec",
                                            "check", "backfill")}
    action = next(name for name, value in chosen.items()
                  if value is not None and value is not False)
    if args.from_spec and action != "open":
        raise GovernanceError("--from-spec goes with --open")
    if args.compact and action != "status":
        raise GovernanceError("--compact goes with --status")
    if action == "check":
        # Read by its exit code: 0 clean, 1 findings, 2 for any usage error.
        try:
            timing_mod.event_fields("check", reason=args.reason, tokens=args.tokens,
                                    model=args.model, host=args.host,
                                    evidence=args.evidence, origin=args.origin)
            if not args.dispatch:
                raise GovernanceError("timing --check needs --dispatch: the dispatch to check")
            path = os.path.join(reg.resolve("closeOuts"), timing_mod.log_name(args.dispatch))
        except GovernanceError as exc:
            print("error: %s" % exc, file=sys.stderr)
            return 2
        return _timing_check(path, args)
    if action == "rows_from_spec":
        try:
            directory = reg.resolve("closeOuts")
        except RoleNotRegistered:
            directory = ""              # no time logs: every task prices from its estimate
        return _timing_rows_from_spec(args, directory)
    directory = reg.resolve("closeOuts")
    event_name = action.replace("_", "-")
    extra = timing_mod.event_fields(event_name, reason=args.reason, tokens=args.tokens,
                                    model=args.model, host=args.host,
                                    evidence=args.evidence, origin=args.origin)
    if action == "kinds":
        skipped = []
        used = timing_mod.kinds(timing_mod.history(directory, skipped))
        source = os.path.relpath(directory, args.root).replace(os.sep, "/")
        _skipped_logs(skipped)
        return _emit({"kinds": used, "source": source, "skipped": skipped}, args.as_json,
                     lambda: "\n".join(["%d kind(s) in use in %s" % (len(used), source)]
                                       + ["  %-24s %d measured run(s)" % pair
                                          for pair in used.items()]))
    if action == "backfill":
        # The one path to backfill.run: other dispatches' closed logs, on its own actor.
        if args.dispatch:
            raise GovernanceError("timing --backfill takes no --dispatch: it records other "
                                  "dispatches' closed logs")
        actor = args.actor or ""
        if not actor:
            raise GovernanceError("timing --backfill needs --actor: the ceremony recording it")
        if not reg.writable("closeOuts", actor):
            raise GovernanceError("%s may not write the closeOuts role, where the time log "
                                  "lives (allowedWriters in %s)"
                                  % (actor, schema.MANIFEST_RELPATH))
        done = _backfill(directory, args.as_json, reg.root, "", explicit=True)
        if args.as_json:
            print(json.dumps({"logs": done}, indent=2))
        return EXIT_OK
    if not args.dispatch:
        raise GovernanceError("timing --%s needs --dispatch: the dispatch the log belongs to"
                              % action)
    path = os.path.join(directory, timing_mod.log_name(args.dispatch))
    if action in _TIMING_WRITES:
        actor = args.actor or ""
        if not actor:
            raise GovernanceError("timing --%s needs --actor: the ceremony recording it"
                                  % action)
        if not reg.writable("closeOuts", actor):
            raise GovernanceError("%s may not write the closeOuts role, where the time log "
                                  "lives (allowedWriters in %s)"
                                  % (actor, schema.MANIFEST_RELPATH))
    events = timing_mod.load(path)
    warnings = []
    if action in ("open", "add", "split"):
        split = args.do_split if action == "split" else None
        timing_mod.check(events, action, split)
        written = {}
        if args.from_spec:
            if args.rows_file:
                raise GovernanceError("--from-spec opens the log (--open), in place of "
                                      "--rows-file")
            specs = timing_mod.spec_rows(_read_spec(args.from_spec), args.item)
            written = {spec["id"]: {name: spec.pop(name) for name in timing_mod.WRITTEN_FIELDS
                                    if name in spec} for spec in specs}
        elif not args.rows_file:
            raise GovernanceError("--%s needs --rows-file: a JSON list of rows" % action)
        else:
            raw = textio.read_text(args.rows_file)
            if raw is None:
                raise GovernanceError("%s cannot be read" % args.rows_file)
            try:
                specs = json.loads(raw)
            except ValueError as exc:
                raise GovernanceError("%s is not JSON: %s" % (args.rows_file, exc))
        planned = timing_mod.plan_rows(specs, timing_mod.rows(events), added=(action != "open"))
        skipped = []
        past = timing_mod.history(directory, skipped)
        _skipped_logs(skipped)
        used = timing_mod.kinds(past)
        if not args.as_json:
            print("kinds in use: %s" % (", ".join("%s (%d)" % pair for pair in used.items())
                                         or "none yet"))
        if split is None:
            opening = dict({"event": action, "rows": [
                dict(row, **written.get(row["id"], {}))
                for row in timing_mod.price_rows(planned, past)]}, **extra)
            if action == "open":
                opening.update(_transcript_figures(args.dispatch, "open", events, None))
            timing_mod.append(path, opening)
            warnings = timing_mod.kindless_warnings(planned, used)
            _kindless_notes(warnings, args.as_json)
        else:
            # One line ends the row and adds its parts, so a cut-off write leaves neither.
            parts = [dict(spec, splitFrom=split) for spec in planned]
            timing_mod.append(path, {"event": "end", "row": split, "result": timing_mod.SPLIT,
                                     "rows": timing_mod.price_rows(parts, past)})
            warnings = timing_mod.kindless_warnings(parts, used)
            _kindless_notes(warnings, args.as_json)
    elif action in ("start", "wait", "resume", "end", "confirm", "timebox_reached", "park"):
        row_id = getattr(args, "do_" + action)
        timing_mod.check(events, event_name, row_id)
        event = dict({"event": event_name, "row": row_id}, **extra)
        if action == "end":
            event["result"] = args.result
        if action in ("resume", "end"):
            event.update(_transcript_figures(args.dispatch, action, events, row_id,
                                             has_tokens="tokens" in event))
        timing_mod.append(path, event)
    elif not events:
        raise GovernanceError("no time log for dispatch %s at %s; open one with --open"
                              % (args.dispatch, path))
    elif action == "summary":
        result = dict(timing_mod.summary(events, args.item or None),
                      log=os.path.relpath(path, args.root).replace(os.sep, "/"))
        return _emit(result, args.as_json,
                     lambda: timing_mod.summary_markdown(result, why=args.why))
    if action in _TIMING_WRITES:
        _after_write(reg, args.actor)
    moment = timing_mod.now()
    found = timing_mod.rows(timing_mod.load(path), moment)
    if args.as_json:
        payload = {"log": path, "now": timing_mod.stamp(moment),
                   "rows": [row.as_dict() for row in found]}
        if warnings:
            payload["warnings"] = warnings
        return _emit(payload, True)
    print(timing_mod.render_status(found, moment, compact=args.compact))
    return EXIT_OK


def cmd_combine(args) -> int:
    """Whether a set of roadmap items combines into one epic run. Read-only.

    Exit 0 when the combination is combinable, 1 when a blocking finding stands, 3 when
    the question cannot be answered (no register, a malformed selection).
    """
    items = [i for chunk in (args.items or []) for i in re.split(r"[,\s]+", chunk) if i]
    if args.old_lane:
        print("virtuoso: --lane is the old name of --workstream; it works until the next "
              "release", file=sys.stderr)
        args.workstream = args.workstream or args.old_lane
    if bool(items) == bool(args.workstream):
        raise GovernanceError("combine takes --items ID [ID ...] or --workstream W "
                              "[--from SEQ] [--to SEQ], not both and not neither")
    if (args.first is not None or args.last is not None) and not args.workstream:
        raise GovernanceError("--from and --to bound a --workstream selection")
    reg = _load(args.root)
    project_policy = policy_mod.load(reg.policy)
    selection = providers.work_register(reg, actor=args.actor)
    snap = selection.provider.snapshot()
    chosen, unknown, notes = combine_mod.select(snap, items=items, workstream=args.workstream,
                                                first=args.first, last=args.last)
    roadmap_text, roadmap_label = None, "the roadmap"
    try:
        roadmap_path = reg.resolve("roadmap")
        roadmap_label = os.path.relpath(roadmap_path, args.root).replace(os.sep, "/")
        roadmap_text = textio.read_text(roadmap_path)
    except RoleNotRegistered:
        pass
    charters, charters_note = _active_charters(reg)
    selected = ({"items": items} if items else
                {"workstream": args.workstream, "from": args.first, "to": args.last})
    combo = combine_mod.check(
        snap, chosen, unknown=unknown, selection=selected, notes=notes,
        read=lambda item: combine_mod.read_spec(reg, project_policy, item, roadmap_text,
                                                roadmap_label),
        charters=charters, effort_scale=project_policy.get("roadmap.effortScale"))
    payload = dict(combo.as_dict(), charters=charters_note, selectionSource=selection.as_dict())
    if args.as_json:
        _emit(payload, True)
        return EXIT_OK if combo.combinable else EXIT_CHECK_FAILED
    by_id = {m.item.id: m for m in combo.members}
    errors = [f for f in combo.findings if f["severity"] == "error"]
    print("combination: %s (%d item(s), %d workstream(s))"
          % ("COMBINABLE" if combo.combinable
             else "NOT COMBINABLE — %d blocking finding(s)" % len(errors),
             len(combo.members), len(combo.workstreams)))
    if combo.order:
        print("  serial order:")
        for number, item_id in enumerate(combo.order, start=1):
            member = by_id[item_id]
            item = member.item
            print("    %d. %s (%s)  seq %s · workstream %s · effort %s%s · %s"
                  % (number, item.title or "untitled", item.id,
                     item.sequence if item.sequence is not None else "-",
                     item.workstream or "-",
                     item.effort or "-",
                     " (%s h)" % item.effort_hours if item.effort_hours else "",
                     "%d file(s)" % len(member.spec.files) if member.files_known
                     else "files unknown"))
    if len(combo.workstreams) > 1:
        print("  workstreams that may run side by side:")
        for workstream in combo.workstreams:
            print("    " + " -> ".join(workstream))
    for edge in combo.edges:
        print("  %s before %s — %s" % (edge["before"], edge["after"], edge["why"]))
    effort = combo.effort
    if effort.get("computable"):
        print("  effort: %g points (%s)%s" % (effort["points"], effort["scale"],
                                              "; %g hours" % effort["hours"]
                                              if "hours" in effort else ""))
    elif "hours" in effort:
        print("  effort: %g hours (size words not computable — %s)"
              % (effort["hours"], "; ".join(effort.get("missingInputs", []))))
    else:
        print("  effort: not computable — %s" % "; ".join(effort.get("missingInputs", [])))
    for finding in combo.findings:
        print("  [%s] %s: %s" % (finding["severity"], finding["code"], finding["message"]))
    print("  charters: %s" % charters_note)
    print("  source: %s via %s, snapshot %s%s"
          % (snap.source, snap.provider, snap.taken_at, " (STALE)" if snap.stale else ""))
    return EXIT_OK if combo.combinable else EXIT_CHECK_FAILED


def _roadmap_text(reg, root) -> tuple[str | None, str]:
    try:
        path = reg.resolve("roadmap")
    except RoleNotRegistered:
        return None, "the roadmap"
    return textio.read_text(path), os.path.relpath(path, root).replace(os.sep, "/")


def cmd_structure(args) -> int:
    """Propose workstreams and deliverables (read-only), or apply an approved structure.

    ``--propose``: exit 0. ``--apply``: exit 0 when written (or nothing was approved), 1
    when it stopped before any write (a missing register column, an approved file that
    does not fit the register)."""
    reg = _load(args.root)
    project_policy = policy_mod.load(reg.policy)
    selection = providers.work_register(reg, actor=args.actor)
    provider = selection.provider
    snap = provider.snapshot()
    if args.propose:
        # The approved structure is checked first, as --apply checks the file it is given.
        problems = policy_mod.workstream_problems(project_policy.workstreams)
        if problems:
            _emit({"problems": problems, "provenance": snap.provenance()}, args.as_json,
                  lambda: "the approved structure is not usable:\n  " + "\n  ".join(problems))
            return EXIT_CHECK_FAILED
        roadmap_text, roadmap_label = _roadmap_text(reg, args.root)
        result = structure_mod.propose(
            snap, project_policy.workstreams, roadmap_text=roadmap_text,
            read=lambda item: combine_mod.read_spec(reg, project_policy, item, roadmap_text,
                                                    roadmap_label))
        # The same column check --apply runs, so the review can fix the register first.
        try:
            provider.require_columns(*structure_mod.FIELDS)
            result["registerColumns"] = {"ready": True, "missing": []}
        except CapabilityError as error:
            result["registerColumns"] = {"ready": False,
                                         "missing": error.detail.get("missing", []),
                                         "fix": str(error)}
        return _emit(result, args.as_json, lambda: json.dumps(result, indent=2,
                                                              ensure_ascii=True))

    text = textio.read_text(args.file) if args.file else None
    if text is None:
        raise GovernanceError("--apply needs --file <approved.json>, and %s cannot be read"
                              % (args.file or "no file was named"))
    # An empty file is a rejected proposal: nothing is written.
    approved = _json_object(text, "--file") if text.strip() else {}
    writes, untouched, problems = structure_mod.assignments(approved, snap)
    stop = {"applied": False, "untouched": untouched, "provenance": snap.provenance()}
    if problems:
        _emit(dict(stop, problems=problems), args.as_json,
              lambda: "nothing written:\n  " + "\n  ".join(problems))
        return EXIT_CHECK_FAILED
    if not approved.get("workstreams") and not writes:
        return _emit(dict(stop, note="nothing approved; nothing written"),
                     args.as_json, lambda: "nothing approved; nothing written")
    if approved.get("assignments"):
        try:   # every check that can refuse runs before the first write
            provider.require(providers.base.WRITE_STATUS)
            provider.require_columns(*structure_mod.FIELDS)
        except CapabilityError as error:
            _emit(dict(stop, problems=[str(error)], missing=error.detail.get("missing", [])),
                  args.as_json, lambda: "nothing written: %s" % error)
            return EXIT_CHECK_FAILED
    for key, value in (("roadmap.workstreams", approved["workstreams"]),
                       ("roadmap.hierarchy", list(structure_mod.FIELDS))):
        _set_policy(args.root, args.actor, key, value, apply=False)
    policy = [_set_policy(args.root, args.actor, key, value, apply=True)[0]
              for key, value in (("roadmap.workstreams", approved["workstreams"]),
                                 ("roadmap.hierarchy", list(structure_mod.FIELDS)))]
    written, plans = [], []
    for item, workstream, deliverable in writes:
        if hasattr(provider, "plan_mutation"):
            plans.append(provider.plan_mutation(
                "set-status", item.id, {"workstream": workstream, "deliverable": deliverable},
                revision=item.revision).as_dict())
        else:
            provider.assign(item.id, workstream, deliverable, revision=item.revision)
            written.append(item.id)
    result = dict(stop, applied=True, policy=policy, written=written, plans=plans)
    return _emit(result, args.as_json, lambda: json.dumps(result, indent=2, ensure_ascii=True))


DEFAULT_SNAPSHOT_OUT = "Virtuoso/work-register.snapshot.json"


def cmd_snapshot(args) -> int:
    if args.import_rows:
        return _import_snapshot(args)
    reg = _load(args.root)
    selection = providers.work_register(reg, actor=args.actor)
    snap = selection.provider.snapshot()
    out = args.out or DEFAULT_SNAPSHOT_OUT
    target = out if os.path.isabs(out) else os.path.join(args.root, out)
    snapshot_provider.write_snapshot(target, snap)
    print("snapshot written: %s (%d item(s), taken %s)"
          % (target, len(snap.items), snap.taken_at))
    return EXIT_OK


#: A snapshot import never writes over these: the live register, the record of
#: finished work, evidence, or an archive.
_SNAPSHOT_REFUSED_AUTHORITIES = ("live", "terminal", "evidence", "archive")


def _snapshot_target(reg, args) -> tuple[str, str]:
    """``(absolute path, label)`` the import writes: ``--out``, else the snapshot role
    ``policy.workRegister.snapshot`` names. Refuses a role that is not a snapshot."""
    if args.out:
        target = args.out if os.path.isabs(args.out) else os.path.join(args.root, args.out)
        return target, os.path.relpath(target, args.root).replace(os.sep, "/")
    name = str(policy_mod.load(reg.policy).get("workRegister.snapshot", "") or "")
    if not name:
        raise GovernanceError(
            "no snapshot role is named in policy.workRegister.snapshot, so there is nowhere "
            "registered to write the import. Pass --out <path>, or register a role with "
            "provider \"snapshot\" and name it in policy.workRegister.snapshot.")
    spec = reg.role(name)
    if spec is None or spec.is_external:
        raise GovernanceError("policy.workRegister.snapshot names %r, which is not a registered "
                              "local role" % name)
    if (spec.provider != "snapshot" or spec.authority in _SNAPSHOT_REFUSED_AUTHORITIES
            or spec.mutability in ("immutable", "append-only")):
        raise GovernanceError(
            "role %r (provider %s, authority %s, mutability %s) is not a snapshot the import "
            "may replace; its provider must be \"snapshot\", and it must not be live, "
            "terminal, evidence, archive, immutable or append-only"
            % (name, spec.provider, spec.authority, spec.mutability))
    return reg.resolve(name), spec.path


def _import_snapshot(args) -> int:
    """Build the canonical snapshot from the rows a host connector read. A write."""
    reg = _load(args.root)
    project_policy = policy_mod.load(reg.policy)
    rows_path = (args.import_rows if os.path.isabs(args.import_rows)
                 else os.path.join(args.root, args.import_rows))
    text = textio.read_text(rows_path)
    if text is None:
        raise GovernanceError("%s cannot be read as text" % args.import_rows)
    try:
        rows, read_at, is_page = snapshot_provider.parse_rows(text)
        taken_at = snapshot_provider.parse_taken_at(args.taken_at or read_at) \
            if (args.taken_at or read_at) else provider_base.utc_now()
    except ValueError as exc:
        raise GovernanceError("%s: %s" % (args.import_rows, exc))
    spec = reg.role(providers.WORK_REGISTER_ROLE)
    source = (spec.external if spec is not None and spec.is_external
              else os.path.relpath(rows_path, args.root).replace(os.sep, "/"))
    mapping = provider_mapping.Mapping.from_policy(project_policy.section("workRegister"))
    drift = {"missingColumns": [], "unmappedColumns": []}
    if is_page:
        rows, drift = _page_rows(args, rows, source, mapping,
                                 provider_mapping.canonical_field_mappings(
                                     project_policy.get("workRegister.fieldMappings") or {}))
    try:
        snap, report = snapshot_provider.from_rows(rows, mapping, source=source,
                                                   taken_at=taken_at,
                                                   parent_column=args.parent_column,
                                                   members=_epic_members(reg))
    except ValueError as exc:
        raise GovernanceError("%s: %s" % (args.import_rows, exc))
    report.missing_columns = drift["missingColumns"]
    report.unmapped_columns = drift["unmappedColumns"]
    target, label = _snapshot_target(reg, args)
    snapshot_provider.write_snapshot(target, snap)
    payload = dict(report.as_dict(), snapshot=label, source=source, takenAt=taken_at)
    if args.as_json:
        return _emit(payload, True)
    print("snapshot imported: %s (%d item(s) from %d row(s), taken %s)"
          % (label, report.items, report.rows, taken_at))
    print("  source: %s" % source)
    if report.members:
        print("  %d epic member(s) kept, nested under their epic row: %s"
              % (len(report.members),
                 ", ".join("%s under %s" % (m["id"], m["epicRow"]) for m in report.members)))
    if report.subitems:
        print("  %d subitem(s) kept out of the work list (parent column %r): %s"
              % (len(report.subitems), report.parent_column,
                 ", ".join("%s under %s" % (s["id"] or s["title"], s["parent"])
                           for s in report.subitems[:8])
                 + ("…" if len(report.subitems) > 8 else "")))
    elif not report.parent_column:
        print("  no parent column in the rows: if the register has subitems, include "
              "their parent reference or leave them out (--parent-column names it)")
    if report.without_id:
        print("  %d row(s) without an identifier skipped" % report.without_id)
    if report.unknown_status:
        print("  %d item(s) with a status outside the project's vocabulary — no ceremony "
              "can read them: %s"
              % (len(report.unknown_status),
                 ", ".join("%s (%r)" % (u["id"], u["status"]) for u in report.unknown_status)))
    if report.unmapped_fields:
        print("  no column feeds: %s (policy.workRegister.fieldMappings)"
              % ", ".join(report.unmapped_fields))
    for gone in report.missing_columns:
        print("[DRIFT] fieldMappings.%s names %r, which the board has no column for: fix "
              "policy.workRegister.fieldMappings before any mutation-plan writes that field"
              % (gone["field"], gone["column"]))
    for extra in report.unmapped_columns:
        print("[DRIFT] board column %r (%s) is mapped by nothing; its values are left out "
              "of the snapshot" % (extra["title"], extra["id"]))
    return EXIT_OK


def _page_rows(args, pages: list, source: str, mapping, declared: dict):
    """Title-keyed rows and the column drift from a connector's raw items pages."""
    if not args.columns:
        raise GovernanceError("%s is a raw items page, keyed by column id: pass the board's "
                              "column list with --columns <file> (the connector's board "
                              "information)" % args.import_rows)
    registered = re.search(r"board/(\d+)$", source or "")
    read = sorted({str((page.get("board") or {}).get("id") or "") for page in pages})
    if registered and read != [registered.group(1)]:
        raise GovernanceError("%s was read from board %s, but the registered work register is "
                              "board %s; nothing was written"
                              % (args.import_rows, ", ".join(r or "(none named)" for r in read),
                                 registered.group(1)))
    columns_path = (args.columns if os.path.isabs(args.columns)
                    else os.path.join(args.root, args.columns))
    columns = textio.read_text(columns_path)
    if columns is None:
        raise GovernanceError("%s cannot be read as text" % args.columns)
    try:
        return snapshot_provider.page_to_rows(pages, json.loads(columns), mapping, declared)
    except ValueError as exc:
        raise GovernanceError("%s: %s" % (args.import_rows, exc))


def cmd_deps(args) -> int:
    """Check the project's declared runtime dependencies (item 79)."""
    reg = _load(args.root)
    declared = policy_mod.load(reg.policy).section("dependencies")
    results = [r.as_dict() for r in dependencies.check(declared)]
    if args.as_json:
        return _emit({"dependencies": results}, True)
    if not results:
        print("no runtime dependencies declared")
        return EXIT_OK
    for row in results:
        print("%-14s %-10s %-10s %s"
              % (row["name"], row["required"] or "any", row["installed"] or "-",
                 "ok" if row["ok"] else row["reason"]))
    return EXIT_OK if all(r["ok"] for r in results) else EXIT_UNANSWERABLE


def cmd_protected(args) -> int:
    """Hash every protected file (item 62). Read-only."""
    reg = _load(args.root)
    snap = integrity.snapshot(reg)
    if args.as_json:
        return _emit(snap.as_dict(), True)
    if not snap.hashes:
        print("no protected files")
        return EXIT_OK
    for role, members in sorted(snap.roles.items()):
        print("%s:" % role)
        for rel in members:
            print("  %s  %s" % (snap.hashes.get(rel, "unreadable")[:16], rel))
    for rel in snap.unreadable:
        print("  UNREADABLE  %s" % rel)
    return EXIT_OK


def cmd_repo(args) -> int:
    """Read-only repository state and the repository-readiness finding."""
    reg = _load(args.root)
    project_policy = policy_mod.load(reg.policy)
    state = repostate.inspect(args.root, project_policy.section("git"))
    expected = [p for p in (args.expect or "").split(",") if p.strip()]
    finding = repostate.readiness(state, expected, project_policy.section("git"))
    payload = {"state": state.as_dict(), "readiness": finding,
               "policy": project_policy.section("git")}
    if args.as_json:
        return _emit(payload, True)
    if not state.is_repository:
        print("not a git repository: %s" % args.root)
        return EXIT_OK
    print("repository:     %s" % args.root)
    print("remote:         %s (%s)" % (state.remote or "none", state.remote_source))
    print("default branch: %s (%s)" % (state.default_branch or "unknown",
                                       state.default_branch_source))
    print("current branch: %s" % (state.current_branch or "(detached HEAD)"))
    print("worktrees:      %d%s" % (len(state.worktrees),
                                    "" if state.is_primary_worktree else " (not the primary tree)"))
    if state.ahead is not None:
        print("ahead/behind:   %d/%d" % (state.ahead, state.behind or 0))
    print("scoped dirty:   %s" % (", ".join(finding["scopedDirty"]) or "none"))
    print("unrelated dirty:%s" % (" " + ", ".join(finding["unrelatedDirty"])
                                  if finding["unrelatedDirty"] else " none (left untouched)"))
    print("readiness:      %s" % finding["result"])
    for problem in finding["problems"]:
        print("  - %s" % problem)
    return EXIT_OK


def _footprint_context(args) -> footprint_mod.Context:
    reg = _load(args.root)
    temp = reg.resolve("temp") if reg.role("temp") and not reg.role("temp").is_external else None
    evidence = [reg.resolve(spec.name) for spec in reg.roles.values()
                if spec.is_directory and not spec.is_external
                and (spec.authority in ("evidence", "archive")
                     or spec.name in ("evidence", "archive"))]
    epics = reg.resolve("epics") if reg.role("epics") and reg.role("epics").is_directory else None
    notes = []
    try:
        snap = providers.work_register(reg, actor=args.actor).provider.snapshot()
        live = {i.id for i in snap.items if not i.is_terminal}
    except (GovernanceError, OSError, ValueError) as exc:
        live = None
        notes.append("the work register could not be read (%s): every worktree on a "
                     "non-default branch is treated as in flight" % exc)
    ctx = footprint_mod.make_context(
        args.root, temp_role=temp, evidence_dirs=evidence, epics_dir=epics, live_items=live,
        policy_branch=str(policy_mod.load(reg.policy).section("git").get("defaultBranch") or ""))
    ctx.notes.extend(notes)
    return ctx


def _mib(size: int) -> str:
    return "%.1f MiB" % (size / 1048576.0)


def cmd_footprint(args) -> int:
    """The disk footprint (VIR-054). Read-only unless --remove/--extract with --apply."""
    if args.dispatch and (args.remove or args.extract):
        raise GovernanceError("footprint: --dispatch scopes the audit only; give --remove or "
                              "--extract a path without it")
    ctx = _footprint_context(args)
    if args.remove or args.extract:
        result = (footprint_mod.remove(ctx, args.remove, apply=args.apply) if args.remove
                  else footprint_mod.extract(ctx, args.extract, apply=args.apply))
        if args.as_json:
            return _emit(result, True)
        for key, value in result.items():
            print("%-13s %s" % (key + ":", value))
        return EXIT_OK
    report = footprint_mod.audit(ctx, dispatch=args.dispatch or None)
    if args.as_json:
        return _emit(report, True)
    print("footprint%s — %d candidate(s); default branch %s" % (
        " for " + args.dispatch if args.dispatch else "", len(report["candidates"]),
        report["defaultBranch"] or "unknown"))
    for cand in report["candidates"]:
        print("  %-11s %-9s %10s  %s" % (cand["class"], cand["kind"], _mib(cand["size"]),
                                         cand["path"]))
        print("              %s" % cand["reason"])
        if cand.get("next"):
            print("              next: %s" % cand["next"])
    for note in report["notes"]:
        print("note: %s" % note)
    print("free space: %s of %s" % (_mib(report["freeBytes"]), _mib(report["totalBytes"])))
    return EXIT_OK


def cmd_recovery(args) -> int:
    records = recovery.outstanding(os.path.abspath(args.root))
    if args.as_json:
        return _emit({"outstanding": records}, True)
    if not records:
        print("no outstanding recovery records")
        return EXIT_OK
    for record in records:
        print("%s  %s/%s" % (
            record.get("id"), record.get("operation"),
            record.get("item_id") or record.get("itemId")))
        if record.get("operation") == move_mod.OPERATION:
            created, pending = move_mod.item_states(record)
            print("    created: %s; pending: %s"
                  % (", ".join(created) or "none", ", ".join(pending) or "none"))
        for step in record.get("remaining_steps", []):
            print("    remaining: %s" % step)
        partial = (record.get("detail") or {}).get("partial") \
            if isinstance(record.get("detail"), dict) else None
        if isinstance(partial, dict):
            print("    partial: written %s; unwritten %s — plan the unwritten fields"
                  % (", ".join(partial.get("written") or []) or "none",
                     ", ".join(partial.get("unwritten") or []) or "none"))
    return EXIT_OK


def _json_object(raw: str, label: str) -> dict:
    try:
        value = json.loads(raw or "{}")
    except ValueError as exc:
        raise GovernanceError("%s must be valid JSON: %s" % (label, exc)) from exc
    if not isinstance(value, dict):
        raise GovernanceError("%s must be a JSON object" % label)
    return value


CROSSING_STEPS = ("append-terminal-record", "close-in-register", "verify-results")


def cmd_record_completion(args) -> int:
    """The close-out crossing's two record-keeping writes, in order, for a local
    register and ledger: append the terminal record, then close the item in the
    live register — then verify both from their sources.

    Previews without ``--apply``. Idempotent: a record already in the ledger for this
    item, or an item already completed, is reported and not repeated. A register
    write that fails after the ledger append leaves a recovery record naming the
    steps that remain. An external ledger is refused.

    With ``--ledger-only`` (an external register only) it appends and verifies the
    terminal record alone, Effort taken from the register snapshot, and never writes
    the register: the mutation handshake the host's connector executes closes the
    item. It opens a recovery record only when the appended record does not read
    back; a later handshake failure is covered by the handshake's own record. A
    local register refuses ``--ledger-only``, because this command closes it.
    """
    actor = getattr(args, "actor", "") or ""
    if not actor:
        raise CapabilityError("record-completion needs --actor: the ceremony closing the item")
    ledger_only = bool(getattr(args, "ledger_only", False))
    reg = _load(args.root)
    selection = providers.work_register(reg, actor=actor)
    provider = selection.provider
    external = hasattr(provider, "plan_mutation")
    if external and not ledger_only:
        raise CapabilityError(
            "the live register %r is external: close the item with `mutation-plan "
            "--operation record-completion`, the host's connector, and `mutation-confirm`"
            ", or append the terminal record alone with --ledger-only"
            % provider.name)
    if ledger_only and not external:
        raise CapabilityError("--ledger-only is for an external register: a local register "
                              "closes the item with record-completion itself")
    book = providers.terminal_ledger(reg)          # refuses an external ledger by name
    item = provider.get(args.item)
    if item is None:
        raise GovernanceError("%s is not in the live register (%s)" % (args.item, provider.source))
    prior = [r for r in book.records() if r.item_id == args.item and not r.corrects]
    # A completion is an ordinary record: only `terminalLedger.writers` may append one.
    # Refuse before the preview too, so a preview never promises a write the apply
    # would refuse. `correctionWriters` covers corrections, which this never is.
    if not prior and not book.may_append(actor):
        raise ledger_mod.LedgerError(
            "%s may not append an ordinary terminal record: policy.terminalLedger.writers "
            "names %s. A completion or a retirement corrects no record, so "
            "correctionWriters does not cover it. Route the record to /dispatch-closeout."
            % (actor, ", ".join(book.writers) or "nobody"),
            detail={"actor": actor, "writers": list(book.writers)})
    record = ledger_mod.LedgerRecord(record_id=book.next_record_id(), item_id=args.item,
                                     completed=args.date, result=args.result,
                                     evidence=args.evidence, effort_estimate=args.estimate,
                                     effort_actual=args.actual, effort=item.effort,
                                     effort_hours=item.effort_hours)
    completed_already = item.status == provider_base.COMPLETED
    plan = {"item": args.item, "actor": actor, "register": provider.source,
            "ledger": os.path.relpath(book.path, reg.root).replace(os.sep, "/"),
            "ledgerRecord": prior[0].as_dict() if prior else record.as_dict(),
            "appendRecord": not prior,
            "closeInRegister": not completed_already and not ledger_only,
            "ledgerOnly": ledger_only,
            "revision": args.revision or item.revision}
    if not args.apply:
        return _emit(dict(plan, applied=False), args.as_json, lambda: "\n".join([
            "preview — record-completion %s (run again with --apply):" % args.item,
            "  1. terminal ledger %s: %s" % (plan["ledger"], (
                "append %s (%s, %s, %s)" % (record.record_id, args.date, args.result,
                                             args.evidence))
                if not prior else "already holds %s — nothing to append" % prior[0].record_id),
            "  2. live register %s: %s" % (plan["register"], (
                "not written — close it with the mutation handshake") if ledger_only else (
                "record completion at revision %s" % plan["revision"])
                if not completed_already else "item already completed — nothing to change"),
            "  3. verify %s" % ("the ledger from its source" if ledger_only
                                else "both from their sources")]))

    done: list[str] = []
    if not prior:
        book.append(record, actor=actor)
    done.append("append-terminal-record")
    if ledger_only:
        in_ledger = [r for r in book.records() if r.item_id == args.item and not r.corrects]
        if not in_ledger:
            opened = recovery.open_record(
                args.root, operation="record-completion", item_id=args.item,
                completed_steps=list(done), remaining_steps=["verify-results"],
                detail={"register": provider.source, "ledger": plan["ledger"],
                        "ledgerOnly": True})
            raise GovernanceError("the terminal record did not read back from %s; recovery "
                                  "record %s" % (plan["ledger"], opened.id))
        done.append("verify-results")
        effort_recorded = in_ledger[0].effort == item.effort
        from tools.roadmap_visualizer.generate import refresh_board
        board_line = refresh_board(args.root)
        result = dict(plan, applied=True, steps=done, ledgerRecord=in_ledger[0].as_dict(),
                      effortRecorded=effort_recorded, board=board_line)
        return _emit(result, args.as_json, lambda: (
            "recorded %s: ledger %s (%s); register not written — close it with the "
            "mutation handshake%s%s"
            % (args.item, in_ledger[0].record_id, ", ".join(done),
               _effort_suffix(prior, effort_recorded, item.effort),
               ("\n" + board_line) if board_line else "")))
    if not completed_already:
        try:
            provider.record_completion(args.item, completed=args.date, evidence=args.evidence,
                                       revision=args.revision or item.revision)
        except GovernanceError as exc:
            opened = recovery.open_record(
                args.root, operation="record-completion", item_id=args.item,
                completed_steps=list(done),
                remaining_steps=list(CROSSING_STEPS[len(done):]),
                detail={"register": provider.source, "ledger": plan["ledger"],
                        "error": str(exc)})
            raise GovernanceError(
                "the terminal record is appended but the register refused the completion "
                "(%s). Recovery record %s names what remains; resolve it before re-running."
                % (exc, opened.id))
    done.append("close-in-register")
    after = provider.get(args.item)
    in_ledger = [r for r in book.records() if r.item_id == args.item and not r.corrects]
    if not in_ledger or after is None or after.status != provider_base.COMPLETED:
        opened = recovery.open_record(
            args.root, operation="record-completion", item_id=args.item,
            completed_steps=list(done), remaining_steps=["verify-results"],
            detail={"register": provider.source, "ledger": plan["ledger"]})
        raise GovernanceError("the writes did not read back (ledger: %s, register status: %s); "
                              "recovery record %s" % (bool(in_ledger),
                                                      after.status if after else "missing",
                                                      opened.id))
    done.append("verify-results")
    effort_recorded = in_ledger[0].effort == item.effort
    # The register and the ledger changed: a registered roadmap board follows them.
    # Best effort — a board that cannot be written is reported, never a failed record.
    from tools.roadmap_visualizer.generate import refresh_board
    board_line = refresh_board(args.root)
    result = dict(plan, applied=True, steps=done, ledgerRecord=in_ledger[0].as_dict(),
                  effortRecorded=effort_recorded, board=board_line)
    return _emit(result, args.as_json, lambda: "recorded %s: ledger %s, register %s (%s)%s%s"
                 % (args.item, in_ledger[0].record_id, after.status, ", ".join(done),
                    _effort_suffix(prior, effort_recorded, item.effort),
                    ("\n" + board_line) if board_line else ""))


def _effort_suffix(prior, effort_recorded, effort) -> str:
    if effort_recorded or not effort:
        return ""
    if prior:
        return ("; effort not recorded on %s, written before; append a correction carrying it"
                % prior[0].record_id)
    return "; effort not recorded: the ledger has no Effort column"


def _external_mutation_provider(args):
    if not args.actor:
        raise CapabilityError("an explicit ceremony actor is required for external mutations")
    selection = providers.work_register(_load(args.root), actor=args.actor)
    provider = selection.provider
    if not hasattr(provider, "plan_mutation"):
        raise CapabilityError(
            "provider %r performs local mutations and does not use host mutation plans"
            % provider.name)
    return provider


def _plan_fields(args) -> dict:
    """The planned fields, from ``--fields-file`` (UTF-8 JSON, which no shell can mangle)
    or ``--fields-json``."""
    if args.fields_file is not None:
        text = textio.read_text(args.fields_file) if args.fields_file else None
        if text is None:
            raise GovernanceError("%s cannot be read" % args.fields_file)
        return _json_object(text, "--fields-file")
    return _json_object(args.fields_json, "--fields-json")


def cmd_mutation_plan(args) -> int:
    """Create a revision-aware instruction and durable recovery record."""
    provider = _external_mutation_provider(args)
    plan = provider.plan_mutation(
        args.operation, args.item, _plan_fields(args),
        revision=args.revision, idempotency_key=args.idempotency_key)
    return _emit(plan.as_dict(), args.as_json,
                 lambda: json.dumps(plan.as_dict(), indent=2, ensure_ascii=True))


def cmd_mutation_confirm(args) -> int:
    """Record the host connector result; only success resolves recovery."""
    provider = _external_mutation_provider(args)
    if not hasattr(provider, "confirm"):
        raise CapabilityError("provider %r cannot confirm host mutations" % provider.name)
    # The record names the operation, item and key; a flag given must agree with it.
    record = recovery.get_record(os.path.abspath(args.root), args.recovery_id) or {}
    detail = record.get("detail") if isinstance(record.get("detail"), dict) else {}
    plan = providers.PendingMutation(
        operation=args.operation or str(detail.get("operation") or ""),
        register=provider.source,
        item_id=args.item or str(record.get("item_id") or ""),
        idempotency_key=args.idempotency_key or str(detail.get("idempotencyKey") or ""),
        recovery_id=args.recovery_id,
    )
    if args.written and args.outcome != "partial":
        raise GovernanceError("--written names the fields a --partial write landed")
    outcome = provider.confirm(
        plan, outcome=args.outcome, actual_revision=args.actual_revision,
        detail=_json_object(args.detail_json, "--detail-json"),
        provider_item_id=args.provider_id,
        written=[f.strip() for f in (args.written or "").split(",") if f.strip()])
    return _emit(outcome, args.as_json,
                 lambda: json.dumps(outcome, indent=2, ensure_ascii=True))


def cmd_mutation_abandon(args) -> int:
    """Resolve a plan that will not be executed, recording why. Nothing is sent."""
    provider = _external_mutation_provider(args)
    outcome = provider.abandon(args.recovery_id, args.reason)
    return _emit(outcome, args.as_json,
                 lambda: "abandoned %s (%s %s): %s" % (outcome["recoveryId"],
                                                      outcome["operation"], outcome["itemId"],
                                                      outcome["reason"]))


def cmd_create_item(args) -> int:
    """Bring a new item into a LOCAL work register. This is a write.

    An external register is never created into from here: it goes through the
    host handshake (`mutation-plan --operation create-item`, execute with the
    host's connector, `mutation-confirm`), so the refusal names that path.
    """
    if not args.actor:
        raise CapabilityError("an explicit ceremony actor is required to create a work item")
    selection = providers.work_register(_load(args.root), actor=args.actor)
    provider = selection.provider
    fields = _json_object(args.fields_json, "--fields-json")
    fields.setdefault("id", args.item)
    if str(fields.get("id") or "").strip() != args.item:
        raise CapabilityError("--item %r and fields.id %r disagree" % (args.item, fields.get("id")))
    if hasattr(provider, "plan_mutation"):
        raise CapabilityError(
            "external register %s is created into through the host handshake: run "
            "`mutation-plan --operation create-item --item %s --fields-json ...`, execute the "
            "instruction with the host's connector, then `mutation-confirm`."
            % (provider.source, args.item),
            detail={"register": provider.source, "operation": "create-item"})
    provider.require(provider_base.CREATE_ITEM)
    existed = provider.get(args.item) is not None
    item = provider.create_item(fields)
    payload = {"created": not existed, "item": item.as_dict(),
               "register": provider.source, "provider": provider.name}
    if args.as_json:
        return _emit(payload, True)
    print("%s %s in %s" % ("created" if payload["created"] else "already present:",
                           item.id, provider.source))
    print("  title:         %s" % (item.title or "(untitled)"))
    print("  status:        %s (%s)" % (item.status, item.raw_status or "—"))
    print("  specification: %s" % (item.written_status or "unknown"))
    return EXIT_OK


def cmd_epic_row(args) -> int:
    """Put an epic run on the belt as one row: create the epic row and nest its members
    under it. Preview by default; ``--apply`` writes a LOCAL register, or emits the host
    handshake (one plan per connector call) for an EXTERNAL one."""
    if not args.actor:
        raise CapabilityError("an explicit ceremony actor is required to place an epic row")
    reg = _load(args.root)
    try:
        epics = reg.resolve("epics")
    except RoleNotRegistered:
        raise CapabilityError("no epics role is registered, so no charter can be read; "
                              "register one (epic skill, *The packet*)")
    charter = epicrow_mod.find_charter(epics, args.packet)
    if charter is None:
        raise GovernanceError("no charter under %s names packet %r"
                              % (os.path.relpath(epics, reg.root), args.packet))
    selection = providers.work_register(reg, actor=args.actor)
    provider = selection.provider
    snap = provider.snapshot()
    if args.release:
        return _epic_row_release(args, charter, provider, snap)
    result = epicrow_mod.plan(charter, snap, root=reg.root)
    result["provenance"] = snap.provenance()
    external = hasattr(provider, "plan_mutation")
    if snap.stale:
        result["problems"].append("the register snapshot is stale (%s): refresh it first"
                                  % snap.stale_reason)
    work = bool(result["create"] or result["nest"])
    if work and not result["problems"]:
        try:        # every check that can refuse runs before the first write
            if result["create"]:
                provider.require(provider_base.CREATE_ITEM)
            if result["nest"]:
                provider.require(provider_base.WRITE_STATUS)
                provider.require_columns("member_of")
        except CapabilityError as error:
            result["problems"].append(str(error))
    result["applied"] = False
    result["plans"] = []
    if result["problems"] or not args.apply or not work:
        def text() -> str:
            lines = ["epic row %s for packet %s (%s)"
                     % (result["epicRow"] or "?", result["packet"], result["kind"])]
            if result["kind"] == epicrow_mod.KIND_ITEM and not result["problems"]:
                lines.append("  the item's own row stands for the run; nothing to write")
            if result["create"]:
                lines.append("  create: %s" % json.dumps(result["create"], ensure_ascii=True))
            elif result["exists"] and result["kind"] == epicrow_mod.KIND_COMBINATION:
                lines.append("  epic row already in the register")
            for dropped in result.get("dropped") or []:
                lines.append("  no column for %s: left off the epic row" % dropped)
            for member in result["nest"]:
                lines.append("  nest:   %s under %s" % (member["item"], result["epicRow"]))
            for member in result["nested"]:
                lines.append("  nested: %s (already)" % member)
            for problem in result["problems"]:
                lines.append("  [BLOCKED] %s" % problem)
            if work and not result["problems"]:
                lines.append("preview only: --apply writes it")
            return "\n".join(lines)
        _emit(result, args.as_json, text)
        return EXIT_CHECK_FAILED if result["problems"] else EXIT_OK

    epic_id = result["epicRow"]
    if external:
        if result["create"]:
            result["plans"].append(provider.plan_mutation(
                "create-item", epic_id, dict(result["create"])).as_dict())
        for member in result["nest"]:
            result["plans"].append(provider.plan_mutation(
                "set-status", member["item"], {"member_of": epic_id},
                revision=member["revision"]).as_dict())
    else:
        if result["create"]:
            provider.create_item(dict(result["create"]))
        for member in result["nest"]:
            provider.set_member_of(member["item"], epic_id, revision=member["revision"])
    result["applied"] = True

    def applied_text() -> str:
        if external:
            return ("%d plan(s) for %s: execute each with the host's connector, in order, "
                    "then `mutation-confirm --recovery-id <id>` each, then refresh the "
                    "snapshot\n%s" % (len(result["plans"]), provider.source,
                                      json.dumps(result["plans"], indent=2, ensure_ascii=True)))
        lines = ["epic row %s placed in %s" % (epic_id, provider.source)]
        lines += ["  nested %s" % m["item"] for m in result["nest"]]
        return "\n".join(lines)
    return _emit(result, args.as_json, applied_text)


def _epic_row_release(args, charter, provider, snap) -> int:
    """Return a stopped run's unfinished members to the belt: clear their nesting. The
    epic row itself is retired by the close-out, never here."""
    epic_id = charter["id"]
    release = [{"item": i.id, "revision": i.revision} for i in snap.items
               if i.member_of == epic_id and not i.is_terminal]
    result = {"packet": charter["packet"], "epicRow": epic_id, "release": release,
              "applied": False, "plans": [], "provenance": snap.provenance()}
    if args.apply and release:
        provider.require(provider_base.WRITE_STATUS)
        for member in release:
            if hasattr(provider, "plan_mutation"):
                result["plans"].append(provider.plan_mutation(
                    "set-status", member["item"], {"member_of": ""},
                    revision=member["revision"]).as_dict())
            else:
                provider.set_member_of(member["item"], "", revision=member["revision"])
        result["applied"] = True
    return _emit(result, args.as_json, lambda: "\n".join(
        ["release from epic row %s:" % epic_id]
        + ["  %s back on the belt" % m["item"] for m in release]
        + ([] if release else ["  nothing nested and unfinished"])
        + ([] if result["applied"] or not release else ["preview only: --apply writes it"])
        + ([json.dumps(result["plans"], indent=2, ensure_ascii=True)]
           if result["plans"] else [])))


def cmd_move_register(args) -> int:
    """Move the work register to another tool or file: preview (writes nothing),
    ``--plan [--apply]`` (the move record and the copies), ``--confirm`` (one copy)."""
    if args.confirm:
        if not args.recovery_id:
            raise GovernanceError("--confirm needs --recovery-id, the move record's id")
        outcome = move_mod.confirm(os.path.abspath(args.root), args.recovery_id, args.confirm,
                                   args.provider_id)
        return _emit(outcome, args.as_json, lambda: "%s %s as %s; pending: %s" % (
            "confirmed" if outcome["changed"] else "already confirmed:", outcome["item"],
            outcome["providerId"], ", ".join(outcome["pending"]) or "none — run --finish"))
    if args.abandon:
        if not args.recovery_id:
            raise GovernanceError("--abandon needs --recovery-id, the move record's id")
        outcome = move_mod.abandon(os.path.abspath(args.root), args.recovery_id, args.reason)
        return _emit(outcome, args.as_json, lambda: "abandoned move %s to %s: %s%s" % (
            outcome["recoveryId"], outcome["to"], outcome["reason"],
            "; already created there: " + ", ".join(outcome["created"])
            if outcome["created"] else ""))
    if args.finish:
        if not args.recovery_id:
            raise GovernanceError("--finish needs --recovery-id, the move record's id")
        return _print_move_finish(move_mod.finish(
            _load(args.root), args.recovery_id, rows_path=args.snapshot, apply=args.apply,
            actor=args.actor), args.as_json)
    if not (args.to and args.mappings):
        raise GovernanceError("move-register needs --to and --mappings (or --confirm, "
                              "--finish, --abandon)")
    reg = _load(args.root)
    mappings = move_mod.read_mappings(args.root, args.mappings)
    if args.plan:
        return _print_move_plan(move_mod.plan(reg, args.to, mappings, apply=args.apply,
                                              actor=args.actor), args.as_json)
    if args.apply:
        raise GovernanceError("--apply applies a --plan; a preview writes nothing")
    payload = move_mod.preview(reg, args.to, mappings)
    if args.as_json:
        return _emit(payload, True)
    print("move the work register: %s -> %s (%s)"
          % (payload["from"], payload["to"], payload["toProvider"]))
    for item in payload["open"]:
        print("  %-12s %s" % (item["id"], item["title"]))
    print("%d open items will be created; %d finished items stay in the ledger only"
          % (len(payload["open"]), payload["finished"]))
    print("read from %s, snapshot %s%s" % (payload["source"], payload["takenAt"],
                                           " (STALE)" if payload["stale"] else ""))
    print("Nothing was written.")
    return EXIT_OK


def _print_move_finish(payload: dict, as_json: bool) -> int:
    if as_json:
        return _emit(payload, True)
    print("move %s: %s -> %s — the new register matches the record"
          % (payload["recoveryId"], payload["from"], payload["to"]))
    print("  %-12s %-24s %s" % ("id", "status (before -> after)", "sequence (before -> after)"))
    for row in payload["table"]:
        print("  %-12s %-24s %s -> %s" % (
            row["id"], "%s -> %s" % (row["before"]["status"], row["after"]["status"]),
            row["before"]["sequence"], row["after"]["sequence"]))
    if not payload["applied"]:
        print("Nothing was written. Re-run with --apply to back up and repoint %s%s, and "
              "resolve the move record." % (payload["manifest"], " and write the snapshot "
                                            + payload["snapshot"] if payload["snapshot"] else ""))
        return EXIT_OK
    print("wrote:  %s" % ", ".join(payload["filesWritten"]))
    print("backup: %s" % payload["backup"])
    print("move record %s resolved" % payload["recoveryId"])
    for note in payload["notes"]:
        print("  note: %s" % note)
    return EXIT_OK


def _print_move_plan(payload: dict, as_json: bool) -> int:
    if as_json:
        return _emit(payload, True)
    record = payload["record"]
    print("move the work register: %s -> %s (%s)"
          % (payload["from"], payload["to"], payload["toProvider"]))
    for entry in record["items"]:
        if "instruction" in entry:
            print(json.dumps(entry["instruction"], indent=2, ensure_ascii=True))
        else:
            print("  %-10s %-12s %s" % (entry["state"], entry["id"], entry["title"]))
    if not payload["applied"]:
        print("%d open item(s) in the plan. Nothing was written. Re-run with --apply to write "
              "the move record%s." % (len(record["items"]), "" if payload["external"]
                                      else " and the new register's rows"))
        return EXIT_OK
    print("move record: %s (approved %s)" % (payload["recoveryId"], record["approvedAt"]))
    if payload["external"]:
        print("Execute each instruction with the host's connector, read the item back, then "
              "`move-register --confirm <ITEM-ID> --provider-id <id> --recovery-id %s`."
              % payload["recoveryId"])
    return EXIT_OK


def _json_value(raw: str, label: str):
    """Any JSON value. A policy value may be a list, string, number, or object, so
    this deliberately does not require an object the way ``_json_object`` does."""
    try:
        return json.loads(raw)
    except ValueError as exc:
        raise GovernanceError("%s must be valid JSON: %s" % (label, exc)) from exc


#: A key the raw policy block does not carry at all, as distinct from one set to null.
_ABSENT = object()


def _raw_policy_value(raw: dict | None, path: str):
    cursor = raw or {}
    for part in path.split("."):
        if not isinstance(cursor, dict) or part not in cursor:
            return _ABSENT
        cursor = cursor[part]
    return cursor


def cmd_policy_set(args) -> int:
    """Set one policy value in the manifest. Previews by default; ``--apply`` writes.

    Policy is the machine-readable half of a project rule. Until now the only way
    to set one was to hand-edit the manifest — which every ceremony is forbidden to
    do, and which skips validation, the backup, and the rollback. This routes it
    through the same transaction repair uses, so the ceremony that documents a
    previewed, backed-up write actually performs one.
    """
    if not args.actor:      # before the value, as it always was
        raise CapabilityError(
            "an explicit ceremony actor is required to set a policy value, for example "
            "--actor project-profile")
    value = _json_value(args.value_json, "--value-json")
    payload, plan, backup_set = _set_policy(args.root, args.actor, args.key, value,
                                            apply=args.apply)
    if args.as_json:
        return _emit(payload, True)
    if not args.apply:
        print(plan.render())
        print("Nothing was written. Re-run with --apply to write it.")
        return EXIT_OK
    withdrawing = payload["withdrawn"]
    print("policy.%s %s" % (args.key, "withdrawn" if withdrawing else "set"))
    print("  was:    %s" % json.dumps(payload["current"], ensure_ascii=True))
    print("  now:    %s" % ("(withdrawn)" if withdrawing
                            else json.dumps(value, ensure_ascii=True)))
    print("  wrote:  %s" % (", ".join(payload["filesWritten"]) or "(already that value)"))
    print("  backup: %s" % backup_set.relative_directory)
    print("  verified: read back from disk")
    return EXIT_OK


def _set_policy(root: str, actor: str, key: str, value, *, apply: bool):
    """Validate one policy value and, with ``apply``, write it backed up and read it
    back. Returns ``(payload, plan, backup set or None)``; a refusal raises before any
    write. ``policy-set`` and ``structure --apply`` share it."""
    if not actor:
        raise CapabilityError(
            "an explicit ceremony actor is required to set a policy value, for example "
            "--actor project-profile")
    reg = _load(root)
    if [f for f in reg.findings if f.severity == "error"]:
        raise GovernanceError(
            "this registry reports errors; run `virtuoso_preflight.py --mode repair` first. "
            "Writing policy onto an invalid registry buries the invalidity under a change "
            "that looks successful.")
    if not policy_mod.is_documented(key):
        raise GovernanceError(
            "policy.%s is not a documented key, so no ceremony reads it. Project-owned "
            "configuration belongs under an `x-` extension key." % key)

    before = policy_mod.load(reg.policy).get(key)
    # `null` on a project-named entry (a deadline) withdraws it. Anywhere else it
    # is a value like any other, and the type gate judges it.
    withdrawing = value is None and policy_mod.open_child(key)
    if withdrawing:
        if before is None:
            raise GovernanceError("policy.%s is not declared, so there is nothing to withdraw. "
                                  "Nothing was written." % key)
        candidate = policy_mod.withdraw(reg.policy, key)
    else:
        mismatch = policy_mod.type_problem(key, value)
        if mismatch:
            raise GovernanceError("%s Nothing was written." % mismatch)
        candidate = policy_mod.assign(reg.policy, key, value)
    problems = policy_mod.load(candidate).validate()
    if problems:
        raise GovernanceError("the resulting policy is not valid; nothing was written:\n  %s"
                              % "\n  ".join(problems))

    reg.policy = candidate
    plan = repair_mod.policy_plan(reg, key, before, value, withdraw=withdrawing)

    if not apply:
        return ({"key": key, "current": before, "proposed": value, "applied": False,
                 "plan": plan.as_dict()}, plan, None)

    from tools.governance import changes as changes_mod
    blocked = changes_mod.ready(reg)
    if blocked:
        raise GovernanceError("%s, so this change could not be recorded when it took effect; "
                              "nothing was written" % blocked)
    written, backup_set = repair_mod.apply_plan(reg, plan, label="policy-set", actor=actor)
    # Read the value back from disk. apply_plan re-validates what it wrote, but
    # "valid" is not "what was asked for", and a ceremony that is about to cite
    # this value — a deadline most of all — should know it landed. The raw block
    # is compared, not the merged policy: merging would fold defaults into a
    # partial mapping and report a correct write as a wrong one.
    landed = _raw_policy_value(registry_mod.load(root).policy, key)
    expected = _ABSENT if withdrawing else value
    if landed != expected:
        raise GovernanceError(
            "policy.%s was written, but the manifest on disk now reads %s instead of %s. "
            "The previous manifest is backed up in %s."
            % (key, "(absent)" if landed is _ABSENT else json.dumps(landed, ensure_ascii=True),
               "(absent)" if expected is _ABSENT else json.dumps(expected, ensure_ascii=True),
               backup_set.relative_directory))
    backup_mod.prune(root, keep=int(
        policy_mod.load(reg.policy).get("sweep.backupRetention", 10)))
    recorded = []
    try:
        for subject, old, new in _leaf_changes(key, before, None if withdrawing else value):
            entry = changes_mod.record_automatic(reg, changes_mod.line(
                "guard" if subject == "guards" or subject.startswith("guards.") else "policy",
                subject, old, new, actor))
            if entry:
                recorded.append(entry["id"])
    except Exception as exc:                          # the change and its line fail together
        backup_mod.restore(backup_set)
        raise GovernanceError("policy.%s could not be recorded in the change ledger (%s), so "
                              "the manifest was put back from %s; nothing was written"
                              % (key, exc, backup_set.relative_directory))
    return ({"key": key, "current": before, "proposed": value, "applied": True,
             "withdrawn": withdrawing, "verified": True,
             "filesWritten": written, "backup": backup_set.as_dict(),
             "change": recorded[0] if len(recorded) == 1 else (recorded or None)},
            plan, backup_set)


def _leaf_changes(key: str, before, after) -> list[tuple[str, object, object]]:
    """``(subject, old, new)`` for each leaf a policy write changes: a mapping is compared
    key by key (``guards.retry.enabled``), anything else as one value."""
    if isinstance(before, dict) or isinstance(after, dict):
        old = before if isinstance(before, dict) else {}
        new = after if isinstance(after, dict) else {}
        found = []
        for name in sorted(set(old) | set(new)):
            found += _leaf_changes("%s.%s" % (key, name), old.get(name), new.get(name))
        if not found and before != after:
            found = [(key, before, after)]
        return found
    return [] if before == after else [(key, before, after)]


def build_parser() -> argparse.ArgumentParser:
    # The global flags are attached to every subparser via `parents` so they work
    # both before and after the subcommand. They default to SUPPRESS so a
    # subparser that does NOT see the flag leaves the value the top-level parser
    # already captured — the usual `parents` trap is the subparser silently
    # re-defaulting `--root` back to the working directory.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", default=argparse.SUPPRESS)
    common.add_argument("--actor", default=argparse.SUPPRESS,
                        help="the ceremony asking (gates writability)")
    common.add_argument("--json", dest="as_json", action="store_true",
                        default=argparse.SUPPRESS)

    # NOTE: do not call parser.set_defaults() for these — set_defaults mutates the
    # shared Action objects `parents` handed to every subparser, which would turn
    # their SUPPRESS defaults back into concrete ones and reintroduce the clobber.
    # Defaults are applied in main() instead.
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0], parents=[common])
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("roles", parents=[common]).set_defaults(func=cmd_roles)

    resolve = sub.add_parser("resolve", parents=[common])
    resolve.add_argument("role")
    resolve.set_defaults(func=cmd_resolve)

    overlays = sub.add_parser("overlays", parents=[common])
    overlays.add_argument("--for", dest="for_path", default="",
                          help="a shipped file's plugin-relative path, e.g. agents/<Agent>.md")
    overlays.add_argument("--scaffold", action="store_true",
                          help="print an overlay skeleton (writes nothing; redirect it "
                               "yourself). With --for, prints that one file's content.")
    overlays.set_defaults(func=cmd_overlays)

    policy_set = sub.add_parser("policy-set", parents=[common])
    policy_set.add_argument("key", help="dotted policy key, e.g. rubric.extensions")
    policy_set.add_argument("--value-json", required=True,
                            help='the new value as JSON, e.g. \'["db-migration"]\'')
    policy_set.add_argument("--apply", action="store_true",
                            help="write it; without this the change is previewed only")
    policy_set.set_defaults(func=cmd_policy_set)

    provider = sub.add_parser("provider", parents=[common])
    provider.add_argument("--role", default="workRegister")
    provider.set_defaults(func=cmd_provider)

    items = sub.add_parser("items", parents=[common])
    items.add_argument("--all", action="store_true", help="include terminal items")
    items.set_defaults(func=cmd_items)

    sub.add_parser("next", parents=[common]).set_defaults(func=cmd_next)

    combine = sub.add_parser("combine", parents=[common])
    combine.add_argument("--items", nargs="+", default=[], metavar="ID",
                         help="the roadmap items to combine (space- or comma-separated)")
    combine.add_argument("--workstream", default="",
                         help="combine the active items of one workstream")
    # The pre-1.15.0 spelling, read for one release (cmd_combine warns).
    combine.add_argument("--lane", dest="old_lane", default="", help=argparse.SUPPRESS)
    combine.add_argument("--from", dest="first", type=int, default=None, metavar="SEQ",
                         help="with --workstream: the first sequence number to include")
    combine.add_argument("--to", dest="last", type=int, default=None, metavar="SEQ",
                         help="with --workstream: the last sequence number to include")
    combine.set_defaults(func=cmd_combine)

    structure = sub.add_parser("structure", parents=[common])
    mode = structure.add_mutually_exclusive_group(required=True)
    mode.add_argument("--propose", action="store_true",
                      help="propose workstreams and deliverables from the active items "
                           "(read-only)")
    mode.add_argument("--apply", action="store_true",
                      help="write the approved structure: policy, then the register")
    structure.add_argument("--file", default="", help="with --apply: the approved JSON")
    structure.set_defaults(func=cmd_structure)
    kpis_parser = sub.add_parser("kpis", parents=[common])
    kpis_parser.add_argument("--why", action="store_true",
                             help="under each figure: how it was calculated and what it assumes")
    kpis_parser.set_defaults(func=cmd_kpis)
    cost_parser = sub.add_parser("cost", parents=[common])
    cost_parser.add_argument("--dispatch", default="",
                             help="one dispatch: orchestration apart, each row beside its time")
    cost_parser.add_argument("--last", type=int, default=10,
                             help="without --dispatch: how many closed dispatches (default 10)")
    cost_parser.add_argument("--why", action="store_true",
                             help="how each figure was calculated and what it assumes")
    cost_parser.set_defaults(func=cmd_cost)
    changes_parser = sub.add_parser("changes", parents=[common])
    changes_mode = changes_parser.add_mutually_exclusive_group()
    changes_mode.add_argument("--record", action="store_true",
                              help="record a change made by hand (preview; --apply writes)")
    changes_mode.add_argument("--undo", default="", metavar="CH-NNN",
                              help="record that a change in force was undone")
    changes_parser.add_argument("--kind", default="manual", choices=(
        "guard", "policy", "lesson", "standing-rule", "plugin-version", "manual"))
    changes_parser.add_argument("--subject", default="", help="with --record: what changed")
    changes_parser.add_argument("--from-json", default="", help="with --record: the old value")
    changes_parser.add_argument("--to-json", default="", help="with --record: the new value")
    changes_parser.add_argument("--note", default="", help="why, in a line")
    changes_parser.add_argument("--host", action="append", default=[],
                                help="with --record: a host the change covers (repeat); "
                                     "none means every host")
    changes_parser.add_argument("--apply", action="store_true", help="write the line")
    changes_parser.set_defaults(func=cmd_changes)
    questions_parser = sub.add_parser("questions", parents=[common])
    questions_mode = questions_parser.add_mutually_exclusive_group()
    questions_mode.add_argument("--append", default=None, metavar="FILE",
                                help="a JSON list of events: all are written, or none "
                                     "(preview; --apply writes)")
    questions_mode.add_argument("--due", action="store_true",
                                help="checks whose date has come, held questions, and "
                                     "unanswered ones with their age")
    questions_mode.add_argument("--note", action="store_true",
                                help="the note left before the last sleep, and nothing else")
    questions_mode.add_argument("--coverage", default=None, metavar="ROUND",
                                help="the domains that round neither asked about nor read for "
                                     "(exit 1 when there is one)")
    questions_mode.add_argument("--totals", action="store_true",
                                help="questions by answer, and changes by their latest result")
    questions_mode.add_argument("--check", action="store_true",
                                help="every line that breaks a rule (exit 1 when there is one)")
    questions_parser.add_argument("--date", default=None, metavar="YYYY-MM-DD",
                                  help="with --due or --totals: judge check dates on this day")
    questions_parser.add_argument("--log", default=None, metavar="PATH",
                                  help="the log file, outside every project, when the watched "
                                       "one registers no questionLog role")
    questions_parser.add_argument("--apply", action="store_true", help="write the events")
    questions_parser.set_defaults(func=cmd_questions)
    guards_parser = sub.add_parser("guards", parents=[common])
    guards_parser.add_argument("--dispatch", required=True, help="the dispatch")
    guards_mode = guards_parser.add_mutually_exclusive_group()
    guards_mode.add_argument("--tried", action="store_true",
                             help="what the dispatch tried and dropped, from its transcripts")
    guards_mode.add_argument("--copy", action="store_true",
                             help="copy its receipts into guardLog (preview; --apply writes)")
    guards_mode.add_argument("--context", action="store_true",
                             help="the top-level conversation's context now (read-only)")
    guards_parser.add_argument("--model", default="",
                               help="with --context: price the reload a switch to MODEL costs")
    guards_parser.add_argument("--apply", action="store_true", help="with --copy: write")
    guards_parser.set_defaults(func=cmd_guards)
    progress_parser = sub.add_parser("progress", parents=[common])
    progress_mode = progress_parser.add_mutually_exclusive_group()
    progress_mode.add_argument("--plan", default=None, metavar="FILE",
                               help="open or resume --run from a plan the skill wrote (JSON)")
    progress_mode.add_argument("--from-spec", default=None, metavar="PATH",
                               help="open or resume --run from a specification's milestones")
    progress_mode.add_argument("--from-charter", default=None, metavar="PATH",
                               help="open or resume --run from an epic charter's milestones")
    progress_mode.add_argument("--milestone", default=None, metavar="ID",
                               help="move one milestone of --run to --state")
    progress_mode.add_argument("--step", default=None, metavar="ID",
                               help="move one step of --run's current milestone to --state")
    progress_mode.add_argument("--complete", action="store_true",
                               help="end --run COMPLETE, after its completion check passed "
                                    "(needs --evidence)")
    progress_mode.add_argument("--stop", default=None, metavar="REASON",
                               help="end --run STOPPED, with a one-word reason")
    progress_mode.add_argument("--clear", action="store_true",
                               help="remove this session's end line")
    progress_mode.add_argument("--check-milestones", default=None, metavar="PATH",
                               help="the milestones a specification or charter carries "
                                    "(read-only; rubric U11)")
    progress_parser.add_argument("--run", default=None,
                                 help="the dispatch or epic id; reading, the one run to show")
    progress_parser.add_argument("--state", default=None,
                                 help="with --milestone / --step: queued, active, done, blocked")
    progress_parser.add_argument("--label", default=None,
                                 help="with --milestone / --step: its label (adds one the plan "
                                      "did not list)")
    progress_parser.add_argument("--title", default=None, help="opening: the run's title")
    progress_parser.add_argument("--colors", default=None, metavar="FIRST,SECOND",
                                 help="opening: the run's colour pair, overriding the palette")
    progress_parser.add_argument("--item", default=None,
                                 help="with --from-spec / --check-milestones: the item, for a "
                                      "specification stored inline in a roadmap")
    progress_parser.add_argument("--charter", action="store_true",
                                 help="with --check-milestones: PATH is an epic charter")
    progress_parser.add_argument("--evidence", default=None,
                                 help="with --complete: the completion check that passed")
    progress_parser.add_argument("--session", default=None,
                                 help="with --clear or reading: the session, by id")
    progress_parser.add_argument("--width", type=int, default=None,
                                 help="reading: fit each line to this many columns, as the band does")
    progress_parser.set_defaults(func=cmd_progress)
    results_parser = sub.add_parser("results", parents=[common])
    results_parser.add_argument("change", nargs="?", default="",
                                help="one change (CH-NNN); every change when omitted")
    results_parser.add_argument("--why", action="store_true",
                                help="how each verdict was worked out")
    results_parser.set_defaults(func=cmd_results)

    closeout = sub.add_parser("closeout", parents=[common])
    closeout.add_argument("--item", required=True)
    closeout.add_argument("--date", required=True)
    closeout.add_argument("--lesson-prefix", default="",
                          help="override policy.lessons.idPrefix (default SRL)")
    closeout.add_argument("--prepare", action="store_true",
                          help="create the close-out directory (a write; off by default)")
    closeout.set_defaults(func=cmd_closeout)

    review = sub.add_parser("review", parents=[common],
                            help="where a roadmap review writes its records (read-only)")
    review.add_argument("--date", default="",
                        help="the review's UTC date, YYYY-MM-DD (default: today, UTC)")
    review.set_defaults(func=cmd_review)

    lessons = sub.add_parser("lessons", parents=[common])
    lessons.add_argument("--open", action="store_true", help="live lessons only")
    lessons.add_argument("--check", default="", metavar="PATH",
                         help="check a specification (rubric U9) or, with --closeout, a "
                              "close-out report")
    lessons.add_argument("--item", default="",
                         help="the item: locates an inline specification, names the item(s) "
                              "a close-out closes (comma-separated for a combined epic), "
                              "names the item a link record points to, or filters the "
                              "listing to the lessons recorded from it")
    lessons.add_argument("--closeout", action="store_true",
                         help="check a close-out's Lessons section instead of a "
                              "specification's Lessons applied")
    lessons.add_argument("--hygiene", action="store_true",
                         help="what to merge, retire, tidy, record or repair "
                              "(governance-sweep)")
    lessons.add_argument("--candidates", action="store_true",
                         help="lessons that have earned promotion or revision (roadmap-review)")
    lessons.add_argument("--record-status", default="", metavar="ID",
                         help="append a status record for ID (with --status, --actor)")
    lessons.add_argument("--record-link", default="", metavar="ID",
                         help="append a link record: ID was recorded from --item (with --actor)")
    lessons.add_argument("--status", default="",
                         help="the status to record: Promoted -> <rule> / Retired — <why> / "
                              "Superseded -> <ID> / Observation")
    lessons.add_argument("--date", default="",
                         help="the record's date (default: today, UTC)")
    lessons.add_argument("--apply", action="store_true",
                         help="append the record (without it, --record-status and "
                              "--record-link preview)")
    lessons.set_defaults(func=cmd_lessons)

    holding = sub.add_parser("holding", parents=[common])
    holding.add_argument("--open", action="store_true",
                         help="only entries not yet absorbed or withdrawn")
    holding.add_argument("--check", default="", metavar="PATH",
                         help="check one held plan (an entry id or a path)")
    holding.add_argument("--next-id", action="store_true",
                         help="the next provisional item identifier")
    holding.add_argument("--record", default="", metavar="ENTRY",
                         help="append a trail row to ENTRY (with --state, --actor)")
    holding.add_argument("--state", default="",
                         help="the state to record: %s" % ", ".join(holding_mod.STATES))
    holding.add_argument("--note", default="", help="the trail row's note (one line)")
    holding.add_argument("--date", default="", help="the row's date (default: today, UTC)")
    holding.add_argument("--apply", action="store_true",
                         help="append the row (without it, --record previews)")
    holding.set_defaults(func=cmd_holding)

    session = sub.add_parser("session", parents=[common])
    session.add_argument("--gate", action="store_true",
                         help="name what still runs in this session (read-only)")
    session.add_argument("--inventory", action="store_true",
                         help="this session's files, apart from another session's (read-only)")
    session.add_argument("--record", default="", metavar="FILE",
                         help="verify a session record's destinations (--actor preserve-session)")
    session.add_argument("--marker", default="",
                         help="the preserve-session:<8 hex> marker printed in this session")
    session.add_argument("--apply", action="store_true",
                         help="keep the verified record in sessionRecords and say safe to clear")
    session.set_defaults(func=cmd_session)

    timing = sub.add_parser("timing", parents=[common])
    timing.add_argument("--dispatch", default="",
                        help="the dispatch the log belongs to (every action but --kinds)")
    timing.add_argument("--sprint", dest="sprint_alias", default="",
                        help=argparse.SUPPRESS)   # 1.14 name, kept for one release
    timing.add_argument("--why", action="store_true",
                        help="with --summary: how each total was calculated")
    timing_action = timing.add_mutually_exclusive_group(required=True)
    timing_action.add_argument("--open", dest="do_open", action="store_true",
                               help="open the log from the first task listing (--rows-file)")
    timing_action.add_argument("--add", dest="do_add", action="store_true",
                               help="add rows mid-run (--rows-file); each takes the next number")
    timing_action.add_argument("--start", dest="do_start", type=int, metavar="N",
                               help="row N starts now")
    timing_action.add_argument("--wait", dest="do_wait", type=int, metavar="N",
                               help="row N waits on the owner from now")
    timing_action.add_argument("--resume", dest="do_resume", type=int, metavar="N",
                               help="row N resumes work now")
    timing_action.add_argument("--end", dest="do_end", type=int, metavar="N",
                               help="row N ends now (with --result)")
    timing_action.add_argument("--status", dest="do_status", action="store_true",
                               help="the header and every row: predicted and measured minutes")
    timing_action.add_argument("--kinds", dest="do_kinds", action="store_true",
                               help="the kind names already in use, with their measured runs")
    timing_action.add_argument("--summary", dest="do_summary", action="store_true",
                               help="the close-out's Time table; with --json, the ledger's "
                                    "estimate and actual")
    timing_action.add_argument("--confirm", dest="do_confirm", type=int, metavar="N",
                               help="the owner confirms flagged row N was real work")
    timing_action.add_argument("--timebox-reached", dest="do_timebox_reached", type=int,
                               metavar="N", help="frontier row N has worked its timebox "
                                                 "(refused until the clock says so)")
    timing_action.add_argument("--split", dest="do_split", type=int, metavar="N",
                               help="end row N as split and add its parts (--rows-file), "
                                    "each carrying splitFrom N")
    timing_action.add_argument("--check", dest="do_check", action="store_true",
                               help="the log against its own promises: exit 0 clean, 1 with "
                                    "findings (a number used twice, done without evidence, "
                                    "parked without a reason, a row still running), 2 usage")
    timing_action.add_argument("--park", dest="do_park", type=int, metavar="N",
                               help="set aside row N, not yet started, which the run will not "
                                    "do (with --reason); the close-out files it as a finding")
    timing_action.add_argument("--backfill", dest="do_backfill", action="store_true",
                               help="record the cost of other dispatches' closed, settled time "
                                    "logs from the transcripts the host still keeps (a write; "
                                    "never run by another timing write)")
    timing_action.add_argument("--rows-from-spec", dest="do_rows_from_spec", metavar="SPEC",
                               help="read a specification's task list (rubric U10): its "
                                    "priced rows and total line, or exit 1 naming what is "
                                    "missing")
    timing.add_argument("--from-spec", default="", metavar="SPEC",
                        help="with --open: the rows from a specification's task list, "
                             "keeping its ids and its written price")
    timing.add_argument("--item", default="",
                        help="with --summary: only this item's rows (a combined epic); with "
                             "--rows-from-spec or --from-spec: the item whose inline "
                             "specification holds the task list")
    timing.add_argument("--rows-file", default="", metavar="PATH",
                        help="a JSON list of rows: id, title, owner, tier, effort, item, "
                             "parallel, and optional kind, estimate (minutes), class, model, "
                             "host, specRevision, group, and a frontier row's timebox "
                             "(minutes) and onTimebox")
    timing.add_argument("--result", default="done",
                        choices=[r for r in timing_mod.RESULTS if r != timing_mod.SPLIT],
                        help="how the row ended (with --end)")
    timing.add_argument("--reason", default=None,
                        help="why row N waits (with --wait, required): "
                             + ", ".join(timing_mod.WAIT_REASONS)
                             + "; why row N is parked (with --park, required, in words)")
    timing.add_argument("--compact", action="store_true",
                        help="with --status: past %d rows, the header, every row not done "
                             "and the last %d done" % (timing_mod.COMPACT_ABOVE,
                                                        timing_mod.COMPACT_DONE_KEPT))
    timing.add_argument("--evidence", default=None,
                        help="what proves row N (with --end): a test, a command's output, a "
                             "commit")
    timing.add_argument("--origin", default=None, choices=list(timing_mod.ORIGINS),
                        help="where added rows came from (with --add; default added): "
                             "labelled +N, RN or AN")
    timing.add_argument("--model", default=None,
                        help="the model at work on the row (with --start or --resume)")
    timing.add_argument("--host", default=None,
                        help="the host running the row (with --start or --resume)")
    timing.add_argument("--tokens", default=None, metavar="COUNT",
                        help="the host's reported token count for the row (with --end); "
                             "a count, never minutes")
    timing.set_defaults(func=cmd_timing)

    completion = sub.add_parser("record-completion", parents=[common])
    completion.add_argument("--item", required=True)
    completion.add_argument("--date", required=True, help="YYYY-MM-DD the item completed")
    completion.add_argument("--result", required=True, help="the ledger's result word")
    completion.add_argument("--evidence", default="", help="the close-out artifact")
    completion.add_argument("--estimate", default="",
                            help="the effort the specification estimated, as a duration (90m, 1.5h)")
    completion.add_argument("--actual", default="",
                            help="the effort it took, as a duration (the close-out's runtime)")
    completion.add_argument("--revision", default="",
                            help="the revision read in Wave 1 (default: the current one)")
    completion.add_argument("--ledger-only", action="store_true",
                            help="external register: append and verify the terminal record "
                                 "only; the mutation handshake closes the item")
    completion.add_argument("--apply", action="store_true",
                            help="perform the writes (without it, previews)")
    completion.set_defaults(func=cmd_record_completion)

    snapshot = sub.add_parser("snapshot", parents=[common])
    snapshot.add_argument("--out", default="",
                          help="where to write (default %s; with --import, the snapshot "
                               "role policy.workRegister.snapshot names)" % DEFAULT_SNAPSHOT_OUT)
    snapshot.add_argument("--import", dest="import_rows", default="", metavar="ROWS",
                          help="build the snapshot from rows a host connector read: a JSON "
                               "list of row objects keyed by the register's own columns, or "
                               "{\"takenAt\": ..., \"rows\": [...]}, or the connector's raw "
                               "items page(s) with --columns")
    snapshot.add_argument("--columns", default="", metavar="PATH",
                          help="with a raw items page: the board's column list ({id, title} "
                               "objects, or the connector's board information)")
    snapshot.add_argument("--taken-at", default="",
                          help="when the connector read the rows (ISO 8601 with an offset; "
                               "default: the rows file's takenAt, else now)")
    snapshot.add_argument("--parent-column", default="",
                          help="the column holding a subitem's parent (default: Parent, "
                               "Parent Item, parent_id and similar)")
    snapshot.set_defaults(func=cmd_snapshot)

    repo = sub.add_parser("repo", parents=[common])
    repo.add_argument("--expect", default="",
                      help="comma-separated paths this work is expected to touch")
    repo.set_defaults(func=cmd_repo)

    footprint = sub.add_parser("footprint", parents=[common])
    footprint.add_argument("--dispatch", default="", metavar="ITEM-ID",
                           help="only this run's worktrees (branch ITEM-ID or ITEM-ID-*), and "
                                "the basetemp and temp-role folders made since its merge base")
    action = footprint.add_mutually_exclusive_group()
    action.add_argument("--remove", default="", metavar="PATH",
                        help="remove one redundant or regenerable candidate (preview)")
    action.add_argument("--extract", default="", metavar="PATH",
                        help="write a git tree's unique commits as patches (preview)")
    footprint.add_argument("--apply", action="store_true",
                           help="with --remove or --extract: perform it")
    footprint.set_defaults(func=cmd_footprint)

    sub.add_parser("deps", parents=[common]).set_defaults(func=cmd_deps)
    sub.add_parser("protected", parents=[common]).set_defaults(func=cmd_protected)
    sub.add_parser("recovery", parents=[common]).set_defaults(func=cmd_recovery)

    create_item = sub.add_parser("create-item", parents=[common])
    create_item.add_argument("--item", required=True)
    create_item.add_argument("--fields-json", required=True,
                             help="canonical field names; extra keys are project columns")
    create_item.set_defaults(func=cmd_create_item)

    epic_row = sub.add_parser("epic-row", parents=[common])
    epic_row.add_argument("--packet", required=True,
                          help="the packet's directory name or identifier")
    epic_row.add_argument("--apply", action="store_true",
                          help="write it (a LOCAL register) or emit the host handshake")
    epic_row.add_argument("--release", action="store_true",
                          help="un-nest a stopped run's unfinished members instead")
    epic_row.set_defaults(func=cmd_epic_row)

    mutation_plan = sub.add_parser("mutation-plan", parents=[common])
    mutation_plan.add_argument("--operation", required=True, choices=MUTATION_OPERATIONS)
    mutation_plan.add_argument("--item", required=True)
    plan_fields = mutation_plan.add_mutually_exclusive_group(required=True)
    plan_fields.add_argument("--fields-json", help="the fields as a JSON object")
    plan_fields.add_argument("--fields-file", metavar="PATH",
                             help="the fields as a UTF-8 JSON file (safe from shell quoting)")
    mutation_plan.add_argument("--revision", default="")
    mutation_plan.add_argument("--idempotency-key", default="")
    mutation_plan.set_defaults(func=cmd_mutation_plan)

    mutation_confirm = sub.add_parser("mutation-confirm", parents=[common])
    mutation_confirm.add_argument("--recovery-id", required=True,
                                  help="the plan's record; it supplies the three below")
    mutation_confirm.add_argument("--operation", default="", choices=MUTATION_OPERATIONS,
                                  help="optional; must match the record")
    mutation_confirm.add_argument("--item", default="", help="optional; must match the record")
    mutation_confirm.add_argument("--idempotency-key", default="",
                                  help="optional; must match the record")
    mutation_confirm.add_argument("--actual-revision", default="")
    mutation_confirm.add_argument("--provider-id", default="",
                                  help="the identifier the external system assigned (creations)")
    mutation_confirm.add_argument("--detail-json", default="{}")
    confirmation = mutation_confirm.add_mutually_exclusive_group(required=True)
    confirmation.add_argument(
        "--succeeded", dest="outcome", action="store_const", const="succeeded",
        help="the host connector mutation succeeded")
    confirmation.add_argument(
        "--failed", dest="outcome", action="store_const", const="failed",
        help="the host connector mutation failed; leave recovery outstanding")
    confirmation.add_argument(
        "--partial", dest="outcome", action="store_const", const="partial",
        help="some fields landed (--written); the record stays outstanding until a plan "
             "for the rest supersedes it")
    mutation_confirm.add_argument("--written", default="", metavar="FIELD[,FIELD...]",
                                  help="with --partial: the fields the read-back shows landed")
    mutation_confirm.set_defaults(func=cmd_mutation_confirm)

    mutation_abandon = sub.add_parser("mutation-abandon", parents=[common])
    mutation_abandon.add_argument("--recovery-id", required=True)
    mutation_abandon.add_argument("--reason", required=True,
                                  help="why the plan will not be executed")
    mutation_abandon.set_defaults(func=cmd_mutation_abandon)

    move_register = sub.add_parser("move-register", parents=[common])
    move_register.add_argument("--to", default="",
                               help="the new register: <scheme>:<id>, csv, markdown, xlsx, or "
                                    "a .csv, .md or .xlsx path in the project")
    move_register.add_argument("--mappings", default="", metavar="FILE",
                               help="JSON {fieldMappings, statusMappings} for the new register; "
                                    "fieldMappings must name id, title and status")
    move_register.add_argument("--plan", action="store_true",
                               help="the move record and one create instruction per open item "
                                    "(a local target: its rows); writes only with --apply")
    move_register.add_argument("--apply", action="store_true",
                               help="with --plan: write the move record (and a local target's "
                                    "rows)")
    move_register.add_argument("--confirm", default="", metavar="ITEM-ID",
                               help="mark one item created after reading it back (with "
                                    "--provider-id, --recovery-id)")
    move_register.add_argument("--provider-id", default="",
                               help="with --confirm: the identifier the new register gave it")
    move_register.add_argument("--recovery-id", default="",
                               help="with --confirm or --finish: the move record")
    move_register.add_argument("--finish", action="store_true",
                               help="compare the new register with the record, then repoint "
                                    "(writes only with --apply)")
    move_register.add_argument("--snapshot", default="", metavar="ROWS",
                               help="with --finish: the rows the session read back from the new "
                                    "register (optional for a local target)")
    move_register.add_argument("--abandon", action="store_true",
                               help="close a move that will not finish (--recovery-id, --reason)")
    move_register.add_argument("--reason", default="", help="with --abandon: why")
    move_register.set_defaults(func=cmd_move_register)
    return parser


def main(argv: list[str] | None = None) -> int:
    textio.utf8_stdio()
    args = build_parser().parse_args(argv)
    # SUPPRESS leaves the attribute absent when the flag was not given anywhere.
    args.root = os.path.abspath(getattr(args, "root", None) or os.getcwd())
    args.actor = getattr(args, "actor", "")
    args.as_json = getattr(args, "as_json", False)
    try:
        return args.func(args)
    except GovernanceError as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_UNANSWERABLE
    except (FileNotFoundError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_UNANSWERABLE


if __name__ == "__main__":
    sys.exit(main())
