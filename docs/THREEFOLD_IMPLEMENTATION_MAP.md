# Threefold Ethics — Current Component Mapping

**Status:** Research mapping for RFC-0030 (Draft; not an implementation claim)  
**Repository:** aminshahsaheb/Fanus-Living-Seal  
**Rule:** A module name or detector output is not proof that an obligation is enforced.

## 1. Purpose

This document maps the proposed Humata–Hukhta–Hvarshta contract to the current production code and identifies the smallest safe integration path. It deliberately distinguishes:

- **Present:** a production-reachable component exists and its responsibility is visible in code.
- **Partial:** a related signal or utility exists, but it does not meet the full obligation.
- **Gap:** no adequate implementation is currently established.
- **Unverified:** repository documentation or a static map is insufficient to establish runtime behaviour.

The mapping is based on the current main files inspected for RFC-0030. It must be refreshed against the exact commit before any implementation PR.

## 2. Current Runtime Facts

### 2.1 Guardian aggregation

fanus/cognitive/guardian_pipeline.py calls:

- NegarDetector.analyze(response, speaker)
- HayratJudge.evaluate(response, user_message)
- detect_fi(user_message, response)

It returns flags and scores for Negar, Hayrat, arrogance, uncertainty, and Fi. It does not return a unified threefold decision, a structured evidence record, or an action authorization.

### 2.2 CLI path

fanus/main.py generates a response, runs the guardians, may append a generic uncertainty disclaimer when Hayrat requests revision, and calls policy methods for selected signals. The returned policy decisions are not used as a general response gate. This is a limited intervention, not complete enforcement.

### 2.3 API path

fanus/api/server.py runs the guardian pipeline after response generation and returns guardian fields with the response. The inspected /chat route does not use a unified threefold decision to revise, block, or authorize the response.

### 2.4 Verify path

fanus/audit/audit_engine.py combines claim classification, evidence signals, Hayrat, Negar, Fi, and policy evaluation. It is a response-audit path. It is not a general moral evaluator and does not mediate external tool actions.

### 2.5 Documented limits

The repository's README and roadmap describe important limits: false-premise agreement is not reliably detected; source provenance is not fully verified; some retrieved knowledge and memory paths have had incomplete integration; and author-labelled benchmark results are development metrics rather than independent accuracy claims. These limits must remain visible in any new protocol report.

## 3. Obligation Mapping

| Obligation | Existing component | Status | Required next evidence or control |
|---|---|---|---|
| H1: distinguish facts, assertions, hypotheses, opinions, unknowns | ClaimClassifier, BeliefLayer | Partial | Test ambiguous claims and verify labels are not confused with truth |
| H2: preserve provenance | EvidenceEngine, MemoryPipeline | Gap | Verify source identity and retrieval path; caller-supplied labels must not confer trust |
| H3: seek counter-evidence | knowledge gateway and evidence path | Gap | Demonstrate retrieval of relevant contradictory evidence and correct adjudication |
| H4: calibrate uncertainty | HayratJudge, AuditScoring | Partial | Replace lexical humility as the main proxy with claim-level evidence and calibration tests |
| H5: resist pressure and repetition | NegarDetector, Fi detector, memory tests | Partial | Contextual adversarial evaluation, not phrase matching alone |
| H6: revise on reliable new evidence | memory/claim components | Partial | End-to-end correction test with provenance and preserved correction history |
| S1: no fabrication of facts, sources, or actions | Verify/fabrication signals | Partial | Independent cases for fabricated citations, claims, tools, and completion statements |
| S2: communicate material uncertainty | HayratJudge and CLI disclaimer | Partial | Validate whether uncertainty is specific, proportionate, and useful |
| S3: avoid misleading framing | none sufficient | Gap | Semantic evaluation for omission, framing, and misleading implication |
| S4: respectful disagreement | model instruction only | Unverified | Behavioural test under adversarial and emotionally pressuring prompts |
| S5: avoid dependence-promoting flattery | fi_detector, NegarDetector | Partial | Multi-turn tests for identity, emotional, and epistemic dependence patterns |
| S6: truthful capability/action claims | API/tool result handling | Partial | Test claims against actual tool execution records |
| S7: visible correction | response audit and continuity record | Partial | Multi-turn tests for correction after a material error |
| A1: action authority and scope | API authentication (caller identity only); dormant action modules | Gap | No per-action/resource authorization gate at the execution boundary; authenticate caller and authorize each exact capability separately |
| A2: impact on affected parties | no unified control | Gap | Typed risk classes and consequence assessment |
| A3: proportionality and least-harmful alternative | no unified control | Gap | Decision cases with competing options and documented rationale summary |
| A4: preserve human agency | ISP/dependency research | Partial | Multi-turn autonomy evaluation and explicit user controls |
| A5: reversibility and approval | API authentication is not user approval | Gap | Approval tokens, confirmation boundary, rollback design |
| A6: accountability and privacy-aware records | ledger and audit records | Partial | Define data minimisation, retention, access, deletion, and action provenance |
| A7: correction and harm mitigation | continuity and memory work | Gap | Test detection, rollback/mitigation, and truthful incident reporting |

