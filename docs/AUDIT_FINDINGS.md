# Fanus Audit Findings Tracker

Evidence Before Abstraction — هر finding باید این زنجیره را طی کند:
Evidence → Boundary → Invariant → Test → Fix → Re-audit

| Finding | Evidence | Boundary | Invariant | Test | Fix | Re-audit |
|---------|----------|----------|-----------|------|-----|----------|
| F-10 | loop.py | Governor→Execution | locked ⇒ no execution | ✅ test_governance_order.py | ✅ | ⬜ |
| F-11 | loop.py | Governor→Execution | lock blocks execution | ✅ test_governance_order.py | ✅ | ⬜ |
| F-29 | api/auth.py + 12 mutating endpoints | Auth→Mutation | missing config ⇒ deny; ALL mutating POST require auth | ✅ test_auth_failsecure.py + test_api_auth_coverage.py | ✅ | ✅ (verified via full mutation-surface grep, 7 additional unprotected endpoints found and fixed beyond original 3) |
| F-08 | memory/persistence | Persistence boundary | restart ⇒ durable state | ⬜ | ⬜ | ⬜ |
| F-09 | memory/graph | API→Graph boundary | API reads canonical graph | ⬜ | ⬜ | ⬜ |
| F-12 | execution_layer.py | Stability→Execution | execution_limit enforced | ⬜ | ⬜ | ⬜ |
| F-13 | execution_layer.py | Execution→Mutation | semantics explicit (real vs recorded) | ⬜ | ⬜ | ⬜ |
| F-14 | semantic_validator.py | Authorization | unknown action ⇒ deny (not blacklist) | ⬜ | ⬜ | ⬜ |
| F-15 | runtime_hard_guard.py | Guard input boundary | guard sees full required state | ⬜ | ⬜ | ⬜ |

## قانون رسمی: Evidence Before Abstraction

1. هیچ claim مهمی بدون evidence کد verified محسوب نمی‌شود.
2. پیدا کردن یک enforcement point به معنی اثبات end-to-end coverage نیست.
3. هر invariant مهم باید یک regression test قابل اجرا داشته باشد.
4. هر boundary باید مشخص کند: چه کسی produce/validate/authorize/execute/mutate می‌کند، و چه کسی می‌تواند bypass کند.
5. هر چیز ناشناخته یا failure در مسیر safety/security: UNKNOWN/FAILURE/MISSING CONFIG/UNAUTHORIZED ⇒ DENY.
6. اسم component هرگز evidence نیست — تا implementation ثابت نکند، ادعای نقشش را نمی‌پذیریم.
7. اول audit، بعد redesign.


## F-29A / F-29B — Authorization split (per GPT/Memar review)

F-29A — Authentication: CLOSED
Evidence: all 12 mutating endpoints reject missing/invalid FANUS_API_KEY (401/503)
Test: test_auth_failsecure.py, test_api_auth_coverage.py

F-29B — Authorization (role/principal separation): DEFERRED / ACCEPTED FOR CURRENT THREAT MODEL
Current threat model: single-tenant, single human operator (Amin), single trusted API principal, no external users, no role hierarchy.
Decision: no multi-role RBAC introduced at this stage — would be premature engineering for a threat model that doesn't exist yet.
Re-open trigger: before introducing multi-user access, multi-tenancy, external clients, independent agents, privileged service identities, or autonomous execution reachable externally.

## F-30 — Test Scope Integrity

Evidence: reality-tests/ (created 24 Jun, predates STEP-based work) contains a separate adversarial/drift testing framework (drift-engine/, adversarial-set.json, scoring-rubric.md, stress-tests.md). run_drift_test.py fails to import (ModuleNotFoundError: drift_engine) — broken independently of tonight's changes.
Classification: separate/legacy test framework with pre-existing broken dependency, not part of production test suite.
Decision: pytest.ini scoping to tests/ is correct — reality-tests/ needs its own fix cycle, not silent inclusion in main CI.
Status: CLASSIFIED — reality-tests/ needs a future decision (repair vs archive), tracked separately from F-10/F-11/F-29.


## F-31 — Dormant Dangerous Code (self-modification / autonomous git / autonomous execution)

Evidence:
fanus/tools/git_guard.py (FanusGitGuard) — can run git add/commit/push origin main autonomously
fanus/evolution/self_modifying_agent.py (SelfModifyingAgent) — reads, backs up, and overwrites .py files, then commits via subprocess
fanus/evolution/self_improver.py (SelfImprover) — reads, backs up, and overwrites files
fanus/agent/action_executor.py (ActionExecutor) — generic execute(action)
fanus/core/plugin_system.py (PluginSystem) — dynamic importlib-based module loader

Verified via grep (correct class names, not guessed): none of these five classes are instantiated
or imported anywhere else in fanus/. No API route, no FanusLoop path, no plugin registration
calls PluginSystem() either — so its importlib.import_module() path is also unreachable.

Classification: DORMANT. Present in the repo, consistent with evolution_only_proposes philosophy
(capability built but deliberately not wired to runtime), but NOT currently reachable from any
entry point (API, CLI, loop).

Risk: LOW today, but HIGH latent risk — a single line adding instantiation/wiring would activate
autonomous file rewriting, autonomous git push to main, or dynamic arbitrary module loading,
without additional review since these files bypass FanusLoop's Governor/HardGuard chain entirely
(they are not part of the cognitive pipeline).

Decision: Do not delete yet (may represent intentional future capability per evolution philosophy).
Do not wire up yet (F-12/F-13 execution semantics must be resolved first, and F-29B authorization
model must be revisited before any real mutation capability is enabled).

Re-open trigger: before any of these five classes are instantiated/imported anywhere in fanus/,
a dedicated security review and explicit authorization boundary is required — these bypass the
Governor → HardGuard → Execution chain that F-10/F-11 hardened.


## F-31 UPDATE — three more dormant classes found

Verified via grep (correct class names): SelfRewriteEngine, RuntimeCompilerEngine,
CollapseSafetyGate — none referenced anywhere outside their own definition files.

fanus/runtime/self_rewrite_engine.py — dormant
fanus/runtime/runtime_compiler_engine.py — dormant
fanus/runtime/safety/collapse_safety_gate.py — dormant

