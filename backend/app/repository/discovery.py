IGNORED_DIRECTORIES = {
    ".git/",
    "node_modules/",
    "dist/",
    "build/",
    "coverage/",
    "vendor/",
    "__pycache__/",
}


IGNORED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
}


ALLOWED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".c",
    ".cpp",
    ".h",
    ".hpp",
    ".cs",
    ".go",
    ".rs",
    ".php",
    ".rb",
    ".swift",
    ".kt",
    ".kts",
    ".html",
    ".css",
    ".scss",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".md",
}


def discover_files(tree):
    """
    Convert the GitHub repository tree into
    a clean list of useful files.
    """

    discovered_files = []

    for item in tree:

        if item["type"] != "blob":
            continue

        path = item["path"]

        if should_ignore_file(path):
            continue

        discovered_files.append({
            "path": path,
            "sha": item.get("sha"),
            "size": item.get("size", 0)
        })

    return discovered_files


def should_ignore_file(path):
    """
    Decide whether a repository file should
    be excluded from AI analysis.
    """

    path_lower = path.lower().replace("\\", "/")

    # Ignored directories apply at any depth, not only at the repo root
    # (nested node_modules/ previously flooded discovery and search).
    segments = path_lower.split("/")
    ignored_names = {name.rstrip("/") for name in IGNORED_DIRECTORIES}
    if any(segment in ignored_names for segment in segments[:-1]):
        return True

    filename = segments[-1]

    if filename in IGNORED_FILES:
        return True

    if filename.startswith(".env"):
        return True

    # Never send credential material to an AI provider.
    if filename in {"id_rsa", "id_ed25519", "id_ecdsa", ".npmrc", ".pypirc",
                    "credentials", "credentials.json", ".git-credentials"}:
        return True
    if filename.startswith(("service-account", "service_account")) and filename.endswith(".json"):
        return True
    if ".aws/" in path_lower or ".ssh/" in path_lower or ".gnupg/" in path_lower:
        return True

    if "." not in filename:
        return False

    extension = "." + filename.rsplit(".", 1)[1]

    if extension not in ALLOWED_EXTENSIONS:
        return True

    return False