"""
QOTD & FOTD (Question/Fact of the Day) Discord Bot
Automatically posts daily questions and facts with user submissions
"""

import discord
from discord import app_commands
from discord.ext import commands, tasks
import random
import json
import os
from datetime import datetime, time, timedelta
from typing import Optional, List
import re

# ============================================================================
# PROFANITY FILTER
# ============================================================================

BANNED_WORDS = [
    # Add your banned words here
    "badword1", "badword2", "profanity", "slur"
    # This is a basic list - expand as needed
]

def contains_profanity(text: str) -> bool:
    """Check if text contains banned words"""
    text_lower = text.lower()
    for word in BANNED_WORDS:
        if word in text_lower:
            return True
    return False

def convert_to_24_hour(time_12: str) -> str:
    """Convert 12-hour format (HH:MM AM/PM) to 24-hour format (HH:MM)"""
    parts = time_12.strip().split()
    if len(parts) != 2:
        raise ValueError("Invalid format")
    
    time_part = parts[0]
    period = parts[1].upper()
    
    if period not in ["AM", "PM"]:
        raise ValueError("Period must be AM or PM")
    
    hour, minute = map(int, time_part.split(':'))
    
    if not (1 <= hour <= 12) or not (0 <= minute <= 59):
        raise ValueError("Invalid hour or minute")
    
    # Convert to 24-hour format
    if period == "AM":
        if hour == 12:
            hour = 0
    else:  # PM
        if hour != 12:
            hour += 12
    
    return f"{hour:02d}:{minute:02d}"

def convert_to_12_hour(time_24: str) -> str:
    """Convert 24-hour format (HH:MM) to 12-hour format (HH:MM AM/PM)"""
    hour, minute = map(int, time_24.split(':'))
    
    period = "AM" if hour < 12 else "PM"
    display_hour = hour if 1 <= hour <= 12 else (hour - 12 if hour > 12 else 12)
    
    return f"{display_hour}:{minute:02d} {period}"

# ============================================================================
# QOTD BANK (Provided Questions)
# ============================================================================

QOTD_BANK = [
    "If you could time-travel to any period in history, where would you go and why?",
    "What would you do if you suddenly found yourself with the ability to speak any language fluently?",
    "What's the most cringey typo you've ever sent in a professional context?",
    "What's the most unusual food you've ever tried, and did you like it?",
    "What's your theme song when entering a room?",
    "What's the most spontaneous thing you've ever done?",
    "What three words would be on your gravestone?",
    "What's a skill you've always wanted to learn but never had the chance to?",
    "If your coffee cup could talk, what would it say about your caffeine habits?",
    "What's the strangest place you've ever slept?",
    "If you could have any superpower for a week, what would it be, and how would you use it?",
    "What's the most bizarre conspiracy theory you've ever heard?",
    "If you could create a new sport, what would it be, and what are the rules?",
    "What's your favorite urban legend or myth?",
    "Tell us about a work memory that always makes you smile",
    "What's the most unusual job you can think of, and would you ever want to do it?",
    "What movie title matches your job role?",
    "What's a talent you have that not many people know about?",
    "What gif encapsulates your job role? Share it.",
    "What's the most unexpected compliment you've ever received?",
    "If your team had a theme tune, what would it be?",
    "Which historical figure would you most like to date, and why?",
    "When you were a child, what did you want to be when you grew up?",
    "What's the most unusual gift you've ever given or received?",
    "Tell us about a fail that you turned into a win",
    "Do you believe in ghosts? Why?",
    "Which dinosaur is your favorite, and why?",
    "What's the weirdest thing you've ever collected?",
    "If you could live in any time period for a year, which one would you choose?",
    "What's the most out-of-character thing you've ever done?",
    "What's your favorite smell?",
    "What's the most interesting fact you know?",
    "What bit of wisdom would you share with your younger self?",
    "Would you rather go back to the age of six or win 10 million dollars today?",
    "If you could visit any planet, which one would you choose and why?",
    "If there were no risks, would you rather visit the deep ocean or deep space?",
    "If you gave a TED talk, what would your topic be?",
    "What's a hill you'll die on?",
    "What's your favorite painting, and why?",
    "What's your top productivity hack for turning the day around?",
    "What's your office pet peeve?",
    "Does your family have any traditions? Share.",
    "If you could live in any type of building, what would it be and where?",
    "What's the most creative excuse you've ever used?",
    "If you could only listen to one song for the rest of your life, what would it be?",
    "What's the weirdest talent you have?",
    "What's the most unusual combination of foods you like?",
    "If you could live in any book, which one would it be?",
    "What's the craziest thing you believed as a child?",
    "If you could create a new word, what would it be, and what would it mean?",
    "What's the most unusual thing you've ever found?",
    "If you could have a conversation with your pet, what would you talk about?",
    "What's a unique thing about your hometown?",
    "What's the most unusual piece of clothing you own?",
    "If you could teleport anywhere right now, where would you go?",
    "If you could be a fly on the wall, where would you go?",
    "What's the most surprising thing you've learned about yourself?",
    "If you could have any job for a week, what would it be?",
    "What's the weirdest thing you've seen in someone else's home?",
    "If you could instantly master any musical instrument, what would it be?",
    "What's the most unusual hobby you've ever tried?",
    "If you could have any animal as a pet, what would it be?",
    "What's the strangest coincidence you've ever experienced?",
    "What's top of your to-do list this year?",
    "What's an unethical experiment that would have a positive impact on society?",
    "What was your favorite stuffed animal growing up?",
    "What do you think is the hardest thing about being an adult?",
    "Who do you most admire?",
    "What's something you were completely certain of before finding out you were wrong?",
    "If you could have a full year off, paid, how would you spend it?",
    "Who is the most misunderstood villain?",
    "Do you have any odd superstitions?",
    "What's one thing every office should have?",
    "Describe your ideal weekend.",
    "If you could switch places with any celebrity for a day, who would it be?",
]

