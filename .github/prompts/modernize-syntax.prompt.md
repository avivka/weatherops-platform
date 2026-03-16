---
description: Modernize Python syntax from 3.7 patterns to 3.13 idioms
---

Modernize all Python syntax in the specified files from Python 3.7 patterns to Python 3.13 idioms.

## Async/Await (replaces generator-based coroutines)

**Before:**
```python
@asyncio.coroutine
def fetch_data(url):
    response = yield from aiohttp.get(url)
    data = yield from response.json()
    return data
```

**After:**
```python
async def fetch_data(url):
    response = await aiohttp.get(url)
    data = await response.json()
    return data
```

Also fix:
- `asyncio.ensure_future(coro)` → `asyncio.create_task(coro)` (inside async context)
- `asyncio.get_event_loop()` → `asyncio.get_running_loop()` or remove if unused
- `loop.run_until_complete(coro)` → `asyncio.run(coro)`

## datetime (3.12+ deprecations)

**Before:**
```python
from datetime import datetime
now = datetime.utcnow()
```

**After:**
```python
from datetime import datetime, timezone
now = datetime.now(timezone.utc)
```

## Type Hints (3.9+ built-in generics, 3.10+ union syntax)

**Before:**
```python
from typing import List, Dict, Optional, Tuple, Union
def process(items: List[Dict[str, Any]]) -> Optional[Tuple[int, str]]:
    result: Union[str, int] = "hello"
```

**After:**
```python
def process(items: list[dict[str, Any]]) -> tuple[int, str] | None:
    result: str | int = "hello"
```

## String formatting
- `"{}".format(x)` → `f"{x}"` (if not already f-strings)
- `"%s" % x` → `f"{x}"`

## After making changes
Run tests: `PYTHONPATH=shared_lib .venv37/bin/python -m pytest tests/ -v --tb=short`
