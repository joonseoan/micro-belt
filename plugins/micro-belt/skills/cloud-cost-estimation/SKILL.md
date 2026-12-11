---
name: cloud-cost-estimation
description: Estimate monthly costs of cloud services, managed services, and infrastructure options from official pricing pages and measured usage data, with free-tier terms and billing-alert limits.
when_to_use: Use when planning, recommending, comparing, or reviewing infrastructure, cloud deployment, or managed services (e.g., AWS, managed Redis or databases, container registries, CI/CD runners) - including any answer that mentions a paid service or option, even one you do not recommend.
---

# Cloud Cost Estimation

Apply whenever an answer recommends, compares, or mentions infrastructure or a paid service.

## 1. Cover every option

- Give an estimated monthly cost for each technology considered, including paid options you mention but do not recommend.
- For free or self-hosted options, say so and name the cost that remains (e.g., server, storage, or bandwidth).

## 2. Calculate from official sources

1. Look up the provider's official pricing page or pricing calculator for the planned resources and region.
2. Base usage on measured data. First search for it: the project's code, configuration, and documentation, existing monitoring or logs, and the user's stated requirements; ask the user for the region and expected usage when they are not found.
3. Even when usage is not known yet, look up and show each option's unit prices (e.g., per hour, per GB, per request) with the source URL before asking about usage.
4. Do not guess usage or prices. If measured data still cannot be found, ask the user "May I estimate?" and wait for an answer before calculating with any assumed value; label every assumed value the user approves.
5. Give monthly amounts in dollars with the source URL for each price.
6. Say which prices could not be confirmed.

## 3. Free tier and billing alerts

- For each paid service, look up its free-tier terms on the provider's official page and cite them, or say that none were found.
- When recommending budgets or billing alerts, look up in the provider's official documentation whether they can stop charges or only notify, and state the answer with its source URL.

## 4. Cost review

- Before introducing infrastructure or cloud services:
  - Explain why the service is necessary.
  - Compare available alternatives and their costs.
  - Estimate monthly costs based on expected usage.
  - Identify free-tier limits and potential additional charges.
  - Consider future scaling costs.

- Configure budgets, billing alerts, usage limits, and quotas
  where supported.

- Never assume that billing alerts automatically stop charges.
  Verify whether the provider supports actual spending limits.

- Monitor resource consumption and operational costs
  after deployment.

- Identify unused resources and opportunities to reduce costs.

- Evaluate the cost impact before introducing Redis, workers,
  queues, additional containers, databases, or cloud services.

- Report significant cost increases and recommend
  cost-effective alternatives before implementation.

## Output

A table with one row per option: option, usage and its source, monthly cost (USD), free-tier terms, and source URL. Follow it with the prices that could not be confirmed.
