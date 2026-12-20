# Step 6: Docker, CI, and Azure

## What this step adds

The final step packages the Tutor API and its local runtimes into a
reproducible image, makes migrations and course ingestion a one-shot release
operation, and adds a CI path that tests both Python and the built container.
The Azure template runs the same image in Container Apps and uses OIDC for
GitHub Actions authentication.

## Dockerfile walkthrough

The build context is the repository root because application settings resolve
course files relative to `REPO_ROOT`. The root `.dockerignore` is an
allowlist: it includes runtime source, migration and dependency files, the
WASI fetch script, the frozen lessons and their JSON catalog. Local virtual
environments, `.wasi`, `.env`, study notes and tests are not build inputs.
The image preserves `/app/tutor_api`, `/app/course_content/catalog.json` and
`/app/course_content/python-fundamentals-v2/` so the same settings work in
the image and in the repository.

The builder uses Python 3.12 and a pinned `uv` image. It syncs the frozen lock
without dev dependencies before copying source, then syncs the project,
fetches the checksum-pinned WASI Python build, and pre-downloads the
embedding and reranker models. `fastembed 0.9.1` accepts `cache_dir` on both
`TextEmbedding` and `TextCrossEncoder`; it does not use the planned
`FASTEMBED_CACHE_PATH` environment variable. `Settings.model_cache_dir`
therefore passes `/app/models` directly to both APIs.

The runtime stage copies the virtual environment, source, course files, WASI
runtime, and models, but not the builder or uv binary. It runs as UID 10001.
The process needs a real writable home, `/home/tutor`, because Wasmtime's
optional compilation cache is stored under the user's home directory.

### Interview story: works on my machine vs. a non-root container

The sandbox worked under the developer account, but its first container run
returned a generic WASI startup failure. Calling the worker directly exposed
the real cause: Wasmtime could not create `/app/.cache/wasmtime`, because
`/app` was the non-root user's home and was not writable. The worker already
translated broad exceptions into a generic sandbox response, hiding this
filesystem-specific detail. Giving UID 10001 a writable `/home/tutor` fixes
the cache location; catching `WasmtimeError` when cache setup is unavailable
also lets Wasmtime compile without caching instead of disabling execution.
The image runs `print(1)` as the non-root user during build, verifies stdout,
and preserves the resulting compile cache for the first learner request.
That cache may not match the CPU features of an Azure host, so each process
also warms the sandbox in a daemon startup thread with a 60-second timeout.
`/ready` returns `{"status":"starting"}` until that attempt finishes; a failed
warm-up logs a generic warning and releases readiness because code execution
is an optional feature. This keeps a cold replica from charging the first
learner for Wasmtime compilation while retaining the writable-home fallback.

Measured once in the runtime build step, the first uncached `print(1)` took
**4.072 s**. The first `/run` request in the running image, using the baked
cache, took **0.372 s**. These single observations demonstrate the effect of
the cache; they are not a latency distribution.

## Run it in the container

From `tutor_api/`:

```bash
docker compose --profile app up -d --wait --build
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/ready
curl 'http://127.0.0.1:8000/search?q=python+list&limit=2'
docker compose exec -T api id
```

The release service upgrades Alembic, loads course lessons, and ingests
changed chunks before the API starts. It may be run again with
`docker compose --profile app run --rm release`; it does not embed unchanged
chunks again. Create a test learner with
`docker compose exec -T api python -m tutor.create_learner smoke`, then use
the printed bearer token for `/run`. The guest can execute `print(1+1)` but
cannot read `/etc/passwd`.

In an earlier build, the image measured **1,042,866,383 bytes (995 MiB)**. The
`docker compose --profile app up -d --wait --build` completed in **52 s** with
the local BuildKit cache warm. The API's three cold starts, measured from the
Docker container `StartedAt` timestamp to the first `/ready` HTTP 200, were:

| Run | Start to ready |
| --- | ---: |
| 1 | 3.621 s |
| 2 | 3.935 s |
| 3 | 3.273 s |

Liveness and readiness are different contracts. `/health` says the process is
alive without touching PostgreSQL, so it can be used for liveness. `/ready`
runs `SELECT 1`; a database failure returns a generic 503 and keeps the
instance out of service.

## CI pipeline

```mermaid
flowchart TD
    PR[Pull request or push to main] --> T[Test job]
    T --> DB[PostgreSQL 17 with pgvector]
    T --> Checks[Alembic, Ruff, mypy, full pytest]
    Checks --> I[Build image with Buildx]
    I --> C[Compose app profile]
    C --> Smoke[/health, /ready, /search smoke tests]
```

The test job caches the pinned WASI archive by the fetch script hash and local
FastEmbed models by model name. It uses a disposable PostgreSQL service. Unit
and integration tests substitute scripted model clients and tracing fakes, so
CI requires neither `META_API_KEY` nor Langfuse keys. The image job loads the
built image into Docker and uses `TUTOR_API_IMAGE` so Compose does not rebuild
it.

## Azure architecture

```mermaid
flowchart LR
    GH[GitHub Actions<br/>production environment] -->|OIDC token| Entra[Entra federated credential]
    Entra -->|Contributor and RBAC role| Deploy[Resource-group deployment]
    Deploy --> ACA[Container Apps environment<br/>Consumption]
    Deploy --> ACR[ACR Standard by default<br/>admin disabled]
    UAMI[User-assigned identity<br/>AcrPull] --> ACR
    ACA --> App[Container App<br/>0-2 replicas]
    ACA --> Job[Manual tutor-release job]
    App -->|TLS/PostgreSQL| PG[(PostgreSQL Flexible Server<br/>pgvector)]
    Job --> PG
    GH -->|runner Docker build and push| ACR
    App -->|optional trace| LF[Langfuse endpoint]
    Job --> Logs[Log Analytics]
    App --> Logs
```

