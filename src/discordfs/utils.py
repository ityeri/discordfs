def to_bytes(n: int, length_bytes: int) -> bytes:
    array = list()
    for i in range(length_bytes):
        array.insert(0, n & 0xFF)
        n = n >> 8

    return bytes(array)
