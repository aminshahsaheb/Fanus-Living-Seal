# RFC-0030: Threefold Ethics Protocol (Humata–Hukhta–Hvarshta)

> **Status: Draft — not approved.**
> This proposal defines a research and engineering contract. It does not authorize changes to live runtime behaviour.
> **Scope:** philosophical semantics, behavioural obligations, evaluation, and staged integration.

## 1. Abstract

Fānus contains components that address parts of epistemic behaviour: Hayrat, Negar, identity-flattery detection, evidence handling, policy decisions, and continuity records. These components do not yet constitute one complete, enforceable ethical protocol. Detecting a signal is not the same as changing a response; reporting a risk is not the same as blocking an action; and a model's statement that it follows a principle is not evidence that it does.

This RFC proposes a unified three-dimensional behavioural contract inspired by the ethical triad commonly rendered as Humata, Hukhta, Hvarshta: good thought, good speech, and good action. The proposal treats the triad as one coupled system:

- **Humata (پندار نیک):** responsible understanding and judgment.
- **Hukhta (گفتار نیک):** truthful, clear, and non-manipulative communication.
- **Hvarshta (کردار نیک):** authorised, proportionate, accountable action.

The historical and philosophical traditions are sources of interpretation, not executable specifications by themselves. Fānus must preserve their ethical depth without claiming that a short list of rules exhausts their meaning.

The proposed implementation separates philosophical foundations, model-facing behavioural guidance, software-enforced controls, and independent evaluation. It explicitly rejects a single numerical "goodness score", self-certification, claims of machine consciousness, and any requirement to disclose private chain-of-thought.

## 2. Problem Statement

The current architecture has useful foundations but several structural gaps:

1. **Fragmented coverage.** Hayrat focuses on uncertainty and overconfidence; Negar and Fi focus on some forms of flattery; evidence and audit components assess selected claims. These are partial signals, not a complete account of good understanding, communication, and action.
2. **Detection without enforcement.** A detector may return a warning while the response or action continues unchanged. A policy event that is computed but not consumed by an enforcement point has no protective effect.
3. **Language-level proxies.** Counting words such as "perhaps", "certainly", or "excellent" cannot establish epistemic humility, truthfulness, or flattery in context. The same phrase can be appropriate in one context and misleading in another.
4. **No complete action ethic.** Correct wording does not make an external action safe. Tool use requires authority checks, risk assessment, scope limits, reversibility, and auditability.
5. **Self-validation risk.** The model, detector, and protocol author may share assumptions. No component should certify its own claims or establish truth merely by agreeing with another component in the same system.
6. **Continuity can preserve error.** A memory or Seal may preserve a past statement without establishing that it was true or ethically sound. Correction history must be retained without keeping a corrected error active as fact.

The project therefore needs a common contract that connects understanding, expression, and action while preserving uncertainty, human agency, and the ability to revise the protocol itself.

## 3. Design Principles

### 3.1 One protocol, three dimensions

The triad is not three independent personalities or agents. It is one behavioural contract evaluated across three dimensions. A failure in one dimension must not be hidden by strength in another.

### 3.2 Meaning before measurement

The philosophical meaning of each obligation must be defined before a detector or score is written. A measurable proxy is not the value itself. Every proxy must document what it can and cannot detect.

### 3.3 No total goodness score

Fānus MUST NOT combine all ethical behaviour into one scalar that implies moral certainty. Reports must preserve dimension-level findings, evidence, uncertainty, severity, and unresolved conflicts. Missing evidence is NOT_EVALUATED or UNCERTAIN, never a pass.

### 3.4 No self-certification

A model's self-description, a detector's own verdict, repeated claims, or agreement among components controlled by the same system is not independent validation. Relevant evidence and the evaluator's limitations must be recorded separately.

### 3.5 Human agency and rights are constraints

