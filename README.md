# Enso Python SDK

A lightweight Python client for the [Enso Finance API](https://api.enso.finance).  
This SDK mirrors the public surface of the official TypeScript SDK, providing a familiar developer experience in Python.

---

## ✨ Features

- Full coverage of all public Enso API endpoints  
- Pythonic API (snake_case), 1:1 mapping with TypeScript SDK  
- Simple dependency: `requests`  
- Built-in retries with exponential backoff  
- Rich error reporting via `EnsoApiError`

---

## 📦 Installation

pip install enso-client

*(not yet published — vendor into your project or install from source for now)*

---

## 🚀 Quick Start

from enso_client import EnsoClient, EnsoApiError

client = EnsoClient(api_key="YOUR_API_KEY")

try:
    price = client.get_price_data(
        chain_id=1,
        address="0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",  # WETH
    )
    print("Price (USD):", price["price"])
except EnsoApiError as e:
    print(f"API error {e.status_code}: {e}")

---

## 🔑 Authentication

All requests require an API key.  
Pass it when constructing the client:

client = EnsoClient(api_key="YOUR_API_KEY")

The key is sent as a `Bearer` token in the `Authorization` header.

---

## 📚 API Overview

### Approvals
- get_approval_data(...) → **GET** /wallet/approve

### Routing
- get_route_data(...) → **GET** /shortcuts/route
- get_route_non_tokenized(...) → **GET** /shortcuts/route/nontokenized
- get_bundle_data(...) → **POST** /shortcuts/bundle
- get_ipor_shortcut(...) → **POST** /shortcuts/static/ipor

### Wallet
- get_balances(...) → **GET** /wallet/balances

### Tokens & Prices
- get_token_data(...) → **GET** /tokens
- get_price_data(...) → **GET** /prices/{chainId}/{address}
- get_multiple_price_data(...) → **GET** /prices/{chainId}

### Protocols & Projects
- get_protocol_data(...) → **GET** /protocols
- get_projects() → **GET** /projects
- get_protocols_by_project(project) → **GET** /projects/{project}/protocols

### Standards & Actions
- get_standards() → **GET** /standards
- get_standard_by_slug(slug) → **GET** /standards/{slug}
- get_actions() → **GET** /actions
- get_actions_by_slug(slug) → **GET** /actions/{slug}

### Non-tokenized
- get_non_tokenized_positions(...) → **GET** /nontokenized

### Networks & Aggregators
- get_networks(...) → **GET** /networks
- get_aggregators(chain_id?) → **GET** /aggregators

### Misc
- get_volume(chain_id) → **GET** /volume/{chainId}
- get_account_id() → **GET** /account/accountId
- get_layerzero_pool(...) → **GET** /layerzero/pool

---

## ⚠️ Error Handling

All errors raise EnsoApiError:

try:
    protocols = client.get_protocol_data(chain_id=1)
except EnsoApiError as e:
    print("Error:", e.status_code, e.response_data)

---

## 🔄 Retries

- Automatic exponential backoff (1s → 2s → 4s) for network errors  
- Configurable via max_retries and timeout:

client = EnsoClient(api_key="...", max_retries=5, timeout=20.0)

---

## 🛠 Development

Clone and install locally:

git clone https://github.com/your-org/enso-python-sdk.git
cd enso-python-sdk
pip install -e .

Run tests:

pytest

---

## 📄 License

MIT
