# Internal runner readiness

## CodeQL

The proposed CodeQL workflow uses only the dedicated `kisa-csap-codeql-trusted`
runner group. It analyzes the exact protected `main` commit after a push, on the
existing weekly schedule, or on a manual run from `main`. Pull requests,
including forks, cannot run this workflow on the internal runner. This change
removes the old pre-merge hosted job; do not make this post-merge job a required
PR check.

Before merging, configure and verify these settings independently of the YAML:

- Organization runner group `kisa-csap-codeql-trusted`, restricted to the
  selected public repository `ContextualWisdomLab/kisa-csap-security` alone and
  the single selected workflow
  `ContextualWisdomLab/kisa-csap-security/.github/workflows/codeql-analysis.yml@refs/heads/main`.
  Do not enable broad public-repository access on an existing group.
- A clean, isolated, preferably ephemeral Linux x64 runner in that group, with
  label `kisa-csap-codeql` and no unrelated workloads or persistent credentials.
- Protection on `main`, plus any existing default CodeQL setup checked so that
  GitHub accepts results from advanced setup. Do not disable default setup
  until the replacement path is verified and ready for the first run.

As of 2026-12-08, the GitHub branch summary reported `main` protected. The
dedicated runner group and its access controls have not been verified. Do not
use the shared groups `CWL CI isolated`, `CWL central control`, or
`CWL central CodeQL` as fallbacks. The central CodeQL PR dispatch validates
a different scope and does not publish this workflow's scan results.

After configuration and merge, confirm one actual successful Analyze job,
the assigned self-hosted runner and exact checked-out `main` SHA, and that the
corresponding Python analysis appears in this repository's code scanning view.
Report missing evidence separately rather than counting a queued run as success.

## Noema

Noema uses a separate route. This change does not grant Noema runner access,
change its installation or credentials, or trigger a review. Verify its own
fork isolation and an actual review on the exact authorized PR head separately.
