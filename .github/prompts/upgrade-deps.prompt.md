---
description: Upgrade third-party dependency APIs to Python 3.13-compatible versions
---

Upgrade all deprecated third-party library patterns in the specified service to be compatible with their latest Python 3.13-compatible versions.

## NumPy (forecast_engine)
| Old | New |
|-----|-----|
| `np.float` | `np.float64` |
| `np.int` | `np.int64` |
| `np.bool` | `np.bool_` |

## Pandas (forecast_engine)
| Old | New |
|-----|-----|
| `df.append(other, ignore_index=True)` | `pd.concat([df, other], ignore_index=True)` |
| `.fillna(method="bfill")` | `.bfill()` |
| `.fillna(method="ffill")` | `.ffill()` |
| `index.is_monotonic` | `index.is_monotonic_increasing` |
| `.to_dict(orient="records")` | `.to_dict(orient="records")` (unchanged but verify) |

## Pydantic v1 → v2 (shared_lib, forecast_engine)
| Old | New |
|-----|-----|
| `from pydantic import validator` | `from pydantic import field_validator` |
| `@validator("field")` | `@field_validator("field")` |
| `@validator("field", each_item=True)` | Use `Annotated` with custom type |
| `class Config:` block | `model_config = ConfigDict(...)` |
| `schema_extra = {...}` | `json_schema_extra = {...}` |
| `json_encoders = {...}` | Custom serializer or `model_config` |
| `Field(regex="...")` | `Field(pattern="...")` |
| `Field(min_items=N)` | `Field(min_length=N)` |
| `.dict()` | `.model_dump()` |
| `.json()` | `.model_dump_json()` |
| `.parse_obj(data)` | `.model_validate(data)` |
| `.parse_raw(data)` | `.model_validate_json(data)` |

## SQLAlchemy 1.3 → 2.0 (alerting_service, data_store)
| Old | New |
|-----|-----|
| `from sqlalchemy.ext.declarative import declarative_base` | `from sqlalchemy.orm import DeclarativeBase` |
| `Base = declarative_base()` | `class Base(DeclarativeBase): pass` |
| `session.query(Model).filter(...)` | `session.execute(select(Model).where(...))` |
| `session.query(Model).filter_by(...)` | `session.execute(select(Model).filter_by(...))` |
| `.all()` | `.scalars().all()` |
| `.first()` | `.scalars().first()` |
| `backref("name")` | `back_populates="name"` on both sides |

## Celery 4.x → 5.x (weather_ingestion)
| Old | New |
|-----|-----|
| `CELERY_TASK_SERIALIZER` | `task_serializer` |
| `CELERY_RESULT_SERIALIZER` | `result_serializer` |
| `CELERY_ACCEPT_CONTENT` | `accept_content` |
| `CELERY_TIMEZONE` | `timezone` |
| `CELERY_ENABLE_UTC` | `enable_utc` |
| `CELERYBEAT_SCHEDULE` | `beat_schedule` |

## After making changes
Run tests: `PYTHONPATH=shared_lib .venv37/bin/python -m pytest tests/ -v --tb=short`
