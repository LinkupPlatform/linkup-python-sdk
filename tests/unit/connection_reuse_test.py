import asyncio
import concurrent.futures
import copy
import http.server
import multiprocessing
import os
import pickle
import threading
import time
import warnings
from collections.abc import Callable, Iterator
from typing import Any

import httpx
import pytest
from pytest_mock import MockerFixture

import linkup


class _Server(http.server.ThreadingHTTPServer):
    """Local server recording the TCP connections and the request headers it receives."""

    daemon_threads = True
    request_queue_size = 200
    barrier: threading.Barrier | None = None  # When set, requests wait for each other
    drop_requests = False  # When set, connections are closed without answering requests
    hold: threading.Event | None = None  # When set, responses are only completed once it is set

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.connection_count = 0
        self.closed_connection_count = 0
        self.authorization_headers: list[str | None] = []
        self.cookie_headers: list[str | None] = []
        self.custom_headers: list[tuple[str | None, str | None]] = []
        self.response_started = threading.Event()

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.server_port}/v1"


class _Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # Keep connections alive between requests
    server: _Server  # pyright: ignore[reportIncompatibleVariableOverride] # narrowed on purpose

    def setup(self) -> None:
        self.server.connection_count += 1
        super().setup()

    def finish(self) -> None:
        super().finish()
        self.server.closed_connection_count += 1

    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        self.server.authorization_headers.append(self.headers["Authorization"])
        self.server.cookie_headers.append(self.headers["Cookie"])
        self.server.custom_headers.append((self.headers["X-Client"], self.headers["X-Request"]))
        if self.server.drop_requests:
            self.close_connection = True
            return
        if self.server.barrier is not None:
            self.server.barrier.wait(timeout=10)
        body = b'{"results": []}'
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Set-Cookie", "name=value")
        self.end_headers()
        if self.server.hold is not None:
            self.wfile.flush()
            self.server.response_started.set()
            self.server.hold.wait(timeout=10)
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 # parent signature
        pass


@pytest.fixture
def server() -> Iterator[_Server]:
    with _Server() as server:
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


def test_requests_do_not_reuse_connection_by_default(server: _Server) -> None:
    client = linkup.Client(api_key="key", base_url=server.base_url)

    for _ in range(3):
        _search(client)

    assert server.connection_count == 3


def test_requests_reuse_connection_in_context_manager(server: _Server) -> None:
    with linkup.Client(api_key="key", base_url=server.base_url) as client:
        for _ in range(3):
            _search(client)
    assert server.connection_count == 1

    _search(client)

    assert server.connection_count == 2


def test_requests_reuse_connection_after_a_pause(mocker: MockerFixture, server: _Server) -> None:
    monotonic = time.monotonic

    with linkup.Client(api_key="key", base_url=server.base_url) as client:
        _search(client)
        mocker.patch("time.monotonic", side_effect=lambda: monotonic() + 50)
        _search(client)

    assert server.connection_count == 1


def test_context_manager_cannot_be_nested(server: _Server) -> None:
    with linkup.Client(api_key="key", base_url=server.base_url) as client:
        with pytest.raises(RuntimeError, match="already open"), client:
            pass

        _search(client)


def test_context_manager_is_entered_by_a_single_thread(server: _Server) -> None:
    thread_count = 10
    barrier = threading.Barrier(thread_count)
    client = linkup.Client(api_key="key", base_url=server.base_url)

    def _simultaneous_enter() -> bool:
        barrier.wait(timeout=10)
        try:
            client.__enter__()
        except RuntimeError:
            return False
        return True

    with concurrent.futures.ThreadPoolExecutor(thread_count) as executor:
        futures = [executor.submit(_simultaneous_enter) for _ in range(thread_count)]
        entered = [future.result() for future in futures]
    client.__exit__(None, None, None)

    assert sum(entered) == 1


