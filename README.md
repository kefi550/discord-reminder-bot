# discord-reminder-bot

A small self-hosted Discord bot that posts one-time and recurring reminders to a channel.

- Slash commands to add, list, edit and delete reminders
- One-time, daily, weekly and monthly schedules, in the time zone you choose
- Bot text in English or Japanese
- Stores reminders in SQLite by default, or in MySQL

It is designed for a single server whose members trust each other.

## Setup

### 1. Create the bot

1. Create an application in the [Discord Developer Portal](https://discord.com/developers/applications).
2. On the **Bot** page, get the token. No privileged intents are needed.
3. On the **OAuth2** page, generate an invite URL with the scopes `bot` and `applications.commands`, and the permissions **View Channels** and **Send Messages** (plus **Send Messages in Threads** to use it in threads).
4. Open the URL and add the bot to your server.

### 2. Configure it

```bash
git clone https://github.com/kefi550/discord-reminder-bot.git
cd discord-reminder-bot
cp .env.example .env
```

Edit `.env`: set `DISCORD_TOKEN`, `GUILD_ID` (your server ID) and preferably `TIMEZONE`. To get the server ID, turn on Developer Mode in Discord, right-click the server and choose **Copy Server ID**.

### 3. Run it

With Docker:

```bash
docker compose up -d --build
```

Or with [uv](https://docs.astral.sh/uv/getting-started/installation/):

```bash
uv run --no-dev src/main.py
```

## Commands

| Command | What it does |
|---|---|
| `/remind add` | Create a reminder in the current channel |
| `/remind list` | List the reminders of this server |
| `/remind edit` | Change the text or schedule of a reminder |
| `/remind delete` | Delete a reminder |

Options of `/remind add`, besides `message`:

| `type` | Required options | Example |
|---|---|---|
| `once` | `at` | `at: 2030/06/10 10:00`, or from now: `30m`, `2h`, `1d` |
| `daily` | `time` | `time: 09:00` |
| `weekly` | `time`, `days` | `time: 09:00` `days: Mon,Wed,Fri` |
| `monthly` | `time`, `day_of_month` (1-28) | `time: 09:00` `day_of_month: 15` |

## Configuration

Set these as environment variables or in `.env`.

| Variable | Default | Description |
|---|---|---|
| `DISCORD_TOKEN` | (required) | Bot token |
| `GUILD_ID` | (required) | ID of the server to use the bot in. One bot serves one server; to use another, run a separate bot |
| `TIMEZONE` | `UTC` | [IANA name](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones) such as `America/New_York` |
| `BOT_LANGUAGE` | `en` | `en` or `ja` |
| `DATABASE_URL` | `sqlite:///reminders.db` | SQLite: `sqlite:////data/reminders.db`<br>MySQL: `mysql+pymysql://user:password@db.example.com:3306/reminders` |

SQLite and MySQL are supported.

## Development

```bash
uv run pytest
```

## Contributing

Issues and pull requests are welcome. This is a personal project maintained in spare time, so replies may take a while.

## License

[MIT](LICENSE)
