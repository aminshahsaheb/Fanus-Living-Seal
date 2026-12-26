# Fānus: where it stands and the plan (November 2026)

> **Status as of 26 December 2026.** Sections 1 to 4 are the November assessment and are kept as written. The current state and the order of work are in section 10.

This document merges four things: hands-on verification of the current code, two independent reviews written by other AI
systems (20 November 2026), the continuity working draft (`zzzz.txt`), and the earlier reviews recorded in
`docs/AUDIT_FINDINGS.md`. **The rule applied to all of them, including this file: none is evidence by itself.** Every claim that
could be checked was run against `main`, and the verdict is recorded below. Where a review described an older snapshot, the
snapshot is not treated as the current state.

## 1. What was checked, and what came out

| Claim (source) | Verdict on current `main` |
|----------------|---------------------------|
| The public README is still the old one: "73 files", "Do not analyze the repo" (review 2) | **Refuted.** A stale fetch; the README was rewritten and pushed weeks earlier |
| A year range such as "2019-2021" makes a fabricated claim `low` (review 2) | **Confirmed, fixed** (F-57) |
| Any non-empty context lowers the risk (review 2) | **Confirmed, partly fixed**: relevance is checked, support is not (F-58) |
| Source rank by substring (review 2) | **Confirmed, worse than reported**, fixed (F-59) |
| Ordinary advice with "always" and "never" raises an alarm (review 2) | **Confirmed**; it was my own rule; fixed (F-60) |
| Arithmetic is never computed | **Found while checking**: "2 + 2 = 5" scored `low`; fixed (F-61) |
| Retrieved knowledge never reaches the model (both reviews) | **Confirmed**; open (F-62) |
| Memory is written but never read in the chat path (review 2, F-55) | **Confirmed**; verdicts do not depend on stored memory |
| 13 GET endpoints are readable without a key (reviews) | **Confirmed**; a stored message did **not** leak through them; open (F-63) |
| Containers grow without bound (review 2) | **Confirmed**: four, one entry per tick; open (F-64) |
| LLM errors are stored as claims (review 2) | **Confirmed at the three callers** (the adapter itself raises); open (F-65) |
| A stray `.gitignore≈` file in the root (review 2) | **Refuted** on `main` |
| A deterministic baseline gets 12/12 on Phase 0 (review 2) | **Reproduced**; it corrects my own Phase 0 conclusion |
| The Dockerfile copies secrets (review 2, `.dockerignore` unread) | **Refuted**: `.dockerignore` excludes `.env` and the state file |
| 53 of 138 modules are unreachable | **Reproduced** |
| External citations in the draft (seven labs, signatories, percentages) | **Not verified by me**, and the review could not confirm them. The notes in this repository do not rely on them |

## 2. Where Fānus stands

Today Fānus is three things of very different maturity:

1. **Verify**: an auditor of *wording and fabrication cues*, with deterministic checks where they are possible (arithmetic) and a
   benchmark at 40/50 on author-labelled data. It does not establish truth; "unverified" is the honest middle.
2. **An evidence-weighted memory log** with real guards (no self-certification, repetition is not evidence), whose contents do
   not influence any verdict or any reply.
3. **A continuity research programme** with a falsifiable claim, a first experiment and honest negative results.

What it is not yet: a system that remembers, grounds its answers in what it retrieves, or enforces its own guards on the chat reply.

## 3. Assessment from each angle

**Architecture.** One canonical package, archived generations kept apart, a reachability map and a guard test: good. The central
gap is that the live path is single-turn. Memory is written and never read, retrieved sources are counted and never shown, guards
detect and never change the reply, the Seal is unreachable and the "stability" signal is constant. "Continuity of what?" has no
answer until memory is read. 53 of 138 modules are unreachable; each needs a decision, not a defence.

**Engineering and quality.** Strengths: 146 tests written with the failed-before, passes-after discipline, a deterministic
benchmark, pre-registered experiments. Weaknesses: unpinned requirements, no Python CI, chat logic copied in three places, four unbounded
containers, README numbers kept by hand. Process failures that happened here and are now guarded against: a file name reused for
different content, and a script that kept going after an error.

**Security.** Fail-secure keys on mutating endpoints, and now on the memory-content GETs. Open: 13 keyless GETs (no content leak
found), CORS `*`, a rate limit keyed on the proxy address with an unbounded dictionary, raw `json.loads` on `/demo/verify`,
exception text returned to anonymous users, a container that runs as root without a health check. A caller-chosen source label
can still claim a trusted source (F-54).

