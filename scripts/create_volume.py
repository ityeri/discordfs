import logging
import os

import reger
from discord_self import Client
from dotenv import load_dotenv

from discordfs.volume import create_volume, VolumeMeta

_logger = logging.getLogger(__name__)
client = Client()


@client.event
async def on_ready():
    volume_meta = VolumeMeta(
        name='Large volume',
        # total_size=1024 * 1024 * 8,
        total_size=1024 * 8,
        block_size=2048,
        channel_id=int(os.getenv('CHANNEL_ID')),
        block_end='EOB'
    )

    _logger.info('Now creating volume...')
    await create_volume(client, volume_meta, progress_callback=on_progress)
    _logger.info('Volume creating done')


async def on_progress(blocks_created: int, total_blocks: int):
    _logger.info(
        f'Created blocks: {blocks_created} ({format(blocks_created / total_blocks * 100, '.2f')}%), '
        f'remine: {total_blocks - blocks_created}, total: {total_blocks}'
    )


reger.setup_logging(level=logging.INFO)
load_dotenv()

client.run(os.getenv('DISCORD_TOKEN'), log_handler=None)
