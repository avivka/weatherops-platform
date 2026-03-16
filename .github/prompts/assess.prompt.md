---
description: Scan the WeatherOps codebase and report all Python 3.7→3.13 compatibility issues
---

Scan all `.py` files in this repository and produce a migration compatibility report.

For each file, identify:
1. **Removed stdlib imports** — `cgi`, `imghdr`, or any module removed in Python 3.9-3.13
2. **Removed async syntax** — `@asyncio.coroutine`, `yield from`
3. **Deprecated NumPy types** — `np.float`, `np.int`, `np.bool`
4. **Deprecated Pandas methods** — `df.append()`, `.fillna(method=...)`, `.is_monotonic`
5. **Pydantic v1 patterns** — `@validator`, `class Config`, `.dict()`, `.parse_obj()`, `Field(regex=...)`
6. **SQLAlchemy 1.x patterns** — `declarative_base()`, `session.query()`, `backref()`
7. **datetime deprecations** — `datetime.utcnow()`, `datetime.utcfromtimestamp()`
8. **Celery 4.x patterns** — uppercase config keys

Output a table with columns: **File** | **Line** | **Issue** | **Category** | **Fix**

Sort by service, then by category.
