# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running

```sh
source .venv/bin/activate
pip install -r requirements.txt
python main.py        # needs TOKEN (required), OWNER, GROQ in .env
```

There are no tests or linter configured. Run from the repo root: paths like `db/db.sqlite3` and `cogs` are relative to the working directory.

## Architecture

- **Cog auto-loading**: `main.py` loads every `.py` under `cogs/` (recursively, skipping `_`-prefixed files) as a py-cord extension. A new command is just a new file with a `Cog` and a `setup(bot)` function; no registration needed.
- **Hot reload**: `/dev reload` (owner only, `OWNER` env) reloads `lib.*` modules (except `lib.database`, to keep the SQLite connection) and then all cogs. Keep this in mind when adding shared state to `lib/`.
- **Database**: `lib/database.py` opens a single module-level sqlite3 connection (`db/db.sqlite3`) on import. Functions are sync and wrapped with `@can_commit` (commit on success, rollback on exception). Users are created lazily via `add_user`/`get_user`. Balance types are `wallet` and `bank`.
- **Migrations**: SQL files in `db/migrations/` applied in filename order (`000_INIT.sql`, ...) by `/dev migrate`, tracked in `schema_migrations`. Schema changes must be a new file, never an edit to an applied one.
- **Games**: `lib/jobs/` holds `/work` minigames; `lib/chests/` holds chest variants (UI via py-cord `DesignerView` components) used by `cogs/events/chest.py`, which spawns chests from channel activity or a secret code.
- **`/beg`** sends the player's plea to Groq (`GROQ` env) and expects JSON back.

## Conventions

- **Message Content intent is enabled** in `main.py` (`intents.message_content = True`) and approved by Discord. It must also stay toggled on in the Developer Portal, or the bot crashes on startup. Reading content is allowed, but never store or log it (see PRIVACY.md).
- Commit messages for this project are prefixed with `[skip deploy]` when the change should not trigger a deploy (e.g. docs-only changes).
- [PRIVACY.md](PRIVACY.md) makes specific claims (message content is never stored or logged; only user ID, balances, join date and cooldowns are stored; only `/beg` text is sent to Groq). Keep code consistent with it, and update it if data handling changes.