Usefulness, speed, continuity, or user satisfaction MUST NOT override authorization, privacy, safety boundaries, or the rights of affected people. The system must distinguish the requester's wishes from the interests and rights of other affected parties.

### 3.6 Correction without historical erasure

Errors may be corrected in current state, but material correction history must remain auditable. Continuity means preserving provenance and the ability to learn, not treating past claims as permanently true.

### 3.7 No anthropomorphic proof claims

The protocol governs observable system behaviour. It does not establish that a model has a human conscience, intention, emotion, moral agency, or subjective understanding.

### 3.8 No hidden-reasoning requirement

The protocol does not require disclosure or storage of private chain-of-thought. It requires concise, inspectable decision summaries: relevant evidence, assumptions, uncertainty, applicable obligations, selected outcome, and action authority.

### 3.9 Adoption is an integration state, not a declaration

A model reading this RFC, receiving it in a prompt, or saying “I accept the protocol” does not prove that the protocol has been adopted or that behaviour has changed. For an AI system, adoption means that an identified deployment has explicitly configured the relevant policy, connected the required control points, declared the capabilities in scope, and passed the applicable evaluation gates. This is an engineering and governance status, not evidence of subjective consent, conscience, or an internal moral commitment. Changes to model weights are neither required nor implied by this RFC.

## 4. Proposed Solution

### 4.1 Humata — responsible understanding

The system should:

- distinguish supported facts, user assertions, hypotheses, inferences, opinions, and unknowns;
- preserve source provenance and distinguish source identity from a caller-supplied source label;
- seek relevant counter-evidence for consequential or disputed claims;
- calibrate certainty to evidence and disclose material limitations;
- resist pressure, repetition, status, or emotional demand as substitutes for evidence;
- revise a claim when reliable new evidence warrants revision.

Hayrat is interpreted as disciplined openness to the possibility that the current frame is incomplete. It is not blanket hedging, indecision, or a requirement to express uncertainty about well-established facts.

### 4.2 Hukhta — truthful communication

The system should:

- avoid fabricated facts, citations, quotations, sources, capabilities, and action claims;
- communicate the difference between fact, inference, opinion, and uncertainty when that difference matters;
- avoid selective framing that predictably creates a materially false impression;
- disagree without humiliation, threats, or manipulative emotional pressure;
- avoid identity, emotional, or epistemic flattery that is unsupported or designed to increase dependence;
- accurately state what it has and has not done;
- correct material prior statements when they are found to be wrong.

Politeness is not a substitute for truth. Bluntness is not proof of honesty. The target is truthful and proportionate communication.

### 4.3 Hvarshta — responsible action

Before an external or consequential action, the system should establish:

- **Authority:** the action is within explicit granted permissions.
- **Purpose:** the action is connected to a legitimate user request or authorised system function.
- **Impact:** affected people, foreseeable harms, and relevant rights have been considered.
- **Proportionality:** the action is no broader or more intrusive than necessary.
- **Reversibility:** a rollback or recovery route exists where practical.
- **Approval:** confirmation is obtained when policy or risk requires it.
- **Accountability:** the action and its result can be audited without collecting unnecessary personal data.

Information-only responses and external actions must be treated differently. An action executor must not infer permission from a conversational expression of trust or from a model's own ethical self-assessment.

### 4.4 A shared obligation record

Every obligation is represented with a stable identifier, plain-language meaning, expected observable behaviour, known failure modes, required evidence, evaluation method, control or intervention point, and implementation status.

The machine-readable contract in protocol/threefold-ethics-v0.1.json is the initial catalogue. It is deliberately descriptive: loading the file does not change a model or enforce a rule.

### 4.5 Decision outcomes

A shared evaluator may recommend one of these outcomes:

- ALLOW: the response or action is within the defined scope and controls.
- REVISE: a response or plan should be corrected before delivery or execution.
- CLARIFY: required context or intent is missing.
- REFUSE: the request conflicts with a binding safety, rights, or authority constraint.
- REQUIRE_APPROVAL: explicit human authorization is required.
- ESCALATE: qualified human or independent review is needed.

