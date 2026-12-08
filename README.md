# Chrono Thumbnails

Chrono Thumbnails makes a thumbnail sheet of every video in a folder: one picture holding many small frames from the whole
film, with the time on each frame, so you can see what is in a film without opening it. You add your films, press Start,
and each one gets a sheet. You do not have to say how many rows a film needs: the program works that out per video, from
its length and its shape.

It runs on Linux and Windows, 64-bit, in a dark or a light theme.

![A thumbnail sheet made by Chrono Thumbnails](art/readme/sheet-example.jpg)

*A sheet made with the Default profile. The frames come from [Tears of Steel](https://mango.blender.org/) (CC BY 3.0,
Blender Foundation).*

![The main window (dark theme)](art/readme/main-window-dark.png)

*The main window, dark theme: the list of films, Start and Stop, and the Settings button under Clear All.*

![The main window (light theme)](art/readme/main-window-light.png)

*The same window in the light theme.*

## Using it

1. Add films with **Add Folders**, **Add Files** or **Add URL**, or drop them on the window.
2. Choose a profile, a saved set of everything a sheet looks like, or open **Settings** (Ctrl+S) and change it.
3. Press **Start**.
4. Each sheet is saved next to its video, under the video's own name: `clip.mp4.jpg`. To put them all in one folder
   instead, choose **in this folder** on the **Files** page of **Settings**.

## What it does

1. **Works out the grid per video:** you give the largest sheet size and the longest time that may pass between two
   frames; the program decides how many rows and columns this film gets, so a long film gets more frames than a short
   one, up to the largest grid you allow. Past that, the frames simply lie further apart.
2. **Or you decide:** the Simple grid (the program calls a grid a *matrix*) takes your own columns, rows and tile size.
   The Special matrix lays out tiles of different sizes: thirty ready-made patterns, or one you draw yourself.
3. **Every frame stands upright,** whatever rotation is stored in the file; videos from a phone are often stored
   sideways.
4. **The frames you want:** leave a part of the start and the end out, take the frames of the first and the last part
   of the film closer together or further apart, use one fixed number of seconds between frames, or let every frame
   shift a little by chance, so the same film gives another sheet each run.
5. **The look you want:** your own header text with the film's own values in it, the time on every frame in the corner
   you pick, white borders, a drop shadow, a cut corner, a watermark, a background colour or picture, black-and-white
   frames.
6. **One picture per frame** as well, when you switch that on under **Extra files** in **Settings**.
7. **One picture per run,** holding every sheet of that run, also a switch under **Extra files**.
8. **Long films in parts:** with one frame every so many seconds, a film that needs more tiles than fit on one sheet can
   be given a sheet per part: choose *several sheets* under *When they do not fit the grid* on the **Moments** page.
9. **Films by web address:** an address of the film itself, starting with `http`, `https`, `ftp`, `ftps`, `sftp`,
   `rtmp`, `rtmps`, `rtsp`, `rtsps`, `mms`, `mmsh` or `srt`. A page of a video site is not an address of a film, so
   that does not work.
10. **Profiles** for everything above: make them, save one under another name, rename them, and take them to another
   computer with Import and Export.
11. **One bad file never stops a run:** a file that cannot be read fails alone and the run goes on to the next.

Videos are files with one of 32 known extensions (`.mp4`, `.mkv`, `.mov`, `.avi`, `.webm` and the rest), and you say
which of them count. A sheet is saved as `.jpg`, `.png`, `.bmp` or `.tiff`. There is no macOS version, and no command
line: it is a window program.

### The sheets remember the film

Hidden at the end of the picture file, where a picture viewer never looks, a sheet carries the film it was made from
and, for every thumbnail on it, the moment it was taken from and the place it sits in the picture. A viewer that knows
about this can start the film at the moment of the thumbnail you click. The picture itself stays an ordinary `.jpg`,
`.png`, `.bmp` or `.tiff` that opens anywhere. The one picture that holds a whole run carries nothing of this, because
it belongs to no single film.

## The windows

![The Settings window on the Layout page (dark theme)](art/readme/settings-layout-dark.png)

