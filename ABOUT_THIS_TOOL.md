# ForbiddenReader
### A Free, Offline Text-to-Speech Tool
**by Harlan "Bear" McGillem — Forbidden Cheese Development**

---

## The Story

Windows Narrator requires an activated copy of Windows. Mine isn't. So that was out.

I started looking for a free, offline text-to-speech tool that could read my documents back to me — mostly so I could proofread essays without staring at the same screen I wrote them on. Hearing your own writing is a different experience than reading it. You catch things.

I couldn't find exactly what I wanted. Everything either cost money, required an internet connection, phoned home to some cloud service, or sounded like a robot from 2003.

What I *did* find were the parts. There's an open-source TTS engine called **Piper** — built by the same people behind Home Assistant — that runs entirely on your machine and produces genuinely decent neural voice synthesis. The voices are trained on real recordings and hosted free on HuggingFace.

The problem was Piper is a command-line tool. No interface. You pipe text in, you get a WAV file out. Useful, but not practical for reading a 10-page essay.

So I built a wrapper around it. With the help of **Claude AI** (Anthropic's model), I designed and coded a full Python application that: loads your documents, cleans the text, sends it to Piper in chunks, and plays it back through your speakers — while the next chunk is already generating in the background so there are no gaps between paragraphs.

It turned into more than I expected.

---

## What It Does

- Loads **txt, md, docx, and pdf** files
- Converts them to clean plain text automatically
- Reads them aloud using **neural TTS voices** — no internet required
- Lets you pick from **5 bundled voices** (British male, British female, American male x3)
- Lets you **adjust reading speed** from 0.5x to 2.0x
- Can **save the full reading as a WAV file**
- Can **save the cleaned text** as a plain .txt file
- Has a **branded splash screen** because why not

Everything runs locally. No data leaves your machine. No accounts, no API keys, no subscriptions.

---

## What It's Built On

| Component | What it does |
|---|---|
| Python 3 | Core language |
| Piper TTS | Neural speech synthesis engine |
| python-docx | Reads Word documents |
| PyMuPDF (fitz) | Reads PDF files |
| Pillow | Logo and splash screen rendering |
| opencv-python | Splash video playback |
| tkinter | GUI (Python standard library) |
| winsound | Audio playback (Python standard library) |
| PyInstaller | Packages everything into a single .exe |
| Inno Setup | Wraps the .exe into a proper Windows installer |

The voices are ONNX neural network models from the [rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices) repository on HuggingFace, licensed for free use.

---

## For My Python Classmates Specifically

This is a real working packaged Windows application, not a script you run from the terminal.

The installer bundles Python, all dependencies, the TTS engine, and five voice models into one ~494MB setup file. A user with zero Python knowledge can install and run it.

If you want to look under the hood — the source `.py` is included. It is about 960 lines covering:

- A config system with a first-run setup wizard
- A producer-consumer threading pipeline for gapless audio playback
- File format converters for txt, md, docx, and pdf
- A tkinter GUI with custom dark styling
- A splash screen system running video and audio simultaneously

Feel free to read it, run it through Ghidra, break it, reverse engineer it, improve it, or tell me what I did wrong. That is literally the point of sharing it. I am learning. Critical feedback is useful. Bug reports are useful. "This would be better if..." is useful.

It was designed and coded collaboratively with Claude AI over several sessions. I brought the concept, the decisions, and the debugging. Claude brought the implementation muscle. That's an honest description of how it was made.

---

## Installing

1. Run `ForbiddenReader_Setup_v2.exe`
2. Pick an install folder or leave it as the default
3. Click Install
4. Launch from the desktop shortcut or Start Menu

No Python installation required on your end.

---

## Adding More Voices

The voice dropdown auto-detects any `.onnx` file in the install folder. To add a voice:

1. Browse voices and hear samples at: **https://rhasspy.github.io/piper-samples/**
2. Download the `.onnx` and `.onnx.json` pair for any voice you want
3. Drop both files into your install folder (e.g. `C:\Program Files\ForbiddenReader\`)
4. Restart the app — new voice appears in the dropdown

---

## Known Limitations

- Scanned PDFs (photo/image PDFs) will return empty — there is no text layer to extract
- High quality voices (cori, lessac) generate slower than medium voices — this is expected, they are larger models
- Windows only for now — Linux port is on the roadmap

---

## Contact / Portfolio

**Harlan "Bear" McGillem**
Forbidden Cheese Development
[sites.google.com/view/forbidden-cheese](https://sites.google.com/view/forbidden-cheese)

---

*Made because the tool I wanted didn't exist. Now it does.*
