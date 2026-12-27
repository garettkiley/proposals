#!/usr/bin/env python3
"""Copy published pitch decks into this GitHub Pages site and rewrite branded URLs.

Reads the live GitHub Pages sites (not a working tree), copies every published
asset, then rewrites github.io deck URLs to proposal.royalauthoritygames.com.
Original source repositories are never modified.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE_ORIGIN = "https://proposal.royalauthoritygames.com"
USER_AGENT = "royal-authority-proposals-sync/1.0"

DECKS = [
    {
        "slug": "terraria",
        "repo": "garettkiley/terraria-tcg-pitch-deck",
        "published": "https://garettkiley.github.io/terraria-tcg-pitch-deck/",
        "ip_name": "Terraria",
        "og_image": "assets/og-terraria-tcg.jpg",
        "logo": "assets/terraria-logo.png",
        "og_title": "Terraria: Trading Card Game Proposal",
        "og_description": "A Terraria Trading Card Game concept proposal prepared for Re-Logic and Bits + Pixels.",
    },
    {
        "slug": "valheim",
        "repo": "garettkiley/valheim-tcg-pitch-deck",
        "published": "https://garettkiley.github.io/valheim-tcg-pitch-deck/",
        "ip_name": "Valheim",
        "og_image": "assets/og-valheim-tcg.jpg",
        "logo": "assets/official/logo-valheim.png",
        "og_title": "Valheim: Trading Card Game Proposal",
        "og_description": "A Valheim Trading Card Game concept proposal prepared for Iron Gate Studio and Coffee Stain Publishing.",
    },
    {
        "slug": "slay-the-spire",
        "repo": "garettkiley/slay-the-spire-tcg-pitch-deck",
        "published": "https://garettkiley.github.io/slay-the-spire-tcg-pitch-deck/",
        "ip_name": "Slay the Spire",
        "og_image": "assets/og-slay-the-spire-tcg.jpg",
        "logo": "assets/official/logo-slay-the-spire.png",
        "og_title": "Slay the Spire: Trading Card Game Proposal",
        "og_description": "A Slay the Spire Trading Card Game concept proposal prepared for Mega Crit.",
    },
    {
        "slug": "neon-odyssey",
        "repo": "garettkiley/neon-odyssey-tcg-pitch-deck",
        "published": "https://garettkiley.github.io/neon-odyssey-tcg-pitch-deck/",
        "ip_name": "Neon Odyssey",
        "og_image": "assets/og-neon-odyssey-tcg.jpg",
        "logo": "assets/official/logo-neon-odyssey.png",
        "og_title": "Neon Odyssey: Trading Card Game Proposal",
        "og_description": "A Neon Odyssey Trading Card Game concept proposal prepared for Avantris Entertainment.",
    },
]

SKIP_NAMES = {
    ".git",
    ".github",
    ".gitignore",
    "README.md",
    "readme.md",
    "scripts",
    "_src",
    "qa_renders",
    "qa-renders",
    ".DS_Store",
}

TEXT_SUFFIXES = {".html", ".htm", ".css", ".js", ".json", ".svg", ".txt", ".xml", ".webmanifest"}

GITHUB_HOST_RE = re.compile(
    r"https?://(?:www\.)?garettkiley\.github\.io/",
    re.IGNORECASE,
)


def run(cmd: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def fetch_json(url: str) -> dict | list | None:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None


def pages_source(repo: str) -> tuple[str, str]:
    """Return (branch, path) for the published GitHub Pages source."""
    info = fetch_json(f"https://api.github.com/repos/{repo}/pages")
    if isinstance(info, dict) and info.get("source"):
        source = info["source"]
        branch = source.get("branch") or "main"
        path = source.get("path") or "/"
        return branch, path
    return "main", "/"


def published_fingerprint(url: str) -> dict:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        headers = {k.lower(): v for k, v in resp.headers.items()}
        return {
            "status": resp.status,
            "etag": headers.get("etag"),
            "last_modified": headers.get("last-modified"),
            "content_length": headers.get("content-length"),
        }


def clone_published_tree(repo: str, dest: Path) -> dict:
    branch, pages_path = pages_source(repo)
    clone_dir = dest / "repo"
    run(
        [
            "git",
            "clone",
            "--depth",
            "1",
            "--branch",
            branch,
            f"https://github.com/{repo}.git",
            str(clone_dir),
        ]
    )
    sha = run(["git", "rev-parse", "HEAD"], cwd=clone_dir)
    source_root = clone_dir if pages_path in ("/", "") else clone_dir / pages_path.lstrip("/")
    if not source_root.is_dir():
        raise RuntimeError(f"{repo} Pages path {pages_path!r} is missing")
    return {"branch": branch, "pages_path": pages_path, "sha": sha, "source_root": source_root}


def should_skip(path: Path, root: Path) -> bool:
    rel_parts = path.relative_to(root).parts
    return any(part in SKIP_NAMES or part.startswith(".git") for part in rel_parts)


def copy_site_files(source_root: Path, dest: Path) -> int:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    copied = 0
    for dirpath, dirnames, filenames in os.walk(source_root):
        current = Path(dirpath)
        dirnames[:] = [name for name in dirnames if name not in SKIP_NAMES and not name.startswith(".git")]
        rel_dir = current.relative_to(source_root)
        target_dir = dest / rel_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        for name in filenames:
            src = current / name
            if should_skip(src, source_root):
                continue
            shutil.copy2(src, target_dir / name)
            copied += 1
    return copied


def deck_url_map() -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for deck in DECKS:
        repo_name = deck["repo"].split("/", 1)[1]
        branded = f"{SITE_ORIGIN}/{deck['slug']}/"
        old_base = f"https://garettkiley.github.io/{repo_name}"
        pairs.extend(
            [
                (old_base + "/", branded),
                (old_base, branded.rstrip("/")),
                (old_base.replace("https://", "http://") + "/", branded),
                (old_base.replace("https://", "http://"), branded.rstrip("/")),
            ]
        )
    pairs.sort(key=lambda item: len(item[0]), reverse=True)
    return pairs


def rewrite_text(text: str) -> str:
    for old, new in deck_url_map():
        text = text.replace(old, new)
    return text


def rewrite_tree(deck_dir: Path) -> int:
    changed = 0
    for path in deck_dir.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        original = path.read_text(encoding="utf-8")
        updated = rewrite_text(original)
        if updated != original:
            path.write_text(updated, encoding="utf-8")
            changed += 1
    return changed


def validate_share_description(slug: str, description: str) -> None:
    lowered = description.lower()
    if "concept proposal" not in lowered:
        raise RuntimeError(f"{slug} share description must say concept proposal: {description}")
    if "official" in lowered:
        raise RuntimeError(f"{slug} share description must not call the proposal official: {description}")


def ensure_meta(html: str, attr: str, key: str, value: str) -> str:
    pattern = re.compile(
        rf'<meta\s+[^>]*{attr}=["\']{re.escape(key)}["\'][^>]*>',
        re.IGNORECASE,
    )
    tag = f'<meta {attr}="{key}" content="{value}">'
    if pattern.search(html):
        return pattern.sub(tag, html, count=1)
    return html.replace("</title>", f"</title>\n{tag}", 1)


def ensure_link(html: str, rel: str, href: str) -> str:
    pattern = re.compile(rf'<link\s+[^>]*rel=["\']{re.escape(rel)}["\'][^>]*>', re.IGNORECASE)
    tag = f'<link rel="{rel}" href="{href}">'
    if pattern.search(html):
        return pattern.sub(tag, html, count=1)
    return html.replace("</title>", f"</title>\n{tag}", 1)


def make_terraria_og(deck_dir: Path) -> None:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    out = deck_dir / "assets" / "og-terraria-tcg.jpg"
    logo_path = deck_dir / "assets" / "terraria-logo.png"
    canvas = Image.new("RGB", (1200, 630), "#10240f")
    draw = ImageDraw.Draw(canvas)
    for y in range(630):
        shade = int(16 + (y / 630) * 28)
        draw.line([(0, y), (1200, y)], fill=(shade, 36 + shade // 3, 18))
    draw.rectangle([28, 28, 1172, 602], outline="#d4b15a", width=4)
    if logo_path.exists():
        logo = Image.open(logo_path).convert("RGBA")
        max_w, max_h = 820, 280
        scale = min(max_w / logo.width, max_h / logo.height)
        logo = logo.resize((int(logo.width * scale), int(logo.height * scale)), Image.Resampling.NEAREST)
        shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sx = (1200 - logo.width) // 2
        sy = 150
        shadow.paste((0, 0, 0, 140), (sx + 8, sy + 10, sx + logo.width + 8, sy + logo.height + 10))
        shadow = shadow.filter(ImageFilter.GaussianBlur(10))
        canvas = canvas.convert("RGBA")
        canvas.alpha_composite(shadow)
        canvas.alpha_composite(logo, (sx, sy))
        canvas = canvas.convert("RGB")
        draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
    except OSError:
        font = ImageFont.load_default()
    label = "TRADING CARD GAME PROPOSAL"
    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    draw.rounded_rectangle(
        [(1200 - tw) / 2 - 28, 470, (1200 + tw) / 2 + 28, 530],
        radius=24,
        outline="#e6c56a",
        width=3,
    )
    draw.text(((1200 - tw) / 2, 484), label, fill="#f4e3a8", font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, "JPEG", quality=90, optimize=True)


def ensure_sharing_tags(deck: dict, deck_dir: Path) -> None:
    validate_share_description(deck["slug"], deck["og_description"])
    index = deck_dir / "index.html"
    html = index.read_text(encoding="utf-8")
    branded = f"{SITE_ORIGIN}/{deck['slug']}/"
    og_image_rel = deck["og_image"]
    og_image_path = deck_dir / og_image_rel
    if deck["slug"] == "terraria" and not og_image_path.exists():
        make_terraria_og(deck_dir)
    og_image = f"{branded}{og_image_rel}?v=1"
    html = rewrite_text(html)
    html = ensure_link(html, "canonical", branded)
    html = ensure_meta(html, "property", "og:type", "website")
    html = ensure_meta(html, "property", "og:url", branded)
    html = ensure_meta(html, "property", "og:title", deck["og_title"])
    html = ensure_meta(html, "property", "og:description", deck["og_description"])
    html = ensure_meta(html, "property", "og:image", og_image)
    html = ensure_meta(html, "property", "og:image:width", "1200")
    html = ensure_meta(html, "property", "og:image:height", "630")
    html = ensure_meta(html, "name", "twitter:card", "summary_large_image")
    html = ensure_meta(html, "name", "twitter:title", deck["og_title"])
    html = ensure_meta(html, "name", "twitter:description", deck["og_description"])
    html = ensure_meta(html, "name", "twitter:image", og_image)
    for attr, key in (("property", "og:description"), ("name", "twitter:description")):
        match = re.search(
            rf'<meta\s+[^>]*{attr}=["\']{re.escape(key)}["\'][^>]*content=["\']([^"\']+)["\']',
            html,
            re.IGNORECASE,
        )
        if not match:
            raise RuntimeError(f"{deck['slug']} is missing {key} after sync")
        validate_share_description(deck["slug"], match.group(1))
    # Keep IP favicons on the branded host; never fall back to a publisher logo.
    if deck["slug"] != "terraria":
        icon_match = re.search(r'<link rel="icon" href="([^"]+)"', html)
        if icon_match:
            href = icon_match.group(1)
            if href.startswith("http"):
                href = rewrite_text(href)
            elif not href.startswith("/"):
                href = branded + href.lstrip("./")
            html = re.sub(r'<link rel="icon" href="[^"]+"', f'<link rel="icon" href="{href}"', html, count=1)
            html = re.sub(
                r'<link rel="apple-touch-icon" href="[^"]+"',
                f'<link rel="apple-touch-icon" href="{href}"',
                html,
                count=1,
            )
    index.write_text(html, encoding="utf-8")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_manifest(records: list[dict]) -> None:
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "site": SITE_ORIGIN,
        "decks": records,
    }
    path = ROOT / ".sync-manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def sync_deck(deck: dict, work: Path) -> dict:
    published = published_fingerprint(deck["published"])
    if published["status"] != 200:
        raise RuntimeError(f"{deck['published']} returned {published['status']}")
    cloned = clone_published_tree(deck["repo"], work / deck["slug"])
    dest = ROOT / deck["slug"]
    copied = copy_site_files(cloned["source_root"], dest)
    rewritten = rewrite_tree(dest)
    ensure_sharing_tags(deck, dest)
    leftover = []
    for path in dest.rglob("*"):
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
            text = path.read_text(encoding="utf-8", errors="ignore")
            if GITHUB_HOST_RE.search(text) and any(
                deck_other["repo"].split("/", 1)[1] in text for deck_other in DECKS
            ):
                leftover.append(str(path.relative_to(ROOT)))
    if leftover:
        raise RuntimeError(f"GitHub Pages URLs remain in {deck['slug']}: {leftover}")
    index = dest / "index.html"
    return {
        "slug": deck["slug"],
        "repo": deck["repo"],
        "published": deck["published"],
        "pages_branch": cloned["branch"],
        "pages_path": cloned["pages_path"],
        "source_sha": cloned["sha"],
        "published_etag": published["etag"],
        "published_last_modified": published["last_modified"],
        "files_copied": copied,
        "text_files_rewritten": rewritten,
        "index_sha256": file_sha256(index),
        "og_image": f"{SITE_ORIGIN}/{deck['slug']}/{deck['og_image']}",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=[deck["slug"] for deck in DECKS], action="append")
    args = parser.parse_args()
    selected = [deck for deck in DECKS if not args.only or deck["slug"] in args.only]
    records = []
    with tempfile.TemporaryDirectory(prefix="proposal-sync-") as tmp:
        work = Path(tmp)
        for deck in selected:
            print(f"Syncing {deck['slug']} from {deck['published']}", flush=True)
            records.append(sync_deck(deck, work))
    if not args.only:
        write_manifest(records)
    else:
        existing = {}
        manifest_path = ROOT / ".sync-manifest.json"
        if manifest_path.exists():
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        by_slug = {item["slug"]: item for item in existing.get("decks", [])}
        for record in records:
            by_slug[record["slug"]] = record
        write_manifest([by_slug[deck["slug"]] for deck in DECKS if deck["slug"] in by_slug])
    print(json.dumps(records, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