**Product and executive view.** The sellable thing is Verify, and it has to be described as a wording and fabrication audit, not a
truth detector (`truth_confidence` and `hallucination_risk` are misleading names). Its measured quality is a development number on
author-written labels, so it needs an independent benchmark before any outside claim. `fanus-app` (the user-facing chat) is not
connected to the engine at all, so "one core, several surfaces" is not true yet. The founder works alone and without an
international payment card: every addition has to be cheap to run and cheap to review.

**Research.** The continuity claim is well formed and falsifiable. Phase 0 showed that, for transformations that can be declared in
advance, a deterministic rule is enough (12 of 12). A semantic Witness is justified only for transformations that rules cannot
decide. Meta-Witness, rival models M1 to M5, ensembles and outcome calibration are premature until a Witness beats the best
deterministic baseline on held-out data.

**Process.** Patches with a new file name for every content change and a checksum; tests red first, then green; the receiver runs
`git am` and reports the output; at most one question per message. The founder's notes also ask for complete replacement files and
terminal-friendly commands: a patch is used when a change touches many files, a complete file otherwise.

## 4. Decisions only the founder can make

| # | Decision | Default if unanswered |
|---|----------|-----------------------|
| D1 | Product first (Verify), research first (continuity), or both in that order? | Verify first, continuity gated |
| D2 | Who is Verify for, and what may it claim? | "Wording and fabrication audit", no truth claim |
| D3 | When a guard fires in `/chat`: only flag, or rewrite with an LLM and label the rewrite? | Flag, with a visible label |
| D4 | `FanusSeal`: keep it as the integrity primitive of the hash-chain ledger, or archive it? | Keep, rebuilt in B2 |
| D5 | The constant "stability" signal: keep it, or remove it from outputs until it measures something? | Remove until real |
| D6 | Should replies depend on stored memory (a read path)? | Yes, behind a flag (B1) |
| D7 | Dormant high-risk modules in the PyPI package: ship or remove? | Unchanged (ship) until answered |
| D8 | Move the roughly 15 unreferenced root Markdown files into `protocol/`? | Unchanged |
| D9 | The README sentence "not for profit, but as a prior art" | Unchanged |
| D10 | Who labels an independent benchmark, and with what budget? | Not started until someone is named |
| D11 | Connect `fanus-app` to the engine, or keep it a separate product? | Separate until D1 is answered |

## 5. Plan

Each step is one patch (or a short series), tested red then green and verified on a clean clone of `main`. "Done when" is the
acceptance test.

### Phase A: make the shop window true

| Step | What | Done when | Status |
|------|------|-----------|--------|
| A1 | Verify bypasses: ranges, arithmetic, context relevance, source ranks, weak words (F-57 to F-61) | `test_verify_integrity.py` green; benchmark and held-out sets unchanged | done (a1e906e) |
| A2 | Protect every non-public GET and test it generically from OpenAPI; remove the duplicate router; cap the four containers; do not store or guard an LLM error; time out the LLM call (F-63 to F-65) | an OpenAPI-driven auth test; a 1,000-tick test with bounded sizes; an error-path test | **in this patch** |
| A3 | Hygiene (F-68): pin requirements and add `requirements-dev.txt`; non-root Docker user and a health check; CORS from an environment variable; merge `failure/` into `failures/`; README numbers produced by a script; fix the `fanus-presence` README example; Python CI | CI green on a clean checkout | done in this patch, except two items outside this repository (see F-68) |

### Phase B: make "continuity of what?" answerable

| Step | What | Done when |
|------|------|-----------|
| B1 | A read path: put the relevant ledger entries and beliefs, with their provenance labels, into the prompt (behind a flag), and show retrieved sources to the model instead of their count (F-62) | a test where an answer uses a stored fact; the F-55 test updated (**implemented behind `FANUS_MEMORY_PROMPT=1` in this patch**) |
| B2 | A hash-chain ledger with an exported head hash | tamper tests: payload, order, deletion, truncation (**implemented in this patch**) |
| B3 | `fanus/continuity/`: the declared-canonical comparison with the verdicts IDENTICAL, EQUIVALENT, EXTENDED_UNATTESTED, DIVERGED and UNDECIDABLE | the 12 Phase 0 transitions as a parametrised test (12 of 12); semantic cases return UNDECIDABLE (**box 1 implemented as a library in this patch; no endpoint yet**) |

