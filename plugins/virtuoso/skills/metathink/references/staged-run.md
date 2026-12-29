Serves `metathink`, staged mode: what each stage does, shows and asks. Read it before the first reply of a staged run, and again whenever a run is picked up.

# The Staged Run

The user agrees the question, accepts the analysis, and only then gets a conclusion. Each
stop exists because a wrong question or a weak step that slips past it ends up in the answer.

## Rules for every stop

- **One question to the user at each stop,** asked the way the plugin's
  `references/actors-and-interaction.md` describes, with one difference: before Stage 7 no
  choice is marked as recommended, not even a choice between questions. Then end the reply and
  wait.
- **An unclear reply agrees to nothing,** at any stop: ask what the user means, and stay at the
  same stage.
- **A status line on top of every reply:** the stage, the agreed question, the findings
  accepted so far and the challenges still open. It is how a long run is picked up again, so
  it states only what the user has said yes to:

```
Metathink · Stage [n] — [name] | Question: [agreed, or "proposed"]: [question] | Accepted: [labels, each with "objection noted" where there is one, or none] | Open challenges: [labels, or none]
```

- **No conclusion, recommendation or hint of one before Stage 7,** unless the user skips ahead.
- **The run changes no project file.** It may read, search, and run checks that change
  nothing. Save the analysis to a file only when the user asks.

## Stage 1 — Question and plan

Turn the idea into one question that evidence can answer, and a plan for answering it. Read
only what the plan needs. What was read to write the plan may be stated as fact; no result of
the analysis is, because the user has not agreed the question yet. Use the three methods under
*Before the analysis* in `deeper-methods.md` here: goal beyond the goal, noun to verb, rawest
material. The first principles protocol in `SKILL.md` opens Stage 3, not this reply.

```
Question: [one sentence, answerable from evidence]
One level up (only if it differs): [question], and what it would change

Plan: [title]
Answers worth testing:
  - [answer] — ruled out by: [evidence that would do it]
  - [leaving things as they are] — ruled out by: [evidence that would do it]
(1) [what to find out, from which named sources]
    Method: [how] | A specialist would produce: [artifact]
    (a) [sub-part]  (b) [sub-part]
(2) [the next part, in the same shape]
([n-1]) How the idea could fail, and what would prevent it
([n]) How the findings get tested, by something other than you or the model
Missing record that matters most: [record], and who can supply it

Gaps in your idea: [each gap, the choices, and which part of the plan settles it]
Held for Stage 7: [what the conclusion will deliver]

No analysis has started. Confirm, modify or decline?
```

- **The faithful question comes first:** what the user asked, not what they might have asked.
  The line "One level up" appears only when the goal behind the idea points elsewhere, and it
  says what that question would change. The user chooses between them.
- **Answers worth testing.** List them before any evidence is read, including the one the user
  seems to expect and leaving things as they are. For each, say what would rule each one out.
  Later stages change none of them without saying so.
- **The missing record.** Name the one record that would change the answer most. Ask for it
  when only the user can supply it.
- **Gaps are raised, never settled silently.** Give each gap's choices and the part of the
  plan that settles it.
- **Anything that is really a conclusion** (a design, a rollout, a verdict) is not a part of
  the plan. It goes under "Held for Stage 7".
- **One part covers how the idea could fail** and what would prevent it.
- **An attached work that builds on another work:** read both, side by side, and say in the
  plan where one goes beyond the other or disagrees with it.
- **Size.** Two or three parts for a small idea, about six for a large one. A yes-or-no
  question is small unless its parts need different sources.
- **Something trivial:** say so, and give the user the choice of a staged run; the reply
  offers a direct answer instead of a plan.
- "No analysis has started" has to be true: the reply holds no finding, no confidence and no
  leaning towards one of the answers. Coming back from a later stage, say instead that no
  analysis of the changed question has started, and list by label which findings would carry
  over.

## Stage 2 — The user's reply

This is the reply to Stage 1, not another stop.

- **Confirm:** go to Stage 3. Where Stage 1 offered two questions and the user names neither,
  a confirm means the faithful one; say so.
- **Modify:** change the plan. The reply shows the changed plan again, whole, names what
  changed, and waits. The analysis starts only after a yes to the changed plan. When the user
  leaves the choice of what to drop to you, the parts on how the idea could fail and on how the
  findings get tested stay.
- **Decline:** ask what it got wrong, and try again in the same reply with a changed question
  and plan, marked as a guess until the user answers. Where the user has already said what was
  wrong, use that instead of asking for it again.

## Stage 3 — Analysis

