import discord
from discord.ext import commands
from discord import app_commands
import random
import asyncio
from typing import Optional, Dict, List, Tuple

class Game2048:
    """Core 2048 game logic"""
    
    def __init__(self):
        self.grid = [[0] * 4 for _ in range(4)]
        self.score = 0
        self.game_over = False
        self.won = False
        self.spawn_tile()
        self.spawn_tile()
    
    def spawn_tile(self):
        """Spawn a new tile (90% chance of 2, 10% chance of 4)"""
        empty_cells = [(i, j) for i in range(4) for j in range(4) if self.grid[i][j] == 0]
        if empty_cells:
            i, j = random.choice(empty_cells)
            self.grid[i][j] = 2 if random.random() < 0.9 else 4
    
    def compress(self, grid):
        """Move all tiles to the left, removing zeros"""
        new_grid = [[0] * 4 for _ in range(4)]
        for i in range(4):
            pos = 0
            for j in range(4):
                if grid[i][j] != 0:
                    new_grid[i][pos] = grid[i][j]
                    pos += 1
        return new_grid
    
    def merge(self, grid):
        """Merge adjacent equal tiles"""
        changed = False
        for i in range(4):
            for j in range(3):
                if grid[i][j] == grid[i][j + 1] and grid[i][j] != 0:
                    grid[i][j] *= 2
                    grid[i][j + 1] = 0
                    self.score += grid[i][j]
                    changed = True
                    
                    # Check for win condition
                    if grid[i][j] == 2048:
                        self.won = True
        return grid, changed
    
    def reverse(self, grid):
        """Reverse each row"""
        return [row[::-1] for row in grid]
    
    def transpose(self, grid):
        """Transpose the grid"""
        return [list(row) for row in zip(*grid)]
    
    def move_left(self):
        """Move tiles left"""
        original = [row[:] for row in self.grid]
        self.grid = self.compress(self.grid)
        self.grid, changed = self.merge(self.grid)
        self.grid = self.compress(self.grid)
        
        # Check if grid changed
        moved = original != self.grid
        
        if moved:
            self.spawn_tile()
            if not self.can_move():
                self.game_over = True
        
        return moved
    
    def move_right(self):
        """Move tiles right"""
        self.grid = self.reverse(self.grid)
        moved = self.move_left()
        self.grid = self.reverse(self.grid)
        return moved
    
    def move_up(self):
        """Move tiles up"""
        self.grid = self.transpose(self.grid)
        moved = self.move_left()
        self.grid = self.transpose(self.grid)
        return moved
    
    def move_down(self):
        """Move tiles down"""
        self.grid = self.transpose(self.grid)
        moved = self.move_right()
        self.grid = self.transpose(self.grid)
        return moved
    
    def can_move(self):
        """Check if any moves are possible"""
        # Check for empty cells
        for i in range(4):
            for j in range(4):
                if self.grid[i][j] == 0:
                    return True
        
        # Check for possible merges horizontally
        for i in range(4):
            for j in range(3):
                if self.grid[i][j] == self.grid[i][j + 1]:
                    return True
        
        # Check for possible merges vertically
        for i in range(3):
            for j in range(4):
                if self.grid[i][j] == self.grid[i + 1][j]:
                    return True
        
        return False
    
    def get_max_tile(self):
        """Get the highest tile value"""
        return max(max(row) for row in self.grid)
    
    def format_grid(self):
        """Format grid as a string with emojis"""
        # Emoji mapping for tiles
        tile_emojis = {
            0: "⬜",
            2: "2️⃣",
            4: "4️⃣",
            8: "8️⃣",
            16: "🟧",
            32: "🟨",
            64: "🟦",
            128: "🟪",
            256: "🟫",
            512: "🟩",
            1024: "🔴",
            2048: "⭐",
            4096: "💎",
            8192: "👑"
        }
        
        result = ""
        for row in self.grid:
            for cell in row:
                if cell in tile_emojis:
                    result += tile_emojis[cell]
                elif cell > 0:
                    result += "🔥"  # For tiles beyond 8192
                else:
                    result += "⬜"
            result += "\n"
        
        return result

