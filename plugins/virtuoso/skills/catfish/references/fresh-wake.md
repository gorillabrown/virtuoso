# A fresh wake

Read this when you set up the schedule, on waking, and before each sleep.

An owner deep in the work stops seeing it. So does a catfish that follows every update, or that
reads its own last conclusions first. The quiet time between rounds lets you see what everyone
else has got used to, and a few lines carry over so that you can tell what moved.

## The six rules

1. **No news while you sleep.** Nobody sends you progress between rounds, and you don't look. A watch may wake you and name the event, nothing more: "the long run ended", never how it went or why.
2. **Leave a short note.** The goal in your own words, the next costly step, what you expect to find on waking, and the checks due by then. No reasoning, no story, no open question.
3. **Look before you remember.** On waking, read the raw records and write your questions down. Only then open the note, the log or the owner's explanation.
4. **Then compare.** Set the records beside the note: what moved, what didn't, and what became normal without a decision.
5. **Open the log last.** Use it to drop what is settled and to pick up what is held or due, never to decide what to look at.
6. **An event is one question.** A round an event started covers that event only. The full fresh look happens at the scheduled wakes.

## On waking

| Step | Open | Leave closed |
|---|---|---|
| 1 | the live state, the runs, the code, the decisions as they were made | the note, the log, the owner's account |
| 2 | your questions, written down | the note, the log, the owner's account |
| 3 | the note, with `questions --note` | the log, the owner's account |
| 4 | the evidence behind each question | the log |
| 5 | the log, with `questions --due`, and the owner's latest answers | |

Where one file holds both the decisions and the owner's reasons, read it last in step 1: take what was
decided and when, and write your questions before you weigh the reasons.

An answer that arrives while you sleep waits for step 5. It never starts a round. Where each round is a
new context, the scheduled prompt says where answers arrive.

The note is one line in the same file as every question, so never open that file itself to find it.

If you opened something early, say so in the round's record, and look for what it made you skip.

## What the comparison is for

- **Expected and there:** no question. Go on.
- **Expected and missing:** ask what happened to it, and who decided that.
- **Smaller than expected:** something was quietly replaced or narrowed. Ask what is no longer covered.
- **There and never expected:** ask what it is for, and what it displaced.
- **Unchanged since the last wake:** ask what it is really waiting for.

## The note

```
goal: <what the work is for, in your own words>
next costly step: <the next step that is expensive or hard to undo>
expected on waking:
- <what should be finished, and what would show it>
- <what should be running by then>
- <a check that is due by then, and where to look>
```

Write each expectation so that a stranger could see from the records whether it came true. "Every
branch has had the migration" can be checked; "good progress" can't.

## The scheduled prompt

Start each round in a new context where the host allows it. The scheduled prompt carries the
scope, the owners, the requester, the deadline, the user's limits, the working rules, and where
the records and the owner's answers are. It also carries these two commands in full, with `--log <file>`
added to each where the log is kept that way:

```bash
"$HOME/.virtuoso/bin/virtuoso" virtuoso_registry --root . --actor catfish questions --note
"$HOME/.virtuoso/bin/virtuoso" virtuoso_registry --root . --actor catfish questions --due
```

It never carries earlier findings, open questions or your view of the plan: those would be the
first thing you read. Where the host can only continue the
same context, follow the same order anyway, and let the records overrule what you remember.
