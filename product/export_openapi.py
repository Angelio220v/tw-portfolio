"""Save the OpenAPI specification for the documentation site."""

import json
from pathlib import Path

from serveflow.main import app

OUTPUT = Path(__file__).parent.parent / "documentation" / "openapi.json"

# The server is set here, not in the application, so that requests from the
# local Swagger UI go to the local server.
spec = app.openapi() | {
    "servers": [{"url": "https://api.serveflow.example", "description": "Production"}]
}
OUTPUT.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Saved {OUTPUT}")
