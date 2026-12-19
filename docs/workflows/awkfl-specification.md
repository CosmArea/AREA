# Workflow file format specification

This page is the technical specification of the
`.awkfl` file format, used to define workflows
in the AREA project. The format is based on JSON,
and defines which fields are valid and which are
required.

## General information

A few points may need clarifying before jumping
into the specification. You may skip this section and
come back to it if you need the additional context.

### Node IDs

Node identifiers should be human-readable (e.g.
`"send_push_notification"`), but they aren't
required to be. However, they *must* be unique.

### Node inputs

For every node, the input of the node can be
accessed in a JSONata context using the `input`
key.

### Orphan nodes

Orphan nodes are allowed and valid, but not
recommended. They are guaranteed to never be
executed (which makes them functionally useless),
while also making the workflow heavier and adding
to its processing, even if by a negligible amount.

## Workflow section

The workflow section of the file contains workflow-wide
metadata, such as execution configuration, custom
variables and secrets.

```javascript
"workflow": {
    "data": {},     // optional
    "secrets": {},  // optional
}
```

### Workflow data

The data subsection defines variables shared
across a workflow. These variables are immutable
at runtime to ensure type correctness, and to
make sure a variable is defined on all paths,
which helps reduce runtime errors.

The section is structured as follows:

```javascript
"data": {
    "<variable name 1>": {},  // any valid JSON value
    "<variable name 2>": {},  // any valid JSON value
}
```

These variables are accessible throughout the
workflow wherever JSONata is usable, under the
`variables` key (e.g. `variables.<variable name 1>`).

### Workflow secrets

The secrets subsection defines the secrets your
workflow requires at runtime.

The section is structured as follows:

```javascript
"secrets": {
    "<secret name 1>": "string",  // path to secret (e.g. "/api_keys/google")
    "<secret name 2>": "string",  // path to secret (e.g. "/api_keys/google")
}
```

The stored secrets are accessible throughout the
workflow wherever JSONata is usable, under the
`secrets` key (e.g. `secrets.<secret name 1>`).

!!! note
    The secret needs to be defined in the platform's Secrets Manager.
    If the secret at the specified path isn't defined, the workflow
    won't run. More information on this can be found [here](../#secret-variables).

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

The `start` node starts the execution of the workflow.
Every workflow **must have exactly one start node**.
Furthermore, **no node may have the start node as its next node**.

```javascript
{
    "id": "string",      // unique ID for the node
    "next": "string",    // (required) ID of the next node
    "type": "control",   // node type
    "control": "start",  // control node type
    "event-type": "string",    // unique identifier for the event trigger
    "config": {},        // (optional) parameters for the start node
}
```

#### End control node

The `end` node ends the execution of a workflow.
Every workflow **must have at least one end node**.
Unlike the `start` node, there may be multiple `end`
nodes, which is especially useful for error handling.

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

The `if` node allows for branching (conditional)
behaviour. If the `condition` field evaluates to a
truthy value at runtime, the execution continues down
the `next_true` path. If it evaluates to a falsy value,
the execution continues down the `next_false` path.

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

Transform nodes are the simplest of the node types.
They are *always* structured as follows:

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
    "config": {},               // (optional) reaction-type-specific config data
}
```

!!! note
    The `config` field is not specified here, as it varies with
    the `reaction-type`. This doesn't mean it has no set format:
    every reaction type has its own.

## Validation

A workflow is checked as soon as it is loaded, before it can ever run. A workflow
that breaks one of the rules below is refused with a message naming the node at
fault (for example `node 'if' has unknown next with id 'ghost'`).

| Rule | Example of a refused workflow |
|---|---|
| Every `next`, `next_true` and `next_false` points to an existing node | an `if` whose `next_false` names a missing node |
| No node points to the start node | a reaction whose `next` is the start node |
| Every node except `end` and `if` has a `next` | a reaction or transform with no `next` |
| The nodes run from the start node form a tree: no loop, branches never merge | `a` → `b` → `a`, or an `if` whose two branches lead to the same node |
| At most one `if` node is run, so conditions are never nested | an `if` leading to a second `if` |
| The `event-type` and every `reaction-type` are registered | a typo in a reaction type |
| Every `config` matches the model of its event or reaction type | `"interval_sec": -5` for the builtin interval event |
| Every condition and transform is valid JSONata | `"input.("` |
| Expressions read only `input`, `variables` and `secrets` | `"time < '12:00'"` instead of `"input.time < '12:00'"` |
| `input.<key>` names a key that the previous node publishes | `input.subject` right after the Timer |

Since a node is reached at most once and every non-`end` node has a next node,
every branch ends on an `end` node. Orphan nodes are not run, so they are only
checked for their links.

### Published keys

Each event and reaction type declares the keys it publishes. A condition passes its input on unchanged.
A transform that builds an object with literal keys publishes those keys.

Some keys are only known when the workflow runs: those of a type that declares none, of a transform that
computes its keys, and those below the first level (`input.user.name`). They are not checked. A missing
value there follows JSONata: it reads as nothing, and a condition on it is false.

## Example

Below is a functional example of a workflow in the `.awkfl` file format
([download](../examples/notify-on-status.awkfl)).

The diagram is generated from the file itself when the documentation is built, so it always matches the
specification and the content of the file.

```awkfl
--8<-- "examples/notify-on-status.awkfl"
```

```json
--8<-- "examples/notify-on-status.awkfl"
```
