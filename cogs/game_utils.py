"""
Shared utilities for Discord games
Contains common functions and classes used across multiple games.
"""

from __future__ import annotations

from typing import List, Optional, Iterable, Callable, Awaitable

import discord


# ---------- Embed Helpers ----------

def create_game_embed(
    title: str,
    description: str,
    color: discord.Color = discord.Color.blurple()
) -> discord.Embed:
    """
    Create a standardized game embed.

    Args:
        title: Embed title.
        description: Embed description.
        color: Embed color.

    Returns:
        discord.Embed object.
    """
    embed = discord.Embed(
        title=title,
        description=description,
        color=color
    )
    return embed


def create_error_embed(
    message: str,
    title: str = "Error"
) -> discord.Embed:
    """
    Create a standardized error embed.

    Args:
        message: Error message to display.
        title: Optional title, defaults to 'Error'.

    Returns:
        discord.Embed object.
    """
    return discord.Embed(
        title=title,
        description=message,
        color=discord.Color.red()
    )


def create_info_embed(
    message: str,
    title: str = "Info"
) -> discord.Embed:
    """
    Create a standardized informational embed.

    Args:
        message: Info message to display.
        title: Optional title, defaults to 'Info'.

    Returns:
        discord.Embed object.
    """
    return discord.Embed(
        title=title,
        description=message,
        color=discord.Color.blue()
    )


# ---------- Player Validation ----------

def validate_players(
    players: List[discord.abc.User],
    min_players: int = 2,
    max_players: int = 4
) -> Optional[str]:
    """
    Validate player list for a game.

    Args:
        players: List of Discord Users or Members.
        min_players: Minimum number of players.
        max_players: Maximum number of players.

    Returns:
        Error message if validation fails, None if valid.
    """
    # Check for bots
    if any(getattr(p, "bot", False) for p in players):
        return "Bots cannot play games!"

    # Check for duplicates
    ids = [p.id for p in players]
    if len(set(ids)) != len(ids):
        return "Each player must be unique!"

    # Check player count
    if len(players) < min_players:
        return f"Need at least {min_players} players!"

    if len(players) > max_players:
        return f"Maximum {max_players} players allowed!"

    return None


def validate_player_range_for_monopoly(
    players: List[discord.abc.User]
) -> Optional[str]:
    """
    Convenience validator for Monopoly-style games (2-6 players).

    Args:
        players: List of Discord Users or Members.

    Returns:
        Error message if validation fails, None if valid.
    """
    # Monopoly: 2–6 players.
    return validate_players(players, min_players=2, max_players=6)


# ---------- Ephemeral / Hand Helpers ----------

async def send_ephemeral_hand(
    interaction: discord.Interaction,
    hand: List[str],
    title: str = "Your Hand"
) -> None:
    """
    Send a player's hand as an ephemeral message.

    Args:
        interaction: Discord interaction.
        hand: List of cards/items in hand.
        title: Title for the embed.
    """
    if not hand:
        hand_text = "No cards"
    else:
        hand_text = "\n".join(
            f"{idx + 1}. {card}" for idx, card in enumerate(hand)
        )

    embed = discord.Embed(
        title=title,
        description=hand_text,
        color=discord.Color.blue()
    )
    # Use followup if response was already used elsewhere.
    if interaction.response.is_done():
        await interaction.followup.send(embed=embed, ephemeral=True)
    else:
        await interaction.response.send_message(embed=embed, ephemeral=True)


# ---------- Generic Confirmation Helper ----------

class ConfirmationView(discord.ui.View):
    """
    Simple Yes/No confirmation view.

    Usage:
        view = ConfirmationView()
        await interaction.response.send_message("Are you sure?", view=view, ephemeral=True)
        await view.wait()
        if view.value is True:
            ...
    """

    def __init__(self, timeout: float = 30.0):
        super().__init__(timeout=timeout)
        self.value: Optional[bool] = None

    @discord.ui.button(label="Yes", style=discord.ButtonStyle.success)
    async def yes_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        self.value = True
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                child.disabled = True
        await interaction.response.edit_message(view=self)
        self.stop()

    @discord.ui.button(label="No", style=discord.ButtonStyle.danger)
    async def no_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        self.value = False
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                child.disabled = True
        await interaction.response.edit_message(view=self)
        self.stop()


async def ask_confirmation(
    interaction: discord.Interaction,
    prompt: str,
    *,
    ephemeral: bool = True,
    timeout: float = 30.0
) -> Optional[bool]:
    """
    Ask the user for a yes/no confirmation with buttons.

    Args:
        interaction: Discord interaction to respond to.
        prompt: Prompt text to show.
        ephemeral: Send the message ephemerally.
        timeout: How long to wait for a response.

    Returns:
        True if confirmed, False if declined, None if timed out.
    """
    view = ConfirmationView(timeout=timeout)
    embed = create_info_embed(prompt, title="Confirm Action")

    if interaction.response.is_done():
        msg = await interaction.followup.send(embed=embed, view=view, ephemeral=ephemeral)
    else:
        msg = await interaction.response.send_message(embed=embed, view=view, ephemeral=ephemeral)

    await view.wait()
    # Optionally edit message to disable buttons if timeout occurred.
    if view.value is None:
        for child in view.children:
            if isinstance(child, discord.ui.Button):
                child.disabled = True
        try:
            await msg.edit(view=view)
        except discord.HTTPException:
            pass
    return view.value


# ---------- Custom Exceptions ----------

class GameTimeoutError(Exception):
    """Exception raised when a game times out."""
    pass


class InvalidMoveError(Exception):
    """Exception raised when a player makes an invalid move."""
    pass
