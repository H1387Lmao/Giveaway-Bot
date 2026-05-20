from uicord import *
import uicord
import discord
from discord.ext import bridge, tasks
import re
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
import time
import random

class Bot(bridge.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True

        super().__init__(
            command_prefix="f.",
            intents=intents
        )

        self.db_path = Path("./database.json") 
        self.db = json.loads(
            self.db_path.read_text() if self.db_path.exists() else '{}'
        )

        self.WHITELISTS = []
    async def on_ready(self):
        print('logged as ', self.user)
        self.end_gws.start()
    def parse_time(self, timestr):
        time_units = {
            "s": 1,
            "m": 60,
            "h": 3600,
            "d": 86400
        }
        match = re.fullmatch(r"(\d+)([smhd])", timestr)
        if not match:
            return None
        amount, unit = match.groups()
        return int(amount)*time_units[unit]
    async def on_interaction(self, i):
        await uicord.ui_interaction(i)
        await self.process_application_commands(i)

    @tasks.loop(seconds=5)
    async def end_gws(self):
        gws = list(self.db.setdefault("active_giveaways", {}).items())
        for gwid, gw in gws:
            duration = gw['deadline']
            if duration <= int(time.time()):
                await self._end_giveaway(gw, gwid)
        return

    @end_gws.before_loop
    async def before_status_loop(self):
        await self.wait_until_ready()

    async def on_raw_reaction_add(self, payload):
        if payload.user_id == self.user.id:
            return

        if str(payload.emoji) == "🎉":
            await self.change_participant(
                payload.user_id,
                payload.message_id,
                action="add"
            )
    
    async def on_raw_reaction_remove(self, payload):
        if payload.user_id == self.user.id:
            return

        if str(payload.emoji) == "🎉":
            await self.change_participant(
                payload.user_id,
                payload.message_id,
                action="remove"
            )

    async def change_participant(self, uid, msgid, action):
        gws = list(self.db.setdefault("active_giveaways", {}).items())

        for gid, gw in gws:
            if gw['msg_id']==msgid:
                break
        else:
            return
        
        stats = self.get_user_info(uid)
        
        if gw["msg_req"]>stats["daily_messages"]:
            return
        p = gw['participants']
        if action=="add":
            p.append(uid) if uid not in p else 0
        else:
            p.remove(uid) if uid in p else 0

        self.flush_db()

    async def _end_giveaway(self, gw, gwid):
        owner = gw['owner']
        prize = gw['prize']
        whitelist = gw['whitelist']
        blacklist = gw['blacklist']
        participants = gw['participants']
        msg_id = gw['msg_id']
        chl_id = gw['chl_id']

        picked = None
        if whitelist:
            picked = random.choice(whitelist)
        elif participants:
            random.shuffle(participants)
            for picked in participants:
                if picked == self.user.id:
                    continue
                if picked in blacklist:
                    continue
                break
            else:
                picked=random.choice(participants)

        else:
            picked=None

        channel = self.get_channel(chl_id)
        message = await channel.fetch_message(msg_id)

        await message.edit(
            view=uicord.state.uis['giveaway'].ended_gw(
                gwid, gw, picked, 
                (
                    f"\nCongrats <@{picked}> for winning `{prize}`" if picked else f"\nNobody won the `{prize}`!"
                ),
                not bool(picked)
            )
        )
        return picked
        
    def flush_db(self):
        with open(self.db_path, "w") as f:
            json.dump(self.db, f)

    def create_giveaway(self,
        owner, duration, 
        prize, whitelist, blacklist,
        participants, msg_id, chl_id, msg_req,
        gid
    ):
        giveaway_id = gid or random.randint(0, 999999999999999)

        active = self.db.setdefault("active_giveaways", {})
        gw = active.setdefault(str(giveaway_id), {})
        gw['owner'] = owner
        gw['deadline'] = duration
        gw['prize'] = prize
        gw['whitelist'] = [m.id if not isinstance(m, int) else m for m in whitelist] if whitelist else []
        gw['blacklist'] = [m.id if not isinstance(m, int) else m for m in blacklist] if blacklist else []
        gw['participants'] = participants
        gw['msg_id'] = msg_id
        gw['chl_id'] = chl_id
        gw['msg_req'] = msg_req

        self.flush_db()

        return giveaway_id

    def get_user_info(self, id):
        user_db = self.db.setdefault(str(id), {})
        res = user_db.setdefault("stats", {
            "messages": 0,
            "daily_messages": 0,
            "weekly_messages": 0,
            "monthly_messages": 0
        })
        self.flush_db()

        return res
    def get_guild_info(self, id):
        guild_db = self.db.setdefault('guild_'+str(id), {})
        guild_db.setdefault("settings", {})

        self.flush_db()

        return guild_db    
    async def on_message(self, message):
        if message.author.bot:
            return                                    
        
        ltu = self.db.setdefault("last_time_updates", [0, 0, 0])
        
        stats = self.get_user_info(message.author.id)
        stats['messages'] += 1
        
        now = datetime.now(timezone.utc)
        today_midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_timestamp = int(today_midnight.timestamp())
        
        if today_timestamp > ltu[0]:
            stats['daily_messages'] = 0
            ltu[0] = today_timestamp
            
        monday_midnight = today_midnight - timedelta(days=today_midnight.weekday())
        weekly_timestamp = int(monday_midnight.timestamp())
        if weekly_timestamp > ltu[1]:
            stats['weekly_messages'] = 0
            ltu[1] = weekly_timestamp
            
        month_midnight = today_midnight.replace(day=1)
        monthly_timestamp = int(month_midnight.timestamp())
        if monthly_timestamp > ltu[2]:
            stats['monthly_messages'] = 0
            ltu[2] = monthly_timestamp
    
        stats['daily_messages'] += 1                          
        stats['weekly_messages'] += 1
        stats['monthly_messages'] += 1
        
        self.flush_db()                               
        await self.process_commands(message) # Use self.bot if inside a Cog

    async def gw_join(self, i, gid):
        active = self.db.setdefault("active_giveaways", {})
        if str(gid) not in active:
            return await i.respond("This giveaway already ended or doesnt exists!", ephemeral=True)

        gw = active[str(gid)]
        owner = gw['owner']
        duration = gw['deadline']
        prize = gw['prize']
        whitelist = gw['whitelist']
        blacklist = gw['blacklist']
        participants = gw['participants']
        msg_id = gw['msg_id']
        chl_id = gw['chl_id']
        msg_req = gw.setdefault("msg_req", 0)

        if i.user.id in participants:
            return await i.respond("You already joined this giveaway!", ephemeral=True)
        if msg_req > self.get_user_info(i.user.id)['daily_messages']:
            return await i.respond(f"You dont have enough daily messages: needs {msg_req}", ephemeral=True)
        participants.append(i.user.id)
        await i.response.edit_message(
            view=uicord.state.uis['giveaway'].main(
                owner, duration, prize, whitelist, blacklist, participants, msg_id, chl_id, gid
            )
        )
    async def gw_reroll(self, i, gwid):
        active = self.db.setdefault("active_giveaways", {})
        if str(gwid) not in active:
            return await i.respond("This giveaway doesnt exist!", ephemeral=True)
        gw = active.setdefault(str(gwid), {})

        owner = gw['owner']

        if i.author.id != owner:
            return await i.respond("You are not the owner of this giveaway event!", ephemeral=True) 
        if int(time.time())<gw['deadline']:
            return await i.respond("The giveaway event hasn't ended yet!", ephemeral=True) 
        winner = await self._end_giveaway(gw, gwid)
        await i.respond(f"Rerolled successfully!\nThe new winner is <@{winner}>")
    async def gw_comp(self, i, gwid, winner):
        active = self.db.setdefault("active_giveaways", {})
        gw = active.setdefault(str(gwid), {})

        owner = gw['owner']

        if i.user.id != owner:
            return await i.respond("You are not the owner of this giveaway event!", ephemeral=True) 
        duration = gw['deadline']
        prize = gw['prize']
        whitelist = gw['whitelist']
        blacklist = gw['blacklist']
        participants = gw['participants']
        msg_id = gw['msg_id']
        chl_id = gw['chl_id']

        channel = self.get_channel(chl_id)
        message = await channel.fetch_message(msg_id)

        await message.edit(
            view=uicord.state.uis['giveaway'].ended_gw(
                gwid, gw, winner, (
                    f"\nCongrats <@{winner}> for winning `{prize}`" if winner else "\nNobody won the `{prize}`!"
                ), True
            )
        )

        await i.respond("Marked as complete!", ephemeral=True)

        del active[gwid]
        self.flush_db()
    def check_guild(self, ctx):
        return ctx.guild and ctx.guild.id in self.WHITELISTS
