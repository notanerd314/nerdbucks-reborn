import asyncio
import random
import re

import discord
import requests
from lib.constants import NERDBUCKS
from discord.ui import (
    ActionRow,
    Button,
    Container,
    DesignerView,
    MediaGallery,
    Separator,
    TextDisplay,
)

ROUNDS = 5
PAY_PER_CORRECT = (60, 90)
PERFECT_BONUS = 100

# Artists whose covers people would recognise. Names must match how
# Apple lists the artist (checked against the iTunes Search API).
ARTISTS = [
    # Rap / hip-hop
    "Kanye West", "Kendrick Lamar", "Drake", "Travis Scott", "Playboi Carti",
    "Tyler, The Creator", "J. Cole", "Eminem", "Lil Wayne", "Kid Cudi",
    "Mac Miller", "Juice WRLD", "XXXTENTACION", "Lil Uzi Vert", "Future",
    "Metro Boomin", "21 Savage", "Don Toliver", "Lil Baby", "Young Thug",
    "Gunna", "Nicki Minaj", "Cardi B", "Megan Thee Stallion", "Ice Spice",
    "Childish Gambino", "A$AP Rocky", "Post Malone",
    # Pop
    "Taylor Swift", "Billie Eilish", "Olivia Rodrigo", "Sabrina Carpenter",
    "Chappell Roan", "Dua Lipa", "Ariana Grande", "Harry Styles",
    "Lady Gaga", "Charli xcx", "Tate McRae", "Gracie Abrams", "Lorde",
    "Miley Cyrus", "Justin Bieber", "Ed Sheeran", "Bruno Mars", "Rihanna",
    "Beyoncé", "Michael Jackson",
    # R&B / alt
    "The Weeknd", "SZA", "Frank Ocean", "Doja Cat", "Daniel Caesar",
    "Steve Lacy", "Lana Del Rey", "Bad Bunny",
    # Rock / indie classics that still trend
    "Arctic Monkeys", "Tame Impala", "Radiohead", "Nirvana", "Pink Floyd",
    "Queen",
    # Country
    "Zach Bryan", "Morgan Wallen",
]

# Titles that usually aren't a recognisable "main" cover.
BAD_WORDS = re.compile(
    r"\b(single|live|remix(es|ed)?|karaoke|tribute|instrumental|"
    r"commentary|soundtrack|mixtape)\b",
    re.IGNORECASE,
)

HEADERS = {"User-Agent": "nerdbucks-discord-bot/1.0"}

_cover_cache: dict[str, list[str]] = {}


def find_artist_id(artist: str) -> int | None:
    """Look up Apple's ID for an artist by exact name."""
    response = requests.get(
        "https://itunes.apple.com/search",
        params={"term": artist, "entity": "musicArtist", "limit": 10},
        headers=HEADERS,
        timeout=10,
    )
    response.raise_for_status()

    for result in response.json().get("results", []):
        if result.get("artistName", "").casefold() == artist.casefold():
            return result["artistId"]
    return None


def fetch_covers(artist: str) -> list[str]:
    """Return 600px cover URLs for an artist's albums (cached)."""
    if artist in _cover_cache:
        return _cover_cache[artist]

    covers: list[str] = []
    artist_id = find_artist_id(artist)

    if artist_id is not None:
        response = requests.get(
            "https://itunes.apple.com/lookup",
            params={"id": artist_id, "entity": "album", "limit": 200},
            headers=HEADERS,
            timeout=10,
        )
        response.raise_for_status()

        for result in response.json().get("results", []):
            if result.get("wrapperType") != "collection":
                continue
            if result.get("trackCount", 0) < 6:
                continue
            if BAD_WORDS.search(result.get("collectionName", "")):
                continue

            url = result["artworkUrl100"].replace("100x100bb", "600x600bb")
            if url not in covers:
                covers.append(url)

    _cover_cache[artist] = covers
    return covers


