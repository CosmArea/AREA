# Workflow file format (`.awkfl`)

This page is the technical specification of the `.awkfl` file format, used to define workflows in the
AREA project. The format is based on JSON, and defines which fields are valid and which are required.

## General information

A few points may need clarifying before jumping into the specification. You may skip this section and
come back to it if you need the additional context.

### Node IDs

Node identifiers should be human-readable (e.g. `"send_push_notification"`), but they aren't required to
be. However, they *must* be unique.

### Node inputs

For every node, the input of the node can be accessed in a JSONata context using the `$input` key.

### Orphan nodes

Orphan nodes are allowed and valid, but not recommended. They are guaranteed to never be executed (which
makes them functionally useless), while also making the workflow heavier and adding to its processing,
even if by a negligible amount.

## Workflow section

The workflow section of the file contains workflow-wide metadata, such as execution configuration,
custom variables and secrets.

```javascript
"workflow": {
    "data": {},     // optional
    "secrets": {},  // optional
}
```

### Workflow data

The data subsection defines variables shared across a workflow. These variables are immutable at runtime
to ensure type correctness, and to make sure a variable is defined on all paths, which helps reduce
runtime errors.

The section is structured as follows:

```javascript
"data": {
    "<variable name 1>": {},  // any valid JSON value
    "<variable name 2>": {},  // any valid JSON value
}
```

These variables are accessible throughout the workflow wherever JSONata is usable, under the `$data` key
(e.g. `$data.<variable name 1>`).

### Workflow secrets

The secrets subsection defines the secrets your workflow requires at runtime.

The section is structured as follows:

```javascript
"secrets": {
    "<secret name 1>": "string",  // path to secret (e.g. "/api_keys/google")
    "<secret name 2>": "string",  // path to secret (e.g. "/api_keys/google")
}
```

The stored secrets are accessible throughout the workflow wherever JSONata is usable, under the
`$secrets` key (e.g. `$secrets.<secret name 1>`).

!!! note
    The secret needs to be defined in the platform's Secrets Manager. If the secret at the specified
    path isn't defined, the workflow won't run. More information in
    [Secret variables](index.md#secret-variables).

## Nodes section

The nodes section contains the node configuration of the workflow. It is a required section, with some
further restrictions on which nodes must be present. Every node **must** contain the `id` and `type`
fields, with the following restrictions:

```javascript
{
    "id":   "string",   // unique ID for the node
    "next": "string?",  // (optional) ID of the next node
    "type": "string",   // node type; either "control", "transform", or "reaction"
}
```

### Control nodes

Control nodes come in three different flavors, listed below.

#### Start control node

The `start` node starts the execution of the workflow. Every workflow **must have exactly one start
node**. Furthermore, **no node may have the start node as its next node**.

```javascript
{
    "id": "string",      // unique ID for the node
    "next": "string",    // (required) ID of the next node
    "type": "control",   // node type
    "control": "start",  // control node type
}
```

#### End control node

The `end` node ends the execution of a workflow. Every workflow **must have at least one end node**.
Unlike the `start` node, there may be multiple `end` nodes, which is especially useful for error
handling.

```javascript
{
    "id": "string",         // unique ID for the node
    "type": "control",      // node type
    "control": "end",       // control node type
    "success": "boolean?",  // whether the end should be
                            // treated as a success or not
                            // (default: true)
}
```

#### If control node

The `if` node allows for branching (conditional) behaviour. If the `condition` field evaluates to a
truthy value at runtime, the execution continues down the `next_true` path. If it evaluates to a falsy
value, the execution continues down the `next_false` path.

```javascript
{
    "id":         "string",   // unique ID for the node
    "type":       "control",  // node type
    "control":    "if",       // control node type
    "condition":  "string",   // JSONata expression to evaluate
    "next_true":  "string",   // ID of the next node if condition is truthy
    "next_false": "string",   // ID of the next node if condition is falsy
}
```

### Transform nodes

Transform nodes are the simplest of the node types. They are *always* structured as follows:

```javascript
{
    "id": "string",         // unique ID for the node
    "next": "string",       // (required) ID of the next node
    "type": "transform",    // node type
    "transform": "string",  // JSONata expression
}
```

### Reaction nodes

Reaction nodes are *always* structured as follows:

```javascript
{
    "id": "string",             // unique ID for the node
    "next": "string",           // (required) ID of the next node
    "type": "reaction",         // node type
    "reaction-type": "string",  // unique identifier for the reaction type
    "config": {},               // reaction-type-specific config data
}
```

!!! note
    The `config` field is not specified here, as it varies with the `reaction-type`. This doesn't mean
    it has no set format: every reaction type has its own.

## Example

Below is a functional example of a workflow in the `.awkfl` file format.

```json
{
    "workflow": {
        "data": {
            "welcome_message": "Welcome to AREA!",
            "max_retries": 3,
            "notification_enabled": true,
            "allowed_statuses": [
                "pending",
                "approved",
                "rejected"
            ]
        },
        "secrets": {
            "api_key": "/api_keys/example",
            "notification_token": "/services/notifications/token"
        }
    },
    "nodes": [
        {
            "id": "start",
            "next": "fetch_data",
            "type": "control",
            "control": "start"
        },
        {
            "id": "fetch_data",
            "next": "check_status",
            "type": "reaction",
            "reaction-type": "http.request",
            "config": {
                "method": "GET",
                "url": "https://api.example.com/status",
                "headers": {
                    "Authorization": "Bearer {{$secrets.api_key}}"
                }
            }
        },
        {
            "id": "check_status",
            "type": "control",
            "control": "if",
            "condition": "$data.allowed_statuses ~> $contains(status)",
            "next_true": "process_data",
            "next_false": "handle_error"
        },
        {
            "id": "process_data",
            "next": "send_notification",
            "type": "transform",
            "transform": "{ \"status\": status, \"message\": $data.welcome_message, \"retries\": $data.max_retries }"
        },
        {
            "id": "send_notification",
            "next": "success",
            "type": "reaction",
            "reaction-type": "notification.send",
            "config": {
                "token": "{{$secrets.notification_token}}",
                "message": "Workflow completed successfully."
            }
        },
        {
            "id": "success",
            "type": "control",
            "control": "end",
            "success": true
        },
        {
            "id": "handle_error",
            "type": "control",
            "control": "end",
            "success": false
        }
    ]
}
```
