# InferFit for DeepSeek Harness

在「插件 → InferFit」打开已有的推理对比报告。无需 API 密钥、模型或推理服务。安装后，插件在浏览器内计算统计值，不调用模型、不上传文件、不执行跑分。

![模拟 API 数据，可切换基线](assets/demo.png)

## 安装和试用

面向 DeepSeek Harness Web，验证版本为 0.4.0-rc.2。使用默认 web 配置时运行以下命令。

```sh
dsh plugin --profile web add "github:yxbll/dsh-inferfit#v0.1.0"
```

重启对应的 DSH 实例，在「插件」页选择 **InferFit**。使用其他配置时，把命令中的 web 替换为实际配置名。也可以下载源码并解压，双击 `preview.html` 离线试用，无需安装依赖。

1. 默认显示模拟 API 数据。切换基线，查看吞吐、首段等待和总耗时相对基线的变化。
2. 选择「打开报告」，导入 [example.json](example.json) 体验模拟 GGUF 对比。也可以选择自己的 InferFit `comparison.json`，格式为 `inferfit-compare-v1`，最多 2 MiB，2–8 个目标，每个目标 1–20 轮。
3. 比较中位数、最小值至最大值和样本变异系数 CV。绿色表示改善。缺失值显示为横线。若逐轮 API 工作量、结束原因或 GGUF 后端配置不同，页面隐藏相对差异。模型 ID 一致无法证明 API 权重一致。
4. 电费试算使用手动输入的电量（Wh）乘以电价（元/kWh）再除以 1000。板卡与整机应分开计算。重置示例会清除已加载的报告和试算值。

![模拟 GGUF 对比](assets/example.png)

## English

Open **Plugins → InferFit** in DeepSeek Harness Web to compare saved inference reports. The install command above pins the release. Restart the matching profile after installation. To preview without DSH, extract the source and open `preview.html` next to `client.js`.

The initial API example and the included GGUF file are synthetic. Import a local `inferfit-compare-v1` JSON report (up to 2 MiB, 2–8 targets, 1–20 runs), select a baseline and review throughput, latency, ranges and sample coefficients of variation. The viewer hides relative differences for mismatched workloads or backend settings. API IDs cannot verify weight identity. Enter measured Wh and a CNY/kWh rate for a separate cost estimate.

The plugin performs no network requests, benchmark runs or persistent writes. Reports remain in the current view. The host entry is empty. The Web client uses the host's React runtime and the `plugins.tab` slot. No install scripts or bundled third-party runtime are needed.

## Development

Run `node --test` with Node.js 22 or later. Source is shipped directly. To remove from the web profile, run `dsh plugin --profile web remove dsh-inferfit` and restart DSH.

Apache-2.0 · Independent community plugin.
