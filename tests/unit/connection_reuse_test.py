import asyncio
import copy
import http.server
import pickle
import threading
from collections.abc import Callable, Iterator

import pytest

import linkup


class _Server(http.server.ThreadingHTTPServer):
    """Local server counting the TCP connections it accepts."""

    daemon_threads = True
    connection_count = 0

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.server_port}/v1"


class _Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # Keep connections alive between requests
    server: _Server  # pyright: ignore[reportIncompatibleVariableOverride] # narrowed on purpose

    def setup(self) -> None:
        self.server.connection_count += 1
        super().setup()

    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        body = b'{"results": []}'
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 # parent signature
        pass


@pytest.fixture
def server() -> Iterator[_Server]:
    with _Server(("127.0.0.1", 0), _Handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        yield server
        server.shutdown()
        thread.join()


def _search(client: linkup.Client) -> None:
    client.search(query="query", depth="fast", output_type="searchResults")


async def _async_search(client: linkup.Client) -> None:
    await client.async_search(query="query", depth="fast", output_type="searchResults")


def _pickle_round_trip(client: linkup.Client) -> linkup.Client:
    return pickle.loads(pickle.dumps(client))  # noqa: S301 # the data is trusted


def test_requests_reuse_connection(server: _Server) -> None:
    client = linkup.Client(api_key="key", base_url=server.base_url)

    for _ in range(3):
        _search(client)

    assert server.connection_count == 1
    client.close()


def test_client_is_usable_after_close(server: _Server) -> None:
    client = linkup.Client(api_key="key", base_url=server.base_url)

    _search(client)
    client.close()
    _search(client)

    assert server.connection_count == 2
    client.close()


def test_context_manager_closes_connections(server: _Server) -> None:
    with linkup.Client(api_key="key", base_url=server.base_url) as client:
        _search(client)
        _search(client)
    assert server.connection_count == 1

    _search(client)

    assert server.connection_count == 2
    client.close()


@pytest.mark.parametrize("duplicate", [copy.deepcopy, _pickle_round_trip])
def test_client_can_be_duplicated_after_a_request(
    server: _Server, duplicate: Callable[[linkup.Client], linkup.Client]
) -> None:
    with linkup.Client(api_key="key", base_url=server.base_url) as client:
        _search(client)

        with duplicate(client) as duplicated_client:
            _search(duplicated_client)

        _search(client)

    assert server.connection_count == 2


@pytest.mark.asyncio
async def test_async_requests_reuse_connection_in_context_manager(server: _Server) -> None:
    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        for _ in range(3):
            await _async_search(client)
    assert server.connection_count == 1

    await _async_search(client)

    assert server.connection_count == 2


@pytest.mark.asyncio
async def test_async_context_manager_cannot_be_nested(server: _Server) -> None:
    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        with pytest.raises(RuntimeError, match="already open"):
            async with client:
                pass

        await _async_search(client)


def test_async_requests_work_across_event_loops(server: _Server) -> None:
    client = linkup.Client(api_key="key", base_url=server.base_url)

    asyncio.run(_async_search(client))
    asyncio.run(_async_search(client))

    assert server.connection_count == 2