Work through *Execution Flow* steps 3 to 7 and 10 in `SKILL.md`, following the plan's parts,
with the methods in `deeper-methods.md` that the question calls for. Before testing a finding,
write down what would confirm it and what would overturn it. Step 7 maps the tradeoffs without
the template's `Recommendation` line. Stages 3 and 4 are one reply: do the work, then show it.

## Stage 4 — Presentation, without a conclusion

The user is about to accept or challenge evidence. A verdict here, even a hinted one, would
have them accept the answer along with it.

```
What the question takes for granted:
  - [assumption] — [verified truth, or working assumption (unverified)]
Constraints:
  - [constraint] — [genuine, or artificial (revisable)]
Dimensions used: [each, and the labels it led to]
Methods used: [each] — [label]: [what it turned up there that would otherwise be missing]
Left out: [every other one of the nine dimensions and of the methods in `deeper-methods.md`, and why]

Findings
[1(a)] [what was seen]
  Source: [file, record or observation] | Confidence: [High, Medium or Low] | Overturned by: [what] | Looked for that: [where, and what was there]
[1(b)] Nothing to report: [what was looked at]
[2(a)] [the next finding, in the same shape]

Options, in the order the plan listed them. The order carries no ranking.
[Option]
  What it is: [one line]
  Evidence for: [labels, and what each means for it]
  Evidence against: [labels, and what each means for it]
  Gains: [what it gives]
  Costs and conflicts: [what it takes]
  Depends on: [what has to be true for it, and its label. A fact that matters to several options goes under each of them]

What is not known: [each unknown]
Missing sources or judges: [each, and the cheapest way to close it]
Weakest part: [the part of this analysis most likely to be wrong, and why]
One thing to ask an expert: [question, and who]

Accept all of it, accept some of it, or challenge a finding by its label?
```

- **Labels.** Each finding keeps the plan's own label, such as 3(b), and a second finding
  under it is 3(b)-2. Go through every label in the plan, in order. One with nothing to report
  says so. Tables carry the labels too.
- **Findings.** Each has its source, its confidence on the scale in `SKILL.md`, and what would
  overturn it. A finding whose main source is missing, unchecked, or only a summary of the
  record is Medium at most: it is never rated High. A High finding says only what its source
  shows, word for word defensible: no "whoever", "always" or "only" that the source does not
  settle, the known exceptions inside the sentence, and who decided or why in a finding of its
  own.
- **Method.** One line names the dimensions, and one line for each method says what it turned
  up. Name one there only if the reader can see its work under a label, in this reply. A
  case-by-case review lists every case. *Written down in advance* is shown by quoting the
  plan's own "ruled out by" line and saying what was found. *Raw over summary* and *Provenance*
  need a label and a result like any other. Another line goes through the rest, all of them,
  and says why it left the others out. Nothing on that line says or implies that a method was
  used. For *Goal beyond the goal*, *Noun to verb* and *Rawest material* the reason is: "belongs
  to the plan in Stage 1, not to this analysis".
- **Options are treated alike.** Every option gets the same questions and the same assumptions,
  under the same headings. What is assumed for one is assumed for all, or becomes an option of
  its own. A cost or conflict that applies to several is shown for each of them. Give each about
  the same room.
- **Evidence lines hold findings only.** What might happen, or could be arranged, goes under
  "Depends on". A gain says what the option gives, never that it keeps the good side of another
  option without its cost.
- **Findings stay findings.** A finding reports what was seen. Keep what it means for an option
  in that option's evidence, never in the finding.
- **The expert question** would be just as useful whichever option is right.
- **Before sending, check the findings:** open each cited source once more, and look past it
  for a record that says otherwise. A count, a "none", a "first" or an "only" is the likeliest
  to be wrong: search for the case that breaks it, or say how far you looked.
- **Before sending,** take each sentence that touches an option and ask whether it would read
  the same if the evidence pointed the other way. If not, state the evidence and take out the
  judgement. Then check the headings, the tradeoffs and the weakest part the same way: they
  leak a verdict as easily as the options do.

## Stage 5 — Accept or challenge

The user accepts everything, accepts some findings, or challenges any of them by label.

- **Only a clear yes accepts.** Thanks, interest or silence on a finding is not one: ask what
  they mean, and leave the status line as it was.
- **Some accepted, the rest not mentioned:** update the status line, name the findings still
  open, and ask about them. Stage 6b waits until none is.
- **A challenge to a finding, an option or a method** goes to Stage 6a.
- **A challenge to the question itself** goes back to Stage 1, however small it is: show the
  changed question and plan, and wait. Findings were made to answer the old question, so say
  which would carry over instead of patching the analysis in place. None stays accepted: the
  user accepts again once the changed question has its own Stage 4.
- **Everything accepted,** with or without objections noted, goes to Stage 6b.

