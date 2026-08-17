---
name: wweb-mcp
description: Install, run, pair, and use the WhatsApp Web MCP server (pnizer/wweb-mcp, npm package wweb-mcp). Use when the user wants to send WhatsApp messages programmatically, wire WhatsApp into MCP clients like this TUI or Claude Desktop, look up WhatsApp contacts/numbers, or troubleshoot the wweb-mcp API/MCP server. Covers the two-part whatsapp-api + mcp (api mode) deployment, QR pairing, REST endpoints, known bugs, and Windows/TUI gotchas.
---

# wweb-mcp (WhatsApp Web MCP)

Unofficial bridge from WhatsApp Web to MCP (via whatsapp-web.js). Enables automated messaging, contact search, and group management. Not affiliated with WhatsApp; testing only; ban risk exists.

## Architecture: always use two-part deployment

Never use `-m mcp -c standalone` with AI clients - they spawn multiple processes, each opens its own Puppeteer session against the same WhatsApp auth, and it breaks. Instead run two processes:

1. WhatsApp API server - the single holder of the Puppeteer/WhatsApp Web session (REST, port 3001).
2. MCP server in `api` mode - the thin client of that REST API that you register with MCP clients.

Install and start the API server (first run prints a QR and an auto-generated API key):

    npm install -g wweb-mcp
    wweb-mcp -m whatsapp-api -s local -a /path/to/auth --log-level info

The API key appears in logs and is persisted at <auth>/api_key.txt.

## Skill-local runtime layout

Keep the launchers and persisted WhatsApp session together under the skill root:

    wweb-mcp/
      SKILL.md
      scripts/start-whatsapp-server.cmd
      scripts/stop-whatsapp-server.cmd
      runtime/wwebjs_auth/

Resolve the skill root as the directory containing this `SKILL.md`. Use the bundled launchers instead of rebuilding commands. They resolve `runtime/wwebjs_auth` relative to their own location, so the skill folder can move as a unit. Treat `runtime/wwebjs_auth` as private runtime state: it contains the API key and authenticated browser session. Never print, publish, commit, or copy it into a shared skill distribution.

Start the MCP server (api mode) - this is what MCP clients launch:

    wweb-mcp -m mcp -s local -c api -t command --api-base-url http://localhost:3001/api --api-key <KEY>


## QR pairing (first run only)

- Server prints a fresh QR into its log every ~40s (ANSI block art). Codes expire quickly - render/scrape immediately and tell the user to scan fast.
- Phone: WhatsApp > Settings > Linked Devices > Link a Device.
- With `-s local`, the session persists in <auth>/session; later starts auto-authenticate without QR.
- If logs show authentication successful but /api/status says disconnected, the client is still initializing - wait for client ready.

## REST API (base http://localhost:3001/api, header Authorization: Bearer <key>)

- GET /status - {"status":"connected"|"disconnected","info":{...}}; 503 = client not ready, retry.
- POST /send - {"number":"905321123456","message":"hi"}. Number = international, no + or leading zeros (TR: 90 + 10 digits). Verified working after patch below.
- GET /contacts - [{name,number}]; contains junk entries, filter number.length <= 12 for real ones.
- GET /contacts/search?query= - best way to resolve a contact name to a number.
- GET /chats - works after applying the `whatsapp-web.js` patch below.
- GET /messages/{number}?limit= - uses the same patched chat serialization path.

## Patch `get_chats` / `get_messages` HTTP 500

Symptom: `/api/status` is connected, but `/api/chats` or the MCP `get_chats` tool returns HTTP 500 with `Failed to fetch chats: r` or `Failed to fetch messages: r`.

Cause: `wweb-mcp` 0.2.3 permits `whatsapp-web.js` 1.34.7. WhatsApp Web changed some message-key fields from `_serialized` to `$1` and introduced LID (`@lid`) chat IDs. `getChatModel()` can pass an absent key to IndexedDB; Puppeteer exposes the resulting `DataError` as the minified `r: r`. `getChats()` uses fail-fast `Promise.all`, so one malformed chat rejects the complete list.

