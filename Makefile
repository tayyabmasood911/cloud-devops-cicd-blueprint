PYTHON ?= python
IMAGE_NAME ?= ghcr.io/tayyabmasood911/cloud-devops-cicd-blueprint
IMAGE_TAG ?= latest

.PHONY: help install lint test tf-validate k8s-validate docker-build validate clean

help:
	@echo "Available targets:"
	@echo "  make install       - Install application and test dependencies"
	@echo "  make lint          - Run Python syntax check and Terraform format check"
	@echo "  make test          - Run pytest on app/tests/ and tests/"
	@echo "  make tf-validate   - Run terraform fmt -check, init -backend=false, and validate"
	@echo "  make k8s-validate  - Render and validate k8s/ manifests with kustomize"
	@echo "  make docker-build  - Build multi-stage container image"
	@echo "  make validate      - Run lint, test, tf-validate, and k8s-validate"
	@echo "  make clean         - Remove local cache files"

install:
	$(PYTHON) -m pip install -r app/requirements-dev.txt

lint:
	$(PYTHON) -m py_compile app/__init__.py app/main.py app/tests/test_app.py tests/test_validation.py
	terraform fmt -check -recursive terraform/

test:
	pytest -v app/tests/ tests/

tf-validate:
	terraform fmt -check -recursive terraform/
	terraform -chdir=terraform init -backend=false
	terraform -chdir=terraform validate

k8s-validate:
	kubectl kustomize k8s/ > /dev/null

docker-build:
	docker build -t $(IMAGE_NAME):$(IMAGE_TAG) -f docker/Dockerfile .

validate: lint test tf-validate k8s-validate

clean:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('.pytest_cache')]"
