"""x402 payment protocol signer for the Linkup SDK."""

from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, Any, Protocol, cast, runtime_checkable

if TYPE_CHECKING:
    from eth_account.signers.local import LocalAccount


@runtime_checkable
class LinkupX402Signer(Protocol):
    def create_payment_headers(
        self,
        response_headers: dict[str, str],
        response_body: bytes,
    ) -> dict[str, str]: ...  # pragma: no cover

    async def async_create_payment_headers(
        self,
        response_headers: dict[str, str],
        response_body: bytes,
    ) -> dict[str, str]: ...  # pragma: no cover


_NETWORK = "eip155:8453"


class _DefaultX402Signer:
    def __init__(self, account: LocalAccount) -> None:
        try:
            from x402 import x402Client, x402ClientSync  # noqa: PLC0415
            from x402.http import x402HTTPClient, x402HTTPClientSync  # noqa: PLC0415
            from x402.mechanisms.evm import (  # noqa: PLC0415  # pyright: ignore[reportMissingTypeStubs]
                EthAccountSigner,
            )
            from x402.mechanisms.evm.exact.register import (  # noqa: PLC0415  # pyright: ignore[reportMissingTypeStubs]
                register_exact_evm_client,  # pyright: ignore[reportUnknownVariableType]
            )
        except ImportError as e:
            raise ImportError(
                "The x402 optional dependencies are required to use x402 payment. "
                "Install them with: pip install 'linkup-sdk[x402]'"
            ) from e

        signer = EthAccountSigner(account)

        sync_client = x402ClientSync()
        register_exact_evm_client(sync_client, signer, networks=_NETWORK)
        self._sync_http_client = x402HTTPClientSync(sync_client)

        async_client = x402Client()
        register_exact_evm_client(async_client, signer, networks=_NETWORK)
        self._async_http_client = x402HTTPClient(async_client)
        self._requires_request_url = (
            "request_url"
            in inspect.signature(self._sync_http_client.handle_402_response).parameters
        )

    def create_payment_headers(
        self,
        response_headers: dict[str, str],
        response_body: bytes,
        request_url: str = "",
    ) -> dict[str, str]:
        if self._requires_request_url:
            payment_headers, _ = self._sync_http_client.handle_402_response(
                response_headers, response_body, request_url
            )
        else:
            # x402 before 2.20 accepted only headers and body.
            handler = cast("Any", self._sync_http_client.handle_402_response)
            payment_headers = cast("dict[str, str]", handler(response_headers, response_body)[0])
        return payment_headers

    async def async_create_payment_headers(
        self,
        response_headers: dict[str, str],
        response_body: bytes,
        request_url: str = "",
    ) -> dict[str, str]:
        if self._requires_request_url:
            payment_headers, _ = await self._async_http_client.handle_402_response(
                response_headers, response_body, request_url
            )
        else:
            # x402 before 2.20 accepted only headers and body.
            handler = cast("Any", self._async_http_client.handle_402_response)
            result = await handler(response_headers, response_body)
            payment_headers = cast("dict[str, str]", result[0])
        return payment_headers


def create_x402_signer(
    account: LocalAccount,
) -> _DefaultX402Signer:
    """Create an x402 signer using the x402 Python package with EVM (Base chain).

    Args:
        account: An eth_account LocalAccount instance used to sign payments.

    Returns:
        A signer instance that implements the LinkupX402Signer protocol.

    Raises:
        ImportError: If the x402 optional dependencies are not installed.
    """
    return _DefaultX402Signer(account=account)