def test_api_key_is_sent_but_not_kept_in_context_manager(server: _Server) -> None:
    with linkup.Client(api_key="secret-key", base_url=server.base_url) as client:
        _search(client)
        _search(client)

        assert client._http_clients is not None  # noqa: SLF001 # no public access
        http_client = client._http_clients[os.getpid()].http_client  # noqa: SLF001 # same
        assert "secret-key" not in " ".join(http_client.headers.values())

    assert server.authorization_headers == ["Bearer secret-key"] * 2


def test_cookies_are_not_sent_back_in_context_manager(server: _Server) -> None:
    with linkup.Client(api_key="key", base_url=server.base_url) as client:
        _search(client)
        _search(client)

    assert server.cookie_headers == [None, None]


@pytest.mark.parametrize("duplicate", [copy.deepcopy, _pickle_round_trip])
def test_client_can_be_duplicated_in_context_manager(
    server: _Server, duplicate: Callable[[linkup.Client], linkup.Client]
) -> None:
    with linkup.Client(api_key="key", base_url=server.base_url) as client:
        _search(client)

        with duplicate(client) as duplicated_client:
            _search(duplicated_client)

        _search(client)

    assert server.connection_count == 2


class _ClientWithSlots(linkup.Client):
    __slots__ = ("tenant",)


@pytest.mark.parametrize("duplicate", [copy.copy, copy.deepcopy, _pickle_round_trip])
def test_subclass_with_slots_can_be_duplicated_in_context_manager(
    server: _Server, duplicate: Callable[[linkup.Client], linkup.Client]
) -> None:
    with _ClientWithSlots(api_key="key", base_url=server.base_url) as client:
        client.tenant = "tenant"
        _search(client)

        with duplicate(client) as duplicated_client:
            _search(duplicated_client)

    assert isinstance(duplicated_client, _ClientWithSlots)
    assert duplicated_client.tenant == "tenant"
    assert server.connection_count == 2


def test_client_pickled_by_previous_version_is_usable(server: _Server) -> None:
    client = linkup.Client(api_key="key", base_url=server.base_url)
    previous_version_state = {
        name: vars(client)[name]
        for name in ("_x402_signer", "_api_key", "_base_url", "_auth_header", "_extra_headers")
    }
    unpickled_client = linkup.Client.__new__(linkup.Client)
    vars(unpickled_client).update(previous_version_state)  # What pickle does

    _search(unpickled_client)
    with unpickled_client:
        _search(unpickled_client)
    asyncio.run(_async_search(unpickled_client))

    assert server.connection_count == 3


@pytest.mark.filterwarnings("ignore:.*use of fork.*:DeprecationWarning")  # Server thread
def test_forked_process_does_not_reuse_parent_connection(server: _Server) -> None:
    with linkup.Client(api_key="key", base_url=server.base_url) as client:
        _search(client)

        process = multiprocessing.get_context("fork").Process(target=_search, args=(client,))
        process.start()
        process.join(timeout=10)
        _search(client)

    assert process.exitcode == 0
    assert server.connection_count == 2


def test_concurrent_requests_are_not_limited(server: _Server) -> None:
    request_count = 120  # Above the default limit of httpx
    server.barrier = threading.Barrier(request_count)

    with (
        linkup.Client(api_key="key", base_url=server.base_url) as client,
        concurrent.futures.ThreadPoolExecutor(request_count) as executor,
    ):
        for future in [executor.submit(_search, client) for _ in range(request_count)]:
            future.result()


def test_concurrent_requests_reuse_connections(server: _Server) -> None:
    thread_count = 25  # Above the number of connections kept open by httpx by default
    barrier = threading.Barrier(thread_count)

    def _simultaneous_searches(client: linkup.Client) -> None:
        for _ in range(4):
            barrier.wait(timeout=10)
            _search(client)

    with (
        linkup.Client(api_key="key", base_url=server.base_url) as client,
        concurrent.futures.ThreadPoolExecutor(thread_count) as executor,
    ):
        futures = [executor.submit(_simultaneous_searches, client) for _ in range(thread_count)]
        for future in futures:
            future.result()

    assert server.connection_count <= thread_count


