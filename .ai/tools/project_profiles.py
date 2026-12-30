"""Bounded, read-only hints from project files. Only fixed labels leave the scanner."""
import json
import os
import re
import stat
import tomllib
from contextlib import ExitStack, suppress
from html.parser import HTMLParser
from itertools import islice
from pathlib import Path

from feedback import directory, read_file, file_info

DEPENDENCIES = {
    "web": {"react-dom", "next", "vue", "nuxt", "svelte", "@angular/core", "astro"},
    "game": {"phaser", "kaboom", "excalibur", "playcanvas"},
    "mobile": {"react-native", "expo", "@capacitor/android", "@capacitor/ios"},
    "backend": {"express", "fastify", "@nestjs/core", "koa", "hono"},
    "content": {"@astrojs/mdx", "@nuxt/content", "@11ty/eleventy", "ghost", "sanity"},
}
MARKERS = {
    "game": ("project.godot", "ProjectSettings/ProjectVersion.txt"),
    "mobile": ("app/src/main/AndroidManifest.xml", "android/app/src/main/AndroidManifest.xml",
               "ios/Runner/Info.plist"),
}
SUBROOTS = ("frontend", "backend", "client", "server", "web", "mobile", "api")
BACKEND = re.compile(r"\s*(django|flask|fastapi|starlette)(?=[\s\[<>=!~;@]|$)", re.I | re.A)
SKIP = {"node_modules", "docs", "documentation", "examples", "fixtures", "tests", "vendor"}


def _folder(parent, *parts):
    """Yield at most one directory, pinning each component without following links."""
    with ExitStack() as stack:
        try:
            for part in parts:
                parent = stack.enter_context(directory(parent, part))
        except OSError:
            return
        yield parent


def _names(folder, limit):
    # Skip oversized collections entirely rather than use filesystem iteration order.
    with suppress(OSError), os.scandir(folder) as entries:
        names = [entry.name for entry in islice(entries, limit + 1)]
        if len(names) <= limit:
            return sorted(names)
    return []


def _file(folder, name):
    with suppress(OSError):
        return stat.S_ISREG(file_info(folder, name).st_mode)
    return False


def _read(folder, name):
    with suppress(OSError, ValueError):
        return read_file(folder, name, limit=128 * 1024, prefix=name == "index.html")
    return ""


def _dependencies(folder):
    with suppress(ValueError, RecursionError):
        manifest = json.loads(_read(folder, "package.json"))
        deps = manifest.get("dependencies") if isinstance(manifest, dict) else None
        if isinstance(deps, dict):
            for profile, keys in DEPENDENCIES.items():
                for key in keys.intersection(deps):
                    if isinstance(deps[key], str) and deps[key].strip():
                        yield profile, f"package.json: {key}"

    files = {"requirements.txt": _read(folder, "requirements.txt").splitlines()}
    with suppress(ValueError, RecursionError, KeyError, TypeError):
        project = tomllib.loads(_read(folder, "pyproject.toml"))["project"]
        files["pyproject.toml"] = project["dependencies"]
    for name, requirements in files.items():
        if not isinstance(requirements, list):
            continue
        for dep in requirements:
            if isinstance(dep, str) and (match := BACKEND.match(dep)):
                yield "backend", f"{name}: {match[1].lower()}"

    # Recognize only the conventional Flutter SDK stanza under runtime dependencies.
    runtime = re.search(r"(?m)^dependencies: *\r?\n((?: .*\n)*)", _read(folder, "pubspec.yaml") + "\n")
    if runtime and re.search(r"(?m)^  flutter: *\r?\n +sdk: +flutter *\r?$", runtime[1]):
        yield "mobile", "pubspec.yaml: flutter"


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canvas = False
        self.inline = False
        self.sources = set()
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag == "canvas":
            self.canvas = True
        if tag == "script":
            attributes = dict(attrs)
            kind = (attributes.get("type") or "").strip().lower()
            if kind in ("", "module", "text/javascript", "application/javascript"):
                if "src" not in attributes:
                    self.inline = True
                else:
                    self.sources.add((attributes["src"] or "").removeprefix("./"))

    def handle_endtag(self, tag):
        if tag == "script":
            self.inline = False

    def handle_data(self, data):
        if self.inline:
            self.scripts.append(data)


def _browser(folder):
    html = _read(folder, "index.html")
    if not re.search(r"<(?:!doctype\s+html|html|body|main|canvas|script)\b", html, re.I):
        return
    yield "web", "index.html"
    page = _Page()
    try:
        page.feed(html)
    except (AssertionError, ValueError):
        return
    for name in ("index.html", "game.js", "main.js"):
        if name != "index.html" and name not in page.sources:
            continue
        code = "\n".join(page.scripts) if name == "index.html" else _read(folder, name)
        if re.search(r"\bnew\s+Phaser\.Game\s*\(", code):
            yield "game", f"{name}: Phaser.Game"
        if (page.canvas and "getContext(" in code
                and re.search(r"requestAnimationFrame\(\s*gameLoop\b", code)):
            yield "game", f"{name}: canvas gameLoop"


def _article(folder, name):
    file = Path(name)
    return (file.suffix.lower() in {".md", ".mdx"} and file.stem.lower() != "readme"
            and not name.startswith(".") and _file(folder, name))


def _signals(folder):
    yield from _dependencies(folder)
    yield from _browser(folder)
    with suppress(ValueError, RecursionError):
        extension = json.loads(_read(folder, "manifest.json"))
        if (isinstance(extension, dict) and extension.get("manifest_version") in (2, 3)
                and extension.get("name") and extension.get("version")):
            yield "web", "manifest.json: browser extension"
    for name in _names(folder, 512):
        if name.endswith(".uproject") and _file(folder, name):
            yield "game", "*.uproject"
    for profile, markers in MARKERS.items():
        for marker in markers:
            *parts, name = marker.split("/")
            for parent in _folder(folder, *parts):
                if _file(parent, name):
                    yield profile, marker

    for path in ("_posts", "posts", "blog", "content", "src/content/blog"):
        for parent in _folder(folder, *path.split("/")):
            for name in _names(parent, 512):
                if path == "content" and not name.startswith(".") and name.lower() not in SKIP:
                    for child in _folder(parent, name):
                        for item in _names(child, 128):
                            if _article(child, item):
                                yield "content", "content/*/*.md(x)"
                                break
                file = Path(name)
                if _article(parent, name):
                    yield "content", f"{path}/*{file.suffix.lower()}"


def _roots(root):
    yield root
    for name in SUBROOTS:
        yield from _folder(root, name)
    yield from _folder(root, "renderer")
    yield from _folder(root, "src", "renderer")
    for group in ("apps", "packages", "web/apps"):
        for parent in _folder(root, *group.split("/")):
            for name in _names(parent, 64):
                if not name.startswith(".") and name.lower() not in SKIP:
                    yield from _folder(parent, name)


def detect(root: Path) -> dict[str, list[str]]:
    """Return observed profiles only. Unsupported file APIs leave routing unchanged."""
    if os.name != "nt" and (not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY")
            or os.scandir not in os.supports_fd or not {os.open, os.stat} <= os.supports_dir_fd):
        return {}
    evidence: dict[str, set[str]] = {}
    for project in _folder(None, *root.absolute().parts):
        for folder in _roots(project):
            for profile, signal in _signals(folder):
                evidence.setdefault(profile, set()).add(signal)
    return {key: sorted(values) for key, values in sorted(evidence.items())}
