Serves `roadmap-review` SKILL.md's three checkpoints: A.6, B.5 and C.7. Read it before A.6, and
again whenever a review is picked up.

# The Staged Review

The user agrees the question, then accepts the findings, and only then sees a plan. A wrong
question or a weak finding that slips past its checkpoint ends up in the roadmap.

## What comes from Metathink

Some rules here are Metathink's. Read them in `skills/metathink/references/staged-run.md`, and
take only what this table takes. `SKILL.md` in that file means Metathink's, which holds the
confidence scale. Do not run the metathink skill: a review has its own stops. Where the two
differ, this file wins.

| Heading in `staged-run.md` | Taken | Not taken |
|---|---|---|
| *Rules for every stop* | An unclear reply agrees to nothing | One question at each stop: A.6 holds the audit's approval and the question, and B.5 the findings and the plan's question. The run changes no project file: a review writes its own. The status line: the review's files record what was agreed |
| *Stage 1 — Question and plan* | The faithful question first, "One level up", and the answers worth testing with what would rule each one out | The plan's parts, the methods, "Held for Stage 7" |
| *Stage 2 — The user's reply* | Confirm, modify and decline, for the question at A.6 | Its plan |
| *Stage 3 — Analysis* | Nothing | All of it: Phase B is the analysis |
| *Stage 4 — Presentation, without a conclusion* | The rules for a finding's source, confidence and wording, and the check of the findings before sending | The template, the options, "Dimensions used", "Methods used", labels such as 3(b), the expert question |
| *Stage 5 — Accept or challenge* | Only a clear yes accepts; some accepted, the rest still open | Its return to Stage 1: *B.5* below says where a challenge goes |
| *Stage 6a — A challenge* | The kinds of challenge, the re-check, what may be conceded or reworded, and redoing every finding that relied on the challenged one | At C.7: asking again before the outcome changes, and saying nothing about the outcome |
| *Stage 6b — One narrow question* | A reason that favours no answer | Its own stop |
| *Stage 7 — Conclusion and way forward* | Nothing | All of it: the plan is the conclusion |
| *Skipping ahead* | Nothing | All of it: see *"Just give me the plan"* below |
| *When something is missing* | All of it | Nothing |

No answer is recommended at A.6 or B.5, because the user is still agreeing what to ask and what
is true. The questions at A.3, C.2 and C.3 keep their recommendation.

## A.6 — The audit and the question

```
Audit: [what changed and what was found; the full record is YYYY-MM-DD-audit.md]
Approve, roll back or pause?

Question for this review: [one sentence, answerable from evidence]
One level up (only if it differs): [question], and what it would change
Answers worth testing:
  - [answer] — ruled out by: [evidence that would do it]
  - Leave the plan as it is — ruled out by: [evidence that would do it]
Short review: [offered, with what shows each sign; or not offered, and the sign that fails]

No assessment has started. Agree the question, or change it?
```

- **Two things are asked, and one reply can settle both.** Approving the audit alone does not
  agree the question. Ask again for the part left open: that repeats A.6 and adds no stop.
- **The usual question** is what, if anything, has to change in the plan to reach the finish
  line by its date.
- **Look at the finish line first.** When it is met, overtaken or missing, the question is
  which finish line comes next. *Overtaken* means what it names has shipped, or is about to,
  without the work it stands for. With no finish line and no deadline, the scope score in B.3
  is *not computable*, and the assessment says so. The plan's first decision then names the next
  finish line, and the rest is built on it. It reaches the roadmap or the policy only after C.7.
- **The answers** include leaving the plan as it is and, when a date is declared, cutting scope
  and moving the date. List them before any Phase B command runs. None is dropped later without
  saying so.

## Findings

The assessment's findings, numbered, in one table:

| # | Finding | Source | Confidence | Overturned by | What on file disagrees |
|---|---|---|---|---|---|

- **What on file disagrees is never blank.** Look first at what the last three reviews, and any
  ruling by the owner, said on the same subject. When nothing disagrees, name what was read.
- **When something does disagree,** show both, say which one stands and why. The finding is
  never rated High while they conflict.
- **A verdict a tool prints is evidence of what it printed.** Whether it holds is a finding of
  its own: check what it counts, what it leaves out, and how much of the remaining work is
  blocked or unsized.
- **A metric that is `not computable`** is a finding too, with the inputs it lacks.
- **No fix, order or scope.** Those are the plan's. A finding says what is so, and which answer
  from A.6 it bears on.

## B.5 — The findings and the plan's question

```
[The findings table]

Question for the plan: [one narrow question]
Covers: [what]
Leaves out: [what]
Why this one: [what settling it decides, never which way it looks]

Accept all the findings, some by number, or challenge one by number? Agree the question, or change it?
```

The plan's question is one question with one answer: not two joined together, and not a request
for the whole plan.

