import re
from urllib.parse import urlparse, quote

import requests

from contextvars import ContextVar

# A request-scoped token prevents users from sharing a server-wide GitHub credential.
_active_github_token: ContextVar[str | None] = ContextVar("active_github_token", default=None)

def set_request_github_token(token: str):
    return _active_github_token.set(token)

def reset_request_github_token(marker):
    _active_github_token.reset(marker)

def github_authorization_header() -> str:
    token = _active_github_token.get()
    if not token:
        raise ValueError("Authenticated GitHub access is required")
    return f"Bearer {token}"


GITHUB_API_URL = "https://api.github.com"

# GitHub owner names: alphanumerics and single hyphens. Repository names also
# allow dots and underscores. Anything else (notably "." / ".." segments or
# percent-encoded separators) is rejected so a crafted URL can never traverse
# to a different GitHub API endpoint with the user's token.
_OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
_REPO_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
MAX_FILE_BYTES = 512_000


def _validate_owner_repo(owner: str, repo: str) -> tuple[str, str]:
    owner = (owner or "").strip()
    repo = (repo or "").strip()
    if repo.lower().endswith(".git"):
        repo = repo[:-4]
    if not _OWNER_RE.match(owner) or not _REPO_RE.match(repo) or repo in {".", ".."}:
        raise ValueError("Invalid GitHub owner or repository name")
    return owner, repo


def _validate_repo_path(path: str) -> str:
    """Return a safe repository-relative path or raise ValueError."""
    cleaned = (path or "").strip().replace("\\", "/")
    if not cleaned or cleaned.startswith("/") or "\x00" in cleaned:
        raise ValueError("Invalid repository file path")
    segments = cleaned.split("/")
    if any(segment in {"", ".", ".."} for segment in segments):
        raise ValueError("Invalid repository file path")
    return "/".join(quote(segment, safe="") for segment in segments)


def _parse_github_url(url: str):
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in {"https", "http"}:
        raise ValueError("URL must be a GitHub URL")
    if parsed.hostname not in {"github.com", "www.github.com"}:
        raise ValueError("URL must be a GitHub URL")
    if parsed.username or parsed.password or parsed.port:
        raise ValueError("URL must be a GitHub URL")
    return parsed



def parse_pr_url(pr_url: str):
    """
    Extract owner, repository name and pull request number
    from a GitHub pull request URL.
    """

    parsed_url = _parse_github_url(pr_url)

    match = re.match(
        r"^/([^/]+)/([^/]+)/pull/(\d+)/?$",
        parsed_url.path
    )

    if not match:
        raise ValueError(
            "Invalid GitHub pull request URL. "
            "Expected: https://github.com/owner/repo/pull/123"
        )

    owner, repo = _validate_owner_repo(match.group(1), match.group(2))
    pr_number = int(match.group(3))
    if pr_number < 1:
        raise ValueError("Invalid GitHub pull request URL")

    return {
        "owner": owner,
        "repo": repo,
        "pr_number": pr_number
    }


def parse_repo_url(repo_url: str):
    """
    Extract owner and repository name
    from a GitHub repository URL.
    """

    parsed_url = _parse_github_url(repo_url)

    match = re.match(
        r"^/([^/]+)/([^/]+)/?$",
        parsed_url.path
    )

    if not match:
        raise ValueError(
            "Invalid GitHub repository URL. "
            "Expected: https://github.com/owner/repository"
        )

    owner, repo = _validate_owner_repo(match.group(1), match.group(2))

    return {
        "owner": owner,
        "repo": repo
    }


def get_repository(owner: str, repo: str):
    """
    Fetch repository information from GitHub.
    """

    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{quote(owner, safe='')}/{quote(repo, safe='')}"
    )

    headers = {
        "Authorization": github_authorization_header(),
        "Accept": "application/vnd.github+json"
    }

    response = requests.get(
        url,
        headers=headers, timeout=20
    )

    if response.status_code == 401:
        raise ValueError(
            "GitHub authentication failed. Check your token."
        )

    if response.status_code == 403:
        raise ValueError(
            "GitHub denied the request. "
            "Check token permissions or rate limits."
        )

    if response.status_code == 404:
        raise ValueError(
            f"Repository {owner}/{repo} was not found. "
            "Check that it exists and your token has access."
        )

    if response.status_code != 200:
        raise ValueError(
            f"GitHub API request failed: {response.status_code}"
        )

    return response.json()


def get_repository_tree(
    owner: str,
    repo: str,
    branch: str | None = None
):
    """
    Fetch the complete repository file tree.
    """

    if branch is None:
        repository = get_repository(
            owner,
            repo
        )

        branch = repository["default_branch"]

    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{quote(owner, safe='')}/{quote(repo, safe='')}/git/trees/{quote(branch, safe='')}"
    )

    params = {
        "recursive": "1"
    }

    headers = {
        "Authorization": github_authorization_header(),
        "Accept": "application/vnd.github+json"
    }

    response = requests.get(
        url,
        headers=headers,
        params=params, timeout=20
    )

    if response.status_code == 401:
        raise ValueError(
            "GitHub authentication failed. Check your token."
        )

    if response.status_code == 403:
        raise ValueError(
            "GitHub denied the request. "
            "Check token permissions or rate limits."
        )

    if response.status_code == 404:
        raise ValueError(
            f"Repository tree for {owner}/{repo} "
            f"could not be found."
        )

    if response.status_code != 200:
        raise ValueError(
            f"GitHub API request failed: {response.status_code}"
        )

    return response.json()


