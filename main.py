import discord
import os
import importlib
import sys

from lib import database as db
from dotenv import load_dotenv

# Setup
load_dotenv()

OWNER = int(os.getenv("OWNER", "0"))

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Bot(intents=intents)

# Bot loader
def get_extensions():
    return [
        os.path.join(root, file)[:-3].replace(os.sep, ".")
        for root, _, files in os.walk("cogs")
        for file in files
        if file.endswith(".py") and not file.startswith("_")
    ]

def reload_lib():
    modules = sorted(
        [
            name for name in sys.modules
            if name.startswith("lib.")
            and name != "lib.database"
        ],
        key=lambda name: name.count("."),
    )

    for name in modules:
        importlib.reload(sys.modules[name])
        print(f"↻ Reloaded {name}")

def reload_cogs():
    for extension in get_extensions():
        try:
            if extension in bot.extensions:
                bot.reload_extension(extension)
                print(f"↻ Reloaded {extension}")
            else:
                bot.load_extension(extension)
                print(f"+ Loaded {extension}")
        except Exception as e:
            print(f"✗ {extension}: {e}")
            raise


def reload_all():
    print("--- Reloading libraries ---")
    reload_lib()

    print("--- Reloading cogs ---")
    reload_cogs()


# Developer command group
dev = discord.SlashCommandGroup("dev", "Developer commands")

@dev.command(name="reload", description="Reload bot libraries and cogs")
async def dev_reload(ctx: discord.ApplicationContext):
    if ctx.author.id != OWNER:
        await ctx.respond("return to this command if youre a dev", ephemeral=True)
        return

    await ctx.defer(ephemeral=True)

    try:
        reload_all()
    except Exception as e:
        print(f"✗ Reload failed: {e}")
        await ctx.followup.send(
            f"Reload failed: `{type(e).__name__}: {e}`",
            ephemeral=True,
        )
        return

    await ctx.followup.send("Libraries and cogs reloaded.", ephemeral=True)


@dev.command(name="migrate", description="Run database migrations")
async def dev_migrate(ctx: discord.ApplicationContext):
    if ctx.author.id != OWNER:
        await ctx.respond("return to this command if youre a dev", ephemeral=True)
        return

    await ctx.defer(ephemeral=True)

    try:
        db.migrate()
    except Exception as e:
        print(f"✗ Migration failed: {e}")
        await ctx.followup.send(
            f"Migration failed: `{type(e).__name__}: {e}`",
            ephemeral=True,
        )
        return

    await ctx.followup.send("database migrations completed.", ephemeral=True)


@dev.command(name="reset-cooldowns")
async def dev_reset_cooldowns(ctx: discord.ApplicationContext):
    if ctx.author.id != OWNER:
        await ctx.respond(
            "return to this command if youre a dev",
            ephemeral=True,
        )
        return

    await ctx.defer(ephemeral=True)

    try:
        with db._conn:
            db._conn.execute("DELETE FROM cooldowns")
    except Exception as e:
        print(f"✗ Cooldown reset failed: {e}")
        await ctx.followup.send(
            f"Cooldown reset failed: `{type(e).__name__}: {e}`",
            ephemeral=True,
        )
        return

    await ctx.followup.send(
        "successfully reset all cooldowns.",
        ephemeral=True,
    )


bot.add_application_command(dev)


# Load cogs
reload_cogs()

# Run bot
bot.run(os.getenv("TOKEN"))