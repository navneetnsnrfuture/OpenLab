/** OpenEdit is a planning concept, not an implemented or executed editor agent. */
export const openEditResources=[
 {name:"Python",role:"Orchestrate bounded jobs, validated paths and local metadata; no arbitrary generated scripts.",url:"https://docs.python.org/3/"},
 {name:"FFmpeg / ffprobe",role:"Read media metadata, proxy transcode, audio/video processing and validated output. Use only authorized input/output paths; avoid remote URLs and overwrite.",url:"https://ffmpeg.org/documentation.html"},
 {name:"Faster Whisper",role:"Local speech-to-text with small/quantized model candidates; benchmark word accuracy and latency, then review subtitles.",url:"https://github.com/SYSTRAN/faster-whisper"},
 {name:"Qwen-VL",role:"Optional visual context from consented sampled frames; model decisions remain suggestions. Check model license and VRAM.",url:"https://github.com/QwenLM/Qwen3-VL"},
 {name:"Ollama",role:"Optional local inference runtime for supported vision models. Use localhost only and test memory limits.",url:"https://docs.ollama.com/capabilities/vision"},
 {name:"OpenCV",role:"Frame sampling, transformations, visual comparison; avoid treating heuristics as semantic truth.",url:"https://docs.opencv.org/"},
 {name:"MediaPipe",role:"Optional landmarks/framing assistance with consent; no covert surveillance or identity recognition.",url:"https://developers.google.com/edge/mediapipe/solutions"},
 {name:"PySceneDetect",role:"Suggest scene boundaries from cuts and fades; review the cut list rather than deleting media.",url:"https://www.scenedetect.com/docs/"},
 {name:"OpenTimelineIO",role:"Interchange edit decisions and referenced media, preserve undoable timeline drafts; verify editor adapter support.",url:"https://opentimelineio.readthedocs.io/en/latest/"},
 {name:"Blender Python API",role:"Optional controlled timeline/scene automation within a sandboxed copy of an authorized project.",url:"https://developer.blender.org/docs/handbook/extensions/addon_dev_setup/"},
 {name:"Kdenlive",role:"Candidate editor: evaluate project import/export and MLT-compatible workflows for your version.",url:"https://docs.kdenlive.org/"},
 {name:"Shotcut",role:"Candidate MLT-based editor; check official file and timeline compatibility, not assumed general automation API.",url:"https://shotcut.org/"},
 {name:"DaVinci Resolve",role:"Commercial/editor-specific option; verify installed edition/version and officially supported scripting/import workflows.",url:"https://www.blackmagicdesign.com/products/davinciresolve"},
 {name:"PySide6",role:"Local project UI, job queue, review dialogs, progress and cancel controls; review Qt distribution terms.",url:"https://doc.qt.io/qtforpython-6/"},
 {name:"SQLite",role:"Explicit local project index, edit decision list and job provenance using owner-only database files; no secret vault.",url:"https://docs.python.org/3/library/sqlite3.html"},
 {name:"Piper",role:"Optional local TTS with licensed voice files and informed consent; review GPL distribution and voice-model licenses separately.",url:"https://github.com/OHF-Voice/piper1-gpl"},
 {name:"Windows UI Automation",role:"Future native adapter limited to explicit user-approved editor window/accessibility controls; no generalized desktop control.",url:"https://learn.microsoft.com/en-us/windows/win32/winauto/entry-uiauto-win32"},
 {name:"PyAutoGUI",role:"Future last-resort UI fallback with foreground confirmation and preserved fail-safe; not installed or used by OpenLab.",url:"https://pyautogui.readthedocs.io/en/latest/"},
 {name:"Playwright",role:"Future browser-based editor testing only in a scoped test context; not a native desktop automation replacement.",url:"https://playwright.dev/docs/intro"}
] as const;
export const openEditWorkflow=[
 "Import a user-authorized copy of source footage into a private local project; record codec, duration and frame rate with media metadata.",
 "Create low-resolution proxies and extract audio locally; measure CPU/GPU time, storage and power.",
 "Generate a transcript, optional sampled-frame descriptions and scene boundaries; user reviews accuracy and rights.",
 "Build an undoable timeline draft (OTIO or supported editor format), preserving original files and original timecodes.",
 "Preview the proposed cuts, captions, framing and transitions; require approval before applying to editor copy or rendering.",
 "Render a test clip to a fresh output path, verify duration/audio sync and quality, then render final after user review."
];
export const openEditSafety=[
 "No computer-use, local device access, model inference, media upload, file manipulation, arbitrary scripts, editor API or browser action is implemented in OpenLab concept guide.",
 "Future desktop automation must target a user-approved app/window and working copy, use typed allowlisted actions, verify state after each action, have visible pause/cancel/fail-safe, and ask before irreversible or externally visible operations. Treat screen/media text as untrusted.",
 "Keep footage/transcripts/voice data local by default; no private model upload or voice/face cloning without explicit consent. Respect music/media and voice/model licenses. Never bypass licensing or protections.",
 "6 GB VRAM class: start with CPU/INT8 speech recognition, downsampled proxy frames and small compatible quantized visual models; run one workload at a time, cap context/photo resolution and monitor RAM/VRAM/temperature. Exact fit/performance depends on model, driver, codec and input; no benchmark or claim that a complete editor agent runs on this hardware."
];
