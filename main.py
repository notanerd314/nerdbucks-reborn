import discord
from discord.ext import commands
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
PREFIX = "!"  # developer commands: !dev reload, !dev migrate, !dev reset-cooldowns
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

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


# Developer commands (prefix, owner only). They work in any channel or DM.
async def owner_only(ctx: commands.Context) -> bool:
    if ctx.author.id == OWNER:
        return True

    await ctx.send("return to this command if youre a dev")
    return False


@bot.group(name="dev", invoke_without_command=True)
async def dev(ctx: commands.Context):
    if not await owner_only(ctx):
        return

    await ctx.send("subcommands: `reload`, `migrate`, `reset-cooldowns`")


@dev.command(name="reload")
async def dev_reload(ctx: commands.Context):
    if not await owner_only(ctx):
        return

    try:
        reload_all()
    except Exception as e:
        print(f"✗ Reload failed: {e}")
        await ctx.send(f"Reload failed: `{type(e).__name__}: {e}`")
        return

    await ctx.send("Libraries and cogs reloaded.")


@dev.command(name="migrate")
async def dev_migrate(ctx: commands.Context):
    if not await owner_only(ctx):
        return

    try:
        db.migrate()
    except Exception as e:
        print(f"✗ Migration failed: {e}")
        await ctx.send(f"Migration failed: `{type(e).__name__}: {e}`")
        return

    await ctx.send("database migrations completed.")


@dev.command(name="reset-cooldowns")
async def dev_reset_cooldowns(ctx: commands.Context):
    if not await owner_only(ctx):
        return

    try:
        with db._conn:
            db._conn.execute("DELETE FROM cooldowns")
    except Exception as e:
        print(f"✗ Cooldown reset failed: {e}")
        await ctx.send(f"Cooldown reset failed: `{type(e).__name__}: {e}`")
        return

    await ctx.send("successfully reset all cooldowns.")


@bot.event
async def on_command_error(ctx: commands.Context, error: commands.CommandError):
    # Ignore other "!something" messages that aren't ours.
    if isinstance(error, commands.CommandNotFound):
        return

    raise error


# Load cogs
reload_cogs()

# Run bot
bot.run(os.getenv("TOKEN"))