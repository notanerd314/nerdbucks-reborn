import lib.database as db
from lib.constants import Images
import discord
from discord.ui import (
    DesignerView,
    Container,
    Section,
    TextDisplay,
    Thumbnail
)

async def use(ctx: discord.ApplicationContext) -> bool:
    user_id = ctx.author.id

    try:
        db.reset_all_cooldowns(user_id)
    except Exception:
        await ctx.respond("something wrong occurred, i dont know what occurred but something wrong occurred.", ephemeral=True)
        return False

    view = DesignerView(
        Container(
            Section(
                TextDisplay(
                    "## Activated Pirate Token\n"
                    "All cooldowns across commands are **resetted**.\n"
                    "I'm not lying, check it for yourself."
                ),
                accessory=Thumbnail(Images.PIRATE_TOKEN),
            )
        ),
        timeout=None
    )

    await ctx.respond(view=view)
    return True