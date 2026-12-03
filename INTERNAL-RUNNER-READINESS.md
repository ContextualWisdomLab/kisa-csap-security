# Internal Runner Readiness

## Current state

The repository currently has no documented, executable onboarding route for its organization’s internal runner group. The existing CodeQL workflow remains on GitHub-hosted `ubuntu-latest` and must stay there. Do not add a repository workflow that requests internal runners until the central workflow, repository protection, and fail-closed checks below are in place and verified.

## Required before activation

1. Protect `main` with required pull requests, required independent approvals, stale-approval dismissal, and required status checks. Disallow direct pushes and force pushes; apply the rules to administrators and bypass-capable actors.
2. Grant this repository access only to the centrally maintained workflow `ContextualWisdomLab/.github/.github/workflows/noema-review.yml@refs/heads/main`. This is the exact allowed workflow identifier. Its admission guard rejects pull requests whose head repository differs from the target repository, so fork heads are not admitted. Keep the runner group limited to explicitly selected workflows. Do not allow this repository's local workflows, other branches, tags, or arbitrary refs.
3. The central workflow must reject every event other than an explicitly approved trusted event, reject fork-originated pull requests, and verify the target repository and protected `main` ref before requesting the internal runner. It must not check out, execute, or otherwise consume pull-request-controlled code or inputs on that runner.
4. Its acceptance gate must fail closed unless the repository is eligible, the event and ref are allowed, and required review evidence is present and valid. Missing, malformed, stale, or mismatched evidence must fail rather than skip or pass. Verify rejection for fork PRs, all PR events, unprotected refs, and refs other than `main`.
5. Publish real, independently verifiable evidence for both the reviewed PR head and the central review workflow revision. Record the target job SHA and the Noema review commit SHA as distinct values. A merge commit is not the PR head SHA; do not treat them as interchangeable.

## Remaining dependency

The organization must publish and authorize the exact protected-main central workflow and document its event, repository, ref, and evidence contract. Repository maintainers must then apply and verify the required `main` protections and exact workflow access. Until those prerequisites exist, this repository cannot safely run on the internal runner; this readiness note intentionally does not activate it.