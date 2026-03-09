import discord
from discord.ext import commands
from discord import app_commands
import random
import asyncio
from typing import Dict, List, Optional
from enum import Enum
import traceback
from collections import defaultdict

class Phase(Enum):
    LOBBY = "lobby"
    NIGHT = "night"
    DAY = "day"
    VOTING = "voting"
    ENDED = "ended"

class Player:
    def __init__(self, user: discord.Member, player_id: int, role: str = "pending", is_bot: bool = False):
        self.user = user
        self.player_id = player_id
        self.role = role
        self.alive = True
        self.visited_by = []
        self.target = None
        self.is_bot = is_bot
        self.bot_name = None
        self.protected = False
        self.has_acted = False
        self.last_protected_id = None
        self.voted = False
        self.vote_locked = False
    
    def display_name(self):
        name = self.bot_name if self.is_bot else self.user.display_name
        status = "☠️" if not self.alive else ""
        return f"{status} {name}".strip()
    
    def can_act(self):
        """Check if player can perform night actions"""
        return self.alive and self.role not in ["Townfolk", "pending"]
    
    def can_vote(self):
        """Check if player can vote during day phase"""
        return self.alive
    
    def reset_night(self):
        """Reset night-specific flags"""
        self.has_acted = False
        self.protected = False
        self.visited_by = []
        self.target = None
    
    def reset_day(self):
        """Reset day-specific flags"""
        self.voted = False
        self.vote_locked = False

