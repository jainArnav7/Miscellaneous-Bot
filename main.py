"""
Discord Bot - Main Entry Point (ULTRA-OPTIMIZED)

Requirements:
    pip install discord.py python-dotenv
"""

import discord
from discord.ext import commands
import asyncio
import os
from dotenv import load_dotenv
import traceback
import time

# ============================================================================
# CONFIGURATION
# ============================================================================

load_dotenv()
TOKEN = os.getenv('TOKEN')
DEBUG_GUILD_ID = os.getenv('DEBUG_GUILD_ID')

# ============================================================================
# BOT SETUP - Optimized Intents
# ============================================================================

# Only enable necessary intents for better performance
intents = discord.Intents.default()
intents.message_content = True  # For message commands
intents.members = True          # For member info
intents.guilds = True           # For guild info

bot = commands.Bot(
    command_prefix='!',
    intents=intents,
    help_command=None,
    max_messages=1000  # Reduced cache size for faster performance
)

# ============================================================================
# ⚡ ULTRA-FAST CONCURRENT COG LOADING
# ============================================================================

async def load_single_cog(cog_name: str) -> tuple:
    """Load a single cog and return result"""
    try:
        await bot.load_extension(f'cogs.{cog_name}')
        return (True, cog_name, None)
    except Exception as e:
        return (False, cog_name, str(e))


async def load_cogs():
    """
    Load all cogs CONCURRENTLY for maximum speed
    This loads all cogs in parallel instead of one-by-one
    """
    start_time = time.time()
    cogs_dir = './cogs'

    if not os.path.exists(cogs_dir):
        print(f"⚠️  Warning: '{cogs_dir}' directory not found. Creating it...")
        os.makedirs(cogs_dir)
        print(f"✅ Created '{cogs_dir}' directory")
        return

    # Files to skip
    skip_files = {'music.py', 'game_utils.py', '__init__.py', '__pycache__'}

    # Get all cog files
    cog_files = [
        filename[:-3]  # Remove .py extension
        for filename in sorted(os.listdir(cogs_dir))
        if filename.endswith('.py') and filename not in skip_files
    ]

    if not cog_files:
        print("⚠️  No cogs found to load")
        return

    print("\n⚡ Loading cogs with TURBO SPEED...")
    print("━" * 60)

    # Load all cogs CONCURRENTLY (in parallel)
    tasks = [load_single_cog(cog_name) for cog_name in cog_files]
    results = await asyncio.gather(*tasks)

    # Process results
    loaded = []
    failed = []

    for success, cog_name, error in results:
        if success:
            print(f"  ✅ {cog_name}")
            loaded.append(cog_name)
        else:
            print(f"  ❌ {cog_name}: {error}")
            failed.append((cog_name, error))

    elapsed = time.time() - start_time

    print("━" * 60)
    print(f"⚡ Loaded {len(loaded)} cog(s) in {elapsed:.2f}s | Failed: {len(failed)}")
    
    if failed:
        print("\n⚠️  Failed cogs:")
        for cog_name, error in failed:
            print(f"  • {cog_name}: {error}")
    
    print()


# ============================================================================
# ⚡ INSTANT COMMAND SYNC
# ============================================================================

async def sync_commands():
    """
    Sync slash commands with optimal strategy:
    - Guild sync: INSTANT (< 1 second)
    - Global sync: Background task (doesn't block startup)
    """
    if not DEBUG_GUILD_ID:
        print("⚠️  DEBUG_GUILD_ID not set — syncing globally (may take ~1 hour)")
        print("💡 Add DEBUG_GUILD_ID=your_server_id to .env for INSTANT sync\n")
        
        try:
            synced = await bot.tree.sync()
            print(f"✅ Synced {len(synced)} command(s) globally\n")
        except Exception as e:
            print(f"❌ Global sync failed: {e}\n")
        return

    # Validate guild ID
    try:
        guild_id = int(DEBUG_GUILD_ID)
    except ValueError:
        print(f"❌ Invalid DEBUG_GUILD_ID: '{DEBUG_GUILD_ID}'\n")
        return

    guild = discord.Object(id=guild_id)

    # INSTANT guild sync
    try:
        start = time.time()
        synced = await bot.tree.sync(guild=guild)
        elapsed = time.time() - start
        
        print(f"⚡ INSTANT SYNC: {len(synced)} command(s) to guild {guild_id} in {elapsed:.2f}s")
        
        if synced:
            print("📋 Synced commands:")
            for cmd in synced:
                print(f"   • /{cmd.name}")
        print()
        
        # Background global sync (doesn't block)
        asyncio.create_task(sync_global_background())
        
    except discord.HTTPException as e:
        print(f"❌ Failed to sync to guild {guild_id}: {e}\n")


