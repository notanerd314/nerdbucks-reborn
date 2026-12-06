from lib import database as db
from lib.emojis import NERDBUCKS

import discord
import random
from discord.ui import (
    DesignerView,
    Container,
    TextDisplay,
    Section,
    Thumbnail,
    Button,
    ActionRow
)

EMOJIS = [
    "🔓", "🔑", "🗝️", "🔐", "🔏",
    "✨", "💫", "🌟", "⚡", "💥",
    "🎉", "🎊", "🏆", "🎁", "💎",
    "🚪", "🪄", "🧩", "🔮", "📜",
    "⬆️", "🆕", "🔓", "🛡️", "👑"
]

REWARDS = [
    (100, 200),
    (200, 400),
    (400, 600),
    (777, 777),
    (999, 999),  # Pirate Token placeholder
]

WEIGHTS = [60, 25, 10, 3, 1.5]


class KeyView(DesignerView):
    def __init__(self):
        super().__init__(timeout=600)

        self.opened = False
        self.user: int | None = None
        self.prize = 0

        self.choices = random.sample(EMOJIS, 3)
        self.correct = random.choice(self.choices)

        self.add_item(self.build())

    async def wrong_choice(self, interaction: discord.Interaction):
        if self.opened:
            return

        await interaction.response.send_message(
            "you fucking dumbass that's the wrong emoji",
            ephemeral=True
        )

    async def correct_choice(self, interaction: discord.Interaction):
        if self.opened or not interaction.user:
            return

        self.opened = True
        self.user = interaction.user.id

        low, high = random.choices(
            REWARDS,
            weights=WEIGHTS,
            k=1
        )[0]

        self.prize = random.randint(low, high)

        if self.prize != 999:
            db.change_amount(
                self.user,
                self.prize,
                "wallet"
            )

        self.clear_items()
        self.add_item(self.build())

        await interaction.response.edit_message(view=self)

    def build(self):
        if self.opened:
            if self.prize == 999:
                return Container(
                    Section(
                        TextDisplay(
                            "# Chest Opened\n"
                            f"<@{self.user}> has found a **Pirate Token** from the Chest!\n"
                            f"They can now reset all of their cooldowns across commands!"
                        ),
                        accessory=Thumbnail("https://raw.githubusercontent.com/notanerd314/notanerd314/refs/heads/main/Nerdy%20Golden%20Sunburst%20Emblem.png")
                    )
                )
            else:
                return Container(
                    Section(
                        TextDisplay(
                            "# Chest Opened\n"
                            f"<@{self.user}> unlocked the chest and recieved {self.prize} {NERDBUCKS}\n"
                            f"Sorry mate, you were too late."
                        ),
                        accessory=Thumbnail("https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTlrKXizN3mYmm0RijV5anNBS3GmO_DrQ9V6dF6yIzhBOp9GB6n3RcGy6s&s=10")
                    )
                )

        container = Container(
            Section(
                TextDisplay(
                    "# A new chest has spawned!\n"
                    f"Click the {self.correct} icon to unlock the chest.\n"
                    "-# First come, first served"
                ),
                accessory=Thumbnail(
                    "https://media.printables.com/media/prints/"
                    "df12365e-3162-41da-aed4-3cd905d492b6/images/"
                    "14424305_89234169-7133-4332-8e84-01706bd77bcd_"
                    "d30f2614-8bdc-4565-a66f-c2618edc268a/"
                    "thumbs/inside/1280x960/jpeg/"
                    "fortnite-all-treasure-chest-loot-rewards-explained.webp"
                )
            ),
            ActionRow(
                *[
                    self.make_button(choice)
                    for choice in self.choices
                ]
            )
        )

        return container

    def make_button(self, choice: str):
        button = Button(
            style=discord.ButtonStyle.gray,
            emoji=choice
        )

        if choice == self.correct:
            button.callback = self.correct_choice
        else:
            button.callback = self.wrong_choice

        return button
