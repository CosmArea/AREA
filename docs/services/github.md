# GitHub

The GitHub service works on the user's own GitHub account. The user connects it once with
OAuth2: AREA then acts with the token GitHub gives for that account, never with a shared one.

## Setup (once per server)

1. Create an OAuth App: on GitHub, **Settings > Developer settings > OAuth Apps > New OAuth App**
   (<https://github.com/settings/applications/new>), or the same page in the organization settings.
    - **Homepage URL:** `http://localhost:8000`
    - **Authorization callback URL:** `http://localhost:8000/services/github/callback`
    - Leave **Enable Device Flow** off.
2. Register it, then **Generate a new client secret**. Put both values in `.env`:

    ```
    GITHUB_CLIENT_ID=...
    GITHUB_CLIENT_SECRET=...
    GITHUB_REDIRECT_URI=http://localhost:8000/services/github/callback
    ```

    `GITHUB_REDIRECT_URI` must be exactly the callback URL of the app. Without the id and the
    secret, GitHub is off: its routes answer 404 and the rest of the server still starts.

The secret and the users' tokens are never logged and never returned by the API.

## Connect an account

All the calls below need the login token (`Authorization: Bearer ...`), except the callback,
which GitHub calls in the user's browser.

| Call | Result |
| --- | --- |
| `GET /services` | Each OAuth2 service: `available` on this server, `connected` for this user, or `needs_reconnect` |
| `GET /services/github/connect` | `authorize_url`: open it in a browser and authorize AREA |
| `GET /services/github/callback` | Called by GitHub: stores the token, answers "GitHub is connected" |
| `DELETE /services/github` | Forgets the token (revoke AREA in the GitHub settings too) |

The authorization is tied to the user who asked for it: its `state` is signed by the server,
names that user and this service, and expires after 10 minutes. A `state` the server did not
issue, an expired one, or one issued for another service is refused before the code is sent to
GitHub. Connecting again replaces the stored token.

AREA asks for the `public_repo` scope: read and write the user's public repositories, issues
included. An OAuth App token does not expire, so there is nothing to refresh. If the user revokes AREA on
GitHub, the next call is refused (401) and the service shows as to be reconnected: see
[OAuth2 tokens](../architecture/oauth-tokens.md).

## Action: Issue opened

Type `github.issue_opened`. Starts the workflow when an issue is opened on a repository.

| Config key | Required | Meaning |
| --- | --- | --- |
| `owner` | yes | The user or organization that owns the repository. |
| `repo` | yes | The repository name. |
| `include_pull_requests` | no | `true` to fire for pull requests too (GitHub counts them as issues). Default `false`. |

Published keys: `number`, `title`, `url`, `author`, `labels` (a list of names), `is_pull_request`,
`body`.

The repository is read with the token of the workflow's owner, every 30 seconds (60 seconds after
a failed call), with an ETag so that unchanged answers do not count in GitHub's rate limit. The
first reading only notes the newest issue: saving the workflow or restarting the server never
fires it for issues that were already there. Each new issue then fires once, oldest first.
Its event key is `owner/repo#number`, so the runner never runs an issue twice (see
[Event deduplication](../architecture/event-deduplication.md)).

## REAction: Create issue

Type `github.create_issue`. Opens an issue on a repository, as the workflow's owner.

| Config key | Required | Meaning |
| --- | --- | --- |
| `owner`, `repo` | yes | The repository. |
| `title` | no | The issue title (256 characters at most). Without it, the node's input gives it: a string, or its `title` or `text` key. Its first line becomes the title and the whole text the body. |
| `body` | no | The issue body. |

Published keys: `number`, `url`.

## Whose token a workflow uses

A workflow always acts with the token of the user who owns it. The runner hands each workflow the
tokens of its owner only, before polling its trigger and before running it: a workflow cannot use
another user's GitHub account, even with the same repository in its config. If the owner did not
connect GitHub, the trigger and the reactions fail with "GitHub is not connected", and the run is
recorded as failed.

## Example: the MVP demo

A Telegram message for each new issue of a repository, with a different text for bugs. Set your
repository, and connect GitHub and [Telegram](telegram.md) on the Services page:

```awkfl
--8<-- "examples/github-issue-to-telegram.awkfl"
```

```json
--8<-- "examples/github-issue-to-telegram.awkfl"
```

## Known limits

- **Tokens are stored as they are** in `subscriptions` until encryption at rest (#12).
- A `state` can be used more than once within its 10 minutes, and there is no PKCE: both come
  with the authentication hardening (#65, #66).
- A repository receiving more than 20 issues within 30 seconds may skip some of them.
