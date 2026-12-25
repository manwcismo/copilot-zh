# copilot-zh · GitHub Copilot 桌面版底层汉化工程

> ⚠️ **仅供个人学习与研究**：请只在自己的机器上使用，不要对外分发修改后的 `github.zh.exe`。本项目与 GitHub / Microsoft 无任何关联，也未获其授权或认可；使用前请自行确认符合 GitHub Copilot 的许可协议与所在地法律。

把 GitHub Copilot 桌面版（Tauri v2 应用）的界面**直接汉化进 `github.exe` 本体**，不使用注入、preload、插件或外部补丁文件。

> 逆向目标版本：**2.102.0**（不同版本偏移会变，流水线里的 `discover` 会自动重新定位）。

![效果截图](docs/SHOT_final.png)

## 为什么叫「底层汉化」

这个应用没有 `resources/app.asar`，也没有可覆盖的 `locales` 目录：前端（`index.html` + 1015 个 `.js` + 109 个字体/图片）在编译期就被 Brotli 压缩后塞进了 `github.exe` 的 `.rdata` 节，运行时由 Rust 侧按自定义协议 `tauri://` 直接喂给 WebView2。

所以只有一条路：**把资源从 exe 里解出来，译文写回去，重新压缩，再修正 PE 里的资源索引**。改完仍是一个自洽的单文件 exe。

### 内嵌资源表结构（逆向所得）

`.rdata` 中一段连续数组，每项 32 字节：

```c
struct Asset {          // 2.102.0 中从偏移 0xCC197E0 开始，共 1254 项
    uint64_t key_ptr;   // ImageBase(0x140000000) + RVA，指向 "/assets/xxx-HASH.js"
    uint64_t key_len;
    uint64_t data_ptr;  // 指向该资源的 Brotli 压缩流
    uint64_t data_len;
};
```

换版本后，用 `python pipeline.py discover` 靠「键字符串 → 指针表 → 32 字节步长」重新扫描定位，而不是写死偏移。

## 流水线

```
github.exe ──discover──► assets/（1254 个资源，解压后约 60 MB）
                          │
                          ├─ xtract_strings.py   自写 JS 词法分析器（区分注释 / 正则 / 模板字符串）
                          │     → 328,264 个字符串字面量，去重后约 9.3 万条
                          ├─ classify / filter2  接口文案筛选 + 上下文过滤
                          │     → 12,904 条界面英文
                          ├─ tr/GLOSSARY.md      统一术语（agent→智能体、session→会话…）
                          │     + 分片翻译 → tr/zh_*.jsonl
                          ├─ merge.py            → trans.json
                          │
          build.py ──► 原位替换字面量（保留原有引号/转义/首尾空格）→ Brotli q11 重压
                       → 追加 .zh-CN 节区 → 修补资源表 data_ptr / data_len
                       → 清空数字签名目录与 CheckSum → github.zh.exe
```

### 几个关键的安全性设计

- **只动字符串字面量**：替换前逐条校验原文能否无损往返（328,264 条中只有 6 条因正则/模板误判被跳过），代码结构、缩进、指令都不变。
- **比较上下文一律不译**：某个值只要在任何一处出现在 `===` / `!==` / `case` 附近，整条跳过，避免「界面中文、逻辑英文」导致的判等失败。
- **局部替换名单**：`New / All / Installed / Open / Add / Delete / Done / Ship` 这类既当按钮又可能参与判等的词，只在非比较位置替换（`trans_partial.json`）。
- **不译清单**：第三方库文案（mermaid、elk、univer、katex、gemoji 等）、语法高亮语法包、代码标识符、CSS 工具类、品牌名、按键名。
- **模板串片段补译**：`Search ${x}`、`Remove ${name}` 这类带插值的模板串，第一轮抽取器不处理，第二轮用 `tmpl_segs.json` + `trans_segs.json` 按偏移倒序做不重叠的片段替换。

### 成果

| 轮次 | 译条数 | 资源文件 | 替换处数 |
| --- | --- | --- | --- |
| 第一轮（字面量） | 12,904 | 298 | 18,282 |
| 第二轮（补模板片段 + 增量） | 含 48 条片段 | 300 | 18,638 |

