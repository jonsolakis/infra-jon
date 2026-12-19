set dotenv-load := true

tofu_dir := "tofu"
helmfile_dir := "helmfile"
environment := "hobby"
context := "do-tor1-jon-hobby"
export KUBECONFIG := env("HOME") + "/.kube/hobby.yaml"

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
  scripts/hobby-check --refresh

registry-login:
  doctl registries login "$(tofu -chdir={{tofu_dir}} output -raw container_registry_name)"

registry-integrate:
  doctl kubernetes cluster registry add "$(tofu -chdir={{tofu_dir}} output -raw cluster_id)"

# Verify the target before running live Helmfile or Flux commands.
check-context:
  test {{quote(context)}} = do-tor1-jon-hobby
  test "$KUBECONFIG" = "$HOME/.kube/hobby.yaml"
  scripts/hobby-check

helm-diff: check-context
  cd {{helmfile_dir}} && helmfile --kubeconfig "$KUBECONFIG" --environment {{environment}} --kube-context {{quote(context)}} diff

helm-apply: check-context
  cd {{helmfile_dir}} && helmfile --kubeconfig "$KUBECONFIG" --environment {{environment}} --kube-context {{quote(context)}} apply

helm-template:
  cd {{helmfile_dir}} && helmfile --environment {{environment}} template

flux-check: check-context
  flux --kubeconfig "$KUBECONFIG" --context {{quote(context)}} check

flux-status: check-context
  flux --kubeconfig "$KUBECONFIG" --context {{quote(context)}} get all --all-namespaces
  flux --kubeconfig "$KUBECONFIG" --context {{quote(context)}} get images all --all-namespaces

flux-reconcile: check-context
  flux --kubeconfig "$KUBECONFIG" --context {{quote(context)}} reconcile kustomization fantasy-hockey-database --with-source
  flux --kubeconfig "$KUBECONFIG" --context {{quote(context)}} reconcile kustomization fantasy-hockey --with-source

flux-reconcile-images: check-context
  flux --kubeconfig "$KUBECONFIG" --context {{quote(context)}} reconcile image repository fantasy-hockey-stats
  flux --kubeconfig "$KUBECONFIG" --context {{quote(context)}} reconcile image update hobby-apps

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

