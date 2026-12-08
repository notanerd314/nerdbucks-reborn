import asyncio
import discord
from discord.ext import tasks
import random

from lib.chests.key import KeyView
from lib.constants import GENERAL_CHANNEL_ID

SECRET_CODE = "karanandmandoaredumbasses"
VARIANTS = [KeyView]
EXPIRE_SECONDS = 8 * 60  # unclaimed chests are deleted after this long

class Chest(discord.Cog):
    def __init__(self, bot: discord.Bot):
        self.bot = bot

        self.messages = 0
        self.users: set[int] = set()
        self.expiry_tasks: set[asyncio.Task] = set()

        self.activity_check.start()

    def cog_unload(self):
        self.activity_check.cancel()
        for task in self.expiry_tasks:
            task.cancel()

    @discord.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        if message.channel.id != GENERAL_CHANNEL_ID:
            return

        if message.content.replace(" ", "").lower().strip() == SECRET_CODE:
            await self.spawn_chest()

        self.messages += 1
        self.users.add(message.author.id)

    @tasks.loop(minutes=1)
    async def activity_check(self):
        messages = self.messages
        unique_users = len(self.users)

        self.messages = 0
        self.users.clear()

        # Activity score
        activity = messages + (3 * unique_users)

        # Spawn probability
        max_chance = 0.50
        min_chance = 0.01
        scaling = 10

        chance = max(max_chance * (activity / (activity + scaling)), min_chance)
        print(f"[Chest] The chance of spawning is {chance * 100}%")

        if random.random() < chance:
            await self.spawn_chest()

    async def spawn_chest(self):
        channel: discord.TextChannel = self.bot.get_channel(GENERAL_CHANNEL_ID) # type: ignore

        if channel is None:
            channel = await self.bot.fetch_channel(GENERAL_CHANNEL_ID)

        view = random.choice(VARIANTS)()
        message = await channel.send(view=view)

        task = asyncio.create_task(self.expire_chest(message, view))
        self.expiry_tasks.add(task)
        task.add_done_callback(self.expiry_tasks.discard)

    async def expire_chest(self, message: discord.Message, view):
        await asyncio.sleep(EXPIRE_SECONDS)

        if view.opened:
            return

        view.stop()
        try:
            await message.delete()
        except discord.HTTPException:
            pass  # already deleted or no permission

    @activity_check.before_loop
    async def before_activity_check(self):
        await self.bot.wait_until_ready()

def setup(bot: discord.Bot):
    bot.add_cog(Chest(bot))