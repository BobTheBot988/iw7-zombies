# Infinite Warfare Zombies shared files

If selecting Zombies in *Call of Duty: Infinite Warfare* on Steam gives you **“Content package is no longer available”** with Multiplayer unchecked, try this Python installer. It downloads selected shared files through your own Steam account. You can leave Multiplayer unchecked.

The English list contains **45 files totaling 1.94 GiB**. It includes 23 fastfiles for loading the mode and 22 sound banks for missing audio such as gunshots and sliding. No game files, mod binaries or login details are included.

## Quick start on Linux

1. Install the game and Zombies in Steam, select English, and close the game. Your Steam account needs access to the relevant depots.
2. Install Python 3.10 or newer. For downloads, get [DepotDownloader from SteamRE](https://github.com/SteamRE/DepotDownloader/releases), extract the Linux build and make it executable. The audit uses only Python's standard library.
3. [Download the script and manifest together](https://github.com/BobTheBot988/iw7-zombies/archive/refs/heads/main.zip), extract them, and open a terminal in the folder containing `iw7.py`. In Steam, use **Manage → Browse local files** to find the directory containing `iw7_ship.exe`.

Set your game path and run the read-only check.

```bash
GAME="/path/to/steamapps/common/Call of Duty - Infinite Warfare"
python3 iw7.py "$GAME"
```

To install the missing files, run the following command with DepotDownloader on your PATH.

```bash
python3 iw7.py "$GAME" --install
```

If you extracted DepotDownloader elsewhere, specify its executable.

```bash
python3 iw7.py "$GAME" --install --downloader "$HOME/Downloads/DepotDownloader"
```

DepotDownloader is a third-party Steam client. Scan its QR code with Steam Guard only after checking the login details. The script requests no saved login. Allow about 2 GiB of temporary space and 2 GiB in the game directory for a fresh install. If your temporary filesystem is small, set `TMPDIR` to an existing directory with enough space.

Run the audit again, then test Zombies in Spaceland, including pistol fire and sliding. IW7-Mod is optional. This tool does not fix online service outages.

## What changes

- The script checks file sizes and SHA-256 hashes against [assets.json](assets.json). It requests only missing paths from [Multiplayer 394621](https://steamdb.info/depot/394621/) and [Multiplayer English 537473](https://steamdb.info/depot/537473/).
- It verifies the whole staged batch before copying, creates files exclusively and verifies each copy. Existing mismatches stop installation. If interrupted during copying, rerun the audit. Completed files can stay in place.
- An unexpected hash can mean a different build or language. Check your Steam installation and the manifest version before changing any existing files. The script leaves Steam DLC settings, saves and Proton prefixes alone.
- Add `--fastfiles-only` for the smaller 23-file test (about 122 MiB). Some sounds may be missing. Run the normal install later to add audio.
- Exit codes are 0 for complete, 1 for missing files in audit mode and 2 for conflicts or errors.

## Evidence and limits

The reference installation used Steam app 292730, build 2715288, English, Fedora 45 and GE-Proton. The initial test included Campaign and the four map packs. With Multiplayer unchecked, a Proton file trace showed failed opens for 23 Multiplayer fastfiles. Adding those files allowed Zombies to load. A subsequent trace showed 11 missing streamed sound banks. The list includes their 11 matching loaded banks too. The exact minimum file set and coverage of every audio cue remain unverified.

### Is Campaign required?

**All five Zombies maps loaded and were playable for a few minutes under IW7-Mod with all 755 Campaign files moved out of the game directory.** The test used the 45 shared Multiplayer files listed above and all four DLC map packs.

| Map | Content | Short gameplay test |
| --- | --- | --- |
| Zombies in Spaceland | Base game | Passed |
| Rave in the Redwoods | Sabotage | Passed |
| Shaolin Shuffle | Continuum | Passed |
| Attack of the Radioactive Thing | Absolution | Passed |
| The Beast from Beyond | Retribution | Passed |

For Spaceland, a Proton trace also showed the game accessing `cp_zmb.ff` and no matching filenames from [Campaign 394620](https://steamdb.info/depot/394620/) or [Campaign English 537460](https://steamdb.info/depot/537460/). The four DLC results come from gameplay observations.

Steam still marked Campaign as installed during the tests. Later rounds, a fresh install with Campaign unchecked, and the unmodified Steam client without Campaign files remain untested. The installer leaves Campaign alone.

To contribute evidence, share your build, language, installed components, map, and missing filenames in an issue. On Proton, temporarily use `PROTON_LOG=1 WINEDEBUG=+file %command%` in Steam launch options, reproduce the problem, then remove the option. Search `~/steam-292730.log` for `NtCreateFile` with `not found`. Optional probes are common. Please omit raw logs, account identifiers, QR codes and game data.

## Development

Run `python3 -m unittest -v` on Linux. Tests use synthetic files and a local stand-in for DepotDownloader. They require no Steam account or game.

[MIT](LICENSE) covers the project code and documentation. Game content remains the property of its rights holders. This is an independent community project.
