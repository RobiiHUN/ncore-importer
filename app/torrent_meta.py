import hashlib


def inspect_torrent(data):
    if not data or len(data) > 16 * 1024 * 1024:
        raise ValueError("Érvénytelen torrentfájl")

    info_span = None

    def parse(pos, depth=0):
        nonlocal info_span

        if depth > 64 or pos >= len(data):
            raise ValueError("Érvénytelen bencode")

        token = data[pos:pos + 1]

        if token == b"i":
            end = data.index(b"e", pos)
            return int(data[pos + 1:end]), end + 1

        if token in (b"l", b"d"):
            result = [] if token == b"l" else {}
            pos += 1

            while data[pos:pos + 1] != b"e":
                first, pos = parse(pos, depth + 1)

                if token == b"l":
                    result.append(first)
                else:
                    if not isinstance(first, bytes):
                        raise ValueError("Érvénytelen kulcs")

                    if first in result:
                        raise ValueError("Duplikált kulcs")

                    start = pos
                    value, pos = parse(pos, depth + 1)

                    if depth == 0 and first == b"info":
                        info_span = (start, pos)

                    result[first] = value

            return result, pos + 1

        colon = data.index(b":", pos)
        length = int(data[pos:colon])

        start = colon + 1
        end = start + length

        if length < 0 or end > len(data):
            raise ValueError("Érvénytelen hossz")

        return data[start:end], end

    root, end = parse(0)

    if end != len(data) or info_span is None:
        raise ValueError("Hiányzó torrent metaadat")

    info = root[b"info"]

    if b"meta version" in info:
        raise ValueError("Csak BitTorrent v1 támogatott")

    if b"files" in info:
        sizes = [f[b"length"] for f in info[b"files"]]
    else:
        sizes = [info[b"length"]]

    if any(type(s) is not int or s < 0 for s in sizes):
        raise ValueError("Érvénytelen fájlméret")

    start, end = info_span

    return {
        "info_hash": hashlib.sha1(data[start:end]).hexdigest(),
        "sha256": hashlib.sha256(data).hexdigest(),
        "size_bytes": sum(sizes)
    }
