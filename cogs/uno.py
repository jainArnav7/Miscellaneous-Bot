"""
Enhanced UNO Game Cog for Discord Bot
Full multiplayer UNO with card images and advanced features
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio
from typing import List, Dict, Optional
from .game_utils import create_game_embed, validate_players

UNO_COLORS = ["Red", "Blue", "Green", "Yellow"]

# ============================================================================
# CARD IMAGE URLs - Using verified working images
# ============================================================================

UNO_CARD_IMAGES = {
    # Color placeholder fallback - uses Discord color embeds instead
    "Red 0": "https://cdn.discordapp.com/attachments/1464059527824412704/1464060856751886531/red0.png?ex=6974186d&is=6972c6ed&hm=1cb9a405799479f4a55ce391635707cbde829bfba8fa391c94fc8ee0f966978f&",
    "Red 1": "https://cdn.discordapp.com/attachments/1464059527824412704/1464061152136003788/red1.jpg?ex=697418b3&is=6972c733&hm=4174596f9b0f2ca721a3eca10c57c60020cd1728d01cdc003e00200b7aaae388&",
    "Red 2": "https://cdn.discordapp.com/attachments/1464059527824412704/1464061151603331239/red2.jpg?ex=697418b3&is=6972c733&hm=01e24c8d549898098742bbf9f6fc4901216298b45f3a0c40e521aabd8b4fa56a&",
    "Red 3": "https://cdn.discordapp.com/attachments/1464059527824412704/1464103544264327360/red3.png?ex=6974402e&is=6972eeae&hm=a5fe3076d62aa43559e2bea07f3fa167ece80673270955b159eed0c0bca6e2f1&",
    "Red 4": "https://cdn.discordapp.com/attachments/1464059527824412704/1464103696710373594/red4.jpg?ex=69744053&is=6972eed3&hm=c8ea6c6aa14209c7b15e873f5517e868117bc081852cf3ce3dbd75d268bf87e7&",
    "Red 5": "https://cdn.discordapp.com/attachments/1464059527824412704/1464104116652609655/red5.jpg?ex=697440b7&is=6972ef37&hm=54b68ca5d0431de258facf8134622b2d95cde2495852fa237c8a6e3e35d7a9e8&",
    "Red 6": "https://cdn.discordapp.com/attachments/1464059527824412704/1464104116325187706/red6.png?ex=697440b7&is=6972ef37&hm=2c8b2794854dd10de2f203ac83d0b14a816eb0afd665d5ea159f5ca2d7e3b919&",
    "Red 7": "https://cdn.discordapp.com/attachments/1464059527824412704/1464104116006682656/red7.png?ex=697440b6&is=6972ef36&hm=1f7cd7237df7129b5b30967ef0cfa75b942a50ab847909667eee6ffc89fe5e29&",
    "Red 8": "https://cdn.discordapp.com/attachments/1464059527824412704/1464104115700502618/red8.png?ex=697440b6&is=6972ef36&hm=2711d2db7419c024ba3facf13587d626d37c50f302aa35fbac160471e957ef1b&",
    "Red 9": "https://cdn.discordapp.com/attachments/1464059527824412704/1464104115381469433/red9.png?ex=697440b6&is=6972ef36&hm=eb98ef9bd4512938b0d615586147ef2c5ebf1923048ec0b1d8adfa30fbf31254&",
    "Red Skip": "https://via.placeholder.com/100x150/FF3333/FFFFFF?text=SKIP",
    "Red Reverse": "https://via.placeholder.com/100x150/FF3333/FFFFFF?text=REVERSE",
    "Red Draw Two": "https://via.placeholder.com/100x150/FF3333/FFFFFF?text=%2B2",
    
    "Blue 0": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=Blue+0",
    "Blue 1": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=Blue+1",
    "Blue 2": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=Blue+2",
    "Blue 3": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=Blue+3",
    "Blue 4": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=Blue+4",
    "Blue 5": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=Blue+5",
    "Blue 6": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=Blue+6",
    "Blue 7": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=Blue+7",
    "Blue 8": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=Blue+8",
    "Blue 9": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=Blue+9",
    "Blue Skip": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=SKIP",
    "Blue Reverse": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=REVERSE",
    "Blue Draw Two": "https://via.placeholder.com/100x150/3366FF/FFFFFF?text=%2B2",
    
    "Green 0": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=Green+0",
    "Green 1": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=Green+1",
    "Green 2": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=Green+2",
    "Green 3": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=Green+3",
    "Green 4": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=Green+4",
    "Green 5": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=Green+5",
    "Green 6": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=Green+6",
    "Green 7": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=Green+7",
    "Green 8": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=Green+8",
    "Green 9": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=Green+9",
    "Green Skip": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=SKIP",
    "Green Reverse": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=REVERSE",
    "Green Draw Two": "https://via.placeholder.com/100x150/33CC33/FFFFFF?text=%2B2",
    
    "Yellow 0": "https://via.placeholder.com/100x150/FFDD00/000000?text=Yellow+0",
    "Yellow 1": "https://via.placeholder.com/100x150/FFDD00/000000?text=Yellow+1",
    "Yellow 2": "https://via.placeholder.com/100x150/FFDD00/000000?text=Yellow+2",
    "Yellow 3": "https://via.placeholder.com/100x150/FFDD00/000000?text=Yellow+3",
    "Yellow 4": "https://via.placeholder.com/100x150/FFDD00/000000?text=Yellow+4",
    "Yellow 5": "https://via.placeholder.com/100x150/FFDD00/000000?text=Yellow+5",
    "Yellow 6": "https://via.placeholder.com/100x150/FFDD00/000000?text=Yellow+6",
    "Yellow 7": "https://via.placeholder.com/100x150/FFDD00/000000?text=Yellow+7",
    "Yellow 8": "https://via.placeholder.com/100x150/FFDD00/000000?text=Yellow+8",
    "Yellow 9": "https://via.placeholder.com/100x150/FFDD00/000000?text=Yellow+9",
    "Yellow Skip": "https://via.placeholder.com/100x150/FFDD00/000000?text=SKIP",
    "Yellow Reverse": "https://via.placeholder.com/100x150/FFDD00/000000?text=REVERSE",
    "Yellow Draw Two": "https://via.placeholder.com/100x150/FFDD00/000000?text=%2B2",
    
    "Wild": "https://via.placeholder.com/100x150/333333/FFFFFF?text=WILD",
    "Wild Draw Four": "https://via.placeholder.com/100x150/333333/FFFFFF?text=%2B4",
    
    "Card Back": "https://via.placeholder.com/100x150/0066FF/FFFFFF?text=UNO"
}


class UNOGame:
    """Enhanced UNO game logic with advanced features"""
    
    def __init__(self, players: List[discord.User]):
        self.players = players
        self.hands = {p.id: [] for p in players}
        self.deck = []
        self.discard = []
        self.current_player_idx = 0
        self.direction = 1  # 1 for clockwise, -1 for counter-clockwise
        self.current_color = None
        self.current_value = None
        self.draw_stack = 0  # For stacking Draw cards
        self.setup_game()
        
        # Game statistics
        self.cards_played = {p.id: 0 for p in players}
        self.draws_made = {p.id: 0 for p in players}
        self.turn_count = 0
    
    def setup_game(self):
        """Setup UNO deck"""
        # Number cards (0-9)
        for color in UNO_COLORS:
            self.deck.append(f"{color} 0")
            for num in range(1, 10):
                self.deck.extend([f"{color} {num}"] * 2)
        
        # Action cards
        for color in UNO_COLORS:
            for action in ["Skip", "Reverse", "Draw Two"]:
                self.deck.extend([f"{color} {action}"] * 2)
        
        # Wild cards
        self.deck.extend(["Wild"] * 4)
        self.deck.extend(["Wild Draw Four"] * 4)
        
        # Shuffle
        random.shuffle(self.deck)
        
        # Deal 7 cards to each player
        for player_id in self.hands:
            self.hands[player_id] = [self.deck.pop() for _ in range(7)]
        
        # Set starting card (not Wild or action card)
        while True:
            start_card = self.deck.pop()
            if "Wild" not in start_card and all(action not in start_card for action in ["Skip", "Reverse", "Draw Two"]):
                self.discard.append(start_card)
                parts = start_card.split()
                self.current_color = parts[0]
                self.current_value = " ".join(parts[1:])
                break
            else:
                self.deck.insert(0, start_card)
    
    def current_player(self) -> discord.User:
        """Get current player"""
        return self.players[self.current_player_idx]
    
    def next_player(self):
        """Move to next player"""
        self.current_player_idx = (self.current_player_idx + self.direction) % len(self.players)
        self.turn_count += 1
    
    def can_play_card(self, card: str) -> bool:
        """Check if a card can be played"""
        if "Wild" in card:
            return True
        parts = card.split()
        card_color = parts[0]
        card_value = " ".join(parts[1:])
        return card_color == self.current_color or card_value == self.current_value
    
    def is_powerful_card(self, card: str) -> bool:
        """Check if a card is powerful (action/wild)"""
        return any(x in card for x in ["Skip", "Reverse", "Draw", "Wild"])
    
    def get_playable_cards(self, player_id: int) -> List[tuple]:
        """Get list of playable cards with indices and indicators"""
        hand = self.hands[player_id]
        playable = []
        for idx, card in enumerate(hand):
            if self.can_play_card(card):
                # Add indicator: ⭐ for powerful, ✅ for normal
                indicator = "⭐" if self.is_powerful_card(card) else "✅"
                playable.append((idx, card, indicator))
        return playable
    
    def play_card(self, player_id: int, card: str, chosen_color: str = None) -> Dict:
        """Play a card and return effects"""
        self.hands[player_id].remove(card)
        self.discard.append(card)
        self.cards_played[player_id] += 1
        
        effects = {"skip": False, "reverse": False, "draw": 0, "wild": False, "next_player": True}
        
        if "Wild" in card:
            self.current_color = chosen_color or random.choice(UNO_COLORS)
            self.current_value = card
            effects["wild"] = True
            if "Draw Four" in card:
                effects["draw"] = 4
                self.draw_stack += 4
        else:
            parts = card.split()
            self.current_color = parts[0]
            self.current_value = " ".join(parts[1:])
            
            if "Skip" in card:
                effects["skip"] = True
            elif "Reverse" in card:
                effects["reverse"] = True
                self.direction *= -1
                # In 2 player game, Reverse acts like Skip
                if len(self.players) == 2:
                    effects["skip"] = True
            elif "Draw Two" in card:
                effects["draw"] = 2
                self.draw_stack += 2
        
        return effects
    
    def draw_cards(self, player_id: int, count: int):
        """Draw cards from deck"""
        for _ in range(count):
            if not self.deck:
                # Reshuffle discard pile
                if len(self.discard) > 1:
                    self.deck = self.discard[:-1]
                    self.discard = [self.discard[-1]]
                    random.shuffle(self.deck)
                else:
                    break  # No more cards
            
            if self.deck:
                self.hands[player_id].append(self.deck.pop())
                self.draws_made[player_id] += 1
    
    def check_winner(self) -> Optional[discord.User]:
        """Check if there's a winner"""
        for player in self.players:
            if len(self.hands[player.id]) == 0:
                return player
        return None
    
    def get_card_image_url(self, card: str) -> str:
        """Get the image URL for a card"""
        return UNO_CARD_IMAGES.get(card, UNO_CARD_IMAGES["Card Back"])


