import random
from collections import Counter
from typing import List, Optional

import discord
from discord import app_commands
from discord.ext import commands


# Card definitions
EXPLODING_KITTENS_CARDS = {
    "Exploding Kitten": 0,  # Added dynamically
    "Defuse": 6,            # Logic handled dynamically
    "Nope": 5,
    "Attack": 4,
    "Skip": 4,
    "Favor": 4,
    "Shuffle": 4,
    "See the Future": 5,
    "Tacocat": 4,
    "Hairy Potato Cat": 4,
    "Cattermelon": 4,
    "Rainbow Cat": 4,
    "Beard Cat": 4,
}


class ExplodingKittensGame:
    """Exploding Kittens game logic."""

    def __init__(
        self,
        players: List[discord.User],
        channel: discord.TextChannel,
        host: discord.User,
    ):
        self.players = players
        self.channel = channel
        self.host = host

        self.hands = {p.id: [] for p in players}
        self.deck: List[str] = []
        self.discard: List[str] = []
        self.current_player_idx = 0
        self.eliminated: set[int] = set()
        self.turns_to_take = 1

        self.last_played_card: Optional[str] = None
        self.last_player: Optional[discord.User] = None
        self.game_message: Optional[discord.Message] = None

        self.busy = False
        self.spectators: set[int] = set()

        self.setup_game()

    def setup_game(self):
        # 1. Determine Deck Size (Party Pack mode for >5 players)
        # Standard deck supports up to 5 players. 6-10 players need 2 decks.
        multiplier = 2 if len(self.players) > 5 else 1

        # 2. Create deck (excluding Kittens and Defuses initially)
        self.deck = []
        for card, count in EXPLODING_KITTENS_CARDS.items():
            if card not in ["Exploding Kitten", "Defuse"]:
                # Add cards multiplied by the number of decks needed
                self.deck.extend([card] * (count * multiplier))
        random.shuffle(self.deck)

        # 3. Deal 7 cards + 1 Defuse to each player
        for player_id in self.hands:
            # Safety check: prevent popping from empty deck if too many players
            cards_to_draw = min(7, len(self.deck))
            self.hands[player_id] = [
                self.deck.pop() for _ in range(cards_to_draw)
            ]
            self.hands[player_id].append("Defuse")

        # 4. Add remaining Defuses
        # Standard game (1 deck): 6 defuses total. 
        # Party game (2 decks): 12 defuses total (scaled by multiplier).
        total_defuses = 6 * multiplier
        defuses_dealt = len(self.players)
        remaining_defuses = total_defuses - defuses_dealt

        if remaining_defuses > 0:
            self.deck.extend(["Defuse"] * remaining_defuses)

        # 5. Add Exploding Kittens (Total players - 1)
        num_kittens = len(self.players) - 1
        if num_kittens > 0:
            self.deck.extend(["Exploding Kitten"] * num_kittens)

        random.shuffle(self.deck)

    def current_player(self) -> discord.User:
        return self.players[self.current_player_idx]

    def next_player(self):
        attempts = 0
        while attempts < len(self.players):
            self.current_player_idx = (self.current_player_idx + 1) % len(self.players)
            if self.players[self.current_player_idx].id not in self.eliminated:
                return
            attempts += 1

    def draw_card(self) -> Optional[str]:
        return self.deck.pop() if self.deck else None

    def play_card(self, player_id: int, card: str) -> bool:
        if card in self.hands[player_id]:
            self.hands[player_id].remove(card)
            self.discard.append(card)
            return True
        return False

    def play_cards(self, player_id: int, cards: List[str]) -> bool:
        temp_hand = self.hands[player_id].copy()
        for card in cards:
            if card in temp_hand:
                temp_hand.remove(card)
            else:
                return False
        for card in cards:
            self.hands[player_id].remove(card)
            self.discard.append(card)
        return True

    def insert_kitten(self, position: int):
        self.deck.insert(position, "Exploding Kitten")

    def see_future(self, count: int = 3):
        return self.deck[-count:] if len(self.deck) >= count else self.deck[:]

    def shuffle_deck(self):
        random.shuffle(self.deck)

    def check_winner(self) -> Optional[discord.User]:
        active_players = [p for p in self.players if p.id not in self.eliminated]
        if len(active_players) == 1:
            return active_players[0]
        return None

    def get_active_players(self) -> List[discord.User]:
        return [p for p in self.players if p.id not in self.eliminated]

    def count_card_in_hand(self, player_id: int, card: str) -> int:
        return self.hands[player_id].count(card)


