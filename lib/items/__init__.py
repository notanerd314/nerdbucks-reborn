from dataclasses import dataclass
from lib.constants import Emojis

@dataclass(frozen=True)
class Item:
    name: str
    emoji: str
    description: str


# items metadata definition
ITEMS: dict[str, Item] = {
    "pirate_token": Item(
        name="Pirate Token",
        emoji=Emojis.PIRATE_TOKEN,
        description="Resets all your cooldowns across commands.",
    ),
}
