# ADR-008: 所有落地文件统一 UTF-8 (无 BOM) + CRLF

- **状态**: Accepted (硬约束)
- **日期**: 2026-04-30
- **决策者**: 用户

## 上下文

V1 时代多次撞过编码问题：
- O3DE 在 Windows 中文系统下读取带 BOM 的 JSON manifest 会出错
- MSVC 默认按 GBK 解码 UTF-8 源文件触发 C4819 警告
- 不同工具产物有的 LF / 有的 CRLF，git diff 每次都显示一堆 newline 改动
- 跨工具混合换行符的文件 anchor patch 经常匹配失败

## 决策

**maf/ 下所有由工具产生 / 修改的文件，统一 UTF-8 无 BOM + CRLF 换行**：

包括但不限于：
- Python 源码 `.py`、C++ 源码 `.h` / `.cpp`、Lua `.lua`
- 配置 `.json` / `.yaml` / `.yml` / `.cmake`
- 文档 `.md` / `.markdown` / `.txt`
- ADR / runbook / verify report 等所有结构化文档
- 工具改写的现有 Gem 源码（apply_anchored_patch 写回时强制规范化）

**实现强制点**：

1. `code/xxproject_maf/tools/files.py::write_file` 是**唯一允许的写盘 API**
   - 入参做 newline 归一化：`\r\n` / `\r` / `\n` → 全部 `\n` → 统一加 `\r\n`
   - 用 `Path.write_bytes(content.encode("utf-8"))`（绕过 platform newline 转换）
   - 不写 `﻿` BOM
2. JSON 走 `write_json`：`json.dumps(..., ensure_ascii=False, indent=2) + "\n"`
   再走 `write_file`
3. `apply_anchored_patch` 写回也走 `write_file`
4. CLI 工具 / verifier / report dump 全部经 `write_file`

**例外**：
- 二进制资源（`.png` / `.fbx` / `.dds` ...）按字节原样处理
- O3DE 自身的 manifest（`project.json` / `gem.json`）保留现状，不主动改

## 备选方案

- **方案 A** (被否): 各 OS 走 native newline。否决：Linux/macOS 在 LF、Windows
  在 CRLF，git 每次切平台都炸。本工作流锁定 Windows + O3DE，没必要纠结。
- **方案 B** (被否): UTF-8 with BOM。否决：撞过 MSVC + JSON loader bug。
- **方案 C** (采纳): UTF-8 无 BOM + CRLF。

## 后果

### 正向

- git diff 干净
- 不会再撞 MSVC C4819 / JSON BOM 问题
- 测试 / lint 可以严格断言编码

### 负向

- Linux / macOS 下手动看文件可能"多一个 ^M"
- 需要纪律执行：所有 agent / 工具不得直接用 `Path.write_text` 或 `open(..., 'w')`

### 不可逆程度

- 中等（撤销得改回所有写盘点）

## 验证

- α 阶段交付前跑一次 `verify_encoding.py`，递归扫 maf/，断言：
  - 文件不以 `0xEF 0xBB 0xBF` 开头
  - 不包含裸 `\n`（必须前面是 `\r`）
  - 不包含裸 `\r`（必须后面是 `\n`）
- 单测：`test_write_file_produces_utf8_crlf_no_bom`

## 相关 ADR

- ADR-001 (push 禁令同等约束级别)
