"""The question log: what the catfish asked, what was decided, and what came of it.

One JSON line per event, stamped by the clock and never rewritten::

    {"id": "Q-014", "event": "ask", "at": "…Z", "round": …, "domain": 7, "question": "…",
     "evidence": "…", "to": "owner"}
    {"id": "Q-014", "event": "answer", "at": "…Z", "answer": "drop", "decidedBy": "…", …}

A question's state is what its events say, read in order; the latest ``result`` is the one
that counts, because a change can look right first and go wrong later. ``SHAPES`` says what
each event must carry and :func:`check` refuses the rest, so a decision without a way to
judge it, or a result without a source, never enters the log. Reading is forgiving: a
damaged line is skipped and named.

The log belongs to the catfish, who writes it and never decides: ``decidedBy`` names the
owner or the user. A project opts in by registering the ``questionLog`` role. Everywhere
else the log is a file outside the project, so watching a project changes nothing in it.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from . import schema, timing
from .changes import _Lock
from .errors import GovernanceError
from .policy import iso_date

ROLE = "questionLog"
WRITER = "catfish"

#: Every domain the catfish questions in, by number from 1.
DOMAINS = (
    "Sequencing", "Dependencies", "Idle capacity", "Ownership", "Deadline",
    "Model and effort", "Checks and gates", "Rules and limits", "Risk", "Resources",
    "Forecasts", "Records", "Outcome", "Need", "Control", "Repeats", "Missing link",
    "Beliefs", "Raw material", "Expert practice", "Methods and tools", "Ambition",
    "Unknowns", "Proof", "Real problem", "Other fields", "Adversary",
)
CHECKS_DOMAIN = DOMAINS.index("Checks and gates") + 1

DECISIONS = ("drop", "change", "keep")
WORSE = "made things worse"
RESULTS = ("verified", "no effect", WORSE, "not measurable")
#: Dropping or changing a check needs both sides of the trade.
CHECK_COSTS = ("costOfRunning", "costOfMiss")

#: What each event carries. ``must`` is always needed; ``when`` is needed if the field has
#: one of the values (``None``: if the field is there at all); ``may`` is allowed.
SHAPES = {
    "ask": {"must": ("round", "domain", "question", "evidence", "to", "aboutCheck"),
            "when": (("to", ("user",), ("options", "recommendation")),
                     ("reopens", None, ("changed",))),
            "may": ("waitingFor", "reopens")},
    "read": {"must": ("round", "domain", "read"), "when": (), "may": ()},
    "skip": {"must": ("round", "domains", "reason"), "when": (), "may": ()},
    "send": {"must": ("id",), "when": (), "may": ()},
    "answer": {"must": ("id", "answer", "decidedBy"),
               "when": (("answer", ("drop", "change"), ("effect", "check", "checkDate")),
                        ("answer", ("keep",), ("reason", "cost"))),
               "may": CHECK_COSTS},
    "result": {"must": ("id", "result", "source"),
               "when": (("result", (WORSE,), ("cost",)),), "may": ()},
    "overtaken": {"must": ("id", "reason"), "when": (), "may": ()},
    "sleep": {"must": ("round", "goal", "nextStep", "expect"), "when": (), "may": ()},
}
#: The fields that take one of a few values.
VALUES = {"to": ("owner", "user"), "answer": DECISIONS, "result": RESULTS}
#: The fields that hold text, alone or in a list. ``false`` is not a cost.
TEXT = ("id", "question", "evidence", "recommendation", "changed", "waitingFor", "reopens",
        "read", "reason", "decidedBy", "effect", "check", "checkDate", "cost", "source", "goal",
        "nextStep") + CHECK_COSTS
TEXT_LISTS = ("options", "expect")
#: Written by the log itself, never by the caller.
STAMPED = ("event", "at")

HELD, OPEN, DECIDED, OVERTAKEN = "held", "open", "decided", "overtaken"

_ID_RE = re.compile(r"^Q-\d{3,}$")


def _today(now: _dt.datetime) -> _dt.date:
    """The earlier of the local and the UTC date, so a check set for this evening is never
    refused as past because it is already tomorrow in UTC."""
    return min(now.date(), now.astimezone().date())


# --- where the log is ----------------------------------------------------------


def plain(path: str) -> str:
    """``path`` in full, without the prefix Windows allows for long names: with it, the same
    file looks like another one."""
    for prefix, instead in (("\\\\?\\UNC\\", "\\\\"), ("\\\\?\\", ""), ("\\\\.\\", "")):
        if path.upper().startswith(prefix):
            path = instead + path[len(prefix):]
            break
    return os.path.abspath(os.path.expanduser(path))


def project_of(path: str) -> str:
    """The project ``path`` is in, or ``""``: the nearest folder up with a registry or a
    repository. Links are followed, because the file lands where they lead."""
    folder = os.path.realpath(plain(path))
    while True:
        if any(os.path.exists(os.path.join(folder, marker)) for marker in (
                os.path.join(*schema.MANIFEST_RELPATH.split("/")), ".git")):
            return folder
        parent = os.path.dirname(folder)
        if parent == folder:
            return ""
        folder = parent


def project_root(start: str) -> str:
    """The project ``start`` is in, else ``start``. A log is kept out of the whole project,
    not only out of the subfolder a command happened to run from."""
    return project_of(start) or plain(start)


def _real(path: str) -> str:
    return os.path.normcase(os.path.realpath(plain(path)))


def inside(path: str, root: str) -> bool:
    try:
        return os.path.commonpath([_real(path), _real(root)]) == _real(root)
    except ValueError:                                 # two drives
        return False


# --- reading -------------------------------------------------------------------


def _lines(path: str, skipped: list | None = None) -> list[tuple[int, dict]]:
    if not os.path.isfile(path):
        return []
    found = []
    with open(path, "rb") as handle:
        for number, raw in enumerate(handle, 1):
            if not raw.strip():
                continue
            try:
                # Some editors put a byte-order mark first when they save.
                line = json.loads(raw.decode("utf-8-sig"))
            except (UnicodeDecodeError, ValueError):
                line = None
            if isinstance(line, dict) and isinstance(line.get("event"), str) \
                    and line["event"] in SHAPES:
                found.append((number, line))
            elif skipped is not None:
                skipped.append("%s line %d is not a question log line" % (path, number))
    return found


def load(path: str, skipped: list | None = None) -> list[dict]:
    """Every readable line, in order. A damaged line is skipped and named."""
    return [line for _, line in _lines(path, skipped)]


def _next_number(path: str) -> int:
    """Past every id in the file, one a damaged line still shows included."""
    if not os.path.isfile(path):
        return 1
    with open(path, "rb") as handle:
        return max((int(n) for n in re.findall(rb'"id":\s*"Q-(\d+)', handle.read())), default=0) + 1


def _apply(questions: dict, line: dict) -> str:
    """Move one question on by one event. Returns why the line was left out, or ``""``: it
    names no known question, or asks under an id already taken."""
    kind, key = line.get("event"), line.get("id")
    if kind == "ask" and isinstance(key, str):
        if key in questions:
            return "%s was asked twice: only the first question is counted" % key
        questions[key] = {
            "id": key, "state": HELD if line.get("waitingFor") else OPEN,
            "round": line.get("round"), "domain": line.get("domain"),
            "question": line.get("question"), "to": line.get("to"),
            "waitingFor": line.get("waitingFor"), "reopens": line.get("reopens"),
            # A question that reopens one about a check is about that check too.
            "aboutCheck": line.get("aboutCheck") is True or line.get("domain") == CHECKS_DOMAIN
            or questions.get(str(line.get("reopens")), {}).get("aboutCheck", False),
            "since": line.get("at"), "answer": None, "result": None, "everWorse": False}
        return ""
    if "id" not in SHAPES[kind]["must"]:
        return ""
    question = questions.get(key) if isinstance(key, str) else None
    if question is None:
        return "%s of %s is left out: no readable line asks it" % (kind, key)
    if kind == "send":
        question.update(state=OPEN, since=line.get("at"))
    elif kind == "answer":
        question.update(state=DECIDED, **{name: line.get(name) for name in (
            "answer", "decidedBy", "effect", "check", "checkDate")})
    elif kind == "result":
        question.update(result=line.get("result"), source=line.get("source"),
                        everWorse=question["everWorse"] or line.get("result") == WORSE)
    elif kind == "overtaken":
        question.update(state=OVERTAKEN, reason=line.get("reason"))
    return ""


def state(lines: list[dict], skipped: list | None = None) -> dict[str, dict]:
    """``id -> the question as it stands`` after every event. A line that had to be left out
    is named in ``skipped``, so a lost result never looks like none."""
    questions: dict[str, dict] = {}
    for line in lines:
        why = _apply(questions, line)
        if why and skipped is not None:
            skipped.append(why)
    return questions


# --- the rules -----------------------------------------------------------------


@dataclass
class Context:
    """What a rule needs besides the event: the questions so far, the day, and where a
    source is looked for."""
    questions: dict = field(default_factory=dict)
    today: _dt.date = field(default_factory=lambda: _today(timing.now()))
    root: str = "."
    #: The log and the file being appended: the catfish's own words, so never proof.
    own: tuple = ()


def _problem(code: str, message: str) -> dict:
    return {"code": code, "severity": "error", "message": message}


def _filled(value) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple)):
        return bool(value) and all(_filled(item) for item in value)
    return value is not None


def _is_web(source: str) -> bool:
    return source.lower().startswith(("http://", "https://"))


def _source_file(source: str, root: str) -> str:
    """The existing file ``source`` names, with an optional ``#anchor`` or ``:line``."""
    for form in (source, source.split("#", 1)[0], re.sub(r":\d+(-\d+)?$", "", source)):
        path = os.path.join(root, os.path.expanduser(form.strip()))
        if form.strip() and os.path.isfile(path):
            return path
    return ""