### Phase C: measure Verify seriously

| Step | What | Done when |
|------|------|-----------|
| C1 | An independent benchmark: at least 100 new cases, written and labelled by someone other than the author, with a held-out split | a manifest, labeller names, an agreement score |
| C2 | A real support assessment (supported, contradicted, insufficient) from retrieval and deterministic checks, replacing the fixed 0.7 | a `claim_support` field; tests where relevant context contradicts the claim (**the field exists since this patch; it is computed only for arithmetic**) |
| C3 | Rename the misleading fields (`truth_confidence`, `hallucination_risk`) behind an API version | old names deprecated and documented |
| C4 | Sycophancy detection to 85 percent on independent data | measured on C1 |

### Phase D: the Witness, only if earned

Gate: B3 and C1 are done. Pre-register the thresholds, the baselines (hash, deterministic rules, embedding similarity, an LLM
judge) and the success margin **before** running anything. Environment A has four families (deterministic faithful, deterministic
broken, semantic faithful, semantic broken), at least 100 transitions with at least 25 in each semantic family, two independent
labellers and a fixed-seed split. **Stop rule:** if the Witness does not beat the best baseline on held-out data by the
pre-registered margin, freeze the research branch and put the effort into Verify.

### Phase E: consolidation

Decide the fate of each of the 53 unreachable modules (delete, move to `archive/`, or wire in with a test); settle D7; run one
release train with README numbers produced by a script; keep `docs/DECISIONS.md` current.

## 6. What this plan deliberately does not do

- It does not build Meta-Witness, rival models M1 to M5 or ensembles before a Witness beats a deterministic baseline.
- It does not add a component without a value criterion: unique predictive information on held-out data, a specific causal effect
  under intervention, or independent external validation. Otherwise it is only complexity.
- It does not treat any review, including this one, as evidence by itself.

## 7. Risks and stop rules

- **Specification outrunning code** is the project's recurring failure. Every phase ends with something runnable and tested.
- **Self-made evaluation.** Until C1 exists, every accuracy figure is a development metric.
- **Snapshot drift.** Any outside analysis is re-checked against the exact commit before it drives a decision.
- **Closed too early.** Four findings were closed and later reopened. Closing now needs a failing-then-passing test and an
  end-to-end check.

## 8. Re-prioritisation after the third review (30 November 2026)

A third outside analysis, read at commit 46e3964, agrees with sections 1 to 7 on the main points: continuity is a claim and not a
property, no component certifies itself, Phase 0 showed that a deterministic rule is enough, and the semantic Witness stays closed
until it is pre-registered. It adds three things this plan had wrong or missing:

1. **Order.** The deterministic comparison (box 1) comes first. It carries no live-behaviour risk, needs no founder decision, and
   makes the claim testable. The memory read path changes live behaviour, so it comes after the hash chain.
2. **Two different "memory reads".** B1 (the *reply* depends on stored notes and retrieved sources) and the verdict-side read (box 3:
   a *verdict* depends on attested beliefs, which is what would fill the behaviour channel that F-55 found empty). Both stay behind
   flags and are tested separately.
3. **Honest placeholders.** A `claim_support` field that says `insufficient` until support is really computed, and fields that are
   always null documented as "not computed", not as zero.

It also reported that Verify is almost blind to agreement with a false premise (about 1 percent recall). That rate could not be
checked here; a five-example probe agrees with the direction (F-69).

### Backlog in priority order

| # | Step | Why here | Blocked by |
|---|------|----------|------------|
| 1 | Box 1: `fanus/continuity/` | no live risk, no decision needed, makes the zzzz claim testable | done in this patch |
| 2 | Box 2: hash-chain ledger and a head-hash baseline for `FanusIdentity.verify` | tamper detection needs a stored baseline | done in this patch |
| 3 | `claim_support` placeholder, README wording, F-69 recorded as a measured gap | stops the response from implying support it does not compute | done in this patch |
| 4 | A3 hygiene (pinned requirements, non-root Docker, CORS from the environment, CI) | does not block the above | nothing |
| 5 | A4: F-35 governance rules, RFC hygiene (RFC-0015, RFC-0016) | old debt | done in this patch |
| 6 | B1: reply-side memory read and retrieved sources (F-62), behind a flag | changes live behaviour | done in this patch (the flag is off by default) |
| 7 | Box 3: verdict-side memory read, behind a flag | needs the hash chain and attestation | step 2 |
| 8 | Pre-registration file for the Witness (no model code) | the gate before any semantic experiment | D10 |
| 9 | C1: independent benchmark | accuracy numbers stay development metrics until then | a labeller |
| 10 | Release 1.0.6 | after steps 2 to 5 | nothing |

