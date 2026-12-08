from lib import database as db
import lib.constants as constants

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

REWARDS = [(100, 200), (200, 400), (400, 600), (777, 777), (999, 999)]  # 999 = Pirate Token
WEIGHTS = [60, 25, 10, 3, 1.5]

WRONG_MESSAGES = [
    "you fucking dumbass that's the wrong emoji",
    "nope. wrong key. the chest is laughing at you 💀",
    "bruh. even a blind raccoon would've picked right",
    "wrong! the chest didn't even budge 🪦",
    "that's not it chief. try reading next time",
]

OPEN_LINES = [
    "snatched the loot before anyone could blink",
    "had the fastest fingers in the west",
    "cracked it open like a pro",
    "wasn't even sweating",
]

CLOSED_IMG = (
    "https://media.printables.com/media/prints/"
    "df12365e-3162-41da-aed4-3cd905d492b6/images/"
    "14424305_89234169-7133-4332-8e84-01706bd77bcd_"
    "d30f2614-8bdc-4565-a66f-c2618edc268a/"
    "thumbs/inside/1280x960/jpeg/"
    "fortnite-all-treasure-chest-loot-rewards-explained.webp"
)
OPENED_IMG = "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTlrKXizN3mYmm0RijV5anNBS3GmO_DrQ9V6dF6yIzhBOp9GB6n3RcGy6s&s=10"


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

        if self.prize != 999:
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
                        f"Quick, hit the {self.correct} to bust it open before someone else does!\n"
                        "-# First come, first served. No mercy."
                    ),
                    accessory=Thumbnail(CLOSED_IMG),
                ),
                ActionRow(*[self.make_button(c) for c in self.choices]),
            )

        if self.prize == 999:
            text = (
                f"🏴‍☠️ **JACKPOT!** <@{self.user}> just pulled a **Pirate Token** out of the chest!\n"
                "All of their cooldowns are reset. Absolute legend."
            )
            image = constants.PIRATE_TOKEN
        else:
            text = (
                f"<@{self.user}> {random.choice(OPEN_LINES)} and walked away with **{self.prize:,}** {constants.NERDBUCKS}\n"
                "-# Too slow, everyone else. Better luck next chest."
            )
            image = OPENED_IMG

        return Container(
            Section(TextDisplay(f"# 💰 Chest Opened!\n{text}"), accessory=Thumbnail(image))
        )

    def make_button(self, choice: str):
        button = Button(style=discord.ButtonStyle.gray, emoji=choice)
        button.callback = self.correct_choice if choice == self.correct else self.wrong_choice
        return button
