import discord
from discord.ext import commands
from discord import app_commands
import json
import os
from datetime import datetime, timedelta
from typing import Optional
import asyncio

# --- CONFIGURATION ---
OWNER_ID = 1335807126370517026
# You can change these to whatever your server uses
REPORTS_CHANNEL_NAME = "reports"
APPEALS_CHANNEL_NAME = "appeals"

class ReportSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.reports_file = "reports.json"
        self.strikes_file = "strikes.json"
        # Lock to prevent data corruption during simultaneous writes
        self.data_lock = asyncio.Lock()
        
        self.load_data_sync()
        
        # Server Rules
        self.rules = {
            "1": "Don't delete other people's messages",
            "2": "Don't send stuff about others without consent",
            "3": "NO HOMOPHOBIA, RACISM, or discriminatory content",
            "4": "Take screenshots of rule violations",
            "5": "No falsely accusing (unless obviously a joke)",
            "6": "No chatting in reports channel",
            "7": "No shipping people (unless it's a joke)",
            "8": "Rizz is fine, just don't make it too deep",
            "9": "No sexual content, abuse, or harassment",
            "10": "Be respectful to friends and peers",
            "11": "Roasting is fine but no vulgar swearing/profanity",
            "12": "Do not delete bot messages",
            "13": "No Spamming (except in #spam)",
            "14": "Keep content in the right channels",
            "15": "No Begging for roles/items/currency",
            "16": "No Personal Information (Doxxing)",
            "17": "No Advertising/Self-Promotion without permission",
            "18": "Avoid Drama - stop if someone's uncomfortable",
            "19": "No @everyone or @here abuse",
            "20": "Keep real-life beef out of general channels",
            "21": "No Ear-Raping in VC",
            "22": "Don't Leak DMs - keep private messages private",
            "23": "No Random Invites without checking with group",
            "24": "Vouch System - You're responsible for invited members"
        }

    def load_data_sync(self):
        """Initial synchronous load on startup"""
        if os.path.exists(self.reports_file):
            with open(self.reports_file, 'r') as f:
                self.reports_data = json.load(f)
        else:
            self.reports_data = {"reports": [], "next_id": 1}
            with open(self.reports_file, 'w') as f:
                json.dump(self.reports_data, f, indent=4)

        if os.path.exists(self.strikes_file):
            with open(self.strikes_file, 'r') as f:
                self.strikes_data = json.load(f)
        else:
            self.strikes_data = {"strikes": {}}
            with open(self.strikes_file, 'w') as f:
                json.dump(self.strikes_data, f, indent=4)

    async def save_reports(self):
        """Thread-safe, non-blocking save"""
        async with self.data_lock:
            def _save():
                with open(self.reports_file, 'w') as f:
                    json.dump(self.reports_data, f, indent=4)
            await self.bot.loop.run_in_executor(None, _save)

    async def save_strikes(self):
        """Thread-safe, non-blocking save"""
        async with self.data_lock:
            def _save():
                with open(self.strikes_file, 'w') as f:
                    json.dump(self.strikes_data, f, indent=4)
            await self.bot.loop.run_in_executor(None, _save)

    async def get_next_report_id(self):
        async with self.data_lock:
            report_id = self.reports_data["next_id"]
            self.reports_data["next_id"] += 1
        await self.save_reports()
        return report_id

    def get_user_strikes(self, user_id):
        return self.strikes_data["strikes"].get(str(user_id), [])

    async def add_strike(self, user_id, report_id, reason, rule_number):
        user_id_str = str(user_id)
        if user_id_str not in self.strikes_data["strikes"]:
            self.strikes_data["strikes"][user_id_str] = []
        
        strike = {
            "report_id": report_id,
            "reason": reason,
            "rule_number": rule_number,
            "timestamp": datetime.now().isoformat(),
            "strike_number": len(self.strikes_data["strikes"][user_id_str]) + 1
        }
        
        self.strikes_data["strikes"][user_id_str].append(strike)
        await self.save_strikes()
        return strike["strike_number"]

    async def get_or_create_channel(self, guild, channel_name):
        """Helper to ensure channels exist"""
        channel = discord.utils.get(guild.text_channels, name=channel_name)
        if not channel:
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                guild.me: discord.PermissionOverwrite(read_messages=True)
            }
            # Try to add owner permissions if we can fetch them
            try:
                owner = await self.bot.fetch_user(OWNER_ID)
                overwrites[owner] = discord.PermissionOverwrite(read_messages=True)
            except:
                pass
                
            try:
                channel = await guild.create_text_channel(channel_name, overwrites=overwrites)
            except discord.Forbidden:
                return None
        return channel

    @app_commands.command(name="report", description="🚨 Report a user for breaking server rules")
    @app_commands.describe(
        user="The user you want to report",
        details="Additional details about the incident",
        evidence="Screenshot or image evidence (optional)"
    )
    async def report(
        self,
        interaction: discord.Interaction,
        user: discord.User,
        details: str,
        evidence: Optional[discord.Attachment] = None
    ):
        if user.id == interaction.user.id:
            return await interaction.response.send_message("❌ You cannot report yourself!", ephemeral=True)
        
        if user.bot:
            return await interaction.response.send_message("❌ You cannot report bots!", ephemeral=True)
        
        view = RuleSelectView(self, interaction.user, user, details, evidence, interaction.guild)
        
        embed = discord.Embed(
            title="🚨 Report User",
            description=f"**Reporting:** {user.mention}\n\n**Select the rule they violated from the dropdown below:**",
            color=0xff0000
        )
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.add_field(name="Details", value=details, inline=False)
        
        if evidence:
            embed.add_field(name="Evidence", value="[OK] Screenshot attached", inline=False)
        
        embed.set_footer(text="Select a rule to submit your report")
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    async def submit_report(self, reporter, reported_user, rule_number, rule_text, details, evidence, guild):
        report_id = await self.get_next_report_id()
        
        reports_channel = await self.get_or_create_channel(guild, REPORTS_CHANNEL_NAME)
        
        if not reports_channel:
            return None, f"[FAIL] Could not access or create #{REPORTS_CHANNEL_NAME}. Check permissions."
        
        embed = discord.Embed(
            title=f"🚨 Report #{report_id}",
            description="**A new report has been submitted**",
            color=0xff0000,
            timestamp=datetime.now()
        )
        
        embed.add_field(name="👤 Reported User", value=f"{reported_user.mention} (`{reported_user.id}`)", inline=False)
        embed.add_field(name="📋 Reporter", value=f"{reporter.mention} (`{reporter.id}`)", inline=False)
        embed.add_field(name="[WARN]️ Rule Violated", value=f"**Rule #{rule_number}:** {rule_text}", inline=False)
        embed.add_field(name="📝 Details", value=details, inline=False)
        
        current_strikes = len(self.get_user_strikes(reported_user.id))
        embed.add_field(name="📊 Current Strikes", value=f"`{current_strikes}` strike(s)", inline=False)
        
        embed.set_thumbnail(url=reported_user.display_avatar.url)
        embed.set_footer(text=f"Report ID: {report_id}")
        
        files = []
        if evidence:
            evidence_file = await evidence.to_file()
            files.append(evidence_file)
            embed.set_image(url=f"attachment://{evidence_file.filename}")
        
        action_view = ReportActionView(self, report_id, reporter, reported_user, rule_number, rule_text, details, guild)
        
        # Ping owner
        owner_ping = f"<@{OWNER_ID}>" 
        
        report_message = await reports_channel.send(
            content=f"🔔 {owner_ping} - New report submitted!",
            embed=embed,
            files=files,
            view=action_view
        )
        
        # Save report
        report_data = {
            "id": report_id,
            "reporter_id": reporter.id,
            "reporter_name": str(reporter),
            "reported_id": reported_user.id,
            "reported_name": str(reported_user),
            "rule_number": rule_number,
            "rule_text": rule_text,
            "details": details,
            "has_evidence": evidence is not None,
            "timestamp": datetime.now().isoformat(),
            "message_id": report_message.id,
            "status": "pending"
        }
        
        self.reports_data["reports"].append(report_data)
        await self.save_reports()
        
        return report_id, None

    @app_commands.command(name="myreports", description="📊 View your report history")
    async def my_reports(self, interaction: discord.Interaction):
        user_reports = [r for r in self.reports_data["reports"] if r["reporter_id"] == interaction.user.id and r["status"] != "deleted"]
        
        if not user_reports:
            return await interaction.response.send_message("📭 You haven't submitted any reports.", ephemeral=True)
        
        user_reports.sort(key=lambda x: x["timestamp"], reverse=True)
        
        embed = discord.Embed(
            title=f"📊 Your Report History",
            description=f"You have submitted **{len(user_reports)}** report(s)",
            color=0x5865F2
        )
        
        for report in user_reports[:10]:
            timestamp = datetime.fromisoformat(report["timestamp"])
            embed.add_field(
                name=f"Report #{report['id']} - {timestamp.strftime('%m/%d/%Y')}",
                value=f"**User:** {report['reported_name']}\n**Rule:** #{report['rule_number']}\n**Status:** {report['status']}",
                inline=False
            )
        
        if len(user_reports) > 10:
            embed.set_footer(text=f"Showing 10 of {len(user_reports)} reports")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="strikes", description="📊 View strikes for a user (Owner only)")
    @app_commands.describe(user="The user to check strikes for")
    async def view_strikes(self, interaction: discord.Interaction, user: discord.User):
        if interaction.user.id != OWNER_ID:
            return await interaction.response.send_message("[FAIL] Only the owner can view strikes!", ephemeral=True)
        
        strikes = self.get_user_strikes(user.id)
        
        if not strikes:
            return await interaction.response.send_message(f"[OK] {user.mention} has no strikes.", ephemeral=True)
        
        embed = discord.Embed(
            title=f"📊 Strikes for {user.display_name}",
            description=f"**Total Strikes:** {len(strikes)}",
            color=0xff0000 if len(strikes) >= 3 else 0xffa500
        )
        embed.set_thumbnail(url=user.display_avatar.url)
        
        for strike in strikes:
            timestamp = datetime.fromisoformat(strike["timestamp"])
            embed.add_field(
                name=f"Strike #{strike['strike_number']} - {timestamp.strftime('%m/%d/%Y')}",
                value=f"**Report:** #{strike['report_id']}\n**Rule:** #{strike['rule_number']}\n**Reason:** {strike['reason']}",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="appeal", description="📝 Appeal one of your strikes")
    async def appeal_strike(self, interaction: discord.Interaction):
        strikes = self.get_user_strikes(interaction.user.id)
        
        if not strikes:
            return await interaction.response.send_message("[OK] You have no strikes to appeal!", ephemeral=True)
        
        view = AppealSelectView(self, interaction.user, strikes, interaction.guild)
        
        embed = discord.Embed(
            title="📝 Appeal a Strike",
            description="Select which strike you want to appeal from the dropdown below.",
            color=0x5865F2
        )
        embed.add_field(name="Total Strikes", value=f"`{len(strikes)}`", inline=False)
        embed.set_footer(text="You must provide a reason for your appeal")
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @app_commands.command(name="rules", description="📜 View all server rules")
    async def view_rules(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📜 Server Rules",
            description="Please follow these rules to keep the server safe and fun!",
            color=0x5865F2
        )
        
        rule_text = ""
        for num, rule in self.rules.items():
            rule_text += f"**{num}.** {rule}\n"
        
        embed.description += f"\n\n{rule_text}"
        embed.set_footer(text="Use /report to report rule violations")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


