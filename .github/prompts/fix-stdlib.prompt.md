---
description: Replace removed stdlib modules (cgi, imghdr) with modern alternatives
---

Fix all usages of Python stdlib modules that were **removed in Python 3.13**.

## What to fix

### `cgi` module (removed in 3.13)
- `import cgi` → remove
- `cgi.escape(text)` → `from html import escape; escape(text)`
  - Note: `html.escape()` escapes quotes by default. If the old code used `cgi.escape(text, quote=False)`, use `escape(text, quote=False)`.
- `cgi.parse_header()` → use `email.message.Message` or parse manually
- `cgi.FieldStorage` → use framework's request handling

### `imghdr` module (removed in 3.13)
- `import imghdr` → remove
- `imghdr.what(filepath)` → use magic bytes check:
  ```python
  def detect_image_type(filepath: str) -> str | None:
      with open(filepath, "rb") as f:
          header = f.read(32)
      if header[:8] == b'\x89PNG\r\n\x1a\n':
          return "png"
      if header[:3] == b'\xff\xd8\xff':
          return "jpeg"
      if header[:6] in (b'GIF87a', b'GIF89a'):
          return "gif"
      if header[:4] == b'RIFF' and header[8:12] == b'WEBP':
          return "webp"
      return None
  ```

## After making changes
Run tests: `PYTHONPATH=shared_lib .venv37/bin/python -m pytest tests/ -v --tb=short`
