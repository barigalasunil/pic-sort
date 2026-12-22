<div align="center">

<a href="https://github.com/barigalasunil/pic-sort">
  <img src="https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/hero.svg" alt="PicSort — sort photos, videos and documents by date or category, from file metadata, no AI" width="100%">
</a>

<br>

[![PyPI](https://img.shields.io/pypi/v/picsort-cli?color=61AFEF&label=PyPI&logo=pypi&logoColor=white)](https://pypi.org/project/picsort-cli/)
[![Python](https://img.shields.io/badge/python-3.9%2B-56B6C2?logo=python&logoColor=white)](https://www.python.org/)
[![CI](https://img.shields.io/github/actions/workflow/status/barigalasunil/pic-sort/ci.yml?label=CI&color=98C379)](https://github.com/barigalasunil/pic-sort/actions/workflows/ci.yml)
[![Platform](https://img.shields.io/badge/platform-Windows-E5C07B?logo=windows&logoColor=white)](#-roadmap)
[![License: MIT](https://img.shields.io/badge/license-MIT-C678DD)](https://github.com/barigalasunil/pic-sort/blob/master/LICENSE)

**[Install](#-install)** &nbsp;·&nbsp; **[Usage](#-usage)** &nbsp;·&nbsp; **[Categories](#-categories-no-ai)** &nbsp;·&nbsp; **[Reports](#-reports)** &nbsp;·&nbsp; **[How it works](#-how-it-works)** &nbsp;·&nbsp; **[Roadmap](#-roadmap)** &nbsp;·&nbsp; **[Troubleshooting](#-troubleshooting)**

</div>

---

PicSort is a **terminal app** that copies your photos, videos and documents into a clean folder tree using the **real metadata stored inside each file**. No AI, no cloud, no uploads: it reads EXIF / QuickTime tags with [ExifTool](https://exiftool.org) and applies plain, explainable rules. It never moves, renames or deletes your originals, skips duplicates, and is safe to run again and again.

Pick the layout you want at startup:

```text
 [1] Date only                              [2] Category, then date
 Destination/                               Destination/
 └── 2026/                                  ├── Camera/2026/December/22/IMG_4912.JPG
     └── December/                          ├── Screenshots/2026/December/22/Screenshot_1.png
         ├── 22/                            ├── WhatsApp/2026/December/22/IMG-…-WA0007.jpg
         │   ├── IMG_4912.JPG               ├── Videos/2026/December/22/VID_0231.MP4
         │   └── VID_0231.MP4               └── _PicSort/  (sorted.csv, duplicates.csv)
         └── 23/Invoice.PDF
```

> Inspired by [claude-photo-sorter](https://github.com/kairothq/claude-photo-sorter), which sorts photos into folders like Selfies and Screenshots **with AI**. PicSort gets the same kind of result **from metadata alone**: faster, fully offline, and every decision can be traced to a tag or a filename pattern.

## ✨ Features

| | |
|---|---|
| 🔎 **Metadata only, no AI** | Folders are chosen from EXIF tags, file names and extensions. Same file in, same folder out, every time, and no photo ever leaves your computer. |
| 🗂️ **Date or category layout** | `Year/Month/Day`, or `Category/Year/Month/Day` with Camera, Selfies, Screenshots, Screen Recordings, WhatsApp, Panoramas, Edited, RAW, Videos and more. |
| 📅 **Real dates** | Media reads the capture date from EXIF / video metadata. Documents use their **creation** date. Falls back to the file's modified time only when no metadata exists, and logs which files. |
| 🛡️ **Copy-only** | Originals are never moved, renamed or deleted. Copies keep their timestamps. |
| 🧬 **Dedupe-aware** | Files are hashed. Identical content is skipped anywhere in the same run, and against same-named files already in the destination folder. Files over 100 MB use a fast size + partial-hash fingerprint. |
| 🔁 **Safe to re-run** | Merges into existing folders. Point several sources at one destination, as often as you like. |
| 🧾 **CSV reports** | Every run writes `sorted.csv` and `duplicates.csv` so you can see where each file went and which copy was kept. |
| 🗃️ **Two modes** | **Media** (photos & videos) or **Documents** (PDF, Word, Excel, PowerPoint), chosen at startup. |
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

PicSort walks you through four short steps, shows you a **plan**, and only starts copying after you confirm.

<div align="center">
  <img src="https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/flow-1-choose.png" alt="Steps 1 and 2: choose a mode, then choose how to organize" width="640">
</div>

1. **What are you sorting?** `[1] Media` or `[2] Documents`.
2. **How should it be organized?** `[1] Date only` (press Enter) or `[2] Category, then date`.
3. **Where are your files?** One or more source folders, comma-separated.
4. **Where should the sorted copies go?** The destination folder.

On first run, ExifTool is downloaded automatically (internet needed once).

<div align="center">
  <img src="https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/flow-2-plan.png" alt="Steps 3 and 4, then the plan screen with a Start sorting confirmation" width="760">
</div>

The **plan** lists exactly what will happen (layout, folders, file counts, where the reports go). Press **Enter** to start, or **`n`** to stop; nothing has been copied yet at that point.

Then the live dashboard takes over. The left panel is your legend (in category mode, each category has its own color), the right panel shows progress, per-category counts and the latest files:

<div align="center">
  <img src="https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/flow-3-live.png" alt="Live dashboard while sorting, with per-category counts" width="860">
</div>

When it finishes, the summary stays on screen with the totals and the report location:

<div align="center">
  <img src="https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/flow-4-done.png" alt="Finished run: summary panel and category counts" width="860">
</div>

<sub>Screenshots are rendered from PicSort's real interface with sample data.</sub>

| Mode | File types |
|---|---|
| **Media** | `jpg jpeg png gif bmp tif tiff webp heic heif avif raw cr2 nef arw dng insv insp` · `mp4 mov avi mkv wmv flv m4v 3gp webm mts m2ts` |
| **Documents** | `pdf doc docx xls xlsx ppt pptx` (category layout groups them into PDF / Word / Excel / PowerPoint folders) |

## 🎞️ The loading animation

The PicSort mark is a **Year → Month → Day** tree inside a camera viewfinder. The same mark animates in your terminal whenever PicSort is busy: checking for updates, setting up ExifTool, or scanning large folders.

<div align="center">
  <img src="https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/loader-demo.gif" alt="PicSort's animated logo loader in a terminal" width="560">
</div>

It stays out of your way:

- Quick steps never flash it, because it only appears if the work takes more than about a third of a second.
- Nothing is animated when output is piped or redirected, or when you set `PICSORT_NO_ANIM=1`.
- Terminals that can't draw box characters (legacy `cp1252` consoles) get a plain-ASCII version instead.

## 🏷️ Categories (no AI)

Choose **Category, then date** and each photo or video is filed by the **first rule that matches**, checked top to bottom:

<div align="center">
  <img src="https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/how-categories-work.png" alt="How PicSort picks a category from metadata, filename and extension" width="860">
</div>

| Folder | Decided by |
|---|---|
| **WhatsApp** | File name like `IMG-20261114-WA0031.jpg` or `VID-…-WA0001.mp4` |
| **Screen Recordings** | A video named `Screenrecord…` / `Screen Recording…` |
| **Videos** | Any other video file |
| **Screenshots** | File name starts with `Screenshot`, or the `UserComment` tag says screenshot |
| **Panoramas** | File name contains `pano` / `panorama`, or width ÷ height is 3 or more |
| **Selfies** | The lens tag (`LensModel` / `Lens`) mentions the **front** camera |
| **Edited** | The `Software` tag names an editor (Photoshop, Lightroom, Snapseed, GIMP, Canva, …) |
| **RAW** | `.raw .cr2 .nef .arw .dng` |
| **Camera** | The file has a camera `Make` or `Model` |
| **Saved and Downloaded** | None of the above, typically images saved from the web or chat apps |

**Be aware of the limits.** These are rules, not understanding, so they are only as good as the metadata:

- **Selfies** only works when your phone records the front lens in the photo (iPhone does; many Android phones do not). Photos without that tag land in **Camera**.
- **Screenshots, WhatsApp and Screen Recordings** rely on the file name, so renamed files fall through to a later rule.
- A photo that was exported by an editor but kept its original name still shows up in **Edited** only if the editor wrote its name into `Software`.

In **Documents** mode the category layout simply groups by type (PDF, Word, Excel, PowerPoint).

The rules live in one small file, [`src/picsort/categories.py`](src/picsort/categories.py), if you want to tune them.

## 🧾 Reports

Each run writes two CSV files into `<destination>/_PicSort/` (they open cleanly in Excel):

| File | Contents |
|---|---|
| `sorted-<timestamp>.csv` | One row per file: `source, destination, date, date_source, category, status, note`. `date_source` is `metadata` or `file-modified` (the fallback). |
| `duplicates-<timestamp>.csv` | One row per skipped duplicate: `duplicate_source, kept_copy`, so you can see which copy was kept. Only created when duplicates were found. |

Duplicates are **not copied** anywhere; the CSV is the record, and your originals are untouched.

## 🧭 How it works

1. **Scan** every source folder recursively for the file types of your chosen mode.
2. **Read metadata** with one ExifTool call per file: the date, plus the camera, lens, software and size tags needed for categories.
3. **Pick the folder**: `Year/MonthName/DD`, or `Category/Year/MonthName/DD`. The same tree is used no matter which source a file came from.
4. **Dedupe**: if identical content was already copied in this run, or an identical file with the same name is already in that folder, skip it and record it in `duplicates.csv`. A *different* file with the same name gets a `_1`, `_2`, … suffix before the extension.
5. **Copy** with `copy2` so timestamps are preserved.
6. **Report**: a summary panel, plus `sorted.csv` and `duplicates.csv`.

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
- [ ] **More layouts**: `Year/Month`, or custom patterns such as `{year}-{month}`.
- [ ] **Both modes in one run**, color-coded by type.
- [ ] **Trips & places**: group photos by GPS location or bursts from the same trip, with an offline reverse-geocode lookup.
- [ ] **Smarter duplicates**: a `_Review` folder option and near-duplicate detection (same shot, different size) without AI.
- [ ] **Custom category rules** from a small config file.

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

Edited exports and files stripped of metadata (many chat-app downloads) have no readable capture date, so PicSort uses the file's modified date and records it in `fallback_used.log` (and as `file-modified` in `sorted.csv`). To re-sort, fix the timestamps and run again into a **fresh destination** (already-copied files are skipped).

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
- Assets live in `assets/`: `logo.svg`, `logo-animated.svg`, `logo.png`, `hero.svg`, `loader-demo.gif`, `social-preview.png`, `flow-*.png` (terminal screens) and `how-categories-work.png`.

## 📄 License

Released under the **MIT License**. See [LICENSE](https://github.com/barigalasunil/pic-sort/blob/master/LICENSE).

<div align="center">
<sub>Made for people with ten thousand photos and no idea which year they're from.</sub>
</div>