## Stage 6a — A challenge

Re-check before agreeing. Test the finding against fresh evidence, a check run again, or an
outside judge, and open the reply with the result, not with "you're right". A challenge is
settled by evidence, never by rewording.

First say which kind of challenge it is:

| Kind | What to do |
|---|---|
| New evidence, or a flaw in the method | Re-check with it |
| Disagreement with neither | Re-check anyway. If the finding holds, it stands: say what was checked, give the cheapest thing that would overturn it, and ask what the user had in mind |
| A different weighting of risks or goals | The findings stay as they are, and the weighting is carried into Stage 6b and the conclusion |

- **Open the cited source again** and compare it with the finding's words. Then look for
  evidence the analysis has not cited yet: rereading alone can overturn a finding, but it
  cannot confirm one. If there is no such evidence, say where you looked and that no second
  source exists: nothing is conceded, and the finding stands as written, with its confidence.
- **Quote the finding as it was written,** and say which of its words the evidence overturns
  and which it leaves standing.
- **Concede only what the evidence shows,** even when the user is sure, senior or in a hurry.
  If the evidence still supports the finding, say so and show why.
- **The wording changes only where evidence contradicts it.** An exception the finding already
  named, a limit it never denied or a more careful way to put it is not a contradiction. Leave
  the finding and its confidence as written, open with "it stands", and give the limit beside
  it as a note.
- **Redo every finding, table cell and option that relied on it,** and list each one. If
  nothing relied on it, say that. A finding whose words or confidence changed is no longer
  accepted: take it out of the status line and ask about it again.
- The options stay treated alike here too, and nothing says what the change means for the
  outcome.

```
Challenged: [label], as written: "[the finding]"
Kind: [new evidence or flaw, disagreement, or weighting]
Re-checked against: [the cited source, and evidence not cited before]
Result: [what holds, what does not, in the finding's own words]
[label], now: [the finding, with its source, confidence and what would overturn it]
Also redone: [each finding, table cell and option, and what changed in it]
```

Then return to Stage 5. There is no limit on rounds. If the user still disagrees, they can
accept with the objection noted: the status line carries it, and Stage 7 has to address it.

## Stage 6b — One narrow question

Propose one narrow open question for the conclusion to answer. Say what it covers and what it
leaves out, and take up any weighting the user gave. The reason given for the question favours
no answer to it: say why it is worth settling, never which way it looks.

```
Question to conclude on: [one narrow open question]
Covers: [what]
Leaves out: [what]
Why this one: [what settling it decides]

Agree, or edit it?
```

Wait for the user's reply before Stage 7. An edited question is the one to answer: use the
user's words, and ask again only if the edit could mean two things. An edit that the accepted
findings do not cover is a changed question and goes back to Stage 1. A challenge to a finding
here goes to Stage 6a.

## Stage 7 — Conclusion and way forward

Take *Execution Flow* steps 8 and 9 on the agreed question.

```
Question: [as agreed]
Answer: [the answer]
Recommended way forward: [steps; the first names the skill or person that takes it]
Confidence: [High, Medium or Low, and what it rests on, by label]
Objections addressed: [each noted objection, and how much of the answer rests on that finding]
What would change it: [the observation]
Cheapest test: [the test, what it costs, and what being wrong would cost]
Judged by: [what or who, other than you or the model, and what is still unjudged]

Accept and close, or challenge?
```

- **An objection is answered with its weight:** how much of the conclusion rests on that
  finding, counting the findings that were redone because of it, and what the answer would be
  without them.
- **Accepting closes the run and starts no work.** The way forward only names who takes the
  first step.
- **A challenge to the conclusion** redoes the conclusion. One that undercuts the accepted
  analysis, by withdrawing or disputing a finding, returns to Stage 5: say so, take the finding
  out of the accepted ones in the status line, re-check it as in Stage 6a, and wait. No new
  conclusion comes with it.

## Skipping ahead

"Just give me the answer", at any stage, goes straight to the conclusion in Stage 7's shape. It
adds a line that lists by label every finding the user has not yet accepted, and says how far
the answer rests on them.

Before Stage 4 there is no analysis yet, so it is done first and shown briefly, and no finding
counts as accepted. It works the same when the first message asks for the verdict: the question
goes on top.

## When something is missing

A source that cannot be reached, a record that does not exist, a question no outside judge
covers:

- Name the gap where the reader meets it: in the Stage 1 plan if it is known by then, and in
  Stage 4.
- Lower the confidence of every finding it affects.
- Give the cheapest way to close it, and who can.

The run never fills the gap with a guess, and never acts as its own judge: a check the model
makes of its own work is reported as that, not as a judgement.

Return to `SKILL.md`.
