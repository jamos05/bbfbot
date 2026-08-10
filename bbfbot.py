"""
Discord bot for the Brother's Breaking Free server. Manages access for users
to different channels.

The mode determines the method of promotion:
    "bot": Whenever any message is posted.
    "Brother": When a Brother role or higher reacts to a message.
    "Integrated Man": When a Integrated Man role or higher reacts to a message.
"""

import argparse
import asyncio
import discord
import datetime
import logging
import os
import sys

import server_keys  # THIS FILE SHOULD NEVER BE ADDED TO THE REPOSITORY

#https://discordpy.readthedocs.io/en/stable/faq.html#how-can-i-add-a-reaction-to-a-message
EYES_EMOJI = '\U0001f440'

CATEGORIES = ("NMMNG", "The Hero's Journey")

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

logger = logging.getLogger('bbfbot')
discord.utils.setup_logging()
logger.setLevel(logging.INFO)

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)


def get_next_channels(channel):
    if channel.category is None or channel.category.name not in CATEGORIES:
        return []

    # Get all channels in this category
    channels = channel.category.channels
    if channel not in channels:
        logger.warning('Channel "%s" not found.', channel)
        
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
    logger.info('Logged in as "%s".', client.user)


@client.event
async def on_raw_reaction_add(payload: discord.RawReactionActionEvent):
    logger.debug('Handling on_raw_reaction_add: %s', payload)

    # Make sure we are in the right react mode
    if REACT_MODE == 'bot':
        return

    # Ignore reactions from bots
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

    await promote_user(message)


@client.event
async def on_message(message):
    logger.debug('Handling on_message: %s', message)

    if REACT_MODE != 'bot':
        return

    # Skip if the bot itself posted a message
    if message.author == client.user:
        return

    await promote_user(message)


async def promote_user(message):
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
                logger.info('Giving "%s" the role "%s".', member, role.name)
                await member.add_roles(role)

    # Get the next channels
    channels = get_next_channels(message.channel)

    changed = False
    for channel in channels:
        # Skip if already in channel
        if channel.permissions_for(member).read_messages:
            continue

        # Get user's permissions and add access
        perms = channel.overwrites_for(member)
        perms.read_messages = True

        # Set permissions on the channel
        logger.info('Giving "%s" access to "%s".', member, channel.name)

        await channel.set_permissions(member, overwrite=perms)
        changed = True

    if changed:
        await message.add_reaction(EYES_EMOJI)
        logger.info('Finished giving "%s" access to new channels.', member)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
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
    main()
