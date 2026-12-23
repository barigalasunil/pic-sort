# picsort

<img src="https://raw.githubusercontent.com/barigalasunil/pic-sort/master/assets/hero.svg" alt="picsort: sort photos, videos and documents by date or category from file metadata" width="100%">

A command-line tool for Windows that copies photos, videos and documents into folders named after the date they were taken. It reads the dates and camera details stored inside each file (with [ExifTool](https://exiftool.org)), so there is no AI and nothing leaves your machine. Your original files are never moved, renamed or deleted.

[![PyPI](https://img.shields.io/pypi/v/picsort-cli)](https://pypi.org/project/picsort-cli/)
[![CI](https://github.com/barigalasunil/pic-sort/actions/workflows/ci.yml/badge.svg)](https://github.com/barigalasunil/pic-sort/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

I wrote it to clean up a phone backup spread over several drives. Two layouts are available:

```text
Date only                                Category, then date
Destination/                             Destination/
  2026/                                    Camera/2026/December/22/IMG_4912.JPG
    December/                              Screenshots/2026/December/22/Screenshot_1.png
      22/IMG_4912.JPG                      WhatsApp/2026/December/22/IMG-20261222-WA0007.jpg
      22/VID_0231.MP4                      Videos/2026/December/22/VID_0231.MP4
      23/Invoice.PDF                       _PicSort/sorted-....csv
```

The category idea comes from [claude-photo-sorter](https://github.com/kairothq/claude-photo-sorter), which does it with an AI model. This version uses fixed rules on file metadata and names, so the same file always lands in the same folder and you can see why.

## Install

You need Python 3.9 or newer and [pipx](https://pipx.pypa.io).

```powershell
pipx install picsort-cli
picsort
```

ExifTool is downloaded on the first run, so you need internet that once. On later launches PicSort checks PyPI at most once a day and installs a newer version of itself if there is one. Turn that off with `picsort --no-update` or `PICSORT_NO_UPDATE=1`.

## Using it

Run `picsort` and answer four questions:

1. Media (photos and videos) or Documents (PDF, Word, Excel, PowerPoint)
2. Date only, or category then date
3. Source folder or folders, separated by commas
4. Destination folder

It then prints a plan with the file counts and asks before copying anything.

![Choosing a mode and a layout](assets/flow-1-choose.png)

![The plan screen](assets/flow-2-plan.png)

While it runs, the left panel is a legend and the right shows progress, counts per category and the last few files.

![Sorting in progress](assets/flow-3-live.png)

When it finishes, the totals stay on screen.

![Finished run](assets/flow-4-done.png)

*These screenshots were rendered from the real interface with made-up file names.*

Media mode handles `jpg jpeg png gif bmp tif tiff webp heic heif avif raw cr2 nef arw dng insv insp` and `mp4 mov avi mkv wmv flv m4v 3gp webm mts m2ts`. Documents mode handles `pdf doc docx xls xlsx ppt pptx`.

### Dates

Photos and videos use the capture date from their metadata. Documents use the creation date. If a file has no usable date, its modified time is used instead and the file is listed in `sorted.csv` with `file-modified` as the date source, and in `fallback_used.log` in the app data folder. Files that went through a chat app or an editor often lose their metadata, so expect some of these.

### Duplicates

Files are compared by content (SHA-256; for files over 100 MB, size plus the first and last megabyte). If the same content was already copied during the run, or a file with the same name and content is already in the target folder, the file is skipped and listed in `duplicates-*.csv` with the copy that was kept. A different file with the same name gets `_1`, `_2` and so on.

Re-running the same command is safe. A file already in place with the same name, size and modified time is skipped without being read again, so you can stop with Ctrl+C and run it again later.

The 100 MB shortcut can in theory treat two different large videos as identical if they have the same size and the same first and last megabyte. That is unlikely, but it is a trade-off made for speed.

## Categories

In "Category, then date" mode a photo or video goes into the first folder whose rule matches, checked in this order:

| Folder | Rule |
|---|---|
| WhatsApp | File name like `IMG-20261114-WA0031.jpg` or `VID-...-WA0001.mp4` |
| Screen Recordings | Video named `Screenrecord...` or `Screen Recording...` |
| Videos | Any other video |
| Screenshots | Name starts with `Screenshot`, or the `UserComment` tag says screenshot |
| Panoramas | Name contains `pano` or `panorama`, or width divided by height is 3 or more |
| Selfies | The lens tag mentions the front camera |
| Edited | The `Software` tag names an editor such as Photoshop, Lightroom, Snapseed, GIMP or Canva |
| RAW | `.raw .cr2 .nef .arw .dng` |
| Camera | The file has a camera make or model |
| Saved and Downloaded | None of the above |

These are rules, not image recognition, so they are only as good as the metadata:

- Selfies only works if the phone writes the front lens into the photo. iPhones do, many Android phones do not, and those photos end up in Camera.
- Screenshots, WhatsApp and Screen Recordings depend on the file name, so a renamed file falls through to a later rule.
- Edited only matches editors that write their name into the `Software` tag.

In Documents mode the category is just the type: PDF, Word, Excel or PowerPoint.

![How a category is picked](assets/how-categories-work.png)

### Your own rules

Create `%LOCALAPPDATA%\picsort\categories.json`. Your rules run before the built-in ones, in order, and every condition in a rule has to match.

```json
{
  "rules": [
    { "category": "Telegram",  "name_regex": "^photo_\\d+" },
    { "category": "Instagram", "software_regex": "Instagram", "color": "#E1306C" },
    { "category": "Drone",     "make_regex": "DJI" },
    { "category": "Scans",     "name_regex": "^scan", "ext": [".jpg", ".png"] }
  ]
}
```

Conditions are `name_regex`, `software_regex`, `make_regex`, `model_regex` and `ext`. A rule that is invalid is skipped and a warning is printed at startup. The built-in rules are in [`src/picsort/categories.py`](src/picsort/categories.py).

## Options

Anything not given on the command line is asked for, unless you pass `--yes`.

```powershell
picsort --mode media --layout category -s "D:\Phone" -s "E:\SD Card" -d "E:\Photos" --dry-run
picsort --mode media --layout category -s "D:\Phone, E:\SD Card" -d "E:\Photos" --yes
picsort --undo "E:\Photos\_PicSort\sorted-20261222-181504.csv"
```

| Option | Meaning |
|---|---|
| `--mode media\|documents` | What to sort |
| `--layout date\|category` | Folder layout |
| `-s, --source PATH` | Source folder. Repeat the option or use commas. |
| `-d, --dest PATH` | Destination folder |
| `-n, --dry-run` | Show the plan and write the report without copying anything. The report goes to `%LOCALAPPDATA%\picsort\dry-runs`. |
| `-y, --yes` | Do not ask questions. Defaults to media and date layout. Exits with code 2 if a source or destination is missing. |
| `--undo SORTED_CSV` | Delete the files that run copied, then any folders left empty. |
| `--no-update` | Do not check for a new version |
| `-V, --version` | Print the version |

`python -m picsort` also works, which helps on PCs that block `picsort.exe`.

`--undo` only deletes files listed in that report, only inside the destination folder, and only if the file still has the size recorded at the time. It never touches the source files.

`.xmp` and `.aae` files with the same name as a photo are copied next to it. The `.mov` half of an iPhone Live Photo is not paired with its image; it is sorted as an ordinary video.

When the window is narrower than about 100 columns or shorter than 30 rows, the live view switches to a single compact panel.

## Reports

Each run writes two CSV files to `<destination>\_PicSort\`.

- `sorted-<time>.csv` has one row per file with `source`, `destination`, `date`, `date_source`, `category`, `status`, `size` and `note`.
- `duplicates-<time>.csv` lists each skipped file and the copy that was kept. It is only created if there were duplicates.

Cells that would start with `=`, `+`, `-` or `@` get a leading apostrophe so a file named like a formula is not executed when you open the report in Excel.

## How it works

1. Scan the source folders for the file types of the chosen mode.
2. Read the metadata with ExifTool, in batches of up to 100 files per launch.
3. Work out the folder: `Year\MonthName\DD`, or `Category\Year\MonthName\DD`.
4. Skip duplicates, copy with `shutil.copy2` (keeps timestamps), copy any sidecar files.
5. Write the CSV reports and print a summary.

## Limitations

- Windows only for now. The ExifTool download and the app data location assume Windows.
- One ExifTool call reads up to 100 files, but the copy itself is a single thread. A slow external drive is the bottleneck.
- ExifTool is downloaded once and not updated automatically. Delete `%LOCALAPPDATA%\picsort\tools` to fetch the latest version.
- No GPS or location grouping, and no detection of near-identical photos (same shot, different size).

## Troubleshooting

**`picsort` is not recognised after installing.** Close and reopen the terminal, or run `python -m pipx ensurepath` and reopen it.

**"An Application Control policy has blocked this file".** Some locked-down PCs block launcher executables like `picsort.exe` or `pipx.exe`. Run it with the Python inside the pipx environment instead:

```powershell
& "$env:USERPROFILE\AppData\Local\pipx\pipx\venvs\picsort-cli\Scripts\python.exe" -m picsort
```

If that is blocked as well, the policy is set by an administrator.

**`pipx upgrade` says "Unable to parse package spec".** The package was once installed from a local folder. Run `pipx install --force picsort-cli`.

**ExifTool cannot be downloaded.** PicSort reads exiftool.org to find the current Windows 64-bit zip, and only accepts an https link on exiftool.org or SourceForge. If that fails:

1. Download the Windows 64-bit zip from https://exiftool.org
2. Extract all of it and keep the `exiftool_files` folder next to the exe
3. Copy both into `%LOCALAPPDATA%\picsort\tools\` and rename `exiftool(-k).exe` to `exiftool.exe`

**The loading animation looks wrong.** Set `PICSORT_NO_ANIM=1`. Windows Terminal renders it best.

## Development

```powershell
git clone https://github.com/barigalasunil/pic-sort
cd pic-sort
python -m pip install -e . pytest
python -m pytest
```

Releases are built by GitHub Actions when a tag like `v0.2.0` is pushed. Publishing to PyPI uses Trusted Publishing, so no token is stored. The version number lives in `src/picsort/__init__.py`. The project page in `site/` is deployed to GitHub Pages by `.github/workflows/pages.yml`, and `assets/social-preview.png` is the image to upload under Settings, General, Social preview.

## License

MIT. See [LICENSE](LICENSE).
