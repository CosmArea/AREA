# Workflow engine

This part of the workflow documentation
specifies how the backend's workflow engine
works, how one may use it, and how one
may extend or add custom behaviour to it.

!!! note
    The workflow engine module (located
    [here](server/src/workflows)) should
    always remain generic / devoid of project-
    specific content.

## Using the engine

Below is a very simplified way of using
the workflow engine.

```python
def main() -> None:
    # load workflow
    with open("workflow.awkfl", "rt") as file:
        workflow = Workflow.from_file(file)

    # optional: you can dynamically create workflows and save them to files
    workflow.to_file("workflow.out.awkfl")

    # run engine loop:
    while True:
        time.sleep(0.1)  # limit a bit so CPU doesn't explode

        # only execute workflow when it should
        if workflow.poll_start() is not None:
            workflow.execute()
```

## Extending the engine

This section is for adding more functionality
to the existing workflow engine.

### Adding Events (Actions)

Events are made of two primary components: the
`poll()` function, as well as the `fetch_content`
function.

A working example can be found in the following
code block:

```python
# Define your custom event
class CustomEvent(WorkflowEvent):
    # Events may carry internal state
    def __init__(self) -> None:
        self._poll_count = 0

    def poll(self, config: Any | None = None) -> bool:
        self._poll_count += 1  # internal state data only in poll()
        return self._poll_count % 10 == 0  # run event every 10th poll

    def fetch_content(self, config: Any | None = None) -> Any | None:
        return {
            "name": "John Doe",
            "date": "12th of November, 2026",
            "signature": config.get("signature", "1234"),
        }


# Register custom event in engine
WORKFLOW_EVENTS["custom-event"] = CustomEvent()
```

The `poll()` function determines whether workflows
that trigger with the event should get triggered
or not. It will automatically be run in parallel,
and may use internal state (which will be local
to each workflow).

The `fetch_content()` function is the function
responsible for retrieving the actual information
that the event should produce. This may involve
complex external API calls, but it may also just
return a response cached from the `poll()` function.

### Adding Reactions

Reactions are considerably
simpler than events, since
they can be essentially reduced
to a single function call:

```python
# Define your custom reaction
class CustomReaction(WorkflowReaction):
    # will be called every time the reaction
    # gets executed in a workflow:
    def execute(self, data: Any | None, config: Any | None = None) -> Any | None:
        print(data)
        return data


# Register custom reaction in engine
WORKFLOW_REACTIONS["custom-reaction"] = CustomReaction()
```