class ColorSelectView(discord.ui.View):
    """View for selecting a color after playing Wild card"""
    
    def __init__(self):
        super().__init__(timeout=30)
        self.selected_color = None
        
        colors = ["Red", "Blue", "Green", "Yellow"]
        color_styles = [
            discord.ButtonStyle.danger,   # Red
            discord.ButtonStyle.primary,  # Blue
            discord.ButtonStyle.success,  # Green
            discord.ButtonStyle.secondary # Yellow (gray, but we'll label it)
        ]
        color_emojis = ["🔴", "🔵", "🟢", "🟡"]
        
        for color, style, emoji in zip(colors, color_styles, color_emojis):
            button = discord.ui.Button(label=color, emoji=emoji, style=style)
            button.callback = self.create_callback(color)
            self.add_item(button)
    
    def create_callback(self, color: str):
        async def button_callback(interaction: discord.Interaction):
            self.selected_color = color
            await interaction.response.send_message(f"✅ Selected color: **{color}**", ephemeral=True)
            self.stop()
        return button_callback


class SwitchPlayerView(discord.ui.View):
    """View for selecting a player to switch with"""
    
    def __init__(self, game: UNOGame, current_player: discord.User):
        super().__init__(timeout=30)
        self.game = game
        self.current_player = current_player
        self.selected_player = None
        
        # Get players NOT in the game
        in_game_ids = {p.id for p in game.players}
        
        # Create buttons for all users (would need context manager for this in real scenario)
        # For now, we'll create a select dropdown instead
    
    async def create_player_select(self) -> discord.ui.Select:
        """Create a select menu for players not in the game"""
        # Since we don't have access to all users, we'll create a simple select
        select = discord.ui.Select(
            placeholder="Choose a player to switch with...",
            custom_id="player_select"
        )
        return select


