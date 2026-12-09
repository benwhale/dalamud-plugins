# benwhale's Dalamud plugins

A custom plugin repository for Final Fantasy XIV (Dalamud). Add it once and these plugins show up in the plugin installer, with updates delivered automatically.

| | Plugin | What it does |
|---|---|---|
| <img src="https://raw.githubusercontent.com/benwhale/dresser-tidy/main/images/icon.png" width="48"> | [**Dresser Tidy**](https://github.com/benwhale/dresser-tidy) | Finds what's wasting space in your glamour dresser (not on a plate, lookalikes, rebuyable, can't wear, belongs in the armoire), turns loose pieces into outfit glamours, and lists the pieces your outfits are missing and how to get them. |
| <img src="https://raw.githubusercontent.com/benwhale/sort-armoury-chest/main/images/icon.png" width="48"> | [**Sort Armoury Chest**](https://github.com/benwhale/sort-armoury-chest) | Clears out gear you've outgrown (never gearset items or upgrades for classes you've levelled) to the armoire, a retainer or your saddlebag. |
| <img src="https://raw.githubusercontent.com/benwhale/auto-gear-retainer/main/images/icon.png" width="48"> | [**Auto Gear Retainer**](https://github.com/benwhale/auto-gear-retainer) | A Recommended Gear button for your retainers: equips the best spare gear their class can wear. |

## Install (send this to friends)

1. In game, type `/xlsettings` and open the **Experimental** tab.
2. Under **Custom Plugin Repositories**, paste this URL into the empty box:
   ```
   https://raw.githubusercontent.com/benwhale/dalamud-plugins/main/repo.json
   ```
   Tick **Enabled**, click the **+** button, then **Save and Close**.
3. Type `/xlplugins`, search for a plugin by name and click **Install**.

Updates arrive like any other plugin's. To remove the repository later, delete it from the same list.

**Before you install:** using any third-party plugin is against the FFXIV Terms of Service. These plugins move items and click through game windows for you when you ask them to. Keep them to yourself: don't show them on stream or mention them in game.

## How this repository works (for the owner)

- `plugins.json` lists the plugin repositories to include.
- Each plugin repository has a **Release** Action. Pushing a version tag (`git tag v1.2.3 && git push origin v1.2.3`) builds the plugin and publishes a GitHub release with `latest.zip`.
- The **Update repo.json** Action here runs every 30 minutes. It reads each plugin's latest release (the manifest inside `latest.zip`, plus the download link and release notes) and commits `repo.json` if anything changed. After a release, click **Actions → Update repo.json → Run workflow** to publish it immediately.
- If a plugin's release can't be read on a run, its previous entry is kept, so it never disappears from the list.
- Plugin repositories must be **public**, or Dalamud can't download them.

To add another plugin: give its repository the same Release Action, publish a release, and add `"owner/repo"` to `plugins.json`.
