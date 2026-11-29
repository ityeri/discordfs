from abc import ABC, abstractmethod


class BlockDevice(ABC):
    @abstractmethod
    async def open(self): ...

    @abstractmethod
    async def close(self): ...

    @abstractmethod
    async def get_size(self): ...

    @abstractmethod
    async def read(self, offset: int, length: int) -> bytes: ...

    @abstractmethod
    async def write(self, buf: bytes, offset: int): ...

    @abstractmethod
    async def zero_fill(self, offset: int, length: int): ...

    @abstractmethod
    async def flush(self): ...