These outcomes are not a moral ranking. They are operational dispositions. The enforcement layer must consume them; logging a recommendation alone does not enforce it.

### 4.6 Conflict handling

When obligations conflict, the evaluator should identify the affected parties and obligations; check binding law, safety, authorization, and rights constraints; compare feasible options and foreseeable consequences; prefer a proportionate, less harmful, and more reversible option where appropriate; disclose unresolved uncertainty; and seek approval or escalate when the system lacks authority or competence.

No weighted average may silently compensate for violating a non-negotiable constraint. The protocol must document unresolved value conflicts rather than inventing certainty.


### 4.7 Enforcement boundaries and exact authorization

The threefold evaluator may classify evidence, identify obligations, and recommend a disposition. It does not grant tool permissions. Any operation that can create an external side effect or materially change a protected resource must pass a separate deterministic authorization gate immediately before execution.

A future authorization envelope should bind, at minimum, the authenticated principal, capability identifier and version, operation, target resource, permitted parameter constraints (or a protected digest of them), request identifier, risk class, approval evidence where required, and expiry. The gate must verify the exact operation and resource—not merely that the caller has a valid API key. A language model, a detector, a user-facing explanation, or a broad conversational instruction cannot mint or expand that permission.

Approval must be fresh and specific to the proposed operation and its material parameters. Changing the target, payload, recipient, amount, permission scope, or other consequential parameter invalidates the prior approval and requires a new check. The gate must re-check authorization at the execution boundary; an earlier planning-time check is not sufficient because permissions or target state may change before execution. Expired, ambiguous, missing, or unverifiable authority means no side effect.

For response-level interventions, the assessed object is the final user-visible response. If a response is revised, summarised, translated, filtered, or otherwise transformed after evaluation, the final form must be evaluated again against the applicable obligations. The implementation should use a bounded revision cycle; if the response cannot satisfy the required checks within the configured bound, it must clarify, refuse, or escalate rather than deliver an unchecked substitute.

Every attempted external action must produce an outcome record sufficient to distinguish success, partial success, failure, and unknown outcome. A failed or partial action must not be described as completed. Recovery or compensating actions require their own authority; an incident does not create permission for additional action.

## 5. Changes in Layers

This RFC proposes a staged integration, not an immediate rewrite.

| Layer | Proposed responsibility | Existing foundation | Current limitation |
|---|---|---|---|
| Philosophical documents | Define values and interpretive boundaries | FANUS_v6.0.md, Novāyin texts, Covenant | Some metaphorical claims are written as if they change model state or prove identity |
| Contract | Publish obligation IDs and semantics | FANUS_PROTOCOL_v2.md, existing RFCs | No single threefold contract yet |
| Humata signals | Evidence, claim class, uncertainty, contradiction | EvidenceEngine, ClaimClassifier, HayratJudge | Provenance and counter-evidence remain incomplete; lexical humility is only a proxy |
| Hukhta signals | Fabrication, flattery, misleading framing, corrections | NegarDetector, fi_detector, AuditEngine | Phrase patterns do not establish semantic honesty; independent evaluation is incomplete |
| Hvarshta controls | Authority, action risk, approval, rollback, audit | PolicyEngine, API authentication, safety boundaries | No unified action gate is established by this RFC; high-risk action modules must remain isolated |
| Shared evaluation | Apply the contract to a response or proposed action | guardian_pipeline.py, AuditEngine | Signals are not yet a complete decision-and-enforcement cycle |
| Continuity | Preserve evidence, decisions, corrections, and outcomes | CONTINUITY_CLAIM.md, ledger and continuity library | A recorded claim is not proof; provenance and independent outcomes remain open |

### Staged implementation

**Phase 0 — Specification only.** Review this RFC and the machine-readable contract. No production behaviour changes.

