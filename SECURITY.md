# Operational boundaries

Install only in a DSH profile you control. Like other host plugins, Studio runs with the OS permissions of its host. Its feature prompts do not sandbox other plugins. This release registers a Web panel and an owner-only DSH Connection route. It does not provide Agent tools.

## What starts when

- Installation has no lifecycle scripts. Opening the panel may run Python in isolated mode, create a workspace and read its configuration, saved metrics, local report list and recent recorded samples. The optional no-Python monitor reads OS counters only on request.
- SSH, benchmark execution, device monitoring, model inventory, provider requests and starting the optional API need user actions. In the full workspace, session grants are held by the worker and disappear when the worker exits. Revocation stops monitoring and the optional API. Already accepted jobs may continue. Do not shut down an active job by killing the host.
- The host launches a fixed Python entry over pipes without shell interpolation. It forwards selected OS and runtime environment settings. Studio uses local tools such as OpenSSH and NVIDIA utilities. The remote SSH account can execute the selected InferFit tasks. Only use machines and binaries you trust.
- SSH key authentication relies on OpenSSH's trusted host keys. An unknown password-authenticated host requires fingerprint verification. Do not share private key files, credentials, profiles, screenshots of connection details or raw results. Model keys and SSH passwords are session-only unless Windows user-bound DPAPI storage is explicitly selected.
- The optional loopback API requires its own token. Forwarding is off by default. With forwarding enabled, anyone holding the token can spend provider credits from that computer. Stop the service to invalidate the token.
- The optional Strata controls can restart a configured user service. They are off by default and require a host-side opt-in, an explicitly authorized imported profile, a session grant and per-run hostname confirmation. Use a maintenance window. Ordinary monitoring and comparison do not change an existing model service.
- Raw exports can contain device names, model IDs, aliases or file locations. The comparison panel offers a separate redacted CSV using letter identifiers. Review the values before publication.

For a private report use the repository owner's GitHub security reporting option if available. Do not post passwords, login URLs, raw workspace files or access tokens in issues.
