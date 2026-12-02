from typing import override

from discord_self import Client
from discord_self import TextChannel

from . import unicode_converter
from .block_device import BlockDevice
from .volume import VolumeManifest, VolumeMeta


class DiscordMessageBlockDevice(BlockDevice):
    def __init__(self, client: Client, volume_header: VolumeManifest):
        self.client: Client = client
        self.manifest: VolumeManifest = volume_header
        self.channel: TextChannel = client.get_channel(volume_header.header.meta.channel_id)

    @property
    def _volume_meta(self) -> VolumeMeta:
        return self.manifest.header.meta

    @property
    def _total_size(self) -> int:
        return self._volume_meta.total_size

    @property
    def _block_size(self) -> int:
        return self._volume_meta.block_size

    @property
    def _block_suffix(self) -> str:
        return self.manifest.header.meta.block_suffix

    @property
    def message_ids(self) -> list[int]:
        return self.manifest.block_message_ids

    async def open(self):
        pass

    async def close(self):
        pass

    @override
    async def get_size(self):
        return self._total_size

    @override
    async def read(self, offset: int, length: int) -> bytes:
        start_block = offset // self._block_size
        end_block = (offset + length - 1) // self._block_size

        output = bytes()

        for block_index in range(start_block, end_block + 1):
            if 9223372036854775808 <= self.message_ids[block_index]:
                breakpoint()
            message = await self.channel.fetch_message(self.message_ids[block_index])
            body_text = message.content[8:-len(self._block_suffix)]

            block_bytes = unicode_converter.decode(body_text)

            start_offset = max(offset - block_index * self._block_size, 0)
            end_offset = min((offset + length) - block_index * self._block_size, self._block_size)

            output += block_bytes[start_offset:end_offset]

        return output

    @override
    async def write(self, buf: bytes, offset: int):
        start_block = offset // self._block_size
        end_block = (offset + len(buf) - 1) // self._block_size

        for block_index in range(start_block, end_block + 1):
            message = await self.channel.fetch_message(self.message_ids[block_index])
            body_text = message.content[8:-len(self._block_suffix)]

            block_bytes = unicode_converter.decode(body_text)
            block_offset = block_index * self._block_size

            start_offset = max(offset, block_offset)
            end_offset = min(offset + len(buf), block_offset + self._block_size)

            replaced_bytes = (
                    block_bytes[0:start_offset - block_offset]
                    + buf[start_offset - offset:end_offset - offset]
                    + block_bytes[end_offset - block_offset:self._block_size]
            )
            output_body = unicode_converter.encode(replaced_bytes)

            if body_text != output_body:
                await message.edit(content=message.content[:8] + output_body + self._block_suffix)

    @override
    async def zero_fill(self, offset: int, length: int):
        start_block = offset // self._block_size
        end_block = (offset + length - 1) // self._block_size

        for block_index in range(start_block, end_block + 1):
            message = await self.channel.fetch_message(self.message_ids[block_index])
            body_text = message.content[8:-len(self._block_suffix)]

            block_bytes = unicode_converter.decode(body_text)
            block_offset = block_index * self._block_size

            start_offset = max(offset, block_offset)
            end_offset = min(offset + length, block_offset + self._block_size)

            replaced_bytes = (
                    block_bytes[0:start_offset - block_offset]
                    + bytes(end_offset - start_offset)
                    + block_bytes[end_offset - block_offset:self._block_size]
            )
            output_body = unicode_converter.encode(replaced_bytes)
            if body_text != output_body:
                await message.edit(content=message.content[:8] + output_body + self._block_suffix)

    @override
    async def flush(self):
        pass
