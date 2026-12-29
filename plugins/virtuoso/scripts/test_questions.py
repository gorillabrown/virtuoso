"""The question log: what may enter it, what it answers, and who may write it."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import PLUGIN_ROOT
from tools.governance import questions, schema
from tools.governance.errors import GovernanceError

REGISTRY_CLI = str(Path(PLUGIN_ROOT) / "scripts" / "virtuoso_registry.py")
NOON = dt.datetime(2026, 12, 29, 12, 0, tzinfo=dt.timezone.utc)

ASK = {"event": "ask", "round": 1, "domain": 1, "question": "Why can't B start while A runs?",
       "evidence": "plan.md, step 4", "to": "owner", "aboutCheck": False}
CHANGE = {"event": "answer", "id": "Q-001", "answer": "change", "decidedBy": "the owner",
          "effect": "B starts an hour sooner", "check": "B's start time in runs.tsv",
          "checkDate": "2026-12-31"}
RESULT = {"event": "result", "id": "Q-001", "result": "verified", "source": "proof.md"}
SLEEP = {"event": "sleep", "round": 1, "goal": "ship the thing", "nextStep": "B's first run",
         "expect": ["B has started"]}


@pytest.fixture
def log(tmp_path):
    (tmp_path / "proof.md").write_text("# Timing\nB started at 09:00\n", encoding="utf-8")
    return tmp_path / "questions.jsonl"


def write(log, *events, now=NOON):
    """The ids written; a refusal fails the test."""
    entries, problems = questions.append_all(str(log), list(events), str(log.parent), now=now)
    assert problems == []
    return [entry.get("id") for entry in entries]


def refused(log, *events, now=NOON):
    """The problem codes, after proving that nothing was written."""
    before = log.read_bytes() if log.exists() else None
    entries, problems = questions.append_all(str(log), list(events), str(log.parent), now=now)
    assert entries == [] and problems
    assert (log.read_bytes() if log.exists() else None) == before
    return [problem["code"] for problem in problems]


def state(log):
    return questions.state(questions.load(str(log)))


def without(event, *names):
    return {k: v for k, v in event.items() if k not in names}


def cli(cwd, *args, actor="catfish", root="."):
    return subprocess.run([sys.executable, REGISTRY_CLI, "--root", str(root), "--actor", actor,
                           "questions", *args], capture_output=True, text=True,
                          encoding="utf-8", env=dict(os.environ), cwd=cwd)


def events_file(folder, *events):
    path = Path(folder) / "events.json"
    path.write_text(json.dumps(list(events)), encoding="utf-8")
    return str(path)


@pytest.fixture
def registered(project):
    """A project that keeps its own question log."""
    entry = {"path": "docs/questions.jsonl", "provider": "jsonl", "authority": "evidence",
             "mutability": "append-only", "owner": "catfish", "allowedWriters": ["catfish"]}
    (project / "Virtuoso").mkdir()
    (project / "docs").mkdir()
    (project / "Virtuoso" / "workspace-layout.json").write_text(json.dumps(
        {"schemaVersion": 2, "roles": {"questionLog": entry}}), encoding="utf-8")
    return project


# --- a change can be judged later ----------------------------------------------


def test_a_change_without_effect_check_or_date_is_refused(log):
    write(log, ASK)
    for missing in ("effect", "check", "checkDate"):
        assert refused(log, without(CHANGE, missing)) == ["question-field-missing"]
        assert refused(log, dict(CHANGE, **{missing: " "})) == ["question-field-missing"]
    assert refused(log, dict(CHANGE, checkDate="2026-12-27")) == ["question-date-past"]
    assert refused(log, dict(CHANGE, checkDate="Friday")) == ["question-value-unknown"]
    assert write(log, CHANGE) == ["Q-001"]


def test_due_lists_checks_and_held_questions(log):
    held = dict(ASK, waitingFor="A's release")
    write(log, ASK, ASK, held)
    write(log, dict(CHANGE, checkDate="2026-12-29"),
          dict(CHANGE, id="Q-002", checkDate="2026-12-31"))
    now = NOON + dt.timedelta(days=1)
    found = questions.due(state(log), now, dt.date(2026, 12, 30))
    assert [q["id"] for q in found["checks"]] == ["Q-001"]
    assert [(q["id"], q["waitingFor"]) for q in found["held"]] == [("Q-003", "A's release")]
    assert found["unanswered"] == []
    text = questions.render_due(found)
    assert "Q-001" in text and "Q-002" not in text and "held until A's release" in text
    write(log, RESULT, {"event": "send", "id": "Q-003"}, now=now)
    found = questions.due(state(log), now, dt.date(2026, 12, 30))
    assert (found["checks"], found["held"]) == ([], [])
    assert [q["id"] for q in found["unanswered"]] == ["Q-003"]


def test_one_bad_event_writes_nothing(log, monkeypatch):
    write(log, ASK)
    assert refused(log, ASK, without(ASK, "evidence"), SLEEP) == ["question-field-missing"]
    before = log.read_bytes()

    def half(handle, data):
        handle.write(data[:20])
        raise OSError("the disk is full")

    monkeypatch.setattr(questions, "_write", half)
    with pytest.raises(OSError, match="disk is full"):
        questions.append_all(str(log), [ASK, SLEEP], str(log.parent), now=NOON)
    assert log.read_bytes() == before
    fresh = log.with_name("fresh.jsonl")
    with pytest.raises(OSError, match="disk is full"):
        questions.append_all(str(fresh), [ASK], str(log.parent), now=NOON)
    assert not fresh.exists() and not list(log.parent.glob("*.lock"))


# --- who decides ---------------------------------------------------------------


def test_a_goal_question_needs_options_and_the_owners_recommendation(log):
    goal = dict(ASK, to="user", domain=13, options=["ship on Friday", "ship with C"],
                recommendation="ship on Friday")
    assert refused(log, dict(goal, options=["ship"])) == ["question-value-unknown"]
    assert refused(log, dict(goal, options=["a", "b", "c", "d"])) == ["question-value-unknown"]
    assert refused(log, without(goal, "options")) == ["question-field-missing"]
    assert refused(log, without(goal, "recommendation")) == ["question-field-missing"]
    assert write(log, goal, dict(goal, options=["a", "b", "c"])) == ["Q-001", "Q-002"]


def test_an_unanswered_question_shows_its_age(log):
    write(log, ASK, now=dt.datetime(2026, 12, 29, 8, 0, tzinfo=dt.timezone.utc))
    found = questions.due(state(log), dt.datetime(2026, 12, 29, 14, 0, tzinfo=dt.timezone.utc))
    assert [q["age"] for q in found["unanswered"]] == ["6h"]
    assert "unanswered for 6h by the owner: Q-001" in questions.render_due(found)


def test_the_catfish_never_decides(log):
    write(log, ASK)
    for name in ("catfish", "Catfish", "the catfish session"):
        assert refused(log, dict(CHANGE, decidedBy=name)) == ["question-value-unknown"]


# --- a result needs proof ------------------------------------------------------


def test_closing_needs_a_source_that_exists_and_is_not_the_log(log):
    write(log, ASK, CHANGE)
    assert refused(log, without(RESULT, "source")) == ["question-field-missing"]
    for source in ("missing.md", str(log), log.name, log.name + "#Q-001", log.name + ":1",
                   "https://", "."):
        assert refused(log, dict(RESULT, source=source)) == ["question-source-missing"], source
    for source in ("proof.md", "proof.md#Timing", "proof.md:2",
                   str(log.parent / "proof.md") + ":2", "https://example.com/run/1"):
        assert write(log, dict(RESULT, source=source)) == ["Q-001"], source


def test_the_events_file_proves_nothing(log):
    write(log, ASK, CHANGE)
    events = events_file(log.parent, dict(RESULT, source="events.json"))
    done = cli(log.parent, "--log", str(log), "--append", events, "--apply",
               root=make_project(log))
    assert done.returncode == 1 and "question-source-missing" in done.stdout
    events = events_file(log.parent, dict(RESULT, source=events))
    done = cli(log.parent, "--log", str(log), "--append", events, "--apply",
               root=make_project(log))
    assert done.returncode == 1 and "the file it is written from" in done.stdout


def test_a_source_cleaned_up_later_is_only_a_warning(log):
    write(log, ASK, CHANGE, dict(RESULT, source=str(log.parent / "proof.md")))
    (log.parent / "proof.md").unlink()
    done = cli(log.parent, "--log", str(log), "--check", root=make_project(log))
    assert done.returncode == 0 and "line 3: warning: question-source-missing" in done.stdout


def test_worse_needs_its_cost(log):
    write(log, ASK, CHANGE)
    worse = dict(RESULT, result="made things worse")
    assert refused(log, worse) == ["question-field-missing"]
    assert write(log, dict(worse, cost="2 hours")) == ["Q-001"]


def test_a_verified_change_can_later_be_marked_worse(log):
    write(log, ASK, CHANGE, RESULT)
    write(log, dict(RESULT, result="made things worse", cost="2 hours"))
    assert state(log)["Q-001"]["result"] == "made things worse"
    assert len(questions.load(str(log))) == 4                 # the first result still stands


def test_totals_count_the_latest_result_once(log):
    write(log, ASK, ASK, ASK, CHANGE, RESULT,
          dict(RESULT, result="made things worse", cost="2 hours"),
          dict(CHANGE, id="Q-002", checkDate="2026-12-30"),
          {"event": "answer", "id": "Q-003", "answer": "keep", "decidedBy": "the owner",
           "reason": "B reads A's output", "cost": "an hour"})
    counts = questions.totals(state(log), dt.date(2026, 12, 29))
    assert counts["changes"] == {"verified": 0, "no effect": 0, "made things worse": 1,
                                 "not measurable": 0, "overdue": 0, "not yet due": 1,
                                 "ever made things worse": 1}
    write(log, RESULT)                                        # put right: the harm still shows
    counts = questions.totals(state(log), dt.date(2026, 12, 29))
    assert (counts["changes"]["verified"], counts["changes"]["ever made things worse"]) == (1, 1)
    assert counts["questions"] == {"drop": 0, "change": 2, "keep": 1, "unanswered": 0,
                                   "held": 0, "overtaken": 0}
    assert questions.totals(state(log), dt.date(2026, 12, 30))["changes"]["overdue"] == 1


def test_every_question_says_whether_it_is_about_a_check(log):
    """A check can be dropped under any domain, so nobody may forget to say it is one."""
    assert refused(log, without(ASK, "aboutCheck")) == ["question-field-missing"]
    write(log, dict(ASK, domain=9, aboutCheck=True))
    assert refused(log, dict(CHANGE, answer="drop")) == ["question-field-missing"] * 2


def test_dropping_a_check_needs_both_costs(log):
    write(log, dict(ASK, domain=7), dict(ASK, aboutCheck=True), ASK)
    for key in ("Q-001", "Q-002"):
        drop = dict(CHANGE, id=key, answer="drop", costOfRunning="4 minutes a merge",
                    costOfMiss="3 hours")
        assert refused(log, without(drop, "costOfRunning")) == ["question-field-missing"]
        assert refused(log, without(drop, "costOfMiss")) == ["question-field-missing"]
        assert refused(log, dict(without(drop, "costOfMiss"), answer="change")) == [
            "question-field-missing"]
        assert write(log, drop) == [key]
    assert write(log, dict(CHANGE, id="Q-003", answer="drop")) == ["Q-003"]


# --- nothing is skipped quietly, nothing is asked twice ------------------------


def test_coverage_names_each_domain_with_no_question_and_nothing_read(log):
    def read(domain):
        return {"event": "read", "round": 1, "domain": domain, "read": "plan.md"}

    write(log, ASK, *[read(n) for n in range(2, 27)], dict(read(27), round=2))
    done = cli(log.parent, "--log", str(log), "--coverage", "1", root=make_project(log))
    assert done.returncode == 1 and done.stdout.strip() == (
        "27 Adversary: no question and nothing read")
    write(log, read(27))
    done = cli(log.parent, "--log", str(log), "--coverage", "1", root=make_project(log))
    assert done.returncode == 0 and "Adversary" not in done.stdout


def test_a_round_can_say_which_domains_it_left_out(log):
    skip = {"event": "skip", "round": 1, "domains": list(range(2, 28)),
            "reason": "the user left them out"}
    write(log, ASK)
    for wrong in (dict(skip, domains=[0]), dict(skip, domains=[28]), dict(skip, domains=5),
                  dict(skip, domains=[True])):
        assert refused(log, wrong) == ["question-value-unknown"], wrong
    assert refused(log, without(skip, "reason")) == ["question-field-missing"]
    assert refused(log, dict(skip, domains=[])) == ["question-field-missing"]
    write(log, dict(skip, domains=list(range(3, 28))))
    assert questions.coverage(questions.load(str(log)), 1) == [2]
    assert len(questions.coverage(questions.load(str(log)), 2)) == 27


def make_project(log):
    root = log.parent / "watched"
    root.mkdir(exist_ok=True)
    return root


def test_a_keep_needs_a_reason_and_its_cost(log):
    write(log, ASK)
    keep = {"event": "answer", "id": "Q-001", "answer": "keep", "decidedBy": "the owner",
            "reason": "B reads A's output", "cost": "an hour"}
    assert refused(log, without(keep, "reason")) == ["question-field-missing"]
    assert refused(log, without(keep, "cost")) == ["question-field-missing"]
    assert write(log, keep) == ["Q-001"]


def test_a_decided_question_reopens_only_with_what_changed(log):
    write(log, ASK)
    again = dict(ASK, reopens="Q-001", changed="A now writes its output first")
    assert refused(log, again) == ["question-state-illegal"]              # not decided yet
    write(log, CHANGE)
    assert refused(log, CHANGE) == ["question-state-illegal"]
    assert refused(log, {"event": "overtaken", "id": "Q-001", "reason": "A was cancelled"}) == [
        "question-state-illegal"]
    assert refused(log, without(again, "changed")) == ["question-field-missing"]
    assert refused(log, dict(again, reopens="Q-009")) == ["question-id-unknown"]
    assert write(log, again) == ["Q-002"]


def test_the_sleep_note_needs_goal_next_step_and_expectation(log):
    for missing in ("goal", "nextStep", "expect"):
        assert refused(log, without(SLEEP, missing)) == ["question-field-missing"]
    assert refused(log, dict(SLEEP, expect=[])) == ["question-field-missing"]
    assert write(log, SLEEP) == [None]


def test_the_note_prints_without_the_questions(log):
    write(log, ASK, SLEEP, dict(ASK, question="Who picks this up?"),
          dict(SLEEP, round=2, goal="ship it whole", nextStep="C's review",
               expect=["C is read", "B is on main"]), ASK)
    done = cli(log.parent, "--log", str(log), "--note", root=make_project(log))
    assert done.returncode == 0 and done.stderr == ""
    for wanted in ("goal: ship it whole", "next step: C's review", "- C is read",
                   "- B is on main"):
        assert wanted in done.stdout
    as_json = cli(log.parent, "--log", str(log), "--note", "--json", root=make_project(log))
    assert sorted(json.loads(as_json.stdout)) == ["at", "expect", "goal", "nextStep", "round"]
    for leak in ("Q-0", "Why can't", "Who picks", "ship the thing", "plan.md"):
        assert leak not in done.stdout + as_json.stdout


# --- where it is kept and who writes -------------------------------------------


def test_the_role_is_opt_in_and_only_the_catfish_writes(registered, project, tmp_path):
    assert "questionLog" in schema.DEFAULT_ROLES
    assert "questionLog" not in schema.CREATE_ROLE_ORDER
    events, log = events_file(tmp_path, ASK), registered / "docs" / "questions.jsonl"
    other = cli(registered, "--append", events, "--apply", actor="virtuoso")
    assert other.returncode == 3 and "its writer is catfish" in other.stderr
    assert not log.exists()
    preview = cli(registered, "--append", events)
    assert preview.returncode == 0 and "preview" in preview.stdout and not log.exists()
    done = cli(registered, "--append", events, "--apply")
    assert done.returncode == 0 and "Q-001" in done.stdout, done.stderr
    assert [line["id"] for line in questions.load(str(log))] == ["Q-001"]
    bare = tmp_path / "bare"
    bare.mkdir()
    missing = cli(bare, "--due")
    assert missing.returncode == 3 and '"questionLog": {"path": "<file>.jsonl"' in missing.stderr


def test_a_named_log_works_outside_the_project_and_is_refused_inside(registered, tmp_path):
    bare = tmp_path / "bare"
    (bare / ".git").mkdir(parents=True)
    (bare / "docs").mkdir()
    events, outside = events_file(tmp_path, ASK), tmp_path / "logs" / "bare.jsonl"
    early = cli(bare, "--log", str(outside), "--append", events, "--apply")
    assert early.returncode == 3 and "create it first" in early.stderr
    outside.parent.mkdir()
    done = cli(bare, "--log", str(outside), "--append", events, "--apply")
    assert done.returncode == 0 and len(questions.load(str(outside))) == 1, done.stderr
    assert cli(bare, "--log", str(outside), "--append", events, "--apply",
               actor="virtuoso").returncode == 3
    for cwd, inner in ((bare, "log.jsonl"), (bare / "docs", os.path.join("..", "log.jsonl"))):
        inside = cli(cwd, "--log", inner, "--append", events, "--apply")
        assert inside.returncode == 3 and "inside the project" in inside.stderr
    assert not (bare / "log.jsonl").exists()
    twice = cli(registered, "--log", str(outside), "--append", events, "--apply")
    assert twice.returncode == 3 and "leave out --log" in twice.stderr
    assert len(questions.load(str(outside))) == 1


def test_a_damaged_line_is_skipped_and_named(log):
    write(log, ASK)
    with open(log, "ab") as handle:
        handle.write(b'\xff\xfe not text\n{"id": "Q-002", "event": "ask", "at": "2026')
    skipped = []
    assert len(questions.load(str(log), skipped)) == 1
    assert [note.split(" line ")[1].split()[0] for note in skipped] == ["2", "3"]
    assert write(log, ASK) == ["Q-003"]                       # the cut line keeps its id
    assert [line["id"] for line in questions.load(str(log))] == ["Q-001", "Q-003"]
    done = cli(log.parent, "--log", str(log), "--check", root=make_project(log))
    assert done.returncode == 1 and "line 2" in done.stdout and "line 3" in done.stdout


def test_two_writers_never_share_an_id(log):
    script = ("import sys; sys.path.insert(0, sys.argv[1])\n"
              "from tools.governance import questions\n"
              "event = {'event': 'ask', 'round': 1, 'domain': 1, 'question': 'Why?',\n"
              "         'evidence': 'plan.md', 'to': 'owner', 'aboutCheck': False}\n"
              "for _ in range(20):\n"
              "    entries, problems = questions.append_all(sys.argv[2], [event], '.')\n"
              "    assert entries and not problems\n")
    running = [subprocess.Popen([sys.executable, "-c", script, PLUGIN_ROOT, str(log)])
               for _ in range(2)]
    assert [process.wait(timeout=120) for process in running] == [0, 0]
    ids = [line["id"] for line in questions.load(str(log))]
    assert len(ids) == 40 and len(set(ids)) == 40


def test_the_command_runs_from_a_subfolder(registered, tmp_path):
    assert cli(registered, "--append", events_file(tmp_path, ASK, SLEEP), "--apply"
               ).returncode == 0
    for args in ((), ("--due",), ("--note",), ("--totals",), ("--check",)):
        top = cli(registered, *args)
        assert top.returncode == 0, top.stderr
        for root in (".", ".."):
            below = cli(registered / "docs", *args, root=root)
            assert (below.returncode, below.stdout) == (0, top.stdout), (args, root)


# --- the rest of the rules -----------------------------------------------------


def test_a_field_or_value_the_log_does_not_know_is_refused(log):
    for event in (dict(ASK, domain=0), dict(ASK, domain=28), dict(ASK, domain="1"),
                  dict(ASK, domain=True), dict(ASK, to="everyone"), dict(ASK, id="Q-007"),
                  dict(ASK, at="2026-12-29T12:00:00Z"), dict(ASK, aboutcheck=True),
                  dict(ASK, aboutCheck="yes"), {"event": "decide", "round": 1}, "ask"):
        assert set(refused(log, event)) == {"question-value-unknown"}, event
    assert refused(log, dict(ASK, waitingFor="")) == ["question-field-missing"]


def test_an_event_that_does_not_fit_the_questions_state_is_refused(log):
    write(log, ASK, dict(ASK, waitingFor="A's release"))
    assert refused(log, {"event": "send", "id": "Q-001"}) == ["question-state-illegal"]
    assert refused(log, RESULT) == ["question-state-illegal"]            # nothing decided
    assert refused(log, dict(CHANGE, id="Q-009")) == ["question-id-unknown"]
    write(log, {"event": "overtaken", "id": "Q-002", "reason": "A was cancelled"},
          {"event": "answer", "id": "Q-001", "answer": "keep", "decidedBy": "the owner",
           "reason": "B reads A's output", "cost": "an hour"})
    assert refused(log, RESULT) == ["question-state-illegal"]            # kept: no change
    assert refused(log, dict(CHANGE, id="Q-002")) == ["question-state-illegal"]


def test_check_names_a_line_written_around_the_rules(log):
    write(log, ASK, CHANGE, now=NOON)
    line = {"id": "Q-001", "event": "result", "at": "2026-12-29T13:00:00Z",
            "result": "verified", "source": str(log)}
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(line) + "\n")
    [problem] = questions.verify(str(log), str(log.parent))
    assert (problem["line"], problem["code"]) == (3, "question-source-missing")
    done = cli(log.parent, "--log", str(log), "--check", root=make_project(log))
    assert done.returncode == 1 and "line 3" in done.stdout


def test_the_domains_are_the_agreed_27():
    assert "; ".join(questions.DOMAINS) == (
        "Sequencing; Dependencies; Idle capacity; Ownership; Deadline; Model and effort; "
        "Checks and gates; Rules and limits; Risk; Resources; Forecasts; Records; Outcome; Need; "
        "Control; Repeats; Missing link; Beliefs; Raw material; Expert practice; Methods and "
        "tools; Ambition; Unknowns; Proof; Real problem; Other fields; Adversary")
    assert len(questions.DOMAINS) == 27 and questions.CHECKS_DOMAIN == 7


# --- what the code review found ------------------------------------------------


def test_a_named_log_never_lands_in_any_project(tmp_path):
    """Not only the watched one: its other worktree, a project the command was pointed away
    from, a path written another way, and a link that leads inside."""
    for name in ("bare", "other"):
        (tmp_path / name).mkdir()
    (tmp_path / "bare" / ".git").mkdir()
    (tmp_path / "other" / ".git").write_text("gitdir: ../bare/.git/worktrees/other\n")
    (tmp_path / "away").mkdir()
    events = events_file(tmp_path, ASK)
    named = [("bare", "other/x.jsonl"), ("away", "bare/x.jsonl")]
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(tmp_path / "bare"), str(tmp_path / "away" / "in"))
        assert questions.plain("\\\\?\\" + str(tmp_path)) == str(tmp_path)
        cased = "\\\\?\\" + str(tmp_path / "bare" / "x.jsonl")
        assert cli(tmp_path, "--log", cased, "--append", events, "--apply",
                   root="bare").returncode == 3
    else:
        os.symlink(tmp_path / "bare", tmp_path / "away" / "in")
    for root, path in named + [("away", "away/in/x.jsonl")]:
        done = cli(tmp_path, "--log", str(tmp_path / path), "--append", events, "--apply",
                   root=root)
        assert done.returncode == 3 and "inside the project" in done.stderr, path
    missing = cli(tmp_path, "--log", str(tmp_path / "away" / "x.jsonl"), "--due", root="mistyped")
    assert missing.returncode == 3 and "no folder" in missing.stderr
    assert not list(tmp_path.rglob("x.jsonl"))


def test_a_repository_inside_a_registered_one_is_its_own_project(registered, tmp_path):
    (registered / "nested" / ".git").mkdir(parents=True)
    done = cli(registered / "nested", "--append", events_file(tmp_path, ASK), "--apply")
    assert done.returncode == 3 and "no `questionLog` role" in done.stderr
    assert not (registered / "docs" / "questions.jsonl").exists()


def test_a_lost_question_is_named_and_a_byte_order_mark_loses_none(log):
    write(log, ASK, CHANGE, dict(RESULT, result="made things worse", cost="2 hours"))
    whole = log.read_bytes()
    log.write_bytes(b"\xef\xbb\xbf" + whole)
    assert state(log)["Q-001"]["result"] == "made things worse"
    log.write_bytes(b"x" + whole)
    for option in (("--totals",), ("--due",), ()):
        done = cli(log.parent, "--log", str(log), *option, root=make_project(log))
        assert "line 1 is not" in done.stderr, option
        assert "result of Q-001 is left out" in done.stderr, option
    note = cli(log.parent, "--log", str(log), "--note", root=make_project(log))
    assert "line 1 is not" in note.stderr and "Q-001" not in note.stdout + note.stderr
    preview = cli(log.parent, "--log", str(log), "--append", events_file(log.parent, ASK),
                  root=make_project(log))
    assert preview.returncode == 0 and "line 1 is not" in preview.stderr


def test_two_logs_joined_hide_no_question(log):
    write(log, ASK)
    second = json.dumps(dict(ASK, id="Q-001", question="Another?", at="2026-12-29T12:00:00Z"))
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(second + "\n")
    done = cli(log.parent, "--log", str(log), root=make_project(log))
    assert ASK["question"] in done.stdout and "Q-001 was asked twice" in done.stderr
    assert "question-state-illegal" in [p["code"] for p in questions.verify(str(log), ".")]


def test_a_joined_log_never_hides_harm(log):
    write(log, ASK, CHANGE)
    write(log, dict(RESULT, result="made things worse", cost="2 hours"))
    second = [dict(ASK, id="Q-001", at="2026-12-29T12:00:00Z"),
              {"event": "answer", "id": "Q-001", "at": "2026-12-29T12:00:01Z", "answer": "keep",
               "decidedBy": "owner", "reason": "needed", "cost": "not given"}]
    with open(log, "a", encoding="utf-8") as handle:
        handle.write("".join(json.dumps(line) + "\n" for line in second))
    found = questions.totals(questions.state(questions.load(str(log))), dt.date(2026, 12, 30))
    assert found["changes"]["ever made things worse"] == 1


def test_a_reopened_check_is_still_about_a_check(log):
    write(log, dict(ASK, aboutCheck=True))
    write(log, {"event": "answer", "id": "Q-001", "answer": "keep", "decidedBy": "owner",
                "reason": "needed", "cost": "4 minutes"})
    write(log, dict(ASK, reopens="Q-001", changed="the run is twice as long now"))
    assert "question-field-missing" in refused(log, dict(CHANGE, id="Q-002", answer="drop"))


def test_a_log_linked_into_another_project_is_refused(log, tmp_path):
    other = tmp_path / "other"
    (other / ".git").mkdir(parents=True)
    (other / "log.jsonl").write_text("")
    link = log.parent / "link.jsonl"
    try:
        link.symlink_to(other / "log.jsonl")
    except OSError:
        pytest.skip("this account can't make a file link")
    done = cli(log.parent, "--log", str(link), "--due", root=make_project(log))
    assert done.returncode == 3 and "is inside the project" in done.stderr


def test_an_append_names_an_event_whose_question_is_lost(log):
    write(log, ASK)
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"event": "send", "id": "Q-009", "at": "2026-12-29T12:00:00Z"})
                     + "\n")
    events = log.parent / "events.json"
    events.write_text(json.dumps([ASK]))
    done = cli(log.parent, "--log", str(log), "--append", str(events),
               root=make_project(log))
    assert "send of Q-009 is left out" in done.stderr


@pytest.mark.skipif(os.name != "nt", reason="only Windows refuses to remove an open file")
def test_a_lock_still_held_is_never_taken_for_a_stale_one(log, monkeypatch):
    from tools.governance import changes
    monkeypatch.setattr(changes, "LOCK_WAIT_SECONDS", 0.2)
    with changes._Lock(str(log)):
        os.utime(str(log) + ".lock", (1, 1))
        with pytest.raises(GovernanceError, match="another writer holds it, or its folder"):
            with changes._Lock(str(log)):
                pass
    assert not os.path.exists(str(log) + ".lock")


def test_an_option_given_nothing_is_refused(log):
    for option in (("--coverage", ""), ("--append", "", "--apply"), ("--due", "--date", ""),
                   ("--coverage", " ")):
        done = cli(log.parent, "--log", str(log), *option, root=make_project(log))
        assert done.returncode == 3 and "given nothing" in done.stderr, option
    assert cli(log.parent, "--log", "", "--due", root=make_project(log)).returncode == 3


def test_nothing_is_not_a_cost(log):
    write(log, dict(ASK, domain=7))
    drop = dict(CHANGE, answer="drop", costOfRunning="4 minutes", costOfMiss="3 hours")
    for name in ("effect", "check", "costOfRunning", "costOfMiss"):
        for nothing in (False, 0):
            assert "question-value-unknown" in refused(log, dict(drop, **{name: nothing})), name
    write(log, drop)
    worse = dict(RESULT, result="made things worse", cost=False)
    assert refused(log, worse) == ["question-value-unknown"]
    options = dict(ASK, to="user", recommendation="none given", options=[{"label": "a"}, "b"])
    assert refused(log, options) == ["question-value-unknown"]
    (log.parent / "empty.md").touch()
    assert refused(log, dict(RESULT, source="empty.md")) == ["question-source-missing"]
    os.link(log, log.parent / "same.jsonl")
    assert refused(log, dict(RESULT, source="same.jsonl")) == ["question-source-missing"]


def test_a_question_that_looks_like_an_id_moves_no_number(log):
    write(log, dict(ASK, question="Q-20261229 budget?"))
    assert write(log, ASK) == ["Q-002"]


def test_a_file_that_cannot_be_opened_is_not_a_failed_check(log, monkeypatch, capsys):
    import virtuoso_registry
    write(log, ASK)

    def held(*_args, **_kwargs):
        raise PermissionError("in use by another program")
    monkeypatch.setattr(questions, "load", held)
    code = virtuoso_registry.main(["--root", str(make_project(log)), "questions", "--log",
                                   str(log), "--coverage", "1"])
    assert code == 3 and "in use" in capsys.readouterr().err


def test_a_writer_waits_for_the_lock(log):
    import threading
    write(log, ASK)
    lock = Path(str(log) + ".lock")
    lock.write_text("1")
    second = threading.Thread(target=write, args=(log, ASK))
    second.start()
    second.join(0.4)
    assert second.is_alive() and len(questions.load(str(log))) == 1
    lock.unlink()
    second.join(30)
    assert [line["id"] for line in questions.load(str(log))] == ["Q-001", "Q-002"]


def test_a_check_set_for_this_evening_is_not_past():
    class Clock:
        """03:00 on the 30th in UTC, still the 29th where the user is."""
        def __init__(self, day):
            self.day = day

        def date(self):
            return dt.date(2026, 12, self.day)

        def astimezone(self):
            return Clock(29)
    assert questions._today(Clock(30)) == dt.date(2026, 12, 29)
    assert questions._today(Clock(28)) == dt.date(2026, 12, 28)


def test_every_option_prints_what_it_found(log):
    write(log, ASK, ASK, dict(ASK, waitingFor="A's release"), CHANGE)
    root = make_project(log)

    def said(*args):
        done = cli(log.parent, "--log", str(log), *args, root=root)
        assert done.returncode == 0, done.stderr
        return done.stdout
    assert "Q-001" not in said("--due", "--date", "2026-12-30")
    late = said("--due", "--date", "2026-12-31")
    assert "check due 2026-12-31: Q-001" in late and "Q-002" in late and "Q-003" in late
    assert "not yet due 1" in said("--totals", "--date", "2026-12-30")
    assert "overdue 1" in said("--totals", "--date", "2026-12-31")
    assert "Q-002" in said() and "Q-003" in said() and "Q-001" not in said()
    bad = cli(log.parent, "--log", str(log), "--append",
              events_file(log.parent, without(ASK, "evidence")), "--apply", root=root)
    assert bad.returncode == 1 and "nothing written" in bad.stdout
