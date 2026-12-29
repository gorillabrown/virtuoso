# The 27 domains

Read this in the cold look, before you write any question. Speed, Altitude, Depth and Range
are the four moves in Felix Rieseberg's "How to be more ambitious: A tutorial for humans with
models" (felixrieseberg.com, 13 October 2026). Domains 13 and 18 to 27 draw their
questions and methods from that essay, restated in this plugin's own words. Turning a noun into a
verb (domain 25) is from Tom Kelley and Jonathan Littman, *The Art of Innovation*, through
Rieseberg. Fixing the pass mark in advance (domain 24) is this plugin's own addition; the essay
does not contain it.

Each domain has three lines: **Ask** gives its questions, **Read first** the raw records that
answer them, and **Method** the real technique to use. Doing the method means producing what it
produces, such as the list, the count or the trace. Using its name is not doing it.

The domains tell you where to look. They are not a form. Start from the next costly step, go
through every domain in a full round, and keep only the questions that could change a decision.
A domain with nothing to ask gets one line naming what you read, never an invented question.

## Speed: the same result, sooner

### 1. Sequencing

- **Ask:** **Parallel:** "Why can't we do X while Y completes?" **Wrong order:** "What if the long job runs overnight and the short ones go first?" **Smaller slice:** "Can a safe part ship or merge first?"
- **Read first:** start and end stamps of the recent jobs, the queue, and the plan's own order.
- **Method:** draw the critical path from the measured durations, then ask only about steps on it.

### 2. Dependencies

- **Ask:** **Real dependency:** "Does this need Y's finished result, or only its interface?" **Undecided input:** "Is it possible to do A and B, even though C is not decided?"
- **Read first:** the files, inputs and locks each step really uses, not the arrow in the plan.
- **Method:** for each wait, name the exact thing handed over. A wait with nothing handed over is a habit.

### 3. Idle capacity

- **Ask:** **Idle capacity:** "What is holding back the unused capacity?" **Readiness:** "What would let the next job start the minute this one ends?" **Preparation:** "What part of the next step can be done now, before the result is known?"
- **Read first:** the slot or runner log, refusal and retry logs, and the last activity of each seat.
- **Method:** list every gap between "could start" and "started", with what each waited for.

### 4. Ownership

- **Ask:** **Ownership:** "Who picks this up when it finishes, and do they know?" "If this fails while nobody is looking, who finds out, and how?"
- **Read first:** the handoff messages, the live session list, and what each watcher fires on.
- **Method:** walk one handoff from end to end, naming who acts on success, on failure and on silence.

### 5. Deadline

- **Ask:** **End of the run:** "Working back from the deadline, what is the latest safe start for each remaining piece?" "What gets dropped first if one piece fails once?"
- **Read first:** the deadline as it was given, and the measured time of each piece, failed tries included.
- **Method:** schedule backwards from the deadline, with room for one failure of the costliest piece.

### 6. Model and effort

- **Ask:** **Model fit:** "What in this job calls for this model, and what would really change on a cheaper one?" **Effort fit:** "What could a wrong step damage here, and is this effort level too thin for that, or more than it needs?" **Future settings:** "Which model and effort level will the next job run on, and why?" **Switching:** "Is it safe to change this agent's model mid-job, or should that wait for a clean stop?"
- **Read first:** the setting of each running and queued agent, and what earlier jobs of that kind needed redone.
- **Method:** compare redone work across settings for the same kind of job.

### 7. Checks and gates

- **Ask:** **Expensive gate:** "Can the same check run sooner or cheaper, with the same protection?" **Same check twice:** "Has this check already passed on these same inputs, so this run only repeats it?" **Deferred finding:** "This finding is carried to [the gate]: what does fixing it now cost, against it failing there?" **Serial discovery:** "These stops are one class: can one sweep find the rest now?" "What will the costly check run that nothing has run yet, or has only run in smaller pieces?"
- **Read first:** what the last costly runs failed on, what the cheap checks cover, and what each run was given as input.
- **Method:** set what the costly gate runs beside what this same version has already been through. The difference is where it will fail. Every question here carries both costs: running the check, and missing one fault.

### 8. Rules and limits

- **Ask:** **Real limit or a choice:** "Is this limit measured, or set by someone, and who could lift it?" **Origin of a rule:** "Why is it done this way, and is that reason still true?"
- **Read first:** the place the rule was first written, and the event that led to it.
- **Method:** trace the rule to its source, then test whether that event could still happen.

### 9. Risk

- **Ask:** **Downside:** "If Y fails, is the lost work bigger than the time saved?" "What does this save each time, and what would one miss cost?"
- **Read first:** how often this has failed, and what each failure cost.
- **Method:** expected loss: how often it fails times what a miss costs, set beside the saving, with both numbers sourced.

### 10. Resources

- **Ask:** "Will memory, disk and usage cover what is queued?" "What else will be running at that moment?"
- **Read first:** live use of each resource, peak use of the last such job, and the usage left.
- **Method:** add the peaks of everything that will overlap, and compare the sum with the limit.

### 11. Forecasts

