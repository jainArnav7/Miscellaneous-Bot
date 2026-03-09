import discord
from discord.ext import commands
from discord import app_commands
import random
import logging

logger = logging.getLogger(__name__)


class RateCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        logger.info("[OK] RateCog initialized")
    
    @app_commands.command(name="rate", description="Rate someone!")
    @app_commands.describe(user="Who to rate", category="What category")
    @app_commands.choices(
        category=[
            app_commands.Choice(name="aura", value="aura"),
            app_commands.Choice(name="peepee", value="peepee"),
            app_commands.Choice(name="dank", value="dank"),
            app_commands.Choice(name="epicgamer", value="epicgamer"),
            app_commands.Choice(name="gay", value="gay"),
            app_commands.Choice(name="simp", value="simp"),
            app_commands.Choice(name="stank", value="stank"),
            app_commands.Choice(name="bad", value="bad"),
            app_commands.Choice(name="waifu", value="waifu"),
            app_commands.Choice(name="unc", value="unc"),
        ]
    )
    async def rate(self, interaction: discord.Interaction, user: discord.User, category: str):
        """Rate a user"""
        try:
            if category == "peepee":
                length = random.randint(1, 12)
                shaft = "=" * length
                embed = discord.Embed(title="🍆 peepee r8", description=f"{user.display_name}'s penis:\n8{shaft}D", color=discord.Color.random())
                await interaction.response.send_message(embed=embed)
                return

            if category == "unc":
                unc = 100 if user.id == 1444151210696511548 else random.randint(0, 100)
                embed = discord.Embed(title="🧻 unc r8", description=f"{user.display_name}'s unc is **{unc}%**", color=discord.Color.random())
                await interaction.response.send_message(embed=embed)
                return

            percent = random.randint(0, 100)
            embed = discord.Embed(title="🎛️ r8", description=f"{user.mention} is **{percent}%** {category}", color=discord.Color.random())
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            logger.error(f"Error in rate command: {e}")
            await interaction.response.send_message(f"[FAIL] Error: {str(e)}", ephemeral=True)


async def setup(bot):
    try:
        await bot.add_cog(RateCog(bot))
        logger.info("[OK] Rate cog loaded successfully")
        print("   [OK] Rate cog loaded successfully")
    except Exception as e:
        logger.error(f"[FAIL] Failed to load rate cog: {e}")
        print(f"   [FAIL] Failed to load rate cog: {e}")
