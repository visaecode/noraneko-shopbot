import asyncio
import os
import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


async def load_extension():
    await bot.load_extension("cogs.queue")
    await bot.load_extension("cogs.status")
    await bot.load_extension("cogs.balance")
    await bot.load_extension("cogs.vouch")
    await bot.load_extension("cogs.novouch")
    await bot.load_extension("cogs.post")


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

    guild = discord.Object(id=1412690271296163963)
    bot.tree.copy_global_to(guild=guild)
    await bot.tree.sync(guild=guild)

    print("Commands synced.")


async def main():
    async with bot:
        await load_extension()
        await bot.start(TOKEN)


asyncio.run(main())
