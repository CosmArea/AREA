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
---
config:
  layout: dagre
---
flowchart LR
    user_subscribe(("User<br>Subscribe")):::control e1@--> start_transaction["Start Transaction"]:::reaction
    start_transaction e2@--> add_to_attempt["+1<br>to attempt"]
    add_to_attempt e3@--> confirm_transaction["Confirm<br>Transaction"]:::reaction
    confirm_transaction e4@--> if(("If")):::control
    if e5@-->|failure| restart_transaction["Restart<br>Transaction"]:::reaction
    restart_transaction e6@--> add_to_attempt
    if e7@-->|success<br>or<br>3 attempts| flow_end(("End")):::control

    add_to_attempt@{ shape: decision }

    classDef control fill:#FFCDD2
    classDef reaction fill:#FFF9C4
    style add_to_attempt fill:#C8E6C9

    e1@{ step: 1 }
    e2@{ step: 2 }
    e3@{ step: 3 }
    e4@{ step: 4 }
    e5@{ step: 5 }
    e6@{ step: 6 }
```

!!! warning
    The loop back to `+1 to attempt` illustrates the idea of a retry, but the engine refuses loops
    when a workflow is loaded (see [Validation](awkfl-specification.md#validation)).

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
