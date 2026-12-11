# API Documentation

- Full OpenAPI 3.1.0 schema is committed at [`docs/openapi.json`](openapi.json) and generated via `python scripts/gen_openapi.py`.
- All endpoints live under `/api/v1`, use Bearer JWT authentication, pagination (`?page=&page_size=`), `Idempotency-Key` headers on upload/run/approval, and structured errors:
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message",
    "request_id": "req_...",
    "details": []
  }
}
```
