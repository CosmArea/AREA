# Workflows

## Workflow creation

Workflows are created through systems of connected *nodes*. These nodes come in three different types,
which are represented as follows:

```mermaid
flowchart LR
    control(("Control")):::control
    transform{"Transform"}:::transform
    reaction("Reaction"):::reaction
    control ~~~ transform ~~~ reaction

    classDef control fill:#ffc9c9,stroke:#1e1e1e,color:#1e1e1e
    classDef transform fill:#b2f2bb,stroke:#1e1e1e,color:#1e1e1e
    classDef reaction fill:#ffec99,stroke:#1e1e1e,color:#1e1e1e
```

Every node (bar some exceptions, mentioned below) has an *input* and an *output*, which are used to
automate the workflows.

!!! important
    These inputs and outputs are always formatted as JSON.

### Control nodes

Control nodes are used to *control* the flow from one node to another. They exist only to the workflow:
no internal or external state can be modified with them. They are responsible for starting and ending
your workflow, as well as creating branching behaviour. The three control nodes are:

- **Start**: starts the workflow; the only node that doesn't have an *input*.
- **End**: ends the workflow; the only node that doesn't have an *output*.
- **If**: allows for branching behaviour.

### Transform nodes

Transform nodes are used to *change* or *transform* inputs. If a reaction node expects its input to be
formatted in a specific way, you can use a transform node to make your output fit the reaction node's
expected input format.

These transformations use [JSONata](https://jsonata.org/), which allows computationally powerful
formatting of any input.

### Reaction nodes

Reaction nodes provide the main functionality of AREA workflows. They only modify external state, by
communicating with the supported external APIs.

### Example

Below is an example workflow, to give a clearer understanding of what a workflow can look like. The
yellow notes show the data each node outputs.

```mermaid
flowchart LR
    subscribe(("User<br/>Subscribe")):::control
    start("Start transaction"):::reaction
    attempt{"+1 to<br/>attempt"}:::transform
    confirm("Confirm transaction"):::reaction
    check(("If")):::control
    done(("End")):::control
    restart("Restart<br/>transaction"):::reaction

    subscribe --> start --> attempt --> confirm --> check
    check -->|"Success or 3 attempts"| done
    check -->|"Transaction failed"| restart
    restart --> attempt

    subscribeData["user_id: string"]:::data
    startData["user_id: string<br/>transaction_id: string"]:::data
    attemptData["user_id: string<br/>transaction_id: string<br/>attempt: number"]:::data
    subscribe -.- subscribeData
    start -.- startData
    attempt -.- attemptData

    classDef control fill:#ffc9c9,stroke:#1e1e1e,color:#1e1e1e
    classDef transform fill:#b2f2bb,stroke:#1e1e1e,color:#1e1e1e
    classDef reaction fill:#ffec99,stroke:#1e1e1e,color:#1e1e1e
    classDef data fill:#ffdf6b,stroke:#ffdf6b,color:#1e1e1e
```

## Workflow data

The previous section documented how to build automations with AREA workflows, but not the setup
surrounding them. In addition to the nodes above, workflows also have *variables*. These variables are
workflow-wide (they can be used by any node), which makes them useful for shared data or secrets.

Variables are separated into two distinct categories: *data* and *secrets*.

### Data variables

Data variables are stored as plain JSON, and may be accessed in any transform node using
`$data.<variable name>`, where `<variable name>` is the name of the defined variable. If the specified
variable name is not defined, the workflow is immediately considered ill-formed and will never run
(ill-formed workflows are marked in red and reported as errors until they are fixed).

These variables *cannot* be set at runtime, as this would make it possible to have ill-formed workflows
that are only reported as ill-formed during execution.

### Secret variables

Secret variables are stored as plain text. The stored text, however, is never the secret itself: it is a
path to the secret stored on the platform. This lets you export a workflow to third parties without
worrying about leaking any passwords, since the secret isn't stored *in* the workflow.

For example: `GOOGLE_API_KEY: "/api_keys/google"`.

When the workflow executes, the API key is automatically fetched from the platform's secret storage and
replaces the variable. Nodes can then access the secret using `$secrets.<variable name>`, where
`<variable name>` is the secret's name (such as `GOOGLE_API_KEY` in the previous example).

Much like data variables, setting a secret variable to an undefined path makes the workflow ill-formed,
so it will not run.

Furthermore, the workflow overview shows exactly which workflows use which secrets, which helps when
carrying out security audits.

## Workflow format

Workflows are stored internally as AREA Workflow (`.awkfl`) files. This is a custom, human-readable file
format. Being human-readable lets people import and export workflows, modify them without the web or
mobile client, and even create workflows automatically.

The exact format of the file is documented in [Workflow file format](awkfl-specification.md).
