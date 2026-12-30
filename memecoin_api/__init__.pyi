from __future__ import annotations
from typing import Any

__version__: str
API: str
KEY_URL: str

class MemecoinAPIError(Exception):
    status: int
    code: str | None
    def __init__(self, message: str, status: int = 0, code: str | None = None) -> None: ...

class MemecoinAPI:
    memecoin: MemecoinAPIError
    crypto: Any
    def __init__(self, key: str | None = ..., base_url: str | None = ..., timeout: float = ..., retries: int = ..., retry_delay: float = ...) -> None: ...
