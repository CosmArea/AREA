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
| **`ci-ok` green**: every CI check passed or was skipped | Ruleset |
| **Up to date with `main`**: the branch contains the latest `main` before merging | Ruleset |
| Review conversations resolved | Ruleset |
| No force push or deletion of `main` | Ruleset |
| A pull request targets `main`; one stacked on another branch is merged there only by that branch's owner | Team rule |

The ruleset requires a single check, `ci-ok`, from the CI workflow (`.github/workflows/ci.yml`). It
sums up every other job of that workflow and fails if one of them failed or was cancelled:

| Job | Checks | Runs when the pull request changes |
| -- | -- | -- |
| `lint-server` | Ruff (lint and format) and strict mypy | `server/` |
| `lint-website`, `lint-mobile` | ESLint, Prettier and `tsc` | that client, or the shared lint configuration |
| `test-server` | pytest, against a PostgreSQL service | `server/` |
| `test-website`, `test-mobile` | Vitest / Jest (`jest-expo`) | that client |
| `build` | `docker compose build`, starts the stack, checks `/health` and the web client page; builds the APK only when `mobile/` changes | `server/`, `website/`, `mobile/`, `docker-compose.yml`, `.env.example` |
| `docs` | tests the `.awkfl` generator and builds the documentation in strict mode ([Writing documentation](documentation.md)) | `docs/`, `tools/docs/`, `mkdocs.yml` |

A job a pull request does not need is skipped, which counts as passed. Every job runs when
`.github/workflows/ci.yml` changes, and on each push to `main`.

**Adding a check** (dependency scan...): add its job to `ci.yml` and list it in the `needs` of `ci-ok`. The
ruleset does not change. A job missing from that list does not block merges. Do not filter the CI
workflow by `paths`: `ci-ok` would not report on the other pull requests, which would stay blocked.
To run a job only for some files, add a pattern to the `changes` job and an `if` on the job.

**Up to date with `main`:** when `main` moves, GitHub asks to update the branch (*Update branch* button,
or merge `main` into it) and the CI runs again on the result.
