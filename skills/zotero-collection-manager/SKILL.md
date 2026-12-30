---
name: zotero-collection-manager
description: "按 Zotero Collection 增量调度 Fetcher、Fulltext Archiver、Analytical Writer 和一致性校验，使用可重试状态而不是以“存在笔记”或临时跳过判断完成；默认单篇/小批量运行，支持断点续传。"
---

# Zotero Collection Manager

## 自动分类与索引（入库必做）

新建、重读或断点续传时，按[精读分类与增量索引](../research-vault-ingest-orchestrator/references/classification.md)执行。采用分层分类的库在主稿与全文配对通过后、知识更新和 Zotero 原生同步前，由助手依据论文内容自动选一个主题小类和至少一种研究方法，逐篇串行运行 classify_note.py 并以 --check 复验。同步三份静态索引及欢迎页计数，不重复追加。已有完整条目只需核验，缺项仅补缺项。分类和索引通过是本库 COMPLETE 与 ALREADY_COMPLETE 的必要条件，优先于下文通用索引和跳过规则。只读状态检查不触发写入。

## 目录职责

批次以每篇唯一的 `02vault` 精读主稿及其原文关联判定状态，不以资源页或复现摘要代替精读。正常批次不在 `04resources` 创建报告、日期副本或第二份精读；过程材料沿用下述工作区规则。

选择输出位置前遵循共享的[目录职责与迁移规则](../research-vault-ingest-orchestrator/references/system-architecture.md)：`04resources` 仅保留按需的辅助文档，不存 PDF、快照、脚本、原始日志或维护审计。

## 工作区与能力发现

使用用户指定的 Vault 根目录；没有指定时，只使用当前 agent 已打开且确认包含该 Vault 的工作区。将解析出的根目录作为本轮 `vault_root`，所有目录均相对它定位。优先沿用已有笔记、全文、索引和日志的位置；不得假设固定盘符、用户目录、历史批处理目录或私有脚本。运行前检查当前 agent 可用的 Zotero、文件读写、全文转换和校验能力；缺少能力时把对应条目标为可重试的部分状态，不伪造完成。

详细批次日志、下载暂存和处理脚本保存在用户指定的位置；否则沿用 Vault 外已有工作目录，没有时选择 Vault 外的工作目录并报告实际路径。保留既有 `.reproduction/` 工作区和规范定义的 `.meta/` 状态记录，不另建 Vault 内隐藏流程目录，不把完整日志或批次报告写入 `04resources/`。简短的人类可读入库事件仍按既有规范追加至 `01knowledge/log.md`。不得要求额外安装或补充本仓库未提供的本地代码。

## 调度链

```text
Fetcher
  ↓
Fulltext Archiver
  ↓
Analytical Writer
  ↓
Link Validation
  ↓
Classification and Index Check (classified Vault)
  ↓
Zotero Native Note Sync
  ↓
Dataview Refresh（仅需要时）
  ↓
Process Log
```

各环节保持职责边界，不在 Manager 中重写全文或中文笔记。

## 增量与安全规则

- 以 Zotero `zotero_key` 而不是标题作为主键。
- 先读取现有日志；成功条目只在所有核心条件满足时跳过。
- 默认只处理用户指定的 Collection、单篇或小批量；不得自动批量重跑全库、迁移所有旧笔记或移动 Zotero PDF。
- 已有 analytical note 但没有全文时，只补 Fulltext 与链接，不重新生成整篇笔记。
- 当批次请求包含 Knowledge 整理或“全部论文”时，批次调度必须先读取当前 Vault 可访问的知识库模板；没有项目模板时使用仓库随附参考模板，并建立逐篇 coverage ledger。不能以“已有笔记”或“已生成综合页”代替 Knowledge 覆盖。
- Knowledge 写作必须同时解析 Analytical Note 的结构化字段和按 `fulltext_path` 或 `zotero_key` 定位的对应原文。Fulltext 可用时，精确结论、公式、阈值、机制和引语必须回到原文核验；Fulltext 缺失时只能保留 `note_supported` / `FULLTEXT_DEFERRED`，不得补写页码或反向生成引语。
- 批次完成条件包括：每篇论文至少进入一个真实 `source_notes`，页面使用当前模板的完整可见章节，覆盖账本无未解释遗漏，且所有当前环境可执行的校验均通过；不可用的自动校验要明确标记为未执行，不得计为通过。
- 任何历史转换输出只在用户指定或当前项目中明确发现且身份可核实时才可复用；发现标题对应多个 Item Key 时暂停该条目并报告冲突。
- `⚠️ 跳过` 不是永久完成。只有用户明确确认永久忽略才可终止；临时错误必须可重试。

## 每篇论文的状态模型

至少记录：

```json
{
  "item_key": "Q22PFLNV",
  "pdf_found": true,
  "pdf_access": "local | remote | unavailable",
  "fulltext": true,
  "images_valid": true,
  "note": true,
  "linked": true,
  "zotero_native_note_synced": true,
  "page_mapping": "unknown",
  "indexes_refreshed": false
}
```

核心状态：

- `COMPLETE`：`pdf_found && fulltext && images_valid && note && linked && zotero_native_note_synced` 全部为真。原生笔记须读回核验，旧回执不能代替当前状态。PDF 可通过当前 agent 确认有效的远端附件引用访问，不要求本地文件路径。
- `ZOTERO_NOTE_SYNC_DEFERRED` / `ZOTERO_NOTE_SYNC_CONFLICT`：其他阅读成果保留，仅重试同步或先解决原生笔记冲突。
- `PARTIAL_FULLTEXT_MISSING`：Note 存在但 Fulltext 未建立。
- `PARTIAL_NOTE_MISSING`：Fulltext 存在但 Note 未建立。
- `IMAGES_INVALID`：全文存在但有图片缺失或错误引用。
- `PDF_NOT_FOUND`：找不到父条目 PDF，可重试。
- `MINERU_FAILED`：MinerU 失败，可重试。
- `KEY_CONFLICT`：主键或标题映射冲突，需要人工确认。
- `PERMANENTLY_IGNORED`：仅用户明确确认后使用。

## 日志

每篇论文完成一个阶段后立即记录 Item Key、标题、时间、状态、原因和路径；不要只记录“存在笔记”。Collection Manager 的报告应区分新增成功、部分完成、失败和待人工确认。

## 精读原生子笔记同步到 Zotero

通过 Note/Fulltext 身份和内容校验后，使用仓库 `tools/sync_analytical_note.py` 把 Obsidian 精读 Markdown 转换为对应父论文的原生子笔记。遵循 `research-vault-ingest-orchestrator/references/zotero-note-sync.md` 的去重、既有授权和读回规则。每次新建或更新精读后都检查；历史完整条目缺原生子笔记时只补同步。同步失败记录 `ZOTERO_NOTE_SYNC_DEFERRED`，保留已完成阅读但不报全流程成功。不自动批量处理无关历史论文。