@pytest.mark.asyncio
async def test_async_concurrent_requests_reuse_connections(server: _Server) -> None:
    request_count = 25  # Above the number of connections kept open by httpx by default
    server.barrier = threading.Barrier(request_count)

    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        for _ in range(4):
            await asyncio.gather(*(_async_search(client) for _ in range(request_count)))

    assert server.connection_count <= request_count


@pytest.mark.asyncio
async def test_async_concurrent_requests_are_not_limited(server: _Server) -> None:
    request_count = 120  # Above the default limit of httpx
    server.barrier = threading.Barrier(request_count)

    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        await asyncio.gather(*(_async_search(client) for _ in range(request_count)))


@pytest.mark.asyncio
async def test_async_requests_do_not_reuse_connection_by_default(server: _Server) -> None:
    client = linkup.Client(api_key="key", base_url=server.base_url)

    for _ in range(3):
        await _async_search(client)

    assert server.connection_count == 3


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


@pytest.mark.asyncio
async def test_async_api_key_is_sent_but_not_kept_in_context_manager(server: _Server) -> None:
    async with linkup.Client(api_key="secret-key", base_url=server.base_url) as client:
        await _async_search(client)
        await _async_search(client)

        assert client._async_http_clients is not None  # noqa: SLF001 # no public access
        http_client = client._async_http_clients[os.getpid()].http_client  # noqa: SLF001 # same
        assert "secret-key" not in " ".join(http_client.headers.values())

    assert server.authorization_headers == ["Bearer secret-key"] * 2


@pytest.mark.asyncio
async def test_async_cookies_are_not_sent_back_in_context_manager(server: _Server) -> None:
    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        await _async_search(client)
        await _async_search(client)

    assert server.cookie_headers == [None, None]


@pytest.mark.asyncio
async def test_async_requests_from_another_event_loop_in_context_manager(server: _Server) -> None:
    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        await _async_search(client)
        await asyncio.to_thread(asyncio.run, _async_search(client))
        await _async_search(client)

    assert server.connection_count == 2


@pytest.mark.asyncio
async def test_async_requests_do_not_reuse_connection_without_asyncio_event_loop(
    mocker: MockerFixture, server: _Server
) -> None:
    mocker.patch.object(linkup.Client, "_get_running_loop", return_value=None)  # As on trio

    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        await _async_search(client)
        await _async_search(client)

    assert server.connection_count == 2


def test_async_context_manager_can_be_entered_again_after_its_event_loop_closed(
    server: _Server,
) -> None:
    client = linkup.Client(api_key="key", base_url=server.base_url)
    loop = asyncio.new_event_loop()
    loop.run_until_complete(client.__aenter__())
    loop.close()  # Without leaving the block

    async def _enter_and_search() -> None:
        async with client:
            await _async_search(client)
            await _async_search(client)

    asyncio.run(_enter_and_search())

    assert server.connection_count == 1


def _run_async_search_in_context_manager(client: linkup.Client) -> None:
    async def _enter_and_search() -> None:
        async with client:
            await _async_search(client)

    asyncio.run(_enter_and_search())


@pytest.mark.filterwarnings("ignore:.*use of fork.*:DeprecationWarning")  # Server thread
@pytest.mark.asyncio
async def test_async_context_manager_can_be_entered_in_forked_process(server: _Server) -> None:
    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        await _async_search(client)

        process = multiprocessing.get_context("fork").Process(
            target=_run_async_search_in_context_manager, args=(client,)
        )
        process.start()
        await asyncio.to_thread(process.join, timeout=10)
        await _async_search(client)

    assert process.exitcode == 0
    assert server.connection_count == 2


def test_connection_error_is_unchanged_in_context_manager(server: _Server) -> None:
    with linkup.Client(api_key="key", base_url=server.base_url) as client:
        _search(client)
        server.drop_requests = True

        with pytest.raises(httpx.RemoteProtocolError):
            _search(client)


@pytest.mark.asyncio
async def test_async_connection_error_is_unchanged_in_context_manager(server: _Server) -> None:
    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        await _async_search(client)
        server.drop_requests = True

        with pytest.raises(httpx.RemoteProtocolError):
            await _async_search(client)


