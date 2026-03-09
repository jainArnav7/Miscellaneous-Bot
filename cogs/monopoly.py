"""
Enhanced Monopoly: Electronic Banking
- Beautiful visual board display
- New messages each turn (no editing)
- Fixed bugs and race conditions
- Improved UI/UX with better buttons
- Stable game logic
"""

import discord
from discord.ext import commands
from discord import app_commands
from discord.ui import View, Button, Select
import asyncio
import random
from typing import List, Dict, Optional, Set
from dataclasses import dataclass

# ============================================================================
# GAME DATA MODELS
# ============================================================================

@dataclass
class Property:
    index: int
    name: str
    price: int
    base_rent: int
    upgrade_cost: int
    color: str
    emoji: str
    special: Optional[str] = None
    owner_id: Optional[int] = None
    upgrades: int = 0
    
    @property
    def rent(self) -> int:
        return self.base_rent * (1 + self.upgrades)


class Player:
    def __init__(self, user: discord.User, color_emoji: str):
        self.user = user
        self.color_emoji = color_emoji
        self.balance: int = 1500
        self.position: int = 0
        self.in_jail: bool = False
        self.jail_turns: int = 0
        self.doubles_count: int = 0
        self.properties: Set[int] = set()
        self.bankrupt: bool = False
        self.achievements: Set[str] = set()
    
    def net_worth(self, board: List[Property]) -> int:
        prop_value = sum(
            board[i].price + board[i].upgrades * board[i].upgrade_cost
            for i in self.properties
        )
        return self.balance + prop_value


class Game:
    def __init__(self, host_id: int, channel: discord.TextChannel):
        self.host_id = host_id
        self.channel = channel
        self.players: List[Player] = []
        self.spectators: Set[int] = set()
        self.board: List[Property] = self._create_board()
        self.current_turn_idx: int = 0
        self.started: bool = False
        self.ended: bool = False
        self.lock = asyncio.Lock()
        self.last_roll: Optional[tuple] = None
        self.turn_timeout_task: Optional[asyncio.Task] = None
        self.waiting_for_action: bool = False
        
        # Player color emojis
        self.player_colors = ["🔴", "🔵", "🟢", "🟡", "🟣", "🟠"]
    
    def _create_board(self) -> List[Property]:
        """Create a 24-tile board with variety"""
        return [
            # GO Corner
            Property(0, "GO", 0, 0, 0, "🟩", "🏁", special="go"),
            Property(1, "Mediterranean Ave", 60, 6, 50, "🟤", "🏘️"),
            Property(2, "Chance", 0, 0, 0, "❓", "❓", special="event"),
            Property(3, "Baltic Ave", 60, 8, 50, "🟤", "🏘️"),
            Property(4, "Income Tax", 0, 0, 0, "💸", "💸", special="tax"),
            Property(5, "Reading Railroad", 200, 25, 0, "⚫", "🚂", special="railroad"),
            
            # Side 1
            Property(6, "Oriental Ave", 100, 10, 50, "🔵", "🏙️"),
            Property(7, "Community Chest", 0, 0, 0, "📦", "📦", special="event"),
            Property(8, "Vermont Ave", 100, 10, 50, "🔵", "🏙️"),
            Property(9, "Connecticut Ave", 120, 12, 60, "🔵", "🏙️"),
            
            # Jail Corner
            Property(10, "Jail", 0, 0, 0, "🚔", "🚔", special="jail"),
            Property(11, "St. Charles Place", 140, 14, 100, "🟣", "🏛️"),
            Property(12, "Electric Company", 150, 20, 0, "⚡", "⚡", special="utility"),
            Property(13, "States Ave", 140, 14, 100, "🟣", "🏛️"),
            Property(14, "Virginia Ave", 160, 16, 100, "🟣", "🏛️"),
            Property(15, "Pennsylvania Railroad", 200, 25, 0, "⚫", "🚂", special="railroad"),
            
            # Side 2
            Property(16, "St. James Place", 180, 18, 100, "🟠", "🌆"),
            Property(17, "Chance", 0, 0, 0, "❓", "❓", special="event"),
            Property(18, "Tennessee Ave", 180, 18, 100, "🟠", "🌆"),
            Property(19, "New York Ave", 200, 20, 100, "🟠", "🌆"),
            
            # Free Parking Corner
            Property(20, "Free Parking", 0, 0, 0, "🅿️", "🅿️", special="free_parking"),
            Property(21, "Kentucky Ave", 220, 22, 150, "🔴", "🏢"),
            Property(22, "Indiana Ave", 220, 22, 150, "🔴", "🏢"),
            Property(23, "Illinois Ave", 240, 24, 150, "🔴", "🏢"),
        ]
    
    def get_player(self, user_id: int) -> Optional[Player]:
        for p in self.players:
            if p.user.id == user_id:
                return p
        return None
    
    def alive_players(self) -> List[Player]:
        return [p for p in self.players if not p.bankrupt]
    
    def current_player(self) -> Optional[Player]:
        if not self.players or self.ended:
            return None
        alive = self.alive_players()
        if not alive:
            return None
        return alive[self.current_turn_idx % len(alive)]
    
    def next_turn(self):
        """Advance to next player"""
        alive = self.alive_players()
        if alive:
            self.current_turn_idx = (self.current_turn_idx + 1) % len(alive)
        self.waiting_for_action = False


