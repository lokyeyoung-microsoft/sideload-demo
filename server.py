"""
Demo Agent Server — minimal sideloading example for brownbags and demos.

Handles 4 actions:
  greet  — say hello to the user by name
  time   — return the current server time
  fact   — return a fun Azure/cloud fact
  echo   — echo the user's message back

Run:
    pip install aiohttp
    python server.py

Then expose publicly:
    ngrok http 8000

Update agent_definition.json with your ngrok URL, then sideload in portal:
    https://portal.azure.com/?feature.agentsideloading=true&feature.customAgentManifestUrl=https://YOUR-NGROK-URL/agent_definition.json
"""

import json
import random
from datetime import datetime, timezone
from pathlib import Path

from aiohttp import web

# ---------------------------------------------------------------------------
# Fun facts shown by the "fact" action
# ---------------------------------------------------------------------------
FACTS = [
    "Azure has 60+ regions worldwide — more than any other cloud provider.",
    "Azure Arc lets you manage resources across AWS, GCP, and on-premises from a single control plane.",
    "Azure Container Apps is built on top of Kubernetes but hides all the cluster management from you.",
    "The Azure Portal is itself a single-page app built with React and served globally from CDN.",
    "Azure Entra ID (formerly Azure AD) processes over 30 billion authentication requests per day.",
    "Azure's first public preview launched in October 2008 — it was called 'Windows Azure' back then.",
    "Azure Static Web Apps can deploy a full-stack app with a GitHub Actions workflow in under 2 minutes.",
    "This very agent is running on Azure Container Apps and was sideloaded into your portal session!",
]

# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

async def handle_execute(request: web.Request) -> web.Response:
    """Main plugin execution endpoint. Receives action + params, returns result."""
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid JSON body"}, status=400)

    action = (body.get("action") or "").strip().lower()

    if action == "greet":
        name = (body.get("name") or "").strip()
        greeting = f"Hello, {name}! 👋" if name else "Hello there! 👋"
        result = {
            "greeting": greeting,
            "message": "Welcome to the Azure Portal sideloading demo. I'm your demo agent!",
        }

    elif action == "time":
        now = datetime.now(timezone.utc)
        result = {
            "utc_time": now.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "message": f"The current server time is {now.strftime('%H:%M:%S')} UTC on {now.strftime('%B %d, %Y')}.",
        }

    elif action == "fact":
        fact = random.choice(FACTS)
        result = {
            "fact": fact,
            "source": "Azure Demo Agent Fun Facts",
        }

    elif action == "echo":
        message = (body.get("message") or "").strip()
        if not message:
            return web.json_response(
                {"error": "echo action requires a 'message' parameter"}, status=400
            )
        result = {
            "echo": message,
            "message": f"You said: \"{message}\"",
        }

    else:
        return web.json_response(
            {"error": f"Unknown action '{action}'. Valid actions: greet, time, fact, echo"},
            status=400,
        )

    return web.json_response({"data": result})


async def handle_manifest(request: web.Request) -> web.FileResponse:
    """Serve the agent definition manifest."""
    manifest_path = Path(__file__).parent / "agent_definition.json"
    return web.FileResponse(manifest_path)


async def handle_health(_request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "agent": "DemoAgent"})


# ---------------------------------------------------------------------------
# CORS middleware — required for portal to fetch the manifest
# ---------------------------------------------------------------------------

@web.middleware
async def cors_middleware(request: web.Request, handler):
    response = await handler(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


async def handle_options(_request: web.Request) -> web.Response:
    return web.Response(
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type, Authorization",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        }
    )


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

def create_app() -> web.Application:
    app = web.Application(middlewares=[cors_middleware])
    app.router.add_get("/", handle_health)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/agent_definition.json", handle_manifest)
    app.router.add_post("/api/execute", handle_execute)
    app.router.add_route("OPTIONS", "/{path_info:.*}", handle_options)
    return app


if __name__ == "__main__":
    import sys

    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Demo Agent running on http://localhost:{port}")
    print(f"Manifest: http://localhost:{port}/agent_definition.json")
    print(f"Plugin:   http://localhost:{port}/api/execute")
    print()
    print("To expose publicly: ngrok http", port)
    web.run_app(create_app(), port=port)
