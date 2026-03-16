# WeatherOps Migration Demo — Cheat Sheet

## Demo Flow (20 min)

---

## Part 1: Project Walkthrough (3 min)

### Show the running app
```bash
./run.sh
```
Open http://localhost:8000/app — show the dashboard working on Python 3.7.

### Show the architecture
- 7 Python microservices, all on Python 3.7
- Show the codebase: `shared_lib/`, `api_gateway/`, `forecast_engine/`, `alerting_service/`, etc.

### Run the tests — highlight the 151 warnings
```bash
PYTHONPATH=shared_lib .venv37/bin/python -m pytest tests/ -v --tb=short
```
**Result:** 63 tests pass, but **151 deprecation warnings** — those are exactly the migration issues.

**Talking point:** "This is a real-world Python 3.7 codebase — 7 microservices, 63 passing tests, but 151 deprecation warnings. It uses removed stdlib modules, generator-based coroutines, Pydantic v1, SQLAlchemy 1.3, old NumPy/Pandas APIs. If we just flip the Python version to 3.13, it won't even import."

---

## Part 2: Walkthrough of Copilot Customizations (5 min)

### 2a. copilot-instructions.md — Global Project Context
Open `.github/copilot-instructions.md`

**Talking point:** "This is the project-level instruction file. Copilot Chat loads this automatically for EVERY conversation in this workspace. It tells Copilot what our architecture looks like, what the known migration issues are, and what our coding conventions are. Think of it as the project README that Copilot always sees."

**What to highlight:** The 'Known Migration Issues' section lists every category of breaking change with before/after patterns.

### 2b. Custom Instructions — Auto-attached per File Type
Open `.github/instructions/python-migration.instructions.md`

**Talking point:** "Custom instructions have an `applyTo` glob pattern. This one says `**/*.py` — so whenever Copilot is working on ANY Python file, it automatically gets these rules. If I ask Copilot to write new code, it won't use `datetime.utcnow()` or `np.float` — it already knows those are deprecated."

Open `.github/instructions/testing.instructions.md`

**Talking point:** "This one targets `**/tests/**`. It knows how to run tests, what fixtures we use, and how to handle the PyJWT bytes/string difference. Different files get different instructions automatically."

### 2c. Reusable Prompts — Saved Recipes
Open `.github/prompts/` — show the 5 prompt files.

**Talking point:** "Reusable prompts are like saved recipes you share with your team. Instead of typing 'scan the codebase for deprecated patterns' every time, you reference `#assess.prompt.md` from Chat. Your whole team gets the same consistent approach."

**Show one prompt:** Open `fix-pydantic.prompt.md` — show the v1→v2 mapping table.

### 2d. Custom Agents — Autonomous with Tools
Open `.github/agents/migration-planner.md`

**Talking point:** "Custom agents are the most powerful feature. They have a name, a set of tools they can use, and a detailed system prompt. This planner agent can read files, run terminal commands, and browse the web. When you invoke it with `@migration-planner`, it autonomously scans every file and produces a structured report."

Open `.github/agents/migration-executor.md`

**Talking point:** "The executor agent has 9 stages with approval gates. It makes changes, runs tests, reports results, and then STOPS to ask 'Ready to proceed?' — you stay in control. It never does a big-bang migration."

**Show the hierarchy:**
```
copilot-instructions.md    → always loaded (project context)
instructions/*.md          → auto-attached by file glob
prompts/*.md               → invoked manually (shared recipes)
agents/*.md                → autonomous agents with tools
```

---

## Part 3: Run the Migration Planner (3 min)

In **VS Code Copilot Chat**, type:

```
@migration-planner Scan the WeatherOps codebase and create a full migration assessment for Python 3.7 to 3.13. Include a dependency matrix, risk ratings, and recommended migration order.
```

**While it runs, talk through the migration complexity map:**

### Migration Complexity Map (what the agent will find)

