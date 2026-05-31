#https://discordpy.readthedocs.io/en/stable/faq.html#how-can-i-add-a-reaction-to-a-message
#https://discordpy.readthedocs.io/en/stable/api.html#discord.Guild.get_channel
#https://discordpy.readthedocs.io/en/stable/api.html#discord.utils.find

import argparse
import asyncio
import discord
import datetime
import logging
import os
import sys

import server_keys

logger = logging.getLogger('bbfbot')

CATEGORIES = ("NMMNG", "The Hero's Journey")

EYES_EMOJI = '\U0001f440'

REACT_MODE = 'bot'

REACT_MODES = (
    'bot',
    'Brother',
    'Integrated Man',
)

REACT_ROLES = {
    'Brother': ['Brother', 'Integrated Man', 'Moderator'],
    'Integrated Man': ['Integrated Man', 'Moderator'],
}

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

def Print(msg):
    msg = '{} {}'.format(datetime.datetime.now(), msg)
    print(msg)

def GetNextChannels(channel):
    if channel.category is None or channel.category.name not in CATEGORIES:
        return []

    # Get all channels in this category
    channels = channel.category.channels
    if channel not in channels:
        Print('Channel not found: {}'.format(channel))
        
    start = channels.index(channel) + 1

    # Add find the next channels (including optionals)
    result = []
    for curChannel in channels[start:]:
        result.append(curChannel)
        if 'optional' not in curChannel.name:
            break

    return result

@client.event
async def on_ready():
    Print('Logged in as {0.user}'.format(client))

@client.event
async def on_raw_reaction_add(payload: discord.RawReactionActionEvent):
    logger.debug('Handling on_raw_reaction_add:', payload)

    # Make sure we are in the right react mode
    if REACT_MODE == 'bot':
        return

    # Ignore reactions from bots
    # TODO use bot
    if payload.member is None or payload.member.bot:
        return

    # Check whether the reacting user has the target role
    has_role = any(
        role.name in REACT_ROLES[REACT_MODE]
        for role in payload.member.roles
    )

    if not has_role:
        return

    channel = client.get_channel(payload.channel_id)
    if channel is None:
        channel = await client.fetch_channel(payload.channel_id)

    message = await channel.fetch_message(payload.message_id)

    await PromoteUser(message)

@client.event
async def on_message(message):
    logger.debug('Handling on_message:', message)

    if REACT_MODE != 'bot':
        return

    # Skip if the bot itself posted a message
    if message.author == client.user:
        return

    await PromoteUser(message)

async def PromoteUser(message):
    guild = message.guild
    member = guild.get_member(message.author.id)
    if member is None:
        member = await guild.fetch_member(message.author.id)
    assert member

    # If the member is messaging in the 5th BFA then assign him the Brother role
    if message.channel.name == 'bfa-5':
        # Get the brother role
        roles = [x for x in message.guild.roles if x.name == 'Brother']
        if roles:
            role = roles[0]

            if role not in member.roles:
                Print('Giving {} the role {}'.format(member, role.name))
                await member.add_roles(role)

    # Get the next channels
    channels = GetNextChannels(message.channel)

    changed = False
    for channel in channels:
        # Skip if already in channel
        if channel.permissions_for(member).read_messages:
            continue

        # Get user's permissions and add access
        perms = channel.overwrites_for(member)
        perms.read_messages = True

        # Set persmissions on the channel
        msg = "Giving {} access to {}"
        msg = msg.format(member, channel.name)
        Print(msg)
        await channel.set_permissions(member, overwrite=perms)
        changed = True

    if changed:
        await message.add_reaction(EYES_EMOJI)
        msg = "Finished giving {} access to new channels"
        msg = msg.format(member)
        Print(msg)

def Main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-m', '--mode', choices=REACT_MODES, help='How to handle promotions (default: bot).')
    parser.add_argument('-v', '--verbose', action='store_true', help='Output debug statements.')
    args = parser.parse_args()

    k = server_keys.prod
    if os.environ.get('BBFBOT_TEST') == '1':
        k = server_keys.test

    global REACT_MODE
    REACT_MODE = args.mode

    if args.verbose:
        logger.setLevel(logging.DEBUG)
        client.run(k, log_level=logging.DEBUG)
    else:
        client.run(k)

if __name__ == '__main__':
    Main()
