# ResearchVault production architecture

## Directory responsibilities: Analytical Notes are the core

`02vault` holds the single authoritative Analytical Note for each paper. Normal literature discovery and research-direction analysis start with its indexes and Notes, then follow selected evidence into `03fulltext` or the original Zotero PDF. `01knowledge` is a derived synthesis layer; `04resources` supports research activity. Neither replaces the paper's Note or constitutes original-paper evidence. Zotero's managed native child note is a one-way publication of the `02vault` source, not a second editable master.

| Location | What belongs here |
| --- | --- |
| `02vault/<collection>/<paper>.md` | One structured, current Analytical Note per `zotero_key`; rereading updates it in place. Paper indexes stay in `02vault/_index/`. |
| `03fulltext/<collection>/` | Verbatim fulltext and source images. When a separate Vault PDF is needed, use `sources/<zotero_key>.pdf`; existing Zotero storage remains valid and need not be copied. |
| `01knowledge/` | Evidence-linked cross-paper synthesis and concise human-readable navigation/logs. Existing machine metadata remains in its defined `01knowledge/.meta/` locations. |
| `04resources/` (optional) | Only resource/tool navigation, current unverified research plans, and one current reproduction summary per project. Keep a short index and add a page only when needed. |
| Work directory outside the Vault | Downloads awaiting verification, conversion staging, source-code/blog snapshots, scripts, detailed run logs, intermediate formats, backups and maintenance audits. An existing `.reproduction/` workspace may remain in use; do not relocate it merely to apply this rule. |

### Keep `04resources` small

- A normal paper ingest or reread produces no additional resource page, Paper Card, alternate reading note, dated copy, redirect page, or per-batch report here. Reuse the canonical Note and its original-text links.
- For a requested resource, plan or reproduction project, update its existing page before creating another. A reproduction page summarizes scope, current status, key results, limitations and links to raw evidence; detailed dated records stay in the work directory. Preserve explicit stopped experiments without restarting them.
- GitHub lists, software and blogs remain research resources and do not count as papers. Research proposals remain unverified hypotheses, not paper findings or completed experiments. An explicitly requested resource analysis may begin with that resource; it does not require fabricating a paper Note.
- Do not store PDFs, extracted fulltext, screenshots, code/blog snapshots, RIS/TXT/JSON processing files, scripts, raw logs or maintenance audits in `04resources`. Link to their proper destination instead. Existing workflow metadata under `.meta/` is not an excuse to introduce a new dumping ground there.
- This is a responsibility boundary, not a fixed page count or a mandatory folder scaffold. Do not create empty resource categories, duplicate indexes or new process documentation on every ingest.

### Existing files and safe migration

Apply these destinations to new work; installing/updating a Skill does not itself authorize moving existing research files. When the user requests cleanup, first inspect incoming links and Zotero attachment identities, preserve unique content in a backup outside the Vault, and repair affected links before retiring redundant copies.

A PDF in an old resource directory may be the actual target of a Zotero `linked_file`. Verify `zotero_key`, `pdf_key` and the file hash, copy/verify the destination, update the existing attachment path through an authorized API and read it back, then update the Fulltext source path and any current Note/native-note references. Retain attachment keys and remove the old file only after all checks pass. Never edit the Zotero database directly. If authorization or identity cannot be resolved, keep the original reachable and report the remaining migration; do not create a duplicate attachment to bypass it. Keep immutable historical receipts and record a migration map instead of rewriting their evidence.

## Paper ingestion and evidence chain

```text
Zotero parent item (zotero_key)
  + PDF attachment (pdf_key)
        |
        v
03fulltext/<collection>/<zotero_key>.md
  - original-language MinerU archive
  - image assets and reciprocal note link
        |
        v
02vault/<collection>/<paper>.md
  - Chinese structured single-paper Analytical Note
  - Zotero identity and fulltext_path
        |
        v
01knowledge/
  - Chinese human-facing derived synthesis
01knowledge/.meta/
  - claims, gaps, indexes and machine traceability
```

`01knowledge` is a navigation and synthesis layer, not primary scientific evidence. Evidence must remain traceable as Knowledge → Analytical Note → Fulltext → optional original PDF.

| Layer | Responsibility | Stable identity |
| --- | --- | --- |
| Zotero | Parent metadata and attached source PDF | `zotero_key`, `pdf_key` |
| `03fulltext` | Verbatim source archive and images | `zotero_key`, `pdf_key` |
| `02vault` | Structured single-paper interpretation | `zotero_key` |
| `01knowledge` | Cross-paper Chinese synthesis and navigation | source Note links |
| `01knowledge/.meta` | Claims, gaps and machine-only traceability | claim/gap IDs plus Note-derived identity |