*Settings, Layout: the sidebar holds the five parts of a profile, in the order a sheet is made, and the pages that are the
same for every profile. The row at the top chooses the profile and makes, renames and deletes profiles; ⋮ holds Save as,
Import and Export. The pane at the right draws the sheet as numbered tiles for a video of the length and shape you set, at
once with every change, and Preview makes the real sheet of a film.*

![The Settings window on the Layout page (light theme)](art/readme/settings-layout-light.png)

*The same page in the light theme.*

![The Moments page (dark theme)](art/readme/settings-moments-dark.png)

*Moments: which moments the frames are taken from, what is left out at the start and the end, where the frames fall closer
together, and in which order the sheet is filled; each tile in the drawing shows its time. What does not apply is greyed,
and says why when you point at it.*

![The Files page (light theme)](art/readme/settings-files-light.png)

*Files, light theme: where the sheets go, under what name, what happens when a sheet is already there, and in which picture
format. Extra files and Program hold the extra pictures, the colours, which file types count as a video, and how long one
sheet may take.*

## Installing

Download the package for your system from the
[releases page](https://github.com/rob-vandenberg/chrono-thumbnails/releases):

| System | Package |
|---|---|
| Debian, Ubuntu, Linux Mint and others | `chrono-thumbnails-<version>-amd64.deb` |
| Fedora and others | `chrono-thumbnails-<version>-x86_64.rpm` |
| Windows | `chrono-thumbnails-<version>-x64-setup.exe` |

On Linux, install the package with your package manager, so ffmpeg comes along when it is missing, for example:

```bash
sudo apt install ./chrono-thumbnails-1.2.87-amd64.deb
```

```bash
sudo dnf install ./chrono-thumbnails-1.2.87-x86_64.rpm
```

Both are built and tested for 64-bit x86, in Ubuntu 22.04 and Fedora 43. On Fedora, `ffmpeg-free` works but reads fewer
kinds of video than the `ffmpeg` of RPM Fusion. Where ffmpeg is in no repository at all, install ffmpeg and ffprobe
yourself first.

On Windows, run the setup. It brings ffmpeg along when the computer has none.

## Running from source

You need Python 3.14, and ffmpeg and ffprobe on the PATH. On Linux, Qt needs a handful of X and Wayland libraries as
well; they are listed as the package's dependencies in [packaging/nfpm.yaml](packaging/nfpm.yaml). Python 3.14 is newer
than many systems carry; get it from [python.org](https://www.python.org/downloads/) when your own package manager has
no 3.14 yet.

On Linux:

```bash
git clone https://github.com/rob-vandenberg/chrono-thumbnails.git
```

```bash
cd chrono-thumbnails && python3.14 -m venv .venv && .venv/bin/pip install -e .
```

```bash
./chrono-thumbnails.sh
```

`./install.sh` adds a menu entry.

On Windows:

```bat
git clone https://github.com/rob-vandenberg/chrono-thumbnails.git
cd chrono-thumbnails
py -3.14 -m venv .venv
.venv\Scripts\pip install -e .
chrono-thumbnails.bat
```

`powershell -ExecutionPolicy Bypass -File install.ps1` adds a Start menu entry.

## Licence

Copyright © 2026 Rob Vandenberg.

Chrono Thumbnails is free software under the
[GNU Affero General Public License, version 3 only](LICENSE).

1. The films in the pictures above are the Blender open movies [Tears of Steel](https://mango.blender.org/) and
   [Sintel](https://durian.blender.org/) (CC BY 3.0, Blender Foundation).
2. The program draws with [Noto Sans Mono](src/chrono_thumbnails/ui/fonts/OFL-NotoSansMono.txt) and
   [Roboto Mono](src/chrono_thumbnails/ui/fonts/OFL.txt), under the SIL Open Font License.
3. ffmpeg and ffprobe are not part of this program. The Windows setup carries a build of them, with their own licence
   and the address of their source beside it; see [ffmpeg.org](https://ffmpeg.org/legal.html).

Found something wrong, or something missing? Open an issue on this repository.
