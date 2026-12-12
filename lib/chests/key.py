from lib import database as db
from lib.constants import Emojis, Images

import discord
import random
from discord.ui import DesignerView, Container, TextDisplay, Section, Thumbnail, Button, ActionRow

EMOJIS = [
    "🔓", "🔑", "🗝️", "🔐", "🔏",
    "✨", "💫", "🌟", "⚡", "💥",
    "🎉", "🎊", "🏆", "🎁", "💎",
    "🚪", "🪄", "🧩", "🔮", "📜",
    "⬆️", "🆕", "🛡️", "👑",
]

PIRATE_TOKEN_PRIZE = 999  # sentinel prize value meaning "give a Pirate Token"
REWARDS = [(100, 200), (200, 400), (400, 600), (777, 777), (PIRATE_TOKEN_PRIZE, PIRATE_TOKEN_PRIZE)]
WEIGHTS = [40, 28, 16, 9, 7]  # 777 = 9%, Pirate Token = 7%

WRONG_MESSAGES = [
    "can you read moron?",
    "better luck next time",
    "that's embarassing"
]

OPEN_LINES = [
    "snatched the loot",
    "had the fastest fingers in the west",
    "cracked the chest open",
    "opened the chest harder than your mom's ass",
]


class KeyView(DesignerView):
    def __init__(self):
        super().__init__(timeout=None)
        self.opened = False
        self.user: int | None = None
        self.prize = 0
        self.choices = random.sample(EMOJIS, 3)
        self.correct = random.choice(self.choices)
        self.add_item(self.build())

    async def wrong_choice(self, interaction: discord.Interaction):
        if not self.opened:
            await interaction.response.send_message(
                random.choice(WRONG_MESSAGES), ephemeral=True
            )

    async def correct_choice(self, interaction: discord.Interaction):
        if self.opened or not interaction.user:
            return

        self.opened = True
        self.user = interaction.user.id
        low, high = random.choices(REWARDS, weights=WEIGHTS, k=1)[0]
        self.prize = random.randint(low, high)

        if self.prize == PIRATE_TOKEN_PRIZE:
            db.add_item(self.user, "pirate_token")
        else:
            db.change_amount(self.user, self.prize, "wallet")

        self.clear_items()
        self.add_item(self.build())
        await interaction.response.edit_message(view=self)

    def build(self):
        if not self.opened:
            return Container(
                Section(
                    TextDisplay(
                        "# 🎁 A wild chest appeared!\n"
                        f"Quick, hit {self.correct} to bust it open before someone else does!\n"
                    ),
                    accessory=Thumbnail(Images.CLOSED_CHEST),
                ),
                ActionRow(*[self.make_button(c) for c in self.choices]),
            )

        if self.prize == PIRATE_TOKEN_PRIZE:
            text = (
                f"🏴‍☠️ **JACKPOT!** <@{self.user}> just pulled a **Pirate Token** out of the chest!\n"
                "They can now use this item to reset their cooldowns from all commands."
            )
            image = Images.PIRATE_TOKEN
        else:
            text = (
                f"<@{self.user}> {random.choice(OPEN_LINES)} and walked away with **{self.prize:,}** {Emojis.NERDBUCKS}\n"
            )
            image = Images.OPENED_CHEST

        return Container(
            Section(TextDisplay(f"# 💰 Chest Opened!\n{text}"), accessory=Thumbnail(image))
        )

    def make_button(self, choice: str):
        button = Button(style=discord.ButtonStyle.gray, emoji=choice)
        button.callback = self.correct_choice if choice == self.correct else self.wrong_choice
        return button
