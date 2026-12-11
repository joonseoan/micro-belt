---
name: modern-docker
description: >-
  Containerize, review, or troubleshoot full-stack applications using Docker,
  Dockerfiles, Docker Compose, images, networks, volumes, and deployment
  configurations. Use for local container setup, production image builds,
  Docker-related failures, and safe container deployment planning.
---

# Modern Docker — Implementation Workflow

Apply only to Docker-related work. Follow the user's and the project's own rules on engineering, security,
testing, cost, and approvals; do not repeat those policies here.

## 1. Inspect the actual environment

1. Locate Dockerfiles, Compose files, `.dockerignore`, lockfiles, scripts,
   environment templates, and existing deployment configuration.
2. Identify running services, required ports, data stores, health checks,
   build contexts, volumes, and service dependencies.
3. Check installed Docker/Compose versions and application/runtime versions.
   Verify relevant syntax in the matching official documentation.
4. Explain in plain words, in the user's language, what each service does and whether the proposed
   command runs locally, inside a container, in CI, or in production.

## 2. Assemble a development environment

1. For a new full-stack project, start with one Compose project and separate
   services for frontend, backend, and the required database. Add Redis and
   workers only when needed. Reuse trusted database images when suitable.
2. Create application-specific Dockerfiles. Use pinned, supported base-image
   versions; keep build tools separate from production runtime with stages.
3. Use lockfiles and deterministic dependency installation. Configure
   `.dockerignore`; avoid copying secrets, local dependencies, and build outputs.
4. Use bind mounts or Compose watch for development code updates when useful;
   prevent mounts from unintentionally masking container dependencies.
5. Use service names for container-to-container connections. Distinguish
   those addresses from `localhost` used by the host or browser.
6. Use named volumes for persistent local database data. Explain that volumes
   are not backups; warn before any command that can erase volumes.
7. Use health checks and `depends_on: condition: service_healthy` when
   readiness affects startup. Do not treat start order as a readiness guarantee.

## 3. Prepare production images and runtime

1. Include only required runtime artifacts and dependencies in the final image.
   For Next.js, inspect the actual output mode (standalone server vs static);
   for NestJS, inspect the compiled entry point and runtime dependencies.
2. Use a non-root runtime user where practical and an appropriate init/signal
   strategy. Verify application shutdown and connection cleanup.
3. Handle build secrets via BuildKit secret/SSH mounts; do not bake credentials
   into images, build arguments, or committed environment files.
4. Review exposed ports, networks, resource limits, logs, and restart policies.
   Keep development-only mounts and tooling out of production configuration.
5. Keep stateful data in volumes or managed storage, not the application image.
   Review database backup, restore, and migration deployment order separately.
6. Inspect image tag/digest strategy, vulnerability updates, and compatibility
   with native modules or ORM-generated clients (OS, architecture, libc).

## 4. Diagnose and verify a container change

1. Identify which layer is failing: build, startup, networking, application,
   dependency readiness, permissions, storage, or shutdown.
2. Inspect relevant Compose configuration, container status/logs, health checks,
   and image metadata; change one verified cause at a time.
3. Choose applicable checks: `docker compose config`, image build,
   `docker compose ps`, targeted logs, connectivity and volume inspection.
4. For changes to runtime behavior, verify startup and graceful shutdown in
   an appropriate non-production environment when permitted.
5. Report checks actually run and their outcomes, without claiming that an
   image build proves application behavior or production readiness.

## Official references

- Docker build best practices: https://docs.docker.com/build/building/best-practices/
- Docker build secrets: https://docs.docker.com/build/building/secrets/
- Compose networking: https://docs.docker.com/compose/how-tos/networking/
- Compose startup order: https://docs.docker.com/compose/how-tos/startup-order/
- Compose production: https://docs.docker.com/compose/how-tos/production/
- Volumes: https://docs.docker.com/engine/storage/volumes/
