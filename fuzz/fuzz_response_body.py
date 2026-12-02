"""Fuzz response body decoding.

- Any body with any Content-Encoding either decodes or raises httpx.DecodingError.
- Text split into arbitrary chunks gives the same lines from iter_lines() as
  str.splitlines() gives for the whole text.
"""

import sys
import typing

import atheris

with atheris.instrument_imports():
    import httpx

ENCODINGS = ["identity", "gzip", "deflate", "br", "zstd", "gzip, deflate", "br, gzip"]


def chunked(fdp: atheris.FuzzedDataProvider, data: bytes) -> list[bytes]:
    chunks = []
    while data:
        size = fdp.ConsumeIntInRange(1, len(data))
        chunks.append(data[:size])
        data = data[size:]
    return chunks


def check_content_decoding(fdp: atheris.FuzzedDataProvider) -> None:
    encoding = fdp.PickValueInList(ENCODINGS)
    body = fdp.ConsumeBytes(fdp.ConsumeIntInRange(0, 4096))
    response = httpx.Response(
        200,
        headers={"Content-Encoding": encoding},
        stream=httpx.ByteStream(body),
    )
    try:
        response.read()
    except httpx.DecodingError:
        return


def check_iter_lines(fdp: atheris.FuzzedDataProvider) -> None:
    text = fdp.ConsumeUnicodeNoSurrogates(fdp.ConsumeIntInRange(0, 1024))
    chunks = chunked(fdp, text.encode("utf-8"))

    def stream() -> typing.Iterator[bytes]:
        yield from chunks

    response = httpx.Response(
        200,
        headers={"Content-Type": "text/plain; charset=utf-8"},
        content=stream(),
    )
    lines = list(response.iter_lines())
    assert lines == text.splitlines(), (text, chunks, lines)


def test_one_input(data: bytes) -> None:
    fdp = atheris.FuzzedDataProvider(data)
    if fdp.ConsumeBool():
        check_content_decoding(fdp)
    else:
        check_iter_lines(fdp)


def main() -> None:
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
