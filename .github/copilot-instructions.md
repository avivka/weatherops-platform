# WeatherOps Platform — Copilot Instructions

## Project Overview
WeatherOps is a Python microservices platform for weather monitoring, forecasting, and alerting.
Currently running on **Python 3.7** — migrating to **Python 3.13**.

## Architecture
- **shared_lib/** — Pydantic v1 models and config shared by all services
- **api_gateway/** — Flask 1.x REST API with JWT authentication
- **forecast_engine/** — FastAPI + NumPy + Pandas ML prediction engine
- **alerting_service/** — Flask + SQLAlchemy 1.3 threshold-based alerts
- **weather_ingestion/** — Celery 4.x + Redis + Flask data collection workers
- **data_store/** — SQLAlchemy 1.3 shared database layer
- **user_auth_service/** — Django 2.2 + DRF 3.10 user management

## Known Migration Issues (3.7 → 3.13)

### Removed Stdlib Modules
- `cgi` module (alerting_service) → use `html.escape()`
- `imghdr` module (alerting_service) → use `filetype` or `python-magic`

### Removed Language/Library Patterns
- `@asyncio.coroutine` / `yield from` (forecast_engine, weather_ingestion) → `async def` / `await`
- `asyncio.get_event_loop()` → `asyncio.get_running_loop()` or `asyncio.run()`
- `datetime.utcnow()` → `datetime.now(timezone.utc)`

### Deprecated NumPy/Pandas
- `np.float`, `np.int`, `np.bool` → `np.float64`, `np.int64`, `np.bool_`
- `df.append()` → `pd.concat()`
- `.fillna(method="bfill")` → `.bfill()`
- `index.is_monotonic` → `index.is_monotonic_increasing`

### Pydantic v1 → v2
- `@validator` → `@field_validator`
- `each_item=True` → `Annotated` types
- `class Config` → `model_config = ConfigDict(...)`
- `schema_extra` → `json_schema_extra`
- `Field(regex=...)` → `Field(pattern=...)`
- `.dict()` → `.model_dump()`
- `.json()` → `.model_dump_json()`
- `.parse_obj()` → `.model_validate()`
- `.parse_raw()` → `.model_validate_json()`
- `min_items`/`max_items` → `min_length`/`max_length`

### SQLAlchemy 1.3 → 2.0
- `declarative_base()` → `DeclarativeBase`
- `session.query(Model)` → `session.execute(select(Model))`
- Legacy `backref()` → explicit `back_populates`

### Framework Upgrades
- Flask 1.x → Flask 3.x
- FastAPI 0.68 → FastAPI 0.110+
- Django 2.2 → Django 5.x
- Celery 4.x → Celery 5.x (lowercase config keys)

## Coding Guidelines
- Always run tests after changes: `PYTHONPATH=shared_lib .venv37/bin/python -m pytest tests/ -v`
- Two venvs: `.venv37` (current), `.venv313` (target)
- Each service has its own `requirements.txt`
