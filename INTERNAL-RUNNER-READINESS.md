# Internal Runner Readiness

## Current status

**Blocked; do not dispatch jobs to an internal runner.** This public repository's `main` branch has no branch-protection rule or ruleset. No safe, pre-authorized Noema or internal-runner route for this repository is confirmed.

The organization runner-group observations do not establish a usable route:

- Group 13 (`CWL CI isolated`) does not include this repository, has workflow restrictions disabled, and its selected runners are offline.
- Group 6 (`CWL central control`) allowlists `ContextualWisdomLab/.github/.github/workflows/noema-review.yml@refs/heads/main`, but that allowlist alone does not grant this repository access or establish an execution route. The Noema job's current runner selector points to group 13, not group 6.
- The central workflow's same-repository PR-head guard excludes fork-originated PR heads. That guard does not make the overall Noema route for this repository approved or ready.

## Not authorized in this change

Do not connect this repository to group 13, change central workflow mappings or allowlists, alter runner-group or repository permissions, change secrets or tokens, or dispatch jobs. Group 6 is not a substitute execution path. Existing CodeQL remains on GitHub-hosted `ubuntu-latest`.

## Resume criteria

Reassess only after maintainers verify the repository's required `main` protections and the organization publicly publishes and explicitly approves the exact evidence contract, along with written confirmation of the approved repository-to-runner-group and Noema workflow path, effective workflow/ref restrictions, and required credentials. Confirm the selected runner is online and that the central workflow's event, fork rejection, target repository/ref checks, and fail-closed evidence acceptance are tested for this repository. Record the target job SHA separately from the Noema workflow commit SHA; a merge commit is not the PR head. Until those checks are independently verified and authorization is explicit, keep internal-runner dispatch disabled.