class Game2048View(discord.ui.View):
    """Discord UI View for 2048 game controls"""
    
    def __init__(self, game: Game2048, user_id: int, cog):
        super().__init__(timeout=300)  # 5 minute timeout
        self.game = game
        self.user_id = user_id
        self.cog = cog
        self.message: Optional[discord.Message] = None
        self.last_interaction_time = asyncio.get_event_loop().time()
    
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """Only allow the game owner to interact"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "❌ This isn't your game! Start your own with `/2048`",
                ephemeral=True
            )
            return False
        return True
    
    async def update_game_display(self, interaction: discord.Interaction):
        """Update the game board display"""
        self.last_interaction_time = asyncio.get_event_loop().time()
        
        # Create embed
        if self.game.won and not self.game.game_over:
            embed = discord.Embed(
                title="🎉 YOU WON! 2048 Reached!",
                description=self.game.format_grid(),
                color=discord.Color.gold()
            )
            embed.add_field(name="🏆 Score", value=f"**{self.game.score:,}**", inline=True)
            embed.add_field(name="🔢 Max Tile", value=f"**{self.game.get_max_tile()}**", inline=True)
            embed.set_footer(text="You can continue playing or restart!")
            
            # Disable movement buttons but keep restart
            for item in self.children:
                if isinstance(item, discord.ui.Button) and item.custom_id != "restart":
                    item.disabled = False  # Allow continuing
        
        elif self.game.game_over:
            embed = discord.Embed(
                title="💀 Game Over!",
                description=self.game.format_grid(),
                color=discord.Color.red()
            )
            embed.add_field(name="📊 Final Score", value=f"**{self.game.score:,}**", inline=True)
            embed.add_field(name="🔢 Max Tile", value=f"**{self.game.get_max_tile()}**", inline=True)
            embed.set_footer(text="No more moves available! Click 🔄 to play again")
            
            # Disable all buttons except restart
            for item in self.children:
                if isinstance(item, discord.ui.Button) and item.custom_id != "restart":
                    item.disabled = True
            
            # Update leaderboard
            await self.cog.update_leaderboard(self.user_id, self.game.score)
        
        else:
            embed = discord.Embed(
                title="🎮 2048 Game",
                description=self.game.format_grid(),
                color=discord.Color.blue()
            )
            embed.add_field(name="🏆 Score", value=f"**{self.game.score:,}**", inline=True)
            embed.add_field(name="🔢 Max Tile", value=f"**{self.game.get_max_tile()}**", inline=True)
            
            # Show user's high score
            high_score = self.cog.get_user_high_score(self.user_id)
            if high_score > 0:
                embed.add_field(name="🥇 Your Best", value=f"**{high_score:,}**", inline=True)
            
            embed.set_footer(text="Use arrow buttons to play • Game times out after 5 min of inactivity")
        
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(emoji="⬆️", style=discord.ButtonStyle.primary, custom_id="up", row=0)
    async def up_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.game.move_up() or not self.game.can_move():
            await self.update_game_display(interaction)
        else:
            await interaction.response.send_message("⚠️ Can't move up!", ephemeral=True)
    
    @discord.ui.button(emoji="⬇️", style=discord.ButtonStyle.primary, custom_id="down", row=0)
    async def down_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.game.move_down() or not self.game.can_move():
            await self.update_game_display(interaction)
        else:
            await interaction.response.send_message("⚠️ Can't move down!", ephemeral=True)
    
    @discord.ui.button(emoji="⬅️", style=discord.ButtonStyle.primary, custom_id="left", row=0)
    async def left_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.game.move_left() or not self.game.can_move():
            await self.update_game_display(interaction)
        else:
            await interaction.response.send_message("⚠️ Can't move left!", ephemeral=True)
    
    @discord.ui.button(emoji="➡️", style=discord.ButtonStyle.primary, custom_id="right", row=0)
    async def right_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.game.move_right() or not self.game.can_move():
            await self.update_game_display(interaction)
        else:
            await interaction.response.send_message("⚠️ Can't move right!", ephemeral=True)
    
    @discord.ui.button(emoji="🔄", label="Restart", style=discord.ButtonStyle.success, custom_id="restart", row=1)
    async def restart_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Restart the game"""
        # Update leaderboard with current score before restarting
        if self.game.score > 0:
            await self.cog.update_leaderboard(self.user_id, self.game.score)
        
        # Create new game
        self.game = Game2048()
        
        # Re-enable all buttons
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = False
        
        await self.update_game_display(interaction)
    
    @discord.ui.button(emoji="🏆", label="Leaderboard", style=discord.ButtonStyle.secondary, custom_id="leaderboard", row=1)
    async def leaderboard_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show the leaderboard"""
        await interaction.response.send_message(
            embed=self.cog.create_leaderboard_embed(),
            ephemeral=True
        )
    
    @discord.ui.button(emoji="❌", label="Quit", style=discord.ButtonStyle.danger, custom_id="quit", row=1)
    async def quit_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Quit the game"""
        # Update leaderboard before quitting
        if self.game.score > 0:
            await self.cog.update_leaderboard(self.user_id, self.game.score)
        
        # Remove from active games
        if self.user_id in self.cog.active_games:
            del self.cog.active_games[self.user_id]
        
        embed = discord.Embed(
            title="👋 Game Ended",
            description=f"**Final Score:** {self.game.score:,}\n**Max Tile:** {self.game.get_max_tile()}",
            color=discord.Color.greyple()
        )
        
        await interaction.response.edit_message(embed=embed, view=None)
        self.stop()
    
    async def on_timeout(self):
        """Handle view timeout"""
        if self.message:
            try:
                # Update leaderboard before timeout
                if self.game.score > 0:
                    await self.cog.update_leaderboard(self.user_id, self.game.score)
                
                # Remove from active games
                if self.user_id in self.cog.active_games:
                    del self.cog.active_games[self.user_id]
                
                embed = discord.Embed(
                    title="⏰ Game Timed Out",
                    description=f"Game ended due to inactivity.\n\n**Final Score:** {self.game.score:,}\n**Max Tile:** {self.game.get_max_tile()}",
                    color=discord.Color.orange()
                )
                await self.message.edit(embed=embed, view=None)
            except:
                pass

