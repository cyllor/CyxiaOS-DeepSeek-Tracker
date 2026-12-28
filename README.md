# DeepSeek Harness 在 CyxiaOS 上的桌面适配

[待办事项](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/issues?q=is%3Aissue+is%3Aopen) · [ARM64 里程碑](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/milestone/1) · [评估新版本](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/issues/new?template=upgrade.md) · [记录回归](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/issues/new?template=regression.md)

本仓库用 Issues 跟踪版本选择、适配差异和回归结果。补丁与构建工具由 [CyxiaOS](https://github.com/cyllor/CyxiaOS/tree/work/v0.4.0-20261225/ports/deepseek-harness) 维护。这里只保留基线、核对工具和测试记录。

## 当前基线

| 项目 | 记录 |
| --- | --- |
| 上游 | [DeepSeek Harness 0.4.0-rc.1](https://github.com/deepseek-ai/deepseek-harness/tree/a27af8b2726eccfcbdbffc1c79b5100248bb81bc) |
| 适配版本 | [CyxiaOS `137859ba`](https://github.com/cyllor/CyxiaOS/blob/137859ba2e4efe22e36841b01b523bb5bc47b2f1/ports/deepseek-harness/upstream.lock.json) · Linux ARM64 · Electron 44.11.5 |
| 构建 | [补丁](https://github.com/cyllor/CyxiaOS/blob/137859ba2e4efe22e36841b01b523bb5bc47b2f1/ports/deepseek-harness/linux-arm64.patch) 涉及 17 个构建、配置和测试文件。原始 Linux 构建清单共 9,328 项。 |
| 桌面 | 启用 `--desktop-host` 时，[构建器](https://github.com/cyllor/CyxiaOS/blob/137859ba2e4efe22e36841b01b523bb5bc47b2f1/tools/fusion_deepseek.py#L195-L201) 生成兼容副本。修改两个成员，新增一个模块，728 个原有成员仅改变封装方式。 |
| 功能范围 | 已有 Fusion 记录覆盖工作台、输入、删除和双窗口切换。真实账号、模型推理及工作区持久化尚未验证。 |

[机器可读基线](baseline.json) · [核验记录与复测步骤](verification.md) · [CyxiaOS 的应用验收阶段](https://github.com/cyllor/CyxiaOS/blob/137859ba2e4efe22e36841b01b523bb5bc47b2f1/ports/deepseek-harness/README.md#integration-and-acceptance-sequence)

## 跟踪事项

| 事项 | 验收重点 |
| --- | --- |
| [#1 核对固定版本](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/issues/1) | 上游、构建补丁、归档清单和应用包差异 |
| [#6 完整解包](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/issues/6) | 复现大小写敏感路径和文件权限，避免把部分解包当作完整安装 |
| [#3 模拟回复](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/issues/3) | 离线流式响应、取消和失败恢复 |
| [#4 生命周期](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/issues/4) | 双窗口切换、进程退出、同次开机重开 |
| [#5 工作区](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/issues/5) | 区分临时目录、文件持久化和应用状态恢复 |
| [#2 下一版评估](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/issues/2) | 比较原生支持，决定补丁取舍，验证升级和回退 |

## 开始复查

在本仓库根目录运行以下命令，`CYXIAOS` 指向可信的 CyxiaOS 检出目录。只需 Python 3 标准库。默认比对 10 个适配输入，不联网或修改源码。可选参数用于核对真实制品。

```sh
python3 -B verify.py "$CYXIAOS"
python3 -B -m unittest -v
```

遇到 `REVIEW REQUIRED` 时，先记录差异。选定新版本后用升级 Issue 跟踪每项修改，把实现交回 CyxiaOS，再更新本仓库的基线与证据。旧版本通过 Git 历史和里程碑追溯。每次升级主动复查，不自动跟随上游分支。

只附脱敏的结果和必要摘要。不要提交源码副本、安装包、虚拟机、账号凭据或工作区数据。
