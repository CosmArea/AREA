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

A very simple working example can be found
in the following code block:

```python
# Define your custom event
class CustomEvent(WorkflowEvent):
    # Events may carry internal state
    def __init__(self) -> None:
        self._poll_count = 0

    def poll(self) -> bool:
        self._poll_count += 1
        return self._poll_count % 10 == 0  # run event every 10th poll

    def fetch_content(self) -> Any | None:
        return {
            "name": "John Doe",
            "date": "12th of November, 2026",
            "signature": config.get("signature", "1234"),
        }


# Register custom event in engine
WORKFLOW_EVENTS["custom-event"] = CustomEvent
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

#### Making the Event configurable

The example above triggers workflows every
10th iteration, which is a very arbitrary value.
So let's clean our custom event up by making it
configurable!

```python
class CustomEvent(WorkflowEvent):
    def __init__(self) -> None:
        self._poll_count = 0
        self._poll_max = 10  # add state to class

    def poll(self) -> bool:
        self._poll_count += 1
        # update condition to use _poll_max
        return self._poll_count % self._poll_max == 0

    # make it configurable by the end-user
    def set_config(self, config: dict[str, Any]) -> None:
        self._poll_max = config["poll_max"]
```

Users may now configure the event setting the `poll_max` field
under the `config` object in the workflow file.

#### Making the Event's configuration safe

The new configuration is great if the user knows about it and
doesn't intend to break anything, but what if `poll_max` is
missing or the value has an unexpected type?

That's where `pydantic` and their type models come into play:
```python
# Define the format of your config:
from pydantic import BaseModel


class CustomEventConfig(BaseModel):
    poll_max: int


# specify the format of your config as a class generic:
class CustomEvent(WorkflowEvent[CustomEventConfig]):
    # update your `set_config`
    def set_config(self, config: CustomEventConfig) -> None:
        self._poll_max = config.poll_max

    # add method that specifies the type of your config (required)
    @classmethod
    def config_type(cls):
        return CustomEventConfig
```

This will make the workflow engine automatically parse and validate
the user configuration, guaranteeing it is valid at runtime, as well
as letting the user immediately know when the expected config format
is wrong.

#### Declaring the published keys

Declare the keys that `fetch_content()` returns. A workflow that reads another key right after this
event is then refused when it is saved:

```python
class CustomEvent(WorkflowEvent[CustomEventConfig]):
    ...

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"name", "date", "signature"})
```

Reactions declare the keys that `execute()` returns in the same way. Without this method, nothing is
checked.

#### Naming it for the users

The clients list every type from `GET /about.json` (see [Service discovery](../architecture/service-discovery.md)),
so each registered event and reaction gives a name and one sentence. A test fails when one is missing:

```python
class CustomEvent(WorkflowEvent[CustomEventConfig]):
    name = "Custom thing happened"
    description = "Starts the workflow when the custom thing happens."
```

#### Giving each event an identity

If the service can hand the same event over twice (a message delivered again, an issue listed at every
poll), return its identity from `event_key()`. The runner stores it and never runs the workflow twice for
the same key, even after a restart:

```python
class CustomEvent(WorkflowEvent[CustomEventConfig]):
    ...

    def event_key(self) -> str | None:
        # The service's own id when it has one, else hash_event_key() of the fields that make the
        # event unique (src/runner/dedup.py).
        return str(self._pending["id"])
```

It is called after a `poll()` that returned `True`, before `fetch_content()`. When the key was already
handled, `fetch_content()` is not called, so the next `poll()` that returns `True` must replace the event.
Without this method (a timer tick, which cannot happen twice), nothing is stored. See
[Event deduplication](../architecture/event-deduplication.md).

### Adding Reactions

Reactions are considerably  simpler than events, since
they can be essentially reduced to a single method:

```python
# Define your custom reaction
class CustomReaction(WorkflowReaction):
    # will be called every time the reaction
    # gets executed in a workflow
    def execute(self, data: Any | None) -> Any | None:
        print(data)
        return data

# Register custom reaction in engine
WORKFLOW_REACTIONS["custom-reaction"] = CustomReaction
```

The reaction node in the workflow will then produce an output
with a value equal to what the execute function returns.

#### Making the Reaction configurable

Just like events, users may also want / need to add
specific configuration to reactions. As such, one may
add state to their custom reaction:

```python
class CustomReaction(WorkflowReaction):
    def __init__(self) -> None:
      self._prefix = "data:"  # introduce state
  
    def execute(self, data: Any | None) -> Any | None:
        print(f"{self._prefix + ' ' if self._prefix else ''}{data}")
        return data
    
    def set_config(self, config: dict[str, Any]) -> None:
        self._prefix = config["prefix"]
```

#### Making the Reaction's configuration safe

This, however, introduces the same type-safety concern
the events had, in their untyped form. As such, one may add
a format to their config in the following way:

```python
from pydantic import BaseModel
class CustomReactionConfig(BaseModel)
    prefix: str

# add config format to class generic parameter
class CustomReaction(WorkflowReaction[CustomReactionConfig]):
    # update `set_config` method:
    def set_config(self, config: CustomReactionConfig) -> None:
        self._prefix = config.prefix
    
    # define config type (required)
    @classmethod
    def config_type(cls):
        return CustomReactionConfig
```
