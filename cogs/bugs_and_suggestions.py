"""
Bug Reports and Suggestions Cog
Allows users to report bugs and submit suggestions about the bot
"""

import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime


class BugsAndSuggestions(commands.Cog):
    """Cog for bug reports and suggestions"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.report_channel_name = "bot-bugs-and-suggestions"
    
    def get_report_channel(self, guild: discord.Guild) -> discord.TextChannel:
        """Get or create the bug/suggestion report channel"""
        # Try to find existing channel
        channel = discord.utils.find(
            lambda c: c.name == self.report_channel_name and isinstance(c, discord.TextChannel),
            guild.channels
        )
        return channel
    
    async def send_report(
        self,
        interaction: discord.Interaction,
        report_type: str,
        target_user: discord.User,
        description: str
    ):
        """Send a report to the bugs and suggestions channel"""
        
        # Get the report channel
        channel = self.get_report_channel(interaction.guild)
        
        if not channel:
            await interaction.response.send_message(
                f"❌ Channel `#{self.report_channel_name}` not found! Please create it first.",
                ephemeral=True
            )
            return
        
        # Check bot permissions
        if not channel.permissions_for(interaction.guild.me).send_messages:
            await interaction.response.send_message(
                f"❌ I don't have permission to send messages in `#{self.report_channel_name}`!",
                ephemeral=True
            )
            return
        
        # Create the embed
        if report_type == "bug":
            color = discord.Color.red()
            emoji = "🐛"
            title = "Bug Report"
        else:  # suggestion
            color = discord.Color.blue()
            emoji = "💡"
            title = "Suggestion"
        
        embed = discord.Embed(
            title=f"{emoji} {title}",
            description=description,
            color=color,
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(
            name="Reported By",
            value=f"{interaction.user.mention} (`{interaction.user.name}#{interaction.user.discriminator}`)",
            inline=False
        )
        
        embed.add_field(
            name="About User/Bot",
            value=f"{target_user.mention} (`{target_user.name}#{target_user.discriminator}`)",
            inline=False
        )
        
        embed.add_field(
            name="Type",
            value=f"**{report_type.capitalize()}**",
            inline=True
        )
        
        embed.add_field(
            name="Guild",
            value=interaction.guild.name,
            inline=True
        )
        
        embed.set_footer(text=f"Report ID: {interaction.id}")
        embed.set_thumbnail(url=interaction.user.avatar.url if interaction.user.avatar else None)
        
        try:
            await channel.send(embed=embed)
            
            # Send confirmation to user
            await interaction.response.send_message(
                f"✅ {title} submitted! Thank you for helping improve the bot.",
                ephemeral=True
            )
        
        except discord.Forbidden:
            await interaction.response.send_message(
                f"❌ I don't have permission to send messages in `#{self.report_channel_name}`!",
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(
                f"❌ Error sending report: {str(e)}",
                ephemeral=True
            )
    
    @app_commands.command(name="bug", description="Report a bug with the bot")
    @app_commands.describe(
        user="The user/bot the bug is about",
        bug="Description of the bug"
    )
    async def report_bug(
        self,
        interaction: discord.Interaction,
        user: discord.User,
        bug: str
    ):
        """Report a bug"""
        # Validate bug description length
        if len(bug) < 10:
            await interaction.response.send_message(
                "❌ Bug description must be at least 10 characters long!",
                ephemeral=True
            )
            return
        
        if len(bug) > 2000:
            await interaction.response.send_message(
                "❌ Bug description must be 2000 characters or less!",
                ephemeral=True
            )
            return
        
        await self.send_report(interaction, "bug", user, bug)
    
    @app_commands.command(name="suggest", description="Submit a suggestion for the bot")
    @app_commands.describe(
        user="The user/bot the suggestion is about",
        suggestion="Your suggestion"
    )
    async def suggest(
        self,
        interaction: discord.Interaction,
        user: discord.User,
        suggestion: str
    ):
        """Submit a suggestion"""
        # Validate suggestion length
        if len(suggestion) < 10:
            await interaction.response.send_message(
                "❌ Suggestion must be at least 10 characters long!",
                ephemeral=True
            )
            return
        
        if len(suggestion) > 2000:
            await interaction.response.send_message(
                "❌ Suggestion must be 2000 characters or less!",
                ephemeral=True
            )
            return
        
        await self.send_report(interaction, "suggestion", user, suggestion)


async def setup(bot: commands.Bot):
    """Setup function for cog"""
    await bot.add_cog(BugsAndSuggestions(bot))
