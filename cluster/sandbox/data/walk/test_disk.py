from disk import disk_status


def test_plenty_of_room():
    assert disk_status(40) == "OK"


def test_exactly_80_is_a_warning():
    assert disk_status(80) == "WARNING"