async def sync_global_background():
    """Sync commands globally in the background"""
    await asyncio.sleep(2)  # Small delay
    try:
        print("🌍 Starting background global sync...")
        synced = await bot.tree.sync()
        print(f"✅ Background sync complete: {len(synced)} command(s)\n")
    except Exception as e:
        print(f"⚠️  Background sync failed: {e}\n")


# ============================================================================
# SETUP HOOK - Runs ONCE before login
# ============================================================================

@bot.event
async def setup_hook():
    """
    Optimized setup hook:
    1. Load cogs concurrently (FAST!)
    2. Sync commands instantly
    """
    startup_time = time.time()
    
    # Load all cogs in parallel
    await load_cogs()
    
    # Sync commands
    await sync_commands()
    
    total_time = time.time() - startup_time
    print(f"⚡ Total setup time: {total_time:.2f}s\n")


# ============================================================================
# EVENT HANDLERS
# ============================================================================

@bot.event
async def on_ready():
    """Called when the bot connects"""
    print("\n" + "=" * 60)
    print("✅ BOT ONLINE AND READY!")
    print("=" * 60)
    print(f"📛 Bot:     {bot.user.name}")
    print(f"🆔 ID:      {bot.user.id}")
    print(f"🌐 Servers: {len(bot.guilds)}")
    print(f"📦 Cogs:    {len(bot.cogs)}")
    print(f"⚡ Latency: {round(bot.latency * 1000)}ms")
    print("=" * 60 + "\n")

    # Set status
    await bot.change_presence(
        activity=discord.Game(name="🎮 /help | Ultra-fast & ready!"),
        status=discord.Status.online
    )


@bot.event
async def on_guild_join(guild):
    """Auto-sync when joining a new server"""
    print(f"\n✅ Joined new server: {guild.name} (ID: {guild.id})")
    
    # If using guild sync, sync to this new server instantly
    if DEBUG_GUILD_ID:
        try:
            guild_obj = discord.Object(id=guild.id)
            synced = await bot.tree.sync(guild=guild_obj)
            print(f"⚡ Instantly synced {len(synced)} commands to {guild.name}\n")
        except Exception as e:
            print(f"⚠️  Could not sync to {guild.name}: {e}\n")


@bot.event
async def on_command_error(ctx, error):
    """Global error handler for prefix commands"""
    if isinstance(error, commands.CommandNotFound):
        return  # Silently ignore
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Missing required argument: `{error.param.name}`")
    else:
        print(f"⚠️  Unhandled error in {ctx.command}: {error}")


# ============================================================================
# BUILT-IN SLASH COMMANDS
# ============================================================================

@bot.tree.command(name="help", description="Show all available commands")
async def help_slash(interaction: discord.Interaction):
    """Enhanced help command with better formatting"""
    embed = discord.Embed(
        title="📚 Bot Commands",
        description="Here are all available slash commands:",
        color=discord.Color.blue()
    )

    # Get commands from cogs
    for cog_name, cog in sorted(bot.cogs.items()):
        cog_commands = [
            cmd for cmd in bot.tree.walk_commands()
            if hasattr(cmd, 'cog') and cmd.cog and cmd.cog.qualified_name == cog_name
        ]

        if cog_commands:
            lines = [f"`/{cmd.name}` — {cmd.description or 'No description'}" 
                    for cmd in cog_commands[:10]]  # Limit to 10 per cog
            
            if len(cog_commands) > 10:
                lines.append(f"... and {len(cog_commands) - 10} more")
            
            embed.add_field(
                name=f"📁 {cog_name}",
                value="\n".join(lines),
                inline=False
            )

    # Built-in commands
    built_in = [
        "`/help`    — Show this help message",
        "`/sync`    — Re-sync slash commands (admin)",
        "`/offline` — Shut down bot (admin)",
        "`/ping`    — Check bot latency",
    ]
    embed.add_field(name="⚙️ Built-in", value="\n".join(built_in), inline=False)

    embed.set_footer(text=f"⚡ {len(bot.cogs)} cogs loaded | {round(bot.latency * 1000)}ms latency")
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name="sync", description="Re-sync slash commands (admin only)")
async def sync_slash(interaction: discord.Interaction):
    """Force command sync - admin only"""
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Administrator permission required", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    
    try:
        start = time.time()
        synced = await bot.tree.sync(guild=interaction.guild)
        elapsed = time.time() - start
        
        await interaction.followup.send(
            f"✅ Synced {len(synced)} command(s) in {elapsed:.2f}s",
            ephemeral=True
        )
    except Exception as e:
        await interaction.followup.send(f"❌ Sync failed: {e}", ephemeral=True)


@bot.tree.command(name="offline", description="Shut down the bot (admin only)")
async def offline_slash(interaction: discord.Interaction):
    """Gracefully shut down - admin only"""
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Administrator permission required", ephemeral=True)
        return

    await interaction.response.send_message("🛑 Shutting down...", ephemeral=True)
    print("\n🔴 Bot shutting down by admin command...")
    await bot.close()


