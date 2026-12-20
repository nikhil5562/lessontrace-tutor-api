# Azure deployment

The template is resource-group scoped. It creates a Consumption Container
Apps environment, Standard ACR by default (configurable to Basic), PostgreSQL
Flexible Server, a user-assigned pull identity, the `tutor-api` app, and the
manual `tutor-release` job.
Deployment is manual through `.github/workflows/tutor-api-deploy.yml`; no
Azure credentials are stored in this repository.

## One-time Azure and OIDC setup

Install Azure CLI and sign in interactively. Choose a globally unique resource
group name, then create the group in Central India:

```bash
az login
export RESOURCE_GROUP="lessontrace-tutor-api"
az group create --name "$RESOURCE_GROUP" --location centralindia
```

Create an Entra application and service principal for GitHub Actions. Save
the printed IDs in a secure admin session; do not add them to the repository:

```bash
APP_ID="$(az ad app create \
  --display-name lessontrace-tutor-api-deploy \
  --query appId -o tsv)"
SP_OBJECT_ID="$(az ad sp create --id "$APP_ID" --query id -o tsv)"
TENANT_ID="$(az account show --query tenantId -o tsv)"
SUBSCRIPTION_ID="$(az account show --query id -o tsv)"
RG_ID="$(az group show --name "$RESOURCE_GROUP" --query id -o tsv)"
```

Add a federated credential for the GitHub `production` environment. If
deploying from a fork, replace `nikhil5562/lessontrace-tutor-api` below
with its exact owner and name. A credential for another repository will not work. Use a separate
resource group if you already have a deployment you want to preserve.

```bash
az ad app federated-credential create \
  --id "$APP_ID" \
  --parameters '{
    "name": "lessontrace-production",
    "issuer": "https://token.actions.githubusercontent.com",
    "subject": "repo:nikhil5562/lessontrace-tutor-api:environment:production",
    "audiences": ["api://AzureADTokenExchange"]
  }'
```

The deployment principal needs `Contributor` to create/update resources and
`Role Based Access Control Administrator` (or `User Access Administrator`)
at the resource-group scope so Bicep can create the ACR pull-role assignment:

```bash
az role assignment create \
  --assignee-object-id "$SP_OBJECT_ID" \
  --assignee-principal-type ServicePrincipal \
  --role Contributor \
  --scope "$RG_ID"
az role assignment create \
  --assignee-object-id "$SP_OBJECT_ID" \
  --assignee-principal-type ServicePrincipal \
  --role "Role Based Access Control Administrator" \
  --scope "$RG_ID"
```

## Bootstrap the image registry

The first infrastructure deployment has no ACR image to run yet. The
`imageTag` parameter defaults to `bootstrap`; that value selects the public
`mcr.microsoft.com/k8se/quickstart:latest` placeholder while Bicep creates
the registry and app resources. Set `POSTGRES_ADMIN_PASSWORD` and
`META_API_KEY` in the current shell, then preview and create the bootstrap
resources:

```bash
az deployment group what-if \
  --resource-group "$RESOURCE_GROUP" \
  --template-file tutor_api/infra/main.bicep \
  --parameters tutor_api/infra/main.bicepparam \
    postgresAdminPassword="$POSTGRES_ADMIN_PASSWORD" \
    metaApiKey="$META_API_KEY" \
    langfusePublicKey="${LANGFUSE_PUBLIC_KEY:-}" \
    langfuseSecretKey="${LANGFUSE_SECRET_KEY:-}" \
    langfuseHost="${LANGFUSE_HOST:-https://cloud.langfuse.com}" \
    imageTag=bootstrap
az deployment group create \
  --resource-group "$RESOURCE_GROUP" \
  --template-file tutor_api/infra/main.bicep \
  --parameters tutor_api/infra/main.bicepparam \
    postgresAdminPassword="$POSTGRES_ADMIN_PASSWORD" \
    metaApiKey="$META_API_KEY" \
    langfusePublicKey="${LANGFUSE_PUBLIC_KEY:-}" \
    langfuseSecretKey="${LANGFUSE_SECRET_KEY:-}" \
    langfuseHost="${LANGFUSE_HOST:-https://cloud.langfuse.com}" \
    imageTag=bootstrap
```

After that deployment creates ACR, give the GitHub principal permission to
build and push:

```bash
ACR_NAME="$(az acr list --resource-group "$RESOURCE_GROUP" --query '[0].name' -o tsv)"
ACR_ID="$(az acr show --name "$ACR_NAME" --resource-group "$RESOURCE_GROUP" --query id -o tsv)"
az role assignment create \
  --assignee-object-id "$SP_OBJECT_ID" \
  --assignee-principal-type ServicePrincipal \
  --role AcrPush \
  --scope "$ACR_ID"
```

The workflow builds the Tutor API on the GitHub runner, pushes the
commit-tagged image with `docker/build-push-action`, updates the release job,
runs that job to apply migrations and ingestion, then updates the API app and
smoke-tests the HTTPS endpoints. On later runs it preserves the currently
deployed image during the infrastructure update before rolling forward.

