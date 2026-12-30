import tempfile
import unittest
from pathlib import Path

from cryptography.fernet import Fernet

from guild_vault import GuildVault


class GuildVaultTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.vault_file = Path(self.temp_dir.name) / "secrets.json"
        self.vault = GuildVault(self.vault_file, Fernet.generate_key().decode("ascii"))

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_secret_round_trip_and_isolation(self) -> None:
        fingerprint = self.vault.set_secret(12345, "server-alpha-secret")
        self.assertEqual(self.vault.status(12345), fingerprint)
        self.assertEqual(self.vault.get_secret(12345), "server-alpha-secret")
        self.assertIsNone(self.vault.get_secret(67890))
        self.assertNotIn("server-alpha-secret", self.vault_file.read_text(encoding="utf-8"))

    def test_clear_secret(self) -> None:
        self.vault.set_secret(12345, "secret")
        self.assertTrue(self.vault.clear_secret(12345))
        self.assertFalse(self.vault.clear_secret(12345))
        self.assertIsNone(self.vault.get_secret(12345))


if __name__ == "__main__":
    unittest.main()
