from __future__ import annotations

import typing

import httpcore
import pytest

import httpx

if typing.TYPE_CHECKING:  # pragma: no cover
    from conftest import TestServer


def test_httpcore_all_exceptions_mapped() -> None:
    """
    All exception classes exposed by HTTPCore are properly mapped to an HTTPX-specific
    exception class.
    """
    expected_mapped_httpcore_exceptions = {
        value.__name__
        for _, value in vars(httpcore).items()
        if isinstance(value, type)
        and issubclass(value, Exception)
        and value is not httpcore.ConnectionNotAvailable
    }

    httpx_exceptions = {
        value.__name__
        for _, value in vars(httpx).items()
        if isinstance(value, type) and issubclass(value, Exception)
    }

    unmapped_exceptions = expected_mapped_httpcore_exceptions - httpx_exceptions

    if unmapped_exceptions:  # pragma: no cover
        pytest.fail(f"Unmapped httpcore exceptions: {unmapped_exceptions}")


def test_httpcore_exception_mapping(server: TestServer) -> None:
    """
    HTTPCore exception mapping works as expected.
    """
    impossible_port = 123456
    with pytest.raises(httpx.ConnectError):
        httpx.get(server.url.copy_with(port=impossible_port))

    with pytest.raises(httpx.ReadTimeout):
        httpx.get(
            server.url.copy_with(path="/slow_response"),
            timeout=httpx.Timeout(5, read=0.01),
        )


def test_request_attribute() -> None:
    # Exception without request attribute
    exc = httpx.ReadTimeout("Read operation timed out")
    with pytest.raises(RuntimeError):
        exc.request  # noqa: B018

    # Exception with request attribute
    request = httpx.Request("GET", "https://www.example.com")
    exc = httpx.ReadTimeout("Read operation timed out", request=request)
    assert exc.request == request


def test_httpcore_exception_mapping_keeps_most_specific() -> None:
    """
    An exception matching several mapped classes maps to the most specific one,
    whatever the order the classes are tried in.
    """
    from httpx._transports.default import map_httpcore_exceptions

    class ReadTimeoutAndNetworkError(httpcore.ReadTimeout, httpcore.NetworkError):
        pass

    with pytest.raises(httpx.ReadTimeout):
        with map_httpcore_exceptions():
            raise ReadTimeoutAndNetworkError("timed out")


def test_response_streams_close_without_underlying_close() -> None:
    """
    Closing a response stream whose httpcore stream has no close method is a no-op.
    """
    from httpx._transports.default import ResponseStream

    stream = ResponseStream([b"Hello"])
    assert list(stream) == [b"Hello"]
    stream.close()


@pytest.mark.anyio
async def test_async_response_streams_close_without_underlying_close() -> None:
    from httpx._transports.default import AsyncResponseStream

    class Body:
        # Iterable, but without the `aclose` an async generator would have.
        async def __aiter__(self) -> typing.AsyncIterator[bytes]:
            yield b"Hello"

    stream = AsyncResponseStream(Body())
    assert [part async for part in stream] == [b"Hello"]
    await stream.aclose()
