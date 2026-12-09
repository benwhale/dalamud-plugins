#!/usr/bin/env python3
"""Rebuilds repo.json (the file Dalamud reads) from each plugin's latest GitHub release.

For every repository in plugins.json:
  1. find its latest release and the latest.zip attached to it,
  2. read the plugin manifest packed inside that zip (written by DalamudPackager at build time,
     so the version and API level always match what was actually built),
  3. add the download links, release date and release notes.

If a repository has no release yet, or can't be read this time, its previous entry in repo.json
is kept, so a hiccup never removes a plugin from your friends' lists.

Only the Python standard library is used. Set GITHUB_TOKEN to avoid API rate limits.
"""
import io
import json
import os
import sys
import urllib.error
import urllib.request
import zipfile
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGINS_FILE = os.path.join(ROOT, "plugins.json")
REPO_FILE = os.path.join(ROOT, "repo.json")
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def get(url, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "dalamud-plugins-updater"})
    if TOKEN and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def entry_for(repo):
    """The repo.json entry for one plugin repository, or None if it has no usable release."""
    try:
        release = json.loads(get(f"https://api.github.com/repos/{repo}/releases/latest"))
    except urllib.error.HTTPError as e:
        print(f"  {repo}: no release yet ({e.code})")
        return None

    asset = next((a for a in release.get("assets", []) if a["name"] == "latest.zip"), None)
    if asset is None:
        print(f"  {repo}: latest release {release.get('tag_name')} has no latest.zip")
        return None

    data = get(asset["browser_download_url"], accept="application/octet-stream")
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

    link = asset["browser_download_url"]
    published = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
    entry = dict(manifest)
    entry.update({
        "RepoUrl": manifest.get("RepoUrl") or f"https://github.com/{repo}",
        "DownloadLinkInstall": link,
        "DownloadLinkUpdate": link,
        "DownloadLinkTesting": link,
        "IsHide": False,
        "IsTestingExclusive": False,
        "LastUpdate": int(published.timestamp()),
        # Kept at 0 on purpose: real counts change constantly and would mean a commit every run.
        "DownloadCount": 0,
    })
    notes = (release.get("body") or "").strip()
    if notes and not entry.get("Changelog"):
        entry["Changelog"] = notes
    print(f"  {repo}: {entry.get('Name')} {entry.get('AssemblyVersion')} (API {entry.get('DalamudApiLevel')})")
    return entry


def main():
    repos = json.load(open(PLUGINS_FILE))
    try:
        previous = {e.get("RepoUrl", "").lower(): e for e in json.load(open(REPO_FILE))}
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
            old = previous.get(f"https://github.com/{repo}".lower())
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