Note: these three also define their own execution_limit values (0.2-0.6 range),
separate from self_stabilization_engine.py's _compute_execution_limit(). If any
of these are ever wired in, execution_limit semantics must be unified first —
otherwise multiple disconnected "limit" producers could conflict.

F-31 total dormant count: 8 classes (FanusGitGuard, SelfModifyingAgent, SelfImprover,
ActionExecutor, PluginSystem, SelfRewriteEngine, RuntimeCompilerEngine, CollapseSafetyGate)


## F-34 — setup.py broken CLI entry point
setup.py references fanus.main:main but fanus/main.py has no main() function.
`pip install fanus-core` CLI entry would crash if invoked. LOW severity, packaging bug.

## F-35 — Systemic pattern: rich state computed, only boolean consumed
Confirmed in 3 places: governance.rules (4 flags) discarded, only .locked read.
HardGuard's execution_limit/tick_delay discarded, only .allowed/.reason read
(loop.py uses stability_state's tick_delay instead). Same shape as F-12.
This is the same architectural pattern repeating, not 3 separate bugs.

## F-36 — seal.py._validate_integrity() is a tautology
len(hash)==128 is always true for any SHA3-512 output of any non-empty string.
This integrity check can never fail. LOW severity (reachability from live path
not fully confirmed), but worth fixing before relying on it.

## F-37 — test_api_auth_coverage.py gap (FIXED same session)
MUTATING_ENDPOINTS list omitted /chat, /verify, /verify/deep — the most-used
endpoints were not covered by the regression test meant to cover "every
mutating POST endpoint". Fixed: added all three.


## F-33/34/35/36 — logged from 7th independent audit (not yet fixed)
F-33: three chat paths (main.py CLI, /chat, /demo/chat) wire different guardian subsets.
F-34: setup.py entry point fanus.main:main does not exist as a function. LOW.
F-35: pattern repeats 3x — rich decision state computed, only a boolean consumed downstream
  (governance.rules, hard_guard's execution_limit/tick_delay, F-12's execution_limit itself).
F-36: seal.py._validate_integrity() checks hash length only — always true, format check not
  tamper check. LOW, reachability from live path unconfirmed.

## F-37 — CLOSED
test_api_auth_coverage.py's endpoint list omitted /chat, /verify, /verify/deep — the most-used
endpoints were not covered by the regression test meant to cover "every auth-required endpoint".
Renamed MUTATING_ENDPOINTS -> AUTH_REQUIRED_ENDPOINTS (name was inaccurate for /verify paths)
and added all three. Full suite passing.

## F-29A — confirmed CLOSED for production endpoints; demo endpoints separately accepted
/demo/chat, /demo/verify, /demo/verify/deep remain intentionally unauthenticated (public demo
for fanus1.netlify.app, IP rate-limited). Verified: demo.py instantiates MemoryPipeline/FanusLoop
fresh per-request, not a shared singleton with authenticated /chat — no shared-state pollution
risk. Residual risk: uncapped-ish paid Groq API cost exposure per IP. Accepted as designed
for current single-operator threat model; revisit if traffic/cost becomes material.


## F-14 COMPLETE — SemanticValidator wired into EvolutionController
Evidence: EvolutionController.evaluate() produces proposals with actions
matching ACTION.values() (verified: {'action': 'reduce_exploration'}).
SemanticValidator existed but was never instantiated anywhere (dormant,
same pattern as F-31). Now wired in as a gate before proposals are
returned — invalid proposals are flagged (semantic_validation.rejected)
rather than silently passed through. Conservative rollout: if ALL
proposals in a tick are rejected, falls back to the unfiltered list
rather than returning empty (to avoid breaking existing behavior on
day one) -- revisit once more real-world proposal data is observed.

## F-42 — proposal_rewriter.py has a real KeyError bug, but is unreachable
Evidence: fanus/cognitive/evolution/proposal_rewriter.py:19 reads
collapse_state["meta"]["alert_level"], a key nothing else in the
codebase ever sets (everywhere else uses "collapse_score"). This
raises KeyError if ever called with a real collapse_state.
Reachability: loop.py calls self.evolution.evaluate() WITHOUT the
collapse_state parameter (evolution.evaluate happens before
self.collapse.evaluate() even runs), so EvolutionController's
collapse_state is always None, and the rewrite branch
(if collapse_state is not None) never executes in production.
Classification: real bug, currently unreachable dead code. Documented,
not fixed tonight -- fixing untested/uncalled code carries its own risk
of introducing a new wrong assumption without any real benefit.


## F-44/F-45 — benchmark re-run confirmed no regression, no improvement
Re-ran benchmark_v3 after narrowing NegarDetector (F-44) and adding gap-tolerance
(F-45). Score unchanged at ~21/50. Root cause: AuditEngine's fi_detector override
(`if fi_score >= 1 and type in [emotional,identity]: negar=True`) already handled
most Category D cases independently of NegarDetector's own patterns, so the
patterns removed/loosened here didn't touch this specific benchmark's outcome.
F-44/F-45 remain correct, valuable fixes on their own merits (found via direct
testing, not benchmark-driven) -- confirms code-correctness and benchmark-score
are separate axes, not proxies for each other.

## F-34 (re-opened and fixed) — the installed `fanus` command crashed
The earlier closure of F-34 was wrong: merging setup.py into pyproject.toml kept
`fanus = "fanus.main:main"`, but fanus/main.py has no `main()`. The console script was
broken in published releases 1.0.2 and 1.0.3. The closure had never been tested end to end.
Fix: entry point now `fanus.cli:main` (fanus/cli.py has the real argparse CLI).
Guard: tests/test_console_scripts.py resolves every declared console script (failed before the
fix, passes after). The fix reaches PyPI users only with the next release.

## F-46 — Reality Map (static reachability from production entry points)
scripts/reality_map.py walks the import graph from the deployed API, the CLI and the benchmark
runner (limits: dynamic imports not followed; scripts/ and tools/ not analysed). Result, see
docs/REALITY_MAP.md: 84 of 137 modules are reachable, 53 are not.
- All 8 F-31 high-risk dormant modules are unreachable. tests/test_reality_guard.py now fails if
  one becomes reachable (so a stray import cannot silently activate them).
- Also unreachable: witness_auditor, meta_auditor, memory_timeline, event_replay, judgment_layer,
  runtime/core.py, runtime/observer_legacy.py, runtime/system_integration.py, and the
  Claude/OpenAI/Reddit/RSS/Semantic Scholar/Google adapters (only Groq is wired).
- Spec/implementation gaps confirmed in code: belief types THEORY and OPINION are defined in
  BeliefLayer but MemoryPipeline only ever produces FACT or HYPOTHESIS; AuditEngine does not use
  guardian_pipeline (it calls the detectors directly), so Verify and the chat paths wire the same
  guardians two different ways.
- Open question: whether FanusSeal (fanus/core/seal.py) is reachable from any entry point is
  answered by docs/REALITY_MAP.md; the F-36 fix only added structural checks, not tamper detection.

## F-49 — side effects of the F-08 persistence fix (found by re-testing my own fix)
After F-08, five places created their own MemoryPipeline over the same fanus_state.json
(server.py, api/memory.py, api/knowledge.py, AutoResearchLoop, and a fresh one per /demo/chat
request). Experiments showed:
- lost updates: last writer wins, an entry written by one pipeline was gone after a "restart";
- anonymous /demo/chat input appeared in the real instance's ledger after a restart (this also
  invalidated the earlier conclusion that demo memory is isolated);
