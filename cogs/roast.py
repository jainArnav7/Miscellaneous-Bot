import discord
from discord.ext import commands
from discord import app_commands
import random
import traceback
import logging

# Configure logging
logger = logging.getLogger(__name__)

class RoastCog(commands.Cog):
    """A Discord cog for roasting users with humor (14+ content)"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        logger.info("[OK] RoastCog initialized")
        
        # Curated list of roasts (14+ friendly with mild language)
        self.roasts = [
            "Your personality is like a wet slice of bread - soggy and disappointing.",
            "You're the human equivalent of a participation trophy.",
            "If stupidity was a crime, you'd be serving a life sentence.",
            "You're so boring, even your shadow left you.",
            "Your jokes are like your WiFi signal - weak and unreliable.",
            "You're like a human version of spam - nobody asked for you and nobody wants you.",
            "Your brain is like dial-up internet - slow and always buffering.",
            "You're the kind of person who laughs at their own jokes before telling them.",
            "I'm not saying you're dumb, but you'd lose a game of tic-tac-toe against a brick.",
            "Your existence is like a typo in the matrix - nobody knows how you got here.",
            "You're so dense, light bends around you like you're a black hole.",
            "If you were any more useless, you'd come with a 'please recycle' label.",
            "Your brain is the WiFi password everyone forgot.",
            "Your IQ is so low, it needs a GPS to find the ground.",
            "You're the reason they put instructions on shampoo bottles.",
            "If your brain was dynamite, you couldn't blow your nose with it.",
            "Your personality is like a dial tone - annoying and pointless.",
            "You're so irrelevant, even autocorrect doesn't recognize you.",
            "You're like a 404 error - not found and not worth looking for.",
            "Your brain called - it wants a refund for all those years of rent.",
            "You're so boring, even your dreams fall asleep during you.",
            "Your ego is larger than your intellect, which is saying something.",
            "You're like a bad app - nobody asked for you and you crash everything.",
            "Your talent is like Schrödinger's cat - potentially exists, probably doesn't.",
            "You're what happens when a computer virus gains consciousness.",
            "You're so uninteresting, documentaries about dry paint are more engaging.",
            "If you were a vegetable, you'd be a turnip - completely useless.",
            "Your intelligence is like your WiFi - it can't reach the second floor.",
            "You're the human equivalent of a loading screen - nobody's interested, nobody's waiting.",
            "If your brain was a browser, it would be Internet Explorer.",
            "Your value to society is like a screen door on a submarine - absolutely useless.",
            "You're the kind of person who asks for directions to places they've been a thousand times.",
            "If common sense was a superpower, you'd be a regular human.",
            "You're so annoying, even your phone is tired of notifications from you.",
            "Your brain is like expired milk - no one wants anything to do with it.",
            "You're what happens when autocorrect gives up on your life.",
            "Your personality is like a parking ticket - unwanted and expensive.",
            "You're so forgettable, people who've met you three times don't remember your name.",
            "You're the human equivalent of a Windows update - annoying, unnecessary, and nobody likes you.",
            "You're like a broken pencil - completely pointless.",
            "If ignorance is bliss, you must be the happiest person alive.",
            "You're the reason gene pools need lifeguards.",
            "Your brain has more free space than a new hard drive.",
            "You're like a cloud - when you disappear, it's a beautiful day.",
            "If you were any more inbred, you'd be a sandwich.",
            "You're the type to bring a spoon to the Super Bowl.",
            "Your family tree must be a cactus because everyone on it is a prick.",
            "You're not stupid, you just have bad luck when thinking.",
            "If laughter is the best medicine, your face must be curing the world.",
            "You're proof that evolution can go in reverse."
        ]
    
    @app_commands.command(name="roast", description="🔥 Get a spicy roast for someone (14+ only)")
    @app_commands.describe(target="The person to roast (mention them or type their name)")
    async def roast(self, interaction: discord.Interaction, target: str):
        """
        Generate a random roast for the specified target.
        
        Parameters:
        -----------
        interaction: discord.Interaction
            The interaction object from Discord
        target: str
            The user to roast (mention or name)
        """
        try:
            # Defer response to prevent timeout on slower connections
            await interaction.response.defer()
            
            # Validate input
            if not target or target.strip() == "":
                await interaction.followup.send(
                    "[FAIL] Please specify someone to roast!",
                    ephemeral=True
                )
                return
            
            # Clean the target string
            target_clean = target.strip()
            
            # Get a random roast
            roast_text = random.choice(self.roasts)
            
            # Create embed
            embed = discord.Embed(
                title="🔥 ROAST TIME",
                description=f"**Target: {target_clean}**\n\n{roast_text}",
                color=discord.Color.from_rgb(255, 69, 0)  # Orange-red color
            )
            
            # Add footer with timestamp
            embed.set_footer(
                text="🔥 Roasted by Future Gang Roast Bot (14+) • All in good fun!",
                icon_url=self.bot.user.avatar.url if self.bot.user.avatar else None
            )
            embed.timestamp = discord.utils.utcnow()
            
            # Send the roast
            await interaction.followup.send(embed=embed)
            
            logger.info(f"Roast delivered to {target_clean} by {interaction.user}")
            
        except discord.errors.NotFound:
            logger.error("Interaction not found - possibly timed out")
            # Try to send a message if possible
            try:
                await interaction.followup.send(
                    "[FAIL] Something went wrong. Please try again!",
                    ephemeral=True
                )
            except:
                pass
                
        except Exception as e:
            logger.error(f"[FAIL] Error in roast command: {e}")
            logger.error(traceback.format_exc())
            
            # Send error message to user
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        f"[FAIL] An error occurred: {str(e)}",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        f"[FAIL] An error occurred: {str(e)}",
                        ephemeral=True
                    )
            except:
                logger.error("Failed to send error message to user")
    
    @roast.error
    async def roast_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        """Error handler for the roast command"""
        logger.error(f"Roast command error: {error}")
        
        error_message = "[FAIL] An unexpected error occurred. Please try again!"
        
        if isinstance(error, app_commands.CommandOnCooldown):
            error_message = f"⏰ Slow down! Try again in {error.retry_after:.1f} seconds."
        elif isinstance(error, app_commands.MissingPermissions):
            error_message = "[FAIL] You don't have permission to use this command."
        
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(error_message, ephemeral=True)
            else:
                await interaction.followup.send(error_message, ephemeral=True)
        except:
            logger.error("Failed to send error message")

async def setup(bot: commands.Bot):
    """Setup function to load the cog"""
    try:
        await bot.add_cog(RoastCog(bot))
        logger.info("[OK] Roast cog loaded successfully")
        print("   [OK] Roast cog loaded successfully")
    except Exception as e:
        logger.error(f"[FAIL] Failed to load roast cog: {e}")
        logger.error(traceback.format_exc())
        print(f"   [FAIL] Failed to load roast cog: {e}")
        traceback.print_exc()
        raise