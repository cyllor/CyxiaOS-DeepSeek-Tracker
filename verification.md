# 0.4.0-rc.1 核验记录

复查日期为 2026-12-28，主机为 Apple Silicon。复现使用 [CyxiaOS 固定提交](https://github.com/cyllor/CyxiaOS/tree/137859ba2e4efe22e36841b01b523bb5bc47b2f1) 和 [本次摘要](baseline.json)。本轮复查使用现有 Linux ARM64 构建，未重新编译 Electron、启动来宾或发起模型请求。

## 源码与制品

| 层次 | 观察结果 |
| --- | --- |
| 上游 | `source-check` 核对提交、Git 树和 12 个选定文件。 |
| 构建补丁 | 已核对补丁摘要和应用后的完整 Git 树。17 个文件包括 2 个包清单、10 个构建脚本及类型声明、5 个测试或夹具。ARM64 目标检查通过，包含 4 个固定的 wheel 记录。 |
| Linux 构建 | 原始归档 SHA-256 与记录相同。直接读取归档并逐项核对 9,328 个清单项，普通文件核对内容、长度、权限，符号链接核对目标。共 1,235,092,766 字节、132 个 AArch64 ELF。 |
| 宿主解包 | 大小写不敏感的 APFS 目录只有 9,303 项，完整清单检查按预期拒绝。忽略大小写后，现存文件的内容或链接目标都能匹配原清单中的一个条目，7,208 项的权限与原记录不同。详见 [#6](https://github.com/cyllor/CyxiaOS-DeepSeek-Tracker/issues/6)。 |
| 桌面副本 | 用当前打包工具在临时目录重新生成 255,334,029 字节的 ASAR，输出与预期 SHA-256 相符。原始包保留。 |

## 应用运行代码的变化

- [主进程修改](https://github.com/cyllor/CyxiaOS/blob/137859ba2e4efe22e36841b01b523bb5bc47b2f1/tools/fusion_dsh_asar.py#L71-L89) 在 `lib/main.js` 增加 `--cyxia-configure-later` 分支，复用“稍后配置”操作，并将两处本地 HTTP 请求接入传输模块。该启动选项由 QA 配置传入。
- 新增 [`lib/cyxia-host-transport.mjs`](https://github.com/cyllor/CyxiaOS/blob/137859ba2e4efe22e36841b01b523bb5bc47b2f1/tools/cyxia-host-transport.mjs)。当本地 HTTP 环境缺少 WebAssembly 时，使用随包提供的 `node-fetch`，同一目标最多复用三条连接。
- [工作区配置](https://github.com/cyllor/CyxiaOS/blob/137859ba2e4efe22e36841b01b523bb5bc47b2f1/tools/fusion_dsh_asar.py#L92-L103) 修改 `dsh/node_modules/@deepseek-ai/dsh-web-app/cordis.patch.yml`，文档目录指向会话内的 `/run/user/1000/.dsh/Documents`。
- 另有 728 个外置成员装入 ASAR，内容摘要保持一致。没有删除成员。未启用 `--desktop-host` 时不执行这一步。

## 复测

在跟踪仓库运行。设置 `BUILD` 为本次 Linux 导出的制品目录，`APP` 为 `linux-arm64-unpacked`，`DSH` 为原始上游源码检出目录。制品摘要只绑定本次构建。

```sh
python3 -B verify.py "$CYXIAOS" \
  --archive "$BUILD/linux-arm64.tar.gz" \
  --inventory "$BUILD/inventory.json" --app "$APP"
```

`--archive` 比对整个原始归档摘要，`--inventory` 重算传入清单的摘要并核对统计，`--app` 使用 CyxiaOS 中的 Python 打包工具重新生成桌面副本并确认变化范围。三项相互独立。给出 Linux 原始清单只验证这份清单。要验证解包结果，需另行生成本机清单。

```sh
TRACKER="$PWD"
cd "$CYXIAOS"
python3 -B tools/deepseek_harness_port.py source-check "$DSH"
(
  set -eu
  scratch="$(mktemp -d)"
  trap 'rm -f "$scratch/inventory.json" && rmdir "$scratch"' EXIT
  python3 -B tools/deepseek_harness_port.py payload-check --target aarch64 "$APP" \
    > "$scratch/inventory.json"
  python3 -B "$TRACKER/verify.py" "$CYXIAOS" --inventory "$scratch/inventory.json"
)
```

使用绝对路径。若需从干净检出准备 ARM64 补丁，按[构建说明](https://github.com/cyllor/CyxiaOS/blob/137859ba2e4efe22e36841b01b523bb5bc47b2f1/ports/deepseek-harness/README.md#local-linux-arm64-build) 在隔离副本中执行。回到 CyxiaOS 根目录运行下列测试。此次 21 项预检、8 项 ASAR 与资源检查、50 项工作流模拟均通过。

```sh
python3 -B -m unittest discover -s tests/host -p test_deepseek_harness_port.py
python3 -B -m unittest tools.test_fusion_dsh_asar tools.test_fusion_dsh_assets
PYTHONPATH=tools python3 -B -m unittest tools.test_fusion_electron_workflow
```

## 来宾证据范围

2026-12-28 既有离线测试记录了工作台就绪、输入、删除、保持响应和双应用交替编辑。它们只说明当次测试的本地交互。换版后按 [Fusion 工作流](https://github.com/cyllor/CyxiaOS/blob/137859ba2e4efe22e36841b01b523bb5bc47b2f1/docs/implementation/fusion-install.md#自动复测-deepseek-和-vs-code) 分别运行 `--app deepseek` 与 `--paired`，使用新的输出目录并记录 `workflow.json`。单独跟踪模拟回复、重开和持久化。登录、推理及完整隔离验收仍未完成。