The runner-side build intentionally does not use `az acr build`. That command
starts an Azure Container Registry Task, and Microsoft's documentation notes
that ACR Task runs are temporarily paused from Azure free credits:
[ACR Tasks overview](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-tasks-overview).
Building locally on the runner and pushing with `az acr login` avoids that
subscription restriction while retaining the same registry.

The example `main.bicepparam` contains no credentials. It reads secrets from
environment variables when used directly; the GitHub workflow passes
environment secrets as secure Bicep parameters. For a local deployment, set
the required `POSTGRES_ADMIN_PASSWORD` and `META_API_KEY` securely in the
calling shell. `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are optional;
empty values omit the corresponding Langfuse configuration.

## GitHub environment configuration

Create a GitHub environment named `production`. Add required reviewers if the
deployment should wait for approval. Configure these **variables**:

| Variable | Value |
| --- | --- |
| `AZURE_CLIENT_ID` | Entra application/client ID |
| `AZURE_TENANT_ID` | Entra tenant ID |
| `AZURE_SUBSCRIPTION_ID` | Azure subscription ID |
| `AZURE_RESOURCE_GROUP` | Resource group created above |
| `ACR_NAME` | ACR name output by `az acr list` |
| `LANGFUSE_HOST` | Langfuse URL; optional, defaults to Cloud |
| `BUDGET_EMAIL` | Optional budget notification address; setting it enables the monthly budget |
| `BUDGET_START_DATE` | Fixed `YYYY-MM-01T00:00:00Z` date; required with `BUDGET_EMAIL`, and keep unchanged after budget creation |

Configure these **environment secrets**:

| Secret | Required |
| --- | --- |
| `POSTGRES_ADMIN_PASSWORD` | Yes |
| `META_API_KEY` | Yes for answer/tutor endpoints |
| `LANGFUSE_PUBLIC_KEY` | No |
| `LANGFUSE_SECRET_KEY` | No |

The workflow uses `azure/login@v2` with GitHub OIDC and requests
`id-token: write`; it does not use a client secret. Run **Actions → Deploy
Tutor API → Run workflow** on the deployment branch. Review the what-if
output and approve the `production` environment if approval is enabled.
The deployment identity needs `AcrPush` on the registry for the runner-side
Docker push; `Contributor` on the resource group also covers that registry
operation.

## Local template validation

The template was validated with standalone Bicep CLI 0.36.1. These commands
are local-only and do not deploy resources:

```bash
cd tutor_api/infra
bicep build main.bicep
bicep lint main.bicep
```

If Bicep reports `BCP081` for `Microsoft.Consumption/budgets@2026-06-01`,
the local CLI lacks type definitions for the optional budget resource.
Compilation alone does not validate those properties. Check the Azure
what-if output before any deployment.

## Azure for Students costs

The Azure for Students offer lists a $100 credit and the allowances below.
With typical development use kept within those grants, expect approximately
**US$0–2/month in year one**; actual charges vary by region and usage. The
credit can cover eligible usage outside the free amounts. Source:
[Azure for Students](https://azure.microsoft.com/en-us/free/students).

| Resource | Free amount | Expected cost |
| --- | --- | --- |
| PostgreSQL Flexible Server Burstable `Standard_B1ms` | 750 hours/month, 32 GB storage, and 32 GB backup, free for 12 months | $0 in year one within the allowance; billed at regional rates after the 12-month benefit |
| Container Registry Standard | One Standard registry free for 12 months | $0 for the first 12 months; Standard is billed afterwards. Change `acrSku` to `Basic` to reduce the registry tier cost |
| Container Apps Consumption (API and release job) | 180,000 vCPU-seconds, 360,000 GiB-seconds, and 2 million requests/month, always free | $0 while within the grant; excess usage is billed. At 1 vCPU / 2 GiB, the grant is about 50 active hours/month; scale-to-zero keeps idle compute free |
| Log Analytics | No Azure for Students allowance assumed in this estimate | About $0–2/month at low development log volume; additional ingestion is billed |
| User-assigned managed identity | No separate charge | $0 |
| Resource-group cost budget | No separate charge for budget alerts | $0 |
| Meta API | Not covered by Azure grants | Billed separately by Meta; not included in the Azure estimate |

After 12 months, PostgreSQL B1MS and Standard ACR become billable. Switch the
registry SKU to Basic with the `acrSku` parameter, and stop or delete the
PostgreSQL server when idle; stopping can leave storage charges. App Service
is not used by this deployment, and its student offer is only one hour/day.

Set the GitHub repository variable `BUDGET_EMAIL` to one notification address
and `BUDGET_START_DATE` to a fixed first-of-month UTC value such as
`2026-11-01T00:00:00Z` to deploy the default $5 monthly resource-group budget
with actual-cost alerts at 50%, 80%, and 100%, plus a 100% forecast alert.
The budget deploys only when both values are set. Because Azure budgets reject
a changed start date on update, keep `BUDGET_START_DATE` unchanged after
creation. The workflow passes it consistently to what-if, create, and app
rollout deployments.

## Tear down

Deleting the resource group removes the app, job, server, registry, identity,
workspace, and role assignment created in it:

```bash
az group delete --name "$RESOURCE_GROUP" --yes --no-wait
```

The command is irreversible. Export any database data or images you need
before running it.
