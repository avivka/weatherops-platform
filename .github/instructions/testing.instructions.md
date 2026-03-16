---
applyTo: "**/tests/**"
---

# Testing Guidelines for WeatherOps

## Running Tests
```bash
# Python 3.7 (current)
PYTHONPATH=shared_lib .venv37/bin/python -m pytest tests/ -v --tb=short

# Python 3.13 (target)
PYTHONPATH=shared_lib .venv313/bin/python -m pytest tests/ -v --tb=short
```

## Test Structure
- `tests/test_shared_models.py` — Pydantic model validation (19 tests)
- `tests/test_api_gateway.py` — Flask endpoint tests with mocked backends (13 tests)
- `tests/test_forecast_engine.py` — FastAPI endpoint + ML function tests (11 tests)
- `tests/test_alerting_service.py` — Alert logic + Flask route tests (20 tests)

## Patterns
- Use `unittest.mock.patch` to mock external service calls
- Use `pytest.fixture` for shared setup (JWT tokens, test clients)
- Flask tests use `app.test_client()`
- FastAPI tests use `from starlette.testclient import TestClient`
- Services with DB dependencies (alerting_service) use lazy engine init — tests can import without a live DB
- Handle PyJWT version differences: `token.decode("utf-8") if isinstance(token, bytes) else token`

## When migrating tests to Python 3.13
- Update Pydantic assertions: `.dict()` → `.model_dump()`, `.parse_obj()` → `.model_validate()`
- Update any `datetime.utcnow()` calls in test fixtures
- Ensure mocks match new method signatures
