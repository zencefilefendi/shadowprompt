"""
SHADOWPROMPT Python client — a thin, zero-dependency wrapper over the REST API.

    from shadowprompt import Client
    sp = Client("https://api.shadowprompt.example.com", api_key="sp_...")
    print(sp.search("jailbreak protection")[:3])
    print(sp.ask("which models refuse medical advice?")["answer"])

The HTTP transport is injectable (the `transport` arg) so the client can be
tested against an in-process app without a live server. The default transport
uses only the standard library — no extra installs.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any, Callable, Optional

__version__ = "6.1.0"

# transport(method, url, headers, body) -> parsed JSON
Transport = Callable[[str, str, dict, Optional[bytes]], Any]


def _urllib_transport(method: str, url: str, headers: dict, body: Optional[bytes]) -> Any:
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    return json.loads(raw) if raw else None


class ShadowPromptError(RuntimeError):
    pass


class Client:
    def __init__(self, base_url: str = "http://localhost:8000",
                 api_key: Optional[str] = None, transport: Optional[Transport] = None):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._transport = transport or _urllib_transport

    # ── internals ──────────────────────────────────────────────────────────────
    def _call(self, method: str, path: str, params: Optional[dict] = None,
              body: Optional[dict] = None) -> Any:
        url = self.base_url + path
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            if clean:
                url += "?" + urllib.parse.urlencode(clean)
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["X-SHADOWPROMPT-KEY"] = self.api_key
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        try:
            return self._transport(method, url, headers, data)
        except Exception as e:  # pragma: no cover - network errors
            raise ShadowPromptError(str(e)) from e

    # ── operations ───────────────────────────────────────────────────────────
    def health(self) -> dict:
        return self._call("GET", "/health")

    def search(self, q: str, top_k: int = 5, provider: Optional[str] = None,
               fuzzy: bool = False) -> list:
        return self._call("GET", "/search/",
                          {"q": q, "top_k": top_k, "provider": provider, "fuzzy": fuzzy})

    def list_prompts(self, provider: Optional[str] = None) -> list:
        return self._call("GET", "/prompts/", {"provider": provider})

    def prompt(self, provider: str, filename: str) -> dict:
        return self._call("GET", f"/prompts/{provider}/{filename}")

    def similar(self, provider: str, filename: str, top_k: int = 5) -> dict:
        return self._call("GET", f"/prompts/{provider}/{filename}/similar", {"top_k": top_k})

    def scan(self, text: str) -> dict:
        return self._call("POST", "/scan/", body={"text": text})

    def diff(self, old: str, new: str) -> dict:
        return self._call("POST", "/diff/", body={"old_content": old, "new_content": new})

    def archaeology(self, min_providers: int = 2, limit: int = 30) -> dict:
        return self._call("GET", "/analysis/archaeology",
                          {"min_providers": min_providers, "limit": limit})

    def policy_matrix(self) -> dict:
        return self._call("GET", "/analysis/policy-matrix")

    def ask(self, q: str, top_k: int = 5) -> dict:
        return self._call("GET", "/intelligence/ask", {"q": q, "top_k": top_k})

    def intelligence(self, provider: str, filename: str) -> dict:
        return self._call("GET", f"/intelligence/{provider}/{filename}")

    def behavioral_diff(self, old: str, new: str, provider: str = "", model: str = "") -> dict:
        return self._call("POST", "/intelligence/diff",
                          body={"old_content": old, "new_content": new,
                                "provider": provider, "model": model})

    def export(self, fmt: str = "json", provider: Optional[str] = None) -> Any:
        return self._call("GET", "/export/", {"fmt": fmt, "provider": provider})
