# benwhale's Dalamud plugins

A custom Dalamud plugin repository for Final Fantasy XIV quality-of-life plugins: gear, inventory and glamour dresser housekeeping. Add it once and these plugins appear in the plugin installer, with updates delivered automatically.

None of these plugins are on the official Dalamud plugin list. They're a personal project shared with friends, as is: not actively maintained, so they may stop working after a big game patch until they're updated.

## Installing

You need [XIVLauncher](https://goatcorp.github.io/) with Dalamud (in-game plugins) enabled.

1. In game, type `/xlsettings` and open the **Experimental** tab.
2. Scroll past **Dev Plugin Locations** to **Custom Plugin Repositories**. If there's a warning, read it and accept it.
3. Paste this URL into the empty box, click **+**, and make sure **Enabled** is ticked:
   ```
   https://raw.githubusercontent.com/benwhale/dalamud-plugins/main/repo.json
   ```
4. Click **Save and Close**.

Adding the repository doesn't install anything by itself; it just makes the plugins available. Type `/xlplugins`, search for the plugin you want and click **Install**. To remove the repository later, delete it from the same list.

## <img src="plugins/dresser-tidy/icon.png" width="32" height="32" align="top"/> Dresser Tidy

- Finds what's wasting space in your glamour dresser: items not on any plate, lookalikes, items you can rebuy, gear you can't wear, and items that belong in the armoire.
- Turns loose pieces into outfit glamours, one outfit at a time, through the game's own outfit window.
- Lists the pieces your outfit glamours are missing, and how to get each one.

## <img src="plugins/sort-armoury-chest/icon.png" width="32" height="32" align="top"/> Sort Armoury Chest

- Clears out gear you've outgrown, never touching gearset items or upgrades for classes you've levelled.
- Moves it to the armoire, a retainer or your chocobo saddlebag. Anything the armoire accepts goes to the armoire.

## <img src="plugins/auto-gear-retainer/icon.png" width="32" height="32" align="top"/> Auto Gear Retainer

- Adds a Recommended Gear button to your retainer's gear window.
- Equips the best spare gear their class can wear, never touching your gearsets.

## Disclaimer

Using any third-party plugin is against the FINAL FANTASY XIV Terms of Service, and Square Enix has said that accounts using them can be suspended or banned. **You use these plugins at your own risk.**

These plugins don't only change what you see. When you ask them to, they move items and click through game windows for you. Those are the same moves you could make by hand, made at a person's pace, and they never act on their own. But they are real actions sent to the game's servers. The descriptions above, and each plugin's description in the installer, say what it does.

To keep your risk low, don't show the plugins on stream or in screenshots, and don't talk about them in game or in public channels.

The plugins are provided "as is", without warranty of any kind. The author isn't responsible for anything that happens to your account, items or game as a result of using them.

## Legal

FINAL FANTASY is a registered trademark of Square Enix Holdings Co., Ltd. FINAL FANTASY XIV © SQUARE ENIX CO., LTD. All Rights Reserved. This project is not affiliated with or endorsed by Square Enix.

## How this repository works

- `plugins.json` lists the plugin repositories to include. They can be private: friends only ever download from this repository.
- Each plugin repository has a **Release** Action. Publishing a release there (bumping `<Version>` in the .csproj on main, running the Action, or **Releases → Draft a new release** with a tag like `v1.2.3`) builds the plugin and attaches `latest.zip` to the release.
- The **Update repo.json** Action here runs every 30 minutes. It reads each plugin's latest release, copies its `latest.zip` and icon into `plugins/<repo>/`, and commits `repo.json` (built from the manifest inside the zip, with download links to the copy here) if anything changed. After a release, click **Actions → Update repo.json → Run workflow** to publish it straight away.
- The same Action checks whether stable Dalamud has moved to a newer API version. If a plugin is built for an older one, it starts that plugin's **Auto-rebuild** Action, which rebuilds and releases it (or opens an issue there if it doesn't build). The check runs here because Actions minutes are free for public repositories and limited for private ones.
- If a plugin's release can't be read on a run, its previous entry is kept, so it never disappears from the list.

### The token

The Action reads the plugin repositories with a token saved as the `PLUGIN_REPOS_TOKEN` secret here:

1. Create a [fine-grained personal access token](https://github.com/settings/personal-access-tokens/new). Pick the longest expiry you're comfortable with, and under **Repository access** choose **Only select repositories** and pick every repository in `plugins.json`.
2. Under **Repository permissions**, set **Contents: Read-only**, **Actions: Read and write** and **Issues: Read-only** (Metadata: Read-only is added automatically).
3. Here, open **Settings → Secrets and variables → Actions → New repository secret**, name it `PLUGIN_REPOS_TOKEN` and paste the token.

When the token expires, the Action keeps the current plugins listed but stops picking up new releases. Make a new token and replace the secret.

To add another plugin: give its repository the same Release and Auto-rebuild Actions, add it to the token's repositories, publish a release, and add `"owner/repo"` to `plugins.json`.
