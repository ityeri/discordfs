"""
1 char = FF FF, 2 byte, 16 bit
"""
import base64
import math
from dataclasses import dataclass
from functools import partial
from typing import Callable, Awaitable

import yaml
from discord_self import Client
from mashumaro.mixins.yaml import DataClassYAMLMixin

_yaml_encoder = partial(yaml.safe_dump, sort_keys=False, allow_unicode=True)


@dataclass
class VolumeMeta(DataClassYAMLMixin):
    name: str
    total_size: int
    block_size: int
    channel_id: int
    block_end: str


@dataclass
class VolumeHeader(DataClassYAMLMixin):
    meta: VolumeMeta
    header_message_id: int
    message_ids: list[int]


async def default_callback(blocks_created: int, total_blocks: int): return


async def create_volume(
        client: Client, meta: VolumeMeta, *,
        progress_callback: Callable[[int, int], Awaitable[None]] = default_callback
) -> VolumeHeader | None:
    if meta.total_size % meta.block_size != 0:
        return None

    channel = client.get_channel(meta.channel_id)
    header_message = await channel.send('Now creating volume...')
    total_blocks = meta.total_size // meta.block_size
    message_ids = list()

    for i in range(total_blocks):
        await progress_callback(i, total_blocks)
        message = await channel.send(content=build_empty_block(i, meta.block_size))
        message_ids.append(message.id)

    await progress_callback(total_blocks, total_blocks)

    volume_header = VolumeHeader(
        meta=meta,
        header_message_id=header_message.id,
        message_ids=message_ids
    )
    await header_message.edit(content=volume_header.to_yaml(encoder=_yaml_encoder))

    return volume_header


def build_empty_block(block_sequence: int, size_bytes: int) -> str | None:
    if 0xFFFF_FFFF < block_sequence: return None

    return base64.standard_b64encode(
        bytes([block_sequence >> 24, block_sequence >> 16 & 0xFF, block_sequence >> 8 & 0xFF, block_sequence & 0xFF])
    ).decode(encoding='utf-8') + chr(0) * math.ceil(size_bytes / 2)
