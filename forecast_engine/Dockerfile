FROM python:3.7-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install shared library
COPY --from=shared_lib /app/shared_lib /tmp/shared_lib
RUN pip install /tmp/shared_lib && rm -rf /tmp/shared_lib

COPY . .

EXPOSE 8001
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8001"]