class Games2048(commands.Cog):
    """2048 game cog with leaderboard support"""
    
    def __init__(self, bot):
        self.bot = bot
        self.active_games: Dict[int, Game2048View] = {}  # user_id -> Game2048View
        self.leaderboard: Dict[int, int] = {}  # user_id -> high_score
        print("   [OK] 2048 Game cog loaded successfully")
    
    def get_user_high_score(self, user_id: int) -> int:
        """Get a user's high score"""
        return self.leaderboard.get(user_id, 0)
    
    async def update_leaderboard(self, user_id: int, score: int):
        """Update leaderboard if score is higher than previous best"""
        current_high = self.leaderboard.get(user_id, 0)
        if score > current_high:
            self.leaderboard[user_id] = score
            return True
        return False
    
    def create_leaderboard_embed(self) -> discord.Embed:
        """Create leaderboard embed"""
        if not self.leaderboard:
            embed = discord.Embed(
                title="🏆 2048 Leaderboard",
                description="No scores yet! Be the first to play!",
                color=discord.Color.gold()
            )
            return embed
        
        # Sort by score (descending)
        sorted_scores = sorted(self.leaderboard.items(), key=lambda x: x[1], reverse=True)
        
        embed = discord.Embed(
            title="🏆 2048 Leaderboard",
            description="Top players and their highest scores",
            color=discord.Color.gold()
        )
        
        medals = ["🥇", "🥈", "🥉"]
        
        leaderboard_text = ""
        for idx, (user_id, score) in enumerate(sorted_scores[:10], 1):
            medal = medals[idx - 1] if idx <= 3 else f"**{idx}.**"
            leaderboard_text += f"{medal} <@{user_id}>: **{score:,}** points\n"
        
        embed.add_field(name="Rankings", value=leaderboard_text, inline=False)
        embed.set_footer(text=f"Total players: {len(self.leaderboard)}")
        
        return embed
    
    @app_commands.command(name="2048", description="🎮 Play the classic 2048 puzzle game!")
    async def play_2048(self, interaction: discord.Interaction):
        """Start a new 2048 game"""
        user_id = interaction.user.id
        
        # Check if user already has an active game
        if user_id in self.active_games:
            await interaction.response.send_message(
                "❌ You already have an active 2048 game! Finish or quit that one first.",
                ephemeral=True
            )
            return
        
        # Create new game
        game = Game2048()
        view = Game2048View(game, user_id, self)
        
        # Store in active games
        self.active_games[user_id] = view
        
        # Create initial embed
        embed = discord.Embed(
            title="🎮 2048 Game",
            description=game.format_grid(),
            color=discord.Color.blue()
        )
        embed.add_field(name="🏆 Score", value=f"**{game.score:,}**", inline=True)
        embed.add_field(name="🔢 Max Tile", value=f"**{game.get_max_tile()}**", inline=True)
        
        # Show user's high score
        high_score = self.get_user_high_score(user_id)
        if high_score > 0:
            embed.add_field(name="🥇 Your Best", value=f"**{high_score:,}**", inline=True)
        
        embed.add_field(
            name="📖 How to Play",
            value="Use arrow buttons to slide tiles. Merge identical numbers to create higher values. Reach **2048** to win!",
            inline=False
        )
        embed.set_footer(text="Use arrow buttons to play • Game times out after 5 min of inactivity")
        
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()
    
    @app_commands.command(name="2048leaderboard", description="🏆 View the 2048 high score leaderboard")
    async def leaderboard_2048(self, interaction: discord.Interaction):
        """Display the 2048 leaderboard"""
        await interaction.response.send_message(embed=self.create_leaderboard_embed())
    
    @app_commands.command(name="2048stats", description="📊 View your 2048 statistics")
    async def stats_2048(self, interaction: discord.Interaction, user: Optional[discord.User] = None):
        """View 2048 statistics for yourself or another user"""
        target_user = user or interaction.user
        user_id = target_user.id
        
        high_score = self.get_user_high_score(user_id)
        
        if high_score == 0:
            await interaction.response.send_message(
                f"📊 {target_user.mention} hasn't played 2048 yet!",
                ephemeral=True
            )
            return
        
        # Calculate rank
        sorted_scores = sorted(self.leaderboard.items(), key=lambda x: x[1], reverse=True)
        rank = next((i + 1 for i, (uid, _) in enumerate(sorted_scores) if uid == user_id), None)
        
        embed = discord.Embed(
            title=f"📊 2048 Stats for {target_user.display_name}",
            color=discord.Color.blue()
        )
        embed.set_thumbnail(url=target_user.display_avatar.url)
        embed.add_field(name="🏆 High Score", value=f"**{high_score:,}**", inline=True)
        embed.add_field(name="📈 Rank", value=f"**#{rank}** / {len(self.leaderboard)}", inline=True)
        
        # Check if currently playing
        if user_id in self.active_games:
            embed.add_field(name="🎮 Status", value="**Currently Playing**", inline=True)
        
        await interaction.response.send_message(embed=embed)

# Required setup function for the cog
async def setup(bot):
    await bot.add_cog(Games2048(bot))