Apply upstream PR [wwebjs/whatsapp-web.js#201850](https://github.com/wwebjs/whatsapp-web.js/pull/201850). Stop the WhatsApp API server first. In PowerShell:

    $npmRoot = (npm root -g).Trim()
    $wwRoot = Join-Path $npmRoot 'wweb-mcp\node_modules\whatsapp-web.js'
    $utils = Join-Path $wwRoot 'src\util\Injected\Utils.js'
    $backup = "$utils.pre-pr201850.bak"
    $patch = Join-Path $env:TEMP 'whatsapp-webjs-pr201850.patch'

    if (-not (Test-Path -LiteralPath $utils)) {
        throw "whatsapp-web.js Utils.js not found: $utils"
    }
    if (-not (Test-Path -LiteralPath $backup)) {
        Copy-Item -LiteralPath $utils -Destination $backup
    }
    if (Select-String -LiteralPath $utils -SimpleMatch 'getMsgKeyId = (key)' -Quiet) {
        Write-Output 'PR #201850 is already applied'
    } else {
        Invoke-WebRequest `
          -Uri 'https://github.com/wwebjs/whatsapp-web.js/pull/201850.patch' `
          -OutFile $patch
        git -C $wwRoot apply --check $patch
        if ($LASTEXITCODE -ne 0) { throw 'PR #201850 does not apply cleanly' }
        git -C $wwRoot apply $patch
        if ($LASTEXITCODE -ne 0) { throw 'Failed to apply PR #201850' }
    }
    node --check $utils
    if ($LASTEXITCODE -ne 0) { throw 'Patched Utils.js failed syntax validation' }

Restart the WhatsApp API server so Node loads the patched dependency. Verify REST before MCP:

    $key = (Get-Content '<auth>\api_key.txt' -Raw).Trim()
    $headers = @{ Authorization = "Bearer $key" }
    Invoke-RestMethod 'http://127.0.0.1:3001/api/status' -Headers $headers
    $chats = Invoke-RestMethod 'http://127.0.0.1:3001/api/chats' -Headers $headers
    "chat count: $(@($chats).Count)"

Expected: status is `connected`; chats returns HTTP 200 and a list. Then reload the MCP server with `/mcp reload` and call `get_chats` again.

Rollback if needed:

    Copy-Item -LiteralPath "$utils.pre-pr201850.bak" -Destination $utils -Force

Restart the API server after rollback. A later `npm install -g wweb-mcp` may overwrite the vendor patch; detect the marker and reapply it. Never print or embed the API key in logs, chat, skill text, or MCP configuration examples.

## Patch send-result HTTP 500

POST /send can 500 with Cannot read properties of undefined (reading 'id') - the message is actually delivered; the wrapper crashes reading result.id.id. In the installed dist/whatsapp-service.js (two occurrences: sendMessage, sendGroupMessage):

old: messageId: result.id.id,
new: messageId: result && result.id && result.id.id ? result.id.id : 'sent',

## Register with this TUI (~/.nexus/mcp_config.json)

Add a whatsapp entry in mcpServers (real node from PATH - never .nexus/bin/node.exe, a custom binary that rejects -m args):

    "whatsapp": {
      "command": "C:/Program Files/nodejs/node.exe",
      "args": ["<npm global>/node_modules/wweb-mcp/dist/main.js",
               "-m","mcp","-s","local","-c","api","-t","command",
               "--api-base-url","http://localhost:3001/api",
               "--api-key","<KEY>"]
    }

Then reload MCP servers in the TUI (/mcp or restart).


## Windows / TUI gotchas (hard-won)

- TUI run_shell kills child process trees on timeout. Launch `scripts/start-whatsapp-server.cmd` outside the TUI, or use a true TUI background job.
- PowerShell Set-Content -Encoding UTF8 writes a BOM which makes the TUI silently load ZERO MCP servers. Always write JSON config as BOM-free UTF-8.
- Windows consoles mangle QR block art / cp1254 - parse server logs with Python (encoding utf-8, errors replace) and strip ANSI escapes.
- This machine reference: skill root `.nexus/skills/wweb-mcp`; auth/API key under `runtime/wwebjs_auth`; launchers under `scripts/`.

## Speed run (Windows)

Start server: `.nexus/skills/wweb-mcp/scripts/start-whatsapp-server.cmd`

Stop server: `.nexus/skills/wweb-mcp/scripts/stop-whatsapp-server.cmd`

Send a message:

    import json, urllib.request
    key = open(r"nexus/skills/wweb-mcp/runtime/wwebjs_auth/api_key.txt").read().strip()
    req = urllib.request.Request("http://localhost:3001/api/send", method="POST",
      data=json.dumps({"number":"905XXXXXXXXXX","message":"Merhaba"}).encode())
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("Content-Type", "application/json")
    print(urllib.request.urlopen(req, timeout=60).read().decode())




## Automatic bootstrap from the TUI (no manual start needed)

The TUI auto-starts and auto-stops the WhatsApp API
backend when the whatsapp MCP entry in ~/.nexus/mcp_config.json declares an
`apiServer` object:

    "whatsapp": {
      "command": "C:/Program Files/nodejs/node.exe",
      "args": [ "<npm global>/wweb-mcp/dist/main.js", "-m", "mcp", "-s", "local",
                "-c", "api", "-t", "command", "--api-base-url",
                "http://localhost:3001/api", "--api-key", "<KEY>" ],
      "apiServer": {
        "command": "C:/Program Files/nodejs/node.exe",
        "args": [ "<npm global>/wweb-mcp/dist/main.js", "-m", "whatsapp-api",
                  "-s", "local", "-a", "<auth-dir>", "--log-level", "info" ],
        "cwd": "<auth-dir>",
        "port": 3001,
        "readyPath": "/api/status",
        "logFile": "<auth-dir>/server.log"
      }
    }

At TUI boot and on `/mcp reload`, the TUI spawns that backend (detached, logs
appended to logFile), polls readyPath until any HTTP response (port up), then
starts the api-mode client. On TUI exit it taskkills only the process it
spawned (`/T /F` on Windows, SIGTERM elsewhere); a server that was already
running when the TUI started is left alone. Manual launchers below remain
useful for standalone/headless use.