class RuleSelectView(discord.ui.View):
    def __init__(self, cog, reporter, reported_user, details, evidence, guild):
        super().__init__(timeout=120)
        self.cog = cog
        self.reporter = reporter
        self.reported_user = reported_user
        self.details = details
        self.evidence = evidence
        self.guild = guild
        
        options = []
        for num, rule in list(cog.rules.items())[:25]:
            label = f"Rule {num}"
            description = rule[:100] if len(rule) <= 100 else rule[:97] + "..."
            options.append(
                discord.SelectOption(
                    label=label,
                    value=num,
                    description=description,
                    emoji="⚠️"
                )
            )
        
        select = discord.ui.Select(
            placeholder="Select the rule that was violated...",
            options=options,
            custom_id="rule_select"
        )
        select.callback = self.select_callback
        self.add_item(select)
    
    async def select_callback(self, interaction: discord.Interaction):
        select = [item for item in self.children if isinstance(item, discord.ui.Select)][0]
        rule_number = select.values[0]
        rule_text = self.cog.rules[rule_number]
        
        await interaction.response.defer(ephemeral=True)
        
        report_id, error = await self.cog.submit_report(
            self.reporter,
            self.reported_user,
            rule_number,
            rule_text,
            self.details,
            self.evidence,
            self.guild
        )
        
        if error:
            await interaction.followup.send(error, ephemeral=True)
            return
        
        confirm_embed = discord.Embed(
            title="[OK] Report Submitted Successfully",
            description=f"Your report has been submitted to the moderation team.",
            color=0x00ff00
        )
        confirm_embed.add_field(name="📋 Report ID", value=f"`#{report_id}`", inline=True)
        confirm_embed.add_field(name="👤 Reported User", value=self.reported_user.mention, inline=True)
        confirm_embed.add_field(name="[WARN]️ Rule Violated", value=f"Rule #{rule_number}", inline=True)
        confirm_embed.set_footer(text="The owner has been notified and will review your report")
        
        await interaction.followup.send(embed=confirm_embed, ephemeral=True)
        
        try:
            await interaction.delete_original_response()
        except:
            pass
        
        self.stop()


