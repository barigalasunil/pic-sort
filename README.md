<div align="center">

<a href="https://github.com/barigalasunil/pic-sort">
  <img src="https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/hero.svg" alt="PicSort — sort your photo, video and document library by date, from the terminal" width="100%">
</a>

<br>

[![PyPI](https://img.shields.io/pypi/v/picsort-cli?color=61AFEF&label=PyPI&logo=pypi&logoColor=white)](https://pypi.org/project/picsort-cli/)
[![Python](https://img.shields.io/badge/python-3.9%2B-56B6C2?logo=python&logoColor=white)](https://www.python.org/)
[![CI](https://img.shields.io/github/actions/workflow/status/barigalasunil/pic-sort/ci.yml?label=CI&color=98C379)](https://github.com/barigalasunil/pic-sort/actions/workflows/ci.yml)
[![Platform](https://img.shields.io/badge/platform-Windows-E5C07B?logo=windows&logoColor=white)](#-roadmap)
[![License: MIT](https://img.shields.io/badge/license-MIT-C678DD)](https://github.com/barigalasunil/pic-sort/blob/master/LICENSE)

**[Install](#-install)** &nbsp;·&nbsp; **[Usage](#-usage)** &nbsp;·&nbsp; **[How it works](#-how-it-works)** &nbsp;·&nbsp; **[Roadmap](#-roadmap)** &nbsp;·&nbsp; **[Troubleshooting](#-troubleshooting)**

</div>

---

PicSort is a **terminal app** that copies your photos, videos and documents into a clean `Year / Month / Day` folder tree, using the **real date stored inside each file**. It never moves, renames or deletes your originals, skips files you already have, and is safe to run again and again.

```text
Destination/
└── 2026/
    └── December/
        ├── 22/
        │   ├── IMG_4912.JPG
        │   └── VID_0231.MP4
        └── 23/
            └── Invoice.PDF
```

## ✨ Features

| | |
|---|---|
| 📅 **Real dates** | Media reads the capture date from EXIF / video metadata. Documents use their **creation** date. Falls back to the file's modified time only when no metadata exists, and logs which files. |
| 🛡️ **Copy-only** | Originals are never moved, renamed or deleted. Copies keep their timestamps. |
| 🧬 **Dedupe-aware** | Every file is hashed against what's already in the destination day-folder. Identical content is skipped. Files over 100 MB use a fast size + partial-hash fingerprint. |
| 🔁 **Safe to re-run** | Merges into existing folders. Point several sources at one destination, as often as you like. |
| 🗂️ **Two modes** | **Media** (photos & videos) or **Documents** (PDF, Word, Excel, PowerPoint), chosen at startup. |
| 🖥️ **Live terminal UI** | A split-panel dashboard built on [`rich`](https://github.com/Textualize/rich): progress, per-type counts, elapsed time, drive space, and a boxed summary at the end. |
| 🎞️ **Animated loader** | The logo animates while PicSort scans folders or sets up ExifTool. See [below](#-the-loading-animation). |
| ⚡ **Zero setup** | Installs globally with `pipx`, downloads ExifTool for you on first run, and tells you when an update is out. |

## 📦 Install

```bash
pipx install picsort-cli
```

*That's it. It installs globally and works from any folder.*

<details>
<summary><b>Don't have pipx yet?</b></summary>

```bash
python -m pip install --user pipx
python -m pipx ensurepath
```

Then close and reopen your terminal before running the install command above.

</details>

**Upgrade** with `pipx upgrade picsort-cli`, **uninstall** with `pipx uninstall picsort-cli`.

## 🚀 Usage

```bash
picsort
```

1. Pick a mode: **`[1] Media`** or **`[2] Documents`**.
2. On first run, ExifTool is downloaded automatically (internet needed once).
3. Enter one or more **source folders** (comma-separated) and a **destination folder**.
4. Watch every file land in `Destination/YYYY/MonthName/DD`.

```text
Enter source folder path(s) (separate multiple with commas): D:\Phone, E:\Camera SD, D:\Old Laptop\Pictures
Enter destination folder path: D:\Library
```

| Mode | File types |
|---|---|
| **Media** | `jpg jpeg png gif bmp tif tiff webp heic heif avif raw cr2 nef arw dng insv insp` · `mp4 mov avi mkv wmv flv m4v 3gp webm mts m2ts` |
| **Documents** | `pdf doc docx xls xlsx ppt pptx` |

## 🎞️ The loading animation

The PicSort mark is a **Year → Month → Day** tree inside a camera viewfinder. The same mark animates in your terminal whenever PicSort is busy: checking for updates, setting up ExifTool, or scanning large folders.

<div align="center">
  <img src="https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/loader-demo.gif" alt="PicSort's animated logo loader in a terminal" width="560">
</div>

It stays out of your way:

- Quick steps never flash it, because it only appears if the work takes more than about a third of a second.
- Nothing is animated when output is piped or redirected, or when you set `PICSORT_NO_ANIM=1`.
- Terminals that can't draw box characters (legacy `cp1252` consoles) get a plain-ASCII version instead.

## 🧭 How it works

1. **Scan** every source folder recursively for the file types of your chosen mode.
2. **Read the date** with ExifTool: capture date for Media, creation date for Documents.
3. **Pick the folder** `Year/MonthName/DD` from that date. The same tree is used no matter which source a file came from.
4. **Dedupe**: if an identical file is already in that day-folder, skip it. A *different* file with the same name gets a `_1`, `_2`, … suffix before the extension.
5. **Copy** with `copy2` so timestamps are preserved.
6. **Summarise** in a boxed panel: scanned, copied, skipped, fallback-date files, errors.

### Merge & dedupe behaviour

- Existing `Year/Month/Day` folders are **merged into**, never deleted or recreated.
- Run the same sources against the same destination a hundred times: nothing is duplicated.
- Files that had to fall back to the modified date are listed in `fallback_used.log` in PicSort's per-user data folder (`%LOCALAPPDATA%\picsort`).

## 🗺️ Roadmap

PicSort is Windows-first today. These are the improvements planned next, roughly in priority order:

- [ ] **macOS & Linux support**: use a system `exiftool` from `PATH`, platform-correct data folders, and a CI matrix on all three OSes.
- [ ] **Faster date reading**: batch files through a single ExifTool process instead of one process per file (a large speed-up on big libraries).
- [ ] **`--dry-run` / preview**: show what would be copied, and where, before touching anything.
- [ ] **Non-interactive flags**: `picsort --mode media --source … --dest … --yes` for scripts and scheduled tasks.
- [ ] **Run report**: write a `sorted.csv` (source → destination, date used, status) next to the destination for easy auditing.
- [ ] **Layout options**: `Year/Month`, `Year/Month/Day`, or custom patterns such as `{year}-{month}`.
- [ ] **Both modes in one run**, color-coded by type.
- [ ] **Event-aware sorting**: group bursts of photos from the same trip into a named folder.

Ideas and PRs are welcome. Open an issue to discuss.

## 🛠 Troubleshooting

<details>
<summary><b><code>picsort: command not found</code> after installing</b></summary>

Close and reopen your terminal, or run `python -m pipx ensurepath` and restart the terminal.

</details>

<details>
<summary><b>"An Application Control policy has blocked this file" (Windows)</b></summary>

Some locked-down machines block unsigned launcher `.exe` files such as `picsort.exe` or `pipx.exe`. Run PicSort through the Python inside its pipx environment instead, which the policy usually allows:

```powershell
& "$env:USERPROFILE\AppData\Local\pipx\pipx\venvs\picsort-cli\Scripts\python.exe" -c "from picsort.cli import main; main()"
```

If that is blocked too, the policy is managed by your administrator and needs an allow-list entry.

</details>

<details>
<summary><b>The first run says ExifTool can't be downloaded</b></summary>

PicSort scrapes exiftool.org for the current Windows 64-bit download (versions rotate, so nothing is hardcoded). If you're offline or the site is unreachable, PicSort prints manual steps:

1. Download the **Windows Executable** zip (64-bit) from https://exiftool.org
2. Extract the whole zip and **keep the `exiftool_files` folder** next to the exe
3. Copy both into `%LOCALAPPDATA%\picsort\tools\`, renaming `exiftool(-k).exe` to `exiftool.exe`
4. Run `picsort` again

</details>

<details>
<summary><b>Some files were sorted by the wrong date</b></summary>

Screen recordings, edited exports and files stripped of metadata have no readable capture date, so PicSort uses the file's modified date and records it in `fallback_used.log`. To re-sort, fix the timestamps and run again into a **fresh destination** (already-copied files are skipped).

</details>

<details>
<summary><b>The loading animation looks garbled or I don't want it</b></summary>

Set `PICSORT_NO_ANIM=1` to turn it off. For the best look, use a modern terminal such as Windows Terminal.

</details>

## 🎨 Look & feel

Screenshot of a run:

![PicSort sorting a photo library by date](https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/demo-image.png)

![PicSort startup banner](https://raw.githubusercontent.com/barigalasunil/pic-sort/master/docs/banner.png)

> **About fonts:** the terminal font is chosen by your terminal emulator, not by PicSort. For the full look, set a monospace font such as **JetBrains Mono** or **Fira Code** (SF Mono / Menlo on macOS).

## 🚢 Releasing a new version (maintainers)

1. Bump `__version__` in `src/picsort/__init__.py`.
2. Commit, then tag and push:

   ```bash
   git tag v0.2.0
   git push origin v0.2.0
   ```

GitHub Actions builds the package and publishes it to PyPI via Trusted Publishing (OIDC), so no tokens are stored. The PyPI package is `picsort-cli`; the installed command is `picsort`.

### Link preview & social card

- `assets/social-preview.png` (1280 × 640) is the card shown when the repo link is shared. Upload it once under **Settings → General → Social preview**. GitHub has no API for this.
- `site/index.html` is a landing page with Open Graph and Twitter tags. Enable it under **Settings → Pages → Source: GitHub Actions**, and it's published at `https://barigalasunil.github.io/pic-sort/` by `.github/workflows/pages.yml`.
- Assets live in `assets/`: `logo.svg`, `logo-animated.svg`, `logo.png`, `hero.svg`, `loader-demo.gif`, `social-preview.png`.

## 📄 License

Released under the **MIT License**. See [LICENSE](https://github.com/barigalasunil/pic-sort/blob/master/LICENSE).

<div align="center">
<sub>Made for people with ten thousand photos and no idea which year they're from.</sub>
</div>
