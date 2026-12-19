# 🤝 Contributing to AREA

This guide sets out how the team is organised, how work is tracked and the standards every change must
meet. Our goal is to keep `main` always buildable and deployable while five developers work in parallel.

The detailed rules live in the documentation site:
[Pull requests](docs/contributing/pull-requests.md) and [Writing documentation](docs/contributing/documentation.md).

---

## 👥 Team and roles

Each area has an owner who reviews its pull requests first and keeps its design consistent. Owners can be
changed in a team meeting.

| Member | GitHub | Areas and responsibilities | Key role |
| :--- | :--- | :--- | :--- |
| **Mathilde** | `8kao` | Web client and workflow builder, service discovery, accessibility, asynchronous execution, health checks | Project lead, Web owner |
| **Adrien** | `AdryzR` | Repository, CI and releases, OAuth2 and external login, authentication hardening, README and documentation site | CI and Security owner |
| **Christophe** | `Bard-Gaming` | Workflow engine, hook scheduler (with Omar), extensible connectors, secrets and encryption, templates, observability | Engine owner |
| **Omar** | `OmarCodes022` | Workflow engine and hook scheduler (with Christophe), workflow API and runner, Telegram action and reaction (with Adrien), OpenAPI contract and conformance tests, core architecture documentation | API and Architecture owner |
| **Sejun** | `Sejnoune` | Database and local authentication, event deduplication, mobile client and Android APK, backups, retries | Mobile and Database owner |

Each member also implements their own Services (Actions and REActions), as listed in the Roadmap.

---

## 📋 Project management (Issues and GitHub Project)

Every task is an issue created from the **Task** template, and is tracked in the *AREA Roadmap* GitHub
Project. An issue must have:

1. **A tagged title:** `[TAG] Name`, where `TAG` is `CORE`, `SERVICE`, `WEB`, `MOBILE`, `DOCS`, `PROJECT` or a
   catalogue id (`SEC-AUTH`, `ENG-RETRY`…). Example: `[CORE] C4 - Workflow engine`.
2. **A summary and acceptance criteria:** observable checks; when they are all ticked, the task is done.
3. **Labels:**
   - `area:` core, security, engineering, systems or project;
   - `priority:` P0 start now, P1 high, P2 medium, P3 after MVP;
   - `phase:` foundations, before MVP, after MVP;
   - plus `catalogue feature`, `documentation`, `accessibility` or `ci` (CI, delivery and repository automation) when relevant.
4. **A schedule:** start date, deadline and milestone (`M1 - Plan`, `M2 - MVP`, `M3 - Final`), the same in
   the issue and in the Project.
5. **An owner:** at least one assignee.
6. **Dependencies:** listed under *Depends on* and set as GitHub *blocked by* links. Large tasks are split
   into sub-issues.
7. **A linked pull request (mandatory):** as soon as a pull request touches the issue, it links it with
   `Closes #n` (the pull request finishes the task) or `Part of #n` (it does only part of it).

The Project statuses are **Backlog → Todo → In progress → In review → Done**.

---

## 🌿 Branch strategy

- All work happens on **short-lived branches** created from `main`.
- Branch names follow `<type>/<scope>/<topic>`, e.g. `feat/services/telegram` or `fix/web/login-redirect`.
  A branch starts with one of three types only:
    - `feat/`: new code, including tests, refactoring, build, CI and tooling;
    - `fix/`: a bug fix;
    - `docs/`: documentation only, including issue and pull request templates.
- Commits keep the full list of types (see below): a `feat/` branch can contain `test`, `ci` or `chore` commits.
- A branch reaches `main` only through a pull request, then it is deleted.
- **Golden rule:** `main` must always build and start with `docker compose up --build`.

---

## ✍️ Commit convention

Commits follow the `<type>(<scope>): <description>` format, in English and in the imperative mood:

```text
feat(server): add the Telegram service
fix(mobile): keep the server address after a restart
```

| Type | Use it for |
| :--- | :--- |
| `feat` | A new feature |
| `fix` | A bug fix |
| `docs` | Documentation only |
| `test` | Adding or fixing tests |
| `refactor` | A code change that neither fixes a bug nor adds a feature |
| `build` | Dockerfiles, Docker Compose, dependencies |
| `ci` | GitHub Actions and repository rules |
| `chore` | Anything else (templates, configuration) |

Common scopes: `server`, `web`, `mobile`, `compose`, `docs`, `github`, or a service name.

---

## 🛠️ Local setup

1. Copy `.env.example` to `.env` and fill in the values. Never commit `.env` or any secret.
2. Start the whole stack with `docker compose up --build`.
3. To preview the documentation, follow [Writing documentation](docs/contributing/documentation.md).
4. Install the lint tools and, with VS Code, the recommended extensions: see *Lint and format* in the
   [README](README.md). The CI runs the same checks (Ruff and mypy for the server, ESLint, Prettier and
   `tsc` for the clients), and a failure blocks the merge.
5. Run the tests before pushing: see *Tests* in the [README](README.md). Each feature comes with its
   tests, which the CI runs on every pull request.

---

## 🔍 Code review (pull requests)

Open the pull request with the template GitHub fills in: description, why, linked issues, impacted
component, how to test manually and the author checklist. A ruleset on `main` enforces:

- **1 approval** from another member. You cannot approve your own pull request.
- **The last push is approved by someone else:** whoever pushed the last commit, even to someone else's
  pull request, cannot be the one whose approval allows the merge.
- **New commits cancel the approvals:** after a push, the pull request must be approved again.
- **`ci-ok` green:** it sums up every CI check and fails if one of them failed or was cancelled.
- **Up to date with `main`:** update the branch when `main` moves; the CI runs again.
- **All review conversations resolved.**
- No direct push, force push or deletion of `main`.

**Team rules GitHub cannot enforce:**

- A pull request targets `main`. To build on a pull request that is not merged yet, open yours on top of
  its branch, but do not merge it there yourself: only the owner of that branch merges it, after reviewing
  it. Otherwise, wait for the first pull request to be merged and target `main`.
- Do not push to someone else's pull request without telling them in a comment.

**What the reviewer checks:**

1. **It works:** the stack starts, the change behaves as described and the tests pass.
2. **Architecture:** responsibilities stay separated (server, web client, mobile client) and the change
   follows the decisions in the architecture documentation.
3. **Security:** inputs are validated, no secret, token or stack trace is exposed, and no secret is committed.
4. **Readability:** the code is clean, well named and understandable without excessive effort.
5. **Scope:** the pull request links its issues and does what they ask, nothing more.

---

## 🚀 Continuous integration and deployment

Our GitHub Actions pipeline grows with the project:

- **Today:**
  - **CI** (`ci.yml`), on every pull request and push to `main`: lint of the server (Ruff, mypy) and of
    the clients (ESLint, Prettier, `tsc`), tests (pytest, Vitest, Jest), build and start of the stack
    with Docker Compose (and the APK when `mobile/` changes), and the documentation build. Only the
    parts a pull request changes are checked. The `ci-ok` job sums them up: it is the only check the `main` ruleset requires.
  - **Documentation** (`docs.yml`): deploys the documentation to GitHub Pages when it changes on `main`.
  - **Epitech Mirror** (`mirror.yml`): pushes the repository to the Epitech delivery repository.
- **Next steps:**
  - dependency and secret scanning;
  - release automation (SYS-RELEASE).

A new check is a job in `ci.yml` listed in the `needs` of `ci-ok`, as described in
[Pull requests](docs/contributing/pull-requests.md).