# ============================================================================
# GLOBAL GAME STATE
# ============================================================================

games_by_channel: Dict[int, Game] = {}


# ============================================================================
# VISUAL BOARD BUILDER
# ============================================================================

def build_visual_board(game: Game) -> str:
    """Create a beautiful ASCII-style board visualization"""
    board = game.board
    
    # Get player positions
    player_positions = {}
    for player in game.players:
        if not player.bankrupt:
            pos = player.position
            if pos not in player_positions:
                player_positions[pos] = []
            player_positions[pos].append(player.color_emoji)
    
    # Build board display (simplified 6x4 grid representation)
    lines = []
    lines.append("╔═══════════════════════════════════════════════════╗")
    
    # Top row (positions 0-5)
    top_row = "║ "
    for i in range(6):
        tile = board[i]
        owner_mark = ""
        if tile.owner_id:
            owner = game.get_player(tile.owner_id)
            if owner:
                owner_mark = owner.color_emoji
        
        players_here = "".join(player_positions.get(i, []))
        top_row += f"{tile.emoji}{owner_mark}{players_here:<2} │ "
    lines.append(top_row[:-2] + "║")
    
    # Middle section
    lines.append("╠═══════════════════════════════════════════════════╣")
    
    # Left side (6-9), center info, right side (20-23)
    for row in range(4):
        left_idx = 6 + row
        right_idx = 20 + row
        
        left_tile = board[left_idx] if left_idx < len(board) else None
        right_tile = board[right_idx] if right_idx < len(board) else None
        
        row_str = "║ "
        
        # Left tile
        if left_tile:
            owner_mark = ""
            if left_tile.owner_id:
                owner = game.get_player(left_tile.owner_id)
                if owner:
                    owner_mark = owner.color_emoji
            players_here = "".join(player_positions.get(left_idx, []))
            row_str += f"{left_tile.emoji}{owner_mark}{players_here:<2}"
        else:
            row_str += "    "
        
        # Center info
        if row == 0:
            cp = game.current_player()
            if cp:
                row_str += f" │ Turn: {cp.color_emoji} {cp.user.display_name[:15]:<15} │ "
            else:
                row_str += " │ Waiting for players...              │ "
        elif row == 1 and game.last_roll:
            d1, d2 = game.last_roll
            row_str += f" │ 🎲 Last Roll: {d1} + {d2} = {d1+d2:<2}│ "
        elif row == 2:
            alive = len(game.alive_players())
            row_str += f" │ 👥 Active Players: {alive:<2}         │ "
        else:
            row_str += " │                                         │ "
        
        # Right tile
        if right_tile:
            owner_mark = ""
            if right_tile.owner_id:
                owner = game.get_player(right_tile.owner_id)
                if owner:
                    owner_mark = owner.color_emoji
            players_here = "".join(player_positions.get(right_idx, []))
            row_str += f"{right_tile.emoji}{owner_mark}{players_here:<2}"
        else:
            row_str += "    "
        
        lines.append(row_str + " ║")
    
    # Bottom row (10-15)
    lines.append("╠═══════════════════════════════════════════════════╣")
    bottom_row = "║ "
    for i in range(10, 16):
        if i < len(board):
            tile = board[i]
            owner_mark = ""
            if tile.owner_id:
                owner = game.get_player(tile.owner_id)
                if owner:
                    owner_mark = owner.color_emoji
            players_here = "".join(player_positions.get(i, []))
            bottom_row += f"{tile.emoji}{owner_mark}{players_here:<2} │ "
    lines.append(bottom_row[:-2] + "║")
    
    lines.append("╚═══════════════════════════════════════════════════╝")
    
    return "```\n" + "\n".join(lines) + "\n```"


