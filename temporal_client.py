import asyncio

from temporalio.client import Client

_DEFAULT_ADDRESS = "localhost:7233"

_client: Client | None = None
_client_lock = asyncio.Lock()


async def get_temporal_client() -> Client:
    """Return a shared Temporal client for this process (one connect, reused)."""
    global _client
    if _client is not None:
        return _client
    async with _client_lock:
        if _client is None:
            _client = await Client.connect(_DEFAULT_ADDRESS)
    return _client
