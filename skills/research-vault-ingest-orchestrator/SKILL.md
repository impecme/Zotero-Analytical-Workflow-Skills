---
name: research-vault-ingest-orchestrator
description: "Orchestrate the verified ResearchVault single-paper ingest workflow from Zotero identity through Fulltext, Analytical Note, Knowledge decision, validation, and append-only logging. Use only when the user explicitly identifies paper(s) to add or asks to assess the ingest state of specified paper(s)."
---

# ResearchVault Ingest Orchestrator

## 自动分类与索引（入库必做）

新建、重读或断点续传时，按[精读分类与增量索引](references/classification.md)执行。采用分层分类的库在主稿与全文配对通过后、知识更新和 Zotero 原生同步前，由助手依据论文内容自动选一个主题小类和至少一种研究方法，逐篇串行运行 classify_note.py 并以 --check 复验。同步三份静态索引及欢迎页计数，不重复追加。已有完整条目只需核验，缺项仅补缺项。分类和索引通过是本库 COMPLETE 与 ALREADY_COMPLETE 的必要条件，优先于下文通用索引和跳过规则。只读状态检查不触发写入。

## 目录职责

以 `02vault` 中按 `zotero_key` 唯一识别的精读主稿为核心；正常入库或重读只更新该主稿，不在 `04resources` 新建副本或批次报告。非论文资源不进入论文入库完成度统计，不为其生成论文全文或精读空壳。

选择输出位置前遵循共享的[目录职责与迁移规则](references/system-architecture.md)：`04resources` 仅保留按需的辅助文档，不存 PDF、快照、脚本、原始日志或维护审计。

## Purpose and boundary

This is the production control plane for a **specified** paper. It orchestrates existing specialist Skills; it does not reimplement Zotero extraction, MinerU conversion, Analytical Note writing, Knowledge synthesis, or retrieval.

It never performs discovery, searches Zotero for interesting papers, or downloads new papers unless the user explicitly requests that work. It never restarts an already complete pipeline merely because a new ingest request arrived.

Resolve `vault_root` from the user's explicit project/Vault location or the current agent workspace that contains it. New content uses `02vault/` for Analytical Notes, `03fulltext/` for Fulltext, and `01knowledge/` plus `01knowledge/.meta/` for Knowledge and machine metadata. Legacy directories may be read during migration but never receive new content. Use the canonical templates bundled at repository `templates/`. The portable runner and validators are in `tools/` and the Knowledge Skill's `scripts/` directory.

The stable identity is `zotero_key` (parent item); `pdf_key` identifies its PDF attachment. A title is display-only and may be used for human sanity checks, never as the primary key.

## Required specialist Skills

Read the current instructions before each delegated stage:

1. `zotero-data-fetcher` — resolve the parent item and attached PDF identity.
2. `zotero-fulltext-archiver` — obtain or validate formal Fulltext.
3. `zotero-analytical-writer` — create or minimally complete the single-paper Analytical Note.
4. `research-vault-knowledge-maintainer` — decide and perform a justified cross-paper Knowledge update.
5. `research-vault-literature-retrieval` — answer later evidence questions; it is not an ingest stage.

The collection manager remains a compatible batch/small-batch scheduler. This orchestrator applies the same identity and incremental rules to a specified paper.

## Workflow

Use the gates in [references/ingest-gates.md](references/ingest-gates.md), the stage contract in [references/pipeline.md](references/pipeline.md), and the acceptance checks in [references/validation-contract.md](references/validation-contract.md).

```text
SPECIFIED PAPER
  -> STATE INSPECTION
  -> ZOTERO IDENTITY
  -> FULLTEXT GATE
  -> ANALYTICAL NOTE GATE
  -> NOTE/FULLTEXT PAIR VALIDATION
  -> CLASSIFICATION AND INDEX CHECK (classified Vault)
  -> KNOWLEDGE INGEST DECISION
  -> KNOWLEDGE UPDATE OR NO_KNOWLEDGE_CHANGE
  -> ZOTERO NATIVE ANALYTICAL NOTE SYNC
  -> FINAL VALIDATION
  -> APPEND-ONLY LOG
```

At every gate, stop downstream writes on failure. Record a retryable or review state from [references/workflow-states.md](references/workflow-states.md); never label a partial result as success.

For any Knowledge update, the Knowledge gate is a two-layer evidence pass: parse the Analytical Note's structured fields and sections, then search the linked `03fulltext` Markdown or original PDF for the exact result, mechanism, threshold, formula, limitation, and qualifier. The Note is the structured map; the original text is the primary evidence. A missing Fulltext leaves an individual claim at `note_supported` or deferred; page-level `evidence_status` remains `fulltext_verified`, `note_only`, or `mixed`. Never invent a quotation or page number.

## Workflow modes

Use exactly one mode for each request:

- `NORMAL_INGEST` is the default for a normal request to add a specified Zotero paper. Run state inspection, Zotero identity, only the necessary Fulltext and Analytical Note stages, the Knowledge decision, any necessary Knowledge update, standard validation, and append-only logging. Do not run the acceptance suite (hard retrieval tests, cross-topic retrieval, autonomous theme testing, or an extended audit report) unless the user explicitly asks for it.
- `ACCEPTANCE_TEST` is selected only when the user explicitly requests a Skill test, new-topic autonomous creation test, retrieval test, or system acceptance. Run the requested ingest path plus hard retrieval tests, cross-topic tests, and the extended audit required by the acceptance scope.

