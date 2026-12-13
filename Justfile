set dotenv-load := true

tofu_dir := "tofu"
helmfile_dir := "helmfile"
environment := "hobby"
context := env("HOBBY_KUBE_CONTEXT", "do-tor1-jon-hobby")

default:
  @just --list

check-tools:
  @command -v tofu >/dev/null || { echo "missing: tofu"; exit 1; }
  @command -v helm >/dev/null || { echo "missing: helm"; exit 1; }
  @command -v helmfile >/dev/null || { echo "missing: helmfile"; exit 1; }
  @command -v kubectl >/dev/null || { echo "missing: kubectl"; exit 1; }
  @command -v doctl >/dev/null || { echo "missing: doctl"; exit 1; }
  @command -v sops >/dev/null || { echo "missing: sops"; exit 1; }
  @command -v age >/dev/null || { echo "missing: age"; exit 1; }
  @command -v flux >/dev/null || { echo "missing: flux"; exit 1; }

fmt:
  tofu -chdir={{tofu_dir}} fmt -recursive

fmt-check:
  tofu -chdir={{tofu_dir}} fmt -check -recursive

tofu-init:
  tofu -chdir={{tofu_dir}} init

# Validate without accessing remote state or changing the working backend.
tofu-validate:
  #!/usr/bin/env bash
  set -eu
  export TF_DATA_DIR
  TF_DATA_DIR=$(mktemp -d)
  trap 'rm -rf "$TF_DATA_DIR"' EXIT
  tofu -chdir={{tofu_dir}} init -backend=false -lockfile=readonly
  tofu -chdir={{tofu_dir}} validate

tofu-plan: tofu-init
  tofu -chdir={{tofu_dir}} plan

tofu-apply: tofu-init
  tofu -chdir={{tofu_dir}} apply

kubeconfig:
  doctl kubernetes cluster kubeconfig save "$(tofu -chdir={{tofu_dir}} output -raw cluster_id)"

registry-login:
  doctl registries login "$(tofu -chdir={{tofu_dir}} output -raw container_registry_name)"

registry-integrate:
  doctl kubernetes cluster registry add "$(tofu -chdir={{tofu_dir}} output -raw cluster_id)"

# Verify the target before running live Helmfile or Flux commands.
check-context:
  #!/usr/bin/env bash
  set -eu
  expected={{quote(context)}}
  actual=$(kubectl config current-context)
  if [[ "$actual" != "$expected" ]]; then
    echo "Expected $expected, current context is $actual" >&2
    exit 1
  fi

helm-diff: check-context
  cd {{helmfile_dir}} && helmfile --environment {{environment}} --kube-context {{quote(context)}} diff

helm-apply: check-context
  cd {{helmfile_dir}} && helmfile --environment {{environment}} --kube-context {{quote(context)}} apply

helm-template:
  cd {{helmfile_dir}} && helmfile --environment {{environment}} template

flux-check: check-context
  flux --context {{quote(context)}} check

flux-status: check-context
  flux --context {{quote(context)}} get all --all-namespaces
  flux --context {{quote(context)}} get images all --all-namespaces

flux-reconcile: check-context
  flux --context {{quote(context)}} reconcile kustomization fantasy-hockey-database --with-source
  flux --context {{quote(context)}} reconcile kustomization fantasy-hockey --with-source

flux-reconcile-images: check-context
  flux --context {{quote(context)}} reconcile image repository fantasy-hockey-stats
  flux --context {{quote(context)}} reconcile image update hobby-apps

# Render every application and cluster Kustomization.
gitops-template:
  #!/usr/bin/env bash
  set -eo pipefail
  find apps clusters -name kustomization.yaml -print | while IFS= read -r file; do
    echo "Rendering $file"
    kubectl kustomize "$(dirname "$file")" >/dev/null
  done

helm-validate:
  helm lint {{helmfile_dir}}/charts/*
  cd {{helmfile_dir}} && helmfile --environment {{environment}} template >/dev/null

# Check SOPS metadata without needing a private key.
check-secrets:
  #!/usr/bin/env bash
  set -eo pipefail
  find apps clusters helmfile/secrets -name '*.sops.yaml' -print | while IFS= read -r file; do
    sops filestatus "$file" | grep -Eq '"encrypted":[[:space:]]*true' || {
      echo "Expected SOPS encryption in $file" >&2
      exit 1
    }
  done

# Run the same checks as CI without cluster credentials.
validate: fmt-check tofu-validate check-secrets gitops-template helm-validate
