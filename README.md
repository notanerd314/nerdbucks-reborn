# nerdbucks-reborn

NerdBucks Reborn [2x Luck] [Admin Abuse] [OP]

A Discord economy bot built with [Py-cord](https://pycord.dev) and SQLite. Earn money, stash it in your bank, rob your friends, and pull off heists.

## Commands

| Command | Description |
| --- | --- |
| `/balance [user]` | Check your or another user's balance |
| `/deposit <amount>` | Deposit money into your bank |
| `/withdraw <amount>` | Withdraw money from your bank |
| `/transfer <user> <amount>` | Transfer money to someone else |
| `/work` | Work (minigames: trivia, album cover quiz, package sorting) to earn money |
| `/beg` | Convince an AI to give you free money |
| `/rob <user>` | Rob someone |
| `/heist <user>` | Start a bank heist |
| `/ping` | Check the bot is alive |

Random chests also spawn in chat (see [cogs/events/chest.py](cogs/events/chest.py)); rewards go to your wallet.

### Developer commands (owner only)

| Command | Description |
| --- | --- |
| `!dev reload` | Hot-reload libraries and cogs |
| `!dev migrate` | Run pending database migrations |
| `!dev reset-cooldowns` | Clear all cooldowns |

## Setup

Requires Python 3.10+.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
TOKEN=your-discord-bot-token
OWNER=your-discord-user-id
GROQ=your-groq-api-key
```

- `TOKEN`: Discord bot token (required)
- `OWNER`: user ID allowed to run `!dev` commands (prefix, work in any channel or DM)
- `GROQ`: API key used by `/beg`

Run the bot, then use `!dev migrate` once to create the database tables:

```sh
python main.py
```

## Project structure

```
main.py          Bot entry point, cog loader, !dev commands
cogs/            One file per slash command; cogs/events/ for event listeners
lib/             Shared code: database, constants, utilities
lib/jobs/        /work minigames
lib/chests/      Chest spawning minigames
db/              SQLite database (db.sqlite3) and migrations/
```

Every `.py` file under `cogs/` is loaded automatically as an extension (files starting with `_` are skipped).

## Contributing

Schema changes go in `db/migrations/` as SQL files, applied in filename order by `!dev migrate`.

## Legal

See [PRIVACY.md](PRIVACY.md) and [LICENSE](LICENSE).