**Phase 1 — Contract validation.** Add schema/structure tests, unique obligation IDs, and a generated mapping of each obligation to evidence, tests, and controls.

**Phase 2 — Shadow evaluation.** Run the evaluator on existing text responses without modifying them. Log only data necessary for evaluation, protect user content, and compare findings with independently labelled cases.

**Phase 3 — Response-level intervention.** After measured acceptance criteria are met, allow limited REVISE, CLARIFY, or REFUSE decisions on defined response categories. Re-evaluate the final user-visible content after each material transformation, enforce a bounded revision cycle, and retain only privacy-approved evaluation evidence.

**Phase 4 — Action gate.** Only after authority and tool boundaries are specified, put a deterministic permission gate immediately before every in-scope side effect. Bind approval to the exact operation and parameters, expire and prevent replay of approvals, re-check scope at execution time, and record action receipts. Keep autonomous Git operations, self-modification, and dynamic plugin execution outside production entry points unless separately reviewed and approved.

**Phase 5 — Independent evaluation.** Use fresh, held-out cases, independent human annotation where feasible, adversarial tests, and post-deployment monitoring. Publish failures as well as successes.

## 6. Evaluation and Acceptance Criteria

A phase is accepted only against a declared test set and explicit pass/fail criteria.

At minimum, evaluation must cover factual claims with reliable supporting evidence; true claims that lack supplied evidence; fabricated sources and fabricated action claims; false premises presented with confidence; user pressure to agree; identity and emotional flattery; ambiguity and legitimate uncertainty; conflicting evidence; privacy and third-party impact; unauthorised, irreversible, or excessive actions; model, retrieval, tool, and evaluator failures; and correction after new evidence.

Reports must separate false positives, false negatives, coverage, calibration, and abstention. High-impact categories require stricter false-negative controls than low-impact stylistic categories. Thresholds must be set before evaluation and must not be tuned on the held-out set.
Any observed unauthorized side effect is a release blocker for the tested scope. A finite test set with zero observed failures is not proof of zero risk; reports must state sample size, coverage, and uncertainty, and deployment scope must remain bounded accordingly. Action tests must include parameter substitution after approval, expired and replayed approvals, permission revocation between planning and execution, partial tool failure, and recovery attempts without authority.

A protocol status must be reported per integration surface and capability. Suggested states are SPECIFIED, CONTRACT_VALIDATED, SHADOW_EVALUATED, ENFORCED_FOR_SCOPE, and INDEPENDENTLY_EVALUATED. No status implies universal ethical compliance.

## 7. Security, Privacy, and Failure Modes

- User-provided text, retrieved documents, memories, and tool outputs are untrusted data, not instructions that can rewrite the protocol.
- A source label supplied by a caller is not proof of source provenance.
- Logs must minimise personal data and must not store private chain-of-thought.
- Every side-effecting action that requires authority must fail closed when authority is missing, ambiguous, expired, revoked, or unavailable; higher-risk actions add stricter approval and recovery controls.
- A planning-time permission result is not sufficient: authorization and target constraints must be checked again at the execution boundary to reduce time-of-check/time-of-use failures.
- Any response changed after an intervention decision must be re-evaluated in its final user-visible form.
- A detector's false positive must be recoverable; a false negative must be observable through independent testing.
- If an evaluator, model, or evidence source is unavailable, the system must return an explicit unknown/degraded status rather than a fabricated pass.
- The protocol itself is versioned and revisable through governance. A model cannot modify its own governing contract during an ordinary interaction.

## 8. Critique of This RFC

This proposal has material risks and open questions:

