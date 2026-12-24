# Engine protocol (app <-> engine)

The desktop app (`crates/desktop/`, Rust) starts the ML engine (`engine/`, Python) as a child process and talks to it
over **stdin/stdout, one JSON object per line (UTF-8, `\n`-terminated)**. The engine writes logs only to **stderr**.
Audio is never sent inline: both sides exchange **absolute file paths** (WAV, mono, 16-bit PCM unless stated).

**Where things are written down.** The parameters, results, defaults and errors of every method and the data of every
event are in [`crates/api/openapi/methods.json`](../../crates/api/openapi/methods.json) and nowhere else. The API serves
it as `/openapi.json`, and `/docs` shows it as a page. These files have what that table cannot say: how the process,
the messages, the files on disk and the pipelines behind the methods work; a method with
nothing to add to the table is not in them. Rust types live in
`crates/engine-client/src/protocol.rs`, Python handlers in `engine/src/mimvox_engine/`. A change to the protocol
changes the table, these files where they describe the behaviour, and both sides.

| File | What is in it |
| --- | --- |
| [Process and messages](01-messages.md) | how the engine starts and stops, message shapes, errors, `hello`, the language of its sentences |
| [Runtime and data folder](02-data.md) | `runtime.toml`, Intel GPUs, where the data folder is and what is in it, setup and moving |
| [Voices](03-voices.md) | import, design, voice bundles, reference clips, media files |
| [Recording and training](04-recording.md) | languages, reading texts, recorded parts, noise removal, training |
| [Speech](05-speech.md) | `tts.generate`, the speech models, speech marks, native accent, reference language |
| [Results and export](06-results.md) | saved results, the watermark, audio formats, video and subtitle export |
| [Audiobooks](07-books.md) | documents, books, character voices, resuming |
| [Redub](08-redub.md) | transcribing, translating, dubbing, the video result |
| [HTTP API](09-http-api.md) | `mimvox-server`, the app's API, the token, endpoints |
| [MCP server](10-mcp.md) | `mimvox-mcp`, its tools and resources |
