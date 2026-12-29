"""roadmap-review's three checkpoints: the question, the findings, then the plan."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from conftest import PLUGIN_ROOT, skill_text

SKILL = Path(PLUGIN_ROOT) / "skills" / "roadmap-review"
STAGED_RUN = Path(PLUGIN_ROOT) / "skills" / "metathink" / "references" / "staged-run.md"
ACCEPTED = "once the plan is accepted at C.7"


def read(name: str) -> str:
    return (SKILL / name).read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    """The text under the one line that starts with ``heading``, up to the next such level or a rule."""
    level = heading.split(" ")[0]
    found = re.findall(r"(?ms)^%s[^\n]*\n(.*?)(?=^#{1,%d} |^---$|\Z)" % (re.escape(heading), len(level)), text)
    assert len(found) == 1, (heading, len(found))
    return found[0]


def flat(text: str) -> str:
    return " ".join(text.replace("**", "").split())


def staged(heading: str) -> str:
    return section(read("references/staged-review.md"), heading)


def test_the_review_has_three_checkpoints():
    body = read("SKILL.md")
    assert re.findall(r"(?m)^### (\S+) .*Checkpoint", body) == ["A.6", "B.5", "C.7"]
    for step in ("A.6", "B.5", "C.7"):
        text = section(body, "### %s Checkpoint" % step)
        assert "(references/staged-review.md) § %s" % step in flat(text), step


def test_each_template_has_its_lines():
    lines = staged("## A.6").split("```")[1].splitlines()
    for start in ("Audit:", "Question for this review:", "Answers worth testing:", "Short review:",
                  "No assessment has started."):
        assert sum(line.startswith(start) for line in lines) == 1, start
    assert "| # | Finding | Source | Confidence | Overturned by | What on file disagrees |\n" in staged("## Findings")
    assert "| Decision | Relies on | Accepted by the user | Writes |\n" in staged("## Decisions")


@pytest.mark.parametrize("heading, phrase", [
    ("## What comes from Metathink", "Do not run the metathink skill"),
    ("## What comes from Metathink", "Where the two differ, this file wins"),
    ("## What comes from Metathink", "No answer is recommended at A.6 or B.5"),
    ("## A.6", "one reply can settle both"),
    ("## A.6", "met, overtaken or missing"),
    ("## A.6", "leaving the plan as it is and, when a date is declared, cutting scope and moving the date"),
    ("## Findings", "What on file disagrees is never blank"),
    ("## Findings", "never rated High while they conflict"),
    ("## Findings", "A verdict a tool prints is evidence of what it printed"),
    ("## Findings", "No fix, order or scope"),
    ("## B.5", "one question with one answer: not two joined together, and not a request for the whole plan"),
    ("## B.5", "A challenge holds the question back"),
    ("## B.5", "the accepted findings stand"),
    ("## B.5", "none stays accepted until it is shown again"),
    ("## Decisions", "Every decision names the findings it relies on"),
    ("## C.7", "the same reply carries the redone decisions"),
    ("## A.6", "The plan's first decision then names the next finish line"),
    ("## B.5", "Redo and list each finding that relied on it"),
    ("## C.7", "redo the writes C.2 to C.6 made"),
    ("## C.7", "When the finding holds, the decisions stay as they are"),
    ("## C.7", "Four Phase C writes wait until the plan is accepted"),
    ("## C.7", "First look for an earlier ruling on file about when that may happen. If there is one, follow it, or ask"),
    ("## C.7", "what A.4 and A.4b write for finished work"),
    ("## Before each stop", "no Phase C write that can't be undone has been made"),
    ("## A short review", "The user decides"),
    ("## A short review", "only when all four signs hold"),
    ("## A short review", "Without a clear yes, the review is a full one"),
    ("## A short review", "and is not met or overtaken"),
    ("## A short review", "The finish line is the same as at the last review"),
    ("## A short review", "Nothing was finished or added outside the last plan"),
    ("## A short review", "The `findings` role holds nothing new"),
    ("## A short review", "No held plan waits"),
    ('## "Just give me the plan"', "It approves no write"),
    ('## "Just give me the plan"', "skips the acceptance of the findings, and approves nothing else"),
    ('## "Just give me the plan"', "nothing that depends on it is written before the answer"),
    ("## Picking a review up again", "whether the review is full, short or skipping ahead"),
    ("## Picking a review up again", "check which of C.7's four writes exist"),
    ("## Picking a review up again", "accepted, accepted with an objection, or open"),
    ("## Picking a review up again", "A file with no answer is where the review resumes"),
])
def test_the_review_states_its_staged_rules(heading, phrase):
    assert phrase in flat(staged(heading))


@pytest.mark.parametrize("phrase", [
    "No plan is written without one",
    "A.6's question and B.5 recommend nothing",
])
def test_the_skill_body_states_its_staged_rules(phrase):
    assert phrase in flat(read("SKILL.md"))


def test_the_assessment_holds_no_decision():
    for name, heading in (("SKILL.md", "### B.3"), ("references/assess.md", "## B.3")):
        for phrase in ("--resolve", "fixed by a planned item", "Address, adopt or answer"):
            assert phrase not in flat(section(read(name), heading)), (name, phrase)
    plan = flat(section(read("references/plan.md"), "## C.3 Open findings and board comments"))
    for phrase in ("--resolve", "fixed by a planned item", "Address, adopt or answer"):
        assert phrase in plan, phrase


def test_one_way_writes_wait_for_the_accepted_plan():
    waits = flat(staged("## C.7")).split("Four Phase C writes wait", 1)[1]
    order = [waits.find(write) for write in ("1. `create-item`", "2. `holding --record`", "`absorbed` or `withdrawn`",
                                             "3. A disposition", "4. `board_comments --resolve --apply`")]
    assert -1 not in order and order == sorted(order), order
    assert "Each becomes a roadmap stub and, after C.7, a register row" in flat(section(read("SKILL.md"), "### C.3"))
    held = flat(section(read("references/plan.md"), "## C.3 Decompose"))
    assert "through `create-item` " + ACCEPTED in held
    assert "Record each " + ACCEPTED in held
    for command in ("--state absorbed", "--state withdrawn"):
        assert held.find("Record each " + ACCEPTED) < held.find(command), command
    audit = flat(section(read("references/audit.md"), "## A.4b"))
    assert "--state absorbed" in audit and ACCEPTED not in audit       # finished work does not wait
    assert "Skip step 4 for this entry" in audit and "with C.3's own writes after C.7" in audit
    noted = flat(section(read("references/plan.md"), "## C.3 Open findings and board comments"))
    assert "disposition under its id, " + ACCEPTED in noted
    assert 0 <= noted.rfind(ACCEPTED) < noted.find("--resolve")
    assert noted.count(ACCEPTED) == 2


def test_the_metathink_sections_it_names_exist():
    named = [
        "Rules for every stop", "Stage 1 — Question and plan", "Stage 2 — The user's reply", "Stage 3 — Analysis",
        "Stage 4 — Presentation, without a conclusion", "Stage 5 — Accept or challenge", "Stage 6a — A challenge",
        "Stage 6b — One narrow question", "Stage 7 — Conclusion and way forward", "Skipping ahead",
        "When something is missing",
    ]
    assert re.findall(r"(?m)^\| \*(.+?)\* \|", staged("## What comes from Metathink")) == named
    table = staged("## What comes from Metathink")
    assert "| *Stage 3 — Analysis* | Nothing | All of it" in table
    assert "| *When something is missing* | All of it | Nothing |" in table
    assert re.findall(r"(?m)^## (.+)$", STAGED_RUN.read_text(encoding="utf-8")) == named


@pytest.mark.parametrize("kept", [
    "### A.1 Read everything", "### A.2 Build a candidate", "### A.3 Confirm with the user", "### A.4 Apply changes",
    "### A.4b Absorb held plans", "### A.5 Length-ceiling check", "### A.6 Checkpoint", "### B.1 Work remaining",
    "### B.2 Pace", "### B.3 Scope discipline", "### B.4 Render the assessment", "### B.5 Checkpoint",
    "### C.1 Derive macro steps", "### C.2 Group them", "### C.3 Decompose into items",
    "### C.4 Sequence the conveyor belt", "### C.5 Answer the pace verdict", "### C.6 Render the plan",
    "### C.7 Checkpoint", "### D.1 Identify the head", "### D.2 Determine the specification count",
    "### D.3 Write the dispatch-ready", "### D.4 Lessons-learned review", "### D.5 Integrate",
    "### D.6 Write the phase brief", "### D.7 Regenerate the board", "### D.8 Final summary",
    "1. **Iterative.**", "2. **The registry decides authority.**", "3. **Archive-forward;",
    "4. **Specifications are complete", "5. **Standing rules consolidate", "6. **Forward visibility.**",
    "7. **Checkpoint between phases.**", "8. **Bounded questions only**", "9. **Orchestrate, don't reimplement.**",
    "10. **The holding bay empties at every review**",
    "review --date <YYYY-MM-DD>", "kpis --json", "structure --propose --json",
    "structure --apply --file <approved.json>", "generate_board --root . --create",
    "holding --open --json", "lessons --check <close-out> --closeout --item <ITEM-ID>",
    'holding --record <entry> --state absorbed --note "as <ITEM-ID> (queued, full-spec)" --apply',
    'board_comments --root . --actor roadmap-review --resolve <ID> --answer "<what the review did>" --apply',
    "Ask: approve / roll back / pause.", "keep the previous review's call for the same item",
    "A finding left open across two reviews is named in the assessment",
    "unreviewed ad hoc entry is how scope drifts unseen",
])
def test_every_existing_step_is_still_there(kept):
    assert " ".join(kept.split()) in " ".join(skill_text(SKILL).split())
