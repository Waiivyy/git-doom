"""Minimal GitHub REST client on top of urllib."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
NEXT_RE = re.compile(r'<([^>]+)>;\s*rel="next"')


class GitHubError(RuntimeError):
    def __init__(self, status: int, message: str):
        super().__init__(f"GitHub API {status}: {message}")
        self.status = status


class GitHub:
    def __init__(self, token: str, repo: str, api: str = API):
        if not token:
            raise ValueError("GITHUB_TOKEN is not set")
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo or ""):
            raise ValueError(f"bad repository name: {repo!r}")
        self.token = token
        self.repo = repo
        self.api = api

    def _request(self, method: str, url: str, body: dict | None = None) -> tuple[object, dict]:
        if not url.startswith("http"):
            url = self.api + url
        data = json.dumps(body).encode() if body is not None else None
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self.token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "git-doom",
        }
        if data is not None:
            headers["Content-Type"] = "application/json"

        for attempt in range(4):
            req = urllib.request.Request(url, data=data, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    raw = resp.read()
                    return (json.loads(raw) if raw else None), dict(resp.headers)
            except urllib.error.HTTPError as exc:
                retry = exc.code >= 500 or (exc.code in (403, 429) and exc.headers.get("Retry-After"))
                if not retry or attempt == 3:
                    raise GitHubError(exc.code, exc.read().decode(errors="replace")[:300]) from exc
                wait = int(exc.headers.get("Retry-After") or 2 ** attempt)
            except urllib.error.URLError as exc:
                if attempt == 3:
                    raise GitHubError(0, str(exc.reason)) from exc
                wait = 2 ** attempt
            time.sleep(min(wait, 30))
        raise AssertionError("unreachable")

    def _paged(self, path: str, params: dict) -> list:
        url = f"{self.api}{path}?{urllib.parse.urlencode(params)}"
        items: list = []
        while url:
            page, headers = self._request("GET", url)
            items.extend(page)
            m = NEXT_RE.search(headers.get("Link", "") or headers.get("link", ""))
            url = m.group(1) if m else None
        return items

    # issues

    def get_issue(self, number: int) -> dict:
        data, _ = self._request("GET", f"/repos/{self.repo}/issues/{int(number)}")
        return data

    def list_issues(self, label: str, state: str = "open", creator: str | None = None,
                    since: str | None = None) -> list[dict]:
        params = {"labels": label, "state": state, "per_page": 100}
        if creator:
            params["creator"] = creator
        if since:
            params["since"] = since
        issues = self._paged(f"/repos/{self.repo}/issues", params)
        return [i for i in issues if "pull_request" not in i]

    def comments(self, number: int, since: str | None = None) -> list[dict]:
        params = {"per_page": 100}
        if since:
            params["since"] = since
        return self._paged(f"/repos/{self.repo}/issues/{int(number)}/comments", params)

    def comment(self, number: int, body: str) -> dict:
        data, _ = self._request("POST", f"/repos/{self.repo}/issues/{int(number)}/comments",
                                {"body": body})
        return data

    def close_issue(self, number: int, reason: str = "completed") -> None:
        self._request("PATCH", f"/repos/{self.repo}/issues/{int(number)}",
                      {"state": "closed", "state_reason": reason})
