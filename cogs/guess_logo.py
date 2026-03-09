"""
Guess the Logo Game Cog for Discord Bot
2-player typing game where players guess company logos
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio
from typing import Optional, List, Dict
from .game_utils import create_game_embed

# Logo database - easily expandable
LOGO_DATABASE = [
    {
        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/2/2f/Google_2015_logo.svg/368px-Google_2015_logo.svg.png",
        "answer": "google",
        "hints": ["Search engine", "Tech giant", "Alphabet company"]
    },
    {
        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/fa/Apple_logo_black.svg/195px-Apple_logo_black.svg.png",
        "answer": "apple",
        "hints": ["Fruit logo", "iPhone maker", "Steve Jobs"]
    },
    {
        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/Amazon_logo.svg/320px-Amazon_logo.svg.png",
        "answer": "amazon",
        "hints": ["Online shopping", "Jeff Bezos", "Prime delivery"]
    },
    {
        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/08/Netflix_2015_logo.svg/340px-Netflix_2015_logo.svg.png",
        "answer": "netflix",
        "hints": ["Streaming service", "Red N", "Binge watching"]
    },
    {
        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/51/Facebook_f_logo_%282019%29.svg/200px-Facebook_f_logo_%282019%29.svg.png",
        "answer": "facebook",
        "hints": ["Social media", "Meta owns it", "Blue F"]
    },
    {
        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/Instagram_logo_2016.svg/264px-Instagram_logo_2016.svg.png",
        "answer": "instagram",
        "hints": ["Photo sharing", "Meta owns it", "Stories and reels"]
    },
    {
        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/6/6f/Logo_of_Twitter.svg/292px-Logo_of_Twitter.svg.png",
        "answer": "twitter",
        "hints": ["Blue bird", "Tweets", "Now called X"]
    },
    {
        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/YouTube_Logo_2017.svg/320px-YouTube_Logo_2017.svg.png",
        "answer": "youtube",
        "hints": ["Video platform", "Red play button", "Google owns it"]
    },
    {
        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/5e/WhatsApp_icon.png/240px-WhatsApp_icon.png",
        "answer": "whatsapp",
        "hints": ["Messaging app", "Green phone icon", "Meta owns it"]
    },
    {
        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/82/Telegram_logo.svg/240px-Telegram_logo.svg.png",
        "answer": "telegram",
        "hints": ["Messaging app", "Paper plane", "Secure chat"]
    },
]


class GuessLogoGame:
    """Guess the Logo game logic"""
    
    def __init__(self, player1: discord.User, player2: discord.User):
        self.players = [player1, player2]
        self.scores = {player1.id: 0, player2.id: 0}
        self.current_logo = None
        self.round_num = 0
        self.max_rounds = 5
        self.used_logos = []
    
    def get_new_logo(self) -> Dict:
        """Get a new logo that hasn't been used"""
        available = [logo for logo in LOGO_DATABASE if logo not in self.used_logos]
        
        if not available:
            # Reset if all logos have been used
            self.used_logos = []
            available = LOGO_DATABASE
        
        self.current_logo = random.choice(available)
        self.used_logos.append(self.current_logo)
        self.round_num += 1
        
        return self.current_logo
    
    def check_answer(self, guess: str) -> bool:
        """Check if guess is correct"""
        if not self.current_logo:
            return False
        return guess.lower().strip() == self.current_logo["answer"].lower()
    
    def get_winner(self) -> Optional[discord.User]:
        """Get winner if game is over"""
        if self.round_num >= self.max_rounds:
            scores_list = [(p, self.scores[p.id]) for p in self.players]
            scores_list.sort(key=lambda x: x[1], reverse=True)
            
            # Check for tie
            if scores_list[0][1] > scores_list[1][1]:
                return scores_list[0][0]
            return None  # Tie
        return None
    
    def is_game_over(self) -> bool:
        """Check if game is over"""
        return self.round_num >= self.max_rounds


