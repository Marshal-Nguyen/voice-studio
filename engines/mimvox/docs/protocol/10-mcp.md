# MCP server

`mimvox-mcp` (`crates/mcp`, a console binary next to `mimvox-server` in every installer) is a
[Model Context Protocol](https://modelcontextprotocol.io) server built on the official Rust SDK (`rmcp`). It is only a
client of the [HTTP API](09-http-api.md): it never starts or touches an engine, so it works against the app's API or
`mimvox-server`, on this computer or another one on the network.

```
mimvox-mcp [--url http://127.0.0.1:8765] [--token-file FILE] [--http ADDR [--http-allow-remote]]
mimvox mcp [the same arguments]
```

- **Transports.** stdio by default (one JSON-RPC message per line; logs go to stderr). `--http ADDR` serves streamable
  HTTP on `http://ADDR/mcp` instead (`ADDR` is `host:port`, or a port alone for `127.0.0.1:port`); an address other than
  loopback is refused without `--http-allow-remote`, since that endpoint has no authentication of its own and uses the
  API's token. Without `--http-allow-remote` only loopback `Host` headers are served. With `--http` it stops on the
  same signals as `mimvox-server`.
- **`mimvox mcp`** runs the `mimvox-mcp` next to the app binary as `mimvox serve` runs the server (on Unix in its
  place): `./Mimvox.AppImage mcp`. Windows: run `mimvox-mcp.exe` from the install folder.
- **API address**: `--url`, else `MIMVOX_URL`, else `http://127.0.0.1:8765` (plain HTTP; a path prefix is kept).
- **Token**: `MIMVOX_API_TOKEN`, else the file named by `--token-file`, else, only when the URL is loopback, the
  server's own `<data>/api/token` when it exists (the data folder found as the app finds it: `MIMVOX_DATA`,
  `location.toml`, the default). Sent as `Authorization: Bearer` with every request; none is needed on loopback
  unless the API requires one.
- **Events.** It keeps one `GET /events` stream open for its whole run (reconnecting 1-10 s after it drops) and records
  every job's latest progress event and its end event (`*.done`, `redub.transcript`, `*.paused`, `*.error`), so a
  wait can start after the job did. `engine.exited` ends every running job with `internal`; `ready` forgets them
  (job ids start again with a new engine).

## Tools

Each tool describes itself and its arguments to the client (`crates/mcp/src/server.rs`), and
[the user guide](../usage.md#use-mimvox-from-claude-and-other-ai-assistants-mcp) lists them. `engine_call` is `POST /rpc`, so every
engine method is in reach. What the descriptions leave out:

- Cancelling a tool call cancels its job (`tts.cancel`, `voices.design_cancel`, `book.cast_cancel`, `redub.cancel` or
  `video.cancel`). A tool that waits past its `timeout_s` answers `running` with the job, and the job goes on.
- **`speak`**: the result stays in `outputs`.
- **`export_video`**, **`export_subtitles`** without `dest`: next to `path` when it lies in an `outputs` folder, else
  `<data>/outputs/videos/` (the data folder read from the first source's path: `outputs`, `api/uploads` or `design`;
  `bad_request` when it is none of them), named after the source, or for parts sharing a folder after that folder (a
  book's title). A video gets `_2`, `_3`, ... when a file of that name exists (checked through `GET /files`).
- **`subtitle_video`**, **`respeak`** without `segments` run `redub.transcribe` first, then `redub.render` with the
  transcript's `language`. Progress: the transcription 0-50 (`respeak` 0-30), the render the rest; one timeout covers
  both.
- **`create_voice`**, **`voice_recordings`** `add`: `media.combine` of the files, then `dataset.add` of the result as
  part 1000 (or one past the highest part), as Record's "Use recordings you already have" does. A failed step deletes
  the voice `create_voice` made.
- **`train_voice`** `pause` and `cancel` without `job` take the training that runs (the latest running job whose last
  event, or start, is `train.*`); `cancel` discards the voice's paused run when none runs.
- **`manage_voice`** never falls back to a default voice.
- **Progress.** When a `speak`, `export_video`, `subtitle_video`, `export_subtitles`, `dub_video`, `transcribe`,
  `respeak`, `convert_voice` or `wait_job` call carries a `progressToken`, each progress event of its job becomes a
  `notifications/progress`: `pct` / `percent` out of 100 (`train.progress`, `book.progress`, `redub.progress`,
  `video.progress`, `voices.media.progress`), or the chunk count out of `segments` (`tts.chunk`), with the event name
  and stage as the message. Values only increase.
- **Errors** are tool results with `isError`: the text `<code>: <message>` and `structuredContent`
  `{"error":{"code","message","http_status","reason"?,"detail"?}}`, the code being the engine's (`bad_request`, `not_found`, `busy`, ...),
  the API's (`unauthorized` with how to give the token, `forbidden`, `too_large`, `timeout`) or the client's own:
  `unreachable` ("turn on the API in Mimvox Settings, or run `mimvox serve`"), `timeout`, `exists` (`download_file`
  would replace a file). A job that ended with an error makes the tool that waited for it answer that error.
- Paths in arguments and answers are on the API's machine. With a remote API, `upload_file` a local file before
  passing it to a method, and `download_file` the results.

## Resources

- `resources/list`: the latest 100 saved results (`outputs.list`), one resource per audio file and per video,
  `mimvox://file/<absolute path, percent-encoded>` with the MIME type and a description (kind, voice, length, text).
- Template `mimvox://file/{path}`: any file `GET /files` serves. `resources/read` returns it (base64 `blob`; text for
  `.txt`, `.srt`, `.vtt`, `.sbv`, `.json`) up to 32 MB; larger files are refused with a hint to use `download_file`.

The consent and licence rules of the API apply unchanged.