def build_game_embed(game: Game) -> discord.Embed:
    """Build the main game status embed"""
    cp = game.current_player()
    
    embed = discord.Embed(
        title="🎲 Monopoly: Electronic Banking 🎲",
        color=discord.Color.gold()
    )
    
    # Current turn info
    if cp:
        jail_status = " 🚔 IN JAIL" if cp.in_jail else ""
        embed.add_field(
            name=f"{cp.color_emoji} Current Turn",
            value=f"**{cp.user.display_name}**{jail_status}\n💰 Balance: ${cp.balance:,}",
            inline=False
        )
    
    # Player stats
    players_text = ""
    for player in game.players:
        status = "💀 BANKRUPT" if player.bankrupt else "✅ Active"
        jail = " 🚔" if player.in_jail else ""
        players_text += f"{player.color_emoji} **{player.user.display_name}** - ${player.balance:,} {status}{jail}\n"
    
    embed.add_field(
        name="👥 Players",
        value=players_text or "No players",
        inline=False
    )
    
    # Last roll
    if game.last_roll:
        d1, d2 = game.last_roll
        doubles = " 🎯 DOUBLES!" if d1 == d2 else ""
        embed.add_field(
            name="🎲 Last Roll",
            value=f"{d1} + {d2} = {d1 + d2}{doubles}",
            inline=True
        )
    
    embed.set_footer(text="Use buttons below to take actions • Turn timeout: 120s")
    return embed


def build_property_list_embed(game: Game) -> discord.Embed:
    """Build property ownership list"""
    embed = discord.Embed(
        title="🏘️ Property Ownership",
        color=discord.Color.blue()
    )
    
    for player in game.players:
        if player.bankrupt:
            continue
        
        props = []
        for idx in player.properties:
            prop = game.board[idx]
            upgrade_stars = "⭐" * prop.upgrades
            props.append(f"{prop.emoji} {prop.name} {upgrade_stars}")
        
        prop_text = "\n".join(props) if props else "No properties"
        embed.add_field(
            name=f"{player.color_emoji} {player.user.display_name}",
            value=prop_text,
            inline=False
        )
    
    return embed


# ============================================================================
# GAME VIEWS
# ============================================================================

class LobbyView(View):
    def __init__(self, game: Game):
        super().__init__(timeout=None)
        self.game = game
    
    @discord.ui.button(label="🎮 Join Game", style=discord.ButtonStyle.success)
    async def join_game(self, interaction: discord.Interaction, button: Button):
        async with self.game.lock:
            if self.game.started:
                return await interaction.response.send_message(
                    "❌ Game already started!", ephemeral=True
                )
            
            if len(self.game.players) >= 6:
                return await interaction.response.send_message(
                    "❌ Lobby is full (max 6 players)!", ephemeral=True
                )
            
            if self.game.get_player(interaction.user.id):
                return await interaction.response.send_message(
                    "❌ You're already in the game!", ephemeral=True
                )
            
            color = self.game.player_colors[len(self.game.players)]
            player = Player(interaction.user, color)
            self.game.players.append(player)
            
            await interaction.response.send_message(
                f"✅ Joined as {color} **Player {len(self.game.players)}**!",
                ephemeral=True
            )
            
            # Update lobby message
            await self.update_lobby_message(interaction.message)
    
    @discord.ui.button(label="👁️ Spectate", style=discord.ButtonStyle.secondary)
    async def spectate(self, interaction: discord.Interaction, button: Button):
        self.game.spectators.add(interaction.user.id)
        await interaction.response.send_message(
            "👁️ You're now spectating!", ephemeral=True
        )
    
    @discord.ui.button(label="🚀 Start Game", style=discord.ButtonStyle.primary)
    async def start_game(self, interaction: discord.Interaction, button: Button):
        async with self.game.lock:
            if interaction.user.id != self.game.host_id:
                return await interaction.response.send_message(
                    "❌ Only the host can start the game!", ephemeral=True
                )
            
            if self.game.started:
                return await interaction.response.send_message(
                    "❌ Game already started!", ephemeral=True
                )
            
            if len(self.game.players) < 2:
                return await interaction.response.send_message(
                    "❌ Need at least 2 players!", ephemeral=True
                )
            
            self.game.started = True
            random.shuffle(self.game.players)
            
        await interaction.response.send_message("🚀 **Game Starting!**", ephemeral=True)
        await start_game_loop(self.game)
        
        # Disable lobby buttons
        for item in self.children:
            item.disabled = True
        await interaction.message.edit(view=self)
    
    async def update_lobby_message(self, message: discord.Message):
        player_list = "\n".join([
            f"{p.color_emoji} {p.user.mention}" for p in self.game.players
        ]) or "No players yet"
        
        embed = discord.Embed(
            title="🎲 Monopoly Lobby 🎲",
            description=f"**Host:** <@{self.game.host_id}>\n**Players ({len(self.game.players)}/6):**\n{player_list}",
            color=discord.Color.gold()
        )
        embed.set_footer(text="Click 'Join Game' to play!")
        await message.edit(embed=embed, view=self)


