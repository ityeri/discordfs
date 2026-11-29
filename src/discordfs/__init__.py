import asyncio
import logging
import os

import reger
from discord_self import Client

from .discord_message_block_device import DiscordMessageBlockDevice
from .nbd_server import NbdServer
from .volume import init_volume, VolumeMeta, VolumeHeader

_logger = logging.getLogger(__name__)

client = Client()
device: DiscordMessageBlockDevice | None = None


def main() -> None:
    reger.setup_logging(level=logging.INFO)
    asyncio.run(amain())
    # load_dotenv()
    #
    # client.run(os.getenv('DISCORD_TOKEN'), log_handler=None)


async def amain() -> None:
    nbd_server = NbdServer()
    await nbd_server.run()


@client.event
async def on_ready():
    global device

    header_message = \
        await client.get_channel(int(os.getenv('CHANNEL_ID'))) \
            .fetch_message(int(os.getenv('HEADER_MESSAGE_ID')))

    volume_header = VolumeHeader.from_text(header_message.content)
    device = DiscordMessageBlockDevice(client, volume_header)

    # output = await device.read(111, 6215)
    #
    # with open('seeeeeexxxxxx.png', 'wb') as f:
    #     f.write(output)
    # await device.write(open('./image.png', 'rb').read(), 111)
    # await device.zero_fill(0, 16384)
    await device.write(bytes([0x00, 0x20]) * (16384 // 2), 0)

    output = await device.read(0, 16384)

    pass


__all__ = [
    'main'
]