# ============================================================================
# FOTD BANK (Facts Database)
# ============================================================================

FOTD_BANK = [
    "Honey never spoils. Archaeologists have found 3,000-year-old honey in Egyptian tombs that was still edible!",
    "A day on Venus is longer than its year. Venus takes 243 Earth days to rotate once, but only 225 Earth days to orbit the Sun.",
    "Octopuses have three hearts. Two pump blood to the gills, while the third pumps it to the rest of the body.",
    "Bananas are berries, but strawberries aren't. In botanical terms, berries come from a single flower with one ovary.",
    "There are more stars in the universe than grains of sand on all of Earth's beaches.",
    "Wombat poop is cube-shaped. This prevents it from rolling away and helps them mark their territory.",
    "The shortest war in history lasted 38-45 minutes between Britain and Zanzibar on August 27, 1896.",
    "A group of flamingos is called a 'flamboyance'.",
    "Sharks have been around longer than trees. Sharks evolved about 400 million years ago, while trees appeared around 350 million years ago.",
    "Your brain uses about 20% of your body's total energy, despite being only 2% of your body weight.",
    "The Eiffel Tower can be 15 cm taller during the summer due to thermal expansion of the iron.",
    "A single bolt of lightning contains enough energy to toast 100,000 slices of bread.",
    "The heart of a blue whale is so large that a human could swim through its arteries.",
    "Polar bear fur isn't white—it's actually transparent. It appears white because it reflects visible light.",
    "The inventor of the Pringles can is now buried in one (his ashes were placed in a Pringles can at his request).",
    "There's a species of jellyfish (Turritopsis dohrnii) that is biologically immortal—it can revert to its juvenile form.",
    "The word 'nerd' was first coined by Dr. Seuss in his book 'If I Ran the Zoo' in 1950.",
    "Cleopatra lived closer in time to the Moon landing than to the construction of the Great Pyramid of Giza.",
    "A chicken named Mike lived for 18 months after having his head cut off in 1945.",
    "The dot over the letters 'i' and 'j' is called a 'tittle'.",
    "Cows have best friends and can become stressed when separated from them.",
    "The unicorn is the national animal of Scotland.",
    "There are more possible iterations of a game of chess than there are atoms in the known universe.",
    "A sneeze travels at about 100 miles per hour.",
    "The average person walks the equivalent of three times around the world in their lifetime.",
]

# ============================================================================
# DATABASE MANAGER
# ============================================================================