class GameActionView(View):
    def __init__(self, game: Game):
        super().__init__(timeout=None)
        self.game = game
    
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """Verify it's the current player's turn"""
        player = self.game.get_player(interaction.user.id)
        if not player:
            await interaction.response.send_message(
                "❌ You're not in this game!", ephemeral=True
            )
            return False
        
        if player.bankrupt:
            await interaction.response.send_message(
                "❌ You're bankrupt!", ephemeral=True
            )
            return False
        
        cp = self.game.current_player()
        if not cp or cp.user.id != interaction.user.id:
            await interaction.response.send_message(
                "❌ It's not your turn!", ephemeral=True
            )
            return False
        
        return True
    
    @discord.ui.button(label="🎲 Roll Dice", style=discord.ButtonStyle.primary, row=0)
    async def roll_dice(self, interaction: discord.Interaction, button: Button):
        async with self.game.lock:
            player = self.game.current_player()
            if not player:
                return
            
            # Roll dice
            d1, d2 = random.randint(1, 6), random.randint(1, 6)
            self.game.last_roll = (d1, d2)
            total = d1 + d2
            
            await interaction.response.send_message(
                f"🎲 Rolled **{d1}** and **{d2}** = **{total}**!",
                ephemeral=True
            )
            
            # Handle jail
            if player.in_jail:
                if d1 == d2:
                    player.in_jail = False
                    player.jail_turns = 0
                    await self.game.channel.send(
                        f"{player.color_emoji} **{player.user.display_name}** rolled doubles and escaped jail!"
                    )
                else:
                    player.jail_turns += 1
                    if player.jail_turns >= 3:
                        player.balance -= 50
                        player.in_jail = False
                        player.jail_turns = 0
                        await self.game.channel.send(
                            f"{player.color_emoji} **{player.user.display_name}** paid $50 bail after 3 turns!"
                        )
                    else:
                        self.game.next_turn()
                        await post_turn_update(self.game)
                        return
            
            # Move player
            old_pos = player.position
            player.position = (old_pos + total) % len(self.game.board)
            
            # Check if passed GO
            if player.position < old_pos:
                player.balance += 200
                await self.game.channel.send(
                    f"{player.color_emoji} **{player.user.display_name}** passed GO! Collected $200 💰"
                )
            
            # Handle landing
            await handle_tile_landing(self.game, player)
            
            # Check doubles
            if d1 == d2 and not player.in_jail:
                player.doubles_count += 1
                if player.doubles_count >= 3:
                    await self.game.channel.send(
                        f"{player.color_emoji} **{player.user.display_name}** rolled 3 doubles in a row! → Jail!"
                    )
                    await send_to_jail(self.game, player)
                    player.doubles_count = 0
                    self.game.next_turn()
                else:
                    await self.game.channel.send(
                        f"🎯 **Doubles!** {player.user.mention} gets another turn!"
                    )
                    # Don't advance turn
            else:
                player.doubles_count = 0
                self.game.next_turn()
        
        await post_turn_update(self.game)
    
    @discord.ui.button(label="🏘️ Buy Property", style=discord.ButtonStyle.success, row=0)
    async def buy_property(self, interaction: discord.Interaction, button: Button):
        async with self.game.lock:
            player = self.game.current_player()
            if not player:
                return
            
            tile = self.game.board[player.position]
            
            if tile.price == 0:
                return await interaction.response.send_message(
                    "❌ This tile cannot be purchased!", ephemeral=True
                )
            
            if tile.owner_id == player.user.id:
                return await interaction.response.send_message(
                    "❌ You already own this property!", ephemeral=True
                )
            
            if tile.owner_id is not None:
                return await interaction.response.send_message(
                    "❌ This property is already owned!", ephemeral=True
                )
            
            if player.balance < tile.price:
                return await interaction.response.send_message(
                    f"❌ Insufficient funds! Need ${tile.price:,}, have ${player.balance:,}",
                    ephemeral=True
                )
            
            # Purchase property
            player.balance -= tile.price
            tile.owner_id = player.user.id
            player.properties.add(tile.index)
            
            await interaction.response.send_message(
                f"✅ Purchased **{tile.name}** for ${tile.price:,}!",
                ephemeral=True
            )
            await self.game.channel.send(
                f"{player.color_emoji} **{player.user.display_name}** bought {tile.emoji} **{tile.name}**!"
            )
        
        await post_turn_update(self.game)
    
    @discord.ui.button(label="⭐ Upgrade", style=discord.ButtonStyle.success, row=0)
    async def upgrade_property(self, interaction: discord.Interaction, button: Button):
        async with self.game.lock:
            player = self.game.current_player()
            if not player:
                return
            
            tile = self.game.board[player.position]
            
            if tile.owner_id != player.user.id:
                return await interaction.response.send_message(
                    "❌ You don't own this property!", ephemeral=True
                )
            
            if tile.upgrade_cost == 0:
                return await interaction.response.send_message(
                    "❌ This property cannot be upgraded!", ephemeral=True
                )
            
            if player.balance < tile.upgrade_cost:
                return await interaction.response.send_message(
                    f"❌ Need ${tile.upgrade_cost:,}, have ${player.balance:,}",
                    ephemeral=True
                )
            
            player.balance -= tile.upgrade_cost
            tile.upgrades += 1
            
            await interaction.response.send_message(
                f"⭐ Upgraded **{tile.name}**! Rent is now ${tile.rent:,}",
                ephemeral=True
            )
            await self.game.channel.send(
                f"{player.color_emoji} **{player.user.display_name}** upgraded {tile.emoji} **{tile.name}** ⭐"
            )
        
        await post_turn_update(self.game)
    
    @discord.ui.button(label="💰 Pay Jail Fine ($50)", style=discord.ButtonStyle.secondary, row=1)
    async def pay_jail(self, interaction: discord.Interaction, button: Button):
        async with self.game.lock:
            player = self.game.current_player()
            if not player or not player.in_jail:
                return await interaction.response.send_message(
                    "❌ You're not in jail!", ephemeral=True
                )
            
            if player.balance < 50:
                return await interaction.response.send_message(
                    "❌ Insufficient funds!", ephemeral=True
                )
            
            player.balance -= 50
            player.in_jail = False
            player.jail_turns = 0
            
            await interaction.response.send_message(
                "✅ Paid $50 and left jail!", ephemeral=True
            )
            await self.game.channel.send(
                f"{player.color_emoji} **{player.user.display_name}** paid bail and left jail!"
            )
    
    @discord.ui.button(label="⏭️ End Turn", style=discord.ButtonStyle.secondary, row=1)
    async def end_turn(self, interaction: discord.Interaction, button: Button):
        async with self.game.lock:
            player = self.game.current_player()
            if player:
                player.doubles_count = 0
            self.game.next_turn()
        
        await interaction.response.send_message(
            "✅ Turn ended!", ephemeral=True
        )
        await post_turn_update(self.game)
    
    @discord.ui.button(label="📊 View Stats", style=discord.ButtonStyle.secondary, row=1)
    async def view_stats(self, interaction: discord.Interaction, button: Button):
        embed = build_property_list_embed(self.game)
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="🛑 End Game (Host)", style=discord.ButtonStyle.danger, row=2)
    async def end_game(self, interaction: discord.Interaction, button: Button):
        if interaction.user.id != self.game.host_id:
            return await interaction.response.send_message(
                "❌ Only the host can end the game!", ephemeral=True
            )
        
        async with self.game.lock:
            self.game.ended = True
        
        await interaction.response.send_message(
            "🛑 Game ended by host!", ephemeral=True
        )
        await end_game(self.game)


