"""Repository structure, manifest consistency, and static security tests."""

from __future__ import annotations

from pathlib import Path
import re

import yaml


ROOT = Path(__file__).resolve().parent.parent
EXPECTED_IMAGE = "ghcr.io/tayyabmasood911/cloud-devops-cicd-blueprint"
EXPECTED_PORT = 8080

REQUIRED_FILES = [
    "LICENSE",
    "README.md",
    "Makefile",
    "SECURITY.md",
    "config/production.env.example",
    "app/__init__.py",
    "app/main.py",
    "app/requirements.txt",
    "app/requirements-dev.txt",
    "app/tests/test_app.py",
    "docker/Dockerfile",
    "docker/.dockerignore",
    "k8s/namespace.yaml",
    "k8s/service.yaml",
    "k8s/deployment.yaml",
    "k8s/ingress-hpa.yaml",
    "k8s/network-policy.yaml",
    "k8s/kustomization.yaml",
    "terraform/main.tf",
    "terraform/variables.tf",
    "terraform/outputs.tf",
    ".github/workflows/ci-cd-pipeline.yml",
]

REMOVED_FAKE_FILES = [
    "scripts/healthcheck.sh",
    ".github/workflows/ci.yml",
]


def _load_yaml_docs(path: Path) -> list[dict]:
    content = path.read_text(encoding="utf-8")
    return [doc for doc in yaml.safe_load_all(content) if doc is not None]


def test_required_files_exist():
    missing = [rel for rel in REQUIRED_FILES if not (ROOT / rel).is_file()]
    assert not missing, f"Missing required files: {missing}"


def test_removed_fake_files_stay_absent():
    present = [rel for rel in REMOVED_FAKE_FILES if (ROOT / rel).exists()]
    assert not present, f"Legacy fake files must be removed: {present}"


def test_all_yaml_files_parse_cleanly():
    yaml_files = list((ROOT / "k8s").glob("*.yaml")) + list(
        (ROOT / ".github" / "workflows").glob("*.yml")
    )
    assert yaml_files, "Expected YAML files in k8s/ and .github/workflows/"
    for path in yaml_files:
        docs = _load_yaml_docs(path)
        assert docs, f"No YAML documents found in {path}"


def test_image_name_consistent_across_k8s_and_workflow():
    deployment_docs = _load_yaml_docs(ROOT / "k8s" / "deployment.yaml")
    deployment = next(doc for doc in deployment_docs if doc["kind"] == "Deployment")
    image = deployment["spec"]["template"]["spec"]["containers"][0]["image"]
    assert image == f"{EXPECTED_IMAGE}:latest"

    workflow_text = (ROOT / ".github" / "workflows" / "ci-cd-pipeline.yml").read_text(
        encoding="utf-8"
    )
    assert f"IMAGE_NAME: {EXPECTED_IMAGE}" in workflow_text
    assert "t9113" not in workflow_text
    assert "|| true" not in workflow_text


def test_port_8080_consistent_across_dockerfile_and_k8s():
    dockerfile = (ROOT / "docker" / "Dockerfile").read_text(encoding="utf-8")
    assert f"EXPOSE {EXPECTED_PORT}" in dockerfile
    assert f"0.0.0.0:{EXPECTED_PORT}" in dockerfile
    assert "USER 10001:10001" in dockerfile
    assert "HEALTHCHECK" in dockerfile

    deployment = _load_yaml_docs(ROOT / "k8s" / "deployment.yaml")[0]
    container = deployment["spec"]["template"]["spec"]["containers"][0]
    assert container["ports"][0]["containerPort"] == EXPECTED_PORT
    assert container["livenessProbe"]["httpGet"]["path"] == "/healthz"
    assert container["readinessProbe"]["httpGet"]["path"] == "/readyz"
    assert container["securityContext"]["allowPrivilegeEscalation"] is False
    assert container["securityContext"]["readOnlyRootFilesystem"] is True
    assert deployment["spec"]["template"]["spec"]["securityContext"]["runAsNonRoot"] is True

    service = _load_yaml_docs(ROOT / "k8s" / "service.yaml")[0]
    assert service["spec"]["ports"][0]["targetPort"] == "http"


def test_network_policy_has_default_deny_ingress_and_dns_egress():
    policies = _load_yaml_docs(ROOT / "k8s" / "network-policy.yaml")
    names = {p["metadata"]["name"] for p in policies if p.get("kind") == "NetworkPolicy"}
    assert "default-deny-all" in names
    assert "allow-ingress-to-app" in names
    assert "allow-dns-egress" in names


def test_no_hardcoded_secrets_or_private_keys():
    secret_patterns = [
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        re.compile(r"StrictHostKeyChecking\s+no"),
    ]
    text_extensions = {".py", ".yml", ".yaml", ".tf", ".sh", ".md", ".txt", ".example"}
    skip_dirs = {".git", "__pycache__", ".pytest_cache", ".terraform"}

    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.name == "test_validation.py":
            continue
        if path.suffix not in text_extensions and path.name not in {"Dockerfile", "Makefile"}:
            continue
        content = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in secret_patterns:
            assert not pattern.search(content), f"Potential secret match ({pattern.pattern}) in {path}"
