import asyncio
import random

import discord
from lib.emojis import NERDBUCKS
from discord.ui import (
    ActionRow,
    Button,
    Container,
    DesignerView,
    InputText,
    Modal,
    Separator,
    TextDisplay,
)


CODE_LENGTH = 4
DIGITS = "123456"
MAX_ATTEMPTS = 8

# Pay for cracking the code on attempt 1, 2, 3, ...
PAY_BY_ATTEMPT = [550, 520, 480, 440, 380, 320, 250, 180]
FAIL_PAY = 50


def generate_code() -> str:
    """Random code where every digit is different."""
    return "".join(random.sample(DIGITS, CODE_LENGTH))


def score_guess(code: str, guess: str) -> tuple[int, int]:
    """Return (right digit + right spot, right digit + wrong spot)."""
    exact = sum(c == g for c, g in zip(code, guess))
    misplaced = len(set(code) & set(guess)) - exact
    return exact, misplaced


def format_feedback(exact: int, misplaced: int) -> str:
    empty = CODE_LENGTH - exact - misplaced
    return "🟩" * exact + "🟨" * misplaced + "⬛" * empty


class CodeBreakerView(DesignerView):
    def __init__(self, ctx: discord.ApplicationContext):
        super().__init__(timeout=300)
        self.ctx = ctx
        self.code = generate_code()
        self.history: list[tuple[str, int, int]] = []
        self.pay = 0
        self.finished = False
        self.status = "Open the guess form to make your first attempt."
        self.result: asyncio.Future[int | None] = (
            asyncio.get_running_loop().create_future()
        )
        self.add_item(self.build())

    def build(self) -> Container:
        attempts = len(self.history)
        history = "\n".join(
            f"`{i}.` `{' '.join(guess)}`  {format_feedback(exact, misplaced)}"
            for i, (guess, exact, misplaced) in enumerate(self.history, start=1)
        ) or "*No attempts yet.*"

        container = Container(
            TextDisplay(
                "# Code Breaker\n"
                "Phonk Industries is cracking a vault. The code is "
                f"**{CODE_LENGTH} different digits** from **{DIGITS[0]} to {DIGITS[-1]}**.\n"
                "🟩 right digit, right spot\n"
                "🟨 right digit, wrong spot\n"
                "-# Squares are not in order, so they don't say which digit is which.\n"
                f"**Attempts:** {attempts}/{MAX_ATTEMPTS}"
            ),
            Separator(),
            TextDisplay(history),
            Separator(),
            TextDisplay(self.status),
        )

        if not self.finished:
            guess_button = Button(
                label="Guess",
                style=discord.ButtonStyle.secondary,
            )
            guess_button.callback = self.open_guess_modal
            container.add_item(ActionRow(guess_button))

        return container

    async def respond_ephemeral(
        self,
        interaction: discord.Interaction,
        message: str,
    ):
        await interaction.response.send_message(message, ephemeral=True)

    async def is_active_player(self, interaction: discord.Interaction) -> bool:
        if interaction.user is None or interaction.user.id != self.ctx.author.id:
            await self.respond_ephemeral(interaction, "not your game jackass")
            return False

        if self.finished:
            await self.respond_ephemeral(interaction, "move on, it already ended")
            return False

        return True

    async def refresh_message(self):
        self.clear_items()
        self.add_item(self.build())
        await self.ctx.interaction.edit_original_response(view=self)

    async def open_guess_modal(self, interaction: discord.Interaction):
        if not await self.is_active_player(interaction):
            return

        await interaction.response.send_modal(CodeBreakerModal(self))

    async def submit_guess(
        self,
        interaction: discord.Interaction,
        raw_guess: str | None,
    ):
        if not await self.is_active_player(interaction):
            return

        guess = (raw_guess or "").replace(" ", "")

        if (
            len(guess) != CODE_LENGTH
            or any(d not in DIGITS for d in guess)
            or len(set(guess)) != CODE_LENGTH
        ):
            await self.respond_ephemeral(
                interaction,
                f"Enter {CODE_LENGTH} different digits from {DIGITS[0]} to {DIGITS[-1]}, eg. `{generate_code()}`.",
            )
            return

        exact, misplaced = score_guess(self.code, guess)
        self.history.append((guess, exact, misplaced))
        attempts = len(self.history)

        if exact == CODE_LENGTH:
            self.finished = True
            self.pay = PAY_BY_ATTEMPT[min(attempts, len(PAY_BY_ATTEMPT)) - 1]
            self.status = (
                f"Vault cracked! The code was **{self.code}**. "
                f"It took **{attempts}** attempts and you earned **{self.pay} {NERDBUCKS}**."
            )
        elif attempts >= MAX_ATTEMPTS:
            self.finished = True
            self.pay = FAIL_PAY
            self.status = (
                f"Out of attempts. The code was **{self.code}**. "
                f"Phonk Industries pays you **{self.pay} {NERDBUCKS}** for trying."
            )
        else:
            self.status = f"**{MAX_ATTEMPTS - attempts}** attempts left."

        await interaction.response.defer()
        await self.refresh_message()

        if self.finished:
            if not self.result.done():
                self.result.set_result(self.pay)
            self.stop()

    async def on_timeout(self):
        self.finished = True
        self.status = f"Time is up. The code was **{self.code}**."

        if not self.result.done():
            self.result.set_result(0)
        try:
            await self.refresh_message()
        except discord.HTTPException:
            pass

        self.stop()


class CodeBreakerModal(Modal):
    def __init__(self, game: CodeBreakerView):
        self.game = game
        self.guess_input = InputText(
            label=f"Your guess ({CODE_LENGTH} different digits)",
            placeholder=f"eg. {generate_code()}",
            min_length=CODE_LENGTH,
            max_length=CODE_LENGTH * 2,
        )
        super().__init__(
            self.guess_input,
            title="Break the Code",
            timeout=120,
        )

    async def callback(self, interaction: discord.Interaction):
        await self.game.submit_guess(interaction, self.guess_input.value)


async def main(ctx: discord.ApplicationContext) -> int | None:
    """Run the code breaking game and return its payout when completed."""
    view = CodeBreakerView(ctx)
    await ctx.respond(view=view)
    return await view.result
