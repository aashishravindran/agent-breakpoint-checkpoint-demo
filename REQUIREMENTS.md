# Requirements: developer-first Agent Breakpoint demo

**Status:** Implementation specification; not a claim that the YAML-first example exists yet.

## Goal

Demonstrate how a developer can adopt the **published Agent Breakpoint** package through its standard CLI, pytest integration and ordinary CI pipeline. The audience should be able to run the demo in a few minutes, understand the configuration, and transfer the same testing pattern to their own development environment.

**The product is an external development/testing harness, not a production agent SDK.** A developer should not have to modify production agent logic or add Agent Breakpoint imports to the example application just to try the standard workflow.

The current standalone Python checkpoint demo is already public and validated at commit `bd6dc7d894ad897938ce2a08ec8f108f812d7bc3`. Preserve it. It demonstrates a business-correctness problem, but it is not the primary developer onboarding experience.

- Upstream project: https://github.com/aashishravindran/agent-breakpoint
- Published package: https://pypi.org/project/agent-breakpoint/0.2.0/
- Existing demonstration: https://github.com/aashishravindran/agent-breakpoint-checkpoint-demo
- Existing passing CI: https://github.com/aashishravindran/agent-breakpoint-checkpoint-demo/actions/runs/52830287406

## Scope and boundaries

- Use the released, pinned package and documented public interfaces. Check the current package version and config schema before implementing; preserve the lockfile's reproducibility.
- All demonstration targets and data must be synthetic, local and disposable. The example must work without model API keys, paid model calls, external business services or production state.
- Keep the application itself independent of Agent Breakpoint. Do not add fault injection code, process-termination logic, invasive hooks or production instrumentation to the project. Use only the existing published harness interfaces within their documented development/testing scope.
- Keep any test-only adapter, fixture setup and correctness check separate from the normal app. Do not modify the upstream Agent Breakpoint repository.
- Preserve the working advanced Python demo and its original regression tests. Do not redo or extend its process-interruption machinery as part of this task.
- If a desired test mode cannot be demonstrated safely with the current documented release, state that limitation. Do not add bespoke fault mechanisms, bypass safety checks, or present a simulated report as a real CLI result.

## Deliverables

| Deliverable | What it should demonstrate |
|---|---|
| Minimal example agent/app | A readable deterministic app that works independently of the test harness; normal behavior can be observed without an LLM or external service. |
| `agent-breakpoint.yaml` | Actual supported configuration with entry point, arguments, scenario definitions and named correctness checks. Make scenarios easily readable and comment the purpose of each field. If the release doesn't support a separate `scenarios.yml`, do not invent that feature. |
| Test-only checks and fixtures | Explicit starting data, independently defined expected outcome, and a comparison with actual synthetic output/state. Keep these separate from app code. |
| pytest integration | A small example using the officially documented pytest fixture/plugin and assertions, demonstrating how a team includes the check alongside its normal tests. |
| GitHub Actions workflow | An ordinary development CI job that installs locked dependencies, runs the CLI and pytest checks, exposes the actual pass/fail outcome, and retains appropriate test reports. |
| README/walkthrough | Copy/paste quickstart, concise explanation of the configuration, short demo script, actual expected console output, how developers adopt this pattern, and limitations. |
| Advanced demo | Retain the existing standalone Python example and documentation as a separately labelled deeper technical demonstration, not the default integration path. |

A suggested layout (adapt to the existing repository structure rather than imposing a framework):

```text
README.md
REQUIREMENTS.md
pyproject.toml
uv.lock
examples/developer_demo/
  app.py
  agent-breakpoint.yaml
  checks.py
  fixtures/
tests/
  test_developer_workflow.py
.github/workflows/
  demo.yml
demo.py                  # existing advanced demo; preserve behavior
test_demo.py             # existing regression suite; preserve behavior
```

## Developer walkthrough (the primary conference demo)

Target a short terminal walkthrough, about 60–90 seconds after installing dependencies.

1. Show the unmodified example app and one normal execution.
2. Open the YAML. Identify the entry point, one scenario, expected outcome, and test-only invariant; distinguish these from application logic.
3. Run the **real released CLI** using the configuration. Show an actual result produced by Agent Breakpoint, not a hand-crafted imitation. Use its documented recording/reporting workflow on local synthetic data; if a shorter, baseline-only run is used, honestly label that as baseline grading.
4. Show both an independently specified correct outcome and an intentionally incorrect **pre-seeded synthetic fixture**. The business check should distinguish the observed results without changing production-like app logic. For the CLI, show what the selected release actually reports, rather than assuming its exit behavior.
5. Run pytest using the supported integration, and show an ordinary CI job executing the tests. Demonstrate a verified failure being detected by the test and a clean case passing. A deliberately incorrect fixture should be an expected-negative regression, not a permanently red default CI pipeline.
6. Present the report and the developer takeaway: define what correct means, keep the application unchanged, validate the behavior in development, and integrate the check into CI.

