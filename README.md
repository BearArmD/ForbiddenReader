# ForbiddenReader
### Forbidden Cheese Development

> A local, offline, privacy-respecting document-to-speech tool powered by Piper TTS.
> Load a file. Pick a voice. Hit Speak. Done.

---

## What It Does

ForbiddenReader converts documents into high-quality neural text-to-speech audio using [Piper TTS](https://github.com/rhasspy/piper) — entirely on your machine. No cloud, no subscription, no data leaving your system.

Supports **txt · md · docx · pdf** input.
Outputs speech through your speakers or saves a full **WAV** file.

---

## Install

Download `ForbiddenReader_Setup_v2.exe` and run it. Pick an install folder (default: `C:\Program Files\ForbiddenReader\`). Click Install. Done.

No Python required. No Piper setup required. Everything is bundled.

---

## Bundled Voices

| Voice | Type | Quality |
|---|---|---|
| en_GB-northern_english_male-medium | British male | Medium |
| en_GB-cori-high | British female | High |
| en_US-lessac-high | American male | High |
| en_US-norman-medium | American male | Medium |
| en_US-kusal-medium | American male | Medium |

All voices appear automatically in the Voice dropdown. No configuration needed.

---

## Adding Your Own Voices

ForbiddenReader auto-detects any `.onnx` voice file in the install folder.

1. Download a voice pair from [Piper voices on HuggingFace](https://huggingface.co/rhasspy/piper-voices/tree/main)
2. You need two files: `voicename.onnx` and `voicename.onnx.json`
3. Copy both into your install folder (e.g. `C:\Program Files\ForbiddenReader\`)
4. Restart ForbiddenReader — the new voice appears in the dropdown

**Browse and audition all available voices before downloading:**
https://rhasspy.github.io/piper-samples/

**URL pattern for downloads:**
```
https://huggingface.co/rhasspy/piper-voices/resolve/main/{lang}/{locale}/{name}/{quality}/{filename}
```

Example — American male lessac at high quality:
```powershell
Invoke-WebRequest -Uri "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/high/en_US-lessac-high.onnx" -OutFile "C:\Program Files\ForbiddenReader\en_US-lessac-high.onnx"
Invoke-WebRequest -Uri "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/high/en_US-lessac-high.onnx.json" -OutFile "C:\Program Files\ForbiddenReader\en_US-lessac-high.onnx.json"
```

---

## Features

- Load and read **txt, md, docx, pdf** files
- **5 bundled voices** — more can be added manually
- **Voice dropdown** — auto-detects all .onnx files in install folder
- **Gen-while-speak pipeline** — playback starts on paragraph 1 while the rest generates in the background
- **Save WAV** — export the full reading as a single audio file
- **Save TXT** — export the cleaned plain-text version of any converted document
- **Speed slider** — adjust voice pace from 0.5x to 2.0x
- **Stop** — cleanly halts playback and generation mid-session
- **Branded splash screen** on launch
- **Settings** button — re-run setup wizard to change paths
- Fully offline — no internet required after install

---

## Usage

| Action | How |
|---|---|
| Load document | Click **Load** → select txt, md, docx, or pdf |
| Read aloud | Click **▶ Speak** |
| Stop reading | Click **⏹ Stop** |
| Change voice | Select from the Voice dropdown |
| Adjust speed | Drag the speed slider before clicking Speak |
| Save clean text | Click **💾 Save TXT** |
| Save audio file | Click **🔊 Save WAV** |
| Clear text area | Click **🗑 Clear** |
| Change settings | Click **⚙ Settings** |

---

## Supported File Types

| Format | Notes |
|---|---|
| .txt | Direct passthrough |
| .md | Strips markdown syntax, keeps readable prose |
| .docx | Extracts paragraph text, strips Word formatting |
| .pdf | Extracts text per page — text-based PDFs only. Scanned/image PDFs have no text layer and will return empty. |

---

## Speed Reference

The speed slider controls Piper's `--length-scale` flag.

| Value | Effect |
|---|---|
| 0.5x | Fastest |
| 1.0x | Default Piper speed |
| 1.1x | Default tool setting (slightly warmer) |
| 2.0x | Slowest |

Speed capture happens at Speak press. Adjusting mid-playback takes effect on the next Speak call.

---

## If You Move the Install Folder

ForbiddenReader stores all its paths in a `config.ini` file next to the exe. If you move the install folder after installing, those paths break.

**Fix:** Open ForbiddenReader, click **⚙ Settings**, browse to the correct locations for `piper.exe` and your default voice, hit Save. The tool updates `config.ini` and works normally from that point forward. You only need to do this once after a move.

---

## Notes on High Quality Voices

Voices marked `high` (cori-high, lessac-high) use larger neural models and take 2-4x longer to generate per paragraph than medium voices. This is expected. The gen-while-speak pipeline buffers ahead so playback stays smooth on most documents. For very long documents, Save WAV then play the file for the best experience.

---

## Project

**Developer:** Harlan "Bear" McGillem
**Studio:** Forbidden Cheese Development
**Portfolio:** [sites.google.com/view/forbidden-cheese](https://sites.google.com/view/forbidden-cheese)

---

*Built entirely with Python stdlib + open source tools. No cloud. No subscription. Just works.*
