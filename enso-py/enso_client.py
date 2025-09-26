"""
Enso Python SDK — first pass

This module mirrors the public surface of your TypeScript SDK in Python.

Design goals
- Familiar method names and params (snake_case for Python), mapping 1:1 to TS.
- Typed signatures where practical; permissive Dict[str, Any] for dynamic payloads.
- Single dependency: `requests` (no pydantic). Easy to vendor or publish to PyPI later.
- Built‑in retries (exponential backoff) for transient network errors.
- Clear exceptions (EnsoApiError) including HTTP status code and response payload.

Quick start
-----------
from enso_client import EnsoClient, EnsoApiError

client = EnsoClient(api_key="YOUR_KEY")
price = client.get_price_data(chain_id=1, address="0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
print(price["price"])

"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Literal, Optional, Sequence, Tuple, TypedDict, Union
import time
import requests

# -----------------------------
# Types (selected, pragmatic)
# -----------------------------
Address = str
HexString = str
Quantity = Union[str, int]
RoutingStrategy = Literal["router", "delegate", "router-legacy", "delegate-legacy"]


class Transaction(TypedDict, total=False):
    data: str
    to: Address
    from_: Address  # note: TS uses `from`; JSON uses "from"
    value: Quantity


class ApproveData(TypedDict, total=False):
    amount: Quantity
    gas: Quantity
    spender: Address
    token: Address
    tx: Dict[str, Any]


class PriceData(TypedDict, total=False):
    price: Quantity
    address: Address
    decimals: int
    symbol: str
    timestamp: int
    chainId: int
    confidence: float


class WalletBalance(TypedDict, total=False):
    amount: Quantity
    decimals: int
    token: Address
    price: Quantity
    name: str
    symbol: str
    logoUri: str


# --------------
# Error classes
# --------------
class EnsoApiError(Exception):
    def __init__(
        self, message: str, status_code: int, response_data: Any | None = None
    ):
        super().__init__(message)
        self.status_code = status_code
        self.response_data = response_data


# ----------------
# HTTP base client
# ----------------
@dataclass
class _Config:
    base_url: str
    api_key: str
    timeout: float = 30.0
    max_retries: int = 3


class EnsoClient:
    DEFAULT_BASE_URL = "https://api.enso.finance/api/v1"

    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        timeout: float = 30.0,
        max_retries: int = 3,
    ):
        self._cfg = _Config(
            base_url or self.DEFAULT_BASE_URL, api_key, timeout, max_retries
        )
        self._session = requests.Session()
        self._session.headers.update({"Authorization": f"Bearer {api_key}"})

    # Internal request helper with retries & simple exponential backoff
    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Dict[str, Any] | None = None,
        json: Any | None = None,
    ) -> Any:
        url = self._cfg.base_url.rstrip("/") + path
        attempt = 0
        while True:
            try:
                resp = self._session.request(
                    method, url, params=params, json=json, timeout=self._cfg.timeout
                )
                if resp.status_code >= 400:
                    # propagate API error details
                    try:
                        payload = resp.json()
                    except Exception:
                        payload = resp.text
                    message = (
                        payload.get("message")
                        if isinstance(payload, dict)
                        else str(payload)
                    )
                    raise EnsoApiError(
                        f"API Error: {message}", resp.status_code, payload
                    )
                # Successful path
                try:
                    return resp.json()
                except ValueError:
                    return resp.text
            except requests.RequestException as e:
                attempt += 1
                if attempt > self._cfg.max_retries:
                    raise EnsoApiError(
                        f"Request Error: {e}", status_code=0, response_data=None
                    ) from e
                # backoff: 1s, 2s, 4s ...
                delay = 2 ** (attempt - 1)
                time.sleep(delay)

    # ---------------------
    # Public API methods
    # ---------------------

    # Approvals
    def get_approval_data(
        self,
        *,
        from_address: Address,
        token_address: Address,
        chain_id: int,
        amount: Quantity,
    ) -> ApproveData:
        """GET /wallet/approve with routingStrategy=router
        Mirrors TS: getApprovalData
        """
        params = {
            "fromAddress": from_address,
            "tokenAddress": token_address,
            "chainId": chain_id,
            "amount": amount,
            "routingStrategy": "router",
        }
        return self._request("GET", "/wallet/approve", params=params)

    # Route (token -> token)
    def get_route_data(
        self,
        *,
        from_address: Address,
        chain_id: int,
        amount_in: Sequence[Quantity],
        token_in: Sequence[Address],
        token_out: Sequence[Address],
        routing_strategy: RoutingStrategy,
        receiver: Optional[Address] = None,
        spender: Optional[Address] = None,
        slippage: Optional[Quantity] = None,
        min_amount_out: Optional[Sequence[Quantity]] = None,
        fee: Optional[Sequence[Quantity]] = None,
        fee_receiver: Optional[Address] = None,
        ignore_aggregators: Optional[Sequence[str]] = None,
        ignore_standards: Optional[Sequence[str]] = None,
        destination_chain_id: Optional[int] = None,
        referral_code: Optional[str] = None,
        to_eoa: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """GET /shortcuts/route
        Mirrors TS: getRouteData
        """
        params: Dict[str, Any] = {
            "fromAddress": from_address,
            "chainId": chain_id,
            "amountIn": list(amount_in),
            "tokenIn": list(token_in),
            "tokenOut": list(token_out),
            "routingStrategy": routing_strategy,
        }
        if receiver is not None:
            params["receiver"] = receiver
        if spender is not None:
            params["spender"] = spender
        if slippage is not None:
            params["slippage"] = slippage
        if min_amount_out is not None:
            params["minAmountOut"] = list(min_amount_out)
        if fee is not None:
            params["fee"] = list(fee)
        if fee_receiver is not None:
            params["feeReceiver"] = fee_receiver
        if ignore_aggregators is not None:
            params["ignoreAggregators"] = list(ignore_aggregators)
        if ignore_standards is not None:
            params["ignoreStandards"] = list(ignore_standards)
        if destination_chain_id is not None:
            params["destinationChainId"] = destination_chain_id
        if referral_code is not None:
            params["referralCode"] = referral_code
        if to_eoa is not None:
            params["toEoa"] = to_eoa
        return self._request("GET", "/shortcuts/route", params=params)

    # Wallet balances
    def get_balances(
        self,
        *,
        eoa_address: Address,
        chain_id: Optional[int] = None,
        use_eoa: bool = True,
    ) -> List[WalletBalance]:
        params: Dict[str, Any] = {"eoaAddress": eoa_address, "useEoa": use_eoa}
        if chain_id is not None:
            params["chainId"] = chain_id
        return self._request("GET", "/wallet/balances", params=params)

    # Tokens
    def get_token_data(self, **params: Any) -> Dict[str, Any]:
        """GET /tokens
        Accepts same query params as TS TokenParams (use snake_case or camelCase; this function forwards as-is).
        Adds default page=1 if not provided.
        """
        if "page" not in params:
            params["page"] = 1
        return self._request("GET", "/tokens", params=params)

    # Prices
    def get_price_data(self, *, chain_id: int, address: Address) -> PriceData:
        return self._request("GET", f"/prices/{chain_id}/{address}")

    def get_multiple_price_data(
        self, *, chain_id: int, addresses: Sequence[Address]
    ) -> List[PriceData]:
        params = {"addresses": list(addresses)}
        return self._request("GET", f"/prices/{chain_id}", params=params)

    # Protocols & projects
    def get_protocol_data(self, **params: Any) -> List[Dict[str, Any]]:
        return self._request("GET", "/protocols", params=params or None)

    def get_projects(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/projects")

    def get_protocols_by_project(self, project: str) -> List[Dict[str, Any]]:
        return self._request("GET", f"/projects/{project}/protocols")

    # Standards & actions
    def get_standards(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/standards")

    def get_standard_by_slug(self, slug: str) -> List[Dict[str, Any]]:
        return self._request("GET", f"/standards/{slug}")

    def get_actions(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/actions")

    def get_actions_by_slug(self, slug: str) -> List[Dict[str, Any]]:
        return self._request("GET", f"/actions/{slug}")

    # Bundle
    def get_bundle_data(
        self,
        *,
        chain_id: int,
        from_address: Address,
        routing_strategy: RoutingStrategy,
        actions: List[Dict[str, Any]],
        receiver: Optional[Address] = None,
        spender: Optional[Address] = None,
        ignore_aggregators: Optional[Sequence[str]] = None,
        referral_code: Optional[str] = None,
        ignore_standards: Optional[Sequence[str]] = None,
        skip_quote: Optional[bool] = None,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "chainId": chain_id,
            "fromAddress": from_address,
            "routingStrategy": routing_strategy,
        }
        if receiver is not None:
            params["receiver"] = receiver
        if spender is not None:
            params["spender"] = spender
        if ignore_aggregators is not None:
            params["ignoreAggregators"] = list(ignore_aggregators)
        if referral_code is not None:
            params["referralCode"] = referral_code
        if ignore_standards is not None:
            params["ignoreStandards"] = list(ignore_standards)
        if skip_quote is not None:
            params["skipQuote"] = skip_quote
        return self._request("POST", "/shortcuts/bundle", params=params, json=actions)

    # Route to non-tokenized
    def get_route_non_tokenized(
        self,
        *,
        chain_id: int,
        from_address: Address,
        routing_strategy: Literal["delegate", "delegate-legacy"],
        token_in: Sequence[Address],
        position_out: Address,
        amount_in: Sequence[Quantity],
        receiver: Address,
        spender: Optional[Address] = None,
        slippage: Optional[Quantity] = None,
        fee: Optional[Sequence[Quantity]] = None,
        fee_receiver: Optional[Address] = None,
        referral_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "chainId": chain_id,
            "fromAddress": from_address,
            "routingStrategy": routing_strategy,
            "tokenIn": list(token_in),
            "positionOut": position_out,
            "amountIn": list(amount_in),
            "receiver": receiver,
        }
        if spender is not None:
            params["spender"] = spender
        if slippage is not None:
            params["slippage"] = slippage
        if fee is not None:
            params["fee"] = list(fee)
        if fee_receiver is not None:
            params["feeReceiver"] = fee_receiver
        if referral_code is not None:
            params["referralCode"] = referral_code
        return self._request("GET", "/shortcuts/route/nontokenized", params=params)

    # IPOR shortcut
    def get_ipor_shortcut(
        self,
        *,
        from_address: Address,
        data: Dict[str, Any],
        chain_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {"fromAddress": from_address}
        if chain_id is not None:
            params["chainId"] = chain_id
        return self._request("POST", "/shortcuts/static/ipor", params=params, json=data)

    # Non-tokenized positions
    def get_non_tokenized_positions(self, **params: Any) -> Dict[str, Any]:
        return self._request("GET", "/nontokenized", params=params or None)

    # Networks & aggregators
    def get_networks(self, **params: Any) -> List[Dict[str, Any]]:
        return self._request("GET", "/networks", params=params or None)

    def get_aggregators(self, chain_id: Optional[int] = None) -> List[str]:
        params = {"chainId": chain_id} if chain_id is not None else None
        return self._request("GET", "/aggregators", params=params)

    # Volume
    def get_volume(self, chain_id: int) -> Any:
        return self._request("GET", f"/volume/{chain_id}")

    # Account
    def get_account_id(self) -> str:
        return self._request("GET", "/account/accountId")

    # LayerZero pool lookup
    def get_layerzero_pool(
        self,
        *,
        chain_id: Union[int, str],
        token: Address,
        destination_chain_id: Union[int, str, None] = None,
        destination_token: Optional[Address] = None,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {"chainId": chain_id, "token": token}
        if destination_chain_id is not None:
            params["destinationChainId"] = destination_chain_id
        if destination_token is not None:
            params["destinationToken"] = destination_token
        return self._request("GET", "/layerzero/pool", params=params)


__all__ = [
    "EnsoClient",
    "EnsoApiError",
    # types
    "Address",
    "HexString",
    "Quantity",
    "RoutingStrategy",
    "ApproveData",
    "PriceData",
    "WalletBalance",
]
