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

# __________________________________________________________________________

uil.load_uis("src/views")

@bot.bridge_command(
	name='startgw',
	description="Host a new giveaway"
)
async def startgw(ctx, duration: bridge.BridgeOption(  # pyright: ignore[reportInvalidTypeForm, reportUnknownParameterType]
	str,
	description="Duration of giveaway (eg. 1d)",
	required=True
), prize: bridge.BridgeOption(  # pyright: ignore[reportInvalidTypeForm, reportUnknownParameterType]
	str,
	description="Prize the winner can win",
	required=True
)):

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
	await bot.gw_reroll(ctx, giveaway_id)

@bot.command(
	name="msg",
	aliases=['m', 'messages'],
	description="Message statistics for a user."
)
async def get_stats(ctx):
	await ctx.respond(
		view=uicord.state.uis['misc'].stats(
			ctx.author
		)
	)

# __________________________________________________________________________

bot.run(os.getenv("TOKEN"))