def source_problem(source: str, root: str, own: tuple = ()) -> str:
    """Why ``source`` proves nothing, or ``""``: it is an existing file or a web address, and
    never one of the catfish's ``own`` files."""
    source = str(source).strip()
    if _is_web(source):
        try:
            host = urlsplit(source).hostname
        except ValueError:
            host = None
        return "" if host else "%s names no site" % source
    path = _source_file(source, root)
    if not path:
        return "%s doesn't exist" % source
    if not os.path.getsize(path):
        return "%s is empty" % source
    if any(_real(path) == _real(name) or os.path.exists(name) and os.path.samefile(path, name)
           for name in own):
        return "the log can't prove its own entry, nor can the file it is written from"
    return ""


def _is_domain(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= len(DOMAINS)


def _shape_problems(kind: str, fields: dict) -> list[dict]:
    shape, found = SHAPES[kind], []
    needed = [(name, "") for name in shape["must"]]
    for name, values, wanted in shape["when"]:
        value = fields.get(name)
        if _filled(value) and (values is None or value in values):
            why = name if values is None else "%s: %s" % (name, value)
            needed += [(extra, " with %s" % why) for extra in wanted]
    for name, why in needed:
        if not _filled(fields.get(name)):
            found.append(_problem("question-field-missing", "%s needs `%s`%s"
                                  % (kind, name, why)))
    allowed = set(shape["must"]) | set(shape["may"])
    for _, _, wanted in shape["when"]:
        allowed |= set(wanted)
    for name in sorted(set(fields) - allowed):
        found.append(_problem("question-value-unknown", "`%s` is not a field of %s%s" % (
            name, kind, ": the log gives it" if name in STAMPED + ("id",) else "")))
    for name in sorted(allowed & set(fields)):
        value = fields[name]
        if name in TEXT and value is not None and not isinstance(value, str):
            found.append(_problem("question-value-unknown", "`%s` is text, not %r"
                                  % (name, value)))
        elif name in TEXT_LISTS and isinstance(value, list) \
                and not all(isinstance(item, str) for item in value):
            found.append(_problem("question-value-unknown", "`%s` is a list of texts" % name))
    if isinstance(fields.get("round"), bool):
        found.append(_problem("question-value-unknown", "`round` is a number"))
    for name, values in VALUES.items():
        if name in allowed and _filled(fields.get(name)) and fields[name] not in values:
            found.append(_problem("question-value-unknown", "`%s` is one of %s, not %r"
                                  % (name, ", ".join(values), fields[name])))
    return found


def _ask_problems(fields: dict, context: Context) -> list[dict]:
    found = []
    if fields.get("to") == "user" and _filled(fields.get("options")):
        options = fields["options"]
        if not isinstance(options, list) or len(options) not in (2, 3):
            found.append(_problem("question-value-unknown",
                                  "a question for the user has 2 or 3 `options`"))
    if "aboutCheck" in fields and not isinstance(fields["aboutCheck"], bool):
        found.append(_problem("question-value-unknown", "`aboutCheck` is true or false"))
    if "waitingFor" in fields and not _filled(fields["waitingFor"]):
        found.append(_problem("question-field-missing",
                              "`waitingFor` names the step a held question waits for"))
    if "reopens" in fields:
        earlier = context.questions.get(str(fields["reopens"]))
        if earlier is None:
            found.append(_problem("question-id-unknown", "`reopens` names %s, which is not in "
                                                         "the log" % fields["reopens"]))
        elif earlier["state"] not in (DECIDED, OVERTAKEN):
            found.append(_problem("question-state-illegal", "%s is still %s, so there is "
                                  "nothing to reopen" % (earlier["id"], earlier["state"])))
    return found


def _answer_problems(fields: dict, question: dict, context: Context) -> list[dict]:
    found = []
    if question["state"] in (DECIDED, OVERTAKEN):
        found.append(_problem("question-state-illegal", "%s is already %s; ask again with "
                              "`reopens` and what `changed`" % (question["id"],
                                                                question["state"])))
    if WRITER in str(fields.get("decidedBy", "")).casefold():
        found.append(_problem("question-value-unknown",
                              "the catfish never decides: `decidedBy` names the owner or the "
                              "user"))
    if fields.get("answer") not in ("drop", "change"):
        return found
    if question["aboutCheck"]:
        found += [_problem("question-field-missing", "answer needs `%s`: %s is about a check, "
                           "so both costs are weighed before it goes" % (name, question["id"]))
                  for name in CHECK_COSTS if not _filled(fields.get(name))]
    if _filled(fields.get("checkDate")):
        when = iso_date(fields["checkDate"])
        if when is None:
            found.append(_problem("question-value-unknown", "`checkDate` is a date like "
                                  "2026-12-31, not %r" % fields["checkDate"]))
        elif when < context.today:
            found.append(_problem("question-date-past", "`checkDate` %s has already passed"
                                  % fields["checkDate"]))
    return found


def check(kind: str, fields: dict, context: Context) -> list[dict]:
    """Every rule the event breaks, as ``{code, severity, message}``; none, it may be
    written."""
    if not isinstance(kind, str) or kind not in SHAPES:
        return [_problem("question-value-unknown", "the key `event` is one of %s, not %r"
                         % (", ".join(SHAPES), kind))]
    found = _shape_problems(kind, fields)
    domain = fields.get("domain")
    if "domain" in SHAPES[kind]["must"] and _filled(domain) and not _is_domain(domain):
        found.append(_problem("question-value-unknown", "`domain` is a number from 1 to %d, "
                                                        "not %r" % (len(DOMAINS), domain)))
    if kind == "ask":
        return found + _ask_problems(fields, context)
    if kind == "sleep" and _filled(fields.get("expect")) \
            and not isinstance(fields["expect"], list):
        found.append(_problem("question-value-unknown", "`expect` is a list, one entry for "
                                                        "each thing expected"))
    if kind == "skip" and _filled(fields.get("domains")) and not (
            isinstance(fields["domains"], list)
            and all(_is_domain(domain) for domain in fields["domains"])):
        found.append(_problem("question-value-unknown", "`domains` is a list of numbers from 1 "
                                                        "to %d" % len(DOMAINS)))
    if "id" not in SHAPES[kind]["must"] or not _filled(fields.get("id")):
        return found
    question = context.questions.get(str(fields["id"]))
    if question is None:
        return found + [_problem("question-id-unknown", "%s is not in the log" % fields["id"])]
    where = question["state"]
    if kind == "send" and where != HELD:
        found.append(_problem("question-state-illegal", "%s is not held" % question["id"]))
    elif kind == "overtaken" and where in (DECIDED, OVERTAKEN):
        found.append(_problem("question-state-illegal", "%s is already %s"
                              % (question["id"], where)))
    elif kind == "answer":
        found += _answer_problems(fields, question, context)
    elif kind == "result":
        if question["answer"] not in ("drop", "change"):
            found.append(_problem("question-state-illegal", "%s changed nothing, so it has no "
                                  "result: a result follows a drop or a change"
                                  % question["id"]))
        if _filled(fields.get("source")):
            why = source_problem(fields["source"], context.root, context.own)
            if why:
                found.append(_problem("question-source-missing", "`source`: %s" % why))
    return found


def verify(path: str, root: str, skipped: list | None = None) -> list[dict]:
    """Every rule a written line breaks, each problem with its line number, judged against
    the log as it stood at that line. A source that existed when it was written and is gone
    now is a warning: the line was right."""
    found, context = [], Context(root=root, own=(path,))
    for number, line in _lines(path, skipped):
        kind = line["event"]
        fields = {k: v for k, v in line.items() if k not in STAMPED}
        stamp = timing.parse_stamp(line.get("at"))
        problems = []
        if stamp is None:
            problems.append(_problem("question-field-missing", "the line has no clock stamp"))
        else:
            context.today = _today(stamp)
        if kind == "ask":
            key = fields.pop("id", None)
            if not isinstance(key, str) or not _ID_RE.match(key):
                problems.append(_problem("question-field-missing", "the question has no id"))
            elif key in context.questions:
                problems.append(_problem("question-state-illegal", "%s was asked before"
                                         % key))
        problems += check(kind, fields, context)
        source = str(line.get("source") or "").strip()
        for problem in problems:
            if problem["code"] == "question-source-missing" and not _is_web(source) \
                    and not _source_file(source, root):
                problem["severity"] = "warning"
        found += [dict(problem, line=number) for problem in problems]
        _apply(context.questions, line)
    return found


# --- writing -------------------------------------------------------------------


def _write(handle, data: bytes) -> None:
    if handle.write(data) != len(data):
        raise OSError("the question log could not be written whole")


def _prepare(path: str, events: list, root: str, now: _dt.datetime,
             written_from: str = "") -> tuple[list, list]:
    context = Context(questions=state(load(path)), today=_today(now), root=root,
                      own=(path, written_from) if written_from else (path,))
    number, entries, problems = _next_number(path), [], []
    for place, event in enumerate(events, 1):
        if not isinstance(event, dict):
            problems.append(dict(_problem("question-value-unknown",
                                          "an event is a JSON object"), event=place))
            continue
        kind = event.get("event")
        fields = {k: v for k, v in event.items() if k != "event"}
        found = check(kind, fields, context)
        problems += [dict(problem, event=place) for problem in found]
        if found:
            continue
        entry = {"event": kind, "at": timing.stamp(now)}
        if kind == "ask":
            entry = {"id": "Q-%03d" % number, **entry}
            number += 1
        entry = {**({"id": fields["id"]} if "id" in fields else {}), **entry, **fields}
        entries.append(entry)
        _apply(context.questions, entry)
    return ([] if problems else entries), problems


def append_all(path: str, events: list, root: str, *, apply: bool = True,
               now: _dt.datetime | None = None, written_from: str = "") -> tuple[list, list]:
    """Write every event, or none: ``(what was written, [])`` or ``([], the problems)``.
    Each question gets the next id under the log's lock. ``apply=False`` only shows what
    would be written. ``written_from`` is the file the events came in, which proves nothing."""
    now = now or timing.now()
    if not apply:
        return _prepare(path, events, root, now, written_from)
    folder = os.path.dirname(os.path.abspath(path))
    if not os.path.isdir(folder):
        raise GovernanceError("the question log's folder %s does not exist: create it first"
                              % folder)
    with _Lock(path, "the question log"):
        entries, problems = _prepare(path, events, root, now, written_from)
        if problems or not entries:
            return entries, problems
        data = b"".join((json.dumps(entry, ensure_ascii=True) + "\n").encode("ascii")
                        for entry in entries)
        existed = os.path.exists(path)
        with open(path, "a+b", buffering=0) as handle:
            size = handle.seek(0, os.SEEK_END)
            if size:
                handle.seek(-1, os.SEEK_END)
                if handle.read(1) != b"\n":
                    data = b"\n" + data                # a line cut short before: never join it
            try:
                _write(handle, data)
            except BaseException:
                handle.truncate(size)
                if not existed:
                    handle.close()
                    os.remove(path)
                raise
    return entries, []


# --- what is asked of the log --------------------------------------------------


def _age(since, now: _dt.datetime) -> str:
    asked = timing.parse_stamp(since)
    if asked is None:
        return "?"
    minutes = max(0, int((now - asked).total_seconds() // 60))
    if minutes < 60:
        return "%dm" % minutes
    return "%dh" % (minutes // 60) if minutes < 48 * 60 else "%dd" % (minutes // (24 * 60))


def _is_due(question: dict, day: _dt.date) -> bool:
    when = iso_date(question.get("checkDate"))
    return when is not None and when <= day


def _changes(questions: dict) -> list[dict]:
    return [q for q in questions.values() if q["answer"] in ("drop", "change")]


def due(questions: dict, now: _dt.datetime, day: _dt.date | None = None) -> dict:
    """What waits for someone: changes whose check date has come with no result, held
    questions with the step each waits for, and unanswered ones with their age."""
    day = day or now.astimezone().date()
    return {
        "checks": [q for q in _changes(questions) if q["result"] is None and _is_due(q, day)],
        "held": [q for q in questions.values() if q["state"] == HELD],
        "unanswered": [dict(q, age=_age(q["since"], now)) for q in questions.values()
                       if q["state"] == OPEN]}


def totals(questions: dict, day: _dt.date) -> dict:
    """Questions by answer, and changes by the latest result of each, with every change that
    ever made things worse, so a later good result never hides the harm."""
    answers = {name: sum(q["answer"] == name for q in questions.values())
               for name in DECISIONS}
    for name, where in (("unanswered", OPEN), (HELD, HELD), (OVERTAKEN, OVERTAKEN)):
        answers[name] = sum(q["state"] == where for q in questions.values())
    changed = _changes(questions)
    outcomes = {name: sum(q["result"] == name for q in changed) for name in RESULTS}
    waiting = [q for q in changed if q["result"] is None]
    outcomes["overdue"] = sum(_is_due(q, day) for q in waiting)
    outcomes["not yet due"] = len(waiting) - outcomes["overdue"]
    outcomes["ever made things worse"] = sum(q["everWorse"] for q in questions.values())
    return {"questions": answers, "changes": outcomes}


def coverage(lines: list[dict], round_) -> list[int]:
    """The domains that round neither asked about, nor read for, nor said it left out."""
    seen = set()
    for line in lines:
        if str(line.get("round")) == str(round_):
            if line["event"] in ("ask", "read"):
                seen.add(line.get("domain"))
            elif line["event"] == "skip" and isinstance(line.get("domains"), list):
                seen.update(d for d in line["domains"] if _is_domain(d))
    return [n for n in range(1, len(DOMAINS) + 1) if n not in seen]


def latest_note(lines: list[dict]) -> dict | None:
    """The last note left before sleeping, and nothing about any question."""
    note = next((line for line in reversed(lines) if line["event"] == "sleep"), None)
    return note and {name: note.get(name) for name in ("at", "round", "goal", "nextStep",
                                                       "expect")}


# --- printing ------------------------------------------------------------------


def _title(question: dict) -> str:
    domain = question.get("domain")
    name = DOMAINS[domain - 1] if isinstance(domain, int) and 1 <= domain <= len(DOMAINS) \
        else "?"
    return "%s  [%s] %s" % (question["id"], name, question["question"])


def render_due(found: dict) -> str:
    rows = ["check due %s: %s\n    check: %s\n    expected: %s" % (
        q["checkDate"], _title(q), q["check"], q["effect"]) for q in found["checks"]]
    rows += ["held until %s: %s" % (q["waitingFor"], _title(q)) for q in found["held"]]
    rows += ["unanswered for %s by the %s: %s" % (q["age"], q["to"], _title(q))
             for q in found["unanswered"]]
    return "\n".join(rows) or "nothing is due, held or unanswered"


def render_open(questions: dict) -> str:
    rows = [("held     " if q["state"] == HELD else "to %-6s" % q["to"]) + " " + _title(q)
            for q in questions.values() if q["state"] in (HELD, OPEN)]
    return "\n".join(rows) or "no open question"


def render_note(note: dict | None) -> str:
    if note is None:
        return "no note yet"
    expect = note["expect"] if isinstance(note["expect"], list) else [note["expect"]]
    return "\n".join(["slept: %s (round %s)" % (note["at"], note["round"]),
                      "goal: %s" % note["goal"], "next step: %s" % note["nextStep"],
                      "expected:"] + ["- %s" % item for item in expect])


def render_totals(found: dict) -> str:
    return "\n".join("%s: %s" % (name, ", ".join("%s %d" % pair for pair in counts.items()))
                     for name, counts in found.items())


def render_problems(problems: list[dict]) -> str:
    return "\n".join("%s %d: %s%s: %s" % (
        "line" if "line" in p else "event", p.get("line", p.get("event", 0)),
        "warning: " if p["severity"] == "warning" else "", p["code"],
        p["message"]) for p in problems)