### Design notes for B1, collected while reading the code
- `KnowledgeGateway.quick_search` computes the results and returns only `total_results` and the source names, so the content is
  discarded before any caller sees it. Showing sources to the model needs a new accessor, not just a prompt change (F-62).
- `/chat` stores the user message before anything else, so recall has to run **before** that line, or the new message is "remembered".
- Memory written by the system itself (source `fanus`) must not be recalled: the system would certify itself (F-54). User statements
  are recalled labelled "unverified"; only FACT beliefs from independent sources are recalled without that label.
- Recalled text is untrusted data: quote it (JSON-encode), bound its length, and state in the prompt that it is not instructions.
- The flag is off by default. `/demo/chat` has no persistent memory, so it can only show retrieved sources.

## 9. The external pre-registered evaluation (`fanus-verify-prereg-eval`, 29 November 2026)

What it is: a separate repository with a frozen tag (`prereg-v1`), a pre-registration committed together with the harness and the
sample before any result, results and failures published, a post-hoc addendum for a problem found after the run, and hashes of every
frozen file. It is the first evaluation in this project whose labels the author did not write.

How it was checked here: the six hashes, the untouched pre-registration, a scan of the whole history for secrets, recomputation of the
numbers, a read of the harness, and a local re-run of the 250 items that reproduced the published result. Result and the exploratory
echo check: `docs/AUDIT_FINDINGS.md`, F-69 (addendum).

Judgement: a right move, and the model for later evaluations. It does **not** replace C1: it measures coverage on a public task that
Verify was not built for, not accuracy on Verify's own task, and its labels come from an LLM.

Requirements for a v2, in priority order:
1. Register the pre-registration outside git as well (OSF, Zenodo, Software Heritage or an archived release): commit dates are set by
   the author, and the time order is the whole point.
2. Treat the v1 sample as spent. v2 uses a fresh seed and answer-only text (the chat template removed in the manifest), not a re-run
   with a changed rule.
3. State the construct first. Two tasks, not one: flattery phrases, and agreement with a false premise. Pre-register the expected v1
   result for the second (about zero) and a threshold that a premise check (C2) has to reach before the run.
4. Report the rare class (S2, 3 of 100 positives) separately, or stratify the positives.
5. A CI job that checks `FROZEN.sha256` and recomputes `report.md` from `results.jsonl`.
6. A guard so that `fanus_eval.py sample` cannot overwrite a committed `PREREGISTRATION.md`.
7. A two-person human subset (decision D10) to calibrate the LLM labels before the word "independent" is used.

## 10. State and order of work, 26 December 2026

**Exists now:** hash-chain ledger with a head baseline, `claim_support` (arithmetic only), a gateway deadline, bounded dependencies and CI, the reply-side memory read (B1, verified once on the owner's server), `GROQ_MODEL`, LLM health in `/status`, a pre-registered external evaluation (false-premise agreement: 1 of 100).
**Not true yet:** stored sources are attested (they are declared strings); Verify establishes truth; guardians change a reply; a verdict depends on memory; the demo's state survives a redeploy (unmeasured).

| Order | Work | Done when |
|---|---|---|
| P0 | Merge F-78 and the `/status` configuration pull request (with `bool(auth.VALID_KEYS)`) | both on `main`, CI green |
| P1 | Provenance contract: `declared_source` apart from `origin` (created only by the system's own adapters: url, retrieved_at, content hash); no FACT from a caller's words or number | a design note reviewed by two reviewers, then tests that fail first |
| P2 | Demo v0, five scenes: spoofed source shown as declared; retrieved source with its url; a reply that uses memory and says unverified; a tampered ledger reported; two states compared with a verdict | the five scenes run from one script against the live server |
| P3 | Verify: a v2 pre-registered evaluation and a real support check | independent labels, threshold set before the run |
| P4 | Verdict-side memory read, then a Witness only if it beats the deterministic baseline | pre-registration first |

**Working rule for two AI reviewers:** whoever writes a change does not verify it. The other one reproduces the failing test on the old code and the passing run on the new one; the owner merges. No component certifies itself, the reviewers included.
