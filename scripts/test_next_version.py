import unittest
from unittest.mock import patch

import next_version


class NextVersionTest(unittest.TestCase):
    def test_version_codes_and_bumps(self):
        self.assertEqual(next_version.bump((1, 2, 9), "patch"), (1, 2, 10))
        self.assertEqual(next_version.bump((1, 2, 9), "minor"), (1, 3, 0))
        self.assertEqual(next_version.bump((1, 2, 9), "major"), (2, 0, 0))
        self.assertEqual(next_version.outputs((1, 2, 10)), {
            "version": "1.2.10", "tag": "v1.2.10", "version_code": 1_021_000, "wear_version_code": 1_021_001,
        })

    def test_invalid_and_overflow_versions_are_rejected(self):
        for tag in ("v1.2", "v01.2.3", "v1.2.3;exit", "v0.0.0"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                next_version.outputs(next_version.parse_tag(tag))
        for version in ((1, 100, 0), (1, 0, 100), (2001, 0, 0)):
            with self.subTest(version=version), self.assertRaises(ValueError):
                next_version.outputs(version)

    def test_latest_uses_highest_numeric_tag(self):
        class Result:
            stdout = "v1.2.9 v1.2.10 v1.2.3-rc1"
        with patch("next_version.subprocess.run", return_value=Result()):
            self.assertEqual(next_version.latest(), (1, 2, 10))


if __name__ == "__main__":
    unittest.main()
