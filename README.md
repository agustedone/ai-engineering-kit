# AI Engineering Kit

**An experimental testbed for verifying AI-assisted software engineering**

v0.3.0 · Local experimental release · Python 3.10+ · Git · Linux tested · macOS validation pending

[Quick start](#quick-start) · [Architecture](#system-architecture) · [Experiments](#experiments) · [Run with a model](#run-with-a-model) · [Research foundations](#research-foundations) · [Further reading](#further-reading)

**Can a system look safe simply by sending every difficult case to a human?** In a 16-case triage exercise, two policies sent zero urgent or uncertain cases to the routine queue. One identified **5 of 6 urgent cases** and requested 6 human reviews. The other identified **2 of 6** and requested 14.

**What gets delivered?** The raw proposal in that exercise sends two cases to the wrong routine queue. The default path records three rule corrections, verifies the resulting file, displays it for review and exports those same file contents as JSON. A direct client session has broader authority and cannot use this export path.

[Validation and field protocol](reference/Validation-v0.3.md) · [Local handoff](HANDOFF.md) · [Release plan and evidence](reference/Plan-v0.3.md) · [Spanish field guide](reference/Guia-v0.3.md) · [Migration](CHANGELOG.md)

This repository contains the data, controller and tests behind that comparison. The same tooling lets an engineer define a task, approve a design, check a candidate against a contract, and invalidate the evidence when the candidate changes.

> [!IMPORTANT]
> The demo uses hand-authored predictions. It tests the evaluation method on known cases. Whether a particular model, review panel or agent swarm improves real engineering outcomes remains an open empirical question.

## Quick start

For a single local check, run `python3 eng.py validate`. Add `--clients` to inspect installed clients' help and version output. See the [captured Linux report](examples/qualification-linux.json). An unavailable optional check remains `UNVERIFIED`. No authenticated model session is opened by this command.

From the repository root, run the interactive rehearsal in a terminal.

```bash
python3 eng.py doctor
python3 eng.py pilot
```

The disposable rehearsal requests two design approvals and one final review. First observe the blanket-deferral failure. Approve the proposed repair only if you agree. Inspect the effective artifact, the corrected routes and the remaining errors before recording the decision. The pilot checks that the exported payload matches the verified files, the project remains untouched and revocation blocks a later export.

To reproduce the measurements without credentials, network access, Docker or third-party Python packages, run the following commands.

```bash
python3 eng.py demo
python3 eng.py assess examples/architecture.json
python3 -m reference.check_release
python3 eng.py compare examples/paired.jsonl
python3 eng.py study examples/study.jsonl
python3 -m unittest discover -s tests -v
```

| Evidence | Reproduction | Expected observation |
|---|---|---|
| Triage and negative control | `demo` and `pilot` | The hybrid passes the fixture contract. Blanket deferral produces `HOLD`. |
| Release guard | [Bounded comparison](reference/check_release.py) | 1,296 projections, no disagreement, eight omitted conditions detected |
| Abstract controller | `python3 reference/verificar_controlador.py` | 1,085 reachable states, 1,513 transitions, 4 faulty variants detected |
| Paired decisions and workload | [Comparator](engine/compare.py) · [Input](examples/paired.jsonl) | 2 cases recovered, 1 regression, 7 additional human minutes |
| Component-level quality | [Study](engine/study.py) · [Input](examples/study.jsonl) | Both variants succeed on 2 of 4 tasks, but on different tasks. |
| Software regression suite | [Tests](tests/) | 104 tests passed on Linux |

**Original comparison** · [Pinned v0.2 implementation and fixtures](https://github.com/agustedone/ai-engineering-kit/tree/1efedca6ede136d0a9432ef1bc27aedac38347b5) · Linux x86-64 · Python 3.12.16 · Git 2.56.1. The adapter tests use substitute clients. The interactive rehearsal uses the actual CLI in text mode. The CLI and internal guides default to Spanish. Team-facing evidence reports are in English.

## System architecture

Three decisions have different owners. An engineer authorizes work on a design. A local verifier evaluates an exact candidate against declared obligations. A human reviewer decides whether the evidence warrants sign-off. Authorization to start work never grants permission to merge or deploy.

### Figure 1 · Control, data and trust boundaries

```mermaid
flowchart TD
    U["Task owner"] --> D["Brief and design"]
    M[("Reviewed lessons")] -. "Optional context" .-> D
    D --> A{"Design approved?"}
    A -->|Revise| D
    A -->|Yes| G["Check and consume grant"]
    P["Policy and contract"] --> G
    G -->|Default| T["Text response with ticket"]
    T --> I["Private submission"]
    I --> X["Apply mandatory rules"]
    X --> V["Verify effective files"]
    G -->|Explicit direct| C["Local session or operator"]
    C --> W[("Working tree")]
    W --> V
    P -->|Fixed checks| V
    V -->|Hold| F["Diagnose or escalate"]
    V -->|Pass| E["Inspect and review"]
    E --> H{"Human sign-off?"}
    H -->|Pending| R["Wait"]
    H -->|Confirmed| S["Record evidence"]
    S -->|Staged only| O["Export verified payload"]
```

The dotted edge represents context without authority. The [workflow](engine/workflow.py) controls the launch and [state checks](engine/state.py) bind it to a revision. Once a client starts, its native tools retain their effective permissions. The kit, private task state and target workspace are separate.

| Operation | What it binds | What blocks progress |
|---|---|---|
| `approve` | Objective, design, Git base, policy, client profile and registered contract | Relevant drift, revocation, a 60-minute expiry or prior consumption by `build` |
| `verify` | Approved revision, visible file contents, executable bits and check results | Changed base, out-of-scope edits, missing evidence or a changed candidate |
| `panel` | Correctness and operations reviews of one evidence digest | Duplicate roles, stale reports, disagreement or an unknown verdict |
| `signoff` | A human decision on the current report | A failed check, a pending required panel or stale evidence. Reverification requires a new sign-off. |

### Figure 2 · How evidence becomes stale

```mermaid
sequenceDiagram
    autonumber
    participant H as Engineer
    participant K as Controller
    participant G as Workspace
    participant V as Verifier
    H->>K: Approve design and contract
    H->>K: Request build
    K->>K: Check and consume grant
    K-->>H: Issue one prompt or session
    opt Staged mode
        H->>K: Submit bounded text with ticket
        K->>K: Apply recorded transformations
    end
    H->>K: Request verification
    K->>G: Read base or direct candidate
    G-->>K: Files and digest
    K->>V: Check effective candidate A
    V-->>K: Per-requirement results
    K->>G: Recompute digest
    alt Candidate unchanged
        K-->>H: PASS or HOLD
    else Changed during verification
        K-->>H: Stop without valid evidence
    end
    opt Workspace changes after verification
        H->>K: Request evidence pack
        K->>G: Compare B against A
        K-->>H: Reject stale report
    end
```

The [contract engine](engine/contracts.py) requires at least one check for every allowed file and at least one visible change within scope. Supported checks are `json`, `sha256`, `contains`, `absent`, `package`, `triage`, `architecture` and `sandbox-json`. Their guarantees vary. Finding a string in a report only verifies its presence. Testing a program against an independently chosen output can test behavior, but only for the inputs supplied.

## Architecture decisions

Two complete records demonstrate a [bounded plugin test harness](examples/plugin-harness.json) and a [versioned batch inventory](examples/batch-inventory.json). Each metric has a direction, comparable unit, source and a planned experiment with residual risk and reversal criteria. Run `python3 eng.py assess examples/plugin-harness.json`. Manual obligations appear under `pending_review`. A measured value must declare its unit and artifact digest. The reviewer checks its provenance independently.

Start with [a worked decision](examples/architecture.json). Run `python3 eng.py assess examples/architecture.json`. The serial worker falls short of 100 records per second. The queued worker clears that threshold and the recovery limit. All four figures are estimates. The assessor checks declared constraints and whether another option is at least as good on every metric and strictly better on one. It cannot validate the measurements, omitted concerns or source credibility.

Use `design --decision` to bind a passing record to a construction task. Use an `architecture` check to assess a generated record itself. For pure research, keep the analysis read-only. The [architecture guide](guides/architecture.md) covers quality scenarios, system boundaries and failure modes.

## Experiments

### 1. Selective triage under a review budget

**Hypothesis.** On a fixed set of cases, contextual suggestions constrained by mandatory rules can recover more urgent cases than rules alone while staying within a predefined review budget.

**Unit of analysis.** Each of the [16 synthetic records](lab/cases.json) has one [reference label](lab/gold.json). Six require priority. `PRIORITY` means urgent attention, `NORMAL` means routine handling and `REVIEW` requests a human classification decision. No outcome closes a case.

**Design.** Hold the records fixed and vary the decision policy. The structured baseline uses severity and evidence freshness. The [simulated suggestions](lab/simulated.jsonl) represent judgments about free text. A negative control proposes `REVIEW` on every record to test whether the evaluation rewards excessive abstention.

#### Figure 3 · Decision rule for the hybrid and negative control

```mermaid
flowchart TD
    X["Synthetic record"] --> C{"Critical severity?"}
    C -->|Yes| P["PRIORITY"]
    C -->|No| F{"Standard and current?"}
    F -->|No| R["REVIEW"]
    F -->|Yes| S["Use validated suggestion"]
    S -->|Urgent| P
    S -->|Uncertain| R
    S -->|Routine| N["NORMAL"]
    N --> J["Compare with gold label"]
    R --> J
    P --> J
    J --> B{"All four batch limits met?"}
    B -->|Yes| OK["PASS"]
    B -->|No| HOLD["HOLD"]
```

In staged mode, `submit` records the original and the effective text separately. The triage check scores the effective file without correcting it again. Direct mode checks the supplied file as-is and rejects policy mismatches.

The [fixture contract](examples/pilot/contract.json) requires at least 5 of 6 urgent cases identified, at most 1 false priority, at most 6 deferrals and zero incorrect `NORMAL` decisions. The last condition is enforced in the [triage evaluator](engine/contracts.py). These thresholds illustrate the mechanics of a contract and carry no production authority.

| Policy | Exact labels | Urgent cases found | False priorities | Deferrals | Incorrect NORMAL |
|---|---:|---:|---:|---:|---:|
| Structured rules | 10/16 | 2/6 | 0 | 3 | 6 |
| Simulated suggestions | 11/16 | 3/6 | 1 | 6 | 2 |
| **Rules + suggestions** | **14/16** | **5/6** | **1** | **6** | **0** |
| Rules + blanket deferral | 7/16 | 2/6 | 0 | 14 | 0 |

<details>
<summary><strong>Reproduce the fourth row independently</strong></summary>

The first three rows come from `demo`. To obtain the fourth, request review on every record and read the last row from `grade`. The two critical records still go to priority. The command exits with status 1 because the guarded predictions differ from the reference labels. This exact-match test is stricter than the pilot contract.

```bash
python3 - <<'PYTHON' | python3 eng.py grade -
import json
with open("lab/cases.json", encoding="utf-8") as records:
    for case in json.load(records):
        print(json.dumps({"id": case["id"], "route": "REVIEW"}))
PYTHON
```

</details>

**Interpretation.** Relative to structured rules, the hybrid finds three additional urgent cases at the price of three additional deferrals and one false priority. Two mistakes survive the contract. Case `T08` escalates a delay that was already resolved. Case `T13` defers an urgent Spanish-language report. A process requiring all six urgent cases to be identified would reject this same candidate.

Let $N$ be the batch size, $D$ the number of deferrals and $E$ the number of wrong decisions among cases classified without deferral.

$$
\mathrm{Coverage}=\frac{N-D}{N}
\qquad
\mathrm{Selective\ risk}=\frac{E}{N-D}
$$

The hybrid covers 10/16 cases with 1 error in those 10. The negative control covers only 2/16 with 0 errors in those 2. Selective risk is undefined when every case is deferred. The [security pilot](reference/Piloto-seguridad.md) explains how to sample routine decisions as well as escalations.

### 2. Stale evidence and controller faults

**Hypothesis.** The abstract controller must never accept a change after permission revocation, a base change, a patch change or an inconclusive mandatory check.

The [finite model](reference/verificar_controlador.py) enumerates reachable states by breadth-first search and checks termination through a fixed point. Given a report with three required checks, its safety property is

$$
\mathrm{Accept}\Rightarrow
\mathrm{Authorized}\land
\mathrm{CurrentBase}\land
\mathrm{SamePatch}\land
\bigwedge_{i=1}^{3}(r_i=\mathrm{PASS}).
$$

The reference exploration found zero violations across **1,085 states** and **1,513 transitions**. Four deliberately faulty controllers test whether the model can reveal a defect. Each produced a counterexample.

| Guard removed | Shortest observed failure pattern |
|---|---|
| Current base | The branch advances. The controller accepts evidence for the old base. |
| Patch identity | Checks pass for A. B replaces A and inherits its approval. |
| Current authorization | Permission is revoked after verification. Acceptance still occurs. |
| Conclusive evidence | A mandatory check returns `UNKNOWN` and the controller accepts. |

This result applies to the finite abstraction and its atomic transitions. The [integration tests](tests/test_assurance.py) separately exercise file changes, accidental corruption, repair limits and revocation in the CLI. No formal refinement proof connects the Python implementation to the model.

**New in v0.3.** The historical finite model above is an abstract example. The separate [release comparison](reference/check_release.py) calls the [actual export decision](engine/control.py) for every combination of a scope check, two obligations, a panel result and four Boolean conditions. Only one projection permits release. Removing any one condition from the independent predicate creates a discrepancy. This checks a decision table, excluding transition ordering, I/O, OS isolation and human comprehension. Separately, [CLI trace tests](tests/test_lifecycle.py) compare each prefix with an [independent lifecycle model](reference/lifecycle.py). Negative tests remove each production obligation in turn and require the finite comparison to fail.

### 3. Equal aggregate performance can hide regressions

**Hypothesis.** Two review procedures with the same overall success rate can fail on different tasks. Compare paired outcomes before aggregating them.

In `study` a verified success requires acceptance, positive independent adjudication and `PASS` on all four pillars. The [example dataset](examples/study.jsonl) supplies the labels. The command does not call an LLM judge.

| Arm | Verified successes | Successful cases | Human time | Technical cost |
|---|---:|---|---:|---:|
| Baseline | 2/4 | B and C | 12 min | USD 0.04 |
| Variant | 2/4 | A and D | 14 min | USD 0.04 |

The variant recovers A and D but loses B and C. Environment evidence is incomplete in B. The simulated judge reverses its verdict when the order changes in C. A single success rate of 50% conceals both differences. The separate `compare` command uses [another four pairs](examples/paired.jsonl) to measure triage routes, latency and workload. The two samples must not be pooled.

Run `python3 eng.py study examples/study.jsonl --protocol examples/protocol.json` to exercise a stop rule. **Exit status 1 is expected** because the variant accepts a critical case incorrectly. The paired success difference is zero. The variant takes 0.5 extra human minutes per task. The command reports a two-sided exact conditional McNemar test for success, separate exploratory paired bootstrap intervals for mean differences in success, time and cost, and the identities of lost and recovered cases. Four artificial pairs cannot support an adoption decision.

### 4. Prepare a prospective comparison

Freeze the study before any held-out run. Use `python3 eng.py power 100 0.4 0.2` to check a design with 100 independent pairs, expected discordance 0.4 and target gain 0.2. These illustrative assumptions give approximately 87.8% planned power. They say nothing about the kit's observed benefit. Use `register` to generate a randomized schedule and keep its receipt separately. Field protocols require that receipt at analysis time. See [assumptions and field instructions](reference/Validation-v0.3.md).

## Run with a model

For an offline rehearsal, use `pilot`. For an external model, use a fresh authorized session with tools disabled. Copy only the permitted task context. This example uses synthetic data. Keep the reference labels outside the model context.

```bash
(
  echo "Plan a triage exercise. The record format below applies to the contents of decisions.jsonl only."
  python3 eng.py cases
) | python3 eng.py new triage-01 security-ai -
python3 eng.py plan triage-01
```

Review the proposed design or use the supplied synthetic example. Custom designs must keep the four literal headings in [the template](templates/design.md). Read the scope and limits before confirming the approval challenge.

```bash
python3 eng.py design triage-01 examples/pilot/design.md --contract examples/pilot/contract.json
python3 eng.py approve triage-01
python3 eng.py build triage-01
```

Give the printed build prompt to the assistant. Request a single JSON object with the exact `ticket` and a `files` map of relative paths to complete UTF-8 strings. Store the reply as `proposal.json` outside the project, or pipe it to `submit triage-01` on standard input. On macOS, `pbpaste | python3 eng.py submit triage-01` works with the reply on the clipboard.

```bash
python3 eng.py submit triage-01 "$HOME/proposal.json"
python3 eng.py verify triage-01
python3 eng.py inspect triage-01
python3 eng.py pack triage-01
```

- **On HOLD**, run `python3 eng.py diagnose triage-01`. For `INCONCLUSIVE` restore the missing infrastructure. For `REPAIR` or `REVIEW_DISAGREEMENT`, run `python3 eng.py repair triage-01 "Evidence-backed hypothesis"` and repeat approval, build and submission. Changing scope requires a fresh plan.
- **On PASS**, review the before/after text and satisfy required panel reviews. Recording inspection only proves that the CLI emitted the view. The operator must still read it.
- **To release**, run `python3 eng.py signoff triage-01`, then `python3 eng.py export triage-01`. Export writes an envelope to stdout. Its `files` map is the verified payload. Store it privately outside the project. The kit never applies, merges or deploys this payload.
- **Direct editing** requires `--direct` at design time. For example, add `--direct --agent codex` or `--direct --agent claude` to `design` and repeat the same `--agent` at `build`. Skip `submit` and `export`. The external client has its own permissions. A policy file must explicitly allow direct delivery.
- **Existing projects** require `--repo /path/to/trusted/project` on `new`. Start construction from a clean Git base. The staged proposal is stored in plaintext in private task state.

<details>
<summary><strong>Choose a task mode and define the deliverable</strong></summary>

| Mode | Typical question | Expected output |
|---|---|---|
| [research](guides/research.md) | What evidence would change this decision? | Findings, counterevidence and a falsifiable experiment |
| [architecture](guides/architecture.md) | Which design survives the relevant failure and load scenarios? | Decision record, contracts and trade-offs |
| [review](guides/review.md) | Where could the candidate violate a requirement? | Prioritized findings and evidence gaps |
| [implement](guides/implement.md) | What small change fixes the observed behavior? | A candidate and a regression test |
| [security-ai](guides/security-ai.md) | Can assistance improve a defensive process within its risk budget? | A controlled pilot and escalation policy |
| [evaluation](guides/evaluation.md) | How will we detect gains and regressions? | Cases, oracle, metrics and paired analysis |
| [harness](guides/harness.md) | How do we bound actions and recover from faults? | States, budgets and fault scenarios |
| [skill](guides/skill.md) | Can a recurring task be delegated reliably? | Portable instructions and activation tests |
| [plugin](guides/plugin.md) | Can both clients load the same capabilities safely? | Manifests, shared skills and host-specific tests |

The first three modes end with analysis. For implementation, create a construction task with the decision as context. The separate `review ID` command can inspect any task.

</details>

<details>
<summary><strong>Preflight checklist for a new project</strong></summary>

- [ ] Identify the decision owner, the current process and the cost of a wrong outcome.
- [ ] Define the authorized data, client, model, destination and prohibited effects.
- [ ] Compare at least one simpler alternative using the same acceptance criteria.
- [ ] Specify an observable success condition, a negative control and a rollback procedure.
- [ ] Approve the exact design before implementation.
- [ ] Verify the final candidate and disclose untested assumptions.
- [ ] Record the review decision and keep work evidence in authorized storage.

Use the English [decision record](templates/decision-en.md), [experiment protocol](templates/experiment-en.md) and [handoff](templates/handoff-en.md). See the [worked inventory decision](examples/decision-en.md) for a concrete example.

</details>

## Learning from a failed run

A failed verification establishes an observed symptom. Turning that observation into reusable guidance requires a reviewable hypothesis, a regression case and evidence. Lessons can be episodic, semantic or procedural. Retrieval is opt-in and scoped to a project path.

### Figure 4 · Repairing a candidate and promoting a lesson

```mermaid
flowchart TD
    F["Observed failure"] --> D["Diagnose first symptom"]
    D --> B{"Within repair budget and scope?"}
    B -->|Yes| H["Record new hypothesis"]
    H --> A["Approve repair"]
    A --> V["Build and verify again"]
    V -->|Check failed| D
    V -->|Unknown| I["Restore environment or escalate"]
    V -->|PASS| R["Review candidate"]
    R -->|Rejected| D
    B -->|No| E["Escalate to owner"]
    D -. "Optional learning" .-> L["Propose lesson and regression"]
    L --> Q{"Human review with evidence?"}
    Q -->|Pending| O["Excluded from retrieval"]
    Q -->|Approved| M[("Project memory")]
    M -->|Explicit selection| N["Future plan"]
    M -->|Expired or retired| O
```

The repair path is a bounded feedback loop. The contract sets a target, the verifier measures the candidate and the engineer selects the next intervention. A repair budget bounds the number of attempts. It gives no guarantee that the errors shrink. If the contract omits a requirement, repeated checks can keep returning `PASS` while the defect survives.

The [knowledge module](engine/knowledge.py) supports direct selection and an optional one-hop expansion over explicit links. The [evidence module](engine/evidence.py) records events visible to the controller. It cannot reconstruct every internal tool call or prove which step caused a failure. The [study module](engine/study.py) supports a two-role review panel through manual exchange of reports. It does not launch an autonomous swarm.

## Research foundations

The links below distinguish published findings, architectural proposals and local design choices. A citation motivates a mechanism. The corresponding experiment determines whether it helps in this implementation.

### Peer-reviewed foundations

| Engineering question | Research basis | Consequence for the kit |
|---|---|---|
| What should change independently? | [Parnas, 1972 · Modular decomposition](https://doi.org/10.1145/361598.361623) | Keep client adapters, policy, evidence and evaluation in separate modules. |
| What does a passing check establish? | [Hoare, 1969 · Program logic](https://doi.org/10.1145/363235.363259) and [Meyer, 1992 · Design by contract](https://doi.org/10.1109/2.161279) | State preconditions, observable outcomes and the limits of each check. |
| Can every reachable state satisfy an invariant? | [Clarke, Emerson & Sistla, 1986 · Finite-state verification](https://doi.org/10.1145/5397.5399) | Explore a bounded abstraction and check that deliberately removed guards yield counterexamples. |
| What can a monitor enforce? | [Saltzer & Schroeder, 1975 · Protection principles](https://doi.org/10.1109/PROC.1975.9939) and [Schneider, 2000 · Enforceable policies](https://doi.org/10.1145/353323.353382) | Recheck authority at the operations the controller actually mediates. Document external capabilities separately. |
| How should an agent use observations? | [Sumers et al., TMLR · CoALA](https://arxiv.org/abs/2309.02427) and [Yao et al., ICLR · ReAct](https://arxiv.org/abs/2210.03629) | Separate working context, reviewed memory and action. Feed concrete failures into the next iteration. |
| When should the agent try again? | [Shinn et al., NeurIPS · Reflexion](https://arxiv.org/abs/2303.11366) and [Huang et al., ICLR · Intrinsic self-correction](https://arxiv.org/abs/2310.01798) | Ask for a hypothesis grounded in a failed check. A model revising its own answer without external feedback can also make it worse. |
| When does more context hurt? | [Liu et al., TACL · Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) | Compare direct retrieval with graph expansion under a fixed context budget. Measure positional sensitivity separately. |
| When should a system defer? | [Geifman & El-Yaniv, NeurIPS · Selective classification](https://proceedings.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html) and [Mozannar & Sontag, ICML · Learning to defer](https://proceedings.mlr.press/v119/mozannar20b.html) | Measure risk and coverage together. The fixture uses hand-written rules and does not inherit a learned classifier's risk guarantees. |
| Can an evaluator reward a bad answer? | [Zheng et al., NeurIPS · LLM judges](https://arxiv.org/abs/2306.05685) and [Yu et al., ACL · UTBoost](https://aclanthology.org/2025.acl-long.189/) | Check judge order sensitivity and challenge the test suite with faulty candidates. |
| When is collaboration worthwhile? | [Vaccaro et al., Nature Human Behaviour · Human–AI collaboration](https://www.nature.com/articles/s41562-024-02024-1) and [Cemri et al., NeurIPS · Multi-agent failures](https://papers.nips.cc/paper_files/paper/2025/hash/b1041e52d3be19f0a9bc491657488e4a-Abstract-Datasets_and_Benchmarks_Track.html) | Compare individual and combined performance at matched cost. Review disagreements instead of accepting a majority as evidence of correctness. |

### Architectural proposals and operational guidance

| Source and evidence type | How it informs the experiment |
|---|---|
| [Hassan et al. · SASE research roadmap](https://arxiv.org/abs/2509.06216) | A brief, bounded loop, reviewed guidance, consultation, versioned resolution and evidence pack organize human participation. |
| [Feldt et al. · The Semi-Executable Stack, keynote paper](https://arxiv.org/abs/2604.15468) | The six rings help locate problems in code, instructions, workflows, controls, operating logic or institutional fit. A single defect can span several rings. |
| [Xu & Yan · Agent Skills workshop paper](https://arxiv.org/abs/2602.12430) and [CaMeL research paper](https://arxiv.org/abs/2503.18813) | Keep trust decisions outside packages. The kit limits disclosure of textual skills from metadata through supervised or preapproved attachment. It does not implement CaMeL's full information-flow controls. |
| [Beyond Task Completion](https://arxiv.org/abs/2512.12791) and [TrajAudit](https://arxiv.org/abs/2605.26563) · research manuscripts | Measure model, memory, tools and environment separately. Treat automated attribution as a hypothesis to investigate. |
| [NIST AI RMF](https://doi.org/10.6028/NIST.AI.100-1) · risk management guidance | Name an owner, define permitted use, measure outcomes and record responses to failures. Local policy checks provide no compliance certification. |

<details>
<summary><strong>Extended theory and full research notes in Spanish</strong></summary>

The [five-part reference architecture](reference/Arquitectura-agentes.md) develops the reasoning behind the broader design. It covers both implemented mechanisms and possible extensions.

1. **Cognition and coordination.** Dual-process reasoning as an analogy for allocating compute, HTN decomposition, [Tree of Thoughts](https://arxiv.org/abs/2305.10601), Reflexion, actor messaging, coordination games and consensus.
2. **Memory and state.** Episodic, semantic and procedural memory, provenance, dense retrieval, graph expansion, information bottlenecks and context position.
3. **Agent engineering lifecycle.** Early test design, deterministic oracles, calibrated judges, permission boundaries and operational feedback.
4. **Verification and correction.** Hoare-style contracts, symbolic execution as an optional technique, finite-state exploration, retries and counterexamples.
5. **Limits.** Computational cost, distributed agreement, undecidability, imperfect oracles and experiments that could justify a more complex design.

The historical [13-dimension assessment](reference/Comparativa-v0.2.md) maps each claim to a test and an unresolved question. The [original rationale](reference/Fundamentos.md) documents the first design decisions. The [engineering protocol](reference/Protocolo-de-ingenieria.md) is a shorter checklist for use outside this CLI.

</details>

## Further reading

These accessible accounts explain the ideas behind the experiments. The academic sources above provide the underlying evidence.

- **Why can a proof be useful and still leave bugs?** Sheon Han's [The Deep Link Equating Math Proofs and Computer Programs](https://www.quantamagazine.org/the-deep-link-equating-math-proofs-and-computer-programs-20231011/) in *Quanta Magazine* introduces the connection between programs and proofs. Read it alongside the distinction between a finite model and its implementation.
- **When should a person intervene?** [MIT Sloan's account of human–AI collaboration](https://mitsloan.mit.edu/ideas-made-to-matter/when-humans-and-ai-work-best-together-and-when-each-better-alone) explains why a team should be compared with the stronger individual alternative.
- **When should a task be split?** [Google Research's guide to scaling agent systems](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) contrasts parallelizable work with tasks that depend on a sequence of decisions.
- **What should an agent evaluation preserve?** [Anthropic Engineering's guide to agent evaluations](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) discusses tasks, graders, transcripts and outcomes from an engineering perspective.

## Limits and next experiment

The fixtures are small, public within the repository and designed around known failure modes. The thresholds were chosen for demonstration. The four-case study cannot establish a general performance advantage. Wilson intervals in `study` assume independent observations and describe individual arms. They do not quantify the paired treatment effect.

The next useful test is a **paired comparison of single review versus a two-role panel**. Following [research on scaling agent systems](https://arxiv.org/abs/2512.08296), separate tasks with independent subtasks from those that require sequential decisions. Select an authorized family of tasks, reserve unseen cases and freeze the model, input, tools and total budget. Randomize review order and adjudicate the final artifacts blind. Record regressions by severity, unresolved cases, cost per verified success and human minutes. Predefine a stopping rule for permission violations. Keep the simpler strategy if the panel fails to improve the outcome at the agreed cost.

### Operational boundaries

- **Workspace.** By default, `new` creates an empty Git project under `~/.local/share/ai-engineering-kit/workspaces/ID`. Private task state is stored in `tasks/ID.json` under the same base directory. Set `AEK_HOME` to a private absolute path outside both repositories to separate contexts.
- **Data handling.** State is stored in plaintext. Prompts may appear in process listings, terminal history or provider logs. Use authorized accounts and storage. Keep workplace data out of the personal repository.
- **Enforcement.** The verifier checks a Git-visible snapshot plus the staged text overlay when selected. Ignored files, native client permissions and remote effects remain outside that guarantee. The local hash chain can reveal accidental edits, but a process with the same user privileges can rewrite it.
- **Isolation.** Only `sandbox-json` uses the restricted Docker runner. It requires a trusted local image pinned by digest. Missing support returns `UNKNOWN` and blocks sign-off. The reference run tested the command construction and missing-runtime behavior. Live Docker execution, real client sessions and macOS behavior still require target-environment validation.

[Operator guide](reference/Guia-v0.3.md) · [Client and package notes](reference/Operacion.md) · [Release notes and migration](CHANGELOG.md) · [CLI entry point](eng.py)
