from services.atlas_ai.stream import EVENT


def test_event_name():
    assert EVENT == "token"
