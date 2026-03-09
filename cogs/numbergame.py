import discord
from discord.ext import commands
from discord import app_commands, ui
import random
import asyncio
from typing import Optional, List, Tuple

# --------------------------
# Data Structures
# --------------------------

class GameSession:
    """Class to hold the state of a specific game channel."""
    def __init__(self, channel_id: int, player1: discord.Member, player2: discord.Member, target_number: str, is_bot_game: bool):
        self.channel_id = channel_id
        self.player1 = player1  # The challenger
        self.player2 = player2  # Opponent or bot
        self.target_number = target_number
        self.is_bot_game = is_bot_game
        self.current_turn = player1
        self.guesses: List[Tuple[discord.Member, str, int]] = []  # List of (player, guess, correct_positions)
        self.game_over = False
        self.timer_task: Optional[asyncio.Task] = None

# --------------------------
# UI Modals
# --------------------------

class CustomNumberModal(ui.Modal, title="Set Custom Number"):
    number_input = ui.TextInput(
        label="Enter 4 Digits",
        placeholder="e.g., 1234",
        min_length=4,
        max_length=4,
        required=True
    )

    def __init__(self, cog, opponent, is_bot_game):
        super().__init__()
        self.cog = cog
        self.opponent = opponent
        self.is_bot_game = is_bot_game

    async def on_submit(self, interaction: discord.Interaction):
        value = self.number_input.value
        if not value.isdigit():
            await interaction.response.send_message("[FAIL] Input must be numbers only.", ephemeral=True)
            return

        # Start the game via the Cog
        await self.cog.start_game(
            interaction=interaction, 
            channel=interaction.channel,
            player1=interaction.user,
            player2=self.opponent,
            target_number=value,
            is_bot_game=self.is_bot_game
        )

# --------------------------
# Main Cog
# --------------------------

class NumberGame(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_games = {}  # {channel_id: GameSession}

    @staticmethod
    def generate_number() -> str:
        return str(random.randint(0, 9999)).zfill(4)

    @staticmethod
    def check_guess(target: str, guess: str) -> int:
        if len(guess) != 4 or not guess.isdigit(): return -1
        return sum(1 for i in range(4) if target[i] == guess[i])

    @app_commands.command(name="numbergame", description="Play the 4-digit number guessing game")
    @app_commands.describe(
        opponent="The player you want to challenge (leave empty for bot)",
        customnumber="Set your own number? (True/False)"
    )
    async def numbergame(
        self, 
        interaction: discord.Interaction, 
        opponent: Optional[discord.Member] = None,
        customnumber: bool = False
    ):
        if interaction.channel_id in self.active_games:
            await interaction.response.send_message("[FAIL] Game already running here!", ephemeral=True)
            return

        is_bot_game = False
        if opponent is None or opponent.bot or opponent == interaction.user:
            is_bot_game = True
            opponent = self.bot.user

        if customnumber:
            await interaction.response.send_modal(CustomNumberModal(self, opponent, is_bot_game))
        else:
            target = self.generate_number()
            await self.start_game(interaction, interaction.channel, interaction.user, opponent, target, is_bot_game)

    async def start_game(self, interaction, channel, player1, player2, target_number, is_bot_game):
        game = GameSession(channel.id, player1, player2, target_number, is_bot_game)
        self.active_games[channel.id] = game

        embed = discord.Embed(title="🎮 Number Game Started!", color=0x57F287)
        if is_bot_game:
            embed.description = f"**{player1.mention} vs Bot**\nI picked a number.\nType guesses (e.g. `1234`) here."
        else:
            embed.description = f"**{player1.mention} vs {player2.mention}**\nNumber set! Take turns guessing.\n{player1.mention} goes first!"
        
        embed.set_footer(text="5 minutes to play!")

        if interaction.response.is_done():
            await interaction.followup.send(embed=embed)
        else:
            await interaction.response.send_message(embed=embed)

        game.timer_task = asyncio.create_task(self.game_timer(channel.id))

    async def game_timer(self, channel_id):
        try:
            await asyncio.sleep(300)
            if channel_id in self.active_games:
                game = self.active_games[channel_id]
                if not game.game_over:
                    await self.end_game(self.bot.get_channel(channel_id), game, reason="timeout")
        except asyncio.CancelledError:
            pass

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot: return
        if message.channel.id in self.active_games:
            await self.handle_game_message(message)

    async def handle_game_message(self, message):
        game = self.active_games[message.channel.id]
        content = message.content.strip().lower()

        if content == "list":
            await self.show_guess_list(message.channel, game)
            return
        
        if content == "end game":
            await self.end_game(message.channel, game, reason="forfeit", forfeiter=message.author)
            return

        if len(content) != 4 or not content.isdigit():
            return 

        if not game.is_bot_game:
            if message.author not in [game.player1, game.player2]: return
            if message.author != game.current_turn: return
        elif message.author != game.player1:
            return

        correct = self.check_guess(game.target_number, content)
        game.guesses.append((message.author, content, correct))

        if correct == 4:
            await self.end_game(message.channel, game, reason="win", winner=message.author)
            return

        embed = discord.Embed(color=0x5865F2, description=f"Guess: **{content}** → **{correct}** correct positions")
        await message.channel.send(embed=embed)

        if not game.is_bot_game:
            game.current_turn = game.player2 if game.current_turn == game.player1 else game.player1

    async def show_guess_list(self, channel, game):
        if not game.guesses:
            await channel.send("No guesses yet!")
            return
        
        txt = ""
        for i, (p, g, c) in enumerate(game.guesses, 1):
            txt += f"`{i}.` **{g}** ({c}[OK]) - {p.display_name}\n"
        
        embed = discord.Embed(title="History", description=txt[:4000], color=0x5865F2)
        await channel.send(embed=embed)

    async def end_game(self, channel, game, reason, winner=None, forfeiter=None):
        game.game_over = True
        if game.timer_task: game.timer_task.cancel()

        embed = discord.Embed(title="Game Over")
        if reason == "win":
            embed.color = 0x57F287
            embed.description = f"🎉 **{winner.mention} Won!**\nNumber: **{game.target_number}**"
        elif reason == "timeout":
            embed.color = 0xED4245
            embed.description = f"⏰ Time's up!\nNumber: **{game.target_number}**"
        elif reason == "forfeit":
            embed.color = 0xFEE75C
            embed.description = f"🏳️ Gave up.\nNumber: **{game.target_number}**"

        await channel.send(embed=embed)
        del self.active_games[channel.id]

async def setup(bot):
    await bot.add_cog(NumberGame(bot))