# SRE Local Service

A lightweight, production-minded HTTP service built with Python and FastAPI for local DevOps/SRE verification. Everything runs locally using Docker and Docker Compose with no cloud dependencies or secrets.

## Prerequisites

- **Docker** (with Docker Compose v2, e.g., Docker Desktop or Docker Engine + `docker compose` plugin)
- **Python 3.12+** (only required if running tests or the app outside Docker)

Verify your environment:

```bash
docker --version
docker compose version
```

## Project Structure

```text
sre-local-service/
├── app/
│   ├── __init__.py
│   └── main.py
├── tests/
│   └── test_main.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .dockerignore
└── README.md
```

## Startup

Build the container image and start the service in detached mode:

```bash
docker compose up --build -d
```

The API will be available at `http://localhost:8000`.

### Endpoints

- `GET /` — Returns service metadata (`service`, `version`, `message`)
- `GET /health` — Returns HTTP `200` and `{"status": "healthy"}`
- `GET /docs` — Interactive OpenAPI documentation

## Health Verification

1. Check container status and health state (wait up to ~15s after startup for `healthy`):

   ```bash
   docker compose ps
   ```

2. Inspect detailed Docker health check output:

   ```bash
   docker inspect --format "{{json .State.Health}}" sre-local-service
   ```

3. Query the endpoints directly:

   ```bash
   curl -i http://localhost:8000/health
   curl -i http://localhost:8000/
   ```

   On Windows PowerShell:

   ```powershell
   Invoke-RestMethod http://localhost:8000/health
   Invoke-RestMethod http://localhost:8000/
   ```

4. View live container logs:

   ```bash
   docker compose logs -f
   ```

## Testing

### Option 1: Run `pytest` locally in a virtual environment

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -v
```

### Option 2: Run `pytest` inside a disposable Docker container

If you want to run tests without installing Python packages on your host (mounting `tests/` temporarily since `.dockerignore` excludes `tests/` from the image):

```bash
docker compose build
docker run --rm -v "${PWD}/tests:/app/tests:ro" sre-local-service-sre-local-service pytest -v
```

*(Adjust the image name if your folder name differs; check `docker compose images`.)*

### Verify Crash Recovery (`restart: unless-stopped`)

Confirm the container restarts automatically if the application process terminates unexpectedly:

```bash
docker exec sre-local-service kill 1
sleep 5
docker compose ps
```

## Shutdown

Stop and remove the container and network:

```bash
docker compose down
```

To also remove the built image:

```bash
docker compose down --rmi local
```

## Troubleshooting

- **Port `8000` is already in use**:
  Stop the conflicting process or change the host port mapping in `docker-compose.yml` (for example, `"8080:8000"`).
- **Docker daemon is not running**:
  Start Docker Desktop (or the `docker` service on Linux) and retry `docker compose up --build -d`.
- **Container stays `starting` or becomes `unhealthy`**:
  Check logs with `docker compose logs --tail=50` and inspect the health check output with `docker inspect --format "{{json .State.Health}}" sre-local-service`.
- **Code changes are not reflected**:
  Rebuild the image after editing application files: `docker compose up --build -d`.
- **`ModuleNotFoundError: No module named 'app'` when running `pytest`**:
  Run `python -m pytest -v` from the `sre-local-service/` root directory so the project root is on `PYTHONPATH`.

## Alerting & Short Runbook

### What to Alert On (and Why)

- **Alert**: Container health check failing (`unhealthy` state / consecutive non-200 responses from `GET /health`) **or** more than 2 container restarts within 5 minutes.
- **Why**: With `restart: unless-stopped`, a crash loop can mask an underlying failure while intermittently dropping traffic. Alerting on health-check failures and restart spikes catches both silent hangs (process alive, unable to serve) and crash loops before users feel sustained downtime.

### Runbook: Service Unhealthy or Crash-Looping

1. **Check container state and restart count**:
   ```bash
   docker compose ps
   docker inspect --format "RestartCount={{.RestartCount}} Status={{.State.Status}} Health={{.State.Health.Status}}" sre-local-service
   ```
2. **Inspect recent logs and failed health check output**:
   ```bash
   docker compose logs --tail=100
   docker inspect --format "{{json .State.Health}}" sre-local-service
   ```
3. **Verify host resources and port availability**:
   ```bash
   docker stats --no-stream sre-local-service
   ```
4. **Mitigate**: If a bad image or config change caused the regression, roll back to the previous working commit/image tag and re-run `docker compose up --build -d`.

## What I'd Change / Do Differently

If taking this beyond a 60-minute local service, the main things I'd change are:

1. **Split runtime and dev/test dependencies**: Right now `pytest` and `httpx` live in `requirements.txt` so everything installs cleanly with one file. Separating `requirements-dev.txt` (or using a multi-stage `Dockerfile` / `pyproject.toml`) keeps the production runtime image smaller and reduces its vulnerability surface.
2. **Add zero-downtime updates and readiness separation**: `docker compose up --build -d` briefly interrupts traffic while recreating the single container. Adding a lightweight reverse proxy (e.g., Caddy/Traefik) or moving to Kubernetes (`kind`/Minikube) with separate `/livez` and `/readyz` probes and rolling updates would allow deploys with zero dropped requests.
3. **Add structured JSON logging and `/metrics`**: Emitting JSON logs and Prometheus metrics (request latency, status codes) would make automated alerting and debugging straightforward.
