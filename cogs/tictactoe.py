"""
Tic Tac Toe Game Cog for Discord Bot
Classic 2-player Tic Tac Toe with button grid
"""

import discord
from discord import app_commands
from discord.ext import commands
from typing import Optional, List
from .game_utils import create_game_embed


class TicTacToeButton(discord.ui.Button):
    """Button for Tic Tac Toe grid"""
    
    def __init__(self, x: int, y: int):
        super().__init__(style=discord.ButtonStyle.gray, label="\u200b", row=y)
        self.x = x
        self.y = y
    
    async def callback(self, interaction: discord.Interaction):
        """Handle button click"""
        view: TicTacToeView = self.view
        
        # Check if it's this player's turn
        if interaction.user.id != view.current_player().id:
            await interaction.response.send_message("It's not your turn!", ephemeral=True)
            return
        
        # Check if spot is taken
        if view.board[self.y][self.x] != " ":
            await interaction.response.send_message("This spot is already taken!", ephemeral=True)
            return
        
        # Make move
        symbol = "X" if view.current_turn == 0 else "O"
        view.board[self.y][self.x] = symbol
        self.label = symbol
        self.style = discord.ButtonStyle.green if symbol == "X" else discord.ButtonStyle.red
        self.disabled = True
        
        # Check for winner
        winner = view.check_winner()
        if winner is not None:
            view.disable_all()
            embed = create_game_embed(
                title="🎉 Tic Tac Toe - Game Over!",
                description=f"👑 **{view.players[winner].mention} ({['X', 'O'][winner]}) wins!**",
                color=discord.Color.gold()
            )
            await interaction.response.edit_message(embed=embed, view=view)
            view.stop()
            return
        
        # Check for tie
        if view.is_board_full():
            view.disable_all()
            embed = create_game_embed(
                title="🤝 Tic Tac Toe - Game Over!",
                description="It's a tie! Well played!",
                color=discord.Color.gray()
            )
            await interaction.response.edit_message(embed=embed, view=view)
            view.stop()
            return
        
        # Next turn
        view.current_turn = 1 - view.current_turn
        embed = create_game_embed(
            title="❌⭕ Tic Tac Toe",
            description=f"**{view.players[0].mention} (X)** vs **{view.players[1].mention} (O)**\n\n"
                       f"**Current Turn:** {view.current_player().mention} ({['X', 'O'][view.current_turn]})",
            color=discord.Color.blue()
        )
        await interaction.response.edit_message(embed=embed, view=view)


class TicTacToeView(discord.ui.View):
    """View for Tic Tac Toe game"""
    
    def __init__(self, player1: discord.User, player2: discord.User):
        super().__init__(timeout=300)
        self.players = [player1, player2]
        self.current_turn = 0
        self.board = [[" " for _ in range(3)] for _ in range(3)]
        
        # Add buttons for 3x3 grid
        for y in range(3):
            for x in range(3):
                self.add_item(TicTacToeButton(x, y))
    
    def current_player(self) -> discord.User:
        """Get current player"""
        return self.players[self.current_turn]
    
    def check_winner(self) -> Optional[int]:
        """Check for winner, return player index or None"""
        # Check rows
        for row in self.board:
            if row[0] == row[1] == row[2] != " ":
                return 0 if row[0] == "X" else 1
        
        # Check columns
        for col in range(3):
            if self.board[0][col] == self.board[1][col] == self.board[2][col] != " ":
                return 0 if self.board[0][col] == "X" else 1
        
        # Check diagonals
        if self.board[0][0] == self.board[1][1] == self.board[2][2] != " ":
            return 0 if self.board[0][0] == "X" else 1
        if self.board[0][2] == self.board[1][1] == self.board[2][0] != " ":
            return 0 if self.board[0][2] == "X" else 1
        
        return None
    
    def is_board_full(self) -> bool:
        """Check if board is full (tie)"""
        return all(cell != " " for row in self.board for cell in row)
    
    def disable_all(self):
        """Disable all buttons"""
        for item in self.children:
            item.disabled = True


class TicTacToe(commands.Cog):
    """Tic Tac Toe game cog"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    
    @app_commands.command(name="tictactoe", description="Start a Tic Tac Toe game")
    @app_commands.describe(opponent="Player to challenge")
    async def tictactoe(self, interaction: discord.Interaction, opponent: discord.User):
        """Start Tic Tac Toe game"""
        # Validation
        if opponent.bot:
            await interaction.response.send_message("You can't play against a bot!", ephemeral=True)
            return
        
        if opponent.id == interaction.user.id:
            await interaction.response.send_message("You can't play against yourself!", ephemeral=True)
            return
        
        # Create game
        view = TicTacToeView(interaction.user, opponent)
        
        embed = create_game_embed(
            title="❌⭕ Tic Tac Toe",
            description=f"**{interaction.user.mention} (X)** vs **{opponent.mention} (O)**\n\n"
                       f"**Current Turn:** {interaction.user.mention} (X)\n\n"
                       f"Click a button to make your move!",
            color=discord.Color.blue()
        )
        
        await interaction.response.send_message(embed=embed, view=view)


async def setup(bot: commands.Bot):
    """Setup function for cog"""
    await bot.add_cog(TicTacToe(bot))