def read_file(
    owner: str,
    repo: str,
    path: str,
    branch: str | None = None
):
    """
    Read the contents of a file from a GitHub repository.
    """

    if branch is None:
        repository = get_repository(
            owner,
            repo
        )

        branch = repository["default_branch"]

    encoded_path = _validate_repo_path(path)

    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{quote(owner, safe='')}/{quote(repo, safe='')}/contents/{encoded_path}"
    )

    params = {
        "ref": branch
    }

    headers = {
        "Authorization": github_authorization_header(),
        "Accept": "application/vnd.github+json"
    }

    response = requests.get(
        url,
        headers=headers,
        params=params, timeout=20
    )

    if response.status_code == 401:
        raise ValueError(
            "GitHub authentication failed. Check your token."
        )

    if response.status_code == 403:
        raise ValueError(
            "GitHub denied the request. "
            "Check token permissions or rate limits."
        )

    if response.status_code == 404:
        raise ValueError(
            f"File '{path}' was not found "
            f"in {owner}/{repo}."
        )

    if response.status_code != 200:
        raise ValueError(
            f"GitHub API request failed: {response.status_code}"
        )

    data = response.json()
    if not isinstance(data, dict):
        raise ValueError(f"'{path}' is not a file.")
    if int(data.get("size") or 0) > MAX_FILE_BYTES:
        raise ValueError(f"'{path}' is too large to analyse safely.")

    if data.get("type") != "file":
        raise ValueError(
            f"'{path}' is not a file."
        )

    if data.get("encoding") != "base64":
        raise ValueError(
            f"GitHub returned an unsupported encoding "
            f"for '{path}'."
        )

    import base64

    content = base64.b64decode(
        data["content"]
    ).decode("utf-8", errors="replace")

    return {
        "path": data["path"],
        "size": data.get("size", 0),
        "content": content
    }


def search_code(
    owner: str,
    repo: str,
    query: str
):
    """
    Search for code inside a GitHub repository.
    """

    url = f"{GITHUB_API_URL}/search/code"

    safe_query = re.sub(r"\b(?:repo|org|user|path|extension|language|filename|in|is|type):\S+", " ", str(query))
    safe_query = " ".join(safe_query.split())[:200]
    if not safe_query:
        raise ValueError("Search query cannot be empty.")
    owner, repo = _validate_owner_repo(owner, repo)
    search_query = f"{safe_query} repo:{owner}/{repo}"

    params = {
        "q": search_query,
        "per_page": 20
    }

    headers = {
        "Authorization": github_authorization_header(),
        "Accept": "application/vnd.github+json"
    }

    response = requests.get(
        url,
        headers=headers,
        params=params, timeout=20
    )

    if response.status_code == 401:
        raise ValueError(
            "GitHub authentication failed. Check your token."
        )

    if response.status_code == 403:
        raise ValueError(
            "GitHub denied the request. "
            "Check token permissions or search rate limits."
        )

    if response.status_code == 422:
        raise ValueError(
            "GitHub rejected the search query."
        )

    if response.status_code != 200:
        raise ValueError(
            f"GitHub API request failed: {response.status_code}"
        )

    data = response.json()

    results = []

    for item in data.get("items", []):
        results.append({
            "name": item["name"],
            "path": item["path"],
            "sha": item["sha"],
            "url": item["html_url"]
        })

    return {
        "total_count": data.get("total_count", 0),
        "results": results
    }





def get_pr(owner: str, repo: str, pr_number: int):
    """
    Fetch basic pull request information from GitHub.
    """

    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{quote(owner, safe='')}/{quote(repo, safe='')}/pulls/{int(pr_number)}"
    )

    headers = {
        "Authorization": github_authorization_header(),
        "Accept": "application/vnd.github+json"
    }

    response = requests.get(url, headers=headers, timeout=20)

    if response.status_code == 401:
        raise ValueError(
            "GitHub authentication failed. Check your token."
        )

    if response.status_code == 403:
        raise ValueError(
            "GitHub denied the request. "
            "Check token permissions or rate limits."
        )

    if response.status_code == 404:
        raise ValueError(
            f"GitHub could not find PR #{pr_number} "
            f"in {owner}/{repo}. "
            "Check that the repository and PR exist "
            "and that your token has access."
        )

    if response.status_code != 200:
        raise ValueError(
            f"GitHub API request failed: {response.status_code}"
        )

    return response.json()


def get_pr_files(owner: str, repo: str, pr_number: int):
    """
    Fetch the files changed in a pull request.

    GitHub paginates this endpoint (30 files by default), so page through it
    explicitly; otherwise large PRs were silently reviewed only in part.
    """
    owner, repo = _validate_owner_repo(owner, repo)
    url = (
        f"{GITHUB_API_URL}/repos/"
        f"{quote(owner, safe='')}/{quote(repo, safe='')}/pulls/{int(pr_number)}/files"
    )
    headers = {
        "Authorization": github_authorization_header(),
        "Accept": "application/vnd.github+json"
    }
    files = []
    for page in range(1, 11):  # at most 1000 changed files
        response = requests.get(
            url, headers=headers, timeout=20,
            params={"per_page": 100, "page": page},
        )
        if response.status_code == 401:
            raise ValueError("GitHub authentication failed. Check your token.")
        if response.status_code == 403:
            raise ValueError(
                "GitHub denied the request. "
                "Check token permissions or rate limits."
            )
        if response.status_code == 404:
            raise ValueError(
                f"GitHub could not find PR #{pr_number} in {owner}/{repo}."
            )
        if response.status_code != 200:
            raise ValueError(f"GitHub API request failed: {response.status_code}")
        batch = response.json()
        if not isinstance(batch, list) or not batch:
            break
        files.extend(batch)
        if len(batch) < 100:
            break
    return files