@pytest.mark.asyncio
async def test_async_requests_do_not_reuse_connection_of_another_process(
    mocker: MockerFixture, server: _Server
) -> None:
    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        await _async_search(client)

        getpid_mock = mocker.patch("os.getpid", return_value=os.getpid() + 1)  # As after a fork
        await _async_search(client)
        mocker.stop(getpid_mock)

    assert server.connection_count == 2


def test_async_context_manager_can_be_left_from_another_event_loop(server: _Server) -> None:
    client = linkup.Client(api_key="key", base_url=server.base_url)
    loop = asyncio.new_event_loop()
    loop.run_until_complete(client.__aenter__())
    loop.run_until_complete(_async_search(client))
    assert client._async_http_clients is not None  # noqa: SLF001 # no public access
    http_client = client._async_http_clients[os.getpid()].http_client  # noqa: SLF001 # same

    with pytest.warns(ResourceWarning, match="another event loop"):
        asyncio.run(client.__aexit__(None, None, None))

    assert not http_client.is_closed
    loop.run_until_complete(http_client.aclose())
    loop.close()
    asyncio.run(_async_search(client))
    assert server.connection_count == 2


def test_request_is_completed_when_context_manager_is_left_meanwhile(server: _Server) -> None:
    server.hold = threading.Event()
    client = linkup.Client(api_key="key", base_url=server.base_url)

    with concurrent.futures.ThreadPoolExecutor(1) as executor:
        with client:
            future = executor.submit(_search, client)
            assert server.response_started.wait(timeout=10)
        server.hold.set()
        future.result()

    _search(client)
    assert server.connection_count == 2


@pytest.mark.asyncio
async def test_async_request_is_completed_when_context_manager_is_left_meanwhile(
    server: _Server,
) -> None:
    server.hold = threading.Event()
    client = linkup.Client(api_key="key", base_url=server.base_url)

    async with client:
        task = asyncio.create_task(_async_search(client))
        assert await asyncio.to_thread(server.response_started.wait, timeout=10)
    server.hold.set()
    await task

    await _async_search(client)
    assert server.connection_count == 2


def test_async_request_is_completed_when_context_manager_is_left_from_another_event_loop(
    server: _Server,
) -> None:
    server.hold = threading.Event()
    client = linkup.Client(api_key="key", base_url=server.base_url)

    with asyncio.Runner() as runner, concurrent.futures.ThreadPoolExecutor(1) as executor:
        runner.run(client.__aenter__())
        assert client._async_http_clients is not None  # noqa: SLF001 # no public access
        http_client = client._async_http_clients[os.getpid()].http_client  # noqa: SLF001 # same
        future = executor.submit(runner.run, _async_search(client))
        assert server.response_started.wait(timeout=10)

        with warnings.catch_warnings():
            warnings.simplefilter("error")  # Nothing is left open, so there is no warning
            asyncio.run(client.__aexit__(None, None, None))
        server.hold.set()
        future.result()

    assert http_client.is_closed


def test_async_context_manager_is_entered_again_by_a_single_thread(
    mocker: MockerFixture, server: _Server
) -> None:
    client = linkup.Client(api_key="key", base_url=server.base_url)
    asyncio.run(client.__aenter__())  # Its event loop is closed without leaving the block
    assert client._async_http_clients is not None  # noqa: SLF001 # no public access
    both_checking = threading.Barrier(2)
    first_entered = threading.Event()

    def _is_closed() -> bool:
        if both_checking.wait(timeout=10) == 0:
            first_entered.wait(timeout=10)  # Resume once the other thread has entered
        return True

    client._async_http_clients[os.getpid()].loop = mocker.Mock(  # noqa: SLF001 # same
        is_closed=_is_closed
    )

    def _enter() -> bool:
        try:
            asyncio.run(client.__aenter__())
        except RuntimeError:
            return False
        first_entered.set()
        return True

    with concurrent.futures.ThreadPoolExecutor(2) as executor:
        futures = [executor.submit(_enter) for _ in range(2)]
        entered = [future.result() for future in futures]

    assert sum(entered) == 1


