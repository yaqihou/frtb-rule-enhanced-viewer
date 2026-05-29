from __future__ import annotations

import html
import json
import os
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from clean_parse_frtb.io_utils import ensure_dir, read_json, read_jsonl


def build_viewer(output: Path, destination: Path | None = None, mode: str = "dev") -> Path:
    if mode not in {"dev", "prod"}:
        raise ValueError("viewer mode must be 'dev' or 'prod'")
    destination = destination or output / "apps" / (
        "interactive-viewer.html" if mode == "dev" else "interactive-viewer-prod.html"
    )
    ensure_dir(destination.parent)
    nodes = read_jsonl(output / "nodes.jsonl")
    references = read_jsonl(output / "references.jsonl")
    issues = read_jsonl(output / "issues.jsonl")
    snippets = read_jsonl(output / "snippets.jsonl")
    formula_enrichments = read_jsonl(output / "formula-enrichments.jsonl")
    document = read_json(output / "document.json") if (output / "document.json").exists() else {}
    payload = _viewer_payload(nodes, references, issues, snippets, document, formula_enrichments, destination)
    destination.write_text(_viewer_html(payload, mode), encoding="utf-8")
    return destination


def build_review_report(
    output: Path,
    destination: Path | None = None,
    limit: int = 500,
) -> Path:
    destination = destination or output / "apps" / "review-request-report.html"
    ensure_dir(destination.parent)
    issues = read_jsonl(output / "issues.jsonl")
    nodes = read_jsonl(output / "nodes.jsonl")
    references = read_jsonl(output / "references.jsonl")
    formula_enrichments = read_jsonl(output / "formula-enrichments.jsonl")
    document = read_json(output / "document.json") if (output / "document.json").exists() else {}
    payload = _review_payload(issues, nodes, references, document, limit, formula_enrichments)
    destination.write_text(_review_html(payload), encoding="utf-8")
    return destination


def _viewer_payload(
    nodes: list[dict[str, Any]],
    references: list[dict[str, Any]],
    issues: list[dict[str, Any]],
    snippets: list[dict[str, Any]],
    document: dict[str, Any],
    formula_enrichments: list[dict[str, Any]],
    destination: Path,
) -> dict[str, Any]:
    node_by_id = {node["id"]: node for node in nodes}
    snippet_by_id = {snippet["id"]: snippet for snippet in snippets}
    refs_by_source: dict[str, list[dict[str, Any]]] = defaultdict(list)
    refs_by_target: dict[str, list[dict[str, Any]]] = defaultdict(list)
    enrichments_by_node: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ref in references:
        refs_by_source[ref["source_node_id"]].append(ref)
        if ref.get("target_id"):
            refs_by_target[ref["target_id"]].append(ref)
    for enrichment in formula_enrichments:
        enrichments_by_node[enrichment["node_id"]].append(enrichment)
    issue_count_by_node: Counter[str] = Counter(
        issue.get("node_id") for issue in issues if issue.get("node_id")
    )
    toc_nodes = [
        _viewer_node_summary(node, node_by_id, issue_count_by_node.get(node["id"], 0))
        for node in nodes
        if node["type"] in {"part", "title", "chapter", "section", "subsection", "article", "annex"}
    ]
    content_nodes = [
        _viewer_node_detail(
            node,
            refs_by_source.get(node["id"], []),
            refs_by_target.get(node["id"], []),
            enrichments_by_node.get(node["id"], []),
            snippet_by_id,
            node_by_id,
            issue_count_by_node.get(node["id"], 0),
        )
        for node in nodes
        if node["type"] != "document"
    ]
    return {
        "document": document,
        "pdf": _pdf_payload(document, destination),
        "toc": toc_nodes,
        "nodes": content_nodes,
        "nodeById": {node_id: _preview_node(node, node_by_id) for node_id, node in node_by_id.items()},
        "stats": {
            "nodes": len(nodes),
            "references": len(references),
            "formulaEnrichments": len(formula_enrichments),
            "snippets": len(snippets),
            "issues": len(issues),
            "nodeTypes": dict(Counter(node["type"] for node in nodes)),
            "referenceStatuses": dict(Counter(ref["status"] for ref in references)),
        },
    }


def _review_payload(
    issues: list[dict[str, Any]],
    nodes: list[dict[str, Any]],
    references: list[dict[str, Any]],
    document: dict[str, Any],
    limit: int,
    formula_enrichments: list[dict[str, Any]],
) -> dict[str, Any]:
    node_by_id = {node["id"]: node for node in nodes}
    ref_by_id = {ref["id"]: ref for ref in references}
    enrichment_by_entity = {
        entity_id: enrichment
        for enrichment in formula_enrichments
        for entity_id in enrichment.get("entity_ids", [])
    }
    severity_rank = {"critical": 0, "error": 1, "warning": 2, "info": 3}
    sorted_issues = sorted(
        issues,
        key=lambda issue: (
            severity_rank.get(issue.get("severity", "info"), 9),
            issue.get("source_page") or 999999,
            issue.get("type") or "",
            issue.get("id") or "",
        ),
    )
    selected = sorted_issues[:limit]
    rows = []
    for issue in selected:
        node = node_by_id.get(issue.get("node_id") or "")
        ref = ref_by_id.get(issue.get("reference_id") or "")
        enrichment = enrichment_by_entity.get(issue.get("entity_id") or "")
        rows.append(
            {
                "id": issue.get("id"),
                "severity": issue.get("severity"),
                "type": issue.get("type"),
                "source_page": issue.get("source_page"),
                "node_id": issue.get("node_id"),
                "node_label": _node_title(node) if node else None,
                "reference_id": issue.get("reference_id"),
                "reference_text": ref.get("source_text") if ref else None,
                "entity_id": issue.get("entity_id"),
                "formula_enrichment_id": enrichment.get("id") if enrichment else None,
                "formula_enrichment_markdown": enrichment.get("markdown") if enrichment else None,
                "description": issue.get("description"),
                "evidence": issue.get("evidence") or {},
                "status": issue.get("status"),
                "review_question": _review_question(issue),
            }
        )
    return {
        "document": document,
        "rows": rows,
        "stats": {
            "totalIssues": len(issues),
            "shownIssues": len(rows),
            "severity": dict(Counter(issue.get("severity") for issue in issues)),
            "type": dict(Counter(issue.get("type") for issue in issues)),
        },
    }


def _viewer_node_summary(
    node: dict[str, Any],
    node_by_id: dict[str, dict[str, Any]],
    issue_count: int,
) -> dict[str, Any]:
    return {
        "id": node["id"],
        "type": node["type"],
        "label": node.get("label"),
        "title": _node_title(node),
        "path_label": _node_path_label(node, node_by_id),
        "heading": node.get("heading"),
        "order": node.get("order"),
        "parent_id": node.get("parent_id"),
        "issue_count": issue_count,
        "pages": node.get("source", {}).get("pages", []),
    }


def _viewer_node_detail(
    node: dict[str, Any],
    outgoing: list[dict[str, Any]],
    incoming: list[dict[str, Any]],
    formula_enrichments: list[dict[str, Any]],
    snippet_by_id: dict[str, dict[str, Any]],
    node_by_id: dict[str, dict[str, Any]],
    issue_count: int,
) -> dict[str, Any]:
    snippet_ids = node.get("source", {}).get("snippets", [])
    return {
        "id": node["id"],
        "type": node["type"],
        "label": node.get("label"),
        "title": _node_title(node),
        "path_label": _node_path_label(node, node_by_id),
        "heading": node.get("heading"),
        "order": node.get("order"),
        "parent_id": node.get("parent_id"),
        "child_ids": node.get("child_ids", []),
        "text": node.get("text_clean") or node.get("text_original") or "",
        "pages": node.get("source", {}).get("pages", []),
        "source_markdown": node.get("source", {}).get("source_markdown", []),
        "snippets": [snippet_by_id[snippet_id] for snippet_id in snippet_ids if snippet_id in snippet_by_id],
        "confidence": node.get("confidence"),
        "issue_count": issue_count,
        "text_render": node.get("text_render") or node.get("text_clean") or node.get("text_original") or "",
        "outgoing": [_reference_summary(ref, node_by_id) for ref in outgoing[:50]],
        "incoming": [_reference_summary(ref, node_by_id) for ref in incoming[:50]],
        "formula_enrichments": [_formula_enrichment_summary(row) for row in formula_enrichments],
    }


