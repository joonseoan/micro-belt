---
name: modern-cicd
description: >-
  Design, implement, review, or troubleshoot CI/CD pipelines, especially
  GitHub Actions workflows for TypeScript full-stack projects, Docker image
  builds, container registries, protected deployments, release verification,
  and recovery. Use when editing workflows or planning automated delivery.
---

# Modern CI/CD — Implementation Workflow

Apply only to CI/CD-related work. Follow the user's and the project's own rules on accuracy, testing,
security, cost, and deployment approval; this skill does not authorize
production deployment or restricted test execution.

## 1. Discover the actual delivery path

1. Inspect repository structure, branches, lockfiles, build and unit-test
   scripts, Dockerfiles, existing `.github/workflows/`, and deployment target.
2. Map the current path from commit to production. Record existing triggers,
   required checks, registry, environment protection, credentials, and rollback.
3. Explain in plain words, in the user's language, the difference between CI (validate changes) and
   CD (deliver/deploy changes), including where each step executes.

## 2. Build the pipeline incrementally

1. **Pull request / CI:** configure installation from the lockfile, project
   lint/type checks when present, and permitted unit tests. Do not silently
   add E2E, browser, or stress tests against the user's or the project's restrictions.
2. **Build:** compile the application and build Docker images after required
   checks pass. Keep caching optional and compatible with correct builds.
3. **Publish:** publish immutable identifiable image versions (commit SHA,
   digest, or release tag) to the chosen registry only from trusted refs.
   Do not use a mutable `latest` tag as the only deployment identifier.
4. **Deploy:** separate deployment from PR validation; require the applicable
   approval and protected environment before affecting production.
5. **Confirm and recover:** define post-deployment health checks, observable
   failures, previous-image recovery, and database migration compatibility.
   An image rollback does not automatically reverse a schema migration.

## 3. Secure workflows and credentials

- Set least-privilege `GITHUB_TOKEN` permissions per workflow/job; grant
  `packages: write` only where registry publication requires it.
- Pin third-party actions to reviewed commit SHAs where practical; verify
  source, maintenance, and version compatibility before changing pins.
- Do not give untrusted pull requests access to deployment credentials or
  execute untrusted code in a privileged deployment context.
- Use GitHub Secrets/environments, and prefer short-lived OIDC credentials
  when the target cloud supports them. Do not log secrets.
- Check availability of environment approvals and secrets for the actual
  account/repository plan; do not assume all GitHub features are free.
- Identify runner minutes, build/storage usage, registry traffic, and hosting
  costs before enabling recurring billable jobs or services.

## 4. Verify without claiming an unperformed deployment

1. Inspect workflow YAML syntax, triggers, job conditions, permissions,
   dependency order, action versions, and secret references.
2. Run permitted local validations when available and inspect actual workflow
   logs after an authorized run. Distinguish checks not yet executable.
3. Confirm artifact identity and origin (commit, image digest, environment).
4. Describe the release gate, monitoring signal, and recovery steps.
5. Report exactly what ran locally, in CI, staging, and production, separately.

## Official references

- GitHub Actions workflow syntax: https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
- Publishing Docker images: https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images
- Secure use: https://docs.github.com/en/actions/reference/security/secure-use
- Deployment environments: https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments
- OIDC: https://docs.github.com/en/actions/reference/security/oidc