class ReportActionView(discord.ui.View):
    def __init__(self, cog, report_id, reporter, reported_user, rule_number, rule_text, details, guild):
        super().__init__(timeout=None)
        self.cog = cog
        self.report_id = report_id
        self.reporter = reporter
        self.reported_user = reported_user
        self.rule_number = rule_number
        self.rule_text = rule_text
        self.details = details
        self.guild = guild
    
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != OWNER_ID:
            await interaction.response.send_message("[FAIL] Only the owner can take action on reports!", ephemeral=True)
            return False
        return True
    
    @discord.ui.button(label="Valid - Add Strike", emoji="✅", style=discord.ButtonStyle.success)
    async def valid_strike(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        # Add strike
        strike_number = await self.cog.add_strike(
            self.reported_user.id,
            self.report_id,
            self.details,
            self.rule_number
        )
        
        # Update report status
        for report in self.cog.reports_data["reports"]:
            if report["id"] == self.report_id:
                report["status"] = "strike_added"
                break
        await self.cog.save_reports()
        
        # Disable buttons
        for item in self.children:
            item.disabled = True
        await interaction.message.edit(view=self)
        
        # Handle strike actions
        await self.handle_strike_actions(strike_number)
        
        await interaction.followup.send(f"[OK] Strike #{strike_number} added to {self.reported_user.mention}", ephemeral=True)
    
    async def handle_strike_actions(self, strike_number):
        reports_channel = await self.cog.get_or_create_channel(self.guild, REPORTS_CHANNEL_NAME)
        
        if strike_number == 1:
            # Strike 1: Warning
            embed = discord.Embed(
                title="[WARN]️ Official Warning",
                description=f"{self.reported_user.mention} has received their **1st strike**",
                color=0xffa500
            )
            embed.add_field(name="Reason", value=f"Rule #{self.rule_number}: {self.rule_text}", inline=False)
            embed.add_field(name="Details", value=self.details, inline=False)
            embed.set_footer(text="Future violations may result in harsher penalties")
            
            if reports_channel:
                await reports_channel.send(embed=embed)
            
            try:
                await self.reported_user.send(embed=embed)
            except discord.Forbidden:
                pass
        
        elif strike_number == 2:
            # Strike 2: Timeout for 1 hour (Replacing old role logic)
            embed = discord.Embed(
                title="🚫 Strike 2 - 1 Hour Timeout",
                description=f"{self.reported_user.mention} has received their **2nd strike**\n\n**User timed out for 1 hour**",
                color=0xff6600
            )
            embed.add_field(name="Reason", value=f"Rule #{self.rule_number}: {self.rule_text}", inline=False)
            
            if reports_channel:
                await reports_channel.send(embed=embed)
            
            # Apply Timeout
            member = self.guild.get_member(self.reported_user.id)
            if member:
                try:
                    duration = timedelta(hours=1)
                    await member.timeout(duration, reason=f"Strike 2 - Report #{self.report_id}")
                except discord.Forbidden:
                    if reports_channel:
                        await reports_channel.send(f"[WARN]️ I could not timeout {member.mention}. Check my permissions and role hierarchy.")
            
            try:
                await self.reported_user.send(embed=embed)
            except discord.Forbidden:
                pass
        
        elif strike_number >= 3:
            # Strike 3: Notify owner for ban decision
            owner_ping = f"<@{OWNER_ID}>"
            
            embed = discord.Embed(
                title="🚨 STRIKE 3 - ACTION REQUIRED",
                description=f"{self.reported_user.mention} has received their **3rd strike!**",
                color=0xff0000
            )
            embed.add_field(name="Latest Violation", value=f"Rule #{self.rule_number}: {self.rule_text}", inline=False)
            embed.add_field(name="Total Strikes", value=f"`{strike_number}`", inline=False)
            embed.set_footer(text="Click below to take action")
            
            view = Strike3ActionView(self.cog, self.reported_user, self.guild)
            
            if reports_channel:
                await reports_channel.send(content=f"🔔 {owner_ping}", embed=embed, view=view)
            
            try:
                user_embed = discord.Embed(
                    title="🚨 Final Strike",
                    description="You have received your **3rd strike**.\n\nThe owner will decide on further action.",
                    color=0xff0000
                )
                await self.reported_user.send(embed=user_embed)
            except discord.Forbidden:
                pass
    
    @discord.ui.button(label="Invalid - Dismiss", emoji="❌", style=discord.ButtonStyle.secondary)
    async def dismiss(self, interaction: discord.Interaction, button: discord.ui.Button):
        for report in self.cog.reports_data["reports"]:
            if report["id"] == self.report_id:
                report["status"] = "dismissed"
                break
        await self.cog.save_reports()
        
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(view=self)
        
        await interaction.followup.send(f"[FAIL] Report #{self.report_id} dismissed as invalid", ephemeral=True)
    
    @discord.ui.button(label="Delete Report", emoji="🗑️", style=discord.ButtonStyle.danger)
    async def delete_report(self, interaction: discord.Interaction, button: discord.ui.Button):
        for report in self.cog.reports_data["reports"]:
            if report["id"] == self.report_id:
                report["status"] = "deleted"
                break
        await self.cog.save_reports()
        
        await interaction.response.send_message(f"🗑️ Report #{self.report_id} deleted", ephemeral=True)
        await interaction.message.delete()


class Strike3ActionView(discord.ui.View):
    def __init__(self, cog, user, guild):
        super().__init__(timeout=None)
        self.cog = cog
        self.user = user
        self.guild = guild
    
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != OWNER_ID:
            await interaction.response.send_message("[FAIL] Only the owner can take this action!", ephemeral=True)
            return False
        return True
    
    @discord.ui.button(label="Ban User", emoji="🔨", style=discord.ButtonStyle.danger)
    async def ban_user(self, interaction: discord.Interaction, button: discord.ui.Button):
        member = self.guild.get_member(self.user.id)
        
        if member:
            try:
                await member.ban(reason="Strike 3 - Rule violations")
                
                for item in self.children:
                    item.disabled = True
                await interaction.response.edit_message(view=self)
                
                await interaction.followup.send(f"🔨 {self.user.mention} has been banned", ephemeral=True)
            except discord.Forbidden:
                await interaction.response.send_message("[FAIL] I don't have permission to ban this user!", ephemeral=True)
        else:
            await interaction.response.send_message("[FAIL] User not found in server", ephemeral=True)
    
    @discord.ui.button(label="Wait - Don't Ban Yet", emoji="⏸️", style=discord.ButtonStyle.secondary)
    async def wait(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("⏸️ No action taken. User remains in server with 3 strikes.", ephemeral=True)


class AppealSelectView(discord.ui.View):
    def __init__(self, cog, user, strikes, guild):
        super().__init__(timeout=120)
        self.cog = cog
        self.user = user
        self.strikes = strikes
        self.guild = guild
        
        options = []
        for strike in strikes[:25]:
            timestamp = datetime.fromisoformat(strike["timestamp"])
            options.append(
                discord.SelectOption(
                    label=f"Strike #{strike['strike_number']} - {timestamp.strftime('%m/%d/%Y')}",
                    value=str(strike['strike_number']),
                    description=f"Rule #{strike['rule_number']} - Report #{strike['report_id']}",
                    emoji="📝"
                )
            )
        
        select = discord.ui.Select(
            placeholder="Select which strike to appeal...",
            options=options
        )
        select.callback = self.select_callback
        self.add_item(select)
    
    async def select_callback(self, interaction: discord.Interaction):
        select = [item for item in self.children if isinstance(item, discord.ui.Select)][0]
        strike_number = int(select.values[0])
        strike = next(s for s in self.strikes if s['strike_number'] == strike_number)
        
        modal = AppealModal(self.cog, self.user, strike, self.guild)
        await interaction.response.send_modal(modal)
        self.stop()


class AppealModal(discord.ui.Modal, title="Appeal Strike"):
    reason = discord.ui.TextInput(
        label="Why should this strike be removed?",
        style=discord.TextStyle.paragraph,
        placeholder="Explain why you believe this strike should be appealed...",
        required=True,
        max_length=1000
    )
    
    def __init__(self, cog, user, strike, guild):
        super().__init__()
        self.cog = cog
        self.user = user
        self.strike = strike
        self.guild = guild
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        appeals_channel = await self.cog.get_or_create_channel(self.guild, APPEALS_CHANNEL_NAME)
        if not appeals_channel:
            await interaction.followup.send(f"[FAIL] Could not access or create #{APPEALS_CHANNEL_NAME}.", ephemeral=True)
            return
        
        embed = discord.Embed(
            title=f"📝 Strike Appeal - Strike #{self.strike['strike_number']}",
            description=f"{self.user.mention} is appealing a strike",
            color=0x5865F2,
            timestamp=datetime.now()
        )
        embed.add_field(name="Original Report", value=f"Report #{self.strike['report_id']}", inline=True)
        embed.add_field(name="Rule Violated", value=f"Rule #{self.strike['rule_number']}", inline=True)
        embed.add_field(name="Strike Date", value=datetime.fromisoformat(self.strike['timestamp']).strftime('%m/%d/%Y'), inline=True)
        embed.add_field(name="Original Reason", value=self.strike['reason'], inline=False)
        embed.add_field(name="Appeal Reason", value=self.reason.value, inline=False)
        embed.set_thumbnail(url=self.user.display_avatar.url)
        
        view = AppealApprovalView(self.cog, self.user, self.strike, self.guild)
        
        owner_ping = f"<@{OWNER_ID}>"
        
        await appeals_channel.send(content=f"🔔 {owner_ping} - New appeal submitted!", embed=embed, view=view)
        
        await interaction.followup.send("[OK] Your appeal has been submitted! The owner will review it shortly.", ephemeral=True)


class AppealApprovalView(discord.ui.View):
    def __init__(self, cog, user, strike, guild):
        super().__init__(timeout=None)
        self.cog = cog
        self.user = user
        self.strike = strike
        self.guild = guild
    
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != OWNER_ID:
            await interaction.response.send_message("[FAIL] Only the owner can approve/deny appeals!", ephemeral=True)
            return False
        return True
    
    @discord.ui.button(label="Approve - Remove Strike", emoji="✅", style=discord.ButtonStyle.success)
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id_str = str(self.user.id)
        
        # Remove strike safely using lock logic via getter/setter if extended, 
        # but here we just modify dict then save.
        if user_id_str in self.cog.strikes_data["strikes"]:
            self.cog.strikes_data["strikes"][user_id_str] = [
                s for s in self.cog.strikes_data["strikes"][user_id_str]
                if s['strike_number'] != self.strike['strike_number']
            ]
            await self.cog.save_strikes()
        
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(view=self)
        
        try:
            embed = discord.Embed(
                title="[OK] Appeal Approved",
                description=f"Your appeal for Strike #{self.strike['strike_number']} has been **approved**!",
                color=0x00ff00
            )
            embed.add_field(name="Original Reason", value=self.strike['reason'], inline=False)
            await self.user.send(embed=embed)
        except discord.Forbidden:
            pass
        
        await interaction.followup.send(f"[OK] Strike #{self.strike['strike_number']} removed from {self.user.mention}", ephemeral=True)
    
    @discord.ui.button(label="Deny Appeal", emoji="❌", style=discord.ButtonStyle.danger)
    async def deny(self, interaction: discord.Interaction, button: discord.ui.Button):
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(view=self)
        
        try:
            embed = discord.Embed(
                title="[FAIL] Appeal Denied",
                description=f"Your appeal for Strike #{self.strike['strike_number']} has been **denied**.",
                color=0xff0000
            )
            embed.set_footer(text="The strike remains on your record.")
            await self.user.send(embed=embed)
        except discord.Forbidden:
            pass
        
        await interaction.followup.send(f"[FAIL] Appeal denied.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(ReportSystem(bot))