import discord
from discord.ext import commands
from discord import app_commands
import random
from typing import Optional

class QuoteSelectView(discord.ui.View):
    def __init__(self, quotes_list, user, cog, interaction_channel):
        super().__init__(timeout=60)
        self.selected_quote = None
        self.user = user
        self.cog = cog
        self.channel = interaction_channel
        
        # Create dropdown with all quotes
        options = []
        for i, quote in enumerate(quotes_list[:25], 1):  # Discord limit is 25 options
            # Truncate long quotes for display
            display = quote if len(quote) <= 100 else quote[:97] + "..."
            options.append(
                discord.SelectOption(
                    label=f"{i}. {display[:100]}",
                    value=str(i-1),
                    description=quote[:100] if len(quote) <= 100 else None
                )
            )
        
        select = discord.ui.Select(
            placeholder="Choose a quote...",
            options=options,
            custom_id="quote_select"
        )
        select.callback = self.select_callback
        self.add_item(select)
        
        # Add random button
        random_btn = discord.ui.Button(
            label="Random Quote",
            emoji="🎲",
            style=discord.ButtonStyle.primary,
            custom_id="random"
        )
        random_btn.callback = self.random_callback
        self.add_item(random_btn)
        
        self.quotes_list = quotes_list
    
    async def select_callback(self, interaction: discord.Interaction):
        # Get the select component that was interacted with
        select = [item for item in self.children if isinstance(item, discord.ui.Select)][0]
        quote_index = int(select.values[0])
        self.selected_quote = self.quotes_list[quote_index]
        await self.send_imitation(interaction)
    
    async def random_callback(self, interaction: discord.Interaction):
        self.selected_quote = random.choice(self.quotes_list)
        await self.send_imitation(interaction)
    
    async def send_imitation(self, interaction: discord.Interaction):
        # Defer and delete
        await interaction.response.defer()
        try:
            await interaction.delete_original_response()
        except:
            pass
        
        # Get or create webhook
        webhooks = await self.channel.webhooks()
        webhook = None
        
        for wh in webhooks:
            if wh.name == "Future Gang Imitate":
                webhook = wh
                break
        
        if not webhook:
            webhook = await self.channel.create_webhook(
                name="Future Gang Imitate",
                reason="Imitate command webhook"
            )
        
        # Send as the user
        try:
            await webhook.send(
                content=self.selected_quote,
                username=self.user.display_name,
                avatar_url=self.user.display_avatar.url,
                wait=False
            )
        except Exception as e:
            await self.channel.send(f"**{self.user.display_name}:** {self.selected_quote}")
        
        self.stop()
    
    async def on_timeout(self):
        # Disable all buttons on timeout
        for item in self.children:
            item.disabled = True

class Imitate(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
        # User quotes database
        self.quotes = {
            1444151210696511548: {  # Swasti
                "name": "Swasti",
                "quotes": [
                    "Aaaaaaaaaa",
                    "Ya",
                    ":/",
                    "(╯°□°)╯︵ ┻━┻",
                    "Anyways, hows life?",
                    "disnt",
                    "Coolio",
                    "Where's the food?",
                    "...",
                    "Uhm",
                    "Mhm",
                    "huh",
                    "ingore"
                ]
            },
            839630790207995914: {  # Arnav
                "name": "Arnav",
                "quotes": [
                    "😭🙏",
                    "😏",
                    "Bru",
                    "He he he ha",
                    "...",
                    "tend poot"
                ]
            },
            1335807126370517026: {  # Aditi
                "name": "Aditi",
                "quotes": [
                    "I love Felix 🩷",
                    "YAEY",
                    "Grr",
                    "...",
                    "^^",
                    "UwU",
                    "67",
                    "I AM A FURRY! WOOF WOOF!",
                    "mwehehehehe"
                ]
            },
            1162765971115745310: {  # Aadi
                "name": "Aadi",
                "quotes": [
                    "he he he ha",
                    "slide",
                    "HAIL NAH",
                    "bru",
                    "cap",
                    "unc monk chunk",
                    "unc",
                    "...",
                    "turinging",
                    "woorking"
                ]
            },
            1426333195594371304: {  # Neev
                "name": "Neev",
                "quotes": [
                    "grr",
                    "I love Blox fruits",
                    "...",
                    "MR BEASSST GIVE ME SOME MONEYYYYYYYYYYYYY!"
                ]
            }
        }
        print("   [OK] Imitate cog loaded successfully")

    @app_commands.command(name="imitate", description="🎭 Imitate your friends using their iconic quotes")
    @app_commands.describe(user="The user you want to imitate")
    async def imitate(self, interaction: discord.Interaction, user: discord.User):
        # Check if user has quotes
        if user.id not in self.quotes:
            return await interaction.response.send_message(
                f"❌ No quotes available for {user.display_name}!",
                ephemeral=True
            )
        
        user_data = self.quotes[user.id]
        quotes_list = user_data["quotes"]
        
        # Create embed with quote selection
        embed = discord.Embed(
            title=f"🎭 Imitate {user.display_name}",
            description="Select a quote from the dropdown menu below, or click **Random Quote** for a surprise!",
            color=0x5865F2
        )
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.set_footer(text=f"{len(quotes_list)} quotes available")
        
        # Create view with dropdown
        view = QuoteSelectView(quotes_list, user, self, interaction.channel)
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @app_commands.command(name="quotes", description="📜 View all quotes for a user")
    @app_commands.describe(user="The user whose quotes you want to see")
    async def quotes(self, interaction: discord.Interaction, user: discord.User):
        if user.id not in self.quotes:
            return await interaction.response.send_message(
                f"❌ No quotes available for {user.display_name}!",
                ephemeral=True
            )
        
        user_data = self.quotes[user.id]
        
        embed = discord.Embed(
            title=f"💬 {user.display_name}'s Iconic Quotes",
            description="\n".join([f"{i}. **{q}**" for i, q in enumerate(user_data["quotes"], 1)]),
            color=0x5865F2
        )
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.set_footer(text=f"Use /imitate to say one of these quotes!")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(Imitate(bot))