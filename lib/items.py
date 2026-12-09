from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    name: str
    emoji: str
    description: str


# Items are defined here, not in the database. The database only stores
# (user, item_id, quantity), so adding an item is one entry in this dict.
ITEMS: dict[str, Item] = {
    "pirate_token": Item(
        name="Pirate Token",
        emoji="🏴‍☠️",
        description="A rare token. Its use hasn't been decided yet.",
    ),
}
