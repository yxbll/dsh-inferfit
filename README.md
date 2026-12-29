# InferFit Studio for DeepSeek Harness

**简体中文** · [English](README.en.md) · [v0.2.0 Beta 安装包](https://github.com/yxbll/dsh-inferfit/releases/tag/v0.2.0-beta) · [权限与数据](SECURITY.md)

在 DSH 左侧打开 **InferFit Studio**，观察推理时的 CPU、GPU、内存和显存曲线，区分首段等待与生成速度。支持本机和已获授权的 SSH Linux 服务器，无需安装 Qt 桌面版。

![工作台内置的合成监控示例](assets/monitor.png)

上图使用 120 个模拟采样点，不代表任何硬件的实测成绩。打开示例不连接服务器，不占用模型，也不会计入电费。

## 安装或从旧版更新

已在 DeepSeek Harness 0.4.0-rc.2 的 Web 界面验证。使用 Web 配置时运行以下命令。

```sh
dsh plugin --profile web add "https://github.com/yxbll/dsh-inferfit/releases/download/v0.2.0-beta/dsh-inferfit-0.2.0-beta.tgz"
```

也可从 [Release](https://github.com/yxbll/dsh-inferfit/releases/tag/v0.2.0-beta) 下载 TGZ，用本地文件安装。

```sh
dsh plugin --profile web add ./dsh-inferfit-0.2.0-beta.tgz
```

安装到你实际使用的配置。重启相应的 DSH 实例，在**侧栏 → InferFit Studio** 打开。旧版的离线报告入口移到了**历史记录**，仍支持导入原有的 comparison.json。没有安装脚本，不要求配置模型 API Key。

## 五分钟试用

1. **实时监控 → 查看示例**。试用合成数据。返回后点击“开始监控”，核对采样授权。勾选“记录到历史”后开始，可保存 JSONL。没有读数的传感器显示横线。
2. **性能测试 → 自定义推理 → 仅预检**。填写 2K、4K、8K，每档 3 轮。预检只校验参数。开始测试还会要求确认本次目标和负载，预热和校准可能产生额外请求。
3. **历史记录 → 打开本地文件**。选择 [example.json](example.json) 查看三台虚构设备的 GGUF 结果。切换基线查看相对差异。**脱敏指标 CSV** 使用字母代号，省略模型名、主机名、文件路径和时间戳。分享原始报告前请另行检查内容。

![使用模拟设备进行历史对比](assets/compare.png)

## 功能与边界

| 页面 | 用法 |
| --- | --- |
| 实时监控 | 1、2 或 5 秒采样，图表展示最近 120 个点，实时 CSV 保留 300 点。板卡功耗和整机固定功率估算分开记账，断线不补算，调价只影响后续区间。 |
| 性能测试 | 快速、完整及自定义流式推理。服务需支持 OpenAI 兼容流式接口及 token 计数。另有本机设备清单与内存复制、Linux 内存带宽和 CPU 推理。 |
| 多机对比 | 2–8 个目标。API 模式匹配模型 ID 和逐轮负载，不能据此确认权重相同。GGUF 模式限 Linux，比对单个模型和 llama-bench 的 SHA-256，禁用 GPU 卸载。 |
| 服务器 | 使用已信任的 SSH 公钥或密码登录。导入只保存副本。先检查地址及目标身份，再决定是否连接。 |
| 模型库 | 仅读取 DSH 所在机器的服务列表和指定模型目录。手动估算内存，或从受支持的单文件 GGUF 估算 FP16 KV。 |
| 提供商 | OpenAI 兼容、Anthropic、Gemini、Ollama。模型列表和测试问题使用所选端点，外部调用可能计费。 |
| 本地 API | 默认关闭。手动开启后仅监听 127.0.0.1，要求会话令牌。默认只读，对话转发需要额外授权。 |
| 历史记录 | 支持单个 32 MiB 以内的 InferFit JSON、JSONL、CSV、ZIP。可回放记录、查看结果和下载报告。 |

![容量规划的示例输入与估算](assets/capacity.png)

## 运行环境

- 完整工作台需要 Python 3.10+。优先使用明确配置的 INFERFIT_PYTHON 绝对路径，否则尝试 DSH 随附的 Python 和系统 Python。无需单独安装 InferFit 或 Qt。
- 找不到 Python 时可使用基础监控，允许后用 Node 读取 CPU、内存与可用的 NVIDIA 计数器。关闭该页面即停止。此模式不运行测试、不连接 SSH、不保存历史。
- SSH 目标需要 Linux 和 Python 3.10+。公钥模式需要系统 OpenSSH 并已验证目标主机密钥。密码模式可在所选解释器中安装 Paramiko 4 或 5。Windows 可选 psutil 7 获得逻辑核心读数。
- NVIDIA 指标依赖 NVML 或 nvidia-smi。模型、运行服务、编译器和推理引擎均需自行准备。GGUF 对比使用目标工作目录下指定子目录中的 llama-bench 和模型。Linux 内存带宽测试需要 GCC、OpenMP 和受支持的 CPU。
- Chromium 系浏览器使用当前稳定版本。已验证 Windows 上的 DSH Web 及 SSH Linux 工作负载。其他平台的计数器与桌面端嵌入效果可能不同。

## 权限与隐私

DSH 以当前系统用户权限运行插件。首次使用采样、SSH、扫描、推理、模型提供商或回环 API 时，工作台提示授权。顶部“权限”可查看或撤销当前进程的授权。撤销会停止监控和本地 API，已确认的任务可能继续执行。**不要在运行任务时关闭宿主。**

引擎仅在工作台打开后按需启动。工作目录默认为 DSH_HOME 下的 inferfit-studio，可用 INFERFIT_STUDIO_DIR 指定独立位置。不同实例不要同时写同一个目录。原始文件可能含地址、模型名和设备信息。密钥和密码默认仅留在当前进程，Windows 可选择 DPAPI 加密保存。监控断联约 150 秒后暂停采样及回环 API。

若需限制实际负载，可在启动 DSH 前设置 INFERFIT_REVIEW=1，阻止实际跑分、模型核对、对话测试及 API 启动。实验性 Strata 服务重启功能默认关闭，须显式设置 INFERFIT_ALLOW_STRATA=1、导入已授权档案、允许会话权限并确认主机名。仅限维护窗口。[完整运行边界](SECURITY.md)

## 开发与卸载

```sh
npm ci --ignore-scripts
npm run build
npm run verify
python -I -B -X utf8 -m unittest discover -s test -p "test_*.py"
```

发布包带预构建的 Web 客户端和可审查的 Python 源码。详见 [NOTICE](NOTICE)。从源码下载后也可以双击 preview.html，单独使用离线报告查看器。

```sh
dsh plugin --profile web remove dsh-inferfit
```

移除插件后重启 DSH。用户数据目录会保留。

Apache-2.0 · 独立社区插件，与 DeepSeek 官方无隶属关系。
