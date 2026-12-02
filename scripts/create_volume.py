import logging
import os

import reger
from discord_self import Client
from dotenv import load_dotenv

from discordfs.volume import create_volume, VolumeMeta, VolumeCreatingProgress, VolumeCreatingPhase

KIB = 1024
MIB = KIB * 1024

_logger = logging.getLogger(__name__)
client = Client()
is_creating = False


@client.event
async def on_ready():
    global is_creating

    volume_meta = VolumeMeta(
        name='Large volume',
        total_size=MIB,
        block_size=KIB * 2,
        channel_id=int(os.getenv('CHANNEL_ID')),
        block_suffix='EOB'
    )

    if not is_creating:
        is_creating = True
        _logger.info('Now creating volume...')
        await create_volume(client, volume_meta, on_progress)
        _logger.info('Volume creating done')


async def on_progress(progress: VolumeCreatingProgress):
    if progress.phase == VolumeCreatingPhase.BLOCK:
        if progress.progress == 0:
            _logger.info('Now creating volume blocks... (1/2)')

        _logger.info(
            f'{progress.progress} of {progress.goal} volume blocks have been created '
            f'({format(progress.progress / progress.goal * 100, '.2f')}%)'
        )

        if progress.progress == progress.goal:
            _logger.info('Volume block creating done')

    elif progress.phase == VolumeCreatingPhase.MANIFEST_CHUNK:
        if progress.progress == 0:
            _logger.info('Now creating manifest chunks... (2/2)')

        _logger.info(
            f'{progress.progress} of {progress.goal} manifest chunks have been created '
            f'({format(progress.progress / progress.goal * 100, '.2f')}%)'
        )

        if progress.progress == progress.goal:
            _logger.info('Manifest chunk creating done')


reger.setup_logging(level=logging.INFO)
load_dotenv()

client.run(os.getenv('DISCORD_TOKEN'), log_handler=None)
