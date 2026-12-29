# InferFit Studio for DeepSeek Harness

[简体中文](README.md) · **English** · [v0.2.0 Beta](https://github.com/yxbll/dsh-inferfit/releases/tag/v0.2.0-beta) · [Permissions](SECURITY.md)

Open **InferFit Studio** in the DSH sidebar to connect timing data with CPU, GPU, memory, power and PCIe readings. Use the local host or SSH Linux machines you administer.

![Studio with a synthetic sensor trace](assets/monitor-en.png)

## Install or upgrade

Target the profile you actually run. For the Web profile, run this command and restart DSH.

```sh
dsh plugin --profile web add "https://github.com/yxbll/dsh-inferfit/releases/download/v0.2.0-beta/dsh-inferfit-0.2.0-beta.tgz"
```

Alternatively, download the [release archive](https://github.com/yxbll/dsh-inferfit/releases/tag/v0.2.0-beta) and install the local TGZ.

```sh
dsh plugin --profile web add ./dsh-inferfit-0.2.0-beta.tgz
```

Tested with DSH Web 0.4.0-rc.2 on Windows and remote Linux workloads. The package includes a prebuilt client and Python sources. No install scripts, API keys, Qt deployment or separate InferFit installation are needed.

## First use

- **Monitor → View demo** shows 120 synthetic samples without reading hardware or opening an SSH connection. Start monitoring to record actual readings. Energy is integrated between valid adjacent samples. A GPU reading covers the board only. Fixed system watts produce a separate estimate.
- **Benchmarks → Custom inference → Preview only** checks input sizes and counts offline. Starting a job requires confirmation. Tests expect a running streaming OpenAI-compatible chat service with token counts. Warm-up and calibration are extra requests.
- **History → Open file** accepts [example.json](example.json) and supported InferFit JSON, JSONL, CSV and ZIP files up to 32 MiB. Select a baseline. Unmatched workloads suppress relative comparisons. Use the redacted CSV to omit labels and model IDs.
- **Compare** coordinates 2–8 targets. Matching API model IDs do not establish identical weights. Native CPU comparisons require Linux, taskset, a single GGUF and llama-bench in the selected directory. Weight and executable hashes must match.
- **Servers**, **Models** and **Providers** manage SSH profiles, inspect model directories and local services, estimate memory and connect OpenAI-compatible, Anthropic, Gemini and Ollama endpoints. Queries can incur provider charges.
- **Local API** is off by default. It binds only to loopback, requires a session token and defaults to read-only access.

## Requirements and permissions

The full workspace requires Python 3.10+. Studio tries an explicit absolute INFERFIT_PYTHON path, otherwise DSH's bundled Python and then system installations. If Python is unavailable, a separate opt-in Node monitor supports CPU, RAM and available NVIDIA counters. The standalone offline viewer is also available by opening preview.html from the extracted source.

SSH targets require Linux and Python 3.10+. Key authentication uses trusted OpenSSH host keys. Password authentication optionally uses Paramiko 4 or 5. Windows can use psutil 7 for per-core readings. NVIDIA counters require NVML or nvidia-smi. Bring your own weights, inference engines, servers and appropriate build tools.

Review the first-use permission prompts. **Access** can revoke grants and stop the monitor and optional API. Already started jobs can continue. Model credentials stay in memory by default with optional Windows DPAPI persistence. The workspace defaults to inferfit-studio under DSH_HOME. Use INFERFIT_STUDIO_DIR to separate concurrent hosts. INFERFIT_REVIEW=1 prevents benchmark execution, model probes, chat tests and API startup. Experimental Strata restarts are gated separately and disabled by default.

Inspect [operational boundaries](SECURITY.md), [source attribution](NOTICE) and [build instructions](README.md). To uninstall, run `dsh plugin --profile web remove dsh-inferfit` and restart DSH. Uninstalling keeps your workspace.

Apache-2.0 · Independent community plugin.