A challenge holds the question back: the plan's question is agreed only when no finding is open.
Then Phase C starts. Where a challenge goes:

- **To a finding:** re-check it and open with the result. Redo and list each finding that relied
  on it, then show B.5 again. A finding whose words or confidence changed has to be accepted
  again. When the user still disagrees, they can accept with the objection noted.
- **To the plan's question:** only that question changes, and the accepted findings stand. If the
  new question needs evidence that no finding covers, make that finding first and show it for
  acceptance.
- **To the review's question:** go back to the question at A.6. The audit's approval stands. The
  findings answered the old question, so say which carry over; none stays accepted until it is
  shown again.

## Decisions

The plan's decisions, in one table near its top, numbered in the first cell (`1. …`):

| Decision | Relies on | Accepted by the user | Writes |
|---|---|---|---|

- **Every decision names the findings it relies on,** by number. One that relies on none says so.
- **Accepted by the user** says how each of those findings stands: accepted, accepted with an
  objection, or not accepted. In a short review it reads *shown here*.
- **Writes** names each file, register row and record the decision changes.
- **Every answer agreed at A.6 appears,** with the findings that keep it or rule it out.
- **A noted objection is answered** in the plan: how much rests on that finding, and what the
  plan would be without it.

## C.7 — The plan

Show the plan with its decisions table, and ask: accept it, or challenge a finding or a decision?

- **A challenge redoes only what relied on it,** and the reply lists by number each finding and
  decision redone, with the writes that change, and each decision left alone. A challenged finding
  is re-checked first, and the reply opens with the result.
- **When the finding changes,** the same reply carries the redone decisions and says what changes
  in the plan. This differs from B.5: the finding does not go back for acceptance first. Accepting
  the plan accepts both.
- **When the finding holds,** the decisions stay as they are. If the user keeps the objection, add
  its answer to the plan before they accept.
- **A challenge to either question** goes where *B.5* sends it.
- **After a redone plan is accepted,** redo the writes C.2 to C.6 made, so the register and the
  roadmap match it.

Four Phase C writes wait until the plan is accepted, because none of them can be erased. Make them
in this order:

1. `create-item` for each new item, then its sequence, its specification link and any workstream
   or deliverable; for an external register, by the handshake in
   [specifications.md](specifications.md) § D.5.3. Until then
   the item is a roadmap stub, which can be edited: a register row that is dropped leaves a
   permanent record, and its id can never be used again.
2. `holding --record` of a held entry as `absorbed` or `withdrawn`. First look for an earlier
   ruling on file about when that may happen. If there is one, follow it, or ask.
3. A disposition appended to an open finding in the `findings` role.
4. `board_comments --resolve --apply`.

Phase A's own records do not wait: what A.4 and A.4b write for finished work, and an entry the user
withdrew at A.3, were settled with the audit. An entry only partly run is not one of them: its
absorption is write 2.

## A short review

Offer one at A.6 only when all four signs hold, and say what shows each:

1. The finish line is the same as at the last review, and is not met or overtaken.
2. Nothing was finished or added outside the last plan.
3. The `findings` role holds nothing new.
4. No held plan waits.

The user decides. Without a clear yes, the review is a full one. A short review has no stop at
B.5: the findings and the plan come together at C.7, and accepting the plan accepts both. If
something in Phase B breaks a sign, say so and stop at B.5 after all.

## "Just give me the plan"

This works at any point. It skips the acceptance of the findings, and approves nothing else:

- The assessment is still written, and the decisions table marks each finding *not accepted*.
- It approves no write. The audit's changes, the questions at A.3, C.2 and C.3, and every other
  write are still asked.
- The review goes to C.7 and stops there. Said at A.6, it takes the question as proposed, says so,
  and leaves the audit unapproved. What is still unanswered (the audit, C.2, C.3) is asked in the
  C.7 message, and nothing that depends on it is written before the answer.

SKILL.md's rule that no plan is shown while a finding is open is for a full review, not for this
one or a short one.

## Picking a review up again

Save each file before its stop. When the user answers, add the answer at the end of that file,
in their words, with the time:

- **the audit:** what they approved, the agreed question with its answers worth testing, and
  whether the review is full, short or skipping ahead;
- **the assessment:** each finding by number as accepted, accepted with an objection, or open,
  and the agreed question for the plan. A short or skipped review writes "no stop at B.5" there
  instead;
- **the plan:** its acceptance.

A challenge updates the record. A file with no answer is where the review resumes. When
every file has one, check which of C.7's four writes exist, and make the rest before Phase D. The
resolver's `resume` names the set when it is called with the review's own date.

## Before each stop

- **A.6:** evidence can answer the question, and no line leans towards an answer.
- **B.5:** no finding holds a fix, and *What on file disagrees* names records.
- **C.7:** every decision cites its findings by number, every write is listed, and no Phase C
  write that can't be undone has been made.

Return to the SKILL.md checkpoint that sent you here.
