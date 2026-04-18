# ForbiddenReader — Dev Notes
### Forbidden Cheese Development | Bear + Claude Working Document

---

## Current Status — v2 (April 2026)

| Feature | Status |
|---|---|
| Load txt / md / docx / pdf | Working |
| Gen-while-speak pipeline (queue depth 8) | Working |
| Speed slider (0.5x to 2.0x) | Working |
| Stop mid-playback + mid-gen | Working |
| Save TXT | Working |
| Save WAV (full doc, concatenated, popup on finish) | Working |
| Clear | Working |
| FC Logo in toolbar | Working — 40px top right |
| Voice dropdown (auto-detect .onnx in install folder) | Working |
| Splash screen — muted video + WAV audio via winsound | Working |
| First-run config wizard | Working |
| Settings button (re-opens wizard) | Working |
| Inno Setup installer (bundles everything) | Working |
| VLC dependency | REMOVED in v2 |

---

## Source File Locations (Bear's Machine)

```
D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\
    ForbiddenReader.py          -- main script (latest)
    ForbiddenReader.exe         -- PyInstaller build (copy from C:\Users\b3ar\dist\ after each build)
    ForbiddenReader_v2.iss      -- Inno Setup script
    ForbidLogo2.png             -- brand logo
    SplashVideo.mp4             -- splash video, no audio track
    SplashSound.wav             -- splash audio, extracted from original Splash.mp4 via CapCut
    piper\                      -- entire piper folder, all deps bundled
        piper.exe
        espeak-ng.dll
        onnxruntime.dll
        onnxruntime_providers_shared.dll
        piper_phonemize.dll
        libtashkeel_model.ort
        espeak-ng-data\
        en_GB-northern_english_male-medium.onnx + .json
        en_GB-cori-high.onnx + .json
        en_US-lessac-high.onnx + .json
        en_US-norman-medium.onnx + .json
        en_US-kusal-medium.onnx + .json
    Output\
        ForbiddenReader_Setup_v2.exe    -- final distributable (~494MB)
```

---

## Rebuild Sequence (for future updates)

1. Edit `ForbiddenReader.py` as needed
2. Run PyInstaller:
   ```powershell
   python -m PyInstaller --onefile --windowed --name ForbiddenReader "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\ForbiddenReader.py"
   ```
3. Copy new exe into source folder:
   ```powershell
   Copy-Item "C:\Users\b3ar\dist\ForbiddenReader.exe" "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\ForbiddenReader.exe" -Force
   ```
4. Open Inno Setup Compiler (Desktop shortcut), load `ForbiddenReader_v2.iss`, press F9
5. New installer lands in `Output\ForbiddenReader_Setup_v2.exe`

