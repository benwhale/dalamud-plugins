#!/usr/bin/env python3
"""Rebuilds repo.json (the file Dalamud reads) from each plugin's latest GitHub release.

The plugin source repositories can be private. Everything friends need is copied into this
(public) repository, so Dalamud never has to reach the source:

For every repository in plugins.json:
  1. find its latest release and the latest.zip attached to it,
  2. copy that zip to plugins/<repo-name>/latest.zip here, and the plugin's icon to
     plugins/<repo-name>/icon.png,
  3. read the plugin manifest packed inside the zip (written by DalamudPackager at build time,
     so the version and API level always match what was actually built),
  4. add download links (to the copy here), the release date and the release notes.

If a repository has no release yet, or can't be read this time, its previous entry in repo.json
(and its copied files) are kept, so a hiccup never removes a plugin from your friends' lists.

Only the Python standard library is used. Set PLUGIN_REPOS_TOKEN to a token that can read the
plugin repositories (needed once they're private). GITHUB_TOKEN is used if it isn't set.
"""
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
import zipfile
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGINS_FILE = os.path.join(ROOT, "plugins.json")
REPO_FILE = os.path.join(ROOT, "repo.json")
TOKEN = os.environ.get("PLUGIN_REPOS_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
THIS_REPO = os.environ.get("GITHUB_REPOSITORY", "benwhale/dalamud-plugins")
RAW = f"https://raw.githubusercontent.com/{THIS_REPO}/main"


def get(url, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "dalamud-plugins-updater"})
    if TOKEN and url.startswith("https://api.github.com/"):
        # Unredirected: asset downloads redirect to storage that rejects a second Authorization.
        req.add_unredirected_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def write_if_changed(path, data):
    if os.path.exists(path) and open(path, "rb").read() == data:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(data)


def copy_icon(repo, url, dest):
    """Copies an image from the source repository (raw.githubusercontent.com/<repo>/<ref>/<path>)
    into this repository and returns its public URL here; anything else is returned unchanged."""
    m = re.match(rf"https://raw\.githubusercontent\.com/{re.escape(repo)}/([^/]+)/(.+)$", url or "", re.I)
    if not m:
        return url
    ref, path = m.groups()
    try:
        data = get(f"https://api.github.com/repos/{repo}/contents/{path}?ref={ref}",
                   accept="application/vnd.github.raw")
    except Exception as e:
        print(f"  {repo}: couldn't copy {path} ({e})")
        return f"{RAW}/{os.path.relpath(dest, ROOT)}" if os.path.exists(dest) else url
    write_if_changed(dest, data)
    return f"{RAW}/{os.path.relpath(dest, ROOT)}"


def entry_for(repo):
    """The repo.json entry for one plugin repository, or None if it has no usable release."""
    try:
        release = json.loads(get(f"https://api.github.com/repos/{repo}/releases/latest"))
    except urllib.error.HTTPError as e:
        print(f"  {repo}: no release yet, or the token can't read it ({e.code})")
        return None

    asset = next((a for a in release.get("assets", []) if a["name"] == "latest.zip"), None)
    if asset is None:
        print(f"  {repo}: latest release {release.get('tag_name')} has no latest.zip")
        return None

    # The API asset URL works for private repositories too (browser_download_url doesn't).
    data = get(asset["url"], accept="application/octet-stream")
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        manifest = None
        for name in zf.namelist():
            if name.endswith(".json") and "/" not in name and not name.endswith(".deps.json"):
                candidate = json.loads(zf.read(name).decode("utf-8-sig"))
                if isinstance(candidate, dict) and "InternalName" in candidate:
                    manifest = candidate
                    break
    if manifest is None:
        print(f"  {repo}: no plugin manifest inside latest.zip")
        return None

    folder = os.path.join(ROOT, "plugins", repo.split("/")[-1])
    write_if_changed(os.path.join(folder, "latest.zip"), data)
    link = f"{RAW}/plugins/{repo.split('/')[-1]}/latest.zip"

    published = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
    entry = dict(manifest)
    entry.update({
        # The source may be private, so point friends at this repository instead.
        "RepoUrl": f"https://github.com/{THIS_REPO}",
        "IconUrl": copy_icon(repo, manifest.get("IconUrl"), os.path.join(folder, "icon.png")),
        "DownloadLinkInstall": link,
        "DownloadLinkUpdate": link,
        "DownloadLinkTesting": link,
        "IsHide": False,
        "IsTestingExclusive": False,
        "LastUpdate": int(published.timestamp()),
        # Kept at 0 on purpose: real counts change constantly and would mean a commit every run.
        "DownloadCount": 0,
    })
    if not entry["IconUrl"]:
        del entry["IconUrl"]
    entry.pop("ImageUrls", None)  # would point at the (possibly private) source repository
    notes = (release.get("body") or "").strip()
    if notes and not entry.get("Changelog"):
        entry["Changelog"] = notes
    print(f"  {repo}: {entry.get('Name')} {entry.get('AssemblyVersion')} (API {entry.get('DalamudApiLevel')})")
    return entry


def repo_name_of(entry):
    """Which plugins/<name>/ folder an existing repo.json entry belongs to."""
    m = re.search(r"/plugins/([^/]+)/latest\.zip$", entry.get("DownloadLinkInstall", ""))
    if m:
        return m.group(1).lower()
    # Entries from before the zips were copied here linked to the source repository.
    return entry.get("RepoUrl", "").rstrip("/").split("/")[-1].lower()


def main():
    repos = json.load(open(PLUGINS_FILE))
    try:
        previous = {repo_name_of(e): e for e in json.load(open(REPO_FILE))}
    except (FileNotFoundError, json.JSONDecodeError):
        previous = {}

    entries = []
    for repo in repos:
        try:
            entry = entry_for(repo)
        except Exception as e:  # network trouble, bad zip...: keep what we had
            print(f"  {repo}: couldn't read the release ({e})")
            entry = None
        if entry is None:
            old = previous.get(repo.split("/")[-1].lower())
            if old:
                print(f"  {repo}: keeping the previous entry")
                entries.append(old)
            continue
        entries.append(entry)

    entries.sort(key=lambda e: e.get("Name", "").lower())
    new_text = json.dumps(entries, indent=2, ensure_ascii=False) + "\n"
    old_text = open(REPO_FILE).read() if os.path.exists(REPO_FILE) else ""
    if new_text != old_text:
        open(REPO_FILE, "w").write(new_text)
        print(f"repo.json updated ({len(entries)} plugins)")
    else:
        print("repo.json unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