class MafiaGame:
    def __init__(self, host: discord.Member, channel: discord.TextChannel, cog):
        self.host = host
        self.channel = channel
        self.cog = cog
        self.players: Dict[int, Player] = {}
        self.started = False
        self.phase = Phase.LOBBY
        self.night_actions = {}
        self.votes = {}
        self.game_message = None
        self.vote_message = None
        self.status_message = None
        self.bot_counter = 0
        self.day_count = 0
        self.night_count = 0
        self.night_timer_task = None
        self.vote_timer_task = None
        self.processing = False  # Prevent double-processing
        
        # Expanded bot name pool with unique generation
        self.first_names = [
            "Marcus", "Elena", "Vincent", "Sofia", "James", "Isabella",
            "Lucas", "Emma", "Oliver", "Mia", "Alexander", "Charlotte",
            "Sebastian", "Amelia", "Benjamin", "Harper", "Theodore", "Evelyn",
            "Samuel", "Abigail", "Daniel", "Emily", "Matthew", "Elizabeth"
        ]
        
        self.last_names = [
            "Stone", "Frost", "Cross", "Russo", "Harper", "Quinn",
            "Blake", "Steele", "Kane", "Wolfe", "Rivers", "Drake",
            "Pierce", "Vaughn", "Sterling", "Blackwood", "Hawthorne", "Monroe"
        ]
        
        self.used_bot_names = set()
        
        self.death_scenarios = [
            "was found lifeless in a dark alleyway",
            "disappeared near the docks - their body washed ashore at dawn",
            "was discovered in their home, door left eerily ajar",
            "vanished from the town square - only their hat remained",
            "was dragged into the shadows by unknown figures",
            "never returned from their evening walk",
            "was found slumped over their desk with a threatening note",
            "met a mysterious fate in the old church at midnight",
            "was poisoned at the local tavern",
            "fell from the bell tower under suspicious circumstances"
        ]

    # ============ PLAYER MANAGEMENT ============
    async def add_player(self, interaction: discord.Interaction):
        if self.started:
            return await interaction.response.send_message("❌ Game already started!", ephemeral=True)
        if interaction.user.id in self.players:
            return await interaction.response.send_message("✅ You're already in the game!", ephemeral=True)

        self.players[interaction.user.id] = Player(interaction.user, interaction.user.id, "pending", False)
        await interaction.response.send_message(f"✅ **Joined!** {len(self.players)} player(s) ready.", ephemeral=True)
        await self.update_lobby()

    def generate_unique_bot_name(self):
        """Generate a unique bot name that hasn't been used"""
        max_attempts = 100
        for _ in range(max_attempts):
            first = random.choice(self.first_names)
            last = random.choice(self.last_names)
            name = f"🤖 {first} {last}"
            if name not in self.used_bot_names:
                self.used_bot_names.add(name)
                return name
        
        # Fallback with number suffix
        base_name = f"🤖 {random.choice(self.first_names)} {random.choice(self.last_names)}"
        counter = 1
        while f"{base_name} #{counter}" in self.used_bot_names:
            counter += 1
        name = f"{base_name} #{counter}"
        self.used_bot_names.add(name)
        return name

    def add_bot_players(self, count: int):
        """Add smart AI bots with unique names and stable IDs"""
        for _ in range(count):
            bot_id = 900000000 + self.bot_counter
            self.bot_counter += 1
            bot = Player(self.host, bot_id, "pending", True)
            bot.bot_name = self.generate_unique_bot_name()
            self.players[bot_id] = bot

    # ============ GAME START ============
    async def start_game(self, interaction: discord.Interaction):
        if interaction.user.id != self.host.id:
            return await interaction.response.send_message("❌ Only the host can start!", ephemeral=True)

        real_count = len([p for p in self.players.values() if not p.is_bot])
        if real_count < 1:
            return await interaction.response.send_message("❌ Need at least 1 player!", ephemeral=True)

        # Fill with bots to reach 7 players
        if len(self.players) < 7:
            bots_needed = 7 - len(self.players)
            self.add_bot_players(bots_needed)
            await interaction.response.send_message(f"🤖 Added **{bots_needed} AI players**!", ephemeral=True)
            await asyncio.sleep(1)
        else:
            await interaction.response.send_message("🎬 **Starting game...**", ephemeral=True)

        self.started = True
        await self.assign_roles()
        await self.dm_roles()
        
        self.phase = Phase.NIGHT
        self.night_count = 1
        
        embed = discord.Embed(
            title="🎬 THE GAME BEGINS",
            description=(
                "🌙 **NIGHT 1** - The town falls silent...\n\n"
                "The Mafia awakens in the darkness. Citizens sleep, unaware of the danger.\n\n"
                "**Power roles:** Check your DMs and use `/action` to act!\n"
                "⏱️ **60 seconds** to complete night actions."
            ),
            color=0x2b2d31
        )
        embed.set_footer(text="Mafia, Detective, Doctor - your time is now")
        
        await self.channel.send(embed=embed)
        await self.update_game_board()
        
        # Give players time to read before bot actions
        await asyncio.sleep(5)
        await self.bot_night_actions()
        
        # Start night timer
        self.night_timer_task = asyncio.create_task(self.night_timer())

    async def assign_roles(self):
        """Smart role distribution based on player count"""
        p_list = list(self.players.values())
        random.shuffle(p_list)
        count = len(p_list)
        
        # Balanced role distribution
        if count <= 5:
            roles = ["Mafia", "Mafia", "Detective", "Doctor", "Townfolk"]
        elif count <= 7:
            roles = ["Mafia", "Mafia", "Detective", "Doctor", "Vigilante", "Townfolk", "Townfolk"]
        elif count <= 9:
            roles = ["Mafia", "Mafia", "Mafia", "Detective", "Doctor", "Vigilante", "Tracker", "Townfolk", "Townfolk"]
        else:
            roles = ["Mafia"] * 3 + ["Detective", "Doctor", "Vigilante", "Tracker", "Lookout"] + ["Townfolk"] * (count - 8)
        
        # Ensure we have exact count
        while len(roles) < count:
            roles.append("Townfolk")
        roles = roles[:count]
        
        for i, player in enumerate(p_list):
            player.role = roles[i]

    async def dm_roles(self):
        """Send detailed role cards to players"""
        role_info = {
            "Mafia": {
                "desc": "🔪 **MAFIA** - Criminal syndicate member",
                "ability": "Vote with your team each night to eliminate a townsperson",
                "goal": "Eliminate townfolk until you equal or outnumber them",
                "color": 0xe74c3c
            },
            "Detective": {
                "desc": "🔍 **DETECTIVE** - Investigator of truth",
                "ability": "Each night, investigate one player to learn if they're Good or Evil",
                "goal": "Find and eliminate all Mafia members",
                "color": 0x3498db
            },
            "Doctor": {
                "desc": "💊 **DOCTOR** - Protector of the innocent",
                "ability": "Each night, protect one player from death (cannot protect same person twice in a row)",
                "goal": "Keep townfolk alive and identify the Mafia",
                "color": 0x2ecc71
            },
            "Vigilante": {
                "desc": "🎯 **VIGILANTE** - Justice in the shadows",
                "ability": "You can eliminate players at night (use wisely!)",
                "goal": "Help eliminate the Mafia without hitting innocents",
                "color": 0xe67e22
            },
            "Tracker": {
                "desc": "👣 **TRACKER** - Shadow follower",
                "ability": "Each night, follow one player to see who they visit",
                "goal": "Gather intel to expose the Mafia",
                "color": 0x9b59b6
            },
            "Lookout": {
                "desc": "👀 **LOOKOUT** - Silent observer",
                "ability": "Each night, watch a player's house to see who visits them",
                "goal": "Collect evidence and find suspicious activity",
                "color": 0x1abc9c
            },
            "Townfolk": {
                "desc": "🏘️ **TOWNFOLK** - Ordinary citizen",
                "ability": "No special powers, but your vote is powerful in the day phase",
                "goal": "Discuss, deduce, and vote out the Mafia during the day",
                "color": 0x95a5a6
            }
        }
        
        # Find mafia members for mafia players
        mafia_list = [p.display_name() for p in self.players.values() if p.role == "Mafia"]
        
        for player in self.players.values():
            if player.is_bot:
                continue
            
            info = role_info.get(player.role, role_info["Townfolk"])
            
            embed = discord.Embed(
                title="🎭 Your Secret Role",
                description=f"{info['desc']}\n\n*This information is private - don't share it!*",
                color=info["color"]
            )
            embed.add_field(name="🎯 Your Ability", value=info["ability"], inline=False)
            embed.add_field(name="🏆 Win Condition", value=info["goal"], inline=False)
            
            if player.role == "Mafia" and len(mafia_list) > 1:
                embed.add_field(
                    name="🤝 Your Mafia Team",
                    value="\n".join([f"• {name}" for name in mafia_list]),
                    inline=False
                )
            
            embed.set_footer(text="Use /action in the game channel during night phase")
            
            try:
                await player.user.send(embed=embed)
            except:
                await self.channel.send(f"⚠️ Could not DM {player.user.mention} - please enable DMs!")

    # ============ NIGHT PHASE ============
    async def night_timer(self):
        """Auto-process night after 60 seconds"""
        try:
            await asyncio.sleep(60)
            if self.phase == Phase.NIGHT and not self.processing:
                await self.channel.send("⏰ **Time's up!** Processing night actions...")
                await self.process_night()
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"❌ Error in night_timer: {e}")
            traceback.print_exc()

    async def bot_night_actions(self):
        """Enhanced AI night actions with smarter targeting"""
        if self.phase != Phase.NIGHT:
            return
        
        alive = [p for p in self.players.values() if p.alive]
        
        for bot in [p for p in alive if p.is_bot]:
            if bot.has_acted:
                continue
            
            valid_targets = [t for t in alive if t.player_id != bot.player_id]
            if not valid_targets:
                continue
            
            target = None
            action_type = None
            
            if bot.role == "Mafia":
                # Smart targeting: avoid other mafia, prioritize threats
                non_mafia = [t for t in valid_targets if t.role != "Mafia"]
                if non_mafia:
                    # Weighted selection: real players and power roles higher priority
                    weights = []
                    for t in non_mafia:
                        weight = 1.0
                        if not t.is_bot:
                            weight += 2.5  # Heavily prefer real players
                        if t.role in ["Detective", "Doctor"]:
                            weight += 2.0  # Target power roles
                        if t.role == "Vigilante":
                            weight += 1.5
                        weights.append(weight)
                    
                    target = random.choices(non_mafia, weights=weights)[0]
                    action_type = "kill"
                    bot.has_acted = True
            
            elif bot.role == "Detective":
                # Investigate with pattern - avoid same person twice
                suspects = [t for t in valid_targets if t.player_id != getattr(bot, 'last_investigated', None)]
                if not suspects:
                    suspects = valid_targets
                
                # Prefer investigating real players and suspicious targets
                weights = []
                for t in suspects:
                    weight = 1.0
                    if not t.is_bot:
                        weight += 1.5  # Real players first
                    weights.append(weight)
                
                target = random.choices(suspects, weights=weights)[0]
                bot.last_investigated = target.player_id
                action_type = "investigate"
                bot.has_acted = True
            
            elif bot.role == "Doctor":
                # Protect strategically, varying targets
                to_protect = [t for t in valid_targets if t.player_id != bot.last_protected_id]
                if not to_protect:
                    to_protect = valid_targets
                
                # Protect important roles or real players
                weights = []
                for t in to_protect:
                    weight = 1.0
                    if not t.is_bot:
                        weight += 2.0  # Protect real players more
                    if t.role in ["Detective", "Doctor"]:
                        weight += 1.0
                    weights.append(weight)
                
                target = random.choices(to_protect, weights=weights)[0]
                action_type = "protect"
                bot.last_protected_id = target.player_id
                bot.has_acted = True
            
            elif bot.role == "Vigilante":
                # Vigilante acts cautiously but decisively
                if random.random() < 0.4:  # 40% chance (increased from 30%)
                    weights = []
                    for t in valid_targets:
                        weight = 1.0
                        if not t.is_bot:
                            weight += 1.0  # Slight preference for real players
                        weights.append(weight)
                    target = random.choices(valid_targets, weights=weights)[0]
                    action_type = "vigilante_kill"
                    bot.has_acted = True
            
            elif bot.role == "Tracker":
                target = random.choice(valid_targets)
                action_type = "track"
                bot.has_acted = True
            
            elif bot.role == "Lookout":
                target = random.choice(valid_targets)
                action_type = "lookout"
                bot.has_acted = True
            
            if target and action_type:
                self.night_actions[bot.player_id] = {
                    'actor': bot,
                    'target': target,
                    'type': action_type
                }

    async def process_night(self):
        """Process all night actions and transition to day"""
        if self.phase != Phase.NIGHT or self.processing:
            return
        
        self.processing = True
        
        try:
            # Cancel timer safely
            if self.night_timer_task:
                try:
                    self.night_timer_task.cancel()
                    await asyncio.sleep(0.1)  # Let cancellation complete
                except:
                    pass
                finally:
                    self.night_timer_task = None
            
            # Process all actions
            mafia_votes = defaultdict(int)
            protected_ids = set()
            investigations = []
            tracks = []
            lookouts = []
            vig_kills = []
            
            for action in self.night_actions.values():
                try:
                    actor = action['actor']
                    target = action.get('target')
                    
                    if not actor.alive or not target:
                        continue
                    
                    if action['type'] == "kill":
                        mafia_votes[target.player_id] += 1
                        target.visited_by.append(actor.player_id)
                    
                    elif action['type'] == "protect":
                        protected_ids.add(target.player_id)
                        target.visited_by.append(actor.player_id)
                    
                    elif action['type'] == "investigate":
                        alignment = "🔴 EVIL (Mafia)" if target.role == "Mafia" else "🟢 GOOD (Town)"
                        investigations.append((actor, target, alignment))
                        target.visited_by.append(actor.player_id)
                    
                    elif action['type'] == "track":
                        tracks.append((actor, target))
                    
                    elif action['type'] == "lookout":
                        lookouts.append((actor, target))
                    
                    elif action['type'] == "vigilante_kill":
                        vig_kills.append((actor, target))
                        target.visited_by.append(actor.player_id)
                
                except Exception as e:
                    print(f"❌ Error processing action: {e}")
                    continue
            
            # Determine mafia target (majority vote)
            mafia_target = None
            if mafia_votes:
                most_voted_id = max(mafia_votes, key=mafia_votes.get)
                mafia_target = self.players.get(most_voted_id)
            
            # Build morning story
            self.day_count += 1
            
            embed = discord.Embed(
                title=f"☀️ DAY {self.day_count} BEGINS",
                description="Morning light breaks over the town...",
                color=0xffd700
            )
            
            deaths = []
            saved = []
            
            # Check mafia kill
            if mafia_target and mafia_target.alive:
                if mafia_target.player_id in protected_ids:
                    saved.append(f"🛡️ **{mafia_target.display_name()}** was attacked but saved by the Doctor!")
                else:
                    mafia_target.alive = False
                    deaths.append(mafia_target)
                    scenario = random.choice(self.death_scenarios)
                    embed.add_field(
                        name=f"💀 {mafia_target.display_name().lstrip('☠️').strip()}",
                        value=f"_{scenario}_\n**Role:** {mafia_target.role}",
                        inline=False
                    )
            
            # Check vigilante kills
            for vig_actor, vig_target in vig_kills:
                if vig_target.alive:
                    if vig_target.player_id in protected_ids:
                        saved.append(f"🛡️ **{vig_target.display_name()}** was shot but protected!")
                    else:
                        vig_target.alive = False
                        deaths.append(vig_target)
                        embed.add_field(
                            name=f"🎯 {vig_target.display_name().lstrip('☠️').strip()}",
                            value=f"_Shot by a Vigilante in the night_\n**Role:** {vig_target.role}",
                            inline=False
                        )
            
            # Add saves to embed
            if saved:
                embed.add_field(name="💚 Lives Saved", value="\n".join(saved), inline=False)
            
            if not deaths and not saved:
                embed.add_field(
                    name="✨ Peaceful Night",
                    value="*No one died. The town breathes a sigh of relief...*",
                    inline=False
                )
            
            embed.set_footer(text=f"Night {self.day_count} concluded | Day phase begins")
            await self.channel.send(embed=embed)
            
            # Send private results
            for actor, target, result in investigations:
                if not actor.is_bot and actor.alive:
                    try:
                        inv_embed = discord.Embed(
                            title="🔍 Investigation Result",
                            description=f"**{target.display_name().lstrip('☠️').strip()}** is {result}",
                            color=0x3498db
                        )
                        await actor.user.send(embed=inv_embed)
                    except:
                        pass
            
            for actor, target in tracks:
                if not actor.is_bot and actor.alive:
                    try:
                        if target.player_id in self.night_actions and self.night_actions[target.player_id].get('target'):
                            visited = self.night_actions[target.player_id]['target']
                            result = f"**{target.display_name().lstrip('☠️').strip()}** visited **{visited.display_name().lstrip('☠️').strip()}**"
                        else:
                            result = f"**{target.display_name().lstrip('☠️').strip()}** stayed home"
                        
                        track_embed = discord.Embed(
                            title="👣 Tracking Result",
                            description=result,
                            color=0x9b59b6
                        )
                        await actor.user.send(embed=track_embed)
                    except:
                        pass
            
            for actor, target in lookouts:
                if not actor.is_bot and actor.alive:
                    try:
                        visitors = [self.players[vid].display_name().lstrip('☠️').strip() for vid in target.visited_by if vid in self.players]
                        if visitors:
                            result = f"**{target.display_name().lstrip('☠️').strip()}** was visited by: {', '.join(visitors)}"
                        else:
                            result = f"**{target.display_name().lstrip('☠️').strip()}** had no visitors"
                        
                        look_embed = discord.Embed(
                            title="👀 Lookout Result",
                            description=result,
                            color=0x1abc9c
                        )
                        await actor.user.send(embed=look_embed)
                    except:
                        pass
            
            # Reset for new phase
            self.night_actions.clear()
            for p in self.players.values():
                p.reset_night()
            
            await self.update_game_board()
            
            # Check win condition
            if await self.check_win():
                return
            
            await asyncio.sleep(3)
            
            # Transition to voting
            self.phase = Phase.VOTING
            await self.start_voting()
            
        except Exception as e:
            print(f"❌ CRITICAL ERROR IN PROCESS_NIGHT: {e}")
            traceback.print_exc()
            await self.channel.send(f"⚠️ **ERROR**: {str(e)}")
        finally:
            self.processing = False

    # ============ DAY PHASE - VOTING ============
    async def start_voting(self):
        """Start the day phase voting"""
        if self.phase != Phase.VOTING:
            return
        
        self.votes.clear()
        for p in self.players.values():
            p.reset_day()
        
        alive = [p for p in self.players.values() if p.alive]
        
        if not alive:
            print("❌ No alive players for voting!")
            return
        
        embed = discord.Embed(
            title="🗳️ TOWN MEETING - VOTING PHASE",
            description=(
                "**The town gathers to discuss the night's events.**\n\n"
                "Discuss suspicions and vote to eliminate someone.\n"
                f"**{len(alive)} players alive**\n\n"
                "⏱️ **You have 120 seconds to vote**"
            ),
            color=0xff9500
        )
        
        alive_list = "\n".join([f"✅ {p.display_name()}" for p in alive])
        embed.add_field(name="👥 Alive Players", value=alive_list, inline=False)
        embed.set_footer(text="Click a name to vote")
        
        try:
            view = MafiaVoteView(self, alive)
            self.vote_message = await self.channel.send(embed=embed, view=view)
        except Exception as e:
            print(f"❌ Error in start_voting: {e}")
            traceback.print_exc()
            await self.channel.send(f"⚠️ Error creating voting: {str(e)}")
            return
        
        # Bots vote after players have time to see the interface
        await asyncio.sleep(8)
        await self.bot_votes(alive)
        
        # Start vote timer
        self.vote_timer_task = asyncio.create_task(self.vote_timer())

    async def vote_timer(self):
        """Auto-tally votes after 120 seconds"""
        try:
            await asyncio.sleep(120)
            if self.phase == Phase.VOTING and not self.processing:
                await self.channel.send("⏰ **Voting time expired!** Tallying votes...")
                await self.tally_votes()
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"❌ Error in vote_timer: {e}")
            traceback.print_exc()

    async def bot_votes(self, alive):
        """Smart bot voting - only alive bots vote"""
        alive_bots = [p for p in alive if p.is_bot and not p.voted]
        
        for bot in alive_bots:
            valid_targets = [t for t in alive if t.player_id != bot.player_id]
            
            if not valid_targets:
                continue
            
            if bot.role == "Mafia":
                # Mafia coordinate votes - never vote for each other
                non_mafia = [t for t in valid_targets if t.role != "Mafia"]
                if non_mafia:
                    # Smart targeting - prefer voting real players
                    weights = []
                    for t in non_mafia:
                        weight = 1.0
                        if not t.is_bot:
                            weight += 1.5
                        weights.append(weight)
                    target = random.choices(non_mafia, weights=weights)[0]
                else:
                    continue  # Skip if only mafia left
            else:
                # Town roles vote with logic
                if random.random() < 0.1:  # 10% chance to skip (was 15%)
                    target = None
                else:
                    # Slight preference for suspicious-looking players
                    weights = [1.0] * len(valid_targets)
                    target = random.choices(valid_targets, weights=weights)[0]
            
            self.votes[bot.player_id] = target
            bot.voted = True
        
        await self.update_vote_display()
        
        # Check if all players have voted
        alive_count = len(alive)
        if len(self.votes) >= alive_count:
            await self.check_auto_advance()

    async def cast_vote(self, interaction: discord.Interaction, target: Optional[Player]):
        """Handle player vote"""
        if self.phase != Phase.VOTING:
            return await interaction.response.send_message("❌ Not voting phase!", ephemeral=True)
        
        if interaction.user.id not in self.players:
            return await interaction.response.send_message("❌ You're not in this game!", ephemeral=True)
        
        voter = self.players[interaction.user.id]
        
        if not voter.can_vote():
            return await interaction.response.send_message("💀 Dead players cannot vote!", ephemeral=True)
        
        if voter.vote_locked:
            return await interaction.response.send_message("🔒 You've already locked in your vote!", ephemeral=True)
        
        # Record vote
        self.votes[voter.player_id] = target
        voter.voted = True
        voter.vote_locked = True
        
        if target:
            await interaction.response.send_message(
                f"✅ **Vote locked in** for **{target.display_name().lstrip('☠️').strip()}**",
                ephemeral=True
            )
        else:
            await interaction.response.send_message("⏭️ **Voted to skip** - no elimination", ephemeral=True)
        
        await self.update_vote_display()
        
        # Check if all alive players have voted
        alive = [p for p in self.players.values() if p.alive]
        if len(self.votes) >= len(alive):
            await self.check_auto_advance()

    async def check_auto_advance(self):
        """Auto-advance when all players have voted"""
        if self.phase != Phase.VOTING or self.processing:
            return
        
        alive = [p for p in self.players.values() if p.alive]
        if len(self.votes) < len(alive):
            return
        
        # All players voted - announce and proceed
        await self.channel.send("✅ **All players have voted!** Tallying results...")
        await asyncio.sleep(2)
        await self.tally_votes()

    async def update_vote_display(self):
        """Update voting embed with current vote counts"""
        if not self.vote_message or self.phase != Phase.VOTING:
            return
        
        alive = [p for p in self.players.values() if p.alive]
        voted = len(self.votes)
        total = len(alive)
        
        # Count votes
        vote_counts = defaultdict(int)
        for target in self.votes.values():
            if target:
                vote_counts[target.player_id] += 1
        
        # Build vote display
        vote_display = []
        for player in sorted(alive, key=lambda p: vote_counts.get(p.player_id, 0), reverse=True):
            count = vote_counts.get(player.player_id, 0)
            if count > 0:
                bars = "█" * count
                vote_display.append(f"**{player.display_name()}**: {bars} `{count}`")
        
        skip_count = sum(1 for v in self.votes.values() if v is None)
        if skip_count > 0:
            bars = "░" * skip_count
            vote_display.append(f"⏭️ **Skip**: {bars} `{skip_count}`")
        
        progress = "█" * voted + "░" * (total - voted)
        
        embed = discord.Embed(
            title="🗳️ VOTING IN PROGRESS",
            description=(
                f"**{voted}/{total}** voted `{progress}`\n\n"
                + "\n".join(vote_display or ["*No votes yet...*"])
            ),
            color=0xff9500 if voted < total else 0x2ecc71
        )
        
        if voted >= total:
            embed.set_footer(text="✅ All votes in! Tallying...")
        else:
            embed.set_footer(text=f"{total - voted} player(s) still need to vote")
        
        try:
            await self.vote_message.edit(embed=embed)
        except:
            pass

    async def tally_votes(self):
        """Count votes and eliminate a player"""
        if self.phase != Phase.VOTING or self.processing:
            return
        
        self.processing = True
        
        try:
            # Cancel vote timer
            if self.vote_timer_task:
                try:
                    self.vote_timer_task.cancel()
                    await asyncio.sleep(0.1)
                except:
                    pass
                finally:
                    self.vote_timer_task = None
            
            # Disable voting buttons
            if self.vote_message:
                try:
                    view = discord.ui.View()
                    for child in self.vote_message.components:
                        for item in child.children:
                            item.disabled = True
                    await self.vote_message.edit(view=view)
                except:
                    pass
            
            # Count votes with tie-breaking
            vote_counts = defaultdict(int)
            for target in self.votes.values():
                if target:
                    vote_counts[target.player_id] += 1
            
            skip_votes = sum(1 for v in self.votes.values() if v is None)
            
            # Determine elimination
            eliminated = None
            if vote_counts:
                max_votes = max(vote_counts.values())
                
                # Check for ties
                tied_ids = [pid for pid, count in vote_counts.items() if count == max_votes]
                
                # Check if skip wins
                if skip_votes > max_votes:
                    embed = discord.Embed(
                        title="⏭️ NO ELIMINATION",
                        description=(
                            f"**The town voted to skip** ({skip_votes} votes)\n\n"
                            "*No one was eliminated. Night falls once more...*"
                        ),
                        color=0x95a5a6
                    )
                    await self.channel.send(embed=embed)
                
                elif len(tied_ids) > 1:
                    # Tie - random selection
                    most_voted_id = random.choice(tied_ids)
                    eliminated = self.players.get(most_voted_id)
                    
                    tied_names = [self.players[pid].display_name().lstrip('☠️').strip() for pid in tied_ids]
                    
                    embed = discord.Embed(
                        title="⚖️ TIE VOTE - RANDOM SELECTION",
                        description=(
                            f"**Tied at {max_votes} votes:** {', '.join(tied_names)}\n\n"
                            f"💀 **{eliminated.display_name().lstrip('☠️').strip()}** was randomly selected for elimination!\n"
                            f"**Role:** {eliminated.role}"
                        ),
                        color=0xe67e22
                    )
                    await self.channel.send(embed=embed)
                    eliminated.alive = False
                
                else:
                    # Clear winner
                    most_voted_id = tied_ids[0]
                    eliminated = self.players.get(most_voted_id)
                    
                    embed = discord.Embed(
                        title="⚖️ TOWN VERDICT",
                        description=(
                            f"💀 **{eliminated.display_name().lstrip('☠️').strip()}** was eliminated by vote!\n"
                            f"**Votes:** {max_votes}\n"
                            f"**Role:** {eliminated.role}\n\n"
                            "*Night falls over the town...*"
                        ),
                        color=0xe74c3c
                    )
                    await self.channel.send(embed=embed)
                    eliminated.alive = False
            
            elif skip_votes > 0:
                embed = discord.Embed(
                    title="⏭️ NO ELIMINATION",
                    description="*The town chose not to eliminate anyone. Night approaches...*",
                    color=0x95a5a6
                )
                await self.channel.send(embed=embed)
            
            self.votes.clear()
            
            # Check win condition
            if await self.check_win():
                return
            
            # Transition to night
            self.phase = Phase.NIGHT
            self.night_count += 1
            
            await asyncio.sleep(3)
            await self.update_game_board()
            
            embed = discord.Embed(
                title=f"🌙 NIGHT {self.night_count}",
                description=(
                    "Darkness falls over the town. Citizens lock their doors...\n\n"
                    "**Power roles:** Use `/action` to act!\n"
                    "⏱️ **60 seconds** to complete actions"
                ),
                color=0x2b2d31
            )
            await self.channel.send(embed=embed)
            
            # Reset for new night
            for p in self.players.values():
                p.reset_night()
                p.reset_day()
            
            await asyncio.sleep(3)
            await self.bot_night_actions()
            
            # Start new night timer
            self.night_timer_task = asyncio.create_task(self.night_timer())
            
        except Exception as e:
            print(f"❌ ERROR IN TALLY_VOTES: {e}")
            traceback.print_exc()
            await self.channel.send(f"⚠️ **ERROR**: {str(e)}")
        finally:
            self.processing = False

    # ============ WIN CONDITIONS ============
    async def check_win(self):
        """Check win conditions"""
        alive = [p for p in self.players.values() if p.alive]
        mafia = [p for p in alive if p.role == "Mafia"]
        town = [p for p in alive if p.role != "Mafia"]
        
        winner = None
        
        # Town wins: all mafia dead
        if not mafia:
            embed = discord.Embed(
                title="🎉 TOWN VICTORY!",
                description=(
                    "**All Mafia members have been eliminated!**\n\n"
                    "Justice prevails! The town is safe once more."
                ),
                color=0x2ecc71
            )
            embed.set_footer(text="Town wins!")
            winner = "TOWN"
        
        # Mafia wins: equal or outnumber town
        elif len(mafia) >= len(town):
            embed = discord.Embed(
                title="😈 MAFIA VICTORY!",
                description=(
                    "**The Mafia controls the town!**\n\n"
                    "Evil has won. The Mafia holds the majority."
                ),
                color=0xe74c3c
            )
            embed.set_footer(text="Mafia wins!")
            winner = "MAFIA"
        
        if winner:
            await self.channel.send(embed=embed)
            await asyncio.sleep(2)
            await self.end_game()
            return True
        
        return False

    async def end_game(self):
        """End the game and reveal roles"""
        self.started = False
        self.phase = Phase.ENDED
        
        # Cancel all timers
        for task in [self.night_timer_task, self.vote_timer_task]:
            if task:
                try:
                    task.cancel()
                except:
                    pass
        
        # Separate and format roles
        mafia_players = []
        town_players = []
        
        for p in sorted(self.players.values(), key=lambda x: (not x.alive, x.role)):
            status = "☠️" if not p.alive else "✅"
            role_emoji = "🔴" if p.role == "Mafia" else "🟢"
            player_name = p.display_name().lstrip('☠️').strip()
            line = f"{status} **{player_name}** — {role_emoji} `{p.role}`"
            
            if p.role == "Mafia":
                mafia_players.append(line)
            else:
                town_players.append(line)
        
        embed = discord.Embed(
            title="🎭 FINAL ROLE REVEAL",
            color=0x5865F2
        )
        
        embed.add_field(
            name="🔴 MAFIA TEAM",
            value="\n".join(mafia_players) if mafia_players else "*None*",
            inline=False
        )
        
        embed.add_field(
            name="🟢 TOWN TEAM",
            value="\n".join(town_players) if town_players else "*None*",
            inline=False
        )
        
        embed.set_footer(text=f"Game lasted {self.night_count} nights | Thanks for playing!")
        await self.channel.send(embed=embed)
        
        # Clean up
        if self.channel.id in self.cog.games:
            del self.cog.games[self.channel.id]

    # ============ UI UPDATES ============
    async def update_lobby(self):
        real = [p for p in self.players.values() if not p.is_bot]
        bots_needed = max(0, 7 - len(self.players))
        
        embed = discord.Embed(
            title="🎭 MAFIA EXTREME - LOBBY",
            description=(
                "**A deadly game of deception and deduction**\n\n"
                "Gather your wits and prepare for the ultimate battle of truth vs lies!\n"
                "The town's fate depends on your instincts and courage."
            ),
            color=0x5865F2
        )
        
        if real:
            player_list = "\n".join([f"✅ {p.display_name()}" for p in real])
            embed.add_field(
                name=f"👥 Real Players ({len(real)}/7)",
                value=player_list,
                inline=False
            )
        
        if bots_needed > 0:
            embed.add_field(
                name="🤖 AI Players",
                value=f"*{bots_needed} smart AI players will join at game start*",
                inline=False
            )
        
        embed.add_field(
            name="📖 Quick Rules",
            value=(
                "🌙 **Night Phase**: Power roles act in secret\n"
                "☀️ **Day Phase**: Discuss & vote to eliminate suspects\n"
                "🎯 **Town Goal**: Find & eliminate all Mafia\n"
                "😈 **Mafia Goal**: Equal or outnumber the town"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🎲 7-Player Roles",
            value=(
                "• 2 Mafia members\n"
                "• 1 Detective (investigates players)\n"
                "• 1 Doctor (protects players)\n"
                "• 1 Vigilante (can kill at night)\n"
                "• 2 Townfolk (voting power)"
            ),
            inline=False
        )
        
        embed.set_footer(text=f"Host: {self.host.display_name} | Click Join to enter")
        
        if self.game_message:
            try:
                await self.game_message.edit(embed=embed)
            except:
                pass
        
        if self.game_message:
            try:
                await self.game_message.edit(embed=embed)
            except:
                pass

    async def update_game_board(self):
        """Display concise game status"""
        alive = [p for p in self.players.values() if p.alive]
        dead = [p for p in self.players.values() if not p.alive]
        
        mafia_alive = len([p for p in alive if p.role == "Mafia"])
        town_alive = len([p for p in alive if p.role != "Mafia"])
        
        # Determine current status message
        if self.phase == Phase.NIGHT:
            phase_msg = f"🌙 NIGHT {self.night_count} - Power roles acting"
        elif self.phase == Phase.VOTING:
            phase_msg = f"☀️ DAY {self.day_count} - Voting in progress"
        else:
            phase_msg = "Game Over"
        
        embed = discord.Embed(
            title="📊 GAME STATUS",
            description=phase_msg,
            color=0x2b2d31
        )
        
        # Team stats with visual representation
        mafia_bar = "🔴" * mafia_alive + "⬜" * (3 - mafia_alive)
        town_bar = "🟢" * town_alive + "⬜" * max(0, 7 - len(dead) - town_alive)
        
        embed.add_field(name="🔴 Mafia", value=f"{mafia_bar} **{mafia_alive}**", inline=True)
        embed.add_field(name="🟢 Town", value=f"{town_bar} **{town_alive}**", inline=True)
        embed.add_field(name="⚖️ Total", value=f"**{len(alive)}/7** alive", inline=True)
        
        # Alive players list
        if alive:
            if len(alive) <= 8:
                alive_display = "\n".join([f"  {p.display_name()}" for p in sorted(alive, key=lambda x: x.role)])
            else:
                alive_display = f"  {len(alive)} players in the game"
            embed.add_field(name=f"✅ ALIVE ({len(alive)})", value=alive_display, inline=False)
        
        # Dead players with roles
        if dead:
            if len(dead) <= 6:
                dead_display = "\n".join([f"  ☠️ {p.display_name().lstrip('☠️').strip()} — {p.role}" for p in dead])
            else:
                dead_display = f"  {len(dead)} players eliminated"
            embed.add_field(name=f"⚰️ ELIMINATED ({len(dead)})", value=dead_display, inline=False)
        
        embed.set_footer(text="Mafia ≥ Town = Mafia Wins | All Mafia Dead = Town Wins")
        
        try:
            await self.channel.send(embed=embed)
        except Exception as e:
            print(f"❌ Error sending game board: {e}")

# ============ VIEWS ============
class MafiaGameView(discord.ui.View):
    def __init__(self, game):
        super().__init__(timeout=600)
        self.game = game

    @discord.ui.button(label="Join Game", emoji="🎭", style=discord.ButtonStyle.success)
    async def join(self, itx: discord.Interaction, btn: discord.ui.Button):
        await self.game.add_player(itx)

    @discord.ui.button(label="Start Game", emoji="🎬", style=discord.ButtonStyle.primary)
    async def start(self, itx: discord.Interaction, btn: discord.ui.Button):
        await self.game.start_game(itx)

    @discord.ui.button(label="End Game", emoji="🛑", style=discord.ButtonStyle.danger)
    async def end(self, itx: discord.Interaction, btn: discord.ui.Button):
        if itx.user.id == self.game.host.id:
            await itx.response.send_message("🛑 Ending game...", ephemeral=True)
            await self.game.end_game()
        else:
            await itx.response.send_message("❌ Only host can end!", ephemeral=True)

class MafiaVoteView(discord.ui.View):
    def __init__(self, game, alive_players):
        super().__init__(timeout=120)
        self.game = game
        
        if not alive_players:
            print("⚠️ No alive players for voting")
            return
        
        try:
            # Add player buttons (max 20)
            for i, player in enumerate(alive_players[:20]):
                btn = discord.ui.Button(
                    label=player.user.display_name[:80],
                    style=discord.ButtonStyle.secondary,
                    row=i // 5
                )
                btn.callback = self.create_vote_callback(player)
                self.add_item(btn)
            
            # Skip button
            skip_btn = discord.ui.Button(
                label="Skip Vote",
                emoji="⏭️",
                style=discord.ButtonStyle.danger,
                row=4
            )
            skip_btn.callback = self.vote_skip
            self.add_item(skip_btn)
            
        except Exception as e:
            print(f"❌ Error creating vote view: {e}")
            traceback.print_exc()

    def create_vote_callback(self, target_player):
        async def callback(itx: discord.Interaction):
            try:
                await self.game.cast_vote(itx, target_player)
            except Exception as e:
                print(f"❌ Vote callback error: {e}")
                await itx.response.send_message(f"❌ Error: {str(e)}", ephemeral=True)
        return callback
    
    async def vote_skip(self, itx: discord.Interaction):
        try:
            await self.game.cast_vote(itx, None)
        except Exception as e:
            print(f"❌ Skip vote error: {e}")
            await itx.response.send_message(f"❌ Error: {str(e)}", ephemeral=True)

class MafiaActionView(discord.ui.View):
    def __init__(self, game, player, alive_targets):
        super().__init__(timeout=300)
        self.game = game
        self.player = player
        
        for i, target in enumerate(alive_targets[:20]):
            btn = discord.ui.Button(
                label=target.user.display_name[:80],
                style=discord.ButtonStyle.secondary,
                row=i // 5
            )
            btn.callback = self.create_action_callback(target)
            self.add_item(btn)

    def create_action_callback(self, target):
        async def callback(itx: discord.Interaction):
            try:
                if self.game.phase != Phase.NIGHT:
                    return await itx.response.send_message("❌ Not night phase!", ephemeral=True)
                
                if self.player.has_acted:
                    return await itx.response.send_message("❌ Already acted!", ephemeral=True)
                
                action_map = {
                    "Mafia": "kill",
                    "Detective": "investigate",
                    "Doctor": "protect",
                    "Tracker": "track",
                    "Lookout": "lookout",
                    "Vigilante": "vigilante_kill"
                }
                
                action_type = action_map.get(self.player.role)
                if not action_type:
                    return await itx.response.send_message("❌ Invalid action!", ephemeral=True)
                
                # Validation
                if self.player.role == "Doctor" and self.player.last_protected_id == target.player_id:
                    return await itx.response.send_message(
                        "❌ Cannot protect the same person twice in a row!",
                        ephemeral=True
                    )
                
                if self.player.role == "Mafia" and target.role == "Mafia":
                    return await itx.response.send_message(
                        "❌ Cannot target your fellow Mafia!",
                        ephemeral=True
                    )
                
                # Record action
                self.player.has_acted = True
                if self.player.role == "Doctor":
                    self.player.last_protected_id = target.player_id
                
                self.game.night_actions[self.player.player_id] = {
                    'actor': self.player,
                    'target': target,
                    'type': action_type
                }
                
                action_msgs = {
                    "kill": f"🔪 Targeted **{target.user.display_name}** for elimination",
                    "investigate": f"🔍 Investigating **{target.user.display_name}**",
                    "protect": f"🛡️ Protecting **{target.user.display_name}**",
                    "track": f"👣 Following **{target.user.display_name}**",
                    "lookout": f"👀 Watching **{target.user.display_name}**",
                    "vigilante_kill": f"🎯 Shooting **{target.user.display_name}**"
                }
                
                await itx.response.send_message(
                    f"✅ {action_msgs.get(action_type, 'Action recorded')}",
                    ephemeral=True
                )
                
            except Exception as e:
                print(f"❌ Action error: {e}")
                traceback.print_exc()
                await itx.response.send_message(f"❌ Error: {str(e)}", ephemeral=True)
        
        return callback

# ============ COG ============
class MafiaGameCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.games = {}

    @app_commands.command(name="mafia", description="🎭 Start Mafia Extreme")
    async def mafia(self, itx: discord.Interaction):
        if itx.channel.id in self.games:
            return await itx.response.send_message("❌ Game already running!", ephemeral=True)
        
        game = MafiaGame(itx.user, itx.channel, self)
        self.games[itx.channel.id] = game
        
        view = MafiaGameView(game)
        
        embed = discord.Embed(
            title="🎭 MAFIA EXTREME",
            description=(
                "**A deadly game of deception awaits...**\n\n"
                "Will you uncover the truth or fall victim to the shadows?"
            ),
            color=0x5865F2
        )
        embed.set_footer(text="Click Join Game to enter")
        
        await itx.response.send_message(embed=embed, view=view)
        game.game_message = await itx.original_response()

    @app_commands.command(name="action", description="🎯 Perform night action")
    async def action(self, itx: discord.Interaction):
        if itx.channel.id not in self.games:
            return await itx.response.send_message("❌ No active game!", ephemeral=True)
        
        game = self.games[itx.channel.id]
        
        if itx.user.id not in game.players:
            return await itx.response.send_message("❌ Not in game!", ephemeral=True)
        
        player = game.players[itx.user.id]
        
        if not player.alive:
            return await itx.response.send_message("💀 You are dead!", ephemeral=True)
        
        if game.phase != Phase.NIGHT:
            return await itx.response.send_message("❌ Not night phase!", ephemeral=True)
        
        if not player.can_act():
            msg = "😴 Townfolk have no night action" if player.role == "Townfolk" else "❌ Cannot act"
            return await itx.response.send_message(msg, ephemeral=True)
        
        if player.has_acted:
            return await itx.response.send_message("❌ Already acted!", ephemeral=True)
        
        alive = [p for p in game.players.values() if p.alive and p.player_id != player.player_id]
        
        view = MafiaActionView(game, player, alive)
        
        action_titles = {
            "Mafia": "🔪 Choose your target to eliminate",
            "Detective": "🔍 Choose who to investigate",
            "Doctor": "💊 Choose who to protect",
            "Vigilante": "🎯 Choose who to shoot",
            "Tracker": "👣 Choose who to follow",
            "Lookout": "👀 Choose who to watch"
        }
        
        title = action_titles.get(player.role, "🎯 Choose your target")
        await itx.response.send_message(f"**{title}**", view=view, ephemeral=True)

    @app_commands.command(name="process", description="⚡ Force process current phase (Host)")
    async def process(self, itx: discord.Interaction):
        if itx.channel.id not in self.games:
            return await itx.response.send_message("❌ No active game!", ephemeral=True)
        
        game = self.games[itx.channel.id]
        
        if itx.user.id != game.host.id:
            return await itx.response.send_message("❌ Host only!", ephemeral=True)
        
        if game.phase == Phase.NIGHT:
            await itx.response.send_message("⏳ Processing night...", ephemeral=True)
            await game.process_night()
        elif game.phase == Phase.VOTING:
            await itx.response.send_message("⏳ Tallying votes...", ephemeral=True)
            await game.tally_votes()
        else:
            await itx.response.send_message("❌ Nothing to process!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(MafiaGameCog(bot))