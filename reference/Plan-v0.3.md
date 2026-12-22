# AI Engineering Kit · v0.3 research and release plan

**Decision under study.** Can a developer retain control over the exact changes produced by an AI assistant, while spending less time on verified work? Treat control, correctness and productivity as separate outcomes. A positive result on one cannot substitute for evidence on the others.

## Revised design after the baseline audit

**Status** · Local v0.3 release. See the [qualification record and field protocol](Validation-v0.3.md) for tested bounds and the remaining adoption decision. The original plan is preserved at [the design revision](https://github.com/agustedone/ai-engineering-kit/blob/c793367929393cf5c621fb98a14797ee13506ddd/reference/Plan-v0.3.md).

| Responsibility | Executable evidence | Remaining human judgment |
|---|---|---|
| Research and requirements | Read-only task modes, reviewed lessons and explicit source fields | Check publications, contradict assumptions and approve data use. |
| Architecture | [Scenario comparison](../engine/architecture.py) checks thresholds and dominance. The [decision](../examples/architecture.json) can be frozen into a grant. | Check that the metrics are comparable and cover material risks. |
| Controlled execution | [Private overlay](../engine/staging.py) preserves the submitted and effective artifact separately. The direct path requires an explicit decision. | Keep third-party tools and unauthorized data outside the mediated path. |
| Assurance | [Controller](../engine/control.py), [evidence](../engine/evidence.py) and [release guard comparison](check_release.py) distinguish inconclusive checks, defects and panel rejection. | Inspect the real change and its assumptions. Local confirmation cannot prove comprehension. |
| Evaluation | [Matched study](../engine/study.py) estimates paired changes in success, minutes and cost. Optional protocol limits can stop a comparison. | Register the intervention before sampling. Independently adjudicate cases and investigate discordance. |
| Knowledge and governance | [Knowledge](../engine/knowledge.py) evaluates retrieved IDs against supplied labels. [Policy](../engine/policy.py) controls delivery and budgets. | Own the labels, assess transfer and retire stale knowledge. |

The scenario comparison adapts [SEI's ATAM](https://www.sei.cmu.edu/library/atam-method-for-architecture-evaluation/) to a small local decision record. It covers a subset of that process. The uncertainty estimates follow [Efron's resampling principle](https://doi.org/10.1214/aos/1176344552) with tasks as paired units. Two thousand fixed-seed bootstrap samples give exploratory percentile intervals. They can be unstable in small samples. Constant resamples return a null interval. Separate intervals per arm should not be interpreted as an interval for the treatment effect.

### Reference observations

On Linux with Python 3.12.16, all 104 tests and a disposable terminal rehearsal passed. The production guard matched the independent predicate on 1,296 projected inputs with eight detectable omissions. The historical 1,085-state model remains a teaching example with different retry semantics. Neither exercise proves the complete CLI correct.

The synthetic proposal disagreed with policy on T01, T04 and T09. The effective file had 14 exact labels and two remaining errors. The paired example returned two successes per arm, 6 versus 7 human minutes per verified success and an intentional stop on a critical false acceptance. The field gate remains open.

## 1. Baseline and scope

Freeze [v0.2 and its fixtures](https://github.com/agustedone/ai-engineering-kit/tree/3dba347b1a7428fbc3f927d087e4148956a9b689). The reference run has 63 passing tests. Its hybrid triage policy misses one urgent case and adds one false priority while meeting the contract. Use these errors as controls against equating acceptance with correctness. An existing client can edit the working tree before verification. A personal task can start without a contract.

The protected resources are the target checkout, the scope and cost of checks, the approval decision, and the mapping between a report and a candidate. Treat a model response, generated file and retrieved instruction as untrusted input. Trust the operator, local OS account, Git configuration, kit and its storage, and any explicitly selected verifier image. Keep the initial deployment local, single user, Python standard library, on a trusted repository.

## 2. Design decisions and alternatives

| Decision | Rationale | Limitation or falsifier |
|---|---|---|
| Default to a bounded data exchange. Keep a direct client path explicit. | [Saltzer and Schroeder](https://doi.org/10.1109/PROC.1975.9939) motivate least privilege and default denial. [CaMeL](https://arxiv.org/abs/2503.18813) illustrates separating decisions about authority from untrusted text. | An input that makes the mediated path open a client, run a supplied command on the host or write a target file falsifies the boundary. Native client activity outside this path is outside the claim. |
| Require a contract before a construction grant. Keep research, architecture and review usable on their own. | [Meyer](https://doi.org/10.1109/2.161279) motivates explicit obligations. [Parnas](https://doi.org/10.1145/361598.361623) motivates separating checks from orchestration. | A syntactically legal weak contract can still accept a defective product. Use an independent reviewer and held-out behavior cases. |
| Bind the reviewed candidate to a current report and human decision. Invalidate on change. | [Schneider](https://doi.org/10.1145/353323.353382) defines the scope of execution monitoring. The final observation only covers operations the monitor can see. | Test revocation, changed base, changed candidate, missing evidence, incomplete panel and stale approval separately. |
| Check a finite safety predicate against production decisions and exercise the actual CLI separately. | [Clarke et al.](https://doi.org/10.1145/5397.5399) and [work on trace validation](https://arxiv.org/abs/2404.16075) motivate an explicit abstraction boundary. | A mismatch blocks release. Agreement only covers the projected states. It leaves the filesystem, process isolation and arbitrary interleavings unproved. |
| Compare the same cases, including failures, at a frozen budget. | [Fagerland et al.](https://doi.org/10.1186/1471-2288-13-91) analyze inference for paired binary outcomes. [Selective classification](https://proceedings.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html) motivates tracking abstention and coverage. | Small samples, missing labels, correlated tasks and post hoc thresholds can make a comparison inconclusive. |

**Alternatives.** A direct client is useful for large and exploratory changes, with broader host authority. A data-only handoff is feasible for bounded text artifacts, at a cost in context and operator effort. A dedicated execution service with an independent identity would address a stronger threat model but adds operational dependencies. Treat any new planning algorithm, retrieval system or review panel as a separate intervention. Change one factor at a time.

### Experimental operator experience

This release implements the interface below. The handoff and tests specify its bounds. A direct session retains native authority. Only a staged proposal goes through the export guard.

```mermaid
flowchart TD
    B["Brief and clean base"] --> P["Plan"]
    P --> D{"Construction?"}
    D -->|No| R["Read-only analysis"]
    D -->|Yes| C["Design and contract"]
    C --> A{"Human grant?"}
    A -->|Revise| P
    A -->|Yes| M{"Approved mode"}
    M -->|Default| S["One text proposal"]
    S --> I["Validate and stage privately"]
    M -->|Explicit direct| W["Client edits working tree"]
    I --> V{"Current checks pass?"}
    W --> V
    V -->|Defect| H{"Repair eligible?"}
    V -->|Unknown| X["Restore environment or escalate"]
    H -->|Yes| C
    H -->|No| X
    V -->|Yes| Q["Inspect diff and required reviews"]
    Q -->|Rejected| H
    Q -->|Accepted| F{"Current human sign-off?"}
    F -->|No| X
    F -->|Yes| E["Release evidence"]
    E -->|Staged only| O["Export reviewed data"]
```

| Interface | Checkpoint behavior |
|---|---|
| `new` and `plan` | Keep the private task outside the target. Analysis modes end at a read-only deliverable. |
| `design --contract` | Require exact paths and checks for construction. Record a separate explicit choice for direct writes. Display the approved mode, scope and verifier obligations. |
| `approve` and `build` | Consume a single grant before emitting a prompt or opening an explicitly authorized session. The default build emits text for an external assistant. |
| `submit` | Accept a bounded mapping of approved relative paths to UTF-8 file bodies. Reject duplicates, extra paths, ambiguous names, traversal, invalid types and stale submissions. Keep the proposal in private state. Exclude binary files, deletion, file-mode changes and arbitrary commands from this interface. |
| `verify` and `review` | Compare the proposed overlay against the clean base, check the declared obligations and expose the candidate for inspection. Recheck the base and candidate after verification. A changed report invalidates reviewer decisions. |
| `signoff` and `export` | Require a current successful report and required reviews. Export only the reviewed staged payload as data. Keep integration and deployment separate. |
| `repair` and `revoke` | Require a new hypothesis and a fresh grant to replace a rejected candidate. Revocation blocks subsequent release through the kit. Previously delivered bytes cannot be recalled. |

**Release invariant.** Every staged export must refer to the same authorized revision, base, policy, candidate and report seen at sign-off. Every required check and review must have passed. A missing fact blocks release. The human decision must be made after verification. This is a safety property. It does not imply eventual success.

**Negative controls.** Run a valid task through export, then vary one condition per test. Exercise expired grants, replayed submissions, scope and base drift, unknown checks, conflicting reviews, changed evidence and revocation. In a separate fixture use a weak check that accepts an incorrect result. The latter is an expected limitation of the oracle and must remain visible in the report.

## 3. Milestones and release gates

| Stage | Evidence to retain | Stop condition |
|---|---|---|
| A · Baseline | Repository revision, runtime, test results, negative controls and known errors | Inconsistent fixtures or an unknown starting revision |
| B · Authority | Build cannot proceed without a contract and current one-use grant. Default submission accepts bounded, declared text only. Direct mode requires an explicit choice. | Any unauthorized launch, accepted extra path, second submission under the same grant or target mutation in the default flow |
| C · Review | Human inspection of the effective change, mandatory checks, optional required panel and a separate human decision before export | Any export on incomplete or stale evidence, any silent substitution of bytes or a fabricated approval |
| D · Verification | Cross-check an independent model with the production decision function. Include positive cases and deliberately faulty decisions. Run the full regression suite and disposable CLI rehearsal. | Any disagreement, undetected negative control, or a controller that rejects every valid case |
| E · Measurement | Paired results, discordant case IDs, uncertainty, review time and cost. Reproduce a tie with regressions on different cases. | Lost rows, silent exclusion of unknowns, or a claim of superiority based on fixtures |
| F · Field validation | Separate macOS run, authorized client sessions, positive and negative isolation probes where applicable, blinded comparison on unseen cases | Keep adoption experimental until this evidence exists |

## 4. Field protocol

1. Choose one family such as updating a documented JSON schema. Define the acceptance oracle and reserve unseen tasks before tuning. Keep workplace inputs and every raw result in approved storage. The pilot uses only synthetic examples.
2. Register the baseline and variant, client and effective model version, task IDs, context, time and cost caps, assessor, materiality threshold and stop rule before viewing outcomes. Pick sample size from the expected discordance rate and the minimum useful paired effect. If these are unknown, use a separate exploratory pilot to estimate them.
3. Use a clean, independent workspace per task and arm. Randomize arm order, blind adjudicators to condition and avoid sharing solutions. Treat repeated generations on a task as one cluster. Hold model, task, tools and budgets fixed except for the planned intervention. Report any unavoidable differences.
4. Require independently adjudicated correctness and all applicable obligations for a verified success. Count timeouts, invalid artifacts and unresolved mandatory evidence in the denominator. Track false acceptance, unsupported acceptance, abstention, regressions by impact, human minutes and cost per verified success. Investigate discordant cases even in a tie.
5. Stop immediately on an unauthorized effect or a critical false acceptance. Preserve the evidence privately and withdraw the affected authorization. A statistically detectable gain below the predefined practical threshold does not justify adoption. An inconclusive comparison leaves the baseline in place.
6. Require fresh evidence after a client, model, policy or environment change. Keep the prior checkout and state separate for rollback. Never carry an active grant into a different controller version.

**Paired estimand.** Given N independent tasks, let W count tasks verified only in the variant and L count tasks verified only in the baseline. Report (W − L) / N, both discordant case lists, and the number of ties in each direction. For the null of symmetric discordance, predeclare a two-sided exact conditional binomial test on W out of W + L. Report the conservatism of this test and insufficient information when no pairs differ. A p-value alone cannot establish safety, practical benefit or equivalence. Keep time and monetary cost separate. A zero-success arm has undefined cost per success.

## 5. Claims explicitly excluded

No certification, production deployment, universal prompt-injection defense, proof of general program correctness or measured advantage over an autonomous swarm follows from this release. A human can still send data to an inappropriate service. An external process running as the same user can alter local state. Evidence for the experimental workflow ends at the reviewed handoff, before integration.
