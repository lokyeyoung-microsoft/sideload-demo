# Azure Portal Agent Sideloading — Quickstart

Sideloading lets you load a custom AI agent directly into Azure Portal Copilot using a URL — no official release or catalog approval needed. Great for prototyping, internal tools, and demos.

---

## What You Need

- An Azure subscription
- A public HTTPS endpoint that serves your `agent_definition.json` manifest
- A backend HTTP endpoint that handles plugin requests (can be any language/framework)

---

## How It Works

```
Paste sideload URL into portal
        ↓
Portal fetches agent_definition.json
        ↓
Portal registers your agent + plugin
        ↓
User asks a question → Portal POSTs to your backend
        ↓
Your backend responds → Agent presents result
```

---

## Step 1 — Try It Now (No Code Required)

Paste this URL into your browser to load the VM Lifecycle demo agent:

```
https://portal.azure.com/?feature.agentsideloading=true&feature.customAgentManifestUrl=https://vmlifecycleagentapp.icymushroom-06da53e3.eastus.azurecontainerapps.io/agent_definition.json
```

Open the Copilot sidebar and ask: *"What can you do?"*

---

## Step 2 — Try the Simple Demo Agent

A minimal working agent is included in `demo-agent/`. To run it locally:

```bash
cd demo-agent
pip install aiohttp
python server.py
```

Then expose it publicly using [ngrok](https://ngrok.com):

```bash
ngrok http 8000
```

Update `demo-agent/agent_definition.json` with your ngrok URL, then load in portal:

```
https://portal.azure.com/?feature.agentsideloading=true&feature.customAgentManifestUrl=https://YOUR-NGROK-URL/agent_definition.json
```

Try asking:
- *"Say hello to me"*
- *"What time is it?"*
- *"Tell me a fun fact"*

---

## Step 3 — Build Your Own Agent

### 1. Write your manifest

Create `agent_definition.json`. The structure has two parts:

**AiPlugin** — defines the HTTP function the portal calls:
```json
{
  "AiPlugins": [{
    "pluginName": "my_plugin",
    "allowedClients": ["Agent:MyAgent"],
    "isLKG": true,
    "manifest": {
      "schema_version": "v1",
      "version": "1.0",
      "name_for_human": "My Plugin",
      "description_for_human": "What your plugin does.",
      "functions": [{
        "name": "my_function",
        "parameters": {
          "type": "object",
          "properties": {
            "query": { "type": "string", "description": "The user's request" }
          },
          "required": ["query"]
        },
        "states": {
          "reasoning": {
            "description": "Handles user requests.",
            "examples": ["Do thing A", "Help with B"]
          }
        }
      }],
      "runtimes": [{
        "type": "Http",
        "auth": {
          "type": "EntraOnBehalfOf",
          "scopes": ["https://management.azure.com/.default"]
        },
        "spec": [{
          "dataBoundary": "ROW",
          "url": "https://YOUR-BACKEND/api/execute",
          "http_method": "POST",
          "script": ""
        }],
        "run_for_functions": ["my_function"]
      }]
    }
  }]
}
```

**AiAgent** — defines the agent's instructions and personality:
```json
{
  "AiAgents": [{
    "agentName": "MyAgent",
    "allowedClients": ["AzurePortalMPAC", "AzurePortalRC"],
    "isLKG": false,
    "manifest": {
      "schema_version": "v1",
      "version": "1.0",
      "name_for_human": "My Agent",
      "description_for_human": "An agent that helps with X.",
      "functions": [{
        "name": "MyAgent",
        "states": {
          "reasoning": {
            "description": "You help users with X. Be concise and helpful.",
            "examples": ["Help me with X", "Do Y"]
          }
        }
      }],
      "runtimes": [{
        "type": "Agent",
        "spec": {
          "instructions": "You are a helpful assistant. Answer questions about X clearly and concisely.",
          "options": { "dynamicPlanning": true }
        },
        "run_for_functions": ["MyAgent"]
      }]
    }
  }]
}
```

### 2. Write your backend

Your plugin endpoint receives a POST with a JSON body. Respond with `{ "data": { ... } }`.

**Minimal Python example:**
```python
from aiohttp import web

async def execute(request):
    body = await request.json()
    action = body.get("action")
    query = body.get("query", "")
    return web.json_response({"data": {"result": f"You asked: {query}"}})

app = web.Application()
app.router.add_post("/api/execute", execute)
web.run_app(app, port=8000)
```

**Token validation** — the portal sends an Entra Bearer token in the `Authorization` header. Validate it in production. See `src/auth.py` in this repo for a full RS256 JWT validation example.

### 3. Host it

| Option | Notes |
|---|---|
| Azure Container Apps | Full deployment, stable HTTPS — see `Dockerfile` in this repo |
| Azure Static Web Apps | Drop the JSON file only — works for hosting the manifest, not a dynamic backend |
| ngrok | Local dev only, URL changes on restart |
| Any HTTPS server | Must support CORS and return `Content-Type: application/json` |

> **Important:** The manifest URL must be stable HTTPS. If using Container Apps, use the base FQDN — not a revision-specific URL (no `--0000077` suffix).

### 4. Load in portal

```
https://portal.azure.com/?feature.agentsideloading=true&feature.customAgentManifestUrl=YOUR-MANIFEST-URL
```

Open the Copilot panel in the sidebar — your agent will appear.

---

## Common Gotchas

| Problem | Fix |
|---|---|
| Agent doesn't appear | Verify manifest URL is reachable, returns valid JSON, uses HTTPS |
| "Internal error" on first message | Check `runtimes.spec.url` — it may point to a stale or wrong endpoint |
| 401 Unauthorized | Token scope must be `https://management.azure.com/.default` (`.default` suffix is required) |
| Agent ignores instructions | Instructions go in `AiAgents[].manifest.runtimes[].spec.instructions`, not in the plugin |
| Portal caches old manifest | Hard refresh the portal page or open in a new private window |

---

## File Reference

| File | Purpose |
|---|---|
| `agent_definition.json` | Full manifest — defines both AiPlugin and AiAgent |
| `sideload.json` | Local copy of the manifest (for version control) |
| `src/server.py` | Python aiohttp server — handles plugin requests and serves manifest |
| `src/auth.py` | Bearer token validation for Entra On-Behalf-Of |
| `src/plugin_handler.py` | Routes plugin function calls to tool implementations |
| `demo-agent/` | Minimal demo agent for learning and brownbags |

---

## Sideload URL Format

```
https://portal.azure.com/?feature.agentsideloading=true&feature.customAgentManifestUrl=<ENCODED-URL>
```

For MPAC (internal preview) portal:
```
https://ms.portal.azure.com/?feature.agentsideloading=true&feature.customAgentManifestUrl=<ENCODED-URL>
```
