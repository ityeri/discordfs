import asyncio
import logging
from abc import ABC, abstractmethod
from asyncio import StreamReader, StreamWriter
from dataclasses import dataclass, field
from enum import Enum
from typing import Self, override

from discordfs.block_device import BlockDevice
from discordfs.utils import to_bytes

_logger = logging.getLogger(__name__)

NBDMAGIC = b'NBDMAGIC'  # b'NBDMAGIC'
IHAVEOPT = b'IHAVEOPT'  # b'IHAVEOPT'
OPTION_REPLY_MAGIC = to_bytes(0x3e889045565a9, 8)

REQUEST_MATIC = to_bytes(0x25609513, 4)
REPLY_MAGIC = to_bytes(0x67446698, 4)


class NbdServer:
    def __init__(self, device: BlockDevice):
        self.device: BlockDevice = device

    async def _on_client_connected(self, reader: StreamReader, writer: StreamWriter):
        _logger.info('New client connected')
        connection = NbdClientConnection(reader, writer, self.device)
        await connection.run()

    async def run(self):
        _logger.info('Nbd server is now running')
        server = await asyncio.start_server(self._on_client_connected, host='127.0.0.1', port=10809)
        async with server:
            await server.serve_forever()


class NbdClientConnection:
    def __init__(self, reader: StreamReader, writer: StreamWriter, device: BlockDevice):
        self.reader: StreamReader = reader
        self.writer: StreamWriter = writer
        self.device: BlockDevice = device
        self.client_flags: bytes | None = None
        self.closed: bool = False

    async def run(self):
        await self.handshake()

        while True:
            magic_number = await self.reader.readexactly(4)
            if magic_number != REQUEST_MATIC:
                self.close()
                return
            _logger.info('Request magic received')

            command_flags = await self.reader.readexactly(2)
            request_type = RequestType(int.from_bytes(await self.reader.readexactly(2), signed=False))
            cookie = await self.reader.readexactly(8)
            offset = int.from_bytes(await self.reader.readexactly(8), signed=False)
            length = int.from_bytes(await self.reader.readexactly(4), signed=False)

            _logger.info(f'Command flag: {format(command_flags[0], '08b')} {format(command_flags[1], '08b')}')

            self.writer.write(REPLY_MAGIC)

            if request_type == RequestType.READ:
                _logger.info(f'Read requested for offset: {offset}, length: {length}')
                self.writer.write(to_bytes(0, 4))  # No error
                self.writer.write(cookie)
                # self.writer.write((bytes([0xCE, 0xBA]) * length)[:length])  # Data
                self.writer.write(await self.device.read(offset, length))

            elif request_type == RequestType.WRITE:
                _logger.info(f'Write requested for offset: {offset}, length: {length}')
                data = await self.reader.readexactly(length)
                await self.device.write(data, offset)
                self.writer.write(to_bytes(0, 4))  # No error
                self.writer.write(cookie)
                # No reply data

            elif request_type == RequestType.FLUSH:
                _logger.info('Flush requested')
                self.writer.write(to_bytes(0, 4))  # No error
                self.writer.write(cookie)

            elif request_type == RequestType.WRITE_ZEROES:
                _logger.info(f'Zero fill requested for offset: {offset}, length: {length}')
                await self.device.zero_fill(offset, length)
                self.writer.write(to_bytes(0, 4))  # No error
                self.writer.write(cookie)
            else:
                _logger.error(f'Fuck: {request_type}')

            await self.writer.drain()
            _logger.info('End of request processing')

    async def handshake(self):
        self.writer.write(NBDMAGIC)
        self.writer.write(IHAVEOPT)
        # Handshake flags
        # Fucking fixed style
        self.writer.write(to_bytes(0b00000000_00000011, 2))  # TODO this is temporary flag..?
        await self.writer.drain()

        client_flags = await self.reader.readexactly(4)
        zeros_end_of_negotiation = not bool(client_flags[-1] >> 1 & 1)

        magic_number = await self.reader.readexactly(8)
        if magic_number != IHAVEOPT:  # TODO it could be proceeds to another way
            self.close()
            return

        option_type = OptionType((await self.reader.readexactly(4))[-1])
        payload_length = int.from_bytes(await self.reader.readexactly(4), signed=False)
        raw_payload = await self.reader.readexactly(payload_length)

        if option_type == OptionType.GO:
            data = GoOption.from_bytes(raw_payload)
            if data.export_name is not None:  # TODO For now, Im only support default export
                self.close()
                return

            # NBD_REP_INFO reply
            self.writer.write(OPTION_REPLY_MAGIC)
            self.writer.write(to_bytes(option_type.value, 4))  # Option type echo
            self.writer.write(to_bytes(3, 4))  # Reply type
            self.writer.write(to_bytes(12, 4))  # Length
            # REP_INFO payload
            self.writer.write(to_bytes(0, 2))  # Information type 2 bytes
            # Information payload (length is already implied in above)
            self.writer.write(to_bytes(await self.device.get_size(), 8))  # Interface: .get_size
            self.writer.write(to_bytes(0b0000101000101, 2))  # Interface: various...

            # NBD_REP_ACK reply
            self.writer.write(OPTION_REPLY_MAGIC)
            self.writer.write(to_bytes(option_type.value, 4))  # Option type echo
            self.writer.write(to_bytes(1, 4))  # Reply type
            self.writer.write(to_bytes(0, 4))  # Length (no payload)

        await self.writer.drain()

    def close(self):
        self.writer.close()
        self.closed = True


class OptionType(Enum):  # TODO
    INFO = 6
    GO = 7


@dataclass
class Option(ABC):
    type: OptionType

    @classmethod
    @abstractmethod
    def from_bytes(cls, raw_payload: bytes) -> Self: ...


@dataclass
class GoOption(Option):
    type: OptionType = field(default=OptionType.GO, init=False)
    export_name: str | None

    @override
    @classmethod
    def from_bytes(cls, raw_payload: bytes) -> Self:
        length = int.from_bytes(raw_payload[:4], signed=False)
        return cls(export_name=raw_payload[4:4 + length].decode('utf-8') if 0 < length else None)


class RequestType(Enum):
    READ = 0
    WRITE = 1
    DISC = 2
    FLUSH = 3
    TRIM = 4
    CACHE = 5
    WRITE_ZEROES = 6
    BLOCK_STATUS = 7
    RESIZE = 8

# @dataclass
# class CommandFlags:
#     fua: bool # Force Unit Access