The standard workflow should be clear even for a developer seeing the repository for the first time. Avoid making the user implement a custom test runner for the primary example.

### CLI acceptance

- Use the release's documented `agent-breakpoint` commands. For example, where supported, `record --no-matrix` provides a baseline; `quick` and the report options are separate capabilities. Verify exact CLI syntax from the pinned package and README.
- Explain the configuration's scenario name, fixture inputs, invariant, outcome and sandbox concept. Show a small amount of actual console evidence and how to interpret it.
- The reported grade must come from an actual check on the observed synthetic result. Do not infer correctness from a success string alone.
- **Do not claim that recording a failing baseline is automatically a CI gate.** Verify the release's documented exit behavior; if the baseline command is informational, use a normal tested pytest assertion for the fail/pass check and say so.
- If a documented test tier cannot be run within the above constraints, keep the example baseline-only and clearly mark that limitation rather than introducing a new mechanism.

### pytest acceptance

- Use the public pytest integration where applicable; keep test-specific logic outside the app.
- The good test fixture passes the relevant correctness assertion. A corresponding known-bad local fixture is detected in an expected-negative regression test.
- Show the actual command to run the tests from a clean checkout and capture the results. Test the integration itself, not merely a function that prints a predetermined verdict.

### CI acceptance

- Install from the locked published dependency, not an editable copy of the upstream project.
- Run normal tests plus the developer demonstration's validated CLI/pytest commands on a clean runner.
- Capture JUnit or another supported report where it is genuinely produced. Ensure failure of the actual correctness assertion prevents a successful gate.
- Keep known-bad checks expected-negative and explicit; the default workflow must be green when correct behavior and expected rejection are confirmed.
- Do not upload private logs, credentials or raw sensitive application data. All fixtures for this demo are synthetic.
- Verify the GitHub Actions run against the published commit before calling the developer workflow complete.

## Supporting technical story: cross-version checkpoint correctness

A persistent state record can load successfully after an application upgrade while the **meaning of its fields has changed**. Both versions can pass fresh-start tests, but a state created by the old version may still lead the new implementation to an incorrect decision. Structural compatibility is not sufficient evidence of business correctness.

The existing validated standalone demo illustrates this distinction with one synthetic authorized refund and a fake local ledger. It already shows:

| Observed case | Checkpoint compatibility | Committed synthetic effects |
|---|---|---:|
| Fresh v1 | Pass | 1 |
| Fresh v2 | Pass | 1 |
| Same-version continuation | Pass | 1 |
| Incorrect cross-version continuation | Pass | 2 |
| Corrected cross-version continuation | Pass | 1 |

The advanced demo's structural state check uses the public Agent Breakpoint compatibility helper; its cross-version orchestration and business invariant are implemented in Python. **Do not misrepresent that bridge as a native YAML workflow.** The CLI-first example is the adoption demo; the existing advanced example reinforces why the ability to verify durable outcomes matters. For the conference, show the advanced result table and explain the semantic compatibility issue, not a walkthrough of new fault-injection machinery.

An optional future test-only YAML illustration may use explicitly prepared offline state snapshots and independently specified expected outputs. It must be clearly identified as fixture-based validation, not a replacement for the previously validated full experiment or a claim of new runtime capability.

Credit related work on synthetic refund or replay-based regression testing, such as https://github.com/attest-framework/refund-desk. Do not claim the underlying ideas are unique or imply production validation.

## Documentation and inline comments

Make each example readable as standalone developer documentation:

- Comment what a scenario is intended to establish, why the starting data matters, and how the expected outcome is checked.
- Show the minimum configuration developers need, and label any additional test-only API integration as advanced.
- Explain each CLI command, its real output, and which decision it supports.
- Explain how the same checks fit into pytest and generic CI. No dependency on a particular CI vendor for core behavior.
- State what was not tested, what the release actually supports, and what remains custom. Do not claim universal framework compatibility or a production guarantee.
- Put the recorded five-case cross-version result alongside the standard walkthrough as supporting evidence, not as the default onramp.

## Definition of done

- [ ] Fresh checkout can install the pinned package and run the documented primary example with no secrets or external business systems.
- [ ] Primary walkthrough uses actual published CLI configuration, pytest and CI, not a custom production runner.
- [ ] Example application is unchanged by the test harness; fixture setup and invariant checks are test-only.
- [ ] Correct and incorrect synthetic outcomes are distinguished by actual verified assertions.
- [ ] Any supported report or gate is demonstrated with real command results and accurate exit-status claims.
- [ ] Existing advanced demo and regression suite remain intact.
- [ ] README and inline comments make the standard developer adoption path obvious.
- [ ] New tests, existing tests and CI pass as appropriate; record versions, commands, timings and any limitations.
- [ ] Only reviewed demo code, tests, documentation and dependency metadata are published. No credentials, personal data or production integration.

The result is a developer adoption demonstration plus a clear technical lesson about stateful agents. It should not ask the audience to modify their production agent or adopt internal harness APIs to get started.
