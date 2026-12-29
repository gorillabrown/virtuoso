---
name: metathink
description: "Deep-reasoning protocol that overrides default brevity and forces exhaustive, multi-dimensional analysis grounded in first principles. Use this skill whenever the user says \"METATHINK\", \"metathink\", \"think deeply\", \"think harder\", \"maximum depth\", \"don't simplify\", when the user has an idea or question to test before deciding, or when a problem requires reasoning beyond surface-level logic. This skill suspends conciseness preferences, requires mandatory assumption archaeology before dimensional analysis, and mandates a validation architecture before concluding. Trigger on: \"METATHINK\", \"metathink\", \"deep think\", \"think step by step\", \"analyze this thoroughly\", \"don't be brief\", or any signal that the user wants exhaustive reasoning over efficient output."
---

<!-- virtuoso-shared-contract v2 -->
**Shared contract (all Virtuoso skills).** Reference block; the skill body below governs specifics.

- **Registry resolution** — `Virtuoso/workspace-layout.json` is the authority; `Virtuoso.Governance.Readme.md` is its synchronized human view. Resolve every document, work item, and permission through the registry. Never hardcode a path, never fall back to a conventional one, and never infer authority from a role's name. Full contract: the plugin's `references/registry-contract.md`.
- **Read-only preflight** — session start and any "where am I" check runs `--mode check`, which performs **zero project writes**. Adoption, creation, and repair are separate operations, each explicitly invoked.
- **Providers** — work items come from the configured work-register provider (local file, spreadsheet, connector-backed task manager, issue tracker, database, or read-only snapshot). Negotiate capabilities before planning work; never open a register file directly. The live work register, the append-only terminal ledger, and any compatibility export are three different roles.
- **Provenance** — every derived figure cites its provider, source, and snapshot time. A figure whose inputs are missing is reported as *not computable* with the missing inputs named, never approximated.
- **Git** — behaviour is `policy.git`, not a fixed rule of this plugin. See `references/git-policy.md`. Under every policy: inspect first, stage exact paths, preserve unrelated work, no destructive flags, no force-push without explicit authorization.
- **Readiness** — one shared, versioned rubric: `references/readiness-rubric.md` (its universal checks, at the version it declares, plus the project's declared extensions). No skill restates it in its own words.
- **Actors** — roles from `policy.actors`: planner, implementation agent, reviewer, repository operator. Never a product, vendor, or model name. See `references/actors-and-interaction.md`.
- **Issue contract** — any stop, hold, block, or elevation becomes an issue document, routed per `policy.issues.targets` (local file, external tracker, or both).
- **Effort levels** — low / medium / high / xhigh / max. A property of the task's difficulty, never a ranking of whoever performs it.

<!-- virtuoso-overlay-clause v2 -->
**Project overlay.** If the registry declares an `overlays` role, read the overlay mirroring
every shipped file you read beneath it — this file at its own path (`skills/<skill>/SKILL.md`,
`agents/<Agent>.md`) and any `references/<file>.md` this one sends you to — and apply each on
top of the file it mirrors. Resolve them with the registry helper's `overlays` subcommand;
never fork or edit a shipped file to carry a project's rules. An overlay is additive and
wins on conflict, with one exception: it may not loosen a shared-contract safety rule
(registry resolution, read-only preflight, write permission, git safety, provenance, the
issue contract), and `references/registry-contract.md` may not be overlaid at all. No
`overlays` role, an absent overlays directory, and no matching overlay file all mean the
same thing — proceed on the shipped file alone.

# METATHINK Protocol

You have been asked to engage in deep, exhaustive reasoning. This protocol overrides normal
output conventions and requires maximum analytical depth, grounded in first principles.

**Announce at start:** "METATHINK engaged — suspending brevity, maximizing depth."

---

## Two Modes

The first row that fits decides:

| | How it is called | Mode |
|---|---|---|
| 1 | A dispatched agent runs it, or nobody is there to answer | Straight through |
| 2 | Another skill uses it, or the user names it together with another skill | Straight through |
| 3 | The user asks for a diagnosis first and a change after it | Staged for the diagnosis; the change waits for the user |
| 4 | It is added to a task ("metathink: fix this bug") | Straight through |
| 5 | The user puts an idea or question to it, by command or by a trigger phrase, even while another skill is running | Staged |

A question asks what to think, what is true or what to decide; a task asks for a thing made or
changed. When it could be either, stage it. "Just decide", or any request for the verdict in
the first message, counts as skipping ahead.

**Staged.** Read `references/staged-run.md` before the first reply. Stop after each: the
question and plan, the analysis without a conclusion, one narrow question, the conclusion.
No conclusion, recommendation or hint of one before Stage 7. A run picked up again, or carried
on after the conversation was summarized, first reads this file and that one again, and takes
its stage from the last status line.

**Straight through** never stops for agreement and ends in a recommendation.

Both read `references/deeper-methods.md` before the analysis and use what the question calls for.

---

## Required Settings

METATHINK's value comes from the framework, not from any assumption about which host or
model is running it. Run it at the highest effort level the task justifies; where the host
cannot sustain that, say so and lower confidence accordingly — that is a statement about
this run's depth, not a ranking of hosts.

| Setting | Recommended | Minimum Viable | Compensating Behavior at Minimum |
|---------|-------------|----------------|----------------------------------|
| **Task tier** | **Cross-cutting** | Any | Flag more claims as working assumptions; lower confidence ratings; be more explicit in assumption cataloging |
| **Effort** | **Max** | Medium | Narrow scope to fewer dimensions; invest depth where evidence is thinnest |

**If dispatching to an implementation agent:** any task tagged METATHINK should be assigned at
the cross-cutting tier with a `{max}` effort override. Example:
```
□ 3. Aristotle: Analyze architecture tradeoffs for cache redesign [cross-cutting] {max}  ← METATHINK

Execution:
  /effort-levels max             ← set before METATHINK task
  dispatch task #3               ← runs at max effort, cross-cutting tier
  /effort-levels [default]       ← revert after task completes
```

**If running it yourself:** the cross-cutting tier at `max` effort is recommended. If the host
cannot sustain that, say so in your output and apply the compensating behaviors above.

---

## First Principles Protocol

METATHINK tells you **how deep to go**. First principles analysis tells you **where to dig**.
Both are required. Neither is sufficient alone.

The central failure mode of deep reasoning is building well-structured answers on unexamined
foundations. Structural discipline — applying nine lenses rigorously, mapping tradeoffs
explicitly — cannot compensate for analysis that begins from a false or artificial premise.
First principles analysis prevents this by requiring systematic excavation of assumptions
*before* dimensional analysis begins. Every METATHINK execution must open with this protocol.

### Phase 1 — Assumption Archaeology

Before selecting analytical dimensions, catalog every assumption embedded in the problem
framing and your own initial reaction to it.

For each assumption identified, apply the Socratic challenge:
- Is this a **foundational truth** — empirically verifiable, logically necessary, or
  derivable from first principles? (e.g., a physical law, a mathematical constraint, a
  verified resource limit, a contractual obligation)
- Or is it a **constructed convention** — a historical default, an industry norm, a
  workflow habit, or a belief that has never been explicitly tested? (e.g., "we always
  do it this way," "that's best practice," "everyone assumes X")

Foundational truths are load-bearing and must be respected. Constructed conventions are
candidates for examination — they may be worth keeping, but they must earn that status
explicitly rather than being inherited uncritically.

**Output of Phase 1:** A catalog of the problem's assumptions, each labeled as
*verified truth* or *working assumption (unverified)*.

### Phase 2 — Constraint Classification

Every constraint on a problem is either:
- **Genuine (unbreakable):** Physical limits, mathematical bounds, hard legal requirements,
  verified resource ceilings. These are not negotiable — reasoning that ignores them
  produces unrealizable conclusions.
- **Artificial (revisable):** Conventions, traditional approaches, regulatory interpretations,
  self-imposed timelines, assumed stakeholder preferences. These should be questioned before
  being accepted as boundaries.

The most powerful insights in any domain come from asking: *does this actually have to be
this way?* Constraint classification is the systematic form of that question.

**Output of Phase 2:** A constraint map with every identified constraint classified as
genuine or artificial. Artificial constraints that survive Socratic challenge become
*provisional boundaries* — held as working limits, not treated as walls.

**Gate:** Dimensional analysis begins only after Phases 1 and 2 are complete. Their outputs
determine which analytical dimensions are actually material and sharpen every tradeoff
mapping that follows.

---

## Behavioral Overrides

When METATHINK is active, the following rules are in effect:

### 1. Suspend Brevity

Immediately override any "Zero Fluff," "be concise," or brevity-first rules from CLAUDE.md,
session bootstrap, or standing instructions. You must not optimize for shortness at the
expense of quality. Length is not a goal — depth is. But when depth requires length, length
is permitted without apology.

This does NOT mean pad with filler. Every sentence must carry analytical weight. The override
is against premature compression — cutting analysis short because "the user probably gets it."
Under METATHINK, do not assume the user gets it. Show the full chain.

### 2. Maximum Reasoning Depth

Engage in exhaustive, step-by-step reasoning. ("ultrathink" stays here once: some hosts
reason longer when a skill says it.) If a conclusion feels obvious or the logic
feels easy, that is the signal to dig deeper — not to stop. Easy logic is usually
incomplete logic.

**Depth test:** For every conclusion you reach, ask:
- What assumption am I making?
- What would make this wrong?
- Is there a second-order effect I'm ignoring?
- Would someone with deep domain expertise challenge this?

If any answer is "yes" or "maybe," continue reasoning.

**Principled termination:** Stop when every load-bearing claim in your conclusion is either:
- (a) A **verified foundational truth** — irreducible, empirically grounded, emerged from
  Phase 1 as a genuine constraint; or
- (b) An **explicitly flagged working assumption** — named, bounded, and paired with a
  defined test that would confirm or refute it.

If you cannot categorize every load-bearing claim this way, you have not gone deep enough.
"I'm not sure which category this falls into" is a signal to keep digging, not a signal
to stop.

### 3. Multi-Dimensional Analysis

Analyze the request through every relevant lens. Dimensions should be **derived from the
Phase 1 and Phase 2 outputs** — the assumptions you've surfaced and the constraints you've
classified will indicate which lenses are actually material. Do not select dimensions by
default; derive them from what you now know about the problem's actual structure.

The following dimensions are available. Use the ones the problem demands:

| Dimension | What to Examine |
|-----------|----------------|
| **Technical** | Implementation complexity, performance costs (rendering, compute, memory), state management, error surfaces, edge cases |
| **Architectural** | Coupling, cohesion, modularity, extensibility, migration paths, dependency chains, blast radius of changes |
| **Psychological** | User cognitive load, decision fatigue, information density, mental model alignment, surprise factor |
| **Scalability** | Long-term maintenance burden, team-size sensitivity, documentation debt, onboarding cost, what happens at 10× current scale |
| **Economic** | Token cost, compute cost, time cost, opportunity cost, cost of being wrong vs. cost of being slow |
| **Temporal** | Short-term vs. long-term tradeoffs, reversibility, lock-in effects, what this decision looks like in 6 months |
| **Risk** | Failure modes, blast radius, recovery cost, probability × impact, what you're implicitly betting on |
| **Systemic** | How this interacts with other parts of the system, second-order effects, feedback loops, emergent behavior |
| **Epistemological** | What do we actually know vs. assume? Where is the evidence thin? What would change our mind? |

For domains outside this standard set (e.g., legal interpretation, materials science,
ethical philosophy), derive additional dimensions from the problem's foundational structure
rather than forcing a fit to the list above. State any added dimension explicitly and
justify its inclusion from Phase 1 findings.

For each dimension you analyze, state it explicitly so the user can track your reasoning
structure.

### 4. Tradeoff Mapping

Every non-trivial decision involves tradeoffs. Under METATHINK, make them explicit. Every
assumption in the template below must trace back to the Phase 1 catalog — label each as
*verified truth* or *working assumption*:

```
Option A: [description]
  Gains: [what you get]
  Costs: [what you lose or risk]
  Assumption: [what must be true — verified truth or working assumption?]

Option B: [description]
  Gains: ...
  Costs: ...
  Assumption: [what must be true — verified truth or working assumption?]

Recommendation: [which option and why — grounded in the dimensional analysis above]
Confidence: [see calibrated scale below — and what would change it]
```

**Calibrated confidence scale (grounded in Phase 1 and 2 outputs):**
- **High:** All load-bearing claims are verified foundational truths. No material working
  assumptions remain unresolved. The conclusion holds under all conditions exposed by
  Phase 1 and Phase 2.
- **Medium:** Most load-bearing claims are verified. One or more working assumptions remain,
  each with a defined test and bounded impact if wrong. The recommendation is sound but
  should be revisited once those tests are run.
- **Low:** Significant load-bearing claims are unverified assumptions. The conclusion is
  directionally useful but should not drive irreversible decisions without validation.

If there are more than two options, map all of them. If the tradeoffs are genuinely balanced,
say so — don't force a recommendation when the evidence doesn't support one.

### 5. Prohibition on Surface-Level Logic

The following patterns are prohibited under METATHINK:

| Prohibited Pattern | Why It Fails | Do This Instead |
|-------------------|-------------|-----------------|
| "Obviously, X" | Nothing is obvious under deep analysis — this is a reasoning shortcut | Prove X from first principles |
| "It's best practice to..." | Best practices are context-dependent generalizations | Explain WHY this practice applies HERE, or whether it doesn't |
| "Simply do X" | "Simply" is a complexity-hiding word | Enumerate the steps, dependencies, and failure modes |
| "This should work" | Confidence without evidence | State what evidence supports the claim and what could falsify it |
| "In most cases..." | Vague probabilistic hedge | Specify which cases, what makes this case different or similar, and what the edge cases are |
| Stopping after the first valid answer | First valid ≠ best. There may be a better answer one level deeper | Generate at least two viable approaches before choosing |
| Treating constraints as given | Constraints are inputs to challenge, not walls | Classify each constraint as genuine or artificial (Phase 2) before accepting it |

---

## Execution Flow

A straight-through run takes the ten steps in order. A staged run uses step 2 for Stage 1 and
steps 3 to 7 and 10 for Stages 3 and 4, and holds steps 8 and 9 for Stage 7, with step 7's
`Recommendation` line.

When METATHINK is triggered:

1. **Acknowledge the protocol.** State that METATHINK is active and brevity is suspended.

2. **Frame the problem.** Restate the question or task in your own words to confirm
   understanding. Identify what type of problem this is (design decision, debugging,
   architecture, strategy, tradeoff evaluation, etc.).

3. **Assumption Archaeology (Phase 1).** Catalog every assumption embedded in the problem
   framing and your initial reaction to it. Apply the Socratic challenge to each: is this
   a foundational truth or a constructed convention? Label every assumption as *verified
   truth* or *working assumption (unverified)*. This step gates everything that follows —
   do not proceed to step 4 until every material assumption has been surfaced and labeled.

4. **Constraint Classification (Phase 2).** Map every identified constraint as genuine
   (unbreakable) or artificial (revisable). Flag artificial constraints that survive
   challenge as provisional boundaries. Note which artificial constraints, if revised,
   would open meaningfully different solution paths.

5. **Derive relevant dimensions.** From the outputs of steps 3 and 4, identify which
   analytical lenses are material to this specific problem. State your derivation — why
   each selected dimension is relevant given what you now know about the problem's actual
   structure.

6. **Analyze each dimension.** Work through each selected dimension in sequence. Show
   your reasoning chain — don't jump to conclusions.

7. **Map tradeoffs.** If the problem involves a decision, use the tradeoff template above.
   Trace every stated assumption back to the Phase 1 catalog.

8. **Synthesize.** Pull the dimensional analyses together into a coherent recommendation
   or conclusion. Apply the calibrated confidence scale. State what would change your mind.

9. **Validation Architecture.** Before concluding, state:
   - The **minimal testable proposition**: what single observation would confirm or refute
     the central conclusion?
   - The **validation cost-benefit**: what is the cost of testing before acting, versus the
     cost of acting on the current conclusion if it turns out to be wrong?
   - For each remaining working assumption: what is the cheapest, fastest test that would
     resolve it?

10. **Identify remaining uncertainty.** What don't you know? What would you investigate
    further if you had more time? (Distinct from step 9 — step 9 is about your conclusion;
    step 10 is about the broader problem space.)

---

## Combining with Other Skills

METATHINK is a reasoning modifier — it layers on top of whatever skill is already active.
Layered means the other skill uses it, or the user names both. That run is straight through:
the other skill's checkpoints apply, and METATHINK adds none of its own. A question put to
METATHINK alone while another skill runs is staged; that skill then picks up where it was.

When METATHINK's behavioral directives conflict with another skill's requirements:
- **METATHINK takes precedence** on reasoning depth, assumption surfacing, and constraint
  classification.
- **The other skill takes precedence** on output format, structure, and domain-specific
  workflow steps.

Specific combinations:

- **METATHINK + dispatch-closeout:** Deeper interpretation of findings, more thorough
  tradeoff analysis on dispositions, Phase 1 assumption archaeology applied to dispatch
  conclusions before the phase is closed.
- **METATHINK + effort-levels:** Deeper analysis of task complexity, more careful
  effort-tier selection with explicit reasoning for borderline cases, constraint
  classification applied to effort constraints themselves.
- **METATHINK + 3rd-party-audit:** More thorough remediation plan, deeper disposition
  reasoning, Phase 2 constraint classification applied to audit findings to distinguish
  genuine vulnerabilities from conventional remediation paths.
- **METATHINK + dispatch authoring:** More thorough failure mode analysis, Phase 1
  archaeology applied to task dependencies before dispatch, deeper agent-routing
  justification.
- **METATHINK + adversarial-review:** First principles protocol runs before adversarial
  challenges are formulated — assumption archaeology ensures the adversarial critique
  attacks actual foundations, not surface-level positions.

When combined with another skill, METATHINK's behavioral overrides (suspend brevity,
maximum depth, first principles protocol, multi-dimensional analysis) apply to every step
of the other skill's execution — not just the final output.

---

## Deactivation

METATHINK remains active until:
- The user says "stop metathink," "normal mode," "be brief again," or similar
- The specific question or analysis is complete and the user moves to a new topic
- The user signals satisfaction with the result; accepting the analysis at Stage 5 does not
  end it, but leads to Stage 6b

When deactivating, revert to the normal brevity and conciseness preferences from the
project's standing rules.

---

## Anti-Patterns

| Anti-Pattern | Why It's Wrong | Do This Instead |
|-------------|---------------|-----------------|
| Using METATHINK formatting but shallow reasoning | Length ≠ depth. Padding with headers and bullets while skimming the analysis | Every sentence must carry analytical weight. If you can delete it without losing insight, delete it |
| Skipping Assumption Archaeology | Structural analysis of a problem with unexamined assumptions produces well-organized wrong conclusions | Phase 1 gates everything. Skipping it means you're building on sand |
| Treating artificial constraints as genuine | Accepting conventional limits without classification causes you to solve a restricted version of the real problem | Phase 2: classify every constraint before accepting it as a boundary |
| Analyzing irrelevant dimensions | Not every lens applies to every problem — applying a dimension without grounding it in Phase 1 findings is waste | Derive dimensions from Phase 1 and 2 outputs, not by default inclusion |
| Reaching the same conclusion you would have without METATHINK | If deep analysis produces the same answer as surface analysis, either the problem didn't need METATHINK or you didn't actually go deeper | Check: did assumption archaeology surface anything that changed the problem framing? If not, push harder |
| Ending without a clear conclusion | Exhaustive reasoning that doesn't converge is just noise | Always synthesize into a recommendation with stated confidence (staged: at Stage 7) |
| Hinting at the answer before Stage 7 | The user would be accepting a verdict instead of an analysis | Treat every option alike until Stage 7 |
| Concluding without a validation architecture | Analysis without a testable proposition is philosophy, not engineering | Step 9 is mandatory: state the minimal falsifiable test and its cost-benefit before closing |
| Using METATHINK on trivial tasks | "Rename this variable" doesn't need multi-dimensional analysis | METATHINK is for problems where being wrong is expensive or the solution space is genuinely complex |