| Service | Issues | Risk | Key Breaking Changes |
|---------|--------|------|---------------------|
| **shared_lib** | 12 | HIGH | Pydantic v1→v2: every model, every `.dict()` call site |
| **forecast_engine** | 28 | HIGH | `np.float`/`np.int`/`np.bool` (15x), `df.append()`, `@asyncio.coroutine`, `yield from` |
| **alerting_service** | 8 | MEDIUM | `import cgi` (removed), `import imghdr` (removed), SQLAlchemy 1.3 query API |
| **weather_ingestion** | 9 | MEDIUM | `@asyncio.coroutine`/`yield from` (2 funcs), uppercase Celery config, `asyncio.get_event_loop()` |
| **api_gateway** | 4 | LOW | `datetime.utcnow()`, Pydantic `.dict()`/`.parse_obj()` call sites |
| **data_store** | 5 | MEDIUM | SQLAlchemy `declarative_base()`, `session.query()` |
| **user_auth_service** | 6 | LOW | `datetime.utcnow()`, Django 2.2 patterns |

**Talking point:** "The planner identified 72 issues across 7 services. The shared_lib is the highest priority because every service depends on it. The forecast_engine has the most individual issues — 28 deprecated NumPy/Pandas calls in the ML code."

---

## Part 4: Execute Migration with Approval Gates (8 min)

### Stage 1: Pydantic v1 → v2 (shared_lib) — THE FOUNDATION

```
@migration-executor Start the migration. Begin with Stage 1: migrate the shared_lib Pydantic models from v1 to v2.
```

**What the agent will change in `shared_lib/weatherops_common/models.py`:**

```python
# BEFORE (Pydantic v1)                        # AFTER (Pydantic v2)
from pydantic import BaseModel, validator   →  from pydantic import BaseModel, field_validator, ConfigDict

class Config:                               →  model_config = ConfigDict(
    schema_extra = {"example": {...}}              json_schema_extra={"example": {...}}
    json_encoders = {datetime: ...}            )

Field(..., regex="^(gt|lt)$")              →  Field(..., pattern="^(gt|lt)$")
Field(..., min_items=1, max_items=50)      →  Field(..., min_length=1, max_length=50)

@validator("channels", each_item=True)     →  @field_validator("channels")
def valid_channel(cls, v):                    @classmethod
                                              def valid_channel(cls, v):
```

**And update call sites across ALL services:**
```python
# Every service that does this:
reading.dict()        →  reading.model_dump()
reading.json()        →  reading.model_dump_json()
Model.parse_obj(data) →  Model.model_validate(data)
Model.parse_raw(data) →  Model.model_validate_json(data)
```

**Talking point:** "This is why we start with shared_lib — it's the foundation. Every service imports from here. The Pydantic v1→v2 migration has the most breaking changes of any library in the Python ecosystem. The agent knows to update not just the models, but every call site in every service."

**Affected files:** `models.py`, `config.py`, `api_gateway/app.py`, `forecast_engine/app.py`, `alerting_service/app.py`, `weather_ingestion/app.py`

Say: **"Proceed to Stage 2"**

---

### Stage 2: Fix Removed Stdlib Modules — IMPORT ERRORS ON 3.13

```
Proceed to Stage 2 — fix removed stdlib modules in alerting_service.
```

**What the agent will change in `alerting_service/app.py`:**

```python
# BEFORE — these modules don't exist in Python 3.13
import cgi
import imghdr

# line 259: cgi.escape() was removed
subject = cgi.escape(f"Weather Alert: {event.rule.metric}...")

# line 277: imghdr.what() was removed
return imghdr.what(filepath)
```

```python
# AFTER
from html import escape

# line 259: html.escape is the stdlib replacement
subject = escape(f"Weather Alert: {event.rule.metric}...")

# line 275-286: manual magic bytes check replaces imghdr
def _check_image_attachment(filepath: str) -> str | None:
    with open(filepath, "rb") as f:
        header = f.read(32)
    if header[:8] == b'\x89PNG\r\n\x1a\n':
        return "png"
    if header[:3] == b'\xff\xd8\xff':
        return "jpeg"
    if header[:6] in (b'GIF87a', b'GIF89a'):
        return "gif"
    return None
```

**Talking point:** "This is the scariest category — `import cgi` and `import imghdr` will raise `ModuleNotFoundError` on Python 3.13. Not a deprecation warning, not a runtime error — your service won't even start. These modules were deprecated in 3.11, then completely removed in 3.13. The `cgi` module is especially tricky because `cgi.escape` behaves slightly differently from `html.escape` — the replacement escapes quotes by default."

Say: **"Proceed to Stage 3"**

---

### Stage 3: Modernize Async Syntax — REMOVED IN 3.11

```
Proceed to Stage 3 — modernize the async coroutine syntax.
```

