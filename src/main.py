import os
import discord
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.environ.get("DISCORD_TOKEN")
if not TOKEN:
    raise SystemExit("DISCORD_TOKEN is not set. Get a bot token from the Discord Developer Portal.")

GUILD_ID = os.environ.get("GUILD_ID")
if not GUILD_ID:
    raise SystemExit(
        "GUILD_ID is not set. Turn on Developer Mode in Discord, right-click your server and choose Copy Server ID.")
if not GUILD_ID.isdecimal():
    raise SystemExit(f"GUILD_ID must be a numeric server ID: {GUILD_ID!r}")
GUILD_ID = int(GUILD_ID)

intents = discord.Intents.default()
bot = discord.Bot(intents=intents, debug_guilds=[GUILD_ID])


@bot.event
async def on_ready():
    import scheduler
    scheduler.start(bot)
    guild = bot.get_guild(GUILD_ID)
    if guild:
        print(f"Logged in as {bot.user} (server: {guild.name})")
    else:
        print(f"Logged in as {bot.user}, but the bot is not in the server {GUILD_ID}. Invite it, or fix GUILD_ID.")


bot.load_extension("reminder_cog")

from db import Base, engine
Base.metadata.create_all(bind=engine)

bot.run(TOKEN)
