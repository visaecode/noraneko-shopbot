import os
import re
import discord
from discord.ext import commands


class Vouch(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.vouch_channel_id = int(os.getenv("VOUCH_CHANNEL_ID"))

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author == self.bot.user:
            return

        if message.channel.id == self.vouch_channel_id:
            current_name = message.channel.name
            match = re.search(r"(\d+)", current_name)

            if match:
                new_count = int(match.group(1)) + 1
                new_name = re.sub(r"\d+", str(new_count), current_name, count=1)
            else:
                new_name = f"{current_name}、2090"

            try:
                await message.channel.edit(name=new_name)
            except discord.Forbidden:
                print("Missing 'Manage Channels' permission to rename vouch channel.")
            except discord.HTTPException as e:
                print(f"Failed to rename vouch channel: {e}")


async def setup(bot):
    await bot.add_cog(Vouch(bot))