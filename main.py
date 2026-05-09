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

@bot.slash_command(name='startgw')
async def startgw(ctx, duration: discord.Option(  # pyright: ignore[reportInvalidTypeForm, reportUnknownParameterType]
	str,
	description="Duration of giveaway (eg. 1d)",
	required=True
), prize: discord.Option(  # pyright: ignore[reportInvalidTypeForm, reportUnknownParameterType]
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

@bot.slash_command(name='reroll')
async def reroll(ctx, giveaway_id: discord.Option(
	int,
	description="Giveaway ID",
	required=True
)):
	await bot.gw_reroll(ctx, giveaway_id)

# __________________________________________________________________________

bot.run(os.getenv("TOKEN"))