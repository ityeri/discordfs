"""
1 char = FF FF, 2 byte, 16 bit
"""

import base64
import math
from dataclasses import dataclass

from discord_self import Client


@dataclass
class VolumeMeta:
    name: str
    total_size: int
    block_size: int
    channel_id: int
    block_end: str


@dataclass
class VolumeHeader:
    meta: VolumeMeta
    header_message_id: int
    message_ids: list[int]

    def to_text(self) -> str:
        return (
                self.meta.name + '\n'
                + str(self.meta.total_size) + '\n'
                + str(self.meta.block_size) + '\n'
                + str(self.meta.channel_id) + '\n'
                + str(self.meta.block_end) + '\n'
                + str(self.header_message_id) + '\n'
                + '\n'.join([f'{i}: {id}' for i, id in enumerate(self.message_ids)])
        )

    @staticmethod
    def from_text(text: str) -> VolumeHeader:
        lines = text.split('\n')

        return VolumeHeader(
            meta=VolumeMeta(
                name=lines[0],
                total_size=int(lines[1]),
                block_size=int(lines[2]),
                channel_id=int(lines[3]),
                block_end=lines[4]
            ),
            header_message_id=int(lines[5]),
            message_ids=[int(line.split(':')[-1]) for line in lines[6:]]
        )


async def init_volume(client: Client, meta: VolumeMeta) -> VolumeHeader | None:
    if meta.total_size % meta.block_size != 0:
        return None

    channel = client.get_channel(meta.channel_id)
    header_message = await channel.send('Now creating volume...')
    message_ids = list()

    for i in range(meta.total_size // meta.block_size):
        message = await channel.send(content=build_empty_block(i, meta.block_size))
        message_ids.append(message.id)

    volume_header = VolumeHeader(
        meta=meta,
        header_message_id=header_message.id,
        message_ids=message_ids
    )
    await header_message.edit(content=volume_header.to_text())

    return volume_header


def build_empty_block(block_sequence: int, size_bytes: int) -> str | None:
    if 0xFFFF_FFFF < block_sequence: return None

    return base64.standard_b64encode(
        bytes([block_sequence >> 24, block_sequence >> 16 & 0xFF, block_sequence >> 8 & 0xFF, block_sequence & 0xFF])
    ).decode(encoding='utf-8') + chr(0) * math.ceil(size_bytes / 2)