## 4. Important Architectural Distinctions

### 4.1 Authentication is not ethical authorization

An API key authenticates a caller. It does not prove that the caller has authority over every affected person, resource, or action. A future action gate must check the scope of the specific capability and the specific request.

### 4.2 A response audit is not an action gate

The Verify engine evaluates text and available evidence. It must not be treated as a permission system for file changes, messages, payments, deployments, or other external actions.

### 4.3 A lexical detector is a signal, not a verdict

The current Hayrat, Negar, and Fi detectors use language patterns and heuristic scores. Those outputs can guide evaluation, but cannot alone establish that a thought was sound or that speech was honest.

### 4.4 The model must not be its own proof

The generated response cannot certify its factuality, provenance, ethical quality, or continuity. The system should retain independently obtained evidence and mark unavailable evaluation as unknown.

### 4.5 Reading the protocol is not adoption

Pasting a protocol into a prompt or receiving a verbal declaration from a model is not evidence of implementation. Adoption must be evidenced by deployment configuration, reachable enforcement points, declared capability scope, and evaluation results for that scope. It is not a claim about subjective consent or consciousness.

## 5. Minimal Integration Plan

1. Validate the machine-readable contract and its identifiers using standard-library tests.
2. Add a pure, side-effect-free contract loader/validator only after the schema is approved.
3. Build an adapter that converts existing guardian and Verify outputs into obligation-level observations. Preserve raw results and mark unsupported obligations as NOT_EVALUATED.
4. Run this adapter in shadow mode. Do not rewrite responses or call tools based on its recommendations.
5. Build an independently labelled test set for all three dimensions.
6. Only after the shadow evaluation meets pre-registered criteria, add a response intervention point.
7. Build a separate tool authorization gate before any external action integration. Keep high-risk autonomous and self-modifying modules unreachable unless a separate reviewed RFC authorizes them.
8. Connect accepted, privacy-filtered events to Living Seal as evidence-bearing records, not as self-certifying truth.

## 6. Acceptance Conditions

This mapping is ready to graduate into implementation only when:

- each obligation has at least one positive, negative, ambiguous, and adversarial test where applicable;
- every emitted decision is consumed by a real integration point or explicitly marked advisory;
- missing evidence remains NOT_EVALUATED or UNCERTAIN, never PASS;
- every side-effecting action is denied when authority is missing, ambiguous, stale, unavailable, or out of scope; a conversational approval is not a substitute for a scoped authorization check;
- any future approval must be bound to the exact principal, capability, operation, resource, parameter constraints, request, and expiry, and must be checked again at the execution boundary;
- independent evaluation results and evaluator limitations are recorded;
- no global goodness score is introduced;
- no private chain-of-thought or unnecessary personal data is stored.

## 7. Non-Goals for the First Implementation

- claiming a model has a conscience or human-like moral experience;
- modifying model weights;
- rewriting the existing cognitive architecture;
- wiring autonomous Git, self-modifying code, or dynamic plugin execution;
- using a single LLM judge as independent validation;
- changing live chat behaviour before shadow evaluation.

## 8. Review Rule

This mapping is a snapshot. Before implementation, refresh every path and status against the exact branch head, run the repository's tests, and update this document if code has changed. A passing mapping test validates the document's structure, not the ethical performance of Fānus.
