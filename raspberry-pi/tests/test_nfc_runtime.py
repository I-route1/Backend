import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nfc_runtime import CardPresence, load_dotenv


class CardPresenceTest(unittest.TestCase):
    def events(self, samples):
        gate = CardPresence()
        return [uid for now, uid in samples if gate.accept(uid, now)]

    def test_holding_card_does_not_toggle_attendance_after_three_seconds(self):
        self.assertEqual(self.events([(0, "A"), (1, "A"), (4, "A"), (60, "A")]), ["A"])

    def test_brief_reader_dropout_does_not_generate_second_event(self):
        samples = [(0, "A"), (5, "A"), (5.5, None), (5.6, "A"), (8, "A")]
        self.assertEqual(self.events(samples), ["A"])

    def test_card_can_be_tapped_again_after_removal(self):
        self.assertEqual(self.events([(0, "A"), (1, None), (4, "A")]), ["A", "A"])

    def test_quick_retap_and_alternating_cards_do_not_bypass_cooldown(self):
        samples = [(0, "A"), (1, None), (1.1, "A"), (1.2, "B"), (1.3, "A"),
                   (3, None), (4, "A")]
        self.assertEqual(self.events(samples), ["A", "B", "A"])


class ConfigurationTest(unittest.TestCase):
    def test_standalone_configuration_preserves_existing_environment(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"NFC_USERNAME": "existing"}, clear=True):
            path = Path(directory) / ".env"
            path.write_text('# example\nNFC_USERNAME=file\nNFC_PASSWORD="test-only"\nNFC_CS_GPIO=5\n', encoding="utf-8")
            load_dotenv(path)
            self.assertEqual(os.environ["NFC_USERNAME"], "existing")
            self.assertEqual(os.environ["NFC_PASSWORD"], "test-only")
            self.assertEqual(os.environ["NFC_CS_GPIO"], "5")


if __name__ == "__main__":
    unittest.main()