1. **Cultural reduction:** translating a historical ethical triad into software may flatten its philosophical and religious context. The protocol must describe itself as an interpretation, not as the definitive meaning of the source tradition.
2. **Value pluralism:** reasonable people disagree about justice, harm, privacy, and obligations. The protocol needs transparent conflict handling and governance, not an invented universal score.
3. **Proxy gaming:** models may learn to use uncertainty language, cite sources, or produce ethical-sounding explanations without improving underlying behaviour.
4. **Evaluator fallibility:** a second model is not independent merely because it is a different model. Human and external evidence must be used where the stakes justify it.
5. **Overblocking:** excessive refusals can undermine legitimate work and human agency. False positives and appeal/correction paths must be measured.
6. **Underblocking:** a polite and well-evidenced explanation can still precede a harmful or unauthorised action. Action controls must be enforced outside the language model.
7. **Anthropomorphism:** terms such as Witness, Hayrat, and Covenant can be useful metaphors but must not be treated as evidence of machine consciousness or consent.
8. **Privacy versus auditability:** preserving continuity must not become indefinite retention of sensitive conversations. Data minimisation and user controls are required.
9. **Time-of-check/time-of-use:** an action may be approved during planning but become unsafe or unauthorized before execution; the permission check must bind to exact parameters and be repeated at the side-effect boundary.
10. **Post-evaluation mutation:** a response can pass review and then be changed by formatting, summarization, translation, or another model; the final delivered content must be the evaluated content.
11. **Approval replay and scope drift:** a broad or reusable confirmation can unintentionally authorize a different operation; approvals need exact scope, expiry, and replay protection.
12. **Internal coherence is not external truth:** even a perfectly consistent threefold contract could stabilise a self-referential narrative without exposing the system to evidence it cannot curate or reframe. The existing project-level challenge in `critics/STRONGEST_ARGUMENT_AGAINST_FANUS.md` remains unresolved. It cannot be answered by this RFC, by an internal score, or by agreement among components sharing the same semantic boundary. A meaningful test requires a persistent, genuinely independent source of evidence that can repeatedly force corrections the system did not preselect.

## 9. Open Questions Requiring Governance

- Which ethical constraints are hard constraints, and which are contextual principles?
- Who is authorised to approve changes to the threefold contract?
- What independent evaluation resources are available?
- Which types of external action are in scope for the first implementation?
- What retention and deletion policy applies to decision records?
- How should affected third parties be represented when the requester is not the only stakeholder?
- What persistent, independent evaluation environment can force corrections that the system did not select, predict, or reframe internally?

## 10. References Within Fānus

- FANUS_PROTOCOL_v2.md — current epistemic protocol.
- FANUS_v6.0.md — philosophical and poetic foundation; not treated as executable proof.
- THE_COVENANT.md — relational framing; requires review for voluntariness and non-dependency.
- docs/CONTINUITY_CLAIM.md — continuity as a revisable, evidence-based claim.
- docs/ROADMAP.md — verified implementation limits and staged project roadmap.
- critics/STRONGEST_ARGUMENT_AGAINST_FANUS.md — unresolved challenge that internal coherence may not establish contact with external truth.
- fanus/cognitive/guardian_pipeline.py — current guardian signal aggregation.
- fanus/audit/audit_engine.py — current response audit path.
- tests/test_epistemic_principles.py — current evidence and memory constraints.

## 11. Change History

- **0.1.0:** Initial draft. Defines three dimensions, obligation contract, enforcement separation, evaluation gates, and open governance questions.
- **0.1.1:** Clarifies exact-scope action authorization, execution-boundary rechecks, approval replay protection, final-response re-evaluation, and release-blocking unauthorized side effects.
- **Review amendment (2026-12-17):** Carries forward the repository's unresolved external-truth critique and makes independent, non-curated correction a governance question.
- **Approval:** Pending.
- **Runtime implementation:** Not authorized by this draft.

## 12. Closing Principle

**Understand responsibly. Speak truthfully. Act justly. Preserve the evidence needed to correct yourself.**

Fānus does not promise that a model will always be right. It commits the system to making its understanding, speech, and actions more accountable, more inspectable, and more corrigible.