class UNOView(discord.ui.View):
    """Main game view for UNO with enhanced visuals"""
    
    def __init__(self, game: UNOGame, interaction: discord.Interaction):
        super().__init__(timeout=900)
        self.game = game
        self.original_interaction = interaction
        self.uno_declared = set()  # Players who said UNO
        self.last_message: Optional[discord.Message] = None  # Track last game state message
        self.host_id = interaction.user.id  # Store the host (game starter) ID
    
    @discord.ui.button(label="View Hand", style=discord.ButtonStyle.primary, emoji="🎴")
    async def view_hand(self, interaction: discord.Interaction, button: discord.ui.Button):
        """View your hand with playability indicators"""
        if interaction.user.id not in self.game.hands:
            await interaction.response.send_message("❌ You're not in this game!", ephemeral=True)
            return
        
        hand = self.game.hands[interaction.user.id]
        
        # Organize cards by type
        playable_cards = []
        unplayable_cards = []
        
        for idx, card in enumerate(hand):
            if self.game.can_play_card(card):
                indicator = "⭐" if self.game.is_powerful_card(card) else "✅"
                playable_cards.append(f"{indicator} **{idx+1}.** {card}")
            else:
                unplayable_cards.append(f"❌ **{idx+1}.** {card}")
        
        # Create embed
        embed = discord.Embed(
            title="🎴 Your UNO Hand",
            description=f"**Total Cards:** {len(hand)}\n**Current Card:** {self.game.current_color} {self.game.current_value}",
            color=discord.Color.blue()
        )
        
        if playable_cards:
            embed.add_field(
                name="✅ Playable Cards",
                value="\n".join(playable_cards[:10]),  # Limit to 10
                inline=False
            )
        
        if unplayable_cards:
            embed.add_field(
                name="❌ Cannot Play",
                value="\n".join(unplayable_cards[:10]),  # Limit to 10
                inline=False
            )
        
        if not playable_cards and not unplayable_cards:
            embed.description = "No cards in hand!"
        
        embed.set_footer(text="⭐ = Powerful Card | ✅ = Playable | ❌ = Cannot Play")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="Play Card", style=discord.ButtonStyle.green, emoji="▶️")
    async def play_card_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Play a card using select menu with indicators"""
        if self.game.current_player().id != interaction.user.id:
            await interaction.response.send_message("❌ It's not your turn!", ephemeral=True)
            return
        
        # Get playable cards with indicators
        playable = self.game.get_playable_cards(interaction.user.id)
        
        if not playable:
            await interaction.response.send_message(
                "❌ You have no playable cards! Use 'Draw Card' button.",
                ephemeral=True
            )
            return
        
        # Create select menu with indicators
        options = [
            discord.SelectOption(
                label=f"{idx+1}. {card}",
                value=str(idx),
                emoji=indicator
            )
            for idx, card, indicator in playable
        ]
        
        select = discord.ui.Select(
            placeholder="Choose a card to play...",
            options=options[:25],  # Discord limit
            custom_id="card_select"
        )
        
        async def select_callback(select_interaction: discord.Interaction):
            card_idx = int(select_interaction.data['values'][0])
            await self.handle_card_play(select_interaction, card_idx)
        
        select.callback = select_callback
        
        view = discord.ui.View(timeout=60)
        view.add_item(select)
        
        await interaction.response.send_message("🎴 Select a card to play:", view=view, ephemeral=True)
    
    async def handle_card_play(self, interaction: discord.Interaction, card_idx: int):
        """Handle playing a card"""
        player_id = interaction.user.id
        hand = self.game.hands[player_id]
        
        if card_idx >= len(hand):
            await interaction.response.send_message("❌ Invalid card!", ephemeral=True)
            return
        
        card = hand[card_idx]
        
        # Check if card can be played
        if not self.game.can_play_card(card):
            await interaction.response.send_message("❌ You can't play that card!", ephemeral=True)
            return
        
        # Handle Wild cards - need color selection
        chosen_color = None
        if "Wild" in card:
            await interaction.response.send_message("🎨 Choose a color:", ephemeral=True)
            color_view = ColorSelectView()
            await interaction.followup.send("Select the new color:", view=color_view, ephemeral=True)
            await color_view.wait()
            chosen_color = color_view.selected_color
            
            if not chosen_color:
                # Edit last message to show action
                action_embed = discord.Embed(
                    description=f"⏱️ {interaction.user.mention} did not select a color! Turn skipped.",
                    color=discord.Color.orange()
                )
                if self.last_message:
                    await self.last_message.edit(embed=action_embed, view=None)
                
                self.game.next_player()
                await asyncio.sleep(2)
                await self.update_game_state()
                return
        else:
            await interaction.response.defer(ephemeral=True)
        
        # Play the card
        effects = self.game.play_card(player_id, card, chosen_color)
        
        # Show card played action
        card_msg = f"🎴 {interaction.user.mention} played: **{card}**"
        if chosen_color:
            card_msg += f"\n🎨 New color: **{chosen_color}**"
        
        action_embed = discord.Embed(
            description=card_msg,
            color=discord.Color.green()
        )
        action_embed.set_thumbnail(url=self.game.get_card_image_url(card))
        
        if self.last_message:
            await self.last_message.edit(embed=action_embed, view=None)
        
        # Check for UNO (1 card left)
        if len(self.game.hands[player_id]) == 1 and player_id not in self.uno_declared:
            await asyncio.sleep(1)
            penalty_embed = discord.Embed(
                description=f"⚠️ {interaction.user.mention} forgot to say UNO! Drawing 2 penalty cards.",
                color=discord.Color.orange()
            )
            if self.last_message:
                await self.last_message.edit(embed=penalty_embed)
            self.game.draw_cards(player_id, 2)
            await asyncio.sleep(1)
        
        # Reset UNO declaration if played down to 0
        if len(self.game.hands[player_id]) == 0:
            if player_id in self.uno_declared:
                self.uno_declared.remove(player_id)
        
        # Check for winner
        winner = self.game.check_winner()
        if winner:
            await self.end_game(winner)
            return
        
        # Handle effects
        if effects["skip"]:
            self.game.next_player()
            await asyncio.sleep(1)
            skip_embed = discord.Embed(
                description=f"⏭️ **{self.game.current_player().mention}'s turn is skipped!**",
                color=discord.Color.orange()
            )
            if self.last_message:
                await self.last_message.edit(embed=skip_embed)
            await asyncio.sleep(1)
        
        if effects["reverse"]:
            if len(self.game.players) > 2:
                direction = "↩️ Counter-clockwise" if self.game.direction == -1 else "↪️ Clockwise"
                reverse_embed = discord.Embed(
                    description=f"🔄 **Direction reversed!** {direction}",
                    color=discord.Color.blue()
                )
                await asyncio.sleep(1)
                if self.last_message:
                    await self.last_message.edit(embed=reverse_embed)
                await asyncio.sleep(1)
        
        if effects["draw"] > 0:
            self.game.next_player()
            next_player = self.game.current_player()
            self.game.draw_cards(next_player.id, effects["draw"])
            draw_embed = discord.Embed(
                description=f"📥 **{next_player.mention} draws {effects['draw']} cards!**",
                color=discord.Color.blue()
            )
            await asyncio.sleep(1)
            if self.last_message:
                await self.last_message.edit(embed=draw_embed)
            self.game.draw_stack = 0
            await asyncio.sleep(1)
        
        # Move to next player
        self.game.next_player()
        await self.update_game_state()
    
    @discord.ui.button(label="Draw Card", style=discord.ButtonStyle.gray, emoji="📥")
    async def draw_card(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Draw a card"""
        if self.game.current_player().id != interaction.user.id:
            await interaction.response.send_message("❌ It's not your turn!", ephemeral=True)
            return
        
        self.game.draw_cards(interaction.user.id, 1)
        drawn_card = self.game.hands[interaction.user.id][-1]
        
        # Show drawn card with image
        draw_embed = discord.Embed(
            title="📥 Card Drawn",
            description=f"{interaction.user.mention} drew: **{drawn_card}**",
            color=discord.Color.blue()
        )
        draw_embed.set_thumbnail(url=self.game.get_card_image_url(drawn_card))
        
        # Check if it's playable
        if self.game.can_play_card(drawn_card):
            draw_embed.add_field(name="Status", value="✅ This card is playable!", inline=False)
        else:
            draw_embed.add_field(name="Status", value="❌ Cannot play this card", inline=False)
        
        await interaction.response.defer(ephemeral=True)
        
        if self.last_message:
            await self.last_message.edit(embed=draw_embed, view=None)
        
        # End turn
        self.game.next_player()
        await asyncio.sleep(2)
        await self.update_game_state()
    
    @discord.ui.button(label="Say UNO!", style=discord.ButtonStyle.red, emoji="🔴")
    async def say_uno(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Declare UNO"""
        player_id = interaction.user.id
        
        if player_id not in self.game.hands:
            await interaction.response.send_message("❌ You're not in this game!", ephemeral=True)
            return
        
        if len(self.game.hands[player_id]) == 1:
            self.uno_declared.add(player_id)
            await interaction.response.send_message(
                f"🔴 **{interaction.user.mention} says UNO!** 🎴",
                ephemeral=False
            )
        elif len(self.game.hands[player_id]) == 0:
            await interaction.response.send_message(
                "🎉 You already won! No need to say UNO!",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"❌ You can only say UNO with exactly one card! (You have {len(self.game.hands[player_id])})",
                ephemeral=True
            )
    
    @discord.ui.button(label="Game Stats", style=discord.ButtonStyle.secondary, emoji="📊")
    async def game_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show game statistics"""
        embed = discord.Embed(
            title="📊 Game Statistics",
            color=discord.Color.blue()
        )
        
        # Add player stats
        for player in self.game.players:
            pid = player.id
            cards_left = len(self.game.hands[pid])
            cards_played = self.game.cards_played[pid]
            draws = self.game.draws_made[pid]
            
            stats_text = f"🎴 Cards: **{cards_left}**\n"
            stats_text += f"▶️ Played: **{cards_played}**\n"
            stats_text += f"📥 Drawn: **{draws}**"
            
            embed.add_field(name=player.name, value=stats_text, inline=True)
        
        embed.add_field(
            name="🎮 Game Info",
            value=f"**Turns:** {self.game.turn_count}\n"
                  f"**Deck:** {len(self.game.deck)} cards\n"
                  f"**Discard:** {len(self.game.discard)} cards",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="Drop Out", style=discord.ButtonStyle.danger, emoji="🚪")
    async def drop_out(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Leave the game mid-game"""
        player_id = interaction.user.id
        
        if player_id not in self.game.hands:
            await interaction.response.send_message("❌ You're not in this game!", ephemeral=True)
            return
        
        if len(self.game.players) <= 2:
            await interaction.response.send_message("❌ Cannot drop out with only 2 players! Game would end.", ephemeral=True)
            return
        
        # Remove player from game
        player_obj = next(p for p in self.game.players if p.id == player_id)
        player_idx = self.game.players.index(player_obj)
        
        self.game.players.remove(player_obj)
        del self.game.hands[player_id]
        del self.game.cards_played[player_id]
        del self.game.draws_made[player_id]
        
        if player_id in self.uno_declared:
            self.uno_declared.remove(player_id)
        
        # Adjust current player index if needed
        if player_idx < len(self.game.players):
            self.game.current_player_idx = player_idx
        else:
            self.game.current_player_idx = 0
        
        await interaction.response.defer(ephemeral=True)
        
        drop_embed = discord.Embed(
            description=f"👋 **{interaction.user.mention} has dropped out of the game!**",
            color=discord.Color.orange()
        )
        
        if self.last_message:
            await self.last_message.edit(embed=drop_embed, view=None)
        
        await asyncio.sleep(2)
        await self.update_game_state()
    
    @discord.ui.button(label="Join Game", style=discord.ButtonStyle.success, emoji="🎮")
    async def join_game(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Join the game mid-game"""
        player_id = interaction.user.id
        
        if player_id in self.game.hands:
            await interaction.response.send_message("❌ You're already in this game!", ephemeral=True)
            return
        
        if len(self.game.players) >= 4:
            await interaction.response.send_message("❌ Game is full! Maximum 4 players.", ephemeral=True)
            return
        
        # Add player to game
        self.game.players.append(interaction.user)
        self.game.hands[player_id] = [self.game.deck.pop() for _ in range(7)]
        self.game.cards_played[player_id] = 0
        self.game.draws_made[player_id] = 0
        
        await interaction.response.defer(ephemeral=True)
        
        join_embed = discord.Embed(
            description=f"👋 **{interaction.user.mention} has joined the game!**",
            color=discord.Color.green()
        )
        
        if self.last_message:
            await self.last_message.edit(embed=join_embed, view=None)
        
        await asyncio.sleep(2)
        await self.update_game_state()
    
    @discord.ui.button(label="Switch Places", style=discord.ButtonStyle.primary, emoji="🔄")
    async def switch_places(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Switch places with someone not in the game"""
        player_id = interaction.user.id
        
        if player_id not in self.game.hands:
            await interaction.response.send_message("❌ You're not in this game!", ephemeral=True)
            return
        
        # Create a modal to input the player's username/ID
        class SwitchModal(discord.ui.Modal, title="Switch Places"):
            username = discord.ui.TextInput(
                label="Username or @mention of player",
                placeholder="e.g., @Username or their Discord name",
                required=True
            )
            
            async def on_submit(self, modal_interaction: discord.Interaction):
                username_input = str(self.username)
                
                # Try to find the player by mention or username
                target_player = None
                
                # Check if it's a mention format
                if username_input.startswith("<@") and username_input.endswith(">"):
                    try:
                        target_id = int(username_input[2:-1])
                        target_player = modal_interaction.guild.get_member(target_id)
                    except:
                        pass
                else:
                    # Try to find by username
                    target_player = discord.utils.find(
                        lambda m: m.name == username_input or m.display_name == username_input,
                        modal_interaction.guild.members
                    )
                
                if not target_player:
                    await modal_interaction.response.send_message("❌ Player not found!", ephemeral=True)
                    return
                
                if target_player.id in self.game.hands:
                    await modal_interaction.response.send_message("❌ That player is already in the game!", ephemeral=True)
                    return
                
                # Perform the switch
                current_player_obj = interaction.user
                current_idx = self.game.players.index(current_player_obj)
                
                # Swap the players
                self.game.players[current_idx] = target_player
                self.game.hands[target_player.id] = self.game.hands.pop(player_id)
                self.game.cards_played[target_player.id] = self.game.cards_played.pop(player_id)
                self.game.draws_made[target_player.id] = self.game.draws_made.pop(player_id)
                
                if player_id in self.uno_declared:
                    self.uno_declared.remove(player_id)
                
                await modal_interaction.response.defer(ephemeral=True)
                
                switch_embed = discord.Embed(
                    description=f"🔄 **{current_player_obj.mention} switched places with {target_player.mention}!**",
                    color=discord.Color.blue()
                )
                
                if self.last_message:
                    await self.last_message.edit(embed=switch_embed, view=None)
                
                await asyncio.sleep(2)
                await self.update_game_state()
        
        await interaction.response.send_modal(SwitchModal())
    
    @discord.ui.button(label="Surrender", style=discord.ButtonStyle.danger, emoji="🏳️")
    async def surrender(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Surrender the game"""
        player_id = interaction.user.id
        
        if player_id not in self.game.hands:
            await interaction.response.send_message("❌ You're not in this game!", ephemeral=True)
            return
        
        # For 3+ player games, only the host can surrender
        if len(self.game.players) >= 3:
            if player_id != self.host_id:
                await interaction.response.send_message(
                    "❌ Only the host can surrender in games with 3+ players!",
                    ephemeral=True
                )
                return
        
        # For 2-player games, either player can surrender
        if len(self.game.players) != 2:
            await interaction.response.send_message(
                "❌ Surrender is only available in 2-player games or can be used by host in larger games!",
                ephemeral=True
            )
            return
        
        # Find the other player and declare them as winner
        winner = next(p for p in self.game.players if p.id != player_id)
        
        await interaction.response.defer(ephemeral=True)
        
        surrender_embed = discord.Embed(
            description=f"🏳️ **{interaction.user.mention} surrenders! {winner.mention} wins!**",
            color=discord.Color.gold()
        )
        
        if self.last_message:
            await self.last_message.edit(embed=surrender_embed, view=None)
        
        await asyncio.sleep(1)
        await self.end_game(winner)
    
    async def update_game_state(self):
        """Update game state display with card image - edits last message or sends new one"""
        # Get color for embed
        color_map = {
            "Red": discord.Color.red(),
            "Blue": discord.Color.blue(),
            "Green": discord.Color.green(),
            "Yellow": discord.Color.gold()
        }
        embed_color = color_map.get(self.game.current_color, discord.Color.blue())
        
        direction_arrow = "→" if self.game.direction == 1 else "←"
        
        embed = create_game_embed(
            title="🎴 UNO Game",
            description=f"**Current Player:** {self.game.current_player().mention}\n"
                       f"**Current Card:** {self.game.current_color} {self.game.current_value}\n"
                       f"**Direction:** {direction_arrow}",
            color=embed_color
        )
        
        # Set current card image
        current_card_str = f"{self.game.current_color} {self.game.current_value}"
        embed.set_thumbnail(url=self.game.get_card_image_url(current_card_str))
        
        # Show card counts with indicators
        for player in self.game.players:
            card_count = len(self.game.hands[player.id])
            
            if card_count == 0:
                status = "🏆 WINNER!"
            elif card_count == 1:
                uno_status = "🔴 **UNO!**" if player.id in self.uno_declared else "⚠️ Should say UNO!"
                status = f"{card_count} card - {uno_status}"
            else:
                status = f"{card_count} cards"
            
            embed.add_field(
                name=player.name,
                value=status,
                inline=True
            )
        
        # Check winner
        winner = self.game.check_winner()
        if winner:
            await self.end_game(winner)
            return
        
        # Edit last message or send new one
        if self.last_message:
            await self.last_message.edit(embed=embed, view=self)
        else:
            self.last_message = await self.original_interaction.channel.send(embed=embed, view=self)
    
    async def end_game(self, winner: discord.User):
        """End the game with statistics"""
        embed = create_game_embed(
            title="🎉 UNO - Game Over!",
            description=f"👑 **{winner.mention} wins!**\n\n"
                       f"**Game Statistics:**\n"
                       f"🎮 Total Turns: {self.game.turn_count}\n"
                       f"🎴 Cards Played: {self.game.cards_played[winner.id]}\n"
                       f"📥 Cards Drawn: {self.game.draws_made[winner.id]}",
            color=discord.Color.gold()
        )
        
        # Add all player final stats
        for player in self.game.players:
            pid = player.id
            stats = f"Cards: {len(self.game.hands[pid])} | Played: {self.game.cards_played[pid]} | Drawn: {self.game.draws_made[pid]}"
            embed.add_field(name=player.name, value=stats, inline=False)
        
        embed.set_footer(text=f"Game completed in {self.game.turn_count} turns!")
        
        # Edit last message or send new one
        if self.last_message:
            await self.last_message.edit(embed=embed, view=None)
        else:
            await self.original_interaction.channel.send(embed=embed)
        
        self.stop()


class UNO(commands.Cog):
    """Enhanced UNO game cog"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    
    @app_commands.command(name="uno", description="Start an enhanced UNO game (2-4 players)")
    @app_commands.describe(
        player2="Second player",
        player3="Optional third player",
        player4="Optional fourth player"
    )
    async def uno(
        self,
        interaction: discord.Interaction,
        player2: discord.User,
        player3: discord.User = None,
        player4: discord.User = None
    ):
        """Start enhanced UNO game"""
        players = [interaction.user, player2]
        if player3:
            players.append(player3)
        if player4:
            players.append(player4)
        
        # Validate players
        error = validate_players(players, min_players=2, max_players=4)
        if error:
            await interaction.response.send_message(error, ephemeral=True)
            return
        
        # Create game
        game = UNOGame(players)
        view = UNOView(game, interaction)
        
        # Get color for starting card
        color_map = {
            "Red": discord.Color.red(),
            "Blue": discord.Color.blue(),
            "Green": discord.Color.green(),
            "Yellow": discord.Color.gold()
        }
        
        embed = create_game_embed(
            title="🎴 Enhanced UNO Game",
            description=f"**Current Player:** {game.current_player().mention}\n"
                       f"**Starting Card:** {game.current_color} {game.current_value}\n\n"
                       f"🎮 **Game Features:**\n"
                       f"• Real UNO card images\n"
                       f"• Playability indicators (✅ ⭐)\n"
                       f"• Game statistics tracker\n"
                       f"• Auto UNO penalty detection\n"
                       f"• Drop out / Join / Switch places\n\n"
                       f"**How to Play:**\n"
                       f"🎴 Use **View Hand** to see your cards\n"
                       f"▶️ Use **Play Card** to play a card\n"
                       f"📥 Use **Draw Card** if you can't play\n"
                       f"🔴 Use **Say UNO!** when you have 1 card\n"
                       f"📊 Use **Game Stats** to view statistics\n"
                       f"🚪 Use **Drop Out** to leave the game\n"
                       f"🎮 Use **Join Game** to join\n"
                       f"🔄 Use **Switch Places** to swap with someone",
            color=color_map.get(game.current_color, discord.Color.blue())
        )
        
        # Set starting card image
        starting_card = f"{game.current_color} {game.current_value}"
        embed.set_thumbnail(url=game.get_card_image_url(starting_card))
        embed.set_footer(text="⭐ = Powerful Card | ✅ = Playable | ❌ = Cannot Play")
        
        await interaction.response.send_message(embed=embed, view=view)
    
    @app_commands.command(name="switch", description="Switch places with someone in the UNO game")
    @app_commands.describe(target="The player to switch places with")
    async def switch_places_cmd(self, interaction: discord.Interaction, target: discord.User):
        """Switch places with someone in the game"""
        # Note: In a real implementation, you'd track the current game instance
        # For now, this is a placeholder that acknowledges the command
        await interaction.response.send_message(
            f"⚠️ This command works through the game buttons. Use the **Switch Places** button in an active UNO game to swap with **{target.mention}**",
            ephemeral=True
        )


async def setup(bot: commands.Bot):
    """Setup function for cog"""
    await bot.add_cog(UNO(bot))