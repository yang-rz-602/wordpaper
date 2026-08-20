# AGENTS.md

Windows-only IELTS vocabulary wallpaper tool. `wallpaper.py` picks a word → fetches dictionary data (dictionaryapi.dev) → downloads an image (loremflickr) → renders a 1440×2560 portrait wallpaper with Pillow → sets it as the desktop wallpaper via `ctypes`/`winreg`. `controller.py` is a tkinter floating window for prev/next navigation and offline TTS (pyttsx3 / Microsoft Zira).

## Layout

- `wallpaper.py` — main script and core module: progress management, dictionary lookup, image download/cache, rendering, wallpaper setting.
- `controller.py` — tkinter floating controller; imports `wallpaper` as `wp` and calls its functions.
- `controller.pyw` — no-console launcher entry (double-click target).
- `make_cover.py` — regenerates the repo cover image into `assets/cover.png` (same visual style as the wallpapers); change `COVER_WORD`/`COVER_ZH` to re-theme.
- `words.py` — `IELTS_WORDS`: list of `(english, 中文释义)` tuples, grouped by thematic comment sections; exposed via `get_words()`.
- `start_controller.bat` / `run_controller.cmd` — equivalent controller launchers (pythonw, ASCII-only); locate their own directory via `%~dp0`, hardcode `C:\Python314` TCL/TK paths.
- `install_task.bat` — registers the hourly `IELTSWallpaper` Windows scheduled task; ASCII-only and path-independent via `%~dp0`.
- `output/`, `cache/`, `progress.json` — generated at runtime, all gitignored.

## Commands

```bash
pip install -r requirements.txt   # only Pillow + pyttsx3; everything else is stdlib
python wallpaper.py               # next word, render + set wallpaper (default)
python wallpaper.py --prev        # previous word
python wallpaper.py --word X      # jump to a specific word
python wallpaper.py --reset       # clear progress
python controller.py              # launch controller UI (or double-click controller.pyw)
```

No tests, linter, typecheck, or CI exist. Manual smoke testing is the only verification.

## Architecture rules

- Dependency direction: `controller.pyw` → `controller.py` → `wallpaper.py` → `words.py`. Never import controller from wallpaper.
- Shared state lives in `progress.json` (`{"current_index": int}`); navigation wraps around modulo `len(words)`. Only `wallpaper.py` reads/writes it.
- Network failures must degrade gracefully, never crash: dictionary failure → empty info fields; image failure → deterministic seeded gradient (`make_fallback_bg`). Keep this pattern.
- Never run network/rendering work on the tkinter main thread — it freezes the window for up to ~45 s. `controller.py` generates wallpapers in a daemon thread and passes results back via a `queue.Queue` polled with `self.after(100, ...)`; tkinter widgets may only be touched from the main thread.
- `wallpaper.py` auto-deletes old files in `output/` after each successful run (`cleanup_output`), keeping only the active wallpaper.
- Launcher scripts must stay ASCII-safe where noted (`run_controller.cmd`); the PowerShell/schtasks snippets in README.md assume UTF-8 because the project path contains Chinese.

## Conventions

- Python 3.10+ (dev env 3.14). Windows-only by design: `ctypes`, `winreg`, tkinter, SAPI voices, hardcoded `C:/Windows/Fonts` paths. Don't add cross-platform abstractions unless asked.
- Comments, docstrings, and log messages are in Chinese. Files start with `# -*- coding: utf-8 -*-`. Always read/write files with UTF-8 explicitly.
- Logging is `print()` with `[info]/[warn]/[ok]/[error]` prefixes — no logging framework.
- Configuration is module-level constants at the top of `wallpaper.py` (`WALLPAPER_W/H`, `FONT_CJK`, `FONT_EN`).
- Wallpaper UI shows word in ALL-CAPS + lowercase; text blocks are horizontally and vertically centered.

## Gotchas

- Running `wallpaper.py` or `controller.py` has real side effects: it changes the machine's desktop wallpaper and mutates `progress.json`. Prefer reviewing code over executing it; reset progress with `--reset` if you clobber it.
- TTS runs `pyttsx3` in a background thread with a single cached engine (`self._tts`); re-init per call breaks pyttsx3 on Windows.
- External calls have 20–25 s timeouts; images are cached by MD5 of the word under `cache/`, so repeated runs are offline-safe.
- The tkinter init.tcl failure documented in README is why the .bat launchers set `TCL_LIBRARY`/`TK_LIBRARY` to `C:\Python314\...`.

## Docs

- `README.md` — full bilingual (中文/English) usage, Task Scheduler setup, customization, and troubleshooting. Read it before changing launcher scripts, scheduled-task behavior, or rendering layout.
