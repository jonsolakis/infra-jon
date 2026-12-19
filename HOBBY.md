# Personal Kubernetes access

From a personal DigitalOcean CLI session, run `just kubeconfig` to fetch
jon-hobby directly. This replaces only the dedicated seven-day hobby file.
Never copy a combined configuration. Run `just check-context` locally before
live work. The guard verifies shape, context and provider domain. It trusts
the account that issued the file. Protect it like a password.

Install direnv if needed and enable its shell hook in your personal shell.
Review each repository's .envrc and run `direnv allow` separately. Check that
KUBECONFIG points to the dedicated file before using raw commands. Leaving
the directory restores the previous environment. Shell overrides alone
cannot prevent deliberate access to other files.

Start a fresh local macOS session with `scripts/codex-hobby` from either
trusted project root (use the full path to the launcher if needed). It
starts Codex with a clean environment, no Kubernetes configuration and
a macOS sandbox denying direct file access under ~/.aws and ~/.kube.
Run approved live commands separately from your personal terminal.
Existing sessions are unaffected. The launcher relies on sandbox-exec,
which may be unavailable or conflict with nested sandboxes. Stop if it
fails. This does not block other credential stores, external services,
agent sockets or access via Docker. For a stronger boundary use a dedicated
OS account without work credentials or shared privileged services.

Run `scripts/test-hobby` for offline checks using disposable fixtures.