class GuessLogo(commands.Cog):
    """Guess the Logo game cog"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.active_games = {}  # Track active games by channel
    
    @app_commands.command(name="guess_logo", description="Guess the logo game (2 players)")
    @app_commands.describe(opponent="Player to challenge")
    async def guess_logo(self, interaction: discord.Interaction, opponent: discord.User):
        """Start Guess the Logo game"""
        # Validation
        if opponent.bot:
            await interaction.response.send_message("You can't play against a bot!", ephemeral=True)
            return
        
        if opponent.id == interaction.user.id:
            await interaction.response.send_message("You can't play against yourself!", ephemeral=True)
            return
        
        # Check if channel already has active game
        if interaction.channel.id in self.active_games:
            await interaction.response.send_message(
                "There's already an active game in this channel!",
                ephemeral=True
            )
            return
        
        # Create game
        game = GuessLogoGame(interaction.user, opponent)
        game.get_new_logo()
        
        # Show first logo
        embed = create_game_embed(
            title="🔍 Guess the Logo!",
            description=f"**Round {game.round_num}/{game.max_rounds}**\n"
                       f"**Players:** {interaction.user.mention} vs {opponent.mention}\n\n"
                       f"Type your answer in chat!\n\n"
                       f"**Hint:** {game.current_logo['hints'][0]}",
            color=discord.Color.purple()
        )
        embed.set_image(url=game.current_logo["url"])
        embed.add_field(
            name="📊 Scores",
            value=f"{interaction.user.mention}: {game.scores[interaction.user.id]} | "
                  f"{opponent.mention}: {game.scores[opponent.id]}"
        )
        
        await interaction.response.send_message(embed=embed)
        
        # Store game
        self.active_games[interaction.channel.id] = {
            "game": game,
            "interaction": interaction
        }
        
        # Start listening for answers
        await self.game_loop(interaction, game)
    
    async def game_loop(self, interaction: discord.Interaction, game: GuessLogoGame):
        """Main game loop for listening to player answers"""
        
        def check(m):
            """Check if message is from a player in this channel"""
            return (m.author.id in [p.id for p in game.players] and 
                    m.channel.id == interaction.channel.id)
        
        try:
            while not game.is_game_over():
                # Wait for answer (60 second timeout per round)
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=60.0)
                    
                    # Check answer
                    if game.check_answer(msg.content):
                        # Correct answer!
                        game.scores[msg.author.id] += 1
                        await msg.add_reaction("✅")
                        await interaction.channel.send(
                            f"✅ Correct! **{msg.author.mention}** gets a point!"
                        )
                        
                        # Check if game is over
                        if game.is_game_over():
                            await self.end_game(interaction, game)
                            break
                        
                        # Next round
                        await asyncio.sleep(2)
                        game.get_new_logo()
                        
                        # Show next logo
                        embed = create_game_embed(
                            title="🔍 Guess the Logo!",
                            description=f"**Round {game.round_num}/{game.max_rounds}**\n\n"
                                       f"Type your answer in chat!\n\n"
                                       f"**Hint:** {game.current_logo['hints'][0]}",
                            color=discord.Color.purple()
                        )
                        embed.set_image(url=game.current_logo["url"])
                        embed.add_field(
                            name="📊 Scores",
                            value=f"{game.players[0].mention}: {game.scores[game.players[0].id]} | "
                                  f"{game.players[1].mention}: {game.scores[game.players[1].id]}"
                        )
                        
                        await interaction.edit_original_response(embed=embed)
                    else:
                        # Wrong answer
                        await msg.add_reaction("❌")
                
                except asyncio.TimeoutError:
                    # Round timed out
                    await interaction.channel.send(
                        f"⏱️ Time's up! The answer was: **{game.current_logo['answer']}**"
                    )
                    
                    # Move to next round or end game
                    if game.is_game_over():
                        await self.end_game(interaction, game)
                        break
                    
                    await asyncio.sleep(2)
                    game.get_new_logo()
                    
                    # Show next logo
                    embed = create_game_embed(
                        title="🔍 Guess the Logo!",
                        description=f"**Round {game.round_num}/{game.max_rounds}**\n\n"
                                   f"Type your answer in chat!\n\n"
                                   f"**Hint:** {game.current_logo['hints'][0]}",
                        color=discord.Color.purple()
                    )
                    embed.set_image(url=game.current_logo["url"])
                    embed.add_field(
                        name="📊 Scores",
                        value=f"{game.players[0].mention}: {game.scores[game.players[0].id]} | "
                              f"{game.players[1].mention}: {game.scores[game.players[1].id]}"
                    )
                    
                    await interaction.edit_original_response(embed=embed)
        
        finally:
            # Clean up
            if interaction.channel.id in self.active_games:
                del self.active_games[interaction.channel.id]
    
    async def end_game(self, interaction: discord.Interaction, game: GuessLogoGame):
        """End the game and show results"""
        winner = game.get_winner()
        
        if winner:
            description = f"👑 **{winner.mention} wins!**\n\n"
        else:
            description = "🤝 **It's a tie!**\n\n"
        
        description += f"**Final Scores:**\n"
        description += f"{game.players[0].mention}: {game.scores[game.players[0].id]} points\n"
        description += f"{game.players[1].mention}: {game.scores[game.players[1].id]} points"
        
        embed = create_game_embed(
            title="🎉 Game Over!",
            description=description,
            color=discord.Color.gold()
        )
        
        await interaction.edit_original_response(embed=embed)
        
        # Clean up
        if interaction.channel.id in self.active_games:
            del self.active_games[interaction.channel.id]


async def setup(bot: commands.Bot):
    """Setup function for cog"""
    await bot.add_cog(GuessLogo(bot))