def test_async_context_manager_is_entered_by_a_single_thread(server: _Server) -> None:
    thread_count = 10
    barrier = threading.Barrier(thread_count)
    client = linkup.Client(api_key="key", base_url=server.base_url)

    async def _enter() -> bool:
        try:
            await client.__aenter__()
        except RuntimeError:
            barrier.wait(timeout=10)
            return False
        barrier.wait(timeout=10)  # Leave only once all threads have tried to enter
        await client.__aexit__(None, None, None)
        return True

    def _simultaneous_enter() -> bool:
        barrier.wait(timeout=10)
        return asyncio.run(_enter())

    with concurrent.futures.ThreadPoolExecutor(thread_count) as executor:
        futures = [executor.submit(_simultaneous_enter) for _ in range(thread_count)]
        entered = [future.result() for future in futures]

    assert sum(entered) == 1


@pytest.mark.asyncio
async def test_async_cancelled_requests_leave_no_connection_open(server: _Server) -> None:
    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        for step_count in range(40):  # Cancel at each step of a request
            task = asyncio.create_task(_async_search(client))
            for _ in range(step_count):
                await asyncio.sleep(0)
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

        await _async_search(client)

        for _ in range(100):  # The server may notice closed connections with some delay
            if server.connection_count - server.closed_connection_count == 1:
                break
            await asyncio.sleep(0.02)
        assert server.connection_count - server.closed_connection_count == 1


@pytest.mark.asyncio
async def test_async_request_is_completed_when_another_one_is_cancelled(server: _Server) -> None:
    server.hold = threading.Event()

    async with linkup.Client(api_key="key", base_url=server.base_url) as client:
        task = asyncio.create_task(_async_search(client))
        assert await asyncio.to_thread(server.response_started.wait, timeout=10)
        cancelled_task = asyncio.create_task(_async_search(client))
        await asyncio.sleep(0.05)
        cancelled_task.cancel()
        await asyncio.gather(cancelled_task, return_exceptions=True)
        server.hold.set()
        await task

        await _async_search(client)
        await _async_search(client)

    assert server.connection_count == 3


@pytest.mark.asyncio
async def test_async_context_manager_can_be_left_while_a_request_is_cancelled(
    mocker: MockerFixture, server: _Server
) -> None:
    server.hold = threading.Event()
    client = linkup.Client(api_key="key", base_url=server.base_url)
    await client.__aenter__()
    task = asyncio.create_task(_async_search(client))
    assert await asyncio.to_thread(server.response_started.wait, timeout=10)
    create_http_client = httpx.AsyncClient

    def _leave_and_create_http_client(**kwargs: Any) -> httpx.AsyncClient:  # noqa: ANN401
        with concurrent.futures.ThreadPoolExecutor(1) as executor:
            executor.submit(asyncio.run, client.__aexit__(None, None, None)).result()
        return create_http_client(**kwargs)

    mocker.patch("httpx.AsyncClient", side_effect=_leave_and_create_http_client)
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    mocker.stopall()
    server.hold.set()

    async with client:  # Not considered as already open
        await _async_search(client)


def test_requests_send_custom_headers_in_context_manager(server: _Server) -> None:
    with linkup.Client(
        api_key="key", base_url=server.base_url, headers={"X-Client": "client"}
    ) as client:
        _search(client)
        client.search(
            query="query", depth="fast", output_type="searchResults", headers={"X-Request": "call"}
        )

    assert server.custom_headers == [("client", None), ("client", "call")]
    assert server.connection_count == 1


@pytest.mark.asyncio
async def test_async_requests_send_custom_headers_in_context_manager(server: _Server) -> None:
    async with linkup.Client(
        api_key="key", base_url=server.base_url, headers={"X-Client": "client"}
    ) as client:
        await _async_search(client)
        await client.async_search(
            query="query", depth="fast", output_type="searchResults", headers={"X-Request": "call"}
        )

    assert server.custom_headers == [("client", None), ("client", "call")]
    assert server.connection_count == 1
