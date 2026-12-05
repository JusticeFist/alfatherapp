import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, patch

import play_publish


def args(**overrides):
    values = dict(command="promote", package="app.allfather", name="1.2.3", status="completed", notes="",
                  phone_code=1_020_300, phone_bundle=None, phone_mapping=None, wear=False, wear_code=None,
                  wear_bundle=None, wear_mapping=None)
    return SimpleNamespace(**(values | overrides))


class PlayPublishTest(unittest.TestCase):
    def test_promotes_only_a_completed_internal_release(self):
        edits = MagicMock()
        edits.insert.return_value.execute.return_value = {"id": "edit"}
        track = edits.tracks.return_value
        track.get.return_value.execute.return_value = {"releases": [{"status": "completed", "versionCodes": ["1020300"]}]}
        play_publish.publish(edits, args())
        self.assertEqual(track.update.call_args.kwargs["track"], "production")
        edits.commit.assert_called_once()

    def test_missing_or_draft_internal_release_never_updates_production(self):
        for releases in ([], [{"status": "draft", "versionCodes": ["1020300"]}],
                         [{"status": "completed", "versionCodes": ["1020301"]}]):
            with self.subTest(releases=releases):
                edits = MagicMock()
                edits.insert.return_value.execute.return_value = {"id": "edit"}
                edits.tracks.return_value.get.return_value.execute.return_value = {"releases": releases}
                with self.assertRaises(ValueError):
                    play_publish.publish(edits, args())
                edits.tracks.return_value.update.assert_not_called()
                edits.commit.assert_not_called()

    def test_missing_wear_release_aborts_before_any_track_update(self):
        edits = MagicMock()
        edits.insert.return_value.execute.return_value = {"id": "edit"}
        edits.tracks.return_value.get.return_value.execute.side_effect = [
            {"releases": [{"status": "completed", "versionCodes": ["1020300"]}]},
            {"releases": []},
        ]
        with self.assertRaises(ValueError):
            play_publish.publish(edits, args(wear=True, wear_code=1_020_301))
        edits.tracks.return_value.update.assert_not_called()
        edits.commit.assert_not_called()

    def test_upload_requires_mapping_and_aborts_on_code_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            bundle = Path(directory) / "phone.aab"
            mapping = Path(directory) / "mapping.txt"
            bundle.touch()
            edits = MagicMock()
            with self.assertRaises(ValueError):
                play_publish.publish(edits, args(command="upload", phone_bundle=str(bundle), phone_mapping=str(mapping)))
            edits.insert.assert_not_called()
            mapping.touch()
            edits.insert.return_value.execute.return_value = {"id": "edit"}
            edits.tracks.return_value.list.return_value.execute.return_value = {"tracks": []}
            with patch("play_publish.upload_bundle", side_effect=ValueError("version code mismatch")):
                with self.assertRaises(ValueError):
                    play_publish.publish(edits, args(command="upload", phone_bundle=str(bundle), phone_mapping=str(mapping)))
            edits.tracks.return_value.update.assert_not_called()
            edits.commit.assert_not_called()

    def test_internal_upload_retry_skips_already_committed_version(self):
        with tempfile.TemporaryDirectory() as directory:
            bundle, mapping = Path(directory) / "phone.aab", Path(directory) / "mapping.txt"
            bundle.touch()
            mapping.touch()
            edits = MagicMock()
            edits.insert.return_value.execute.return_value = {"id": "edit"}
            edits.tracks.return_value.list.return_value.execute.return_value = {
                "tracks": [{"track": "internal", "releases": [{"status": "completed", "versionCodes": ["1020300"]}]}],
            }
            with patch("play_publish.upload_bundle") as upload:
                play_publish.publish(edits, args(command="upload", phone_bundle=str(bundle), phone_mapping=str(mapping)))
                upload.assert_not_called()
            edits.tracks.return_value.update.assert_not_called()
            edits.commit.assert_not_called()

    def test_uploaded_bundle_must_match_expected_version_code(self):
        edits = MagicMock()
        edits.bundles.return_value.upload.return_value.execute.return_value = {"versionCode": 123}
        http = ModuleType("googleapiclient.http")
        http.MediaFileUpload = MagicMock()
        with patch.dict("sys.modules", {"googleapiclient": ModuleType("googleapiclient"), "googleapiclient.http": http}):
            with self.assertRaisesRegex(ValueError, "does not match"):
                play_publish.upload_bundle(edits, "app.allfather", "edit", "phone.aab", "mapping.txt", 456)
        edits.deobfuscationfiles.assert_not_called()


if __name__ == "__main__":
    unittest.main()