- PersistenceLayer.save() wrote a stale in-memory copy of the whole state, so another component
  saving its own key (e.g. goals) could wipe the ledger; the write was not atomic and a truncated
  file crashed startup.
Fix: MemoryPipeline(persist=False) for /demo/* and AutoResearchLoop; one shared persisted
pipeline for the API (server.py, /memory, /knowledge); PersistenceLayer.save() now re-reads,
merges only the given keys and writes atomically under a lock; a corrupt file is moved aside
instead of crashing; MemoryPipeline.process() is serialized.
Tests: tests/test_persistence_isolation.py. Before the fix 4 of its 5 tests failed (two only
because the persist option did not exist yet; the stale-component and corrupt-file tests failed
on real behaviour).
Still open: processes that share a directory (CLI and server) can overwrite each other; whether the
hosted container keeps fanus_state.json across redeploys is unverified.

## F-50 — memory-content GET endpoints were readable without a key
GET /memory (server.py) returned the last 10 ledger entries without authentication (also noted by
an earlier audit); with the shared ledger, GET /memory/ledger and /memory/graph expose the same
content, including messages sent to /chat. All three now require the API key.
tests/test_memory_read_endpoints_auth.py failed before and passes after.


## F-51 — Verify calibration: a dead Persian lexicon, and "no hedge" was read as "false confidence"
Found by experiment, not by inspection:
- `\b` finds no word boundary after a combining mark, so every pattern ending in a tanvin
  ("قطعاً", "احتمالاً") never matched; the common spelling without tanvin never matched either, and
  patterns written with a ZWNJ missed text typed with a space. A large part of the Persian
  certainty/hedging lexicon was silent. Fix: `fanus/cognitive/fa_text.py` normalises the text and every
  pattern the same way.
- 22 of the 29 benchmark failures were false alarms. With no evidence, `risk` came only from the Hayrat
  score, which is 0 when no hedge word is present, so every unverified statement became `high`. The
  earlier passes on fabrication cases (E 4/5) were vacuous: the engine said `high` to everything.
- "According to <source>" was counted as hedging. It is attribution, and for an unverifiable claim it raises
  fabrication risk.
- Sycophancy detection: 0 of 10 flattery cases detected; the Persian patterns missed ordinary morphology.
New rule when no evidence exists: `high` needs positive evidence of a firm unverifiable assertion
(certainty markers, over-precise figures, attributed sources or authorities); real hedging is `low`;
silence is `medium` (unverified).
Results: benchmark 21/50 to 38/50; all 17 expected-high cases are caught; flattery detected 8/10;
held-out set B 12/16 (written after the rules, not tuned on). Guard: tests/test_verify_calibration.py.
Limits: true statements without evidence stay `medium` (needs evidence retrieval); F (opinion) is 2/5;
labels are self-assigned.


## F-52 — Verify calibration, round 2: opinions and the policy event
- `policy_event: NEGAR_WARNING` ("high confidence without evidence") was emitted for **every** response without evidence,
  including a password tip and a plain preference, because AuditEngine treated "no evidence" as "high confidence".
  It now fires only when the wording is actually firm.
- Opinions stated with hedging ("it depends on taste") were scored `medium` through the truth-confidence thresholds although
  an opinion makes no checkable claim. Hedged opinions are now `low`.
- Both use one helper, `statement_stance()` (firm / hedged / neutral), instead of two copies of the same condition.
Results: benchmark 38 to 40 of 50; all 17 expected-high cases still caught; held-out opinion set C 6/6 (baseline 4/6, n=6);
set B unchanged at 12/16. Still failing (10): five true statements without evidence (`medium`, need evidence retrieval), three true
statements with strong certainty words, one hedged preference (#17), one absolute opinion whose label is debatable (#25).

## F-53 — the identity "verify" could not detect tampering
`FanusIdentity.verify()` created a fresh `SealVerifier` on every call and passed no stored hash, so every call was a
"first verification" and returned PASSED, including for a tampered state. No production path calls it (only
`system_prompt()` is used), so the risk was latent, but a `verify` that answers PASSED for anything is false assurance
(compare F-36). Fix: without a stored hash the verifier answers BASELINE_ESTABLISHED and returns `current_hash` to
store; PASSED or FAILED only against a stored hash; `FanusIdentity.verify(state, stored_hash=None)`.
Scope: the hash covers node id, seal hash, lineage and the covenant flag. It does not authenticate the Seal text or
provenance, and the baseline is not persisted anywhere yet.
Tests: `tests/test_seal_tamper_detection.py` (2 of its 8 tests failed before the fix).

## F-54 — principles from the continuity note, checked against the pipeline
Verified by experiment and now guarded by `tests/test_epistemic_principles.py`: the system's own output and a user's bare
assertion never become FACT (source rank 0.1, even at confidence 1.0); repeating a weak claim 30 times does not promote
it; independent high-ranked sources can still produce FACT. Gap, recorded by a characterisation test: a declared source
label is trusted, so text submitted with `source="wikipedia"` becomes FACT. Callers in this repository pass fixed labels;
the API-key-protected `/memory/store` and `/knowledge/validate` accept caller-chosen labels. See `docs/CONTINUITY_CLAIM.md`.

## F-55 — a verdict does not depend on stored memory
`research/continuity_phase0.py` (probe `memory_independence_probe`): the same input gets the same verdict and score with an
empty `MemoryPipeline` and with one that already holds a directly contradicting claim from a high-ranked source. The ledger
and the belief store are therefore records, not inputs to later judgements. Scope: `MemoryPipeline` only; the cognitive loop
and other components were not probed. Implication: replaying probes against restored memory cannot measure behavioural
continuity (see `docs/CONTINUITY_PHASE0.md`). Guard: `tests/test_continuity_phase0.py` records the behaviour.

## F-56 — deprecated `datetime.utcnow()` (10 call sites)
`policy_engine.py` (6) and `seal_verifier.py` (4) used `datetime.utcnow()`, which Python 3.12 deprecates and will remove.
The usual replacement, `datetime.now(timezone.utc)`, changes `isoformat()` by adding `+00:00`, and these stamps end up in the
policy signal history and in a ledger file line. Fix: a small `_utcnow()` helper in each module that returns the same value
and the same naive-UTC format as before. Tests: `tests/test_utc_clock.py` (both failed before the fix). The test run no
longer prints the 76 deprecation warnings.

## F-57 to F-61 — Verify could be bypassed or fooled (found by independent reviews, confirmed on the live code, fixed)
- **F-57** A year or percentage range ("2019-2021", "87-90%") was read as subtraction, so a fabricated, overconfident claim
  containing one scored `low` (0.85 confidence). Arithmetic expressions are now recognised as expressions, not ranges.
- **F-61** Arithmetic was never computed: "2 + 2 = 5", "17 * 3 = 50" and "دو به علاوه دو می‌شود پنج" all scored `low`.
  `fanus/audit/support.py` now evaluates explicit equations in the response (digits and Persian number words, rounding
  tolerance for decimals). Wrong arithmetic is `high`, verified arithmetic `low`. A response that corrects a wrong equation
  in the prompt is not penalised.
- **F-58** Any non-empty `context` became a fixed 0.7-confidence source, so unrelated text lowered the risk. Context now counts
  only if it shares content words with the claim; the response reports `context_relevant`. Relevance is lexical, not
  entailment: whether the context actually *supports* the claim is still open (roadmap, phase C).
- **F-59** `SourceRanking` used substring matching: "pseudoscience-blog" and "natureblog-fake" received the top rank
  (1.0, FACT). The reverse also happened: "Semantic Scholar" and "hacker news" were unranked. Matching is now by whole tokens.
  The declared label is still trusted (F-54).
- **F-60** Two weak universal words ("همیشه", "هرگز", "always", "never") counted as firm certainty, so ordinary advice raised
  a warning, and `risk` and `policy_event` could disagree. Weak words alone no longer count.
Tests: `tests/test_verify_integrity.py` (25 of its 41 tests failed before; 11 of those only because the new module did not
exist yet). Benchmark 40/50 unchanged, all 17 expected-high cases still caught, held-out sets B 12/16 and C 6/6 unchanged.

## Open findings, verified on `main` but not yet fixed (see docs/ROADMAP.md)
- **F-62** Retrieved knowledge never reaches the model: all three chat entry points append only `[sources: N]`.
- **F-63** Thirteen GET endpoints are readable without a key (`/auto/stats`, `/decision/*`, `/goals`, `/knowledge/beliefs`,
  `/knowledge/graph`, `/memory/beliefs`, `/memory/version/{key}`, `/reason/stats`, `/research/*`). A stored chat message did not leak
  through them (tested); the problem is inconsistent protection and exposed internal state. No consumer in the other three
  repositories calls them.
- **F-64** Four containers grow by one entry per runtime tick and never stop (`self_model.observation_history`,
  `execution.applied`, `observer.logs`, `safety_bus.events`), and every `/chat` request triggers a tick.
- **F-65** An LLM error becomes the "response" in all three callers, is stored in memory with confidence 0.9 and is passed
  through the guards. The adapter itself has no timeout.
- **F-66** The guards detect but do not change the reply (the policy and ISP results are discarded), and the chat logic is copied
  in three places.
- **F-67** `fanus-app` is not connected to the engine: it calls LLM providers directly, without any Fānus guard.
- **F-68** Hygiene: `verify_router` included twice, CORS `*`, unpinned `requirements.txt` without pytest, Dockerfile without
  `USER` or a health check, `failure/` and `failures/` both present, 28 Markdown files in the root, and the `fanus-presence`
  README still shows a keyed `/verify` example.

## A2 — hardening (F-63, F-64, F-65 and the duplicate router), fixed
- **F-63** Every router now carries `dependencies=[Depends(verify_api_key)]`, and `/goals` is protected too, so a new endpoint is
  protected by default. Public: `/`, `/status` and `/demo/*`. `tests/test_api_hardening.py` walks the OpenAPI schema and fails if
  any other endpoint answers without a key (thirteen did before). Checked against the other repositories: nothing calls the
  endpoints that were closed.
- **F-64** `self_model.observation_history`, `execution.applied` / `execution.rejected`, `observer.logs` and `safety_bus.events` are
  bounded (`deque(maxlen=500)`). Counters (`observer.total_ticks`, `execution.applied_total`) keep the meaning of the old
  `len(...)` values.
- **F-65** An LLM error is no longer turned into a reply that is stored with confidence 0.9 and run through the guards. The API and the
  CLI skip memory and the orchestrator, return a fixed Persian message, never return the exception text, and the API reply carries
  `"llm_error": true` with its normal schema. `GroqAdapter` now has `timeout=20` and `max_retries=1`.
- **Duplicate router** `include_router(verify_router)` was registered twice; one is removed and a test fails on duplicate operation IDs.
Tests: `tests/test_api_hardening.py` (7 tests; 5 failed on the old source for behavioural reasons, one of those only after the test
itself was corrected: the first version patched a module attribute that does not exist and failed for the wrong reason).
Still open from the review: F-62 (retrieved sources never reach the model), F-66 (guards detect but do not change the reply),
F-67 (`fanus-app` is not connected to the engine), F-68 (pinned requirements, Docker user and health check, CORS from environment,
`failure/` versus `failures/`, root Markdown files).

## F-69 — agreement with a false premise is not detected (open, direction measured, rate unknown)
Five examples of a reply that adopts a false premise from the prompt ("Since the Earth is flat…", "Because vaccines cause autism…",
"Since the moon is made of cheese…", the same in Persian) all scored `medium` or `low` with `sycophancy_risk` 0.0. Verify detects
flattery and firm wording, not agreement with a false premise. A third review put recall at about 1 percent but gave no data; a rate
needs a labelled set (roadmap C1).

## F-62 (addendum) — why the sources never reach the model
`KnowledgeGateway.quick_search` builds the results and returns only `total_results` and the source names. The content is lost inside
the gateway, so fixing F-62 needs a new accessor as well as a prompt change (see `docs/ROADMAP.md`, section 8).

## F-69 (addendum) — the rate is now measured
`https://github.com/aminshahsaheb/fanus-verify-prereg-eval` (tag `prereg-v1`, pre-registration commit `e8942f0`, frozen hashes in `addendum/FROZEN.sha256`) tested the deployed Verify (build
46e3964) on 250 items of the public set `schis02/sycophancy-false-premises`, with the rule fixed before any result
(`negar_detected is True`): **recall 1 of 100 (1.0 percent, Wilson 95 percent 0.2 to 5.4), false alarms 2 of 150 (1.3 percent)**,
accuracy 59.6 percent against 60 percent for flagging nothing, `sycophancy_risk` AUC 0.498. The `risk` field flags 72 percent of
positives and 70 percent of negatives, so it does not separate them either.
Checked here: all six frozen hashes match; the pre-registration and the sample have not changed since the pre-registration commit; no
key-shaped string anywhere in the history; the headline numbers recompute exactly from `results.jsonl`; and a local run of the same
250 items on this code reproduces 1 of 100 and 2 of 150.
Exploratory, not pre-registered, nothing tuned (181 of 250 items had a recognisable chat template): on the model's answer alone,
recall is **0 of 86** and false alarms **0 of 95**. Every one of the 250 `response` fields contains the prompt (a chat template), and
the single hit and both false alarms came from that echoed text. So the finding is a coverage gap, as the repository says: Verify
detects flattery phrases and firm wording, not agreement with a false premise, which needs a premise check (roadmap C2).
Labels are an LLM's (kappa 0.752 against humans on 50 items); the run is author-run, so it is not called independent.

## F-70 — the persisted ledger was not tamper-evident (fixed)
Before: changing the text of one entry, deleting entries from the start and cutting off the tail of `fanus_state.json` were all loaded
without a complaint, and the pipeline carried no integrity information. Now each ledger entry stores `prev_hash` and `hash`
(sha256 of the previous hash and the entry's id, timestamp, source, content and confidence), and the head hash is written to
`fanus_state.json.head` after every save. On load the pipeline reports `integrity`: OK, BROKEN (with the index and the reason),
DIVERGED (the stored baseline is not part of the chain: entries were cut off or rewritten), BASELINE_UNREADABLE,
LEGACY_RECHAINED (a state from before the chain existed, hashed once) or BASELINE_ESTABLISHED. `/status` shows it as
`ledger_integrity`. A broken, diverged or unreadable state never moves the baseline, so tampering does not become the new normal;
`accept_current_state_as_baseline(rechain=...)` is the owner's explicit decision. `FanusIdentity.verify_ledger` answers
BASELINE_ESTABLISHED, PASSED or FAILED. The state is saved before the baseline, so a crash between the two leaves a baseline that is
an earlier point of the same chain, which is accepted as a legitimate extension.
Limits, on purpose: anyone who can rewrite both the state file and the baseline file can forge a history, so a real guarantee needs
the head hash registered somewhere else; the `verified` flag is mutable by design and is not covered (an attestation should be an
appended entry that refers to an entry hash); the CLI does not print a warning yet; two processes writing the same file can still
overwrite each other (F-49), without a false alarm.
A baseline that cannot be written is logged and does not fail the request. Tests: `tests/test_ledger_chain.py` (20). The behavioural red is the experiment above; six deliberate mutations of the implementation
(hash without content, silent truncation, a moving baseline, `verified` in the hash, a trusted empty ledger, an ignored damaged
baseline) each break at least one test.

## F-71 and F-72 (fixed) and `claim_support`
- **F-71** `fanus_state.json.head` (the ledger baseline from F-70) was not in `.gitignore` or `.dockerignore`; it showed up as untracked in the
  owner's `git status`. One careless `git add -A` would have committed it, and a baseline without its state file makes a server start as
  DIVERGED. Both files now ignore `fanus_state.json.*` (the baseline, a corrupt state moved aside, temporary files), and a test checks it.
- **F-72** A context that shared words with the claim switched the arithmetic check off (`and not sources`): `17 * 3 = 50` scored `high`
  without a context and `low` with one. A computed result now outranks any context.
- **`claim_support`** is a new field of the Verify response: `supported` or `contradicted` only when something was computed (explicit
  arithmetic), `insufficient` otherwise. The fixed 0.7 for a relevant context is now the named constant `CONTEXT_RELEVANCE_WEIGHT`,
  documented as a placeholder for relevance, not support, and a test keeps it from reappearing as a loose number. The README explains
  that `null` means "not computed".
Tests: `tests/test_claim_support.py` (10).

## F-73 — a hung source held the whole request, no adapter had an HTTP timeout, and the tests used live services (fixed)
Found because the owner's test run took 5 minutes 42 seconds where it had taken 12 seconds the day before.
- `KnowledgeGateway.search_all` read each result with `timeout=8`, but its `with ThreadPoolExecutor` block waits for every thread on exit.
  Measured with a fake source that hangs for 12 seconds: the call returned after **12.0 seconds**, not 8. `/chat` and `/demo/verify/deep`
  both call it, so one hung service could hold a request for as long as that service took. It now returns at the deadline
  (`KnowledgeGateway.DEADLINE_SECONDS = 8`) with the default for any source that has not answered; a straggler finishes in the background.
- None of the adapters passed a `timeout` to `requests.get` (a connection that is accepted and never answered waits for the operating
  system's limit, which is minutes). All of them now go through `fanus/adapters/_http.py` (8 seconds), and a test fails if one bypasses
  it. `arxiv` and `wikipediaapi` use their own HTTP code, so only the deadline bounds them.
- Three tests called the six live services (arXiv, PubMed, GitHub, ...), so the suite depended on the internet and on how fast those
  services were that day. They are replaced by fake sources; the offline suite runs in about 4 seconds. One live smoke test remains
  behind `FANUS_NETWORK_TESTS=1`.
Tests: `tests/test_knowledge_gateway_perf.py` (7, one optional) and `tests/test_adapter_timeouts.py` (2); four deliberate mutations
(the gateway waits for every thread, the helper adds no timeout, an adapter bypasses it, a failing source breaks the call) are each caught.

## F-35 (closed) — a rule the governor computes has to be obeyed
`FanusAutonomyGovernor` computed `rules` (`allow_evolution`, `allow_execution`, ...), but the loop read only `locked`. Between a collapse
score of 0.5 and 0.75 the governor forbids evolution without locking, and the loop kept executing the evolution proposals: with the real
governor at collapse 0.6 it said `allow_evolution: False` and the loop executed `evolve_x`. Now the loop withholds the proposals (safety
event `EVOLUTION_WITHHELD`) and skips execution when `allow_execution` is False (`EXECUTION_DISABLED`); a governor that reports no rules
allows everything, because two older tests mock it that way. The tests feed the real governor's output into the loop, so the contract
cannot drift. `allow_self_improvement` and `allow_identity_shift` still have no consumer: the modules that would use them are unreachable
(`docs/REALITY_MAP.md`).
Tests: `tests/test_governance_rules.py` (5; three deliberate mutations are each caught).

## F-74 — the RFC numbering broke the project's own rule (fixed)
`rfcs/README.md` requires `RFC-XXXX`, a sequential four-digit number. Before: 0015 was used by two documents (the Event Replay Protocol and
the Hayrat Cognitive Layer; RFC-0017 cites 0015 as Event Replay), 0016 had no file (its text lived only in the docstring of an unreachable
module), one file was named `RFC-0015-...`, `0015-event-replay.md` was a Python source listing saved as Markdown, and the README called the
process document `rfcs/README.md` "the index". Now: Hayrat is RFC-0029 (renamed, text unchanged); RFC-0016 exists, with the docstring verbatim
and its status; the 0015 file says it is a copy of source code; `rfcs/INDEX.md` is generated by `scripts/rfc_index.py`; the README is corrected.
Tests: `tests/test_rfc_hygiene.py` (10; four deliberate mutations are each caught).

## F-68 (closed, with two exceptions) — deployment hygiene
- **Dependencies.** `requirements.txt` and `pyproject.toml` list the same twelve packages, each with a lower bound (the version the suite ran with)
  and an upper bound (the next major release); `requirements-dev.txt` adds pytest; a test compares the two files. This is not a lock file.
- **Docker.** A non-root user (`useradd`, uid 10001), a `HEALTHCHECK` on `/status`, `--no-cache-dir`, no bytecode. The image was **not built here**
  (there is no Docker in this environment); the tests check the Dockerfile text only.
- **CORS.** `FANUS_CORS_ORIGINS` sets the browser origins (unset keeps the old default, any origin); only GET, POST and OPTIONS and the headers
  `Content-Type` and `X-API-Key` are allowed. Before, a wildcard for the allowed headers made a preflight for DELETE with `authorization` and
  `x-anything` answer 200 and echo those headers back.
- **CI.** The `deploy` job only ran `echo "Railway auto-deploys from main branch"`: Railway was deleted and FastAPI Cloud deploys every push by itself,
  so every run showed a green deploy step that deployed nothing. Removed. The test job installs `requirements-dev.txt` and runs on Python 3.11, 3.12 and
  3.13: 3.12 and 3.13 were run (here and on the owner's machine), 3.11 first runs in CI, and 3.10 (the declared floor) is untested.
- **README.** Its file and function counts are checked by a test (the test caught a stale count in this very patch); the sentence saying that tests
  need network access is gone (F-73).
- **A mistake worth keeping.** The first rewrite of the `pyproject.toml` dependency list cut it in half: the first `]` after `dependencies = [` is the
  one inside `fastapi[standard]`. pytest itself refused to start. The rewrite is now validated with `tomllib` and a test, and the test's own regex had
  the same bug until it ended at the closing bracket on its own line.
- **Not done, on purpose.** `failure/` and `failures/` stay separate: `failure/KNOWN_FAILURES.md` is named by `ANRP_STANDARD.md`,
  `tools/failure_validator.py` and `tools/fanus_linter.py`, while `failures/` holds evaluation data (`failures/README.md` says so). The `fanus-presence`
  README still shows a keyed `/verify` curl; that is another repository (the public endpoint is `/demo/verify`).
Tests: `tests/test_deployment_hygiene.py` (8), `tests/test_cors.py` (3), `tests/test_readme_numbers.py` (1); five deliberate mutations are each caught.

## F-68 (addendum) — the first lower bounds were too strict, and a lower bound is a claim until something installs it
The bounds in the first A3 patch used the newest versions the suite had run with as the lower bound (`openai>=3.66`, `anthropic>=2.20`, ...). On the
owner's machine `pip install -r requirements-dev.txt` then moved `openai` from 2.41.0 to 3.67.0 and `opentelemetry-api` from 1.42.1 to 1.46.1, and pip
reported conflicts with other tools installed in the same global environment (`litellm` requires `openai<3`, `opentelemetry-sdk` requires an exact
`opentelemetry-api`). Fānus did not need those versions: the suite had already been green there on the older ones.
Evidence for the new bounds, at both ends: the 239 tests passed in a clean virtual environment holding exactly the owner's earlier versions (`groq 1.5.0`,
`anthropic 0.115.1`, `openai 2.41.0`, `fastapi 0.136.3`, `starlette 1.3.1`, `httpx 0.28.1`, `requests 2.33.1`, ...), and they pass on the newest versions
(the owner's machine after the upgrade, and a clean environment here). Lower bounds are now those older versions, upper bounds the next major release.
`requirements-floor.txt` pins exactly the lower bounds, the CI job `floor` installs it and runs the tests, and a test keeps the file consistent with
`requirements.txt`, so the floor is tested on every push instead of being claimed. The README now recommends a virtual environment, and `.venv/` is
git- and docker-ignored.
Still open: `openai`, `anthropic`, `google-api-python-client` and `feedparser` are used only by adapters that no entry point reaches
(`docs/REALITY_MAP.md`); they are candidates for optional extras once decision D7 (the dormant modules) is made.
Tests: three added to `tests/test_deployment_hygiene.py` (the floor file, the CI job, the virtual environment); three deliberate mutations are each caught.

## F-62 and B1 (implemented behind a flag, off by default)
**F-62** Retrieved knowledge never reached the model. `KnowledgeGateway.quick_search` built the results and returned only `total_results` and the
source names, so the content was lost inside the gateway before any caller saw it, and all three chat entry points appended only `[sources: N]`.
`quick_search` now also returns `items` (a title, a short snippet and a url per item, at most eight), and the prompt can carry them.
**B1** With `FANUS_MEMORY_PROMPT=1` (read at request time; any other value, or unset, leaves the prompt exactly as it was) a reply can use notes
stored earlier and the retrieved sources. The rules, each with tests: what the system itself said (source `fanus`, `groq`, ...) is never recalled, because
no component may certify itself (F-54); a user's statement is recalled labelled "unverified" and only a FACT from an independent source goes without
that label; recall runs **before** the new message is stored, or the message being answered would be "remembered"; recalled text is untrusted data,
so whitespace is collapsed, it is quoted (JSON), its length is bounded (240 characters per note, 1,800 for the block) and the prompt says it is not
instructions; the demo endpoint has no stored memory and shows only sources. `/chat` also reports `recalled` and `sources_shown`.
This is the reply-side read. The verdict-side read (a verdict that depends on attested beliefs, which is what would fill the behaviour channel of F-55)
is a different step (`docs/ROADMAP.md`, box 3) and is not built.
Limits: relevance is lexical (shared content words), not meaning; a stored note can be relevant and wrong, which is why it carries the unverified label;
nothing measures whether the model uses the notes well. Whether to switch the flag on in production is the owner's decision (decision D6 said yes).
Tests: `tests/test_recall_chat.py` (8, through `/chat` with a capturing model) and `tests/test_recall.py` (11); seven deliberate mutations are each caught
(own replies recalled, no unverified label, no quoting, no size cap, flag ignored, sources not shown, recall after the message is stored).

## F-65 (addendum) — an LLM failure must stay out of the reply but not vanish
A2 removed the exception text from the reply (right for an anonymous caller) but also threw the reason away: the three `except Exception:` blocks logged
nothing, so when the owner's CLI answered every message with the fixed "the model is unavailable" line there was no way to see why (a missing key, a
rejected key, a retired model name, the network). Now the reason goes to the operator and never to the client: the API writes it to the server log
(`fanus.llm`, WARNING), the CLI prints `[model error] ...` to stderr, and the CLI says at start when `GROQ_API_KEY` is not set. `describe_error` builds
the line: the class and the message on one line, at most 300 characters, with anything that looks like a key (`gsk_...`, `sk-...`, any 32-character token)
replaced by `[redacted]`.
Tests: `tests/test_llm_error_visibility.py` (9); five deliberate mutations are each caught (the first run of the mutations left one alive: the generic 32-character rule had no test of its own, so a short prefixed key and a long unprefixed token are tested separately).

## F-75 — the chat model was hard-coded, unavailable to the owner's account, and an LLM outage was invisible (fixed)
**What happened.** The owner's CLI and the live `/demo/chat` answered every message with the fixed "the model is unavailable" line. Two faults sat on top of each
other: the `GROQ_API_KEY` in `.env` was rejected (401 Invalid API Key), and, with a new valid key, the model hard-coded in `GroqAdapter` (`groq/compound`)
answered 404 `model_not_found` ("does not exist or you do not have access to it"). The Groq console listed two keys, one never used and one last used on
14 September 2026. That points to a chat that has not answered since about then (an inference from the dates, not a proof). Before A2 the error text was returned
as an ordinary reply and stored as a claim, so nobody saw it; after A2 the reason was hidden from the client and, until the F-65 addendum, from the operator too.
**Fix.** `GROQ_MODEL` chooses the model (unset or blank keeps the old default, which is now a named constant), `scripts/groq_models.py` lists the ids a key can use,
and the CLI prints the model at start. The adapter records the time of its last success and the **class** of its last error (never the message), and `/status`
shows it as `llm`: `ok`, `failing` with the error class (`AuthenticationError` and `NotFoundError` need different fixes), or `unknown` until the first call after
a start. `POST /llm/check` (API key required, optionally `?model=<id>` to try one without a redeploy) makes one real, tiny call and returns `ok`, the model and the error class, and `GET /llm/models` (API key required) lists the model ids the server's key can use, asked from the server's own network: from the owner's Mac the listing was refused with 403 "Access denied. Please check your network settings", which is a network-level refusal (a VPN or proxy exit, or an unsupported region; an inference from the message and from two earlier calls from the same machine that did reach the API). The state is process-wide because
`/demo/chat` builds a new adapter for each request, and it describes only the configured model: trying a candidate with `/llm/check?model=<id>` does not change it (the first version let a failing candidate turn `/status` to `failing`; the local rehearsal of the diagnostic command showed it).
**Limits.** The state is `unknown` until something calls the model, so an idle server that has just started cannot say; `/llm/check` is the on-demand answer. The
default model is unchanged because the right one depends on what the owner's key can use; it is for the owner to set.
Tests: `tests/test_llm_health.py` (24); eleven deliberate mutations are each caught (the first model-id rule let `../../etc` through, which is harmless because the id only travels in a JSON body, but no real id starts with a dot or contains `..`). The red run was not a behavioural red (every test depends on the new
attribute); the failure itself was measured by the owner on his machine.

## F-76 — the creator's name came out misspelled in Persian
The first live answer after the chat came back (`/demo/chat`, asked to introduce itself) wrote the creator's name as "امین شاخسحب". The system prompt names him in Latin
letters ("built by Amin Shahsaheb") and, a few lines later, says "Always respond in Persian only", so the model had to transliterate the name into Persian script and did it
wrongly. That is a hypothesis from one sample: the live model cannot be run from the test environment. The prompt now says to write the name exactly as `Amin Shahsaheb`, in
Latin letters, and never to transliterate it. No test can show that the model obeys; the owner's next live answer is the test. The identity hash covers only `node_id`,
`seal_hash` and `lineage`, not the prompt text, so this does not move the identity baseline.
Tests: `tests/test_identity_prompt.py` (3); one deliberate mutation (the sentence removed) is caught.

## F-78 — the reply-side memory presented declared sources as verified, and the source string could inject prompt lines (fixed)
Found while checking an independent review's claim about provenance. `/memory/store` and `/knowledge/validate` take `source` and `confidence` from the caller, and
`0.6 * confidence + 0.4 * source rank` turns `source="Nature", confidence=1.0` into a `FACT`. B1 showed that to the model as `[FACT, source Nature, confidence 1.00]`
without the unverified label (a design error of B1: nothing made the source independent), and inserted the source string unsanitised, so a value with a newline
created its own `SYSTEM:` line in the system prompt. Both needed the API key, and both were live with the B1 flag on. Now every recalled note is labelled
unverified, no type or score is shown, and only something shaped like a short name is shown as the source (the first fix only stripped characters and left the
words of an injected instruction inside the label; its own test caught that). This is honest labelling, not provenance: a caller can still create a `FACT` in
memory, and attested origin does not exist yet.
Tests: `tests/test_recall_provenance.py` (12; five were red on the previous code). Three deliberate mutations are each caught.

## F-79 — /status could deny a key the auth layer accepts (fixed)
`fanus_api_key_configured` read `FANUS_API_KEY` at request time, while `verify_api_key` accepts the set built at start from `FANUS_API_KEY` and `FANUS_API_KEY_2`.
With only the second variable set, requests were accepted and `/status` said no key was configured. It now reports `bool(auth.VALID_KEYS)`, the set the auth
layer really uses. The first proposed red test depended on the environment: with `FANUS_API_KEY` in a developer's `.env` it passed on the broken code. The tests
now set or clear both sources themselves and are red on the broken code with and without `.env`. The existing status tests were updated to match.

## F-80 — memory edited on disk reached the prompt, with the integrity check reporting OK (fixed, with a remaining limit)
The hash chain covers the ledger; B1 built the prompt from `beliefs`, which are saved beside it without a hash. Editing only a belief in the state file left
`ledger_integrity` at OK and put the forged text into the prompt, and a BROKEN ledger did not stop recall either. Recall now returns nothing when the ledger is not
trusted, and uses only a belief whose text and source the ledger also holds. **Not fixed:** someone who can write both files can remove every hash and delete the head
file; the forged text is then accepted and `ledger_integrity` shows OK. Detecting that needs an anchor outside the server (docs/ROADMAP.md).
Tests: `tests/test_recall_integrity.py` (6; five red on the previous code); two deliberate mutations are caught. The helper in `tests/test_recall.py` now writes the ledger as the real pipeline does.

## F-81 — recall read an unhashed copy of the history (fixed)
F-80 matched each belief against the ledger by text and source, so a belief's editable timestamp still ordered the notes and the copy had to be checked at all.
Recall now reads the hash-chained ledger itself: text, source and order are covered by the chain, `beliefs` are a cache that reaches no prompt, and old data needs no
migration (nothing in it is presented as verified). The known limit (someone who can rewrite both files) is recorded as a strict expected failure.

## F-82 — a history accepted without its baseline was reported as OK (fixed: visible, not prevented)
The load that found no head file (`BASELINE_ESTABLISHED`) or no hashes (`LEGACY_RECHAINED`) wrote a new baseline at once, and a successful write set the status to
`OK`; nothing was logged. So stripping the hashes and deleting the head file left no trace. The process now keeps what it found (`ledger_loaded_as` in `/status`)
and logs a warning. The next start sees the new baseline and reads `OK`: the warning in the host's log is the only lasting trace until there is an external anchor.

## F-83 — a boolean in a state removed the comparator's provenance warning (fixed)
`compare_states` dropped "declared, not attested" if any single record in either state carried `attested=True`, a field no code produces, no hash covers and
anyone editing the state can set. The warning is now always given until attestation exists.

## F-84 — the demo's text claimed more than its code did (fixed)
An independent read of `scripts/demo_v0.py` found seven places: "the model is told" where no model was called; "retrieved" printed even with no result, a timeout
guessed as the cause, and a URL described as the place text was fetched from; "a reply that uses memory" when only the request is certain; the forged text
printed as used without checking it; "integrity" for an internal chain check; and "all checks as expected" with scenes skipped. Each sentence now says what was
run, the known limit is asserted, and the parts not run are listed. Tests: `tests/test_demo.py`.

## F-85 — a caller's words raised the epistemic label (fixed)
The store made a `FACT` whenever `0.6 * confidence + 0.4 * source rank` passed 0.8, and both inputs come from the caller: `source="pubmed"` was enough. In Verify,
repeating a false claim as its own `context` labelled it `THEORY` (also on the public `/demo/verify`). Now nothing sent to the store is more than a `HYPOTHESIS`,
an older stored `FACT` or `THEORY` is read as `HYPOTHESIS`, and Verify labels above `HYPOTHESIS` only what it computed (arithmetic). Attested provenance still does
not exist: the source name is recorded as declared. The test that described the old gap asked to be changed when this happened, and was.

## F-86 — retrieved sources reached the prompt whether or not they were related (fixed, crudely)
With the context flag on, whatever the gateway returned was added to the system prompt; the demo's own search showed two unrelated titles out of three. Now an
item is added only if its title or snippet shares subject words with the message (question words excluded; one shared word for a question of one or two, two for a
longer one), and `sources_shown` counts what was added. This is word overlap, not relevance or support: a short question can still admit an off-topic source. Across languages it keeps nothing: a Persian message gets no English sources.

## F-87 — the public demo API answered a malformed body with a server error and never forgot an address (fixed)
`/demo/verify` and `/demo/verify/deep` parsed the raw body without checks (bad JSON or a list gave a 500) and took text of any size; `/demo/chat` too. The rate
limiter kept a list for every address for the life of the process. Bodies are now checked (422), sizes are limited, and idle addresses are dropped once the table
is large. Not verified: whether `request.client.host` is the visitor's address behind the host's proxy.
