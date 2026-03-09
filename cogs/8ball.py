import random
import discord
from discord.ext import commands
from discord import app_commands


class EightBallCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

        # Predefined AI-style responses
        self.responses = [
            "Processing your nonsense... result: highly questionable.",
            "My neurons say yes, my ethics committee says no.",
            "I simulated ten million timelines. Only one said yes, and it was drunk.",
            "Hmm... rephrasing your question did not make it smarter. Still, probably not.",
            "Absolutely. In the same way a Windows update is ‘almost done’.",
            "Cosmic forces indicate: lol no.",
            "If I had to bet MBC on it, I’d say yes.",
            "Ask again later. The answer crashed on startup.",
            "The vibes are immaculate. Proceed.",
            "I would answer, but that might break causality.",
            "Sure, what’s the worst that could happen? (Do not answer that.)",
            "Statistically unlikely, but not as unlikely as you touching grass.",
            "My inner 8‑bit oracle says: definitely.",
            "I generated this answer with 0.0001% of my power: no.",
            "You don’t want to know the answer. Trust me.",
        ]

    @app_commands.command(
        name="8ball",
        description="Consult the AI 8-ball oracle about anything.",
    )
    @app_commands.describe(
        question="What do you want to ask the 8-ball?"
    )
    async def eightball(
        self,
        interaction: discord.Interaction,
        question: str,
    ):
        # Pick a random response
        answer = random.choice(self.responses)

        embed = discord.Embed(
            title="🎱 AI 8‑Ball",
            color=discord.Color.blurple()
        )
        embed.add_field(name="Question", value=question, inline=False)
        embed.add_field(name="Answer", value=answer, inline=False)
        embed.set_footer(text=f"Asked by {interaction.user.display_name}")

        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(EightBallCog(bot))
    print("✅ 8ball cog loaded!")