class QOTDDatabase:
    """Manage QOTD/FOTD data storage"""
    
    def __init__(self, filename="qotd_data.json"):
        self.filename = filename
        self.data = self.load_data()
    
    def load_data(self) -> dict:
        """Load data from JSON file"""
        if os.path.exists(self.filename):
            with open(self.filename, 'r') as f:
                return json.load(f)
        return {
            "servers": {},  # server_id: {channel_id, time, timezone, enabled, etc}
            "used_questions": {},  # server_id: [list of used question indices]
            "used_facts": {},  # server_id: [list of used fact indices]
            "user_submissions": {"questions": [], "facts": []},
            "flagged_content": []
        }
    
    def save_data(self):
        """Save data to JSON file"""
        with open(self.filename, 'w') as f:
            json.dump(self.data, f, indent=4)
    
    def setup_server(self, guild_id: int, channel_id: int, post_time: str = "09:00"):
        """Setup QOTD/FOTD for a server"""
        guild_id_str = str(guild_id)
        if guild_id_str not in self.data["servers"]:
            self.data["servers"][guild_id_str] = {
                "channel_id": channel_id,
                "time": post_time,
                "enabled": True,
                "qotd_enabled": True,
                "fotd_enabled": True,
                "user_submissions": True
            }
        else:
            self.data["servers"][guild_id_str]["channel_id"] = channel_id
            self.data["servers"][guild_id_str]["time"] = post_time
        
        # Initialize used lists
        if guild_id_str not in self.data["used_questions"]:
            self.data["used_questions"][guild_id_str] = []
        if guild_id_str not in self.data["used_facts"]:
            self.data["used_facts"][guild_id_str] = []
        
        self.save_data()
    
    def get_server_config(self, guild_id: int) -> Optional[dict]:
        """Get server configuration"""
        return self.data["servers"].get(str(guild_id))
    
    def get_unused_question(self, guild_id: int) -> str:
        """Get a question that hasn't been used for this server"""
        guild_id_str = str(guild_id)
        used = self.data["used_questions"].get(guild_id_str, [])
        
        # Reset if all questions used
        if len(used) >= len(QOTD_BANK):
            self.data["used_questions"][guild_id_str] = []
            used = []
        
        # Get unused questions
        available_indices = [i for i in range(len(QOTD_BANK)) if i not in used]
        
        if not available_indices:
            available_indices = list(range(len(QOTD_BANK)))
        
        # Pick random unused question
        chosen_idx = random.choice(available_indices)
        self.data["used_questions"][guild_id_str].append(chosen_idx)
        self.save_data()
        
        return QOTD_BANK[chosen_idx]
    
    def get_unused_fact(self, guild_id: int) -> str:
        """Get a fact that hasn't been used for this server"""
        guild_id_str = str(guild_id)
        used = self.data["used_facts"].get(guild_id_str, [])
        
        # Reset if all facts used
        if len(used) >= len(FOTD_BANK):
            self.data["used_facts"][guild_id_str] = []
            used = []
        
        # Get unused facts
        available_indices = [i for i in range(len(FOTD_BANK)) if i not in used]
        
        if not available_indices:
            available_indices = list(range(len(FOTD_BANK)))
        
        # Pick random unused fact
        chosen_idx = random.choice(available_indices)
        self.data["used_facts"][guild_id_str].append(chosen_idx)
        self.save_data()
        
        return FOTD_BANK[chosen_idx]
    
    def add_user_question(self, user_id: int, username: str, question: str):
        """Add user-submitted question"""
        self.data["user_submissions"]["questions"].append({
            "user_id": user_id,
            "username": username,
            "content": question,
            "timestamp": datetime.now().isoformat()
        })
        self.save_data()
    
    def add_user_fact(self, user_id: int, username: str, fact: str):
        """Add user-submitted fact"""
        self.data["user_submissions"]["facts"].append({
            "user_id": user_id,
            "username": username,
            "content": fact,
            "timestamp": datetime.now().isoformat()
        })
        self.save_data()
    
    def flag_content(self, user_id: int, content: str, reason: str):
        """Flag content for review"""
        self.data["flagged_content"].append({
            "reporter_id": user_id,
            "content": content,
            "reason": reason,
            "timestamp": datetime.now().isoformat()
        })
        self.save_data()

