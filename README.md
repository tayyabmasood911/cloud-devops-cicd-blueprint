# Cloud DevOps CI/CD Blueprint

<p align="center">
  <img src="docs/images/architecture-white.jpg" alt="Cloud DevOps CI/CD Blueprint Architecture" width="100%" />
</p>

A reference repository combining a small Python FastAPI service, a multi-stage non-root Docker build, Kubernetes manifests (with Kustomize and NetworkPolicies), an AWS VPC Terraform configuration, and a GitHub Actions CI/CD workflow using OIDC for optional EKS deployment.

> **Status & Honesty Note:** This is a template/blueprint repository. It has been validated locally (unit tests, manifest checks, Terraform format/validation). The Terraform VPC, EKS cluster, GHCR image publishing, Ingress TLS certificates, and AWS OIDC deployment **have not been live-deployed** from this repository.

## What Is Included

- **`app/`**: FastAPI HTTP service (`app/main.py`) with `/`, `/healthz`, `/readyz`, and `/api/info`, pinned requirements (`app/requirements.txt`, `app/requirements-dev.txt`), and pytest unit tests (`app/tests/test_app.py`).
- **`docker/`**: Multi-stage `python:3.12-slim` Dockerfile running Gunicorn + UvicornWorker as non-root user `10001:10001` on port `8080`, with a `HEALTHCHECK` against `/healthz`.
- **`k8s/`**: Namespace (`cloud-blueprint` with restricted Pod Security labels), Deployment, Service, Ingress (`api.example.com` placeholder), HorizontalPodAutoscaler, default-deny NetworkPolicies (allowing TCP `8080` ingress from `ingress-nginx` and UDP/TCP `53` DNS egress to `kube-system`), and `kustomization.yaml`.
- **`terraform/`**: AWS Multi-AZ VPC, 2 public and 2 private subnets, NAT Gateway, route tables, and security group (`terraform/main.tf`, `variables.tf`, `outputs.tf`). Note that the S3 remote state backend block is commented out until you supply your own bucket/table.
- **`.github/workflows/ci-cd-pipeline.yml`**:
  1. `test-and-validate`: Python syntax check, `pytest -v app/tests/ tests/`, and `kubectl kustomize k8s/`.
  2. `terraform-validate`: `terraform fmt -check -recursive terraform/`, `terraform init -backend=false`, and `terraform validate`.
  3. `docker-build-and-scan`: `docker build` and Trivy scan (`exit-code: '1'` on unfixed-filtered `CRITICAL` vulnerabilities).
  4. `publish-image`: Pushes `ghcr.io/tayyabmasood911/cloud-devops-cicd-blueprint:<sha>` and `:latest` on `push` to `main`.
  5. `deploy-eks`: Runs only when `github.event_name == 'push' && github.ref == 'refs/heads/main' && vars.ENABLE_AWS_DEPLOY == 'true'`, authenticating via AWS OIDC (`aws-actions/configure-aws-credentials@v4`).
- **`tests/test_validation.py`**: Static validation tests checking required files, YAML parsing, image/port consistency across Dockerfile/K8s/workflow, securityContext fields, NetworkPolicies, and absence of hardcoded keys.

## What Is Not Live-Deployed / Requires User Setup

- An AWS account, S3/DynamoDB backend for Terraform state, and provisioned VPC/EKS cluster.
- GitHub Actions repository secret `AWS_DEPLOY_ROLE_ARN` and variables `ENABLE_AWS_DEPLOY=true` and `EKS_CLUSTER_NAME`.
- An `ingress-nginx` controller, `cert-manager` ClusterIssuer (`letsencrypt-prod`), and a real domain replacing `api.example.com` in `k8s/ingress-hpa.yaml`.
- Container image publishing to `ghcr.io/tayyabmasood911/cloud-devops-cicd-blueprint` (runs on GitHub Actions push to `main`).

## Repository Structure

```text
.
|-- .github/workflows/
|   `-- ci-cd-pipeline.yml   # GitHub Actions CI/CD workflow
|-- app/
|   |-- __init__.py
|   |-- main.py              # FastAPI app (/, /healthz, /readyz, /api/info)
|   |-- requirements.txt     # Runtime dependencies
|   |-- requirements-dev.txt # Dev/test dependencies
|   `-- tests/
|       `-- test_app.py      # Pytest tests for FastAPI endpoints
|-- config/
|   `-- production.env.example
|-- docker/
|   |-- .dockerignore
|   `-- Dockerfile           # Multi-stage non-root Gunicorn/Uvicorn image
|-- docs/images/             # Architecture diagrams
|-- k8s/
|   |-- deployment.yaml
|   |-- ingress-hpa.yaml
|   |-- kustomization.yaml
|   |-- namespace.yaml
|   |-- network-policy.yaml
|   `-- service.yaml
|-- terraform/
|   |-- main.tf
|   |-- outputs.tf
|   `-- variables.tf
|-- tests/
|   `-- test_validation.py   # Manifest, image, port, and secret checks
|-- LICENSE
|-- Makefile
|-- pyproject.toml
|-- README.md
`-- SECURITY.md
```

## Quick Start

### Prerequisites
- Python `>= 3.12`
- Docker Engine (for container builds)
- Terraform `>= 1.5` (for `tf-validate`)
- `kubectl` with Kustomize (for `k8s-validate`)

### Local Commands

```bash
# 1. Clone the repository
git clone https://github.com/tayyabmasood911/cloud-devops-cicd-blueprint.git
cd cloud-devops-cicd-blueprint

# 2. Install Python dependencies
make install

# 3. Run unit tests and repository validation tests
make test

# 4. Run syntax, Terraform, and Kustomize checks
make lint
make tf-validate
make k8s-validate

# 5. Build the container image locally
make docker-build

# 6. Run the API locally
uvicorn app.main:app --host 127.0.0.1 --port 8080 --reload
```

## Configuration Reference

| Variable | Default | Description |
| :--- | :--- | :--- |
| `APP_NAME` | `cloud-devops-cicd-blueprint` | Service name returned in `/` and `/api/info` |
| `APP_VERSION` | `1.0.0` | Version string returned in `/` and `/api/info` |
| `APP_READY` | `true` | Controls `/readyz` response (`200` when true, `503` when `false`/`0`/`no`) |
| `ENVIRONMENT` | `development` (`production` in Docker/K8s) | Environment label returned in API responses |
| `LOG_LEVEL` | `info` | Log level label returned in `/api/info` |
| `PORT` | `8080` | Container listening port |

## Security Notes

- Container runs as UID/GID `10001` with no shell login (`/usr/sbin/nologin`).
- Kubernetes Deployment sets `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`, `seccompProfile: RuntimeDefault`, drops all capabilities, disables service account token automount, and mounts `/tmp` as `emptyDir`.
- AWS deployment uses short-lived OIDC credentials rather than static IAM access keys.
- Security disclosures: see [SECURITY.md](SECURITY.md).

## Author

**Tayyab Masood**  
- GitHub: [@tayyabmasood911](https://github.com/tayyabmasood911)

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
