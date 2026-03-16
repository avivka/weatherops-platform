---
description: Migrate Pydantic models from v1 to v2 API
---

Migrate all Pydantic models in the specified files from v1 API to v2.

## Import Changes
```python
# Before
from pydantic import BaseModel, Field, validator

# After
from pydantic import BaseModel, Field, field_validator, ConfigDict
```

## Model Config
```python
# Before
class MyModel(BaseModel):
    class Config:
        schema_extra = {"example": {...}}
        json_encoders = {datetime: lambda v: v.isoformat()}

# After
class MyModel(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {...}},
    )
```

## Validators
```python
# Before
@validator("field_name")
def validate_field(cls, v):
    return v

@validator("items", each_item=True)
def validate_item(cls, v):
    return v

# After
@field_validator("field_name")
@classmethod
def validate_field(cls, v):
    return v

# For each_item, use Annotated types instead
```

## Field Changes
```python
# Before
name: str = Field(..., regex="^[a-z]+$")
items: List[str] = Field(..., min_items=1, max_items=50)

# After
name: str = Field(..., pattern="^[a-z]+$")
items: list[str] = Field(..., min_length=1, max_length=50)
```

## Method Renames
| v1 | v2 |
|----|-----|
| `model.dict()` | `model.model_dump()` |
| `model.json()` | `model.model_dump_json()` |
| `Model.parse_obj(data)` | `Model.model_validate(data)` |
| `Model.parse_raw(json_str)` | `Model.model_validate_json(json_str)` |
| `Model.schema()` | `Model.model_json_schema()` |

## After making changes
Run tests: `PYTHONPATH=shared_lib .venv37/bin/python -m pytest tests/ -v --tb=short`

Update ALL call sites across the codebase — search for `.dict()`, `.json()`, `.parse_obj()`, `.parse_raw()` in every service.
