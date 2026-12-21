import json
import os
import discord
from discord import app_commands
from discord.ext import commands


def load_config():
    with open("config.json", "r", encoding="utf-8") as f:
        return json.load(f)


def load_messages():
    with open("novouch.json", "r", encoding="utf-8") as f:
        return json.load(f)


def parse_color(hex_str: str) -> discord.Color:
    return discord.Color(int(hex_str.lstrip("#"), 16))


class AdminConfirmView(discord.ui.View):
    def __init__(self, target_user_id: int, source_channel_id: int, msgs: dict):
        super().__init__(timeout=None)
        self.target_user_id = target_user_id
        self.source_channel_id = source_channel_id
        self.approve_button.label = msgs["admin_request"]["approve_button_label"]
        self.deny_button.label = msgs["admin_request"]["deny_button_label"]

    @discord.ui.button(
        label="Approve Vouch",
        style=discord.ButtonStyle.success,
        custom_id="novouch:admin_approve",
    )
    async def approve_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        config = load_config()
        msgs = load_messages()["responses"]
        guild = interaction.guild
        member = guild.get_member(self.target_user_id)

        if not member:
            return await interaction.response.send_message(
                msgs["user_left_server"], ephemeral=True
            )

        vouched_role = guild.get_role(config["vouched_role_id"])
        novouch_role = guild.get_role(config["novouch_role_id"])

        try:
            if vouched_role:
                await member.add_roles(vouched_role, reason="Vouch confirmed by admin")
            if novouch_role and novouch_role in member.roles:
                await member.remove_roles(
                    novouch_role, reason="Vouch confirmed by admin"
                )
        except discord.Forbidden:
            return await interaction.response.send_message(
                msgs["missing_role_perm"], ephemeral=True
            )

        for child in self.children:
            child.disabled = True

        await interaction.response.edit_message(
            content=msgs["admin_approved"].format(
                admin_mention=interaction.user.mention,
                member_mention=member.mention,
            ),
            view=self,
        )

        source_channel = guild.get_channel(self.source_channel_id)
        if source_channel:
            await source_channel.send(
                msgs["user_verified_notice"].format(member_mention=member.mention)
            )

    @discord.ui.button(
        label="Deny",
        style=discord.ButtonStyle.danger,
        custom_id="novouch:admin_deny",
    )
    async def deny_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        msgs = load_messages()["responses"]

        for child in self.children:
            child.disabled = True

        await interaction.response.edit_message(
            content=msgs["admin_denied"].format(
                admin_mention=interaction.user.mention,
                user_id=self.target_user_id,
            ),
            view=self,
        )


class DoneVouchView(discord.ui.View):
    def __init__(self, target_user_id: int, msgs: dict):
        super().__init__(timeout=None)
        self.target_user_id = target_user_id
        self.done_vouch_button.label = msgs["novouch_prompt"]["button_label"]

    @discord.ui.button(
        label="Done Vouch",
        style=discord.ButtonStyle.primary,
        custom_id="novouch:done_vouch",
    )
    async def done_vouch_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        msgs = load_messages()
        responses = msgs["responses"]

        if interaction.user.id != self.target_user_id:
            return await interaction.response.send_message(
                responses["wrong_user"], ephemeral=True
            )

        config = load_config()
        admin_channel = interaction.guild.get_channel(
            config["admin_confirm_channel_id"]
        )

        if not admin_channel:
            return await interaction.response.send_message(
                responses["admin_channel_missing"], ephemeral=True
            )

        button.disabled = True
        await interaction.response.edit_message(view=self)

        admin_layout = msgs["admin_request"]
        embed = discord.Embed(
            title=admin_layout["title"],
            description=admin_layout["description"].format(
                user_mention=interaction.user.mention,
                user_id=interaction.user.id,
                channel_mention=interaction.channel.mention,
            ),
            color=parse_color(admin_layout["color"]),
        )
        admin_view = AdminConfirmView(
            target_user_id=interaction.user.id,
            source_channel_id=interaction.channel.id,
            msgs=msgs,
        )
        await admin_channel.send(embed=embed, view=admin_view)

        await interaction.followup.send(
            responses["sent_to_admins"], ephemeral=True
        )


class NoVouch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.vouch_channel_id = int(os.getenv("VOUCH_CHANNEL_ID"))

    @app_commands.command(
        name="novouch",
        description="Mark channel as no-vouch, update user roles, and prompt for vouch.",
    )
    @app_commands.describe(member="The user who needs to vouch")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def novouch(
        self, interaction: discord.Interaction, member: discord.Member
    ):
        await interaction.response.defer(ephemeral=True)
        config = load_config()
        msgs = load_messages()
        responses = msgs["responses"]
        guild = interaction.guild

        # 1. Rename the current channel
        try:
            await interaction.channel.edit(name=config["novouch_channel_name"])
        except discord.Forbidden:
            return await interaction.followup.send(responses["missing_channel_perm"])

        # 2. Remove configured roles and add the no-vouch role
        roles_to_remove = [
            guild.get_role(role_id)
            for role_id in config["roles_to_remove"]
            if guild.get_role(role_id) in member.roles
        ]
        try:
            if roles_to_remove:
                await member.remove_roles(
                    *roles_to_remove, reason=f"/novouch run by {interaction.user}"
                )

            new_role = guild.get_role(config["novouch_role_id"])
            if new_role:
                await member.add_roles(
                    new_role, reason=f"/novouch run by {interaction.user}"
                )
        except discord.Forbidden:
            return await interaction.followup.send(responses["missing_role_perm"])

        # 3. Send prompt embed + Done Vouch button
        prompt_layout = msgs["novouch_prompt"]
        embed = discord.Embed(
            title=prompt_layout["title"],
            description=prompt_layout["description"].format(
                member_mention=member.mention,
                vouch_channel_id=self.vouch_channel_id,
            ),
            color=parse_color(prompt_layout["color"]),
        )
        view = DoneVouchView(target_user_id=member.id, msgs=msgs)
        await interaction.channel.send(
            content=member.mention, embed=embed, view=view
        )

        await interaction.followup.send(
            responses["command_success"].format(member_mention=member.mention)
        )


async def setup(bot):
    await bot.add_cog(NoVouch(bot))