@bot.tree.command(name="ping", description="Check bot latency")
async def ping_slash(interaction: discord.Interaction):
    """Check bot response time"""
    latency = round(bot.latency * 1000)
    
    # Latency color coding
    if latency < 100:
        color = discord.Color.green()
        status = "Excellent"
    elif latency < 200:
        color = discord.Color.gold()
        status = "Good"
    else:
        color = discord.Color.red()
        status = "Poor"
    
    embed = discord.Embed(
        title="🏓 Pong!",
        description=f"**Latency:** {latency}ms ({status})",
        color=color
    )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)


# ============================================================================
# ADMIN PREFIX COMMANDS (backup)
# ============================================================================

@bot.command(name="reload")
async def reload_command(ctx, cog: str = None):
    """Reload a cog or all cogs (admin only)"""
    if not ctx.author.guild_permissions.administrator:
        return await ctx.send("❌ Administrator permission required")
    
    if cog:
        # Reload specific cog
        try:
            await bot.reload_extension(f'cogs.{cog}')
            await ctx.send(f"✅ Reloaded `{cog}`")
        except Exception as e:
            await ctx.send(f"❌ Failed to reload `{cog}`: {e}")
    else:
        # Reload all cogs
        cogs_dir = './cogs'
        skip_files = {'music.py', 'game_utils.py', '__init__.py', '__pycache__'}
        
        reloaded = []
        failed = []
        
        for filename in os.listdir(cogs_dir):
            if filename.endswith('.py') and filename not in skip_files:
                cog_name = filename[:-3]
                try:
                    await bot.reload_extension(f'cogs.{cog_name}')
                    reloaded.append(cog_name)
                except Exception as e:
                    failed.append(f"{cog_name}: {e}")
        
        msg = f"✅ Reloaded {len(reloaded)} cog(s)"
        if failed:
            msg += f"\n❌ Failed: {', '.join(failed)}"
        
        await ctx.send(msg)


# ============================================================================
# MAIN ENTRY POINT - Optimized Startup
# ============================================================================

async def main():
    """Main bot startup with error handling"""
    if not TOKEN:
        print("❌ ERROR: TOKEN not found in .env file!")
        print("💡 Create a .env file with:")
        print("   TOKEN=your_discord_bot_token")
        print("   DEBUG_GUILD_ID=your_server_id")
        return

    print("\n" + "=" * 60)
    print("⚡ STARTING BOT WITH TURBO MODE")
    print("=" * 60)
    print(f"🔑 Token:    {TOKEN[:15]}...{TOKEN[-5:]}")
    print(f"🎯 Guild ID: {DEBUG_GUILD_ID or 'Not set (global sync)'}")
    print("=" * 60 + "\n")

    start_time = time.time()

    async with bot:
        print("🚀 Connecting to Discord...\n")
        await bot.start(TOKEN)

    # Calculate total runtime
    total_time = time.time() - start_time
    print(f"\n⚡ Bot ran for {total_time:.2f}s")


# ============================================================================
# SCRIPT ENTRY POINT - Enhanced Error Handling
# ============================================================================

if __name__ == "__main__":
    try:
        if not TOKEN:
            print("\n❌ ERROR: No TOKEN found in .env file!")
            print("💡 Create a .env file in this directory with:")
            print("   TOKEN=your_discord_bot_token")
            print("   DEBUG_GUILD_ID=your_server_id  (optional, for instant sync)")
            print("\n📚 Get your token from: https://discord.com/developers/applications")
            input("\n⏸️  Press Enter to exit...")
        else:
            asyncio.run(main())

    except KeyboardInterrupt:
        print("\n\n👋 Bot stopped by user (Ctrl+C)")

    except discord.LoginFailure:
        print("\n❌ ERROR: Invalid bot token!")
        print("💡 Check your TOKEN in the .env file")
        print("💡 Get a valid token from: https://discord.com/developers/applications")
        input("\n⏸️  Press Enter to exit...")

    except discord.PrivilegedIntentsRequired:
        print("\n❌ ERROR: Missing privileged intents!")
        print("💡 Enable these in Discord Developer Portal:")
        print("   1. Go to https://discord.com/developers/applications")
        print("   2. Select your bot → Bot tab")
        print("   3. Enable these intents:")
        print("      • SERVER MEMBERS INTENT")
        print("      • MESSAGE CONTENT INTENT")
        input("\n⏸️  Press Enter to exit...")

    except Exception as e:
        print(f"\n❌ FATAL ERROR: {type(e).__name__}")
        print(f"   {e}")
        traceback.print_exc()
        input("\n⏸️  Press Enter to exit...")

    finally:
        print("\n✅ Script ended gracefully\n")