class NopeWaitView(discord.ui.View):
    def __init__(self, game: ExplodingKittensGame, card_player: discord.User):
        super().__init__(timeout=5.0)
        self.game = game
        self.card_player = card_player
        self.noped = False
        self.noper: Optional[discord.User] = None

    @discord.ui.button(label="NOPE!", style=discord.ButtonStyle.danger, emoji="🚫")
    async def nope_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if interaction.user.id == self.card_player.id:
            await interaction.response.send_message(
                "❌ You can't Nope your own card!", ephemeral=True
            )
            return

        if "Nope" not in self.game.hands.get(interaction.user.id, []):
            await interaction.response.send_message(
                "❌ You don't have a Nope card!", ephemeral=True
            )
            return

        self.game.play_card(interaction.user.id, "Nope")
        self.noped = True
        self.noper = interaction.user
        await interaction.response.send_message(
            f"🚫 **{interaction.user.mention} played NOPE!** The action is cancelled!",
            ephemeral=False,
        )
        self.stop()


class KittenInsertView(discord.ui.View):
    def __init__(self, deck_size: int):
        super().__init__(timeout=30)
        self.selected_position: Optional[int] = None
        options: List[discord.SelectOption] = []
        positions = sorted(list(set([0, 1, deck_size // 2, deck_size - 1, deck_size])))
        positions = [p for p in positions if 0 <= p <= deck_size]

        for pos in positions:
            if pos == deck_size:
                label = "Top (next card)"
            elif pos == 0:
                label = "Bottom"
            elif pos == deck_size // 2:
                label = "Middle"
            else:
                label = f"Position {pos}"
            options.append(discord.SelectOption(label=label, value=str(pos)))

        select = discord.ui.Select(
            placeholder="Where to hide the kitten?", options=options
        )

        async def select_callback(interaction: discord.Interaction):
            self.selected_position = int(select.values[0])
            await interaction.response.send_message("Hiding kitten...", ephemeral=True)
            self.stop()

        select.callback = select_callback
        self.add_item(select)


class GameControlView(discord.ui.View):
    def __init__(self, game: ExplodingKittensGame, cog: "ExplodingKittens"):
        super().__init__(timeout=None)
        self.game = game
        self.cog = cog

    @discord.ui.button(
        label="View Hand", style=discord.ButtonStyle.secondary, emoji="🃏", custom_id="view_hand"
    )
    async def view_hand(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if interaction.user.id not in self.game.hands:
            return await interaction.response.send_message("Not in this game.", ephemeral=True)
        hand = self.game.hands[interaction.user.id]
        if not hand:
            return await interaction.response.send_message("You have no cards.", ephemeral=True)
        counts = Counter(hand)
        lines = []
        for card, count in counts.items():
            emoji = self.cog.get_card_emoji(card)
            lines.append(f"{emoji} **{card}** × {count}")
        embed = discord.Embed(title="Your Hand", description="\n".join(lines), color=discord.Color.blue())
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(
        label="Play Card", style=discord.ButtonStyle.success, emoji="🎴", custom_id="play_card"
    )
    async def play_card_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if self.game.busy:
            return await interaction.response.send_message("⏳ Game is busy...", ephemeral=True)
        if self.game.current_player().id != interaction.user.id:
            return await interaction.response.send_message("❌ Not your turn!", ephemeral=True)
        
        hand = self.game.hands[interaction.user.id]
        if not hand:
            return await interaction.response.send_message("No cards!", ephemeral=True)

        counts = Counter(hand)
        options: List[discord.SelectOption] = []
        for card, count in counts.items():
            emoji = self.cog.get_card_emoji(card)
            options.append(discord.SelectOption(label=card, description=f"Count: {count}", emoji=emoji, value=card))

        if len(options) > 25: options = options[:25]
        select = discord.ui.Select(placeholder="Choose card to play...", options=options)
        
        async def card_select_callback(i: discord.Interaction):
            await self.cog.process_card_play(i, self.game, select.values[0])
        select.callback = card_select_callback
        
        view = discord.ui.View(timeout=60)
        view.add_item(select)
        await interaction.response.send_message("Select a card to play:", view=view, ephemeral=True)

    @discord.ui.button(
        label="Draw", style=discord.ButtonStyle.danger, emoji="🎲", custom_id="draw_card"
    )
    async def draw_card_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if self.game.busy:
            return await interaction.response.send_message("⏳ Game is busy...", ephemeral=True)
        if self.game.current_player().id != interaction.user.id:
            return await interaction.response.send_message("❌ Not your turn!", ephemeral=True)
        await self.cog.process_draw(interaction, self.game)

    @discord.ui.button(
        label="Spectate", style=discord.ButtonStyle.primary, emoji="👀", custom_id="spectate"
    )
    async def spectate_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        self.game.spectators.add(interaction.user.id)
        await interaction.response.send_message("👀 Spectating!", ephemeral=True)

    @discord.ui.button(
        label="End Game", style=discord.ButtonStyle.danger, emoji="🛑", custom_id="end_game"
    )
    async def end_game_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if interaction.user.id != self.game.host.id:
            return await interaction.response.send_message("❌ Only host can end game.", ephemeral=True)
        await interaction.response.send_message("🛑 Game ended by host.", ephemeral=True)
        await self.cog.force_end_game(self.game, interaction.user)


class ExplodingKittens(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.active_games: dict[int, ExplodingKittensGame] = {}
        self.cat_cards = ["Tacocat", "Hairy Potato Cat", "Cattermelon", "Rainbow Cat", "Beard Cat"]

    def get_card_emoji(self, card: str) -> str:
        emojis = {
            "Exploding Kitten": "💣", "Defuse": "🛡️", "Nope": "🚫", "Attack": "⚔️",
            "Skip": "⏭️", "Favor": "🤝", "Shuffle": "🔀", "See the Future": "🔮",
            "Tacocat": "🌮", "Hairy Potato Cat": "🥔", "Cattermelon": "🍉", "Rainbow Cat": "🌈", "Beard Cat": "🧔",
        }
        return emojis.get(card, "🃏")

    @commands.command(name="sync_kittens")
    async def sync_kittens(self, ctx):
        """Run this command if you don't see the 10 player slots!"""
        await self.bot.tree.sync()
        await ctx.send("✅ Slash commands synced! Please restart your Discord app if they don't appear immediately.")

    async def process_card_play(self, interaction: discord.Interaction, game: ExplodingKittensGame, card: str):
        player = interaction.user
        # ... (Simplified for brevity, core logic remains same as original but needs scaling for large games) ...
        # Standard card logic (Same as before)
        if card in self.cat_cards:
            if game.count_card_in_hand(player.id, card) < 2:
                return await interaction.response.send_message(f"❌ You need 2x {card}!", ephemeral=True)
            game.busy = True
            game.play_cards(player.id, [card, card])
            
            # Stealing Logic
            active_opponents = [p for p in game.get_active_players() if p.id != player.id]
            if not active_opponents:
                game.busy = False
                return await interaction.response.send_message("No one to steal from!", ephemeral=True)
            
            options = [discord.SelectOption(label=p.name, value=str(p.id)) for p in active_opponents[:25]]
            select = discord.ui.Select(placeholder="Steal from whom?", options=options)
            
            async def steal_callback(i: discord.Interaction):
                target_id = int(select.values[0])
                if game.hands[target_id]:
                    stolen = random.choice(game.hands[target_id])
                    game.hands[target_id].remove(stolen)
                    game.hands[player.id].append(stolen)
                    await i.response.send_message(f"Stole card from <@{target_id}>!", ephemeral=False)
                game.busy = False
                await self.update_game_board(game)
            select.callback = steal_callback
            view = discord.ui.View(timeout=30)
            view.add_item(select)
            await interaction.response.send_message("Select a victim:", view=view, ephemeral=True)
            return

        # NOPE logic
        if card in ["Attack", "Favor", "Skip", "See the Future", "Shuffle"]:
            game.busy = True
            game.play_card(player.id, card)
            nope_view = NopeWaitView(game, player)
            msg = await interaction.channel.send(f"🎴 **{player.mention}** plays **{card}**! ⏳ 5s to NOPE...", view=nope_view)
            await interaction.response.send_message(f"Played {card}, waiting...", ephemeral=True)
            await nope_view.wait()
            if nope_view.noped:
                game.hands[player.id].append(card)
                if card in game.discard: game.discard.remove(card)
                await msg.edit(content=f"🚫 NOPED by {nope_view.noper.mention}!", view=None)
                game.busy = False
                await self.update_game_board(game)
                return
            await self.execute_card_effect(interaction, game, card, player)
            game.busy = False
            await self.update_game_board(game)
            return

        if not game.play_card(player.id, card):
            return await interaction.response.send_message("You don't have that card.", ephemeral=True)
        await interaction.response.send_message(f"Played **{card}**.", ephemeral=True)
        await game.channel.send(f"🎴 {player.mention} played **{card}**.", delete_after=15)
        await self.update_game_board(game)

    async def execute_card_effect(self, interaction, game, card, player):
        # Effects logic
        if card == "Skip":
            game.turns_to_take -= 1
            if game.turns_to_take <= 0:
                game.turns_to_take = 1
                game.next_player()
        elif card == "Attack":
            game.turns_to_take += 2
            game.next_player()
        elif card == "See the Future":
            future = game.see_future(3)
            embed = discord.Embed(title="Future", description=f"{future}", color=discord.Color.purple())
            await player.send(embed=embed)
        elif card == "Shuffle":
            game.shuffle_deck()
        elif card == "Favor":
            await interaction.channel.send(f"Favor played by {player.mention}. Give them a card manually.")

    async def process_draw(self, interaction: discord.Interaction, game: ExplodingKittensGame):
        game.busy = True
        player = interaction.user
        card = game.draw_card()
        if not card:
            await interaction.response.send_message("Deck empty!", ephemeral=True)
            game.busy = False; return

        if card == "Exploding Kitten":
            if "Defuse" in game.hands[player.id]:
                game.play_card(player.id, "Defuse")
                view = KittenInsertView(len(game.deck))
                await interaction.response.send_message("💣 **KITTEN!** Defused. Where to put it?", view=view, ephemeral=True)
                await view.wait()
                game.insert_kitten(view.selected_position or 0)
                await interaction.channel.send(f"🛡️ {player.mention} defused the kitten.")
            else:
                game.eliminated.add(player.id)
                await interaction.channel.send(f"💥 **{player.mention} EXPLODED!**")
                if winner := game.check_winner(): await self.end_game(game, winner); return
        else:
            game.hands[player.id].append(card)
            await interaction.response.send_message(f"Drew **{card}**.", ephemeral=True)

        if player.id not in game.eliminated:
            game.turns_to_take -= 1
            if game.turns_to_take <= 0:
                game.turns_to_take = 1
                game.next_player()

        game.busy = False
        await self.update_game_board(game)

    async def update_game_board(self, game: ExplodingKittensGame):
        if game.check_winner(): return
        desc = f"Turn: {game.current_player().mention}\nCards in deck: {len(game.deck)}\nTurns: {game.turns_to_take}"
        embed = discord.Embed(title="Exploding Kittens", description=desc, color=discord.Color.red())
        active_lines = [f"{'😼' if p.id not in game.eliminated else '💀'} {p.mention} ({len(game.hands[p.id])})" for p in game.players]
        embed.add_field(name="Players", value="\n".join(active_lines), inline=False)
        view = GameControlView(game, self)
        if game.game_message:
            try: await game.game_message.delete()
            except: pass
        game.game_message = await game.channel.send(embed=embed, view=view)

    async def end_game(self, game, winner):
        await game.channel.send(embed=discord.Embed(title="WINNER", description=f"{winner.mention} wins!", color=discord.Color.gold()))
        self.cleanup_game(game)

    async def force_end_game(self, game, user):
        self.cleanup_game(game)

    def cleanup_game(self, game):
        for k, v in list(self.active_games.items()):
            if v == game: del self.active_games[k]

    # --- THIS IS THE KEY PART FOR 10 PLAYERS ---
    @app_commands.command(name="explodingkittens", description="Start an Exploding Kittens game (2–10 players).")
    async def start_game(
        self,
        interaction: discord.Interaction,
        p2: discord.User,
        p3: Optional[discord.User] = None,
        p4: Optional[discord.User] = None,
        p5: Optional[discord.User] = None,
        p6: Optional[discord.User] = None,
        p7: Optional[discord.User] = None,
        p8: Optional[discord.User] = None,
        p9: Optional[discord.User] = None,
        p10: Optional[discord.User] = None,
    ):
        if interaction.channel_id in self.active_games:
            return await interaction.response.send_message("Game already running here.", ephemeral=True)
        
        # Collect players
        raw_players = [interaction.user, p2, p3, p4, p5, p6, p7, p8, p9, p10]
        players = [p for p in raw_players if p is not None]
        
        # Validation
        if len(players) < 2: return await interaction.response.send_message("Need 2+ players.", ephemeral=True)
        if len(set(p.id for p in players)) != len(players): return await interaction.response.send_message("No duplicates!", ephemeral=True)
        if any(p.bot for p in players): return await interaction.response.send_message("No bots.", ephemeral=True)

        game = ExplodingKittensGame(players, interaction.channel, host=interaction.user)
        self.active_games[interaction.channel_id] = game
        
        await interaction.response.send_message("Starting game...", ephemeral=False)
        await self.update_game_board(game)

async def setup(bot: commands.Bot):
    await bot.add_cog(ExplodingKittens(bot))