**What the agent will change in `forecast_engine/app.py` (line 164-178):**

```python
# BEFORE — generator-based coroutines (removed in Python 3.11)
@asyncio.coroutine
def fetch_latest_readings(station_id):
    yield from asyncio.sleep(0.1)
    reading = WeatherReading(...)
    return reading
```

```python
# AFTER — native async/await
async def fetch_latest_readings(station_id):
    await asyncio.sleep(0.1)
    reading = WeatherReading(...)
    return reading
```

**And in `weather_ingestion/app.py` (lines 42-68) — two coroutines + event loop:**

```python
# BEFORE
@asyncio.coroutine
def async_fetch_station_data(station_id, api_key):
    yield from asyncio.sleep(0.1)
    ...

@asyncio.coroutine
def async_fetch_multiple_stations(station_ids, api_key):
    tasks = []
    for sid in station_ids:
        task = asyncio.ensure_future(coro)  # deprecated
        tasks.append(task)
    results = yield from asyncio.gather(*tasks)
    ...

loop = asyncio.get_event_loop()  # deprecated in 3.10+
```

```python
# AFTER
async def async_fetch_station_data(station_id, api_key):
    await asyncio.sleep(0.1)
    ...

async def async_fetch_multiple_stations(station_ids, api_key):
    tasks = [async_fetch_station_data(sid, api_key) for sid in station_ids]
    results = await asyncio.gather(*tasks)
    ...

# asyncio.get_event_loop() removed — use asyncio.run() at call site
```

**Talking point:** "Generator-based coroutines with `@asyncio.coroutine` and `yield from` were the original way to write async Python — before `async`/`await` was added in Python 3.5. They were deprecated in 3.8 and completely removed in 3.11. Also notice `asyncio.ensure_future()` → `asyncio.create_task()` and `asyncio.get_event_loop()` → `asyncio.get_running_loop()`. Three changes in the same function."

Say: **"Proceed to Stage 4"**

---

### Stage 4: NumPy & Pandas — THE DATA PIPELINE KILLERS

```
Proceed to Stage 4 — fix NumPy and Pandas deprecations.
```

**What the agent will change in `forecast_engine/app.py`:**

```python
# BEFORE — 15 occurrences of deprecated type aliases (lines 81-147)
.astype(np.float)   # 12 occurrences — removed in NumPy 1.24
.astype(np.int)     # 2 occurrences — removed in NumPy 1.24
.astype(np.bool)    # 1 occurrence — removed in NumPy 1.24

# BEFORE — deprecated Pandas (lines 92-117)
daily_stats = daily_stats.append(stats, ignore_index=True)  # removed in Pandas 2.0
rolling_temp = df["temperature"].rolling(window=24).mean().fillna(method="bfill")  # deprecated
assert result.index.is_monotonic  # removed, use is_monotonic_increasing
```

```python
# AFTER
.astype(np.float64)   # explicit 64-bit float
.astype(np.int64)     # explicit 64-bit int
.astype(np.bool_)     # numpy boolean type

# AFTER — modern Pandas
daily_stats = pd.concat([daily_stats, stats], ignore_index=True)
rolling_temp = df["temperature"].rolling(window=24).mean().bfill()
assert result.index.is_monotonic_increasing
```

**Talking point:** "This is the one that bites data teams the hardest. `np.float` was just an alias for Python's `float` — but NumPy removed it in 1.24 to eliminate confusion. And `df.append()` was one of the most-used Pandas methods — removed in Pandas 2.0 because it was inefficient. Note: these aren't Python language changes, they're library changes that happen BECAUSE the libraries dropped Python 3.7 support and started their own modernization."

**At this point, for time, skip to validation:**

```
Skip ahead to Stage 9 — run the full test suite to validate everything.
```

---

## Part 5: Wrap-up (1 min)

### Show the test results
63 tests passing, **0 deprecation warnings** (down from 151).

### The four layers of Copilot customization:

| Layer | File | When Active | Purpose |
|-------|------|-------------|---------|
| **Project Context** | `copilot-instructions.md` | Always | Architecture, conventions, known issues |
| **Auto-Instructions** | `instructions/*.md` | By file glob | Coding rules per file type |
| **Reusable Prompts** | `prompts/*.md` | Manual `#reference` | Shared team recipes |
| **Custom Agents** | `agents/*.md` | Manual `@agent` | Autonomous multi-step workflows |

### Key takeaways:
1. **Never big-bang** — migrate in stages, test after each one
2. **Start with shared code** — shared_lib first, services second
3. **Know the categories** — stdlib removals, syntax changes, library APIs, framework upgrades
4. **Agents + approval gates** — let AI do the tedious work, you stay in control
5. **151 warnings → 0 warnings** — that's the migration success metric

---

## Appendix A: Migration Issue Catalog (exact file:line references)

### Removed Stdlib Modules (will crash on import)
| File | Line | Issue |
|------|------|-------|
| `alerting_service/app.py` | 9 | `import cgi` — removed in 3.13 |
| `alerting_service/app.py` | 10 | `import imghdr` — removed in 3.13 |
| `alerting_service/app.py` | 259 | `cgi.escape()` — use `html.escape()` |
| `alerting_service/app.py` | 277 | `imghdr.what()` — use magic bytes |

### Removed Async Syntax (will crash on import)
| File | Line | Issue |
|------|------|-------|
| `forecast_engine/app.py` | 164 | `@asyncio.coroutine` — removed in 3.11 |
| `forecast_engine/app.py` | 167 | `yield from asyncio.sleep()` — removed in 3.11 |
| `weather_ingestion/app.py` | 42 | `@asyncio.coroutine` — removed in 3.11 |
| `weather_ingestion/app.py` | 45 | `yield from asyncio.sleep()` — removed in 3.11 |
| `weather_ingestion/app.py` | 60 | `@asyncio.coroutine` — removed in 3.11 |
| `weather_ingestion/app.py` | 65 | `asyncio.ensure_future()` — deprecated |
| `weather_ingestion/app.py` | 67 | `yield from asyncio.gather()` — removed in 3.11 |
| `weather_ingestion/app.py` | 46, 134 | `asyncio.get_event_loop()` — deprecated in 3.10 |

### Deprecated NumPy Types (will crash on NumPy >= 1.24)
| File | Line | Issue |
|------|------|-------|
| `forecast_engine/app.py` | 81-86 | `np.float` x5 — use `np.float64` |
| `forecast_engine/app.py` | 113 | `np.int` — use `np.int64` |
| `forecast_engine/app.py` | 114 | `np.int` — use `np.int64` |
| `forecast_engine/app.py` | 115 | `np.bool` — use `np.bool_` |
| `forecast_engine/app.py` | 122-130 | `np.float` x7 — use `np.float64` |
| `forecast_engine/app.py` | 141, 145, 147 | `np.float` x3 — use `np.float64` |

### Deprecated Pandas Methods (will crash on Pandas >= 2.0)
| File | Line | Issue |
|------|------|-------|
| `forecast_engine/app.py` | 106 | `df.append()` — use `pd.concat()` |
| `forecast_engine/app.py` | 117-118 | `.fillna(method="bfill")` x2 — use `.bfill()` |
| `forecast_engine/app.py` | 160 | `index.is_monotonic` — use `is_monotonic_increasing` |

### Pydantic v1 Patterns (will crash on Pydantic >= 2.0)
| File | Line | Issue |
|------|------|-------|
| `shared_lib/.../models.py` | 12 | `from pydantic import validator` |
| `shared_lib/.../models.py` | 22-23, 47-48, 56-57, 67-68, 87-88, 100-101, 127-128 | `class Config:` blocks |
| `shared_lib/.../models.py` | 73 | `Field(regex=...)` — use `Field(pattern=...)` |
| `shared_lib/.../models.py` | 74 | `Field(regex=...)` — use `Field(pattern=...)` |
| `shared_lib/.../models.py` | 80 | `@validator("channels", each_item=True)` |
| `shared_lib/.../models.py` | 110 | `Field("free", regex=...)` |
| `shared_lib/.../models.py` | 116 | `@validator("max_alert_rules", pre=True, always=True)` |
| `forecast_engine/app.py` | 21, 37 | `Field(min_items=..., max_items=...)` |
| `forecast_engine/app.py` | 40 | `@validator("locations")` |

