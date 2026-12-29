# ServeFlow product

API stubs and data models for ServeFlow.

The API is code-first: the data models and endpoint stubs in this folder
are the single source of the OpenAPI specification. The stubs return
sample data and don't use a database.

## Run locally

Requirements: Python 3.10 or later.

```bash
cd product
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn serveflow.main:app --reload
```

- API reference: `http://localhost:8000/docs`
- OpenAPI specification: `http://localhost:8000/openapi.json`

To try a request on the API reference page, select **Authorize** and enter
any text as the access token.
