import os
import sys
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

from guild_vault import GuildVault


class KeyModal(discord.ui.Modal, title="مفتاح هذا السيرفر"):
    secret = discord.ui.TextInput(
        label="مفتاح تسجيل الدخول",
        placeholder="أدخل المفتاح الخاص بهذا الخادم",
        required=True,
        max_length=2048,
    )

    def __init__(self, vault: GuildVault):
        super().__init__()
        self.vault = vault

    async def on_submit(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("هذا الأمر يعمل داخل السيرفرات فقط.", ephemeral=True)
            return
        secret_value = str(self.secret.value or "").strip()
        if not secret_value:
            await interaction.response.send_message("المفتاح فارغ.", ephemeral=True)
            return
        fingerprint = self.vault.set_secret(guild.id, secret_value)
        await interaction.response.send_message(
            f"تم حفظ مفتاح السيرفر المشفر.\nالبصمة: `{fingerprint}`",
            ephemeral=True,
        )


class GuildKeyCommands(commands.Cog):
    def __init__(self, bot: commands.Bot, vault: GuildVault):
        self.bot = bot
        self.vault = vault

    guild_key = app_commands.Group(
        name="guild-key",
        description="إدارة مفتاح تسجيل الدخول الخاص بهذا السيرفر",
    )

    @guild_key.command(name="set", description="حفظ مفتاح مشفر لهذا السيرفر")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.guild_only()
    async def set_key(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(KeyModal(self.vault))

    @guild_key.command(name="status", description="عرض حالة وموقع بصمة المفتاح")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.guild_only()
    async def key_status(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("هذا الأمر يعمل داخل السيرفرات فقط.", ephemeral=True)
            return
        fingerprint = self.vault.status(guild.id)
        if fingerprint:
            await interaction.response.send_message(
                f"مفتاح السيرفر محفوظ.\nالبصمة: `{fingerprint}`",
                ephemeral=True,
            )
        else:
            await interaction.response.send_message("لا يوجد مفتاح محفوظ لهذا السيرفر.", ephemeral=True)

    @guild_key.command(name="clear", description="حذف مفتاح هذا السيرفر")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.guild_only()
    async def clear_key(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("هذا الأمر يعمل داخل السيرفرات فقط.", ephemeral=True)
            return
        removed = self.vault.clear_secret(guild.id)
        message = "تم حذف مفتاح السيرفر." if removed else "لا يوجد مفتاح للحذف."
        await interaction.response.send_message(message, ephemeral=True)

    @app_commands.command(name="ping", description="تحقق من اتصال البوت")
    async def ping(self, interaction: discord.Interaction) -> None:
        latency = round(self.bot.latency * 1000)
        await interaction.response.send_message(f"البوت متصل. زمن الاستجابة: {latency} ms", ephemeral=True)


class DiscordToolBot(commands.Bot):
    def __init__(self, vault: GuildVault):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)
        self.vault = vault

    async def setup_hook(self) -> None:
        await self.add_cog(GuildKeyCommands(self, self.vault))
        await self.tree.sync()

    async def on_ready(self) -> None:
        print(f"Discord bot logged in as {self.user}")


def generate_vault_key() -> str:
    from cryptography.fernet import Fernet

    return Fernet.generate_key().decode("ascii")


def main() -> int:
    token = os.getenv("DISCORD_BOT_TOKEN", "").strip()
    if not token:
        print("DISCORD_BOT_TOKEN is missing. Copy .env.example to .env.", file=sys.stderr)
        return 2
    try:
        vault_path = Path(os.getenv("DISCORD_VAULT_FILE", BASE_DIR / "data" / "guild_secrets.json"))
        vault = GuildVault(vault_path)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        print("Generate a key with:", file=sys.stderr)
        print("python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"", file=sys.stderr)
        return 2
    bot = DiscordToolBot(vault)
    bot.run(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