### Pydantic v1 Call Sites (`.dict()`, `.parse_obj()`, etc.)
| File | Line | Method |
|------|------|--------|
| `api_gateway/app.py` | 78 | `.parse_obj()` |
| `api_gateway/app.py` | 79 | `.dict()` |
| `api_gateway/app.py` | 129 | `.parse_obj()` |
| `api_gateway/app.py` | 131, 136 | `.dict()` |
| `api_gateway/app.py` | 148 | `.parse_obj()` |
| `api_gateway/app.py` | 150 | `.dict()` |
| `alerting_service/app.py` | 243, 291, 297, 299 | `.dict()` |
| `alerting_service/app.py` | 297 | `.parse_obj()` |
| `weather_ingestion/app.py` | 102, 104, 124, 172 | `.dict()`, `.json()` |
| `weather_ingestion/app.py` | 112, 146 | `.parse_raw()` |
| `forecast_engine/app.py` | 245 | `.dict()` |

### datetime.utcnow() (deprecated in 3.12)
| File | Line | Issue |
|------|------|-------|
| `shared_lib/.../models.py` | 78, 114 | `default_factory=datetime.utcnow` |
| `alerting_service/app.py` | 69, 70, 102, 199 | `datetime.utcnow` / `datetime.utcnow()` |
| `weather_ingestion/app.py` | 49, 88 | `datetime.utcnow()` |
| `api_gateway/app.py` | 180 | `datetime.utcnow()` |
| `user_auth_service/.../views.py` | 63, 70 | `datetime.utcnow()` |

### SQLAlchemy 1.3 Patterns (deprecated in 2.0)
| File | Line | Issue |
|------|------|-------|
| `alerting_service/app.py` | 24 | `declarative_base()` |
| `alerting_service/app.py` | 115, 133, 174, 306 | `session.query()` |
| `alerting_service/app.py` | 72 | `backref()` |
| `data_store/database.py` | 8 | `declarative_base()` |
| `data_store/database.py` | 12 | `Base = declarative_base()` |

### Celery 4.x Config (deprecated in 5.0)
| File | Line | Issue |
|------|------|-------|
| `weather_ingestion/app.py` | 26-37 | 6 uppercase config keys → lowercase |

---

## Appendix B: Emergency Prompts (if agent gets stuck)

### Quick assessment
```
#assess.prompt.md
```

### Fix just stdlib issues
```
#fix-stdlib.prompt.md Apply this to alerting_service/app.py
```

### Fix just Pydantic
```
#fix-pydantic.prompt.md Apply this to shared_lib/weatherops_common/models.py and then update all call sites across the codebase
```

### Fix just NumPy/Pandas
```
#upgrade-deps.prompt.md Apply the NumPy and Pandas sections to forecast_engine/app.py
```

### Fix just async syntax
```
#modernize-syntax.prompt.md Apply the async section to forecast_engine/app.py and weather_ingestion/app.py
```

### Manual migration commands (no agent)
```
Migrate all Pydantic v1 patterns in shared_lib/weatherops_common/models.py to Pydantic v2. Change @validator to @field_validator, class Config to model_config = ConfigDict(...), Field(regex=...) to Field(pattern=...), and update all .dict() call sites across the entire codebase. Run tests after.
```

```
In forecast_engine/app.py, replace all np.float with np.float64, np.int with np.int64, np.bool with np.bool_, df.append() with pd.concat(), .fillna(method="bfill") with .bfill(), and .is_monotonic with .is_monotonic_increasing. Run tests after.
```

---

## Appendix C: Quick Reference — What's Where

| File | Purpose | When Copilot sees it |
|------|---------|---------------------|
| `.github/copilot-instructions.md` | Global project context | Always |
| `.github/instructions/python-migration.instructions.md` | Python coding rules | Any `.py` file |
| `.github/instructions/testing.instructions.md` | Test patterns | Files in `tests/` |
| `.github/prompts/assess.prompt.md` | Full codebase scan | Manual `#` reference |
| `.github/prompts/fix-stdlib.prompt.md` | Fix removed modules | Manual `#` reference |
| `.github/prompts/fix-pydantic.prompt.md` | Pydantic v1→v2 | Manual `#` reference |
| `.github/prompts/upgrade-deps.prompt.md` | All dependency upgrades | Manual `#` reference |
| `.github/prompts/modernize-syntax.prompt.md` | Modern Python syntax | Manual `#` reference |
| `.github/agents/migration-planner.md` | Assessment agent | `@migration-planner` |
| `.github/agents/migration-executor.md` | Staged execution agent | `@migration-executor` |
