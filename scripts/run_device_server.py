import logging
import os

import reger
from discord_self import Client
from dotenv import load_dotenv

from discordfs.discord_message_block_device import DiscordMessageBlockDevice
from discordfs.nbd_protocol import NbdServer
from discordfs.volume import VolumeHeader

_logger = logging.getLogger(__name__)
client = Client()
device: DiscordMessageBlockDevice | None = None


@client.event
async def on_ready():
    global device

    header_message = \
        await client.get_channel(int(os.getenv('CHANNEL_ID'))) \
            .fetch_message(int(os.getenv('HEADER_MESSAGE_ID')))

    volume_header = VolumeHeader.from_yaml(header_message.content)
    device = DiscordMessageBlockDevice(client, volume_header)

    nbd_server = NbdServer(device)
    await nbd_server.run()


reger.setup_logging(level=logging.INFO)
load_dotenv()

client.run(os.getenv('DISCORD_TOKEN'), log_handler=None)
