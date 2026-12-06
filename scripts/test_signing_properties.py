import unittest

from signing_properties import properties


class SigningPropertiesTest(unittest.TestCase):
    def test_java_special_characters_and_unicode_are_escaped(self):
        self.assertEqual(properties(" #:\\\n", "a", "\U0001f600"),
                         "storeFile=upload.jks\nstorePassword=\\u0020\\u0023\\u003a\\u005c\\u000a\n"
                         "keyAlias=\\u0061\nkeyPassword=\\ud83d\\ude00\n")


if __name__ == "__main__":
    unittest.main()
