import discord
from discord.ext import commands
from discord.ui import (
    DesignerView,
    Container,
    TextDisplay,
    Separator,
    ActionRow,
    button,
)

from lib import database as db
from lib.items import ITEMS


class InventoryViewActions(ActionRow):
    def __init__(self, view: "InventoryView"):
        super().__init__()
        self.inventory_view = view

    @button(label="Refresh", style=discord.ButtonStyle.secondary)
    async def refresh(self, _button, interaction: discord.Interaction):
        del _button
        view = self.inventory_view

        if (
            interaction.user is None
            or interaction.user.id != view.interaction_owner_id
        ):
            await interaction.response.send_message(
                "who the fuck do you think you are?",
                ephemeral=True,
            )
            return

        await view.refresh(interaction)


class InventoryView(DesignerView):
    def __init__(
        self,
        interaction_owner_id: int,
        user_id: int,
        display_name: str,
        items: dict[str, int],
    ):
        super().__init__(timeout=180.0)

        self.interaction_owner_id = interaction_owner_id
        self.user_id = user_id
        self.display_name = display_name

        self.add_item(self.build(items))
        self.add_item(InventoryViewActions(self))

    def build(self, items: dict[str, int]) -> Container:
        lines = []
        for item_id, quantity in items.items():
            item = ITEMS.get(item_id)
            if item is None:
                continue  # item was removed from lib/items.py
            lines.append(
                f"{item.emoji} **{item.name}** x{quantity}\n-# {item.description}"
            )

        body = "\n".join(lines) if lines else "Nothing here yet."

        return Container(
            TextDisplay(f"# {self.display_name}'s Inventory"),
            Separator(),
            TextDisplay(body),
        )

    async def refresh(self, interaction: discord.Interaction):
        new_view = InventoryView(
            interaction_owner_id=self.interaction_owner_id,
            user_id=self.user_id,
            display_name=self.display_name,
            items=db.get_inventory(self.user_id),
        )

        await interaction.response.edit_message(view=new_view)


class Inventory(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @discord.slash_command(
        name="inventory",
        description="Check your or another user's items",
    )
    @discord.option(
        "user",
        discord.User,
        required=False,
        description="The user to check the inventory of",
    )
    async def inventory(
        self,
        ctx: discord.ApplicationContext,
        user: discord.User | None = None,
    ):
        target = user or ctx.author

        await ctx.respond(
            view=InventoryView(
                interaction_owner_id=ctx.author.id,
                user_id=target.id,
                display_name=target.display_name,
                items=db.get_inventory(target.id),
            )
        )


def setup(bot: commands.Bot):
    bot.add_cog(Inventory(bot))
