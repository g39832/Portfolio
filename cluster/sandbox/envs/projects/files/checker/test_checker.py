import unittest

import checker


class Tests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(checker.parse_services("a=http://a/?x=1 b=http://b/"), {"a": "http://a/?x=1", "b": "http://b/"})

    def test_nobody_home(self):
        up, _ = checker.check("http://127.0.0.1:1/", timeout=1)
        self.assertFalse(up)

    def test_not_a_url(self):
        up, _ = checker.check("nonsense")
        self.assertFalse(up)


if __name__ == "__main__":
    unittest.main()