`NORMAL_INGEST` must retain standard safety validation: identity, Note/Fulltext pairing, Knowledge links, claim sidecars, and statement-drift checks. Run the Knowledge validator when the current project provides one; otherwise complete the documented manual checks and report that automated validation was unavailable. The mode split removes repeated acceptance-test overhead; it never disables applicable checks or lowers a Knowledge page-creation gate.

## Minimal-action decision table

| Observed state | Required action |
| --- | --- |
| Zotero native Analytical Note is read-back verified, Note, Fulltext and Knowledge coverage are valid, and the Note conforms to the canonical template | `ALREADY_COMPLETE`; do not reprocess. |
| Note and Fulltext are valid, but the Note does not conform to the canonical template | Run only the Analytical Note gate in template-repair mode; preserve the same Note path and identity, then revalidate. |
| Note exists but Fulltext is missing/invalid | Run only the Fulltext gate, then reconsider Knowledge. |
| Fulltext exists but Note is missing | Run only the Analytical Note gate. |
| Note and Fulltext are valid but Knowledge has not considered the paper | Run only the Knowledge decision. |
| Note/Fulltext and Knowledge are valid but Zotero has no current native Analytical Note | Run only the Zotero native-note sync gate and read-back verification. |
| Required artifacts are absent | Run the necessary stages in order. |

`NO_KNOWLEDGE_CHANGE` is a successful Knowledge-decision outcome: it means that the new, validated paper adds no durable claim, condition, mechanism, boundary, direct evidence, challenge, or justified synthesis change.

## Production rules

- The Zotero fetcher must resolve `zotero_key` and `pdf_key`; do not use fuzzy title-based disk searches as acquisition.
- At the Fulltext gate, prefer the selected PDF's validated llm-for-zotero cache before a new conversion, following the Fulltext Archiver's `references/plugin-cache.md`. The repository helper `tools/prepare_fulltext.py` stages the cache or falls back to the original MinerU runner. `PLUGIN_CACHE_REUSED` means prepared input only, not a completed ingest. Existing formal Fulltext still takes precedence; all downstream gates remain unchanged.
- For a needed new conversion, use only a PDF-to-Markdown capability actually available and supported in the current environment, following the Fulltext Archiver's source-integrity and one-paper-at-a-time safeguards. Do not assume a runner, backend, operating system, temporary-directory convention, or processor. If no conversion capability is available, retain the accurate deferred state and explain what input/tool is needed.
- Formal Fulltext is `03fulltext/<collection>/<zotero_key>.md`, with resolved image links and `MISSING_IMAGES = 0`. Preserve extracted body text; do not translate, summarize, polish, or Knowledge-ify it.
- Analytical Note writing belongs solely to `zotero-analytical-writer` and represents single-paper structured understanding. For every new or explicitly normalized Note, use the active Vault's template or the bundled fallback as the structural authority; do not create a duplicate Note merely because an existing Note needs template repair.
- When the user requires the template strictly, audit the existing Note before declaring `ALREADY_COMPLETE`. Preserve confirmed metadata, identity, links, formulas, and evidence, but reshape headings and conclusion blocks to the canonical template. Each conclusion must pair a finding with a source quotation; add PDF page numbers only after direct PDF verification or a reliable page mapping.
- Knowledge writing belongs solely to `research-vault-knowledge-maintainer`. Before every Knowledge write, read the active Vault's template README and matching page template when available; otherwise use the single canonical template under repository `templates/知识库模板/`. Preserve the template's visible section order, tables, boundary sections, gaps, implications, and source tracking; do not substitute a short summary/source-list page. It must retain the frozen schema, Chinese-first human layer, claim sidecars, gap sidecars, and page-creation gate. Update an existing canonical page before considering a new page.
- When the user asks for a folder, collection, research direction, or all papers, the Knowledge gate must build a coverage ledger and route every in-scope paper to at least one real-path `source_notes` list and template evidence/source section. Report total papers, Fulltext-available papers, Note-only papers, and unresolved coverage before declaring success.
- Workflow states are not Knowledge evidence enums and must never be inserted into frozen Knowledge schema fields.
- The visible Knowledge log remains human-readable. Keep raw `zotero_key`/`pdf_key` in the orchestrator run record or linked Note/Fulltext identity chain, not in visible Knowledge prose or the human-facing log.

## Logging and completion

After all applicable validation succeeds, append one Chinese-format event to `01knowledge/log.md` through the Knowledge Maintainer workflow. Include date, human-readable source paper, Fulltext status, Analytical Note status, Knowledge action, updated pages/claims (if any), and validation result. Do not rewrite log history.

Completion requires the final validator and the template/coverage audit to pass. A Note-template repair is complete only after Note↔Fulltext identity/path checks, image checks, and the Knowledge validator applicable to the observed state pass. If Fulltext is absent, report the accurate partial state (for example `FULLTEXT_DEFERRED`); do not claim `fulltext_verified` evidence.

## References

- [System architecture](references/system-architecture.md)
- [Pipeline](references/pipeline.md)
- [Ingest gates](references/ingest-gates.md)
- [Workflow states](references/workflow-states.md)
- [Validation contract](references/validation-contract.md)

## Zotero 精读原生子笔记同步（必需）

按 [references/zotero-note-sync.md](references/zotero-note-sync.md) 将通过校验的 Obsidian 精读 Markdown 转换为对应论文的 Zotero 原生子笔记。完成条件包括唯一原生子笔记的读回与显示核验；失败标记 `ZOTERO_NOTE_SYNC_DEFERRED`，不能报完整成功。此阶段也适用于既有笔记更新。
