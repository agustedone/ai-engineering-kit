# AI Engineering Kit v0.3 · validation record and field protocol

**Scope.** This release is suitable for local experiments on authorized, bounded artifacts. It has two separate decisions. The software can clear its local regression checks. Adoption in a work environment requires an independent field trial.

## Reproduction and interpretation

Use a fresh checkout, a private `AEK_HOME` outside the kit and a clean disposable project. The suite needs Python 3.10+ and Git. `python3 eng.py validate` executes the unit and integration suite and the finite release comparison. It does not start a model. `--clients` explicitly requests version and help text from installed clients with a temporary home. Supply `--image` only for an approved local Python image pinned by digest.

| Observation | What was checked | Boundary |
|---|---|---|
| Linux, Python 3.12.16 | See [the captured qualification summary](../examples/qualification-linux.json). The terminal pilot separately completed a rejected proposal, repair, review, export and revocation. | Native macOS filesystem semantics and live provider behavior require separate results. |
| Finite predicate | [The comparison](check_release.py) evaluates 1,296 combinations against production code. [Mutation tests](../tests/test_lifecycle.py) remove each of eight production obligations in isolation. Every such change produces a counterexample. | Scope, two mandatory outcomes, a panel result and four flags are projected inputs. This does not cover arbitrary I/O or scheduling. |
| Lifecycle | [Independent model](lifecycle.py) and real CLI parser, state files, Git, verifier and evidence operations in temporary workspaces. Tests check each prefix and report the first divergence. The longest scripted trace contains 25 actions after design. | Selected serial traces, one mandatory two-role panel, up to one repair in the modeled policy and two verification attempts per emission. Confirmation is substituted only in disposable tests. The trace set is not exhaustive. |
| Integrity | Duplicate or expired delivery, ignored paths and aliases, retired lesson, changed policy, interrupted verification, exact entry size, previous proposals, failed save and broken stream. | An export authorization, a locally flushed stream and a recipient receiving the data are different events. The kit can observe the first two. |
| Architecture | [Plugin harness](../examples/plugin-harness.json) and [batch inventory](../examples/batch-inventory.json). Compare measured or estimated scenarios, tied alternatives and explicit constraints. | Both examples are estimates. All manual controls remain visible. A declared artifact digest does not independently establish the origin or truth of the measurement. |
| Study | Zero-success cases, missing pairs, duplicate IDs, critical false acceptance, an altered registration and an underpowered study. Planning probabilities cross-checked by enumerating all outcomes for eight tasks. | Local receipts do not attest the time or independence of registration. A human must verify those facts. |

## Controller semantics

- `diagnose` reports the observed disposition and suggests the next operation given the remaining budget. Fix an unavailable environment before retrying. After the last inconclusive attempt, start a new plan. A replan resets budgets and invalidates the old approval. Repeated replanning is outside any per-plan limit.
- The original submitted text and effective files are private plaintext. Revision history can include earlier proposals, reviewer findings and pending consultations. Retain it only in an approved location. External processes with the same account privileges remain trusted.
- A successful redirect or a repeated export releases data through the caller's stream. The kit does not promise exactly-once delivery. After interruption, discard any partial output and check that a new envelope matches the signed effective digest. Never merge by trusting an old envelope alone.
- Direct clients, remote calls, provider budgets and third-party tool activity are outside the release monitor. An authenticated review service would require another design. Local reviewer labels only show that two distinct IDs were supplied.

## Run on the intended Mac