The resource-group Bicep template creates a 30-day Log Analytics workspace,
Consumption environment, Standard ACR by default with admin access disabled,
pull identity and `AcrPull` role assignment, PostgreSQL Flexible Server (Burstable
`Standard_B1ms`, 16, 32 GB, seven-day backup, no HA), and the API and release
job. PostgreSQL has public networking with the Azure-services firewall rule
and requires TLS. Both the API and the release job use `sslmode=verify-full`
and the image's CA bundle: they check the certificate chain and the server's
hostname rather than just encrypting traffic. `azure.extensions=VECTOR`
enables pgvector. The API has
external port 8000 ingress, a 1 CPU / 2 GiB limit, liveness, readiness, and
startup probes, and an HTTP concurrency scale rule at 20 requests.

## OIDC and secret flow

The manual deploy workflow is restricted to `workflow_dispatch` and the
GitHub `production` environment. `azure/login@v2` exchanges the job's
short-lived GitHub OIDC token for Azure access. The Entra federated credential
matches the exact repository and environment subject; no Azure client secret
is stored in GitHub.

PostgreSQL's admin password and the Meta key are GitHub environment secrets.
The Bicep deployment builds the database URL as a secure Container Apps
secret. Optional Langfuse public/secret keys are only added when provided.
Container environment variables reference secrets rather than containing
their values in the template. The Langfuse host is a non-secret setting.
Never put credentials in `.bicepparam`, `.env.example`, or a committed workflow.

## Release migrations and scale-to-zero

Migrations and ingestion run in `tutor-release`, not in every API startup.
If each replica ran Alembic on startup, concurrent replicas could race while
altering the same schema. The release job runs once with the new image, then
the API is updated. It has a 30-minute timeout and can be started manually
after a separate migration-only change.

The app scales from zero to two replicas at a concurrency threshold of 20.
Scale-to-zero avoids idle Container Apps compute, but the first request pays
container startup cost. The 65 MB embedding model is in the image cache; it
still needs to be loaded into the process on the first search, so scale-to-zero
is a cost/latency trade-off rather than an instantaneous wake-up.

### Azure for Students

The student offer includes one Standard registry and a B1MS PostgreSQL server
free for 12 months, plus monthly Container Apps grants. Typical development
use is expected to cost about $0–2/month in year one; switch ACR to Basic after
the benefit ends and stop or delete PostgreSQL when idle. See the infra README
for the complete allowances, budget variables, and offer source.

The Tutor API rate and token limits are backed by PostgreSQL `UsageRecord`
rows. A row lock on the learner serializes reservations, making these limits
shared across API replicas instead of multiplying an in-memory counter.

## What is not production-grade yet

- PostgreSQL has a public endpoint, even though firewall access is restricted
  to Azure services. Private networking and private DNS would be preferable.
- The deployment is single-region and PostgreSQL has no HA. Backups are
  enabled, but restore and failover procedures are not automated here.
- There is no WAF, custom domain, centralized alert policy, or tested
  disaster-recovery plan.
- Scale-to-zero can add latency, and one Container App revision is not a
  substitute for a full release/rollback strategy.
- The API budget is request-level, not exact provider-token billing, and the
  demo's access tokens need a production lifecycle and rotation policy.

## Break it on purpose

1. Remove the course-content allowlist entry from `.dockerignore`. Build the
   image and observe why the release process cannot load lessons.
2. Change `/ready` to query a nonexistent table. Compare `/health` and
   `/ready`, then inspect how Compose treats the unhealthy container.
3. Change the model-cache directory in the builder but not the runtime
   environment. Inspect the image and explain when a second model download
   would occur.
4. Temporarily run the container as root, then as UID 10001 with an
   unwritable home. Compare the Wasmtime cache behavior and restore the
   writable home configuration.
5. Change the `AcrPull` role assignment scope or remove it. Use a test Azure
   environment to observe the image-pull error, then restore least-privilege
   access.

## Interview questions

1. **Why is the build context the repository root?** Settings resolve course
   data and the JSON catalog relative to `REPO_ROOT`; the root context preserves
   that layout without copying the whole repository.
2. **Why use a multi-stage image?** The runtime keeps only the venv, required
   source/data, WASI runtime, models, and OS libraries; it does not need uv or
   build tooling.
3. **Why bake models into the image?** Search and reranking do not need to
   fetch weights at startup, and the image has a stable model-cache path.
4. **Why does the API have separate liveness and readiness probes?** Liveness
   checks the process; readiness checks its database dependency and controls
   whether it should receive traffic.
5. **Why run migrations as a release job?** It serializes schema changes once
   per release rather than racing when multiple API replicas start.
6. **Why use a startup probe?** It gives the Python process and application
   initialization time before liveness checks can restart the container.
7. **How does GitHub authenticate to Azure?** OIDC uses a federated Entra
   credential with a repository/environment subject instead of a long-lived
   client secret.
8. **How does the app pull from an admin-disabled ACR?** A user-assigned
   identity on the app and job has the scoped `AcrPull` role.
9. **What is the scale-to-zero trade-off?** It saves idle app compute but
   introduces startup and model-load latency on the next request.
10. **Does scaling replicas multiply the rate limit?** No. Usage records and
    row locking are in PostgreSQL, shared by replicas.
11. **What did the sandbox container failure teach you?** A home directory
    writable on a development host may be read-only in a non-root image; test
    cache and temporary-file behavior under the actual runtime UID.
12. **What would you change before handling real production traffic?** Add
    private database networking, WAF/custom domain, HA and recovery testing,
    alerting, and a more complete key lifecycle.
