from typing import Awaitable, Callable

import discord
from discord.ext import commands

from lib import database as db
from lib.items import ITEMS, pirate_token

# A handler runs the item's effect. It must respond to the interaction itself
# and return True if the item was used up, or False to keep it (eg. the effect
# was refused or had nothing to do).
UseHandler = Callable[[discord.ApplicationContext], Awaitable[bool]]

# item_id -> function that runs when a player uses that item.
# To make a new item usable, add its module under lib/items/ and list it here.
USE_HANDLERS: dict[str, UseHandler] = {
    "pirate_token": pirate_token.use,
}

# Command
async def owned_usable_items(ctx: discord.AutocompleteContext) -> list[discord.OptionChoice]:
    """Autocomplete: only items the user owns and that can be used."""
    user = ctx.interaction.user
    if user is None:
        return []

    typed = (ctx.value or "").casefold()
    choices = []

    for item_id, quantity in db.get_inventory(user.id).items():
        item = ITEMS.get(item_id)

        if item is None or item_id not in USE_HANDLERS:
            continue
        if typed and typed not in item.name.casefold():
            continue

        choices.append(discord.OptionChoice(f"{item.name} (x{quantity})", item_id))

    return choices[:25]  # Discord's limit


class Use(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @discord.slash_command(name="use", description="Use an item from your inventory")
    @discord.option(
        "item",
        str,
        description="The item to use",
        autocomplete=owned_usable_items,
    )
    async def use(self, ctx: discord.ApplicationContext, item: str):
        if item not in ITEMS:
            await ctx.respond("that item doesn't exist", ephemeral=True)
            return

        handler = USE_HANDLERS.get(item)
        if handler is None:
            await ctx.respond("you can't use that item", ephemeral=True)
            return

        if db.get_inventory(ctx.author.id).get(item, 0) < 1:
            await ctx.respond("you don't have that item", ephemeral=True)
            return

        consumed = await handler(ctx)

        if consumed:
            db.remove_item(ctx.author.id, item)

def setup(bot: commands.Bot):
    bot.add_cog(Use(bot))
