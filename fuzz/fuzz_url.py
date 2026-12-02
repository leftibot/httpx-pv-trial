"""Fuzz URL parsing: any string either parses or raises httpx.InvalidURL, and a
parsed URL survives a round trip through its string form."""

import sys

import atheris

with atheris.instrument_imports():
    import httpx


def test_one_input(data: bytes) -> None:
    fdp = atheris.FuzzedDataProvider(data)
    text = fdp.ConsumeUnicodeNoSurrogates(fdp.remaining_bytes())
    try:
        url = httpx.URL(text)
    except httpx.InvalidURL:
        return
    again = httpx.URL(str(url))
    assert again == url, (text, str(url), str(again))


def main() -> None:
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
