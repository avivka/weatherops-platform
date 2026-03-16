---
applyTo: "**/*.py"
---

# Python 3.7 → 3.13 Migration Guidelines

When modifying Python files in this repository, follow these rules:

## Do NOT use these (removed in 3.9-3.13):
- `@asyncio.coroutine` / `yield from` — use `async def` / `await`
- `import cgi` — use `html.escape()` instead of `cgi.escape()`
- `import imghdr` — use magic bytes or `filetype` library
- `asyncio.get_event_loop()` in non-async context — use `asyncio.run()`
- `collections.Mapping` — use `collections.abc.Mapping`

## Do NOT use these (deprecated):
- `datetime.utcnow()` → `datetime.now(timezone.utc)`
- `np.float`, `np.int`, `np.bool` → `np.float64`, `np.int64`, `np.bool_`
- `df.append()` → `pd.concat()`
- `.fillna(method="bfill")` → `.bfill()`

## Pydantic — use v2 API:
- `@field_validator` not `@validator`
- `model_config = ConfigDict(...)` not `class Config`
- `.model_dump()` not `.dict()`
- `.model_validate()` not `.parse_obj()`
- `Field(pattern=...)` not `Field(regex=...)`

## SQLAlchemy — use 2.0 style:
- `select(Model).where(...)` not `session.query(Model).filter(...)`
- `class Base(DeclarativeBase): pass` not `Base = declarative_base()`

## Type hints — use modern syntax:
- `list[str]` not `List[str]`
- `dict[str, Any]` not `Dict[str, Any]`
- `X | None` not `Optional[X]`
- `X | Y` not `Union[X, Y]`

## Testing
- Run after every change: `PYTHONPATH=shared_lib .venv37/bin/python -m pytest tests/ -v --tb=short`
- Do not break existing tests
