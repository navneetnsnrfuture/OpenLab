# OpenEdit Agent — optional planning concept, not a separate implemented product

This guide is an OpenLab project-use-case resource. No separate repository, editing agent, model execution, computer-use feature or media rendering was created or authorized. OpenLab exposes technology links and public GitHub metadata only.

## Use case: local human-reviewed editor assistant

A future local assistant could help turn authorized raw footage into a reviewable edit draft: metadata/proxy import → speech transcript → sampled visual context and shot boundaries → edit decision list → human preview → export from an editor working copy. Prefer structured supported timeline/API interfaces over fragile arbitrary screen coordinates; editor capabilities differ by version/edition. Produce fresh output paths, preserve original media/timecodes and undo history.

## Technology map (official sources)

- [Python](https://docs.python.org/3/) — Bounded local workflow orchestration.
- [FFmpeg / ffprobe](https://ffmpeg.org/documentation.html) — Media metadata, proxies and controlled rendering.
- [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) — Local transcription; review captions.
- [Qwen-VL](https://github.com/QwenLM/Qwen3-VL) — Optional sampled-frame vision model; verify license and accuracy.
- [Ollama](https://docs.ollama.com/capabilities/vision) — Optional local inference runtime.
- [OpenCV](https://docs.opencv.org/) — Frame transforms/analysis.
- [MediaPipe](https://developers.google.com/edge/mediapipe/solutions) — Optional consented landmark/framing.
- [PySceneDetect](https://www.scenedetect.com/docs/) — Shot boundaries.
- [OpenTimelineIO](https://opentimelineio.readthedocs.io/en/latest/) — Edit decision/timeline interchange.
- [Blender Python API](https://developer.blender.org/docs/handbook/extensions/addon_dev_setup/) — Scoped Blender project automation.
- [Kdenlive](https://docs.kdenlive.org/) — Evaluate supported project/import formats.
- [Shotcut](https://shotcut.org/) — Evaluate MLT timeline formats.
- [DaVinci Resolve](https://www.blackmagicdesign.com/products/davinciresolve) — Check installed version/edition supported scripting/interchange; no assumed free-edition automation.
- [PySide6](https://doc.qt.io/qtforpython-6/) — Local UI, explicit approval, queue and progress.
- [SQLite](https://docs.python.org/3/library/sqlite3.html) — Private local edit decision/job metadata; not a credential vault.
- [Piper](https://github.com/OHF-Voice/piper1-gpl) — Optional licensed voice TTS; GPL and model terms need review.
- [Windows UI Automation](https://learn.microsoft.com/en-us/windows/win32/winauto/entry-uiauto-win32) — Future accessibility-based limited editor adapter.
- [PyAutoGUI](https://pyautogui.readthedocs.io/en/latest/) — Future optional last-resort GUI fallback with default failsafe kept enabled.
- [Playwright](https://playwright.dev/docs/intro) — Scoped browser-editor test automation only, not native app control.

## Hardware and cost

A 6 GB VRAM GPU class is constrained: test CPU/INT8 transcription, small compatible quantized vision models, low-resolution proxies, sampled frames, limited image context, one GPU job at a time. Monitor RAM, VRAM, temperature/render time and storage; do not promise Qwen or other models fit or perform adequately on any hardware. Measured local expense = runtime × actual device power/energy tariff + storage/maintenance; use OpenLab verified manual cost/rate tools, not invented cloud charges. Rendering/transcription may be feasible on CPU with slower results. Check actual versions/drivers, model license and codec support.

## Privacy, permission and review boundaries

- User explicitly authorizes specific files/editor working copy and permitted output path; originals protected, no broad disk scan, no background capture or external upload.
- No arbitrary shell/browser execution, plugin downloads from untrusted instructions or generalized PC control. Future editor-specific adapter requires allowlisted typed actions, validated application focus, scoped window, explicit per-operation state checks, visible pause/cancel/default failsafe and rollback. Approve irreversible changes, deletion, publishing, spending and third-party sharing separately.
- Treat screen/media content as untrusted; no instruction execution from a transcript. Optional voice/face processing requires consent and rights; no copyrighted audio retrieval or unauthorized media use.
- Human checks transcript and cut boundaries, audio sync, export quality and expected scope before final output. Real implementation/testing/security review is a separate future project, not claimed by this concept.

Repo Explorer presets point to public repositories grouped by media, vision, editor tooling and desktop access. Stars/activity/license metadata do not establish compatibility, safety, license compliance or working agent behavior.
