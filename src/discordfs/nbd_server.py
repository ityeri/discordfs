import asyncio
from abc import ABC, abstractmethod
from asyncio import StreamReader, StreamWriter
from dataclasses import dataclass, field
from enum import Enum
from typing import Self, override


def to_bytes(n: int, length_bytes: int) -> bytes:
    array = list()
    for i in range(length_bytes):
        array.insert(0, n & 0xFF)
        n = n >> 8

    return bytes(array)


NBDMAGIC = b'NBDMAGIC'  # b'NBDMAGIC'
IHAVEOPT = b'IHAVEOPT'  # b'IHAVEOPT'
REQUEST_MATIC = to_bytes(0x25609513, 4)


class NbdServer:
    def __init__(self):
        ...

    async def _on_client_connected(self, reader: StreamReader, writer: StreamWriter):
        connection = NbdClientConnection(reader, writer)
        await connection.run()

    async def run(self):
        server = await asyncio.start_server(self._on_client_connected, host='127.0.0.1', port=10809)
        async with server:
            await server.serve_forever()


class NbdClientConnection:
    def __init__(self, reader: StreamReader, writer: StreamWriter):
        self.reader: StreamReader = reader
        self.writer: StreamWriter = writer
        self.client_flags: bytes | None = None
        self.closed: bool = False

    async def run(self):
        await self.handshake()

        # I'll just think that handshake phase is already ended
        magic_number = await self.reader.read(4)
        if magic_number != REQUEST_MATIC:
            self.close()
            return

        command_flags = await self.reader.read(2)
        request_type = await self.reader.read(2)
        cookie = await self.reader.read(8)
        offset = int.from_bytes(await self.reader.read(8), signed=False)
        length = int.from_bytes(await self.reader.read(4), signed=False)
        data = await self.reader.read(length)

        pass

    async def handshake(self):
        self.writer.write(NBDMAGIC)
        self.writer.write(IHAVEOPT)
        # Handshake flags
        self.writer.write(to_bytes(0b00000000_00000010, 2))  # TODO this is temporary flag..?
        await self.writer.drain()

        client_flags = await self.reader.read(4)
        zeros_end_of_negotiation = not bool(client_flags[1] >> 1 & 1)

        magic_number = await self.reader.read(8)
        if magic_number != IHAVEOPT:  # TODO it could be proceeds to another way
            self.close()
            return

        option_type_int = (await self.reader.read(4))[-1]
        option_type = OptionType(option_type_int)
        data_length = int.from_bytes(await self.reader.read(4), signed=False)
        raw_data = await self.reader.read(data_length)

        if option_type == OptionType.GO:
            data = GoOption.from_data(raw_data)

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
    def from_data(cls, data: bytes) -> Self: ...


@dataclass
class GoOption(Option):
    type: OptionType = field(default=OptionType.GO, init=False)
    export_name: str | None

    @override
    @classmethod
    def from_data(cls, data: bytes) -> Self:
        length = int.from_bytes(data[:4], signed=False)
        return cls(export_name=data[4:4 + length].decode('utf-8') if 0 < length else None)


class ClientOption:
    ...