# ============================================================================
# QOTD/FOTD COG
# ============================================================================

class QOTD_FOTD(commands.Cog):
    """Question and Fact of the Day system"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = QOTDDatabase()
        self.daily_post.start()
    
    def cog_unload(self):
        """Clean up when cog is unloaded"""
        self.daily_post.cancel()
    
    @tasks.loop(minutes=1)
    async def daily_post(self):
        """Check every minute if it's time to post QOTD/FOTD"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        
        for guild_id_str, config in self.db.data["servers"].items():
            if not config.get("enabled", True):
                continue
            
            # Check if it's time to post
            if current_time == config.get("time", "09:00"):
                guild_id = int(guild_id_str)
                channel_id = config.get("channel_id")
                
                if channel_id:
                    channel = self.bot.get_channel(channel_id)
                    if channel:
                        await self.post_daily_content(channel, guild_id, config)
    
    @daily_post.before_loop
    async def before_daily_post(self):
        """Wait until bot is ready"""
        await self.bot.wait_until_ready()
    
    async def post_daily_content(self, channel: discord.TextChannel, guild_id: int, config: dict):
        """Post QOTD and FOTD to a channel"""
        today = datetime.now().strftime("%B %d, %Y")
        
        # Create embed
        embed = discord.Embed(
            title="📅 Daily Content",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        
        # Add QOTD
        if config.get("qotd_enabled", True):
            question = self.db.get_unused_question(guild_id)
            embed.add_field(
                name="❓ Question of the Day",
                value=f"**{today}**\n{question}",
                inline=False
            )
        
        # Add FOTD
        if config.get("fotd_enabled", True):
            fact = self.db.get_unused_fact(guild_id)
            embed.add_field(
                name="💡 Fact of the Day",
                value=f"**{today}**\nDid you know? {fact}",
                inline=False
            )
        
        embed.set_footer(text="💬 Share your thoughts in the replies!")
        
        try:
            await channel.send(embed=embed)
        except Exception as e:
            print(f"Failed to post QOTD/FOTD to {guild_id}: {e}")
    
    # ========================================================================
    # SETUP COMMANDS
    # ========================================================================
    
    @app_commands.command(name="setup_qotd", description="Setup QOTD/FOTD for this server")
    @app_commands.describe(
        channel="Channel to post in",
        time="Time to post (HH:MM AM/PM format, e.g., 09:00 AM or 2:30 PM)"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_qotd(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        time: str = "09:00 AM"
    ):
        """Setup QOTD/FOTD system"""
        # Validate time format
        try:
            time_24 = convert_to_24_hour(time)
        except:
            await interaction.response.send_message(
                "❌ Invalid time format! Use HH:MM AM/PM format, e.g., 09:00 AM or 2:30 PM",
                ephemeral=True
            )
            return
        
        # Setup in database
        self.db.setup_server(interaction.guild.id, channel.id, time_24)
        
        embed = discord.Embed(
            title="✅ QOTD/FOTD Setup Complete!",
            description=f"Daily posts will be sent to {channel.mention} at **{convert_to_12_hour(time_24)}**",
            color=discord.Color.green()
        )
        embed.add_field(name="⚙️ Features Enabled", value="✅ Question of the Day\n✅ Fact of the Day\n✅ User Submissions", inline=False)
        embed.add_field(name="🔧 Configure", value="Use `/qotd_settings` to customize", inline=False)
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="qotd_settings", description="Configure QOTD/FOTD settings")
    @app_commands.describe(
        qotd="Enable/disable Question of the Day",
        fotd="Enable/disable Fact of the Day",
        user_submissions="Enable/disable user submissions"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def qotd_settings(
        self,
        interaction: discord.Interaction,
        qotd: Optional[bool] = None,
        fotd: Optional[bool] = None,
        user_submissions: Optional[bool] = None
    ):
        """Configure QOTD/FOTD settings"""
        config = self.db.get_server_config(interaction.guild.id)
        
        if not config:
            await interaction.response.send_message(
                "❌ QOTD/FOTD not set up! Use `/setup_qotd` first.",
                ephemeral=True
            )
            return
        
        guild_id_str = str(interaction.guild.id)
        
        # Update settings
        if qotd is not None:
            self.db.data["servers"][guild_id_str]["qotd_enabled"] = qotd
        if fotd is not None:
            self.db.data["servers"][guild_id_str]["fotd_enabled"] = fotd
        if user_submissions is not None:
            self.db.data["servers"][guild_id_str]["user_submissions"] = user_submissions
        
        self.db.save_data()
        
        # Get updated config
        config = self.db.data["servers"][guild_id_str]
        
        embed = discord.Embed(
            title="⚙️ QOTD/FOTD Settings Updated",
            color=discord.Color.blue()
        )
        embed.add_field(name="❓ Question of the Day", value="✅ Enabled" if config["qotd_enabled"] else "❌ Disabled", inline=True)
        embed.add_field(name="💡 Fact of the Day", value="✅ Enabled" if config["fotd_enabled"] else "❌ Disabled", inline=True)
        embed.add_field(name="👥 User Submissions", value="✅ Enabled" if config["user_submissions"] else "❌ Disabled", inline=True)
        
        await interaction.response.send_message(embed=embed)
    
    # ========================================================================
    # USER SUBMISSION COMMANDS
    # ========================================================================
    
    @app_commands.command(name="submit_qotd", description="Submit a question for Question of the Day")
    @app_commands.describe(question="Your question (max 500 characters)")
    async def submit_qotd(self, interaction: discord.Interaction, question: str):
        """Submit a QOTD"""
        # Check if submissions are enabled
        config = self.db.get_server_config(interaction.guild.id)
        if config and not config.get("user_submissions", True):
            await interaction.response.send_message(
                "❌ User submissions are disabled in this server!",
                ephemeral=True
            )
            return
        
        # Validate length
        if len(question) > 500:
            await interaction.response.send_message(
                f"❌ Question too long! ({len(question)}/500 characters)",
                ephemeral=True
            )
            return
        
        # Check for profanity
        if contains_profanity(question):
            await interaction.response.send_message(
                "❌ Your submission contains inappropriate content and cannot be posted.",
                ephemeral=True
            )
            return
        
        # Add to database
        self.db.add_user_question(interaction.user.id, str(interaction.user), question)
        
        # Post immediately to channel
        config = self.db.get_server_config(interaction.guild.id)
        if config:
            channel = self.bot.get_channel(config["channel_id"])
            if channel:
                embed = discord.Embed(
                    title="❓ Community Question",
                    description=question,
                    color=discord.Color.purple(),
                    timestamp=datetime.now()
                )
                embed.set_footer(text=f"Submitted by {interaction.user.name}")
                
                await channel.send(embed=embed)
        
        await interaction.response.send_message(
            "✅ Your question has been posted!",
            ephemeral=True
        )
    
    @app_commands.command(name="submit_fotd", description="Submit a fact for Fact of the Day")
    @app_commands.describe(fact="Your fact (max 500 characters)")
    async def submit_fotd(self, interaction: discord.Interaction, fact: str):
        """Submit a FOTD"""
        # Check if submissions are enabled
        config = self.db.get_server_config(interaction.guild.id)
        if config and not config.get("user_submissions", True):
            await interaction.response.send_message(
                "❌ User submissions are disabled in this server!",
                ephemeral=True
            )
            return
        
        # Validate length
        if len(fact) > 500:
            await interaction.response.send_message(
                f"❌ Fact too long! ({len(fact)}/500 characters)",
                ephemeral=True
            )
            return
        
        # Check for profanity
        if contains_profanity(fact):
            await interaction.response.send_message(
                "❌ Your submission contains inappropriate content and cannot be posted.",
                ephemeral=True
            )
            return
        
        # Add to database
        self.db.add_user_fact(interaction.user.id, str(interaction.user), fact)
        
        # Post immediately to channel
        config = self.db.get_server_config(interaction.guild.id)
        if config:
            channel = self.bot.get_channel(config["channel_id"])
            if channel:
                embed = discord.Embed(
                    title="💡 Community Fact",
                    description=f"Did you know? {fact}",
                    color=discord.Color.gold(),
                    timestamp=datetime.now()
                )
                embed.set_footer(text=f"Submitted by {interaction.user.name}")
                
                await channel.send(embed=embed)
        
        await interaction.response.send_message(
            "✅ Your fact has been posted!",
            ephemeral=True
        )
    
    @app_commands.command(name="report_content", description="Report inappropriate QOTD/FOTD content")
    @app_commands.describe(
        content="The inappropriate content",
        reason="Why you're reporting it"
    )
    async def report_content(self, interaction: discord.Interaction, content: str, reason: str):
        """Report inappropriate content"""
        self.db.flag_content(interaction.user.id, content, reason)
        
        await interaction.response.send_message(
            "✅ Content reported. Server admins have been notified.",
            ephemeral=True
        )
        
        # Notify admins (optional)
        config = self.db.get_server_config(interaction.guild.id)
        if config:
            channel = self.bot.get_channel(config["channel_id"])
            if channel and channel.permissions_for(interaction.guild.me).send_messages:
                embed = discord.Embed(
                    title="⚠️ Content Reported",
                    description=f"**Reporter:** {interaction.user.mention}\n**Reason:** {reason}\n**Content:** {content[:200]}",
                    color=discord.Color.red(),
                    timestamp=datetime.now()
                )
                # Send to admins only (you could also DM server owner)
                await channel.send(embed=embed)
    
    # ========================================================================
    # UTILITY COMMANDS
    # ========================================================================
    
    @app_commands.command(name="qotd_test", description="Test QOTD/FOTD immediately")
    @app_commands.checks.has_permissions(administrator=True)
    async def qotd_test(self, interaction: discord.Interaction):
        """Test QOTD/FOTD post immediately"""
        config = self.db.get_server_config(interaction.guild.id)
        
        if not config:
            await interaction.response.send_message(
                "❌ QOTD/FOTD not set up! Use `/setup_qotd` first.",
                ephemeral=True
            )
            return
        
        channel = self.bot.get_channel(config["channel_id"])
        if not channel:
            await interaction.response.send_message(
                "❌ Configured channel not found!",
                ephemeral=True
            )
            return
        
        await interaction.response.send_message("📤 Sending test post...", ephemeral=True)
        await self.post_daily_content(channel, interaction.guild.id, config)
    
    @app_commands.command(name="qotd_status", description="Check QOTD/FOTD status")
    async def qotd_status(self, interaction: discord.Interaction):
        """Check QOTD/FOTD status"""
        config = self.db.get_server_config(interaction.guild.id)
        
        if not config:
            await interaction.response.send_message(
                "❌ QOTD/FOTD not set up in this server!",
                ephemeral=True
            )
            return
        
        channel = self.bot.get_channel(config["channel_id"])
        channel_mention = channel.mention if channel else "❌ Channel not found"
        
        embed = discord.Embed(
            title="📊 QOTD/FOTD Status",
            color=discord.Color.blue()
        )
        embed.add_field(name="📍 Channel", value=channel_mention, inline=True)
        embed.add_field(name="⏰ Post Time", value=convert_to_12_hour(config.get("time", "09:00")), inline=True)
        embed.add_field(name="🔔 Enabled", value="✅ Yes" if config.get("enabled", True) else "❌ No", inline=True)
        embed.add_field(name="❓ QOTD", value="✅ Enabled" if config.get("qotd_enabled", True) else "❌ Disabled", inline=True)
        embed.add_field(name="💡 FOTD", value="✅ Enabled" if config.get("fotd_enabled", True) else "❌ Disabled", inline=True)
        embed.add_field(name="👥 Submissions", value="✅ Enabled" if config.get("user_submissions", True) else "❌ Disabled", inline=True)
        
        guild_id_str = str(interaction.guild.id)
        questions_used = len(self.db.data["used_questions"].get(guild_id_str, []))
        facts_used = len(self.db.data["used_facts"].get(guild_id_str, []))
        
        embed.add_field(name="📊 Questions Used", value=f"{questions_used}/{len(QOTD_BANK)}", inline=True)
        embed.add_field(name="📊 Facts Used", value=f"{facts_used}/{len(FOTD_BANK)}", inline=True)
        
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    """Setup function for cog"""
    await bot.add_cog(QOTD_FOTD(bot))