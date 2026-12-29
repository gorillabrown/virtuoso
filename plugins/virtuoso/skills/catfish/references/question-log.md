# The question log

Read this before you record a round. The log keeps each question, what was decided and what came
of it, so that a change is judged by its result and not by having been made.

## When to write what

| When | Event | It carries |
|---|---|---|
| A question goes out | `ask` | `round`, `domain` (its number), `question`, `evidence`, `to` (`owner` or `user`), `aboutCheck` (`true` or `false`) |
| A question is held back | `ask`, with `waitingFor` | the step it waits for |
| A question for the user | `ask`, `to` is `user` | also `options` (two or three) and the owner's `recommendation` |
| A settled question's facts changed | `ask`, with `reopens` | the old id, and what `changed` |
| A domain raised nothing | `read` | `round`, `domain`, and what you `read` |
| Domains the user left out, or an event didn't touch | `skip` | `round`, `domains` (their numbers), `reason` |
| A held question goes out | `send` | its `id` |
| It is answered drop or change | `answer` | `id`, `answer`, `decidedBy`, `effect`, `check`, `checkDate` |
| It is answered keep | `answer` | `id`, `answer`, `decidedBy`, `reason`, `cost` |
| The effect is known | `result` | `id`, `result`, `source`; also `cost` when it made things worse |
| Events settled it first | `overtaken` | `id`, `reason` |
| Before you go dormant | `sleep` | `round`, `goal`, `nextStep`, `expect` (a list) |

- `checkDate` is written `YYYY-MM-DD`.
- `decidedBy` names the owner or the user, never you.
- A keep's `cost` is what keeping costs, in the owner's words. When you asked once and got none, write "not given".
- `aboutCheck` is `true` for any question whose answer could drop, narrow or replace a check, whatever its domain. To drop or change it, the answer also carries `costOfRunning` and `costOfMiss`. Where one isn't known, write "not known", and only once the owner has seen that.
- The owner's `recommendation` comes from the record or from the owner. Write "none given" when there is none.
- `result` is `verified`, `no effect`, `made things worse` or `not measurable`. Its `source` is an existing file, named in full or from the project's root, or a web address, from a record you didn't write. Every result needs one, `not measurable` included. Cite a commit by its web address, or by a project file that records it. A later result replaces an earlier one, so record again when a change that looked right goes wrong.
- The log gives each question its id and stamps each event. Never write either yourself.

## The commands

Put the round's events in one file, as a list:

```json
[
  {"event": "ask", "round": 3, "domain": 17, "question": "<the question>", "evidence": "<what you read, and where>", "to": "owner", "aboutCheck": false},
  {"event": "read", "round": 3, "domain": 10, "read": "<the records that raised nothing>"}
]
```

All the events in a file are written, or none. The first command shows what would be written;
the second writes it:

```bash
"$HOME/.virtuoso/bin/virtuoso" virtuoso_registry --root . --actor catfish questions --append <events file>
"$HOME/.virtuoso/bin/virtuoso" virtuoso_registry --root . --actor catfish questions --append <events file> --apply
```

A new question gets its id when it is written, so its answer goes in a later file.

| To see | Add to `questions` |
|---|---|
| the note from the last sleep, and nothing else | `--note` |
| checks now due, held questions, unanswered ones with their age | `--due` |
| the same with every change still waiting for its result, for the hand-over at the end | `--due --date 9999-12-31` |
| the domains a round neither asked about, read for nor skipped | `--coverage <round>` |
| questions by answer, changes by result, and every change that ever made things worse | `--totals` |
| any line that breaks a rule | `--check` |

A project that registers the `questionLog` role keeps the log where it says. In any other project,
add `--log <file>` to every command, naming a file outside every project, in a folder that exists, so
that watching the project changes nothing in it. Put the events file outside the project too.

**Where no command can run,** keep the same fields in the round's notes, and the note for waking
in a file of its own, so you can open it without seeing the rest.

## Following a change to its result

1. When the owner decides, agree the expected effect, the way to check it and the check date.
2. When the date comes, read the project's own record of what happened. The owner's word, or yours, is where to look and not the result.
3. Take any cost or saving from a measured record. Where the cost wasn't measured, write "not measured" as the cost, never a guess. The result stays what it was: a change known to have made things worse is never `not measurable`.
4. If it made things worse, tell the user and the owner at once.