def _preview_node(node: dict[str, Any], node_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    return {
        "id": node["id"],
        "type": node["type"],
        "title": _node_title(node),
        "path_label": _node_path_label(node, node_by_id),
        "text": (node.get("text_clean") or node.get("text_original") or "")[:450],
        "pages": node.get("source", {}).get("pages", []),
    }


def _pdf_payload(document: dict[str, Any], destination: Path) -> dict[str, Any]:
    source_pdf = document.get("source_pdf", {}) if isinstance(document.get("source_pdf"), dict) else {}
    raw_path = source_pdf.get("path") or "data/original/EU-2026-06-16.pdf"
    pdf_path = Path(raw_path)
    relative_path = raw_path
    if pdf_path.exists():
        try:
            relative_path = os.path.relpath(pdf_path.resolve(), destination.parent.resolve())
        except ValueError:
            relative_path = str(pdf_path)
    return {
        "path": raw_path,
        "url": relative_path,
        "sha256": source_pdf.get("sha256"),
        "page_count": source_pdf.get("page_count"),
    }


def _reference_summary(
    ref: dict[str, Any],
    node_by_id: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    source_node = node_by_id.get(ref.get("source_node_id") or "")
    target_node = node_by_id.get(ref.get("target_id") or "")
    candidates = ref.get("target_candidates", [])[:5]
    return {
        "id": ref.get("id"),
        "source_node_id": ref.get("source_node_id"),
        "source_path": _node_path_label(source_node, node_by_id) if source_node else None,
        "source_text": ref.get("source_text"),
        "source_start": ref.get("source_start"),
        "source_end": ref.get("source_end"),
        "status": ref.get("status"),
        "target_id": ref.get("target_id"),
        "target_path": _node_path_label(target_node, node_by_id) if target_node else None,
        "target_candidates": [
            {
                **candidate,
                "path": _node_path_label(node_by_id.get(candidate.get("id") or ""), node_by_id)
                if node_by_id.get(candidate.get("id") or "")
                else candidate.get("id"),
            }
            for candidate in candidates
        ],
        "confidence": ref.get("confidence"),
    }


def _formula_enrichment_summary(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row.get("id"),
        "entity_ids": row.get("entity_ids", []),
        "source_block_ids": row.get("source_block_ids", []),
        "source_page": row.get("source_page"),
        "latex": row.get("latex"),
        "markdown": row.get("markdown"),
        "explanation": row.get("explanation"),
        "confidence": row.get("confidence"),
        "method": row.get("method"),
        "status": row.get("status"),
    }


def _node_title(node: dict[str, Any] | None) -> str:
    if not node:
        return ""
    return " ".join(str(part) for part in [node.get("label"), node.get("heading")] if part)


def _node_path_label(
    node: dict[str, Any] | None,
    node_by_id: dict[str, dict[str, Any]],
) -> str:
    if not node:
        return ""
    parts = []
    for ancestor_id in node.get("path", []):
        ancestor = node_by_id.get(ancestor_id)
        if ancestor and ancestor.get("type") != "document":
            parts.append(_node_title(ancestor) or ancestor_id)
    parts.append(_node_title(node) or node.get("id", ""))
    return " > ".join(part for part in parts if part)


def _review_question(issue: dict[str, Any]) -> str:
    issue_type = issue.get("type")
    if issue_type == "table_extraction_low_confidence":
        return "Does this table candidate represent a real legal table, and should its rows be normalized?"
    if issue_type == "formula_extraction_low_confidence":
        return "Does this formula candidate need corrected mathematical notation or a page crop review?"
    if issue_type == "ambiguous_reference":
        return "Which candidate node is the intended internal target?"
    if issue_type == "unresolved_reference":
        return "Can this reference be resolved from local context, or should it remain unresolved?"
    if issue_type == "external_reference":
        return "Is the external legal act detected and normalized correctly?"
    return "Is this issue valid, and should it be fixed by parser code, agent repair, or manual review?"


def _json_script(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/json" id="app-data">{raw}</script>'


def _viewer_html(payload: dict[str, Any], mode: str) -> str:
    title = html.escape(
        payload.get("document", {}).get("document_id", "EU FRTB Rules Interactive Viewer")
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} {'Dev' if mode == 'dev' else 'Production'} Viewer</title>
  <script src="https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/build/pdf.min.js"></script>
  <style>{_shared_css()}{_viewer_css_v3()}</style>
</head>
<body>
{_json_script(payload)}
<div class="viewer-shell">
  <aside class="sidebar">
    <div class="brand">
      <span class="eyebrow">Consolidated Regulation</span>
      <h1>EU FRTB Rules</h1>
      <p>{'Interactive dev viewer with hierarchy, references, search, and provenance.' if mode == 'dev' else 'Production viewer with inline legal references and AI enrichment overlays.'}</p>
    </div>
    <input id="search" class="search" type="search" placeholder="Search articles, text, IDs...">
    <div class="stats" id="stats"></div>
    <nav id="toc" class="toc"></nav>
  </aside>
  <section class="workbench">
    <header class="workbench-toolbar">
      <div>
        <span class="eyebrow">PDF-first review</span>
        <strong>Drag the divider to resize the source PDF and parsed cards.</strong>
      </div>
      <div class="toolbar-actions">
        <button id="expandAll">Expand Articles</button>
        <button id="showIssues">Nodes With Issues</button>
        <button id="clearFilters">Clear</button>
      </div>
    </header>
    <div class="review-layout" id="reviewLayout">
      <section class="pdf-panel" id="pdfPanel" aria-label="Original PDF panel">
        <div class="panel-head">
          <div>
            <span class="eyebrow">Original PDF</span>
            <h2>Source Page</h2>
          </div>
          <button id="loadPdf">Load PDF</button>
        </div>
        <input id="pdfUrl" class="search" type="text" aria-label="PDF URL" placeholder="PDF URL or path">
        <div id="pdfStatus" class="pdf-status">Select a node to sync the PDF panel.</div>
        <div id="pdfPane" class="pdf-pane"><div class="empty">PDF.js panel not loaded.</div></div>
      </section>
      <div class="split-handle" id="splitHandle" role="separator" aria-label="Resize PDF panel" aria-orientation="vertical"></div>
      <main class="reader" aria-label="Parsed legal node cards">
        <section id="content" class="content"></section>
      </main>
    </div>
  </section>
</div>
<div id="preview" class="preview" hidden></div>
<script>
window.MathJax={{tex:{{inlineMath:[["\\\\(","\\\\)"]],displayMath:[["$$","$$"],["\\\\[","\\\\]"]]}},svg:{{fontCache:"global"}}}};
</script>
<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js"></script>
<script>{_viewer_js_v3(mode)}</script>
</body>
</html>
"""


def _review_html(payload: dict[str, Any]) -> str:
    title = html.escape(
        payload.get("document", {}).get("document_id", "EU FRTB Review Request Report")
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} Review Report</title>
  <style>{_shared_css()}{_review_css()}</style>
</head>
<body>
{_json_script(payload)}
<main class="report-shell">
  <header class="report-hero">
    <span class="eyebrow">Human-in-the-loop validation</span>
    <h1>Review Request Report</h1>
    <p>Prioritized review queue generated from deterministic parser issues.</p>
    <div id="summary" class="summary-grid"></div>
  </header>
  <section class="filters">
    <input id="issueSearch" class="search" type="search" placeholder="Search issue text, page, node, evidence...">
    <select id="severityFilter"><option value="">All severities</option></select>
    <select id="typeFilter"><option value="">All issue types</option></select>
  </section>
  <section id="issues" class="issue-list"></section>
</main>
<script>{_review_js()}</script>
</body>
</html>
"""


def _shared_css() -> str:
    return r"""
:root{--ink:#172019;--muted:#66736a;--paper:#f7f2e8;--panel:#fffaf0;--line:#ded4c1;--accent:#315f72;--accent2:#8f4b32;--good:#3f6b4f;--warn:#9a6a19;--bad:#9f3d32;--shadow:0 24px 60px rgba(52,38,20,.16)}
*{box-sizing:border-box}body{margin:0;background:linear-gradient(135deg,#efe4cf 0%,#f8f4eb 42%,#e9f0ed 100%);color:var(--ink);font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}button,input,select{font:inherit}button{border:1px solid var(--line);border-radius:999px;background:#fff8ec;color:var(--ink);padding:.55rem .8rem;cursor:pointer}button:hover{border-color:var(--accent);color:var(--accent)}.eyebrow{display:block;color:var(--accent2);font-size:.72rem;font-weight:800;letter-spacing:.12em;text-transform:uppercase}.search{width:100%;border:1px solid var(--line);border-radius:16px;background:#fffdf8;padding:.8rem 1rem;color:var(--ink);outline:none}.search:focus{border-color:var(--accent);box-shadow:0 0 0 4px rgba(49,95,114,.12)}.pill{display:inline-flex;align-items:center;gap:.35rem;border:1px solid var(--line);border-radius:999px;padding:.2rem .55rem;background:#fffaf0;color:var(--muted);font-size:.76rem}.pill.good{color:var(--good)}.pill.warn{color:var(--warn)}.pill.bad{color:var(--bad)}code{font-family:"SFMono-Regular",Consolas,monospace;font-size:.82em}mark{background:#ffe08a;padding:.05em .15em;border-radius:.2em}
button:disabled{cursor:not-allowed;opacity:.75}.candidate-list{margin:.25rem 0 .5rem;padding:.45rem .6rem;border:1px dashed var(--line);border-radius:12px;background:#fffdf8;color:var(--muted);font-size:.78rem}.candidate-list code{color:var(--ink);white-space:normal;word-break:break-word}
.formula-box{border:1px solid #c8d9d4;border-radius:18px;background:#eef7f4;padding:.85rem;margin-bottom:1rem}.formula-box h3{margin:.1rem 0 .6rem}.formula-enrichment{border:1px solid var(--line);border-radius:14px;background:#fffdf8;padding:.75rem;margin:.5rem 0}.formula-math{overflow:auto;background:#fffaf0;border:1px solid var(--line);border-radius:12px;padding:.75rem;margin:.5rem 0}.formula-terms{border-left:4px solid var(--accent);padding:.5rem .75rem;background:#f7fbfa;border-radius:10px;color:#2f3932}.formula-enrichment p{color:#2f3932}
"""


def _viewer_css() -> str:
    return r"""
.viewer-shell{display:grid;grid-template-columns:330px minmax(0,1fr)320px;min-height:100vh}.sidebar,.relation-panel{position:sticky;top:0;height:100vh;overflow:auto;padding:1.2rem;background:rgba(255,250,240,.82);backdrop-filter:blur(18px);border-right:1px solid var(--line)}.relation-panel{border-right:0;border-left:1px solid var(--line)}.brand h1{margin:.25rem 0 0;font-family:Georgia,serif;font-size:2rem;line-height:1}.brand p{color:var(--muted);font-size:.92rem}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:.5rem;margin:1rem 0}.stat{border:1px solid var(--line);border-radius:18px;background:#fffaf0;padding:.65rem}.stat strong{display:block;font-size:1.1rem}.stat span{color:var(--muted);font-size:.7rem;text-transform:uppercase}.toc{display:flex;flex-direction:column;gap:.25rem}.toc a{display:block;text-decoration:none;color:var(--ink);border-radius:12px;padding:.42rem .55rem;font-size:.83rem}.toc a:hover,.toc a.active{background:#e4f0ef;color:var(--accent)}.toc .article{padding-left:1.25rem}.toc .annex{background:#fff2e8}.reader{padding:1.4rem 2rem 5rem;min-width:0}.reader-toolbar{position:sticky;top:0;z-index:3;display:flex;gap:.6rem;padding:.7rem;margin:-1.4rem -2rem 1rem;background:rgba(247,242,232,.88);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}.content{display:flex;flex-direction:column;gap:.8rem}.node{border:1px solid var(--line);border-radius:22px;background:rgba(255,250,240,.9);box-shadow:0 12px 28px rgba(52,38,20,.08);overflow:hidden}.node summary{cursor:pointer;list-style:none;padding:1rem 1.1rem}.node summary::-webkit-details-marker{display:none}.node-title{display:flex;align-items:flex-start;justify-content:space-between;gap:1rem}.node-title h2{margin:.1rem 0;font-family:Georgia,serif;font-size:1.12rem}.node-meta{display:flex;flex-wrap:wrap;gap:.35rem}.node-body{padding:0 1.1rem 1rem;color:#2c342e;line-height:1.58}.node-text{white-space:pre-wrap}.refs{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;margin-top:1rem}.ref-box{border:1px solid var(--line);border-radius:16px;padding:.75rem;background:#fffdf8}.ref-box h3{margin:0 0 .5rem;font-size:.78rem;color:var(--muted);text-transform:uppercase;letter-spacing:.08em}.ref-link{display:block;border:0;background:transparent;text-align:left;padding:.35rem 0;color:var(--accent);cursor:pointer}.related.empty{color:var(--muted)}.related-card{border:1px solid var(--line);border-radius:18px;background:#fffdf8;padding:.85rem;margin-bottom:.7rem}.related-card h3{margin:.1rem 0;font-size:1rem}.related-card p{color:var(--muted);font-size:.86rem}.preview{position:fixed;z-index:20;max-width:420px;background:#172019;color:#fff;border-radius:18px;padding:1rem;box-shadow:var(--shadow);font-size:.9rem}.preview .muted{color:#c7d1ca}@media(max-width:1100px){.viewer-shell{grid-template-columns:280px 1fr}.relation-panel{display:none}}@media(max-width:760px){.viewer-shell{display:block}.sidebar{position:relative;height:auto}.reader{padding:1rem}.reader-toolbar{margin:-1rem -1rem 1rem;overflow:auto}.refs{grid-template-columns:1fr}}
"""


def _review_css() -> str:
    return r"""
.report-shell{max-width:1180px;margin:0 auto;padding:2rem 1rem 5rem}.report-hero{border:1px solid var(--line);border-radius:34px;background:rgba(255,250,240,.88);box-shadow:var(--shadow);padding:2rem;margin-bottom:1rem}.report-hero h1{font-family:Georgia,serif;font-size:clamp(2.2rem,5vw,4.8rem);line-height:.95;margin:.3rem 0}.report-hero p{color:var(--muted);font-size:1.1rem}.summary-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:.8rem;margin-top:1.3rem}.summary-card{border:1px solid var(--line);border-radius:22px;background:#fffdf8;padding:1rem}.summary-card strong{display:block;font-size:1.7rem}.summary-card span{color:var(--muted);font-size:.78rem;text-transform:uppercase}.filters{display:grid;grid-template-columns:1fr 220px 260px;gap:.75rem;margin:1rem 0;position:sticky;top:0;z-index:2;background:rgba(247,242,232,.88);backdrop-filter:blur(12px);padding:.8rem;border:1px solid var(--line);border-radius:24px}.filters select{border:1px solid var(--line);border-radius:16px;background:#fffdf8;padding:.8rem}.issue-list{display:flex;flex-direction:column;gap:.8rem}.issue{border:1px solid var(--line);border-radius:24px;background:rgba(255,250,240,.92);padding:1rem;box-shadow:0 10px 24px rgba(52,38,20,.07)}.issue-head{display:flex;justify-content:space-between;gap:1rem;align-items:flex-start}.issue h2{font-size:1.05rem;margin:.25rem 0}.issue p{color:#2f3932;line-height:1.45}.issue-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:.6rem;margin:.8rem 0}.field{border:1px solid var(--line);border-radius:16px;background:#fffdf8;padding:.65rem;min-width:0}.field span{display:block;color:var(--muted);font-size:.72rem;text-transform:uppercase}.field code{word-break:break-all}.question{border-left:4px solid var(--accent);background:#edf5f3;border-radius:14px;padding:.75rem;margin-top:.8rem}.evidence{white-space:pre-wrap;max-height:180px;overflow:auto;background:#172019;color:#f9f4ea;border-radius:14px;padding:.8rem}@media(max-width:850px){.summary-grid,.filters,.issue-grid{grid-template-columns:1fr}.filters{position:relative}}
"""


def _viewer_css_v2() -> str:
    return r"""
.viewer-shell{display:grid;grid-template-columns:320px minmax(0,1fr)420px;min-height:100vh}.sidebar,.relation-panel{position:sticky;top:0;height:100vh;overflow:auto;padding:1.2rem;background:rgba(255,250,240,.82);backdrop-filter:blur(18px);border-right:1px solid var(--line)}.relation-panel{border-right:0;border-left:1px solid var(--line)}.brand h1{margin:.25rem 0 0;font-family:Georgia,serif;font-size:2rem;line-height:1}.brand p{color:var(--muted);font-size:.92rem}.stats{display:grid;grid-template-columns:repeat(2,1fr);gap:.5rem;margin:1rem 0}.stat{border:1px solid var(--line);border-radius:18px;background:#fffaf0;padding:.65rem}.stat strong{display:block;font-size:1.1rem}.stat span{color:var(--muted);font-size:.7rem;text-transform:uppercase}.toc{display:flex;flex-direction:column;gap:.25rem}.toc a{display:block;text-decoration:none;color:var(--ink);border-radius:12px;padding:.42rem .55rem;font-size:.83rem}.toc a:hover,.toc a.active{background:#e4f0ef;color:var(--accent)}.toc .article{padding-left:1.25rem}.toc .annex{background:#fff2e8}.reader{padding:1.4rem 2rem 5rem;min-width:0}.reader-toolbar{position:sticky;top:0;z-index:3;display:flex;gap:.6rem;padding:.7rem;margin:-1.4rem -2rem 1rem;background:rgba(247,242,232,.88);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}.content{display:flex;flex-direction:column;gap:.8rem}.node{border:1px solid var(--line);border-radius:22px;background:rgba(255,250,240,.9);box-shadow:0 12px 28px rgba(52,38,20,.08);overflow:hidden}.node.active{border-color:var(--accent);box-shadow:0 0 0 4px rgba(49,95,114,.12),0 12px 28px rgba(52,38,20,.08)}.node summary{cursor:pointer;list-style:none;padding:1rem 1.1rem}.node summary::-webkit-details-marker{display:none}.node-title{display:flex;align-items:flex-start;justify-content:space-between;gap:1rem}.node-title h2{margin:.1rem 0;font-family:Georgia,serif;font-size:1.12rem}.node-meta{display:flex;flex-wrap:wrap;gap:.35rem}.node-body{padding:0 1.1rem 1rem;color:#2c342e;line-height:1.58}.node-text{white-space:pre-wrap}.source-link{border-color:#b7cfc9;background:#eef7f4;color:var(--accent);font-weight:700}.refs{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;margin-top:1rem}.ref-box{border:1px solid var(--line);border-radius:18px;background:#fffdf8;padding:.75rem}.ref-box h3{margin:.1rem 0 .55rem;font-size:.88rem}.ref-link,.inline-ref{color:var(--accent);font-weight:700}.ref-link{display:block;width:100%;text-align:left;margin:.25rem 0;border-radius:14px;background:#fffaf0}.inline-ref{background:#e4f0ef;border-radius:.35rem;padding:.06rem .18rem;text-decoration:none}.relation-panel h2{font-family:Georgia,serif;margin:.2rem 0 1rem}.pdf-controls{display:flex;flex-direction:column;gap:.5rem;margin-bottom:.7rem}.pdf-controls .search{font-size:.78rem;padding:.55rem .7rem}.pdf-buttons{display:flex;gap:.45rem}.pdf-buttons button{flex:1;padding:.45rem .6rem}.pdf-status{color:var(--muted);font-size:.82rem;margin:.4rem 0 .7rem}.pdf-pane{overflow:auto;max-height:54vh;border:1px solid var(--line);border-radius:18px;background:#ded4c1;padding:.65rem;margin-bottom:1rem}.pdf-page{position:relative;display:inline-block;background:white;box-shadow:0 10px 26px rgba(0,0,0,.22)}.pdf-page canvas{display:block}.pdf-highlight{position:absolute;border:3px solid #d85f2f;background:rgba(216,95,47,.16);box-shadow:0 0 0 2px rgba(255,255,255,.88);pointer-events:none}.related{display:flex;flex-direction:column;gap:.65rem}.related-card{border:1px solid var(--line);border-radius:18px;background:#fffdf8;padding:.85rem}.related-card h3{font-size:.95rem;margin:.2rem 0}.related-card p{color:var(--muted);font-size:.84rem}.empty{color:var(--muted);border:1px dashed var(--line);border-radius:16px;padding:1rem;background:#fffdf8}.preview{position:fixed;z-index:10;max-width:360px;background:#172019;color:#fffaf0;border-radius:16px;padding:1rem;box-shadow:var(--shadow)}@media(max-width:1200px){.viewer-shell{grid-template-columns:270px 1fr 360px}}@media(max-width:980px){.viewer-shell{display:block}.sidebar,.relation-panel{position:relative;height:auto}.reader{padding:1rem}.reader-toolbar{margin:-1rem -1rem 1rem}.refs{grid-template-columns:1fr}.pdf-pane{max-height:420px}}
"""


def _viewer_js(mode: str) -> str:
    return r"""
const DATA=JSON.parse(document.getElementById('app-data').textContent);let nodes=DATA.nodes;let currentFilter='';const IS_PROD=__IS_PROD__;
const byId=new Map(nodes.map(n=>[n.id,n]));const previewMap=DATA.nodeById;
function esc(s){return String(s??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));}
function pill(text,cls=''){return `<span class="pill ${cls}">${esc(text)}</span>`}
function renderStats(){const s=DATA.stats;document.getElementById('stats').innerHTML=`<div class="stat"><strong>${s.nodes}</strong><span>nodes</span></div><div class="stat"><strong>${s.references}</strong><span>refs</span></div><div class="stat"><strong>${s.formulaEnrichments||0}</strong><span>formula repairs</span></div><div class="stat"><strong>${s.issues}</strong><span>issues</span></div>`}
function renderToc(){document.getElementById('toc').innerHTML=DATA.toc.map(n=>`<a href="#${cssId(n.id)}" class="${n.type}" data-id="${esc(n.id)}" title="${esc(n.path_label||n.id)}">${esc(n.title||n.label||n.id)} ${n.issue_count?`<span class="pill warn">${n.issue_count}</span>`:''}</a>`).join('')}
function cssId(id){return 'n-'+id.replace(/[^a-zA-Z0-9_-]/g,'-')}
function highlighted(text,q){let t=esc(text);if(!q)return t;const safe=q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');return t.replace(new RegExp(safe,'ig'),m=>`<mark>${m}</mark>`)}
function candidateList(ref){let candidates=ref.target_candidates||[];if(!candidates.length||IS_PROD)return '';return `<div class="candidate-list">${candidates.map(c=>`<div>${esc(c.reason||'candidate')} ${esc(c.score)}: <code>${esc(c.path||c.id)}</code></div>`).join('')}</div>`}
function refHtml(ref,direction){let cls=ref.status==='resolved_internal'?'good':(ref.status==='ambiguous'?'warn':'bad');let target=ref.target_id||'';let relation=direction==='in'?(ref.source_path||ref.source_node_id||''):(ref.target_path||'');let arrow=direction==='in'?'from':'to';return `<button class="ref-link" data-target="${esc(target)}" data-ref="${esc(ref.id)}" ${target?'':'disabled'}>${pill(ref.status,cls)} <strong>${esc(ref.source_text)}</strong>${relation?` ${arrow} ${esc(relation)}`:''}</button>${candidateList(ref)}`}
function formulaTerms(enrichment){let text=enrichment.markdown||'';let terms=text.replace(/\$\$[\s\S]*?\$\$/g,'').trim();return terms?`<div class="formula-terms">${esc(terms).replace(/\n/g,'<br>')}</div>`:''}
function enrichmentHtml(enrichment){let latex=enrichment.latex?`$$${enrichment.latex}$$`:enrichment.markdown||'';return `<div class="formula-enrichment"><div>${pill(enrichment.status||'candidate','good')} ${pill(enrichment.method||'llm')} ${pill('conf '+enrichment.confidence)}</div><div class="formula-math">${esc(latex)}</div>${formulaTerms(enrichment)}${enrichment.explanation?`<p>${esc(enrichment.explanation)}</p>`:''}<code>${esc(enrichment.id)}</code></div>`}
function renderMath(){if(window.MathJax?.typesetPromise){window.MathJax.typesetPromise([document.getElementById('content')]).catch(err=>console.warn(err));}}
function inlineText(n,q){let text=n.text_render||n.text||'';let refs=(n.outgoing||[]).filter(r=>r.status==='resolved_internal'&&r.target_id&&Number.isInteger(r.source_start)&&Number.isInteger(r.source_end)).sort((a,b)=>a.source_start-b.source_start);let out='';let pos=0;for(const ref of refs){if(ref.source_start<pos||ref.source_end>text.length)continue;out+=highlighted(text.slice(pos,ref.source_start),q);out+=`<a class="inline-ref" href="#${cssId(ref.target_id)}" data-target="${esc(ref.target_id)}" title="${esc(ref.target_path||ref.target_id)}">${highlighted(text.slice(ref.source_start,ref.source_end),q)}</a>`;pos=ref.source_end;}out+=highlighted(text.slice(pos),q);return out}
function refsBlock(n){let outgoing=!IS_PROD&&n.outgoing.length?`<div class="ref-box"><h3>Outgoing References</h3>${n.outgoing.map(r=>refHtml(r,'out')).join('')}</div>`:(!IS_PROD?'<div class="ref-box"><h3>Outgoing References</h3><span class="pill">none</span></div>':'');let incoming=n.incoming.length?`<div class="ref-box"><h3>Incoming References</h3>${n.incoming.map(r=>refHtml(r,'in')).join('')}</div>`:(!IS_PROD?'<div class="ref-box"><h3>Incoming References</h3><span class="pill">none</span></div>':'');return outgoing||incoming?`<div class="refs">${outgoing}${incoming}</div>`:''}
function renderContent(){const q=document.getElementById('search').value.trim().toLowerCase();let filtered=nodes.filter(n=>!currentFilter||currentFilter==='issues'&&n.issue_count>0);if(q){filtered=filtered.filter(n=>(n.id+' '+n.label+' '+(n.heading||'')+' '+(n.path_label||'')+' '+n.text+' '+(n.text_render||'')+' '+(n.formula_enrichments||[]).map(e=>e.markdown+' '+e.latex).join(' ')).toLowerCase().includes(q));}document.getElementById('content').innerHTML=filtered.map(n=>`<details class="node" id="${cssId(n.id)}" data-id="${esc(n.id)}" ${n.type==='article'||n.issue_count||n.formula_enrichments.length?'open':''}><summary><div class="node-title"><div><span class="eyebrow">${esc(n.type)} ${esc(n.label||'')}</span><h2>${highlighted(n.path_label||n.title||n.id,q)}</h2></div><div class="node-meta">${pill('p. '+(n.pages||[]).join(', '))}${pill('conf '+n.confidence)}${n.formula_enrichments.length?pill(n.formula_enrichments.length+' formula repairs','good'):''}${n.issue_count?pill(n.issue_count+' issues','warn'):''}</div></div></summary><div class="node-body">${n.formula_enrichments.length?`<section class="formula-box"><h3>LLM Formula Enrichment</h3>${n.formula_enrichments.map(enrichmentHtml).join('')}</section>`:''}<div class="node-text">${IS_PROD?inlineText(n,q):highlighted(n.text_render||n.text,q)}</div>${refsBlock(n)}</div></details>`).join('')||'<p>No matching nodes.</p>';bindRefs();renderMath();}
function bindRefs(){document.querySelectorAll('.ref-link,.inline-ref').forEach(btn=>btn.addEventListener('click',()=>{const target=btn.dataset.target;if(target){showRelated(target);}}));document.querySelectorAll('.node').forEach(el=>el.addEventListener('mouseenter',()=>showRelated(el.dataset.id)));}
function showRelated(id){const n=byId.get(id)||nodes.find(x=>cssId(x.id)===id)||previewMap[id];const panel=document.getElementById('related');if(!n){panel.innerHTML='<div class="empty">No related node.</div>';return;}let detail=byId.get(n.id)||n;let cards=[...(detail.outgoing||[]).slice(0,8).map(r=>r.target_id).filter(Boolean),...(detail.incoming||[]).slice(0,8).map(r=>r.source_node_id).filter(Boolean)];cards=[...new Set(cards)].map(id=>previewMap[id]).filter(Boolean);panel.innerHTML=`<div class="related-card"><span class="eyebrow">Selected</span><h3>${esc(n.path_label||n.title||n.label||n.id)}</h3><p>${esc((n.text||'').slice(0,240))}</p></div>`+cards.map(c=>`<div class="related-card"><h3>${esc(c.path_label||c.title)}</h3><p>${esc(c.text)}</p><button onclick="location.hash='${cssId(c.id)}'">Jump</button></div>`).join('');}
document.getElementById('search').addEventListener('input',renderContent);document.getElementById('expandAll').onclick=()=>document.querySelectorAll('.node').forEach(n=>n.open=true);document.getElementById('showIssues').onclick=()=>{currentFilter='issues';renderContent()};document.getElementById('clearFilters').onclick=()=>{currentFilter='';document.getElementById('search').value='';renderContent()};renderStats();renderToc();renderContent();
""".replace("__IS_PROD__", "true" if mode == "prod" else "false")


def _viewer_js_v2(mode: str) -> str:
    return r"""
const DATA=JSON.parse(document.getElementById('app-data').textContent);let nodes=DATA.nodes;let currentFilter='';const IS_PROD=__IS_PROD__;
const byId=new Map(nodes.map(n=>[n.id,n]));const previewMap=DATA.nodeById;let pdfDoc=null;let activeSnippet=null;let pdfScale=1;
function esc(s){return String(s??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));}
function pill(text,cls=''){return `<span class="pill ${cls}">${esc(text)}</span>`}
function renderStats(){const s=DATA.stats;document.getElementById('stats').innerHTML=`<div class="stat"><strong>${s.nodes}</strong><span>nodes</span></div><div class="stat"><strong>${s.references}</strong><span>refs</span></div><div class="stat"><strong>${s.snippets||0}</strong><span>anchors</span></div><div class="stat"><strong>${s.issues}</strong><span>issues</span></div>`}
function renderToc(){document.getElementById('toc').innerHTML=DATA.toc.map(n=>`<a href="#${cssId(n.id)}" class="${n.type}" data-id="${esc(n.id)}" title="${esc(n.path_label||n.id)}">${esc(n.title||n.label||n.id)} ${n.issue_count?`<span class="pill warn">${n.issue_count}</span>`:''}</a>`).join('')}
function cssId(id){return 'n-'+id.replace(/[^a-zA-Z0-9_-]/g,'-')}
function highlighted(text,q){let t=esc(text);if(!q)return t;const safe=q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');return t.replace(new RegExp(safe,'ig'),m=>`<mark>${m}</mark>`)}
function candidateList(ref){let candidates=ref.target_candidates||[];if(!candidates.length||IS_PROD)return '';return `<div class="candidate-list">${candidates.map(c=>`<div>${esc(c.reason||'candidate')} ${esc(c.score)}: <code>${esc(c.path||c.id)}</code></div>`).join('')}</div>`}
function refHtml(ref,direction){let cls=ref.status==='resolved_internal'?'good':(ref.status==='ambiguous'?'warn':'bad');let target=ref.target_id||'';let relation=direction==='in'?(ref.source_path||ref.source_node_id||''):(ref.target_path||'');let arrow=direction==='in'?'from':'to';return `<button class="ref-link" data-target="${esc(target)}" data-ref="${esc(ref.id)}" ${target?'':'disabled'}>${pill(ref.status,cls)} <strong>${esc(ref.source_text)}</strong>${relation?` ${arrow} ${esc(relation)}`:''}</button>${candidateList(ref)}`}
function formulaTerms(enrichment){let text=enrichment.markdown||'';let terms=text.replace(/\$\$[\s\S]*?\$\$/g,'').trim();return terms?`<div class="formula-terms">${esc(terms).replace(/\n/g,'<br>')}</div>`:''}
function enrichmentHtml(enrichment){let latex=enrichment.latex?`$$${enrichment.latex}$$`:enrichment.markdown||'';return `<div class="formula-enrichment"><div>${pill(enrichment.status||'candidate','good')} ${pill(enrichment.method||'llm')} ${pill('conf '+enrichment.confidence)}</div><div class="formula-math">${esc(latex)}</div>${formulaTerms(enrichment)}${enrichment.explanation?`<p>${esc(enrichment.explanation)}</p>`:''}<code>${esc(enrichment.id)}</code></div>`}
function renderMath(){if(window.MathJax?.typesetPromise){window.MathJax.typesetPromise([document.getElementById('content')]).catch(err=>console.warn(err));}}
function inlineText(n,q){let text=n.text_render||n.text||'';let refs=(n.outgoing||[]).filter(r=>r.status==='resolved_internal'&&r.target_id&&Number.isInteger(r.source_start)&&Number.isInteger(r.source_end)).sort((a,b)=>a.source_start-b.source_start);let out='';let pos=0;for(const ref of refs){if(ref.source_start<pos||ref.source_end>text.length)continue;out+=highlighted(text.slice(pos,ref.source_start),q);out+=`<a class="inline-ref" href="#${cssId(ref.target_id)}" data-target="${esc(ref.target_id)}" title="${esc(ref.target_path||ref.target_id)}">${highlighted(text.slice(ref.source_start,ref.source_end),q)}</a>`;pos=ref.source_end;}out+=highlighted(text.slice(pos),q);return out}
function refsBlock(n){let outgoing=!IS_PROD&&n.outgoing.length?`<div class="ref-box"><h3>Outgoing References</h3>${n.outgoing.map(r=>refHtml(r,'out')).join('')}</div>`:(!IS_PROD?'<div class="ref-box"><h3>Outgoing References</h3><span class="pill">none</span></div>':'');let incoming=n.incoming.length?`<div class="ref-box"><h3>Incoming References</h3>${n.incoming.map(r=>refHtml(r,'in')).join('')}</div>`:(!IS_PROD?'<div class="ref-box"><h3>Incoming References</h3><span class="pill">none</span></div>':'');return outgoing||incoming?`<div class="refs">${outgoing}${incoming}</div>`:''}
function sourceButton(n){return (n.snippets||[]).length?`<button class="source-link" data-source="${esc(n.id)}">Show in PDF</button>`:`<span class="pill warn">no PDF anchor</span>`}
function renderContent(){const q=document.getElementById('search').value.trim().toLowerCase();let filtered=nodes.filter(n=>!currentFilter||currentFilter==='issues'&&n.issue_count>0);if(q){filtered=filtered.filter(n=>(n.id+' '+n.label+' '+(n.heading||'')+' '+(n.path_label||'')+' '+n.text+' '+(n.text_render||'')+' '+(n.formula_enrichments||[]).map(e=>e.markdown+' '+e.latex).join(' ')).toLowerCase().includes(q));}document.getElementById('content').innerHTML=filtered.map(n=>`<details class="node" id="${cssId(n.id)}" data-id="${esc(n.id)}" ${n.type==='article'||n.issue_count||n.formula_enrichments.length?'open':''}><summary><div class="node-title"><div><span class="eyebrow">${esc(n.type)} ${esc(n.label||'')}</span><h2>${highlighted(n.path_label||n.title||n.id,q)}</h2></div><div class="node-meta">${pill('p. '+(n.pages||[]).join(', '))}${pill('conf '+n.confidence)}${sourceButton(n)}${n.formula_enrichments.length?pill(n.formula_enrichments.length+' formula repairs','good'):''}${n.issue_count?pill(n.issue_count+' issues','warn'):''}</div></div></summary><div class="node-body">${n.formula_enrichments.length?`<section class="formula-box"><h3>LLM Formula Enrichment</h3>${n.formula_enrichments.map(enrichmentHtml).join('')}</section>`:''}<div class="node-text">${IS_PROD?inlineText(n,q):highlighted(n.text_render||n.text,q)}</div>${refsBlock(n)}</div></details>`).join('')||'<p>No matching nodes.</p>';bindRefs();renderMath();}
function bindRefs(){document.querySelectorAll('.ref-link,.inline-ref').forEach(btn=>btn.addEventListener('click',()=>{const target=btn.dataset.target;if(target){activateNode(target,true);}}));document.querySelectorAll('.source-link').forEach(btn=>btn.addEventListener('click',e=>{e.preventDefault();activateNode(btn.dataset.source,true);}));document.querySelectorAll('.node').forEach(el=>el.addEventListener('mouseenter',()=>showRelated(el.dataset.id)));}
function showRelated(id){const n=byId.get(id)||nodes.find(x=>cssId(x.id)===id)||previewMap[id];const panel=document.getElementById('related');if(!n){panel.innerHTML='<div class="empty">No related node.</div>';return;}let detail=byId.get(n.id)||n;let cards=[...(detail.outgoing||[]).slice(0,8).map(r=>r.target_id).filter(Boolean),...(detail.incoming||[]).slice(0,8).map(r=>r.source_node_id).filter(Boolean)];cards=[...new Set(cards)].map(id=>previewMap[id]).filter(Boolean);panel.innerHTML=`<div class="related-card"><span class="eyebrow">Selected</span><h3>${esc(n.path_label||n.title||n.label||n.id)}</h3><p>${esc((n.text||'').slice(0,240))}</p></div>`+cards.map(c=>`<div class="related-card"><h3>${esc(c.path_label||c.title)}</h3><p>${esc(c.text)}</p><button onclick="location.hash='${cssId(c.id)}'">Jump</button></div>`).join('');}
function activateNode(id,scroll){const n=byId.get(id);if(!n)return;document.querySelectorAll('.node.active').forEach(el=>el.classList.remove('active'));const el=document.getElementById(cssId(id));if(el){el.open=true;el.classList.add('active');if(scroll)el.scrollIntoView({block:'center',behavior:'smooth'});}showRelated(id);syncPdf(n);}
async function loadPdf(){const url=document.getElementById('pdfUrl').value.trim();const status=document.getElementById('pdfStatus');if(!url){status.textContent='Provide a PDF URL or relative path.';return;}if(!window.pdfjsLib){status.textContent='PDF.js failed to load from CDN.';return;}pdfjsLib.GlobalWorkerOptions.workerSrc='https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/build/pdf.worker.min.js';status.textContent='Loading PDF...';try{pdfDoc=await pdfjsLib.getDocument(url).promise;status.textContent=`Loaded PDF with ${pdfDoc.numPages} pages.`;if(activeSnippet)renderPdfSnippet(activeSnippet);}catch(err){status.textContent='Could not load PDF. Try serving this HTML and PDF from a local web server.';console.warn(err);}}
async function syncPdf(n){activeSnippet=(n.snippets||[])[0]||null;if(!activeSnippet){document.getElementById('pdfStatus').textContent='No geometry anchor for this node.';return;}document.getElementById('pdfStatus').textContent=`Node source: page ${activeSnippet.page_number}`;if(pdfDoc){await renderPdfSnippet(activeSnippet);}}
async function renderPdfSnippet(snippet){const page=await pdfDoc.getPage(snippet.page_number);const pane=document.getElementById('pdfPane');const baseViewport=page.getViewport({scale:1});pdfScale=Math.max(0.35,Math.min(2.2,(pane.clientWidth-28)/baseViewport.width));const viewport=page.getViewport({scale:pdfScale});const outputScale=window.devicePixelRatio||1;const canvas=document.createElement('canvas');const ctx=canvas.getContext('2d');canvas.width=Math.floor(viewport.width*outputScale);canvas.height=Math.floor(viewport.height*outputScale);canvas.style.width=Math.floor(viewport.width)+'px';canvas.style.height=Math.floor(viewport.height)+'px';const wrap=document.createElement('div');wrap.className='pdf-page';wrap.style.width=canvas.style.width;wrap.style.height=canvas.style.height;wrap.appendChild(canvas);pane.innerHTML='';pane.appendChild(wrap);await page.render({canvasContext:ctx,viewport,transform:outputScale!==1?[outputScale,0,0,outputScale,0,0]:null}).promise;drawHighlight(wrap,snippet);}
function drawHighlight(wrap,snippet){const pad=Number(snippet.highlight_padding_points||0);let [x0,y0,x1,y1]=snippet.bbox.map(Number);x0=Math.max(0,x0-pad);y0=Math.max(0,y0-pad);x1=Math.min(snippet.page_width,x1+pad);y1=Math.min(snippet.page_height,y1+pad);const box=document.createElement('div');box.className='pdf-highlight';box.style.left=(x0*pdfScale)+'px';box.style.top=(y0*pdfScale)+'px';box.style.width=((x1-x0)*pdfScale)+'px';box.style.height=((y1-y0)*pdfScale)+'px';wrap.appendChild(box);box.scrollIntoView({block:'center',inline:'center',behavior:'smooth'});}
function initPdfControls(){const input=document.getElementById('pdfUrl');input.value=DATA.pdf?.url||DATA.pdf?.path||'';document.getElementById('loadPdf').onclick=loadPdf;document.getElementById('toggleRelated').onclick=()=>document.getElementById('related').scrollIntoView({block:'start',behavior:'smooth'});if(input.value)loadPdf();}
document.getElementById('search').addEventListener('input',renderContent);document.getElementById('expandAll').onclick=()=>document.querySelectorAll('.node').forEach(n=>n.open=true);document.getElementById('showIssues').onclick=()=>{currentFilter='issues';renderContent()};document.getElementById('clearFilters').onclick=()=>{currentFilter='';document.getElementById('search').value='';renderContent()};window.addEventListener('hashchange',()=>{const id=[...byId.keys()].find(id=>location.hash==='#'+cssId(id));if(id)activateNode(id,false);});renderStats();renderToc();renderContent();initPdfControls();
""".replace("__IS_PROD__", "true" if mode == "prod" else "false")


def _viewer_css_v3() -> str:
    return r"""
.viewer-shell{display:grid;grid-template-columns:300px minmax(0,1fr);min-height:100vh}.sidebar{position:sticky;top:0;height:100vh;overflow:auto;padding:1.2rem;background:rgba(255,250,240,.86);backdrop-filter:blur(18px);border-right:1px solid var(--line)}.brand h1{margin:.25rem 0 0;font-family:Georgia,serif;font-size:2rem;line-height:1}.brand p{color:var(--muted);font-size:.92rem}.stats{display:grid;grid-template-columns:repeat(2,1fr);gap:.5rem;margin:1rem 0}.stat{border:1px solid var(--line);border-radius:18px;background:#fffaf0;padding:.65rem}.stat strong{display:block;font-size:1.1rem}.stat span{color:var(--muted);font-size:.7rem;text-transform:uppercase}.toc{display:flex;flex-direction:column;gap:.25rem}.toc a{display:block;text-decoration:none;color:var(--ink);border-radius:12px;padding:.42rem .55rem;font-size:.83rem}.toc a:hover,.toc a.active{background:#e4f0ef;color:var(--accent)}.toc .article{padding-left:1.25rem}.toc .annex{background:#fff2e8}.workbench{min-width:0;display:flex;flex-direction:column;height:100vh;overflow:hidden}.workbench-toolbar{display:flex;justify-content:space-between;gap:1rem;align-items:center;padding:.9rem 1rem;background:rgba(247,242,232,.9);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}.workbench-toolbar strong{font-family:Georgia,serif;font-size:1.05rem}.toolbar-actions{display:flex;flex-wrap:wrap;gap:.55rem}.review-layout{--pdf-width:56%;display:grid;grid-template-columns:minmax(460px,var(--pdf-width)) 10px minmax(360px,1fr);min-height:0;flex:1;overflow:hidden}.pdf-panel,.reader{min-width:0;overflow:auto}.pdf-panel{padding:1rem;background:linear-gradient(180deg,rgba(28,31,28,.96),rgba(41,33,27,.96));color:#fff6ea}.panel-head{display:flex;justify-content:space-between;gap:1rem;align-items:flex-start;margin-bottom:.75rem}.panel-head h2{margin:.15rem 0 0;font-family:Georgia,serif;font-size:1.55rem}.pdf-panel .eyebrow{color:#f0b47e}.pdf-panel .search{background:#fffaf0}.pdf-status{color:#eadbc6;font-size:.85rem;margin:.65rem 0}.pdf-pane{height:calc(100vh - 190px);overflow:auto;border:1px solid rgba(255,255,255,.18);border-radius:22px;background:#161310;padding:1rem}.pdf-page{position:relative;margin:0 auto;background:#fff;box-shadow:0 18px 46px rgba(0,0,0,.38)}.pdf-highlight{position:absolute;border:3px solid rgba(231,124,45,.98);background:rgba(231,124,45,.22);box-shadow:0 0 0 9999px rgba(25,18,12,.12);pointer-events:none}.split-handle{background:linear-gradient(180deg,#dbcbb2,#a9c7c3,#dbcbb2);cursor:col-resize;position:relative}.split-handle:after{content:"";position:absolute;top:50%;left:50%;width:4px;height:64px;border-radius:999px;background:rgba(23,32,25,.42);transform:translate(-50%,-50%)}.reader{padding:1rem 1.15rem 5rem;background:rgba(247,242,232,.54)}.content{display:flex;flex-direction:column;gap:.9rem}.node{border:1px solid var(--line);border-radius:24px;background:rgba(255,250,240,.94);box-shadow:0 12px 28px rgba(52,38,20,.08);overflow:hidden}.node.active{border-color:var(--accent);box-shadow:0 0 0 4px rgba(49,95,114,.14),0 12px 28px rgba(52,38,20,.08)}.node summary{cursor:pointer;list-style:none;padding:1rem 1.1rem}.node summary::-webkit-details-marker{display:none}.node-title{display:flex;flex-direction:column;gap:.75rem}.node-title h2{margin:.1rem 0;font-family:Georgia,serif;font-size:1.12rem}.node-meta{display:flex;flex-wrap:wrap;gap:.35rem}.node-body{padding:0 1.1rem 1rem;color:#2c342e;line-height:1.58}.node-text{white-space:pre-wrap;border-top:1px solid var(--line);padding-top:.9rem}.node-actions{display:flex;flex-wrap:wrap;gap:.4rem}.source-link{background:#e8f3f1;border-color:#bcd5d0}.inline-ref{color:var(--accent);font-weight:800;text-decoration:none;border-bottom:2px solid rgba(49,95,114,.3)}.refs{display:flex;flex-direction:column;gap:.65rem;margin-top:1rem}.ref-box{border:1px solid var(--line);border-radius:18px;background:#fffdf8;padding:.75rem}.ref-box h3{margin:.1rem 0 .55rem;font-size:.9rem}.ref-list{display:flex;flex-direction:column;gap:.45rem}.ref-link{display:grid;grid-template-columns:auto minmax(8rem,1fr) auto;align-items:center;gap:.55rem;width:100%;text-align:left;border-radius:14px;background:#fbf8ef;white-space:normal}.ref-link strong{font-weight:800}.ref-path{color:var(--muted);font-size:.78rem;text-align:right}.candidate-list{display:flex;flex-direction:column;gap:.3rem;margin:.2rem 0}.candidate-link{display:flex;justify-content:space-between;gap:.5rem;text-align:left;border-radius:12px;background:#fffaf0;white-space:normal}.empty{color:var(--muted);border:1px dashed var(--line);border-radius:18px;padding:1rem}@media(max-width:1200px){.viewer-shell{grid-template-columns:260px minmax(0,1fr)}.review-layout{grid-template-columns:minmax(380px,var(--pdf-width)) 10px minmax(320px,1fr)}}@media(max-width:900px){.viewer-shell{display:block}.sidebar{position:relative;height:auto}.workbench{height:auto;overflow:visible}.workbench-toolbar{position:sticky;top:0;z-index:5;align-items:flex-start;flex-direction:column}.review-layout{display:flex;flex-direction:column;overflow:visible}.split-handle{display:none}.pdf-panel,.reader{overflow:visible}.pdf-pane{height:75vh}.ref-link{grid-template-columns:1fr}.ref-path{text-align:left}}
"""


def _viewer_js_v3(mode: str) -> str:
    return r"""
const DATA=JSON.parse(document.getElementById('app-data').textContent);let nodes=DATA.nodes;let currentFilter='';const IS_PROD=__IS_PROD__;
const byId=new Map(nodes.map(n=>[n.id,n]));let pdfDoc=null;let activeSnippet=null;let pdfScale=1;
function esc(s){return String(s??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));}
function pill(text,cls=''){return `<span class="pill ${cls}">${esc(text)}</span>`}
function cssId(id){return 'n-'+id.replace(/[^a-zA-Z0-9_-]/g,'-')}
function highlighted(text,q){let t=esc(text);if(!q)return t;const safe=q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');return t.replace(new RegExp(safe,'ig'),m=>`<mark>${m}</mark>`)}
function renderStats(){const s=DATA.stats;document.getElementById('stats').innerHTML=`<div class="stat"><strong>${s.nodes}</strong><span>nodes</span></div><div class="stat"><strong>${s.references}</strong><span>refs</span></div><div class="stat"><strong>${s.snippets||0}</strong><span>anchors</span></div><div class="stat"><strong>${s.issues}</strong><span>issues</span></div>`}
function renderToc(){document.getElementById('toc').innerHTML=DATA.toc.map(n=>`<a href="#${cssId(n.id)}" class="${n.type}" data-id="${esc(n.id)}" title="${esc(n.path_label||n.id)}">${esc(n.title||n.label||n.id)} ${n.issue_count?`<span class="pill warn">${n.issue_count}</span>`:''}</a>`).join('')}
function candidateList(ref){let candidates=ref.target_candidates||[];if(!candidates.length||IS_PROD)return '';return `<div class="candidate-list">${candidates.map(c=>`<button class="candidate-link" data-target="${esc(c.id||'')}" ${c.id?'':'disabled'}><span>${esc(c.reason||'candidate')}</span><code>${esc(c.path||c.id)}</code></button>`).join('')}</div>`}
function refHtml(ref,direction){let target=direction==='in'?(ref.source_node_id||''):(ref.target_id||'');let cls=ref.status==='resolved_internal'?'good':(ref.status==='ambiguous'?'warn':'bad');let relation=direction==='in'?(ref.source_path||ref.source_node_id||''):(ref.target_path||ref.target_id||'');let arrow=direction==='in'?'from':'to';return `<button class="ref-link" data-target="${esc(target)}" data-ref="${esc(ref.id)}" ${target?'':'disabled'}>${pill(ref.status,cls)}<strong>${esc(ref.source_text||ref.id)}</strong><span class="ref-path">${esc(arrow)} ${esc(relation||'unresolved')}</span></button>${candidateList(ref)}`}
function formulaTerms(enrichment){let text=enrichment.markdown||'';let terms=text.replace(/\$\$[\s\S]*?\$\$/g,'').trim();return terms?`<div class="formula-terms">${esc(terms).replace(/\n/g,'<br>')}</div>`:''}
function enrichmentHtml(enrichment){let latex=enrichment.latex?`$$${enrichment.latex}$$`:enrichment.markdown||'';return `<div class="formula-enrichment"><div>${pill(enrichment.status||'candidate','good')} ${pill(enrichment.method||'llm')} ${pill('conf '+enrichment.confidence)}</div><div class="formula-math">${esc(latex)}</div>${formulaTerms(enrichment)}${enrichment.explanation?`<p>${esc(enrichment.explanation)}</p>`:''}<code>${esc(enrichment.id)}</code></div>`}
function renderMath(){if(window.MathJax?.typesetPromise){window.MathJax.typesetPromise([document.getElementById('content')]).catch(err=>console.warn(err));}}
function inlineText(n,q){let text=n.text_render||n.text||'';let refs=(n.outgoing||[]).filter(r=>r.status==='resolved_internal'&&r.target_id&&Number.isInteger(r.source_start)&&Number.isInteger(r.source_end)).sort((a,b)=>a.source_start-b.source_start);let out='';let pos=0;for(const ref of refs){if(ref.source_start<pos||ref.source_end>text.length)continue;out+=highlighted(text.slice(pos,ref.source_start),q);out+=`<a class="inline-ref" href="#${cssId(ref.target_id)}" data-target="${esc(ref.target_id)}" title="${esc(ref.target_path||ref.target_id)}">${highlighted(text.slice(ref.source_start,ref.source_end),q)}</a>`;pos=ref.source_end;}out+=highlighted(text.slice(pos),q);return out}
function refsBlock(n){let outgoing=n.outgoing.length?`<div class="ref-box"><h3>Outgoing References</h3><div class="ref-list">${n.outgoing.map(r=>refHtml(r,'out')).join('')}</div></div>`:(!IS_PROD?'<div class="ref-box"><h3>Outgoing References</h3><span class="pill">none</span></div>':'');let incoming=n.incoming.length?`<div class="ref-box"><h3>Incoming References</h3><div class="ref-list">${n.incoming.map(r=>refHtml(r,'in')).join('')}</div></div>`:(!IS_PROD?'<div class="ref-box"><h3>Incoming References</h3><span class="pill">none</span></div>':'');return outgoing||incoming?`<div class="refs">${outgoing}${incoming}</div>`:''}
function sourceButton(n){return (n.snippets||[]).length?`<button class="source-link" data-source="${esc(n.id)}">Show in PDF</button>`:`<span class="pill warn">no PDF anchor</span>`}
function renderContent(){const q=document.getElementById('search').value.trim().toLowerCase();let filtered=nodes.filter(n=>!currentFilter||currentFilter==='issues'&&n.issue_count>0);if(q){filtered=filtered.filter(n=>(n.id+' '+n.label+' '+(n.heading||'')+' '+(n.path_label||'')+' '+n.text+' '+(n.text_render||'')+' '+(n.formula_enrichments||[]).map(e=>e.markdown+' '+e.latex).join(' ')).toLowerCase().includes(q));}document.getElementById('content').innerHTML=filtered.map(n=>`<details class="node" id="${cssId(n.id)}" data-id="${esc(n.id)}" ${n.type==='article'||n.issue_count||n.formula_enrichments.length?'open':''}><summary><div class="node-title"><div><span class="eyebrow">${esc(n.type)} ${esc(n.label||'')}</span><h2>${highlighted(n.path_label||n.title||n.id,q)}</h2></div><div class="node-meta">${pill('p. '+(n.pages||[]).join(', '))}${pill('conf '+n.confidence)}${sourceButton(n)}${n.formula_enrichments.length?pill(n.formula_enrichments.length+' formula repairs','good'):''}${n.issue_count?pill(n.issue_count+' issues','warn'):''}</div></div></summary><div class="node-body">${n.formula_enrichments.length?`<section class="formula-box"><h3>LLM Formula Enrichment</h3>${n.formula_enrichments.map(enrichmentHtml).join('')}</section>`:''}<div class="node-text">${IS_PROD?inlineText(n,q):highlighted(n.text_render||n.text,q)}</div>${refsBlock(n)}</div></details>`).join('')||'<p>No matching nodes.</p>';bindRefs();renderMath();}
function bindRefs(){document.querySelectorAll('.ref-link,.inline-ref,.candidate-link').forEach(btn=>btn.addEventListener('click',e=>{const target=btn.dataset.target;if(target){e.preventDefault();activateNode(target,true);}}));document.querySelectorAll('.source-link').forEach(btn=>btn.addEventListener('click',e=>{e.preventDefault();activateNode(btn.dataset.source,true);}));}
function activateNode(id,scroll){const n=byId.get(id);if(!n)return;document.querySelectorAll('.node.active').forEach(el=>el.classList.remove('active'));const el=document.getElementById(cssId(id));if(el){el.open=true;el.classList.add('active');if(scroll)el.scrollIntoView({block:'center',behavior:'smooth'});}syncPdf(n);}
async function loadPdf(){const url=document.getElementById('pdfUrl').value.trim();const status=document.getElementById('pdfStatus');if(!url){status.textContent='Provide a PDF URL or relative path.';return;}if(!window.pdfjsLib){status.textContent='PDF.js failed to load from CDN.';return;}pdfjsLib.GlobalWorkerOptions.workerSrc='https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/build/pdf.worker.min.js';status.textContent='Loading PDF...';try{pdfDoc=await pdfjsLib.getDocument(url).promise;status.textContent=`Loaded PDF with ${pdfDoc.numPages} pages.`;if(activeSnippet)renderPdfSnippet(activeSnippet);}catch(err){status.textContent='Could not load PDF. Try serving this HTML and PDF from a local web server.';console.warn(err);}}
async function syncPdf(n){activeSnippet=(n.snippets||[])[0]||null;if(!activeSnippet){document.getElementById('pdfStatus').textContent='No geometry anchor for this node.';return;}document.getElementById('pdfStatus').textContent=`Node source: page ${activeSnippet.page_number}`;if(pdfDoc){await renderPdfSnippet(activeSnippet);}}
async function renderPdfSnippet(snippet){const page=await pdfDoc.getPage(snippet.page_number);const pane=document.getElementById('pdfPane');const baseViewport=page.getViewport({scale:1});pdfScale=Math.max(0.45,Math.min(2.8,(pane.clientWidth-34)/baseViewport.width));const viewport=page.getViewport({scale:pdfScale});const outputScale=window.devicePixelRatio||1;const canvas=document.createElement('canvas');const ctx=canvas.getContext('2d');canvas.width=Math.floor(viewport.width*outputScale);canvas.height=Math.floor(viewport.height*outputScale);canvas.style.width=Math.floor(viewport.width)+'px';canvas.style.height=Math.floor(viewport.height)+'px';const wrap=document.createElement('div');wrap.className='pdf-page';wrap.style.width=canvas.style.width;wrap.style.height=canvas.style.height;wrap.appendChild(canvas);pane.innerHTML='';pane.appendChild(wrap);await page.render({canvasContext:ctx,viewport,transform:outputScale!==1?[outputScale,0,0,outputScale,0,0]:null}).promise;drawHighlight(wrap,snippet);}
function drawHighlight(wrap,snippet){const pad=Number(snippet.highlight_padding_points||0);let [x0,y0,x1,y1]=snippet.bbox.map(Number);x0=Math.max(0,x0-pad);y0=Math.max(0,y0-pad);x1=Math.min(snippet.page_width,x1+pad);y1=Math.min(snippet.page_height,y1+pad);const box=document.createElement('div');box.className='pdf-highlight';box.style.left=(x0*pdfScale)+'px';box.style.top=(y0*pdfScale)+'px';box.style.width=((x1-x0)*pdfScale)+'px';box.style.height=((y1-y0)*pdfScale)+'px';wrap.appendChild(box);box.scrollIntoView({block:'center',inline:'center',behavior:'smooth'});}
function initPdfControls(){const input=document.getElementById('pdfUrl');input.value=DATA.pdf?.url||DATA.pdf?.path||'';document.getElementById('loadPdf').onclick=loadPdf;if(input.value)loadPdf();}
function initSplitter(){const layout=document.getElementById('reviewLayout');const handle=document.getElementById('splitHandle');let dragging=false;handle.addEventListener('pointerdown',e=>{dragging=true;handle.setPointerCapture(e.pointerId);document.body.style.cursor='col-resize';});handle.addEventListener('pointermove',e=>{if(!dragging)return;const rect=layout.getBoundingClientRect();const pct=Math.max(42,Math.min(72,((e.clientX-rect.left)/rect.width)*100));layout.style.setProperty('--pdf-width',pct+'%');if(activeSnippet&&pdfDoc)renderPdfSnippet(activeSnippet);});handle.addEventListener('pointerup',()=>{dragging=false;document.body.style.cursor='';});}
document.getElementById('search').addEventListener('input',renderContent);document.getElementById('expandAll').onclick=()=>document.querySelectorAll('.node').forEach(n=>n.open=true);document.getElementById('showIssues').onclick=()=>{currentFilter='issues';renderContent()};document.getElementById('clearFilters').onclick=()=>{currentFilter='';document.getElementById('search').value='';renderContent()};window.addEventListener('hashchange',()=>{const id=[...byId.keys()].find(id=>location.hash==='#'+cssId(id));if(id)activateNode(id,false);});renderStats();renderToc();renderContent();initPdfControls();initSplitter();
""".replace("__IS_PROD__", "true" if mode == "prod" else "false")


def _review_js() -> str:
    return r"""
const DATA=JSON.parse(document.getElementById('app-data').textContent);let rows=DATA.rows;
function esc(s){return String(s??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));}
function pill(text,cls=''){return `<span class="pill ${cls}">${esc(text)}</span>`}
function sevCls(s){return s==='critical'||s==='error'?'bad':s==='warning'?'warn':'good'}
function renderSummary(){const s=DATA.stats;document.getElementById('summary').innerHTML=`<div class="summary-card"><strong>${s.totalIssues}</strong><span>total issues</span></div><div class="summary-card"><strong>${s.shownIssues}</strong><span>shown</span></div><div class="summary-card"><strong>${s.severity.warning||0}</strong><span>warnings</span></div><div class="summary-card"><strong>${s.severity.info||0}</strong><span>info</span></div>`}
function initFilters(){const sev=[...new Set(rows.map(r=>r.severity).filter(Boolean))];const type=[...new Set(rows.map(r=>r.type).filter(Boolean))].sort();document.getElementById('severityFilter').innerHTML='<option value="">All severities</option>'+sev.map(v=>`<option>${esc(v)}</option>`).join('');document.getElementById('typeFilter').innerHTML='<option value="">All issue types</option>'+type.map(v=>`<option>${esc(v)}</option>`).join('')}
function render(){const q=document.getElementById('issueSearch').value.toLowerCase();const sev=document.getElementById('severityFilter').value;const type=document.getElementById('typeFilter').value;let out=rows.filter(r=>(!sev||r.severity===sev)&&(!type||r.type===type));if(q){out=out.filter(r=>JSON.stringify(r).toLowerCase().includes(q));}document.getElementById('issues').innerHTML=out.map(r=>`<article class="issue"><div class="issue-head"><div><span class="eyebrow">${esc(r.type)}</span><h2>${esc(r.description)}</h2></div><div>${pill(r.severity,sevCls(r.severity))} ${pill(r.status)}</div></div><div class="issue-grid"><div class="field"><span>Page</span><code>${esc(r.source_page||'')}</code></div><div class="field"><span>Node</span><code>${esc(r.node_label||r.node_id||'')}</code></div><div class="field"><span>Reference / Entity</span><code>${esc(r.reference_text||r.reference_id||r.entity_id||'')}</code></div></div><div class="question"><strong>Review request:</strong> ${esc(r.review_question)}</div><details><summary>Evidence</summary><pre class="evidence">${esc(JSON.stringify(r.evidence,null,2))}</pre></details><p><code>${esc(r.id)}</code></p></article>`).join('')||'<p>No issues match the filters.</p>'}
['issueSearch','severityFilter','typeFilter'].forEach(id=>document.getElementById(id).addEventListener('input',render));renderSummary();initFilters();render();
"""
