from encodings import aliases
from dotenv import load_dotenv
import os
import uicord.uil as uil
from uicord.state import state
import discord

from src.bot import *

load_dotenv()

bot = Bot()
state.bot=bot

WHITELISTS = list(map(int, (
		os.getenv("WHITELISTS") or ""
	)
.split(',')))

bot.WHITELISTS = WHITELISTS

# __________________________________________________________________________

uil.load_uis("src/views")

@bot.bridge_command(
	name='startgw',
	description="Host a new giveaway"
)
async def startgw(ctx: bridge.BridgeContext, duration: bridge.BridgeOption(  # pyright: ignore[reportInvalidTypeForm, reportUnknownParameterType]
	str,
	description="Duration of giveaway (eg. 1d)",
	required=True
), prize: bridge.BridgeOption(  # pyright: ignore[reportInvalidTypeForm, reportUnknownParameterType]
	str,
	description="Prize the winner can win",
	required=True
)):
	if not bot.check_guild(ctx): return print('not a whitelisted id', ctx.guild.id, bot.WHITELISTS)
	guild_info = bot.get_guild_info(ctx.guild.id)

	allowed_hosts = guild_info['settings'].get("gh_host_roles", [])

	if not any(role.id in allowed_hosts for role in ctx.author.roles):
		return await ctx.respond("You cannot host giveaways with your current roles", ephemeral=True)

	_duration = bot.parse_time(duration)

	if _duration:
		await ctx.respond(
			view=state.uis['giveaway_config'].config_gw(_duration, prize),
			ephemeral=True
		)
	else:
		await ctx.respond(
			"Invalid format, expected format: `(number)(s/m/h/d)`!",
			ephemeral=True
		)

@bot.bridge_command(
	name='reroll',
	description="Reroll a certain giveaway"
)
async def reroll(ctx, giveaway_id: bridge.BridgeOption(
	int,
	description="Giveaway ID",
	required=True
)):
	if not bot.check_guild(ctx): return
	await bot.gw_reroll(ctx, giveaway_id)

@bot.bridge_command(
	name="messages",
	aliases=['m', 'msg'],
	description="Message statistics for a user."
)
async def get_stats(ctx):
	if not bot.check_guild(ctx): return
	await ctx.respond(
		view=uicord.state.uis['misc'].stats(
			ctx.author
		)
	)

@bot.bridge_command(
	name="setup",
	aliases=["config", "configure"],
	description="Configure settings for a server"
)
async def setup(ctx):
	if not bot.check_guild(ctx): return
	if ctx.author != ctx.guild.owner:
		return await ctx.respond("You cant use this command", ephemeral=True)
	await ctx.respond(
		view=uicord.state.uis['misc'].config(
			ctx
		)
	)

# __________________________________________________________________________

bot.run(os.getenv("TOKEN"))