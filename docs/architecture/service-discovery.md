# Service discovery

`GET /about.json` describes every service, Action and REAction the server offers. The web and mobile
clients build their lists, the builder's forms and its key hints from it: they never hard-code the
catalogue. No login is needed.

## Where it comes from

Nothing is written twice. The answer is read, at each call, from:

| Part | Source |
| --- | --- |
| Services, in their order | `SERVICES` in `server/src/services/__init__.py`, one `INFO` per service package |
| Name, description, color, icon of a service | `INFO = ServiceInfo(...)` in the package's `__init__.py` |
| Actions and REActions of a service | `WORKFLOW_EVENTS` and `WORKFLOW_REACTIONS`, the registries that check saved workflows; a type belongs to the service named by its prefix (`github.issue_opened` → `github`) |
| Name and description of a type | `name` and `description` on its class |
| Config form | JSON Schema of the type's `config_type()` |
| Keys the next node can read | `published_keys()` of the type |
| `oauth` | The package's `INFO` has a `connection` (`server/src/oauth/connection.py`): `OAuth2Connection`, or its own, as Telegram does with a link to its bot |

So a new service appears in both clients once its package is in `PACKAGES` with an `INFO`, and its
types are registered with a name and a description. `server/tests/test_about.py` fails otherwise.

## Format (version 1)

```json
{
  "version": 1,
  "services": [
    {
      "slug": "github",
      "name": "GitHub",
      "description": "Issues of your repositories, with your GitHub account.",
      "color": "#24292F",
      "icon": "github",
      "oauth": true,
      "actions": [
        {
          "type": "github.issue_opened",
          "name": "Issue opened",
          "description": "Starts the workflow when an issue is opened on a repository.",
          "config": { "type": "object", "properties": { "owner": { "type": "string" } }, "required": ["owner", "repo"] },
          "published_keys": ["author", "body", "is_pull_request", "labels", "number", "title", "url"]
        }
      ],
      "reactions": []
    }
  ]
}
```

| Field | Meaning |
| --- | --- |
| `version` | Format version. Raised when a field is removed or changes meaning; new fields keep it |
| `color` | Hex color drawn behind white text and icons: at least 4.5:1 contrast (WCAG AA), checked by a test |
| `icon` | A [Material Design Icons](https://pictogrammers.com/library/mdi/) name: React Native Paper draws it natively, the web with `@mdi/js` |
| `oauth` | The user connects the service with `GET /services/{slug}/connect` before using it |
| `type` | What a workflow node names in `event-type` or `reaction-type` |
| `config` | JSON Schema (draft 2020-12) of the node's `config`; `{"type": "object"}` when the type takes any object |
| `published_keys` | Keys the next node can read as `input.<key>`, sorted; `null` when they are only known at run time |

The exact schema of each field is in the OpenAPI description (`/openapi.json`, `About`).

## Recent runs

`GET /runs?limit=10` (login needed) returns the newest runs of all the user's workflows, with each
run's `workflow_id` and `workflow_name`, and `last_24h`: how many runs succeeded and failed in the
last 24 hours. The clients' dashboards read it in one call. `limit` goes from 1 to 50.
