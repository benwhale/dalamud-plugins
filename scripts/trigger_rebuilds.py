#!/usr/bin/env python3
"""Starts a plugin's Auto-rebuild Action when stable Dalamud moves to a newer API version.

The check runs here, in this public repository, where Actions minutes are free. The plugin
repositories can then be private without spending their monthly minutes on hourly checks:
their Auto-rebuild only runs when there is actually something to rebuild.

A plugin is rebuilt when its entry in repo.json is built for an older API than stable Dalamud,
and only if:
  - the matching Dalamud.NET.Sdk is on NuGet yet,
  - there's no open "Doesn't build for Dalamud API N" issue in its repository (a failed rebuild
    waits for you to fix it, instead of being retried every half hour),
  - its Auto-rebuild hasn't been started in the last 3 hours (repo.json lags a release by up to
    half an hour, and a rebuild takes a while).

Needs PLUGIN_REPOS_TOKEN with Actions (read and write) and Issues (read) on the plugin repositories.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = os.environ.get("PLUGIN_REPOS_TOKEN", "")
WORKFLOW = "auto-rebuild.yml"
DRY_RUN = os.environ.get("DRY_RUN", "").lower() in ("1", "true", "yes")


def call(url, method="GET", body=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "dalamud-plugins-updater"}
    if url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read()
    return json.loads(raw) if raw else None


def main():
    if not TOKEN:
        print("PLUGIN_REPOS_TOKEN isn't set, so rebuilds can't be started. Skipping.")
        return 0

    stable = call("https://goatcorp.github.io/dalamud-distrib/version")["AssemblyVersion"]
    api = int(stable.split(".")[0])
    print(f"Stable Dalamud is {stable} (API {api}).")

    versions = call("https://api.nuget.org/v3-flatcontainer/dalamud.net.sdk/index.json")["versions"]
    if not any(v.startswith(f"{api}.") and "-" not in v for v in versions):
        print(f"Dalamud.NET.Sdk {api}.x isn't on NuGet yet. Checking again next run.")
        return 0

    repos = json.load(open(os.path.join(ROOT, "plugins.json")))
    entries = json.load(open(os.path.join(ROOT, "repo.json")))
    by_folder = {}
    for e in entries:
        link = e.get("DownloadLinkInstall", "")
        if "/plugins/" in link:
            by_folder[link.split("/plugins/")[1].split("/")[0].lower()] = e

    now = datetime.now(timezone.utc)
    for repo in repos:
        entry = by_folder.get(repo.split("/")[-1].lower())
        if entry is None:
            print(f"  {repo}: not in repo.json yet")
            continue
        built_for = int(entry.get("DalamudApiLevel") or 0)
        if built_for >= api:
            print(f"  {repo}: built for API {built_for}, up to date")
            continue
        try:
            title = f"Doesn't build for Dalamud API {api}"
            issues = call(f"https://api.github.com/repos/{repo}/issues?state=open&per_page=100")
            if any(i["title"] == title for i in issues):
                print(f"  {repo}: rebuild for API {api} failed earlier (issue open). Waiting for a fix.")
                continue
            runs = call(f"https://api.github.com/repos/{repo}/actions/workflows/{WORKFLOW}/runs?per_page=1")
            if runs["workflow_runs"]:
                started = datetime.fromisoformat(runs["workflow_runs"][0]["created_at"].replace("Z", "+00:00"))
                if now - started < timedelta(hours=3):
                    print(f"  {repo}: Auto-rebuild ran at {started:%H:%M} UTC. Giving it time.")
                    continue
            if DRY_RUN:
                print(f"  {repo}: built for API {built_for}. Would start Auto-rebuild (dry run).")
                continue
            call(f"https://api.github.com/repos/{repo}/actions/workflows/{WORKFLOW}/dispatches", "POST",
                 {"ref": "main", "inputs": {"dry_run": "false"}})
            print(f"  {repo}: built for API {built_for}. Started Auto-rebuild.")
        except urllib.error.HTTPError as e:
            print(f"  {repo}: couldn't check or start Auto-rebuild ({e.code} {e.reason})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
