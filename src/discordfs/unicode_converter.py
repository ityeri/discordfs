import math
from typing import Sequence


def to_utf8_encodable(point: int) -> int | None:
    if point not in range(0, 0x10000):
        return None

    if point < 0xD800:
        return point
    else:
        return point + 0x800


def get_or[T](sequence: Sequence[T], index: int, default: T) -> T:
    try:
        return sequence[index]
    except IndexError:
        return default


def encode(input_bytes: bytes) -> str:
    return ''.join([
        chr(to_utf8_encodable(input_bytes[i * 2] << 8 | get_or(input_bytes, i * 2 + 1, 0)))
        for i in range(0, math.ceil(len(input_bytes) / 2))
    ])


def from_utf8_encodable(point: int) -> int | None:
    if point not in range(0, 0x11_0000):
        return None
    elif point in range(0xD800, 0xE000):
        return None

    if point < 0xD800:
        return point
    else:
        return point - 0x800


def decode(input_text: str) -> bytes:
    packed_bytes = [from_utf8_encodable(ord(char)) for char in input_text]  # 0000 ~ FFFF
    output_bytes = bytes([
        number
        for point in packed_bytes
        for number in [point >> 8, point & 0xFF]
    ])
    return output_bytes
