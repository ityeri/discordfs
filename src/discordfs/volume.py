"""
1 char = FF FF, 2 byte, 16 bit
"""
import base64
import math
from dataclasses import dataclass, field
from functools import partial

import yaml
from discord_self import Client
from mashumaro.mixins.yaml import DataClassYAMLMixin

from . import unicode_converter
from .utils import to_bytes

_yaml_encoder = partial(yaml.safe_dump, sort_keys=False, allow_unicode=True)


@dataclass
class VolumeMeta(DataClassYAMLMixin):
    name: str
    total_size: int
    block_size: int
    channel_id: int
    block_suffix: str
    # Number of block ids per manifest chunk. not a bytes
    manifest_chunk_size: int = field(default=500)


@dataclass
class VolumeHeader(DataClassYAMLMixin):
    meta: VolumeMeta
    header_message_id: int
    root_manifest_message_id: int


@dataclass
class VolumeManifest:
    header: VolumeHeader
    manifest_chunk_message_ids: list[int]
    block_message_ids: list[int]


# async def default_callback(blocks_created: int, total_blocks: int): return


async def create_volume(
        client: Client, meta: VolumeMeta
        # progress_callback: Callable[[int, int], Awaitable[None]] = default_callback
) -> VolumeManifest | None:
    if meta.total_size % meta.block_size != 0:
        return None

    channel = client.get_channel(meta.channel_id)
    total_blocks = meta.total_size // meta.block_size

    header_message = await channel.send(f'Now creating `{meta.name}` volume...')
    root_manifest_message = await channel.send(f'This message will be the root manifest of `{meta.name}` volume')

    block_message_ids = list()
    for i in range(total_blocks):
        message = await channel.send(content=build_empty_block(i, meta.block_size))
        block_message_ids.append(message.id)

    manifest_chunk_message_ids = list()
    for i in range(math.ceil(total_blocks / meta.manifest_chunk_size)):
        message_chunk = block_message_ids[
            i * meta.manifest_chunk_size:
            i * meta.manifest_chunk_size + meta.manifest_chunk_size
        ]
        message_text = ''.join([unicode_converter.encode(to_bytes(mid, 8)) for mid in message_chunk])

        manifest_chunk_message_ids.append(
            (await channel.send(message_text)).id
        )

    await root_manifest_message.edit(
        content=''.join([unicode_converter.encode(to_bytes(mid, 8)) for mid in manifest_chunk_message_ids])
    )

    volume_header = VolumeHeader(
        meta=meta,
        header_message_id=header_message.id,
        root_manifest_message_id=root_manifest_message.id
    )
    await header_message.edit(content=volume_header.to_yaml(encoder=_yaml_encoder))

    return VolumeManifest(
        header=volume_header,
        manifest_chunk_message_ids=manifest_chunk_message_ids,
        block_message_ids=block_message_ids
    )


async def fetch_manifest(client: Client, header: VolumeHeader) -> VolumeManifest:
    channel = client.get_channel(header.meta.channel_id)
    root_manifest_text = (await channel.fetch_message(header.root_manifest_message_id)).content
    manifest_chunk_message_ids = [
        int.from_bytes(unicode_converter.decode(root_manifest_text[i:i + 4]), signed=False)
        for i in range(0, len(root_manifest_text), 4)
    ]

    block_message_ids = list()
    for mid in manifest_chunk_message_ids:
        message = await channel.fetch_message(mid)
        block_message_ids.extend([
            int.from_bytes(unicode_converter.decode(message.content[i:i + 4]), signed=False)
            for i in range(0, len(message.content), 4)
        ])

    return VolumeManifest(
        header=header,
        manifest_chunk_message_ids=manifest_chunk_message_ids,
        block_message_ids=block_message_ids
    )


def build_empty_block(block_sequence: int, size_bytes: int) -> str | None:
    if 0xFFFF_FFFF < block_sequence: return None

    return base64.standard_b64encode(
        bytes([block_sequence >> 24, block_sequence >> 16 & 0xFF, block_sequence >> 8 & 0xFF, block_sequence & 0xFF])
    ).decode(encoding='utf-8') + chr(0) * math.ceil(size_bytes / 2)
