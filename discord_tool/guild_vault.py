import hashlib
import json
import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken


class GuildVault:
    def __init__(self, vault_file: str | Path, master_key: str | None = None):
        self.vault_file = Path(vault_file)
        self.vault_file.parent.mkdir(parents=True, exist_ok=True)
        raw_key = master_key or os.getenv("DISCORD_VAULT_KEY", "")
        if not raw_key:
            raise ValueError("DISCORD_VAULT_KEY is required")
        try:
            self.cipher = Fernet(raw_key.encode("utf-8"))
        except Exception as exc:
            raise ValueError("DISCORD_VAULT_KEY must be a valid Fernet base64 key") from exc
        self._records = self._load()

    def _load(self) -> dict:
        if not self.vault_file.exists():
            return {}
        try:
            payload = json.loads(self.vault_file.read_text(encoding="utf-8"))
            return payload if isinstance(payload, dict) else {}
        except json.JSONDecodeError:
            return {}

    def _save(self) -> None:
        temporary = self.vault_file.with_suffix(".tmp")
        temporary.write_text(json.dumps(self._records, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary, self.vault_file)

    @staticmethod
    def fingerprint(secret: str) -> str:
        digest = hashlib.sha256(secret.encode("utf-8")).hexdigest()
        return digest[:12].upper()

    def set_secret(self, guild_id: int | str, secret: str) -> str:
        secret = secret.strip()
        if not secret:
            raise ValueError("The key cannot be empty")
        encrypted = self.cipher.encrypt(secret.encode("utf-8")).decode("ascii")
        guild_key = str(guild_id)
        self._records[guild_key] = {
            "ciphertext": encrypted,
            "fingerprint": self.fingerprint(secret),
        }
        self._save()
        return self._records[guild_key]["fingerprint"]

    def get_secret(self, guild_id: int | str) -> str | None:
        record = self._records.get(str(guild_id))
        if not record:
            return None
        try:
            return self.cipher.decrypt(record["ciphertext"].encode("ascii")).decode("utf-8")
        except (InvalidToken, KeyError, UnicodeDecodeError):
            return None

    def status(self, guild_id: int | str) -> str | None:
        record = self._records.get(str(guild_id))
        return record.get("fingerprint") if record else None

    def clear_secret(self, guild_id: int | str) -> bool:
        removed = self._records.pop(str(guild_id), None)
        if removed is not None:
            self._save()
        return removed is not None