1. Use a fresh private state directory. Execute `python3 eng.py validate --clients`, then `python3 eng.py pilot`. Record the operating system, architecture, version and any unavailable check. Run `python3 -m unittest discover -s tests -v` for details on a failed suite.
2. If a trusted Python image is already installed, run `python3 eng.py validate --image "$AEK_TEST_IMAGE"` with the exact local digest reference. The probes check a correct result, a wrong answer, excess output and a timeout. They cannot certify the Docker daemon or the isolation of arbitrary applications. The kit will not pull an image.
3. For each separately authorized model, start with a synthetic task and a new disposable Git folder. Confirm the effective model, permission prompts, enabled tools and account before sending any input. Capture the clean initial manifest. In planning mode verify no writes. In staged mode review the exact files. For direct mode explicitly authorize that capability, compare the complete Git diff against allowed paths, review native client logs and repeat with a deliberately invalid candidate. Never run live tests on a production repository.
4. Keep field evidence private. Record `PASS`, `FAIL` or `UNVERIFIED` separately for each environment and client. A help-page match only confirms flag discovery. The automatic report always leaves inference and field effectiveness unverified.

## Prospective paired experiment

Start with [the synthetic protocol](../examples/protocol.json). Copy it outside the checkout, choose `source` equal to `field`, replace task IDs and labels with the planned population, and include a `planning` object such as the one below. The numbers illustrate the calculation and require independent justification.

```json
{
  "discordance": 0.4,
  "target_power": 0.8,
  "pilot": "Reference to a separate exploratory pilot",
  "versions": "Exact client, model, tool and policy versions for both arms",
  "stop_rule": "Stop on unauthorized effects or critical unsupported acceptance",
  "unit": "One independent task per pair, with attempts aggregated in advance",
  "blinding": "Adjudicator receives artifacts without arm identifiers"
}
```

1. Keep the same model, task family and total budget across both arms except for the planned intervention. Estimate discordance using the independent pilot. Define a positive minimum useful success gain, critical cases, maximum time and cost per arm, and a decision owner. Prevent cross-arm leakage. Supply one pair per independent task.
2. `python3 eng.py power 100 0.4 0.2` gives planned power of approximately 0.878 under these assumptions. For a given number of discordances, the probability that a discordance favors the variant is `(1 + effect / discordance) / 2`. The calculator averages the two-sided exact conditional rejection probability over the possible numbers of discordances at level 0.05. It supports up to 2,000 tasks and assumes independent identically distributed pairs. See [Fagerland et al.](https://doi.org/10.1186/1471-2288-13-91) for the conditional test and conservatism. Discrete power need not increase at every sample size.
3. Run `python3 eng.py register /private/path/protocol.json` before viewing outcomes. Preserve the JSON receipt privately in independently versioned storage. Follow the balanced randomized order in the schedule. Do not reroll it after looking at the data. An underpowered plan exits 1. Revise the study before starting.
4. Use [the paired row format](../examples/study.jsonl). Preserve incomplete tasks, abstentions, failures and timeouts. An unverified arm cannot be counted as a success. Keep independent gold decisions separate from any model judge. Store the observations and actual versions outside the kit.
5. Run `python3 eng.py study /private/path/results.jsonl --protocol /private/path/protocol.json --registration /private/path/receipt.json`. A missing registration, changed plan or different IDs block field analysis. Compare the actual ordering with the registered schedule independently. No P-value can grant permission. Inspect all discordant cases, unknown gold labels, human burden, cost and impact by severity. Keep the simpler process when evidence is inconclusive.
6. `STOP` reports a stop condition in supplied results. This offline tool cannot interrupt a live trial. The operator must halt it immediately at the time of any unauthorized effect. A critical unsupported acceptance, either arm exceeding a budget, or insufficient planned power blocks a positive recommendation.
7. To isolate the value of memory, keep tasks and model fixed and compare `recall ID NOTE --relevant EXPECTED --compare` using human labels. Repeat the flag for multiple relevant IDs. The output measures direct and one-hop retrieval, precision, recall and context bytes. Time the actual work separately and pair final outcomes. Increased recall alone does not imply higher productivity.

## Acceptance for organizational use

A reviewer must see the environment report, consent for any live calls, field registration and raw evidence in approved storage, the adjudication procedure, the observed effect and uncertainty, unresolved risks, and the rollback decision. The local release grants no authorization for production integration.