# ============================================================================
# GAME LOGIC
# ============================================================================

async def handle_tile_landing(game: Game, player: Player):
    """Handle player landing on a tile"""
    tile = game.board[player.position]
    
    # Special tiles
    if tile.special == "go":
        player.balance += 200
        await game.channel.send(
            f"{player.color_emoji} Landed on GO! Collected $200 💰"
        )
    
    elif tile.special == "goto_jail":
        await game.channel.send(
            f"{player.color_emoji} **{player.user.display_name}** → Go to Jail! 🚔"
        )
        await send_to_jail(game, player)
    
    elif tile.special == "jail":
        await game.channel.send(
            f"{player.color_emoji} Just visiting Jail"
        )
    
    elif tile.special == "free_parking":
        await game.channel.send(
            f"{player.color_emoji} Free Parking! Take a break 🅿️"
        )
    
    elif tile.special == "tax":
        tax = 100
        player.balance -= tax
        await game.channel.send(
            f"{player.color_emoji} Paid ${tax} in taxes 💸"
        )
    
    elif tile.special == "event":
        await trigger_event(game, player)
    
    # Property with rent
    elif tile.owner_id and tile.owner_id != player.user.id:
        owner = game.get_player(tile.owner_id)
        if owner and not owner.bankrupt and not owner.in_jail:
            rent = tile.rent
            if player.balance < rent:
                await game.channel.send(
                    f"💀 {player.color_emoji} **{player.user.display_name}** is BANKRUPT!"
                )
                player.bankrupt = True
                # Transfer properties
                for idx in list(player.properties):
                    game.board[idx].owner_id = owner.user.id
                    owner.properties.add(idx)
                    player.properties.remove(idx)
            else:
                player.balance -= rent
                owner.balance += rent
                await game.channel.send(
                    f"{player.color_emoji} Paid ${rent:,} rent to {owner.color_emoji} **{owner.user.display_name}**"
                )