**Inno Setup location:** `C:\Users\b3ar\AppData\Local\Programs\Inno Setup 6\`
**ISCC.exe command line:**
```powershell
& "$env:USERPROFILE\AppData\Local\Programs\Inno Setup 6\ISCC.exe" "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\ForbiddenReader_v2.iss"
```

---

## Architecture

### Config System
- `config.ini` lives next to the exe (in install folder or next to .py during dev)
- Written by Inno Setup `[Code]` section `WriteConfig()` at install time
- Keys: `piper_exe`, `voice_model`, `logo_path`, `splash_video`, `splash_wav`
- First-run wizard fires only if config is missing or `piper_exe` path is broken
- Settings button re-opens wizard at any time

### Splash Screen (v2 — no VLC)
- Video: `SplashVideo.mp4` — silent MP4, played via opencv frame loop
- Audio: `SplashSound.wav` — extracted from original Splash.mp4 via CapCut
- Audio plays via `winsound.PlaySound(SPLASH_WAV, winsound.SND_ASYNC | winsound.SND_FILENAME)`
- Both fire simultaneously on splash start
- Any click or keypress skips early
- winsound.SND_PURGE called on cleanup to stop audio if skipped

### Why split video and audio
- Original Splash.mp4 used VLC (python-vlc) for audio — required VLC installed on user machine
- winsound cannot play MP4 audio — WAV only
- Solution: extract audio to WAV in CapCut, export muted video separately
- Result: zero external dependencies for splash

### Audio Pipeline (speak)
Producer-consumer threading with `queue.Queue(maxsize=8)`:
- `_producer` thread: iterates chunks, calls piper.exe per chunk, puts WAV paths in queue
- `_consumer` thread: pulls WAVs, plays via `play_stoppable()`, deletes temp files
- `play_stoppable()`: `winsound.SND_ASYNC` + 50ms polling loop checking `stop_flag`
- Queue depth 8 keeps high-quality voices (cori-high, lessac-high) smooth on long docs

### Text Chunking
`build_chunks()` splits on `\n\n`, merges paragraphs under `MIN_CHUNK` (120 chars).
Prevents short header lines generating separate piper calls.

### Piper Bundling (v2 fix)
v1 only bundled `piper.exe` — missing DLLs caused silent `Piper error:` on launch.
v2 uses wildcard in `[Files]`: `Source: "...\piper\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs`
This grabs everything: exe, all DLLs, all voices, `espeak-ng-data\` folder.

### Voice Scanner
`scan_voices()` lists all `.onnx` files in same folder as `piper.exe` at startup.
Dropdown auto-populates — drop any `.onnx` + `.onnx.json` pair in install folder and restart.

---

## v1 → v2 Changes

| Issue | v1 | v2 |
|---|---|---|
| Missing piper DLLs | Only piper.exe bundled | Entire piper folder bundled via wildcard |
| VLC dependency for splash | Required VLC install | Removed — WAV via winsound |
| Splash audio latency | WASAPI cold-start gap | winsound WAV has no cold-start |
| Splash files | Single Splash.mp4 with audio | SplashVideo.mp4 (muted) + SplashSound.wav |
| Config keys | splash_mp4 | splash_video + splash_wav |
| Installer size | ~476MB | ~494MB (piper DLLs added) |

---

## Known Limitations

- **Scanned PDFs** — image-only PDFs return empty. No OCR capability. Text-based PDFs only.
- **Speed mid-playback** — slider captures at Speak press. Adjusting mid-play takes effect next Speak call.
- **High voice generation speed** — cori-high and lessac-high take 2-4x longer per chunk than medium voices. Working as designed — larger models, more compute.
- **WAV save time** — sequential generation, no parallelism. ~1 min per 2600 words at medium quality. High quality voices take longer.
- **Windows only** — PyInstaller build targets Windows. Linux port planned for v3.

---

## Packaging Notes

- **PyInstaller**: `--onefile --windowed` — single exe, no console window
- **Inno Setup 6.7.1** — installer builder, non-commercial use
- Installer writes `config.ini` via Pascal `[Code]` section using `ExpandConstant('{app}')` — paths are correct regardless of what install folder user picks
- Installer uses `replacesameversion` equivalent via `ignoreversion` flag — always overwrites files on reinstall

---

## Roadmap

### v3 — Linux (Debian)
- Port to Debian — separate build chain
- Replace `winsound` with `pygame` or `sounddevice` for audio
- Replace `winsound.SND_ASYNC` TTS playback with platform-appropriate lib
- Package as `.deb` instead of Inno Setup
- Piper has Linux builds — core engine works

### Future Feature Ideas
- First-run broken-path detection with auto Settings prompt (instead of silent Piper error)
- Voice reload button (rescan without restart)
- Remember last used voice across sessions
- Word/paragraph position tracking (highlight current paragraph while reading)
- OCR for scanned PDFs (would add tesseract or similar dependency)
- Dark/light theme toggle
- Drag-and-drop file loading

---

## Session History Summary

**v1 session (April 2025):**
- Built from scratch — file conversion pipeline, TTS engine, producer-consumer audio queue, splash screen, speed control, save WAV, save TXT, FC branding, first-run wizard, Settings button, voice dropdown, PyInstaller packaging, Inno Setup installer

**v2 session (April 2026):**
- Fixed critical v1 bug: missing piper DLLs — entire piper folder now bundled
- Removed VLC dependency — splash audio now uses winsound + WAV
- Split splash into SplashVideo.mp4 + SplashSound.wav
- Updated config system to support new splash keys
- Updated wizard with separate video/audio browse fields
- Rebuilt installer, confirmed working

---

*Last updated: April 2026*
