from __future__ import annotations

import html
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from clean_parse_frtb.io_utils import ensure_dir, read_json, read_jsonl


def build_viewer(output: Path, destination: Path | None = None) -> Path:
    destination = destination or output / "apps" / "interactive-viewer.html"
    ensure_dir(destination.parent)
    nodes = read_jsonl(output / "nodes.jsonl")
    references = read_jsonl(output / "references.jsonl")
    issues = read_jsonl(output / "issues.jsonl")
    document = read_json(output / "document.json") if (output / "document.json").exists() else {}
    payload = _viewer_payload(nodes, references, issues, document)
    destination.write_text(_viewer_html(payload), encoding="utf-8")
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
    document = read_json(output / "document.json") if (output / "document.json").exists() else {}
    payload = _review_payload(issues, nodes, references, document, limit)
    destination.write_text(_review_html(payload), encoding="utf-8")
    return destination


def _viewer_payload(
    nodes: list[dict[str, Any]],
    references: list[dict[str, Any]],
    issues: list[dict[str, Any]],
    document: dict[str, Any],
) -> dict[str, Any]:
    node_by_id = {node["id"]: node for node in nodes}
    refs_by_source: dict[str, list[dict[str, Any]]] = defaultdict(list)
    refs_by_target: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ref in references:
        refs_by_source[ref["source_node_id"]].append(ref)
        if ref.get("target_id"):
            refs_by_target[ref["target_id"]].append(ref)
    issue_count_by_node: Counter[str] = Counter(
        issue.get("node_id") for issue in issues if issue.get("node_id")
    )
    toc_nodes = [
        _viewer_node_summary(node, issue_count_by_node.get(node["id"], 0))
        for node in nodes
        if node["type"] in {"part", "title", "chapter", "section", "subsection", "article", "annex"}
    ]
    content_nodes = [
        _viewer_node_detail(
            node,
            refs_by_source.get(node["id"], []),
            refs_by_target.get(node["id"], []),
            issue_count_by_node.get(node["id"], 0),
        )
        for node in nodes
        if node["type"] != "document"
    ]
    return {
        "document": document,
        "toc": toc_nodes,
        "nodes": content_nodes,
        "nodeById": {node_id: _preview_node(node) for node_id, node in node_by_id.items()},
        "stats": {
            "nodes": len(nodes),
            "references": len(references),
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
) -> dict[str, Any]:
    node_by_id = {node["id"]: node for node in nodes}
    ref_by_id = {ref["id"]: ref for ref in references}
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


def _viewer_node_summary(node: dict[str, Any], issue_count: int) -> dict[str, Any]:
    return {
        "id": node["id"],
        "type": node["type"],
        "label": node.get("label"),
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
    issue_count: int,
) -> dict[str, Any]:
    return {
        "id": node["id"],
        "type": node["type"],
        "label": node.get("label"),
        "heading": node.get("heading"),
        "order": node.get("order"),
        "parent_id": node.get("parent_id"),
        "child_ids": node.get("child_ids", []),
        "text": node.get("text_clean") or node.get("text_original") or "",
        "pages": node.get("source", {}).get("pages", []),
        "source_markdown": node.get("source", {}).get("source_markdown", []),
        "confidence": node.get("confidence"),
        "issue_count": issue_count,
        "outgoing": [_reference_summary(ref) for ref in outgoing[:50]],
        "incoming": [_reference_summary(ref) for ref in incoming[:50]],
    }


def _preview_node(node: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": node["id"],
        "type": node["type"],
        "title": _node_title(node),
        "text": (node.get("text_clean") or node.get("text_original") or "")[:450],
        "pages": node.get("source", {}).get("pages", []),
    }


def _reference_summary(ref: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": ref.get("id"),
        "source_node_id": ref.get("source_node_id"),
        "source_text": ref.get("source_text"),
        "status": ref.get("status"),
        "target_id": ref.get("target_id"),
        "target_candidates": ref.get("target_candidates", [])[:5],
        "confidence": ref.get("confidence"),
    }


def _node_title(node: dict[str, Any] | None) -> str:
    if not node:
        return ""
    return " ".join(str(part) for part in [node.get("label"), node.get("heading")] if part)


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


def _viewer_html(payload: dict[str, Any]) -> str:
    title = html.escape(
        payload.get("document", {}).get("document_id", "EU FRTB Rules Interactive Viewer")
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} Viewer</title>
  <style>{_shared_css()}{_viewer_css()}</style>
</head>
<body>
{_json_script(payload)}
<div class="viewer-shell">
  <aside class="sidebar">
    <div class="brand">
      <span class="eyebrow">Consolidated Regulation</span>
      <h1>EU FRTB Rules</h1>
      <p>Interactive dev viewer with hierarchy, references, search, and provenance.</p>
    </div>
    <input id="search" class="search" type="search" placeholder="Search articles, text, IDs...">
    <div class="stats" id="stats"></div>
    <nav id="toc" class="toc"></nav>
  </aside>
  <main class="reader">
    <div class="reader-toolbar">
      <button id="expandAll">Expand Articles</button>
      <button id="showIssues">Nodes With Issues</button>
      <button id="clearFilters">Clear</button>
    </div>
    <section id="content" class="content"></section>
  </main>
  <aside class="relation-panel">
    <h2>Related Clauses</h2>
    <div id="related" class="related empty">Select a node or reference.</div>
  </aside>
</div>
<div id="preview" class="preview" hidden></div>
<script>{_viewer_js()}</script>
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
"""


def _viewer_css() -> str:
    return r"""
.viewer-shell{display:grid;grid-template-columns:330px minmax(0,1fr)320px;min-height:100vh}.sidebar,.relation-panel{position:sticky;top:0;height:100vh;overflow:auto;padding:1.2rem;background:rgba(255,250,240,.82);backdrop-filter:blur(18px);border-right:1px solid var(--line)}.relation-panel{border-right:0;border-left:1px solid var(--line)}.brand h1{margin:.25rem 0 0;font-family:Georgia,serif;font-size:2rem;line-height:1}.brand p{color:var(--muted);font-size:.92rem}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:.5rem;margin:1rem 0}.stat{border:1px solid var(--line);border-radius:18px;background:#fffaf0;padding:.65rem}.stat strong{display:block;font-size:1.1rem}.stat span{color:var(--muted);font-size:.7rem;text-transform:uppercase}.toc{display:flex;flex-direction:column;gap:.25rem}.toc a{display:block;text-decoration:none;color:var(--ink);border-radius:12px;padding:.42rem .55rem;font-size:.83rem}.toc a:hover,.toc a.active{background:#e4f0ef;color:var(--accent)}.toc .article{padding-left:1.25rem}.toc .annex{background:#fff2e8}.reader{padding:1.4rem 2rem 5rem;min-width:0}.reader-toolbar{position:sticky;top:0;z-index:3;display:flex;gap:.6rem;padding:.7rem;margin:-1.4rem -2rem 1rem;background:rgba(247,242,232,.88);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}.content{display:flex;flex-direction:column;gap:.8rem}.node{border:1px solid var(--line);border-radius:22px;background:rgba(255,250,240,.9);box-shadow:0 12px 28px rgba(52,38,20,.08);overflow:hidden}.node summary{cursor:pointer;list-style:none;padding:1rem 1.1rem}.node summary::-webkit-details-marker{display:none}.node-title{display:flex;align-items:flex-start;justify-content:space-between;gap:1rem}.node-title h2{margin:.1rem 0;font-family:Georgia,serif;font-size:1.12rem}.node-meta{display:flex;flex-wrap:wrap;gap:.35rem}.node-body{padding:0 1.1rem 1rem;color:#2c342e;line-height:1.58}.node-text{white-space:pre-wrap}.refs{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;margin-top:1rem}.ref-box{border:1px solid var(--line);border-radius:16px;padding:.75rem;background:#fffdf8}.ref-box h3{margin:0 0 .5rem;font-size:.78rem;color:var(--muted);text-transform:uppercase;letter-spacing:.08em}.ref-link{display:block;border:0;background:transparent;text-align:left;padding:.35rem 0;color:var(--accent);cursor:pointer}.related.empty{color:var(--muted)}.related-card{border:1px solid var(--line);border-radius:18px;background:#fffdf8;padding:.85rem;margin-bottom:.7rem}.related-card h3{margin:.1rem 0;font-size:1rem}.related-card p{color:var(--muted);font-size:.86rem}.preview{position:fixed;z-index:20;max-width:420px;background:#172019;color:#fff;border-radius:18px;padding:1rem;box-shadow:var(--shadow);font-size:.9rem}.preview .muted{color:#c7d1ca}@media(max-width:1100px){.viewer-shell{grid-template-columns:280px 1fr}.relation-panel{display:none}}@media(max-width:760px){.viewer-shell{display:block}.sidebar{position:relative;height:auto}.reader{padding:1rem}.reader-toolbar{margin:-1rem -1rem 1rem;overflow:auto}.refs{grid-template-columns:1fr}}
"""


def _review_css() -> str:
    return r"""
.report-shell{max-width:1180px;margin:0 auto;padding:2rem 1rem 5rem}.report-hero{border:1px solid var(--line);border-radius:34px;background:rgba(255,250,240,.88);box-shadow:var(--shadow);padding:2rem;margin-bottom:1rem}.report-hero h1{font-family:Georgia,serif;font-size:clamp(2.2rem,5vw,4.8rem);line-height:.95;margin:.3rem 0}.report-hero p{color:var(--muted);font-size:1.1rem}.summary-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:.8rem;margin-top:1.3rem}.summary-card{border:1px solid var(--line);border-radius:22px;background:#fffdf8;padding:1rem}.summary-card strong{display:block;font-size:1.7rem}.summary-card span{color:var(--muted);font-size:.78rem;text-transform:uppercase}.filters{display:grid;grid-template-columns:1fr 220px 260px;gap:.75rem;margin:1rem 0;position:sticky;top:0;z-index:2;background:rgba(247,242,232,.88);backdrop-filter:blur(12px);padding:.8rem;border:1px solid var(--line);border-radius:24px}.filters select{border:1px solid var(--line);border-radius:16px;background:#fffdf8;padding:.8rem}.issue-list{display:flex;flex-direction:column;gap:.8rem}.issue{border:1px solid var(--line);border-radius:24px;background:rgba(255,250,240,.92);padding:1rem;box-shadow:0 10px 24px rgba(52,38,20,.07)}.issue-head{display:flex;justify-content:space-between;gap:1rem;align-items:flex-start}.issue h2{font-size:1.05rem;margin:.25rem 0}.issue p{color:#2f3932;line-height:1.45}.issue-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:.6rem;margin:.8rem 0}.field{border:1px solid var(--line);border-radius:16px;background:#fffdf8;padding:.65rem;min-width:0}.field span{display:block;color:var(--muted);font-size:.72rem;text-transform:uppercase}.field code{word-break:break-all}.question{border-left:4px solid var(--accent);background:#edf5f3;border-radius:14px;padding:.75rem;margin-top:.8rem}.evidence{white-space:pre-wrap;max-height:180px;overflow:auto;background:#172019;color:#f9f4ea;border-radius:14px;padding:.8rem}@media(max-width:850px){.summary-grid,.filters,.issue-grid{grid-template-columns:1fr}.filters{position:relative}}
"""


def _viewer_js() -> str:
    return r"""
const DATA=JSON.parse(document.getElementById('app-data').textContent);let nodes=DATA.nodes;let currentFilter='';
const byId=new Map(nodes.map(n=>[n.id,n]));const previewMap=DATA.nodeById;
function esc(s){return String(s??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));}
function pill(text,cls=''){return `<span class="pill ${cls}">${esc(text)}</span>`}
function renderStats(){const s=DATA.stats;document.getElementById('stats').innerHTML=`<div class="stat"><strong>${s.nodes}</strong><span>nodes</span></div><div class="stat"><strong>${s.references}</strong><span>refs</span></div><div class="stat"><strong>${s.issues}</strong><span>issues</span></div>`}
function renderToc(){document.getElementById('toc').innerHTML=DATA.toc.map(n=>`<a href="#${cssId(n.id)}" class="${n.type}" data-id="${esc(n.id)}">${esc(n.label||n.id)} ${n.issue_count?`<span class="pill warn">${n.issue_count}</span>`:''}</a>`).join('')}
function cssId(id){return 'n-'+id.replace(/[^a-zA-Z0-9_-]/g,'-')}
function highlighted(text,q){let t=esc(text);if(!q)return t;const safe=q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');return t.replace(new RegExp(safe,'ig'),m=>`<mark>${m}</mark>`)}
function refHtml(ref){let cls=ref.status==='resolved_internal'?'good':(ref.status==='ambiguous'?'warn':'bad');let target=ref.target_id||((ref.target_candidates||[])[0]?.id)||'';return `<button class="ref-link" data-target="${esc(target)}" data-ref="${esc(ref.id)}">${pill(ref.status,cls)} ${esc(ref.source_text)} ${target?`→ ${esc(previewMap[target]?.title||target)}`:''}</button>`}
function renderContent(){const q=document.getElementById('search').value.trim().toLowerCase();let filtered=nodes.filter(n=>!currentFilter||currentFilter==='issues'&&n.issue_count>0);if(q){filtered=filtered.filter(n=>(n.id+' '+n.label+' '+(n.heading||'')+' '+n.text).toLowerCase().includes(q));}document.getElementById('content').innerHTML=filtered.map(n=>`<details class="node" id="${cssId(n.id)}" data-id="${esc(n.id)}" ${n.type==='article'||n.issue_count?'open':''}><summary><div class="node-title"><div><span class="eyebrow">${esc(n.type)}</span><h2>${highlighted((n.label||'')+(n.heading?' · '+n.heading:''),q)}</h2></div><div class="node-meta">${pill('p. '+(n.pages||[]).join(', '))}${pill('conf '+n.confidence)}${n.issue_count?pill(n.issue_count+' issues','warn'):''}</div></div></summary><div class="node-body"><div class="node-text">${highlighted(n.text,q)}</div><div class="refs"><div class="ref-box"><h3>Outgoing References</h3>${n.outgoing.length?n.outgoing.map(refHtml).join(''):'<span class="pill">none</span>'}</div><div class="ref-box"><h3>Incoming References</h3>${n.incoming.length?n.incoming.map(refHtml).join(''):'<span class="pill">none</span>'}</div></div></div></details>`).join('')||'<p>No matching nodes.</p>';bindRefs();}
function bindRefs(){document.querySelectorAll('.ref-link').forEach(btn=>btn.addEventListener('click',()=>{const target=btn.dataset.target;if(target){location.hash=cssId(target);showRelated(target);}}));document.querySelectorAll('.node').forEach(el=>el.addEventListener('mouseenter',()=>showRelated(el.dataset.id)));}
function showRelated(id){const n=byId.get(id)||nodes.find(x=>cssId(x.id)===id)||previewMap[id];const panel=document.getElementById('related');if(!n){panel.innerHTML='<div class="empty">No related node.</div>';return;}let detail=byId.get(n.id)||n;let cards=[...(detail.outgoing||[]).slice(0,8).map(r=>r.target_id||r.target_candidates?.[0]?.id).filter(Boolean),...(detail.incoming||[]).slice(0,8).map(r=>r.source_node_id).filter(Boolean)];cards=[...new Set(cards)].map(id=>previewMap[id]).filter(Boolean);panel.innerHTML=`<div class="related-card"><span class="eyebrow">Selected</span><h3>${esc(n.title||n.label||n.id)}</h3><p>${esc((n.text||'').slice(0,240))}</p></div>`+cards.map(c=>`<div class="related-card"><h3>${esc(c.title)}</h3><p>${esc(c.text)}</p><button onclick="location.hash='${cssId(c.id)}'">Jump</button></div>`).join('');}
document.getElementById('search').addEventListener('input',renderContent);document.getElementById('expandAll').onclick=()=>document.querySelectorAll('.node').forEach(n=>n.open=true);document.getElementById('showIssues').onclick=()=>{currentFilter='issues';renderContent()};document.getElementById('clearFilters').onclick=()=>{currentFilter='';document.getElementById('search').value='';renderContent()};renderStats();renderToc();renderContent();
"""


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