# Summarize node and pod health without requiring metrics.
health: check-context
  #!/usr/bin/env bash
  set -euo pipefail
  expected={{quote(context)}}
  if ! nodes=$(kubectl --kubeconfig "$KUBECONFIG" --context "$expected" get nodes -o json); then
    echo 'Health unavailable: failed to read nodes.' >&2
    exit 1
  fi
  if ! pods=$(kubectl --kubeconfig "$KUBECONFIG" --context "$expected" get pods -A -o json); then
    echo 'Health unavailable: failed to read pods.' >&2
    exit 1
  fi

  if ! report=$(printf '%s\n' "$nodes" "$pods" | jq -esr '
    def ready:
      [.status.conditions[]? | select(.type == "Ready") | .status][0] // "Missing";
    if length != 2 or any(.[]; (.items | type) != "array") then
      error("invalid cluster response")
    else . end |
    .[0].items as $nodes |
    [$nodes[] | select(ready != "True") |
      "Node \(.metadata.name): Ready=\(ready)"] as $bad_nodes |
    [.[1].items[] | .status as $s |
      select($s.phase != "Succeeded") |
      ([$s.initContainerStatuses[]?, $s.containerStatuses[]?] |
        any(.state.waiting.reason == "CrashLoopBackOff")) as $crash |
      (if $crash then "CrashLoopBackOff"
       elif $s.phase == "Pending" or $s.phase == "Failed" then
         ([$s.phase, $s.reason] | map(select(. != null)) | unique | join(" "))
       elif $s.phase == "Running" and ready != "True" then "Running, Ready=\(ready)"
       else empty end) as $reason |
      "Pod \(.metadata.namespace)/\(.metadata.name): \($reason)"] as $bad_pods |
    ($nodes | length) as $total |
    ($total - ($bad_nodes | length)) as $ready |
    (if $total > 0 and $ready == $total and ($bad_pods | length) == 0
     then "Healthy" else "Degraded" end),
    "Ready nodes: \($ready)/\($total)",
    "Pods needing attention: \($bad_pods | length)",
    (if $total == 0 then "No nodes found" else empty end),
    $bad_nodes[], $bad_pods[]'); then
    echo 'Health unavailable: could not process cluster data.' >&2
    exit 1
  fi
  printf '%s\n' "$report"
  [[ "$report" == Healthy$'\n'* ]]

resources: check-context
  #!/usr/bin/env bash
  set -euo pipefail
  nodes=$(kubectl --kubeconfig "$KUBECONFIG" --context {{quote(context)}} get nodes -o json)
  claims=$(kubectl --kubeconfig "$KUBECONFIG" --context {{quote(context)}} get pvc -A -o json)

  echo 'Node capacity and allocatable'
  printf 'NODE\tCPU\tMEMORY\tALLOC_CPU\tALLOC_MEMORY\n'
  printf '%s\n' "$nodes" | jq -r '.items[] | [.metadata.name, .status.capacity.cpu, .status.capacity.memory, .status.allocatable.cpu, .status.allocatable.memory] | @tsv'

  echo 'Node CPU and memory usage'
  kubectl --kubeconfig "$KUBECONFIG" --context {{quote(context)}} top nodes || echo 'Warning: node metrics unavailable. Check Metrics API availability and access.' >&2
  echo 'Pod CPU and memory usage'
  kubectl --kubeconfig "$KUBECONFIG" --context {{quote(context)}} top pods -A || echo 'Warning: pod metrics unavailable. Check Metrics API availability and access.' >&2

  echo 'Persistent volume claims'
  printf 'NAMESPACE\tPVC\tCAPACITY\tUSED_BYTES\n'
  node_names=$(printf '%s\n' "$nodes" | jq -r '.items[].metadata.name')
  {
    printf '%s\n' "$claims"
    for node in $node_names; do
      if ! kubectl --kubeconfig "$KUBECONFIG" --context {{quote(context)}} get --raw "/api/v1/nodes/$node/proxy/stats/summary" | jq -c '[.pods[]?.volume[]? | select(.pvcRef and (.usedBytes | type == "number")) | {namespace: .pvcRef.namespace, name: .pvcRef.name, used: .usedBytes}]'; then
        echo "Warning: kubelet volume stats unavailable for $node. PVC usage may be incomplete." >&2
      fi
    done
  } | jq -sr '
    .[0].items as $claims | (.[1:] | flatten) as $stats |
    $claims[] | .metadata as $m |
    [$m.namespace, $m.name, (.status.capacity.storage // "unknown"),
      ([$stats[] | select(.namespace == $m.namespace and .name == $m.name) | .used] | max // "unknown")] | @tsv'

  echo 'Pending, failed, unready and crash-looping pods'
  printf 'NAMESPACE\tPOD\tPHASE\tREADY\tREASONS\n'
  kubectl --kubeconfig "$KUBECONFIG" --context {{quote(context)}} get pods -A -o json | jq -r '
    .items[] | .status as $s |
    ([$s.conditions[]? | select(.type == "Ready") | .status][0] // "Unknown") as $ready |
    ([$s.initContainerStatuses[]?, $s.containerStatuses[]?] | map(.state.waiting.reason // .state.terminated.reason // empty) | unique) as $reasons |
    select($s.phase == "Pending" or $s.phase == "Failed" or
      ($s.phase == "Running" and $ready != "True") or ($reasons | index("CrashLoopBackOff"))) |
    [.metadata.namespace, .metadata.name, $s.phase, $ready,
      (([$s.reason] + $reasons) | map(select(. != null)) | unique | join(","))] | @tsv'