- **Ask:** "What is this estimate based on, and is that still true?" "What did the last three like it really take?"
- **Read first:** measured times for the same kind of work, retries included.
- **Method:** a base rate: start from how similar work really went, then adjust for what differs.

### 12. Records

- **Ask:** "Is this decision written where the next owner will look?" "Which two records disagree, and which one is acted on?"
- **Read first:** the decision log, the plan and the live state, side by side.
- **Method:** reconcile: take one decision and trace it through every record that should show it.

## Altitude: the result behind the task

### 13. Outcome

- **Ask:** "Who will choose differently because of this, and between what?" "If this lands exactly as planned, is the goal reached?"
- **Read first:** the goal in the user's own words, then what the current work would deliver.
- **Method:** climb one step at a time from the task to what happens next, and stop where the plan no longer reaches. A question about the goal goes to the user.

### 14. Need

- **Ask:** "What would go wrong if we never did this?" "Which of these steps would change what we do next?"
- **Read first:** who uses the result, and what the last result of this kind changed.
- **Method:** take the step out on paper and name the first thing that breaks. A check is also weighed under domain 9.

### 15. Control

- **Ask:** "Can the owner see the result, change it, and know whether it worked?" "Which of the three is missing?"
- **Read first:** the signal the owner reads, the lever it holds, and the measurement that comes back.
- **Method:** trace one loop, from signal to action to measured effect, and find where it is open.

### 16. Repeats

- **Ask:** "Is this the third case of the same problem, and would one rule end it?"
- **Read first:** the incident, failure and correction records, over more than the last round.
- **Method:** group failures by cause, not by where they showed up, and count each group.

## Depth: one level below what you were told

### 17. Missing link

- **Ask:** "What must exist for this to work, and has anyone seen it?" "What feeds this, and what uses what it makes?" "Which piece between them has nobody been asked to build?"
- **Read first:** the code, data or document at both ends of each connection.
- **Method:** trace one real item from source to use, and write down where the trail stops and where you looked.

### 18. Beliefs

- **Ask:** "Did we measure this, or do we only believe it?" "Which belief, if wrong, would cost the most?"
- **Read first:** the first place the claim appears, and what stood behind it there.
- **Method:** say what the records would hold if the belief were wrong, then go and look for exactly that.

### 19. Raw material

- **Ask:** "Is this built on records, or on someone's summary?" "What did the summary leave out?"
- **Read first:** the records under the summary, for the part the next step rests on.
- **Method:** rebuild one figure from its records, and compare.

### 20. Expert practice

- **Ask:** "What would a top professional do here that nobody has asked for?" "What would they refuse to sign?"
- **Read first:** the specification and how the result will be judged.
- **Method:** name the field's own standard or checklist, go through it, and keep the gaps that matter here.

### 21. Methods and tools

- **Ask:** "Which real instrument was used, and where is its output?" "Would someone who wasn't there know the method from what it produced?"
- **Read first:** the tool's own output, not the sentence about it.
- **Method:** match each claim to the test, query or model that would support it, and list claims with none.

### 22. Ambition

- **Ask:** "Why this target, and not one ten times better?" "What would have to be true to reach that?"
- **Read first:** where the target came from, and the best result anyone has reached.
- **Method:** write down the far target and a time limit for it, list what blocks it, and ask only about the blocker worth removing. Moving the target is the user's call, so that question goes to the user.

### 23. Unknowns

- **Ask:** "What early warning sign haven't we looked for?" "What would we see now if this were already going wrong?"
- **Read first:** the records from just before the last failures.
- **Method:** a premortem: say it has failed, list the likeliest causes, and look for each one's first sign in today's records.

### 24. Proof

- **Ask:** "If the owner said nothing, what would still prove this?" "What result would make us stop, and is it written down yet?"
- **Read first:** the pass mark, when it was set, and whether any result had been seen by then.
- **Method:** fix the pass mark before the result, on cases nobody has tuned to, and prefer a judge that runs.

## Range: what other fields already know

### 25. Real problem

- **Ask:** "Said as a verb, what is this work trying to do?" "Does the plan do that, or only make the thing it is named after?"
- **Read first:** the request that started the work.
- **Method:** replace the noun with a verb and the person it serves, then test each step against that sentence.

### 26. Other fields

- **Ask:** "Which trade meets this problem every day?" "What would they do here first?"
- **Read first:** the verb from domain 25, and the step where the plan is weakest.
- **Method:** borrow the practice, not the voice. Forensic accounting ties figures back to source; epidemiology asks for the denominator and the comparison group; aviation uses checklists and reads back a handoff; intelligence analysis weighs rival explanations; trial law cross-examines the strongest claim; journalism wants a second independent source; control theory sets a target and closes the loop; actuarial science prices the rare large loss; instructional design watches where a newcomer stalls; cartography shows only the detail that scale needs.

### 27. Adversary

- **Ask:** "What would someone betting against this plan check first?" "Which claim would they show to be false?"
- **Read first:** the plan's strongest claim, and the evidence nobody has mentioned.
- **Method:** build the case against the plan from its own records, and ask about the part you could not answer.