def build_questions(amount: int = ROUNDS) -> list[dict]:
    """Pick artists and covers; wrong options are other artists."""
    questions = []
    candidates = random.sample(ARTISTS, len(ARTISTS))

    for artist in candidates:
        if len(questions) >= amount:
            break

        covers = fetch_covers(artist)
        if not covers:
            continue

        wrong = random.sample([a for a in ARTISTS if a != artist], 3)
        options = wrong + [artist]
        random.shuffle(options)

        questions.append(
            {"cover": random.choice(covers), "options": options, "answer": artist}
        )

    if len(questions) < amount:
        raise ValueError("Not enough album covers could be loaded.")

    return questions


class AlbumQuizView(DesignerView):
    def __init__(self, ctx: discord.ApplicationContext, questions: list[dict]):
        super().__init__(timeout=300)
        self.ctx = ctx
        self.questions = questions
        self.question_index = 0
        self.correct = 0
        self.incorrect = 0
        self.pay = 0
        self.last_result = ""
        self.result: asyncio.Future[int | None] = (
            asyncio.get_running_loop().create_future()
        )

        self.add_item(self.build())

    async def on_timeout(self):
        if not self.result.done():
            self.result.set_result(None)

    async def on_answer(
        self,
        interaction: discord.Interaction,
        selected: str,
        question_index: int,
    ):
        if interaction.user is None or interaction.user.id != self.ctx.author.id:
            await interaction.response.send_message(
                "not your game jackass",
                ephemeral=True,
            )
            return

        if question_index != self.question_index:
            await interaction.response.send_message(
                "move on, it already ended",
                ephemeral=True,
            )
            return

        answer = self.questions[question_index]["answer"]
        if selected == answer:
            self.correct += 1
            self.pay += random.randint(*PAY_PER_CORRECT)
            self.last_result = f"✅ Correct, it was **{answer}**."
        else:
            self.incorrect += 1
            self.last_result = f"❌ Nope, it was **{answer}**."

        self.question_index += 1
        finished = self.question_index >= len(self.questions)
        if finished and self.correct == len(self.questions):
            self.pay += PERFECT_BONUS

        self.clear_items()
        self.add_item(self.build())
        await interaction.response.edit_message(view=self)

        if finished:
            if not self.result.done():
                self.result.set_result(self.pay)
            self.stop()

    def stats(self) -> str:
        return (
            f"✅ **Correct:** {self.correct}    "
            f"❌ **Incorrect:** {self.incorrect}    "
            f"💵 **Pay:** {self.pay} {NERDBUCKS}"
        )

    def build(self) -> Container:
        total = len(self.questions)

        if self.question_index >= total:
            return Container(
                TextDisplay(
                    "# Album Quiz Complete\n"
                    f"You went through all **{total}** covers.\n"
                    f"{self.stats()}\n\n{self.last_result}"
                ),
            )

        question = self.questions[self.question_index]

        container = Container(
            TextDisplay(
                "# Album Quiz\n"
                "Welcome to **Phonk Records**! Whose album cover is this?\n"
                f"{self.stats()}"
            ),
            Separator(),
            TextDisplay(
                (f"{self.last_result}\n\n" if self.last_result else "")
                + f"-# Cover **{self.question_index + 1}** of {total}"
            ),
            MediaGallery(discord.MediaGalleryItem(question["cover"])),
        )

        buttons = []
        for option in question["options"]:
            button = Button(label=option, style=discord.ButtonStyle.secondary)
            button.callback = (
                lambda interaction, answer=option, index=self.question_index:
                self.on_answer(interaction, answer, index)
            )
            buttons.append(button)

        container.add_item(ActionRow(*buttons))
        return container


async def main(ctx: discord.ApplicationContext) -> int | None:
    """Run the album cover quiz and return its payout when completed."""
    try:
        questions = await asyncio.to_thread(build_questions, ROUNDS)
    except (requests.RequestException, ValueError, KeyError) as error:
        print(f"Failed to load album covers: {error}")
        await ctx.respond(
            "my dumbass server lagged and i cant load the album covers, try again",
            ephemeral=True,
        )
        return

    view = AlbumQuizView(ctx, questions)
    await ctx.respond(view=view)
    return await view.result