async def send_to_jail(game: Game, player: Player):
    """Send player to jail"""
    for i, tile in enumerate(game.board):
        if tile.special == "jail":
            player.position = i
            break
    player.in_jail = True
    player.jail_turns = 0
    player.doubles_count = 0


async def trigger_event(game: Game, player: Player):
    """Random event card"""
    events = [
        ("🎉 Bank error in your favor! Collect $200", 200),
        ("🎊 You won a contest! Collect $100", 100),
        ("🏥 Doctor's fee. Pay $50", -50),
        ("🏫 School fees. Pay $150", -150),
        ("🎁 Birthday! Collect $50 from each player", 50 * (len(game.alive_players()) - 1)),
    ]
    
    text, amount = random.choice(events)
    player.balance += amount
    
    await game.channel.send(
        f"📦 {player.color_emoji} **Event:** {text}"
    )


async def post_turn_update(game: Game):
    """Post a new turn update (new message each time)"""
    if game.ended:
        return
    
    # Build visual board
    board_visual = build_visual_board(game)
    
    # Build game embed
    game_embed = build_game_embed(game)
    
    # Create view
    view = GameActionView(game)
    
    # Send new message
    await game.channel.send(
        content=board_visual,
        embed=game_embed,
        view=view
    )
    
    # Check win condition
    alive = game.alive_players()
    if len(alive) == 1:
        winner = alive[0]
        await game.channel.send(
            f"🏆 **{winner.color_emoji} {winner.user.display_name} WINS!** 🏆\n"
            f"Final Balance: ${winner.balance:,}"
        )
        game.ended = True
        await end_game(game)


async def start_game_loop(game: Game):
    """Initialize game and post first turn"""
    await game.channel.send(
        "🎮 **Game Started!** 🎮\n"
        f"Turn Order: {' → '.join([p.color_emoji + ' ' + p.user.display_name for p in game.players])}"
    )
    await post_turn_update(game)


async def end_game(game: Game):
    """Clean up game"""
    if game.channel.id in games_by_channel:
        del games_by_channel[game.channel.id]


# ============================================================================
# COG DEFINITION
# ============================================================================

class MonopolyCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    
    @app_commands.command(name="monopoly", description="Start a Monopoly game!")
    async def monopoly(self, interaction: discord.Interaction):
        if interaction.channel.id in games_by_channel:
            return await interaction.response.send_message(
                "❌ There's already a game in this channel!",
                ephemeral=True
            )
        
        game = Game(interaction.user.id, interaction.channel)
        games_by_channel[interaction.channel.id] = game
        
        embed = discord.Embed(
            title="🎲 Monopoly: Electronic Banking 🎲",
            description=f"**Host:** {interaction.user.mention}\n\n"
                       "Click **🎮 Join Game** to play!\n"
                       "Need 2-6 players to start.",
            color=discord.Color.gold()
        )
        embed.set_footer(text="Host can click 'Start Game' when ready")
        
        view = LobbyView(game)
        await interaction.response.send_message(embed=embed, view=view)


async def setup(bot: commands.Bot):
    """Cog setup for loading"""
    await bot.add_cog(MonopolyCog(bot))
    print("✅ Monopoly cog loaded!")