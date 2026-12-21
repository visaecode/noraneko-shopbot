import discord
from discord import app_commands
from discord.ext import commands


class Post(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="send",
        description="Send a message to a selected channel with an optional link button.",
    )
    @app_commands.describe(
        channel="the channel where the bot will send the message",
        message="the message content to send",
        use_embed="optional: Send the message inside an embed",
        button_label="optional: text shown on the link button",
        button_url="optional: link the button opens",
    )
    @app_commands.checks.has_permissions(manage_messages=True)
    async def send_message(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        message: str,
        use_embed: bool = False,
        button_label: str = None,
        button_url: str = None,
    ):
        await interaction.response.defer(ephemeral=True)

        perms = channel.permissions_for(interaction.guild.me)
        if not perms.send_messages:
            return await interaction.followup.send(
                f"Error: I don't have permission to send messages in {channel.mention}."
            )
        if use_embed and not perms.embed_links:
            return await interaction.followup.send(
                f"Error: I don't have permission to embed links in {channel.mention}."
            )

        view = None
        if button_label or button_url:
            if not (button_label and button_url):
                return await interaction.followup.send(
                    "Error: You must provide **both** `button_label` and `button_url`."
                )
            if not button_url.startswith(("https://", "http://")):
                return await interaction.followup.send(
                    "Error: `button_url` must start with `https://` or `http://`."
                )

            view = discord.ui.View()
            view.add_item(
                discord.ui.Button(
                    label=button_label,
                    url=button_url,
                    style=discord.ButtonStyle.link,
                )
            )

        try:
            formatted_message = message.replace("\\n", "\n")

            if use_embed:
                embed = discord.Embed(
                    description=formatted_message,
                    color=discord.Color.blue(),
                )
                await channel.send(embed=embed, view=view)
            else:
                await channel.send(formatted_message, view=view)

            await interaction.followup.send(
                f"Message sent to {channel.mention}!"
            )
        except discord.Forbidden:
            await interaction.followup.send(
                f"Error: Missing permissions to send in {channel.mention}."
            )
        except discord.HTTPException as e:
            await interaction.followup.send(
                f"Failed to send message: {e}"
            )

async def setup(bot):
    await bot.add_cog(Post(bot))
