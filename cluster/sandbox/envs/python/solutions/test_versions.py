from versions import newest


def test_ten_is_newer_than_nine():
    assert newest(["1.9.7", "1.10.0"]) == "1.10.0"
