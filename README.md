# Image Recognition Server Launcher

A one-button Windows app that starts/stops your `server.py` backend, built
into a standalone `.exe` automatically by GitHub Actions.

## 1. Set up the repo

```
image-server-launcher/
├── launcher.py          <- the GUI (already written, don't need to touch)
├── server.py             <- YOUR actual backend code goes here
├── requirements.txt       <- list of packages server.py imports
└── .github/workflows/build.yml   <- builds the .exe on every push
```

1. Create a new GitHub repo and push these files, replacing the placeholder
   `server.py` with your real one.
2. Open `requirements.txt` and list every package `server.py` imports
   (e.g. `flask`, `opencv-python`, `numpy`, `tensorflow`).
3. Open `launcher.py`, find the **SERVER DEPENDENCIES** comment block near
   the top, and add plain `import` lines matching the same packages
   (e.g. `import flask`, `import cv2`, `import numpy`). This is required —
   `server.py` runs dynamically at startup, so PyInstaller can't see its
   imports unless they're also imported here directly.

## 2. Push and let GitHub build it

```
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin <your-repo-url>
git push -u origin main
```

Pushing to `main` triggers `.github/workflows/build.yml`, which runs on a
Windows GitHub-hosted runner and produces `ImageServerLauncher.exe`.

## 3. Download the .exe

GitHub repo → **Actions** tab → latest **Build Windows EXE** run →
**Artifacts** section at the bottom → download `ImageServerLauncher-windows.zip`
→ unzip to get `ImageServerLauncher.exe`.

(Artifacts require being logged into GitHub to download. If you want a
public download link instead, tell me and I'll add a step that attaches
the exe to a GitHub Release on tagged pushes.)

## How it works

- Double-clicking the exe opens a window with **Start Server** / **Stop
  Server** buttons — no terminal ever appears.
- Internally, clicking Start relaunches the same exe in the background
  with a hidden flag; that hidden mode runs your `server.py` and skips the
  GUI entirely. No separate Python install is needed on the machine
  running the `.exe` — everything is bundled in.
- Server output/errors go to `server.log` next to the exe, for your own
  debugging — not shown to the user.

## What this does and doesn't hide

- **Hides:** the console window and the raw `.py` source (once compiled,
  the `.exe` doesn't ship `server.py` as a plain readable file).
- **Doesn't provide:** strong protection against a determined person with
  reverse-engineering tools (PyInstaller exes can be unpacked). If you
  need stronger IP protection later, that's a separate, bigger step
  (code obfuscation / Cython compilation) — let me know if you get there.

## Troubleshooting

- **Exe builds but crashes / does nothing when you click Start:** almost
  always a missing dependency. Check `server.log`. Add the missing
  package to both `requirements.txt` and the import block in `launcher.py`.
- **Model files / data files server.py needs:** add extra `--add-data`
  flags to `build.yml` for each file/folder, e.g.
  `--add-data "model.h5;."`.
