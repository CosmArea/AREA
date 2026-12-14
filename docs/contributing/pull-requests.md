# Pull requests

Every change reaches `main` through a pull request. A ruleset on `main` enforces the rules below: GitHub
refuses to merge a pull request that does not follow them.

## Before opening a pull request

1. Start from an issue: every task has one (see the *Task* issue template).
2. Branch from `main`, named `<type>/<scope>/<topic>`, e.g. `feat/services/telegram`. A branch starts with
   `feat/` (new code, including tests, refactoring, build, CI and tooling), `fix/` (a bug fix) or `docs/`
   (documentation only, including templates).
3. Write commits as `<type>(<scope>): <description>`, e.g. `feat(server): add the Telegram service`.
   Types: `feat`, `fix`, `docs`, `test`, `refactor`, `build`, `ci`, `chore`.

## Opening it

- Title: same format as a commit.
- Body: GitHub fills it with the pull request template (`.github/PULL_REQUEST_TEMPLATE.md`). Fill every
  section and delete the lines that do not apply.
- Link every issue the pull request touches, so it shows up on the issue and in the Project:
    - `Closes #n` when the pull request finishes the task: merging it closes the issue;
    - `Part of #n` when it only does part of the task: the issue stays open.
- Update the documentation when the behaviour changes.

## Merge rules

| Rule | Enforced by |
| -- | -- |
| Changes go through a pull request, no direct push to `main` | Ruleset |
| **1 approval** from another member | Ruleset |
| The **last push is approved by someone other than its author**, even on someone else's pull request | Ruleset |
| **New commits cancel the approvals**: the pull request must be approved again | Ruleset |
| **Required checks green** | Ruleset |
| Review conversations resolved | Ruleset |
| No force push or deletion of `main` | Ruleset |
| A pull request targets `main`; one stacked on another branch is merged there only by that branch's owner | Team rule |

Required checks today:

- `docs`: tests the `.awkfl` generator and builds the documentation in strict mode
  ([Writing documentation](documentation.md)). It only runs when the pull request changes the
  documentation; otherwise it is skipped, which counts as passed.

When a new CI job must block merges (lint, tests, build of the server and the clients), add its job name
to the required checks of the `main` ruleset (*Settings → Rules → Rulesets*). A required check must report
on every pull request: a workflow filtered by `paths` never reports on the other pull requests, which then
stay blocked. To run a check only for some files, do as the Documentation workflow: a first job lists the
changed files, and the checked job is skipped when they are not relevant.
