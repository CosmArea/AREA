"""area_mobile.button_pressed fires once per press of its own workflow's Run button, in order."""

import uuid

from src.services.area_mobile import ButtonPressedEvent, presses
from src.workflows import current


def test_each_press_fires_once_in_order() -> None:
    workflow = uuid.uuid4()
    first = presses.press(workflow)
    second = presses.press(workflow)
    event = ButtonPressedEvent()

    with current.polling(workflow):
        assert event.poll()
        assert event.fetch_content() == {"pressed_at": first.isoformat()}
        assert event.poll()
        assert event.fetch_content() == {"pressed_at": second.isoformat()}
        assert not event.poll()


def test_a_press_only_starts_its_own_workflow() -> None:
    pressed, other = uuid.uuid4(), uuid.uuid4()
    presses.press(pressed)
    event = ButtonPressedEvent()

    with current.polling(other):
        assert not event.poll()
    assert not event.poll()  # outside the runner: no workflow, nothing fires
    with current.polling(pressed):
        assert event.poll()


def test_it_publishes_the_press_time() -> None:
    assert ButtonPressedEvent.published_keys() == {"pressed_at"}