前端界面已全部中文化；会话、拉取请求、技能、自动化、插件市场等功能逻辑未改动，原有数据不受影响。

## 目录说明

| 路径 | 说明 |
| --- | --- |
| `pipeline.py` | 总入口：`discover` 导出资源 / `build` 生成汉化 exe / `install` 备份并安装 |
| `build.py` | PE 节区追加 + 资源表修补 + 字面量替换 + Brotli 重压 |
| `xtract_strings.py` `classify.py` `filter2.py` `delta.py` `extract*.py` | 字符串抽取、筛选与增量 |
| `segs_extract.py` `tmpl_scan.py` | 模板字符串片段抽取 |
| `merge.py` `qa.py` `validate_lits.py` `verify_seg_text.py` | 译表合并与质量校验 |
| `recon1-3.py` `scan_native.py` `ctx_native.py` | 逆向探查用脚本（定位资源表、原生字符串） |
| `probe_mcp.py` `probe_tools.py` | 环境自检小工具 |
| `trans.json` | 主译表（英文原文 → 中文） |
| `trans_partial.json` `trans_delta.json` `trans_segs.json` | 局部译表 / 补充译表 / 模板片段译表 |
| `final_strings.json` `manifest.json` `skipped_files.json` `tmpl_segs.json` | 筛选结果、资源清单、跳过清单、模板片段位置表 |
| `tr/` | 术语表 `GLOSSARY.md`、分片源文本 `src_*.jsonl`、各片译文 `zh_*.jsonl` |
| `docs/` | 效果截图与验证截图 |
| `restore.ps1` | 一键回滚到原版 exe |

**不进仓库的东西**（体积大且可重新生成）：`github.zh.exe`、`backup/github.exe.orig`、解包出的 `assets/`、`strings_all.json`。

## 依赖

```powershell
python -m pip install brotli pefile
```

## 使用

```powershell
# 关闭 Copilot 后再执行
python pipeline.py discover   # 从当前安装的 github.exe 定位资源表并导出资源（同时生成 manifest.json）
python xtract_strings.py      # 重新抽取字面量 → strings_all.json
python pipeline.py build      # 用现有译表生成 github.zh.exe
python pipeline.py install    # 备份原 exe 到 backup/ 并安装汉化版
```

回滚：

```powershell
powershell -ExecutionPolicy Bypass -File .\restore.ps1
```

### 应用升级后怎么重做

自动更新会整包替换 `github.exe`，汉化随之消失（单文件内嵌方案的必然结果）。重做只需按上面的顺序再跑一遍；`trans.json` 可以直接复用，新版本新增的字符串会先保持英文，再走 `make_slices.py` 切分 → 翻译 → `merge.py` 合并 → `build`。

## 已知情况

- **exe 没有数字签名**：修改后签名字节被清除（否则 Windows 会判定文件损坏）。本地使用不受影响，对外分发会触发 SmartScreen 提示。请只用于自己的机器。
- **只覆盖前端资源**：Rust 侧产生的少量错误提示（如 `failed to spawn MCP server process`）、第三方库内部文案、代码标识符、服务端下发的市场内容仍是英文。
- **原生层（Rust）汉化是另一项工程**：`.rdata` 中约 1.6 万条原生字符串连排存放、没有 NUL 分隔，长度来自代码里的 `(ptr, len)`，替换必须等长并改写 `.text` 里的指针长度对，风险高，本仓库未做。
- 本仓库只包含脚本、译表与截图，**不包含 GitHub Copilot 的任何二进制或解包资源**。使用前请自行从官方渠道安装对应版本的应用。

## 许可

- 本仓库的脚本与译表以 [MIT](LICENSE) 许可发布，可自由参考、复用。
- 译表由 GitHub Copilot 界面文案派生，原文权利仍归 GitHub / Microsoft 所有；GitHub Copilot 本身的全部权利也归 GitHub / Microsoft 所有。本项目与 GitHub 无关，也未获其认可。
- **鸣谢**：[brotli](https://github.com/google/brotli)（资源解压/重压）、[pefile](https://github.com/erocarrera/pefile)（PE 资源表解析），以及所有让这套流水线跑起来的开源工具作者。
