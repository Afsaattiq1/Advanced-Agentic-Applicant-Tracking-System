import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "report_assets"
ASSETS.mkdir(parents=True, exist_ok=True)

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def render_svg_to_png(name: str, svg_body: str, width: int = 1200, height: int = 700) -> Path:
    html_path = ASSETS / f"{name}.html"
    png_path = ASSETS / f"{name}.png"
    html = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8"/>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ width: {width}px; height: {height}px; background: #ffffff; display: flex; align-items: center; justify-content: center; font-family: 'Segoe UI', Arial, sans-serif; }}
</style>
</head>
<body>
{svg_body}
</body>
</html>"""
    html_path.write_text(html, encoding="utf-8")
    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            f"--window-size={width},{height}",
            f"--screenshot={png_path}",
            html_path.as_uri(),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    html_path.unlink(missing_ok=True)
    return png_path


def capture_live_url(name: str, url: str, width: int = 1280, height: int = 800) -> Path | None:
    png_path = ASSETS / f"{name}.png"
    try:
        subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--virtual-time-budget=3500",
                f"--window-size={width},{height}",
                f"--screenshot={png_path}",
                url,
            ],
            check=True,
            timeout=20,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return png_path if png_path.exists() else None
    except Exception:
        return None


def main() -> None:
    # 1. System Architecture Diagram
    render_svg_to_png(
        "fig_1_system_architecture",
        """<svg width="1160" height="660" viewBox="0 0 1160 660" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <marker id="arr" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#334155"/></marker>
          </defs>
          <rect x="10" y="10" width="1140" height="640" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
          <text x="580" y="42" text-anchor="middle" font-size="20" font-weight="bold" fill="#0F172A">Indigo ATS — Layered Modular Monolith Architecture</text>

          <!-- Frontend -->
          <rect x="60" y="65" width="1040" height="90" rx="10" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/>
          <text x="580" y="92" text-anchor="middle" font-size="16" font-weight="bold" fill="#3730A3">React 18 + TypeScript + Vite Frontend (Port 5173)</text>
          <text x="580" y="118" text-anchor="middle" font-size="13" fill="#334155">Welcome Carousel · Auth/RBAC · Dashboard · Jobs &amp; JD Analyzer · Upload &amp; Processing · Ranked Shortlist · Explanation Drawer · Approval Center · Model Registry · Evaluation</text>
          <text x="580" y="138" text-anchor="middle" font-size="12" fill="#4F46E5">Tailwind CSS · Framer Motion · TanStack Query · Zustand · Axios (/api/v1 + Bearer JWT)</text>

          <line x1="580" y1="155" x2="580" y2="190" stroke="#334155" stroke-width="2.5" marker-end="url(#arr)"/>

          <!-- Backend API -->
          <rect x="60" y="195" width="1040" height="110" rx="10" fill="#ECFEFF" stroke="#0D9488" stroke-width="2"/>
          <text x="580" y="222" text-anchor="middle" font-size="16" font-weight="bold" fill="#115E59">FastAPI REST Application (/api/v1, OpenAPI 3.1.0, Port 8000)</text>
          <rect x="85" y="238" width="165" height="50" rx="6" fill="#FFFFFF" stroke="#0D9488"/><text x="167" y="268" text-anchor="middle" font-size="12" font-weight="bold" fill="#0F172A">Auth / RBAC</text>
          <rect x="265" y="238" width="165" height="50" rx="6" fill="#FFFFFF" stroke="#0D9488"/><text x="347" y="268" text-anchor="middle" font-size="12" font-weight="bold" fill="#0F172A">Jobs &amp; Resumes</text>
          <rect x="445" y="238" width="180" height="50" rx="6" fill="#FFFFFF" stroke="#0D9488"/><text x="535" y="268" text-anchor="middle" font-size="12" font-weight="bold" fill="#0F172A">Async Rankings (202)</text>
          <rect x="640" y="238" width="175" height="50" rx="6" fill="#FFFFFF" stroke="#0D9488"/><text x="727" y="268" text-anchor="middle" font-size="12" font-weight="bold" fill="#0F172A">Approval Center</text>
          <rect x="830" y="238" width="245" height="50" rx="6" fill="#FFFFFF" stroke="#0D9488"/><text x="952" y="268" text-anchor="middle" font-size="12" font-weight="bold" fill="#0F172A">Model Registry · Audit · Erasure</text>

          <line x1="580" y1="305" x2="580" y2="340" stroke="#334155" stroke-width="2.5" marker-end="url(#arr)"/>

          <!-- Agent Orchestrator + AI Engine -->
          <rect x="60" y="345" width="1040" height="145" rx="10" fill="#F5F3FF" stroke="#7C3AED" stroke-width="2"/>
          <text x="580" y="372" text-anchor="middle" font-size="16" font-weight="bold" fill="#5B21B6">6-Agent Explicit State Machine (agents/) + AI/IR Engine (ai_engine/)</text>
          <rect x="85" y="390" width="150" height="75" rx="6" fill="#FFFFFF" stroke="#7C3AED"/><text x="160" y="422" text-anchor="middle" font-size="12" font-weight="bold">PlannerAgent</text><text x="160" y="442" text-anchor="middle" font-size="11" fill="#475569">Workflow Plan</text>
          <rect x="250" y="390" width="155" height="75" rx="6" fill="#FFFFFF" stroke="#7C3AED"/><text x="327" y="422" text-anchor="middle" font-size="12" font-weight="bold">JobAnalyzerAgent</text><text x="327" y="442" text-anchor="middle" font-size="11" fill="#475569">Must-Have/Pref</text>
          <rect x="420" y="390" width="165" height="75" rx="6" fill="#FFFFFF" stroke="#7C3AED"/><text x="502" y="422" text-anchor="middle" font-size="12" font-weight="bold">ResumeExtractor</text><text x="502" y="442" text-anchor="middle" font-size="11" fill="#475569">PDF/DOCX/OCR+ESCO</text>
          <rect x="600" y="390" width="155" height="75" rx="6" fill="#FFFFFF" stroke="#7C3AED"/><text x="677" y="422" text-anchor="middle" font-size="12" font-weight="bold">RetrievalAgent</text><text x="677" y="442" text-anchor="middle" font-size="11" fill="#475569">BM25 + Dense + RRF</text>
          <rect x="770" y="390" width="150" height="75" rx="6" fill="#FFFFFF" stroke="#7C3AED"/><text x="845" y="422" text-anchor="middle" font-size="12" font-weight="bold">RankingAgent</text><text x="845" y="442" text-anchor="middle" font-size="11" fill="#475569">Rerank + Subscores</text>
          <rect x="935" y="390" width="145" height="75" rx="6" fill="#FFF1F2" stroke="#E11D48"/><text x="1007" y="422" text-anchor="middle" font-size="12" font-weight="bold" fill="#9F1239">CriticCompliance</text><text x="1007" y="442" text-anchor="middle" font-size="11" fill="#9F1239">Evidence &amp; Bias Gate</text>

          <line x1="580" y1="490" x2="580" y2="525" stroke="#334155" stroke-width="2.5" marker-end="url(#arr)"/>

          <!-- Data Layer -->
          <rect x="60" y="530" width="1040" height="95" rx="10" fill="#F1F5F9" stroke="#475569" stroke-width="2"/>
          <text x="580" y="556" text-anchor="middle" font-size="16" font-weight="bold" fill="#0F172A">Data, Vector &amp; Governance Layer</text>
          <text x="580" y="584" text-anchor="middle" font-size="13" fill="#334155">SQLite (Local) / PostgreSQL 16 + pgvector (Docker) · SHA-256 Protected Resume Storage (storage/resumes/)</text>
          <text x="580" y="606" text-anchor="middle" font-size="12" fill="#475569">22 Relational Tables · Model Registry &amp; Cards · Checkpoints · Sanitized Agent Traces · Append-Only Audit Logs</text>
        </svg>""",
        1160,
        660,
    )

    # 2. Complete Project Workflow Flowchart (Standard Symbols)
    render_svg_to_png(
        "fig_2_complete_workflow",
        """<svg width="1160" height="680" viewBox="0 0 1160 680" xmlns="http://www.w3.org/2000/svg">
          <defs><marker id="a2" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#1E293B"/></marker></defs>
          <rect x="10" y="10" width="1140" height="660" rx="12" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>
          <text x="580" y="40" text-anchor="middle" font-size="18" font-weight="bold" fill="#0F172A">Complete End-to-End Indigo ATS Recruitment Flowchart</text>

          <!-- Row 1 -->
          <ellipse cx="110" cy="110" rx="70" ry="28" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/><text x="110" y="115" text-anchor="middle" font-size="13" font-weight="bold">START</text>
          <line x1="180" y1="110" x2="230" y2="110" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <rect x="235" y="80" width="170" height="60" rx="6" fill="#F8FAFC" stroke="#334155" stroke-width="2"/><text x="320" y="106" text-anchor="middle" font-size="12" font-weight="bold">Welcome &amp; Sign In</text><text x="320" y="124" text-anchor="middle" font-size="11" fill="#475569">JWT + RBAC Check</text>
          <line x1="405" y1="110" x2="455" y2="110" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <polygon points="480,80 650,80 630,140 460,140" fill="#ECFEFF" stroke="#0D9488" stroke-width="2"/><text x="555" y="106" text-anchor="middle" font-size="12" font-weight="bold">Create Job &amp; Input JD</text><text x="555" y="124" text-anchor="middle" font-size="11" fill="#475569">Text or PDF/DOCX</text>
          <line x1="640" y1="110" x2="695" y2="110" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <rect x="700" y="80" width="185" height="60" rx="6" fill="#F5F3FF" stroke="#7C3AED" stroke-width="2"/><text x="792" y="106" text-anchor="middle" font-size="12" font-weight="bold">JobAnalyzerAgent</text><text x="792" y="124" text-anchor="middle" font-size="11" fill="#475569">Extract Must-Have/Pref</text>
          <line x1="885" y1="110" x2="935" y2="110" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <polygon points="1030,68 1120,110 1030,152 940,110" fill="#FEF3C7" stroke="#D97706" stroke-width="2"/><text x="1030" y="106" text-anchor="middle" font-size="11" font-weight="bold">Recruiter</text><text x="1030" y="121" text-anchor="middle" font-size="11" font-weight="bold">Confirmed?</text>

          <line x1="1030" y1="152" x2="1030" y2="225" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <text x="1045" y="192" font-size="11" font-weight="bold" fill="#16A34A">YES</text>

          <!-- Row 2 (right to left) -->
          <polygon points="945,230 1125,230 1105,290 925,290" fill="#ECFEFF" stroke="#0D9488" stroke-width="2"/><text x="1025" y="256" text-anchor="middle" font-size="12" font-weight="bold">Upload Resumes</text><text x="1025" y="274" text-anchor="middle" font-size="11" fill="#475569">PDF / DOCX (≤10MB)</text>
          <line x1="935" y1="260" x2="880" y2="260" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <rect x="670" y="230" width="205" height="60" rx="6" fill="#F8FAFC" stroke="#334155" stroke-width="2"/><text x="772" y="256" text-anchor="middle" font-size="12" font-weight="bold">Parse, OCR &amp; Normalize</text><text x="772" y="274" text-anchor="middle" font-size="11" fill="#475569">Spans + ESCO + BGE-M3</text>
          <line x1="670" y1="260" x2="615" y2="260" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <rect x="405" y="230" width="205" height="60" rx="6" fill="#F5F3FF" stroke="#7C3AED" stroke-width="2"/><text x="507" y="256" text-anchor="middle" font-size="12" font-weight="bold">Async Ranking Run (202)</text><text x="507" y="274" text-anchor="middle" font-size="11" fill="#475569">BM25 + Dense + RRF</text>
          <line x1="405" y1="260" x2="350" y2="260" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <rect x="130" y="230" width="215" height="60" rx="6" fill="#F5F3FF" stroke="#7C3AED" stroke-width="2"/><text x="237" y="256" text-anchor="middle" font-size="12" font-weight="bold">Cross-Encoder &amp; Scorer</text><text x="237" y="274" text-anchor="middle" font-size="11" fill="#475569">Top-50 + Subscores</text>

          <line x1="237" y1="290" x2="237" y2="365" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>

          <!-- Row 3 (left to right) -->
          <polygon points="237,370 347,412 237,454 127,412" fill="#FEF3C7" stroke="#D97706" stroke-width="2"/><text x="237" y="408" text-anchor="middle" font-size="11" font-weight="bold">Critic Gate</text><text x="237" y="423" text-anchor="middle" font-size="11" font-weight="bold">Passed?</text>
          <line x1="347" y1="412" x2="415" y2="412" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <text x="372" y="402" font-size="11" font-weight="bold" fill="#16A34A">YES</text>

          <polygon points="435,382 645,382 625,442 415,442" fill="#ECFEFF" stroke="#0D9488" stroke-width="2"/><text x="530" y="408" text-anchor="middle" font-size="12" font-weight="bold">Shortlist &amp; Explanations</text><text x="530" y="426" text-anchor="middle" font-size="11" fill="#475569">Evidence Quotes + Models</text>
          <line x1="635" y1="412" x2="700" y2="412" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>

          <polygon points="795,368 890,412 795,456 700,412" fill="#FFF1F2" stroke="#E11D48" stroke-width="2"/><text x="795" y="408" text-anchor="middle" font-size="11" font-weight="bold">Human</text><text x="795" y="423" text-anchor="middle" font-size="11" font-weight="bold">Approver?</text>
          <line x1="890" y1="412" x2="950" y2="412" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <rect x="955" y="382" width="160" height="60" rx="6" fill="#ECFDF5" stroke="#16A34A" stroke-width="2"/><text x="1035" y="408" text-anchor="middle" font-size="12" font-weight="bold">Audit &amp; Decision</text><text x="1035" y="426" text-anchor="middle" font-size="11" fill="#475569">Approve/Decline/Review</text>

          <line x1="1035" y1="442" x2="1035" y2="530" stroke="#1E293B" stroke-width="2" marker-end="url(#a2)"/>
          <ellipse cx="1035" cy="565" rx="75" ry="28" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/><text x="1035" y="570" text-anchor="middle" font-size="13" font-weight="bold">END</text>

          <!-- Failure branch -->
          <line x1="237" y1="454" x2="237" y2="535" stroke="#E11D48" stroke-width="2" marker-end="url(#a2)"/>
          <text x="248" y="498" font-size="11" font-weight="bold" fill="#E11D48">NO</text>
          <rect x="130" y="540" width="215" height="52" rx="6" fill="#FFF1F2" stroke="#E11D48" stroke-width="2"/><text x="237" y="563" text-anchor="middle" font-size="12" font-weight="bold" fill="#9F1239">FAILED_VALIDATION</text><text x="237" y="580" text-anchor="middle" font-size="11" fill="#9F1239">Logged to AgentTrace</text>
        </svg>""",
        1160,
        680,
    )

    # 3. Six-Agent Architecture & State Machine Diagram
    render_svg_to_png(
        "fig_6_six_agents_architecture",
        """<svg width="1160" height="660" viewBox="0 0 1160 660" xmlns="http://www.w3.org/2000/svg">
          <defs><marker id="a3" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#4F46E5"/></marker></defs>
          <rect x="10" y="10" width="1140" height="640" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
          <text x="580" y="42" text-anchor="middle" font-size="18" font-weight="bold" fill="#0F172A">Six-Agent Orchestration &amp; Explicit State Machine (agents/graph.py)</text>

          <rect x="40" y="70" width="1080" height="55" rx="8" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/>
          <text x="580" y="103" text-anchor="middle" font-size="13" font-weight="bold" fill="#3730A3">WorkflowState (Typed State + ALLOWED_TRANSITIONS + Retry Cap = 2 + Step Cap = 25 + RunCheckpoint + AgentTrace)</text>

          <!-- Agent Boxes -->
          <rect x="55" y="160" width="320" height="125" rx="8" fill="#FFFFFF" stroke="#4F46E5" stroke-width="2"/>
          <text x="215" y="188" text-anchor="middle" font-size="14" font-weight="bold" fill="#3730A3">1. PlannerAgent (planner.py)</text>
          <text x="215" y="212" text-anchor="middle" font-size="12" fill="#334155">State: PLAN_CREATED</text>
          <text x="215" y="232" text-anchor="middle" font-size="11" fill="#475569">Verifies confirmed requirements &amp; resumes</text>
          <text x="215" y="250" text-anchor="middle" font-size="11" fill="#475569">Builds permitted stages &amp; top_k budget</text>

          <rect x="420" y="160" width="320" height="125" rx="8" fill="#FFFFFF" stroke="#4F46E5" stroke-width="2"/>
          <text x="580" y="188" text-anchor="middle" font-size="14" font-weight="bold" fill="#3730A3">2. JobAnalyzerAgent (job_analyzer.py)</text>
          <text x="580" y="212" text-anchor="middle" font-size="12" fill="#334155">State: JOB_REQUIREMENTS_REVIEWED</text>
          <text x="580" y="232" text-anchor="middle" font-size="11" fill="#475569">Extracts skills, experience, education</text>
          <text x="580" y="250" text-anchor="middle" font-size="11" fill="#475569">Model: job-analyzer-rule-v1</text>

          <rect x="785" y="160" width="320" height="125" rx="8" fill="#FFFFFF" stroke="#4F46E5" stroke-width="2"/>
          <text x="945" y="188" text-anchor="middle" font-size="14" font-weight="bold" fill="#3730A3">3. ResumeExtractorAgent</text>
          <text x="945" y="212" text-anchor="middle" font-size="12" fill="#334155">State: INDEX_READY</text>
          <text x="945" y="232" text-anchor="middle" font-size="11" fill="#475569">Verifies spans, OCR &amp; ESCO skills</text>
          <text x="945" y="250" text-anchor="middle" font-size="11" fill="#475569">Models: spacy-rule-ner-v1, tesseract-ocr</text>

          <line x1="375" y1="222" x2="415" y2="222" stroke="#4F46E5" stroke-width="2.5" marker-end="url(#a3)"/>
          <line x1="740" y1="222" x2="780" y2="222" stroke="#4F46E5" stroke-width="2.5" marker-end="url(#a3)"/>
          <line x1="945" y1="285" x2="945" y2="335" stroke="#4F46E5" stroke-width="2.5" marker-end="url(#a3)"/>

          <!-- Row 2 Agents -->
          <rect x="785" y="340" width="320" height="130" rx="8" fill="#FFFFFF" stroke="#0D9488" stroke-width="2"/>
          <text x="945" y="368" text-anchor="middle" font-size="14" font-weight="bold" fill="#115E59">4. RetrievalAgent (retrieval_agent.py)</text>
          <text x="945" y="392" text-anchor="middle" font-size="12" fill="#334155">States: RETRIEVAL → RRF_MERGED</text>
          <text x="945" y="412" text-anchor="middle" font-size="11" fill="#475569">Tools: bm25_search, dense_search, rrf_merge</text>
          <text x="945" y="430" text-anchor="middle" font-size="11" fill="#475569">Model: bge-m3 (1024-d)</text>

          <rect x="420" y="340" width="320" height="130" rx="8" fill="#FFFFFF" stroke="#0D9488" stroke-width="2"/>
          <text x="580" y="368" text-anchor="middle" font-size="14" font-weight="bold" fill="#115E59">5. RankingAgent (ranking_agent.py)</text>
          <text x="580" y="392" text-anchor="middle" font-size="12" fill="#334155">States: RERANKING → EXPLANATION_BUILD</text>
          <text x="580" y="412" text-anchor="middle" font-size="11" fill="#475569">Tools: cross_encoder_rerank, build_score_breakdown</text>
          <text x="580" y="430" text-anchor="middle" font-size="11" fill="#475569">Models: bge-reranker-v2-m3, evidence-explainer-v1</text>

          <rect x="55" y="340" width="320" height="130" rx="8" fill="#FFF1F2" stroke="#E11D48" stroke-width="2"/>
          <text x="215" y="368" text-anchor="middle" font-size="14" font-weight="bold" fill="#9F1239">6. CriticComplianceAgent</text>
          <text x="215" y="392" text-anchor="middle" font-size="12" fill="#9F1239">State: CRITIC_VALIDATION</text>
          <text x="215" y="412" text-anchor="middle" font-size="11" fill="#881337">Evidence gate + injection + sensitive attribute check</text>
          <text x="215" y="430" text-anchor="middle" font-size="11" font-weight="bold" fill="#881337">can_finalize_decision = False</text>

          <line x1="785" y1="405" x2="745" y2="405" stroke="#4F46E5" stroke-width="2.5" marker-end="url(#a3)"/>
          <line x1="420" y1="405" x2="380" y2="405" stroke="#4F46E5" stroke-width="2.5" marker-end="url(#a3)"/>
          <line x1="215" y1="470" x2="215" y2="520" stroke="#4F46E5" stroke-width="2.5" marker-end="url(#a3)"/>

          <rect x="55" y="525" width="1050" height="90" rx="8" fill="#ECFDF5" stroke="#16A34A" stroke-width="2"/>
          <text x="580" y="556" text-anchor="middle" font-size="15" font-weight="bold" fill="#166534">RESULTS_READY → AUDIT_RECORDED → COMPLETED (Recommendations Published)</text>
          <text x="580" y="582" text-anchor="middle" font-size="13" fill="#14532D">Consequential Decisions (Approve / Decline / Needs Review) Exclusively Handled by Authenticated Human in Approval Center</text>
        </svg>""",
        1160,
        660,
    )

    # 4. Login Flowchart
    render_svg_to_png(
        "fig_3_login_flowchart",
        """<svg width="960" height="520" viewBox="0 0 960 520" xmlns="http://www.w3.org/2000/svg">
          <defs><marker id="al" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#1E293B"/></marker></defs>
          <rect x="10" y="10" width="940" height="500" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>
          <text x="480" y="38" text-anchor="middle" font-size="17" font-weight="bold">User Authentication &amp; Sign-In Flowchart</text>
          <ellipse cx="100" cy="110" rx="60" ry="26" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/><text x="100" y="115" text-anchor="middle" font-size="12" font-weight="bold">Start (/)</text>
          <line x1="160" y1="110" x2="215" y2="110" stroke="#1E293B" stroke-width="2" marker-end="url(#al)"/>
          <polygon points="235,82 405,82 385,138 215,138" fill="#ECFEFF" stroke="#0D9488" stroke-width="2"/><text x="310" y="108" text-anchor="middle" font-size="12" font-weight="bold">Enter Email &amp; Password</text><text x="310" y="124" text-anchor="middle" font-size="10">Zod Client Validation</text>
          <line x1="395" y1="110" x2="450" y2="110" stroke="#1E293B" stroke-width="2" marker-end="url(#al)"/>
          <rect x="455" y="82" width="180" height="56" rx="6" fill="#F8FAFC" stroke="#334155" stroke-width="2"/><text x="545" y="106" text-anchor="middle" font-size="12" font-weight="bold">POST /api/v1/auth/login</text><text x="545" y="124" text-anchor="middle" font-size="10">Rate Limit + Argon2 Verify</text>
          <line x1="635" y1="110" x2="690" y2="110" stroke="#1E293B" stroke-width="2" marker-end="url(#al)"/>
          <polygon points="790,68 885,110 790,152 695,110" fill="#FEF3C7" stroke="#D97706" stroke-width="2"/><text x="790" y="106" text-anchor="middle" font-size="11" font-weight="bold">Valid &amp;</text><text x="790" y="121" text-anchor="middle" font-size="11" font-weight="bold">Active?</text>
          <line x1="790" y1="152" x2="790" y2="230" stroke="#1E293B" stroke-width="2" marker-end="url(#al)"/>
          <text x="805" y="195" font-size="11" font-weight="bold" fill="#16A34A">YES</text>
          <rect x="680" y="235" width="220" height="60" rx="6" fill="#ECFDF5" stroke="#16A34A" stroke-width="2"/><text x="790" y="260" text-anchor="middle" font-size="12" font-weight="bold">Issue Access + Refresh JWT</text><text x="790" y="278" text-anchor="middle" font-size="10">Record USER_LOGIN Audit</text>
          <line x1="790" y1="295" x2="790" y2="365" stroke="#1E293B" stroke-width="2" marker-end="url(#al)"/>
          <ellipse cx="790" cy="400" rx="100" ry="28" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/><text x="790" y="405" text-anchor="middle" font-size="12" font-weight="bold">Redirect /dashboard</text>
          <line x1="695" y1="110" x2="545" y2="235" stroke="#E11D48" stroke-width="0"/>
          <line x1="790" y1="152" x2="545" y2="235" stroke="#E11D48" stroke-width="0"/>
          <path d="M 695 110 L 670 110 L 670 265 L 555 265" fill="none" stroke="#E11D48" stroke-width="2" marker-end="url(#al)"/>
          <text x="635" y="255" font-size="11" font-weight="bold" fill="#E11D48">NO (401)</text>
          <rect x="330" y="235" width="220" height="60" rx="6" fill="#FFF1F2" stroke="#E11D48" stroke-width="2"/><text x="440" y="260" text-anchor="middle" font-size="12" font-weight="bold" fill="#9F1239">Audit LOGIN_FAILED</text><text x="440" y="278" text-anchor="middle" font-size="10" fill="#9F1239">Show Inline Error Message</text>
        </svg>""",
        960,
        520,
    )

    # 5. Dashboard Navigation Flowchart
    render_svg_to_png(
        "fig_4_dashboard_flowchart",
        """<svg width="960" height="500" viewBox="0 0 960 500" xmlns="http://www.w3.org/2000/svg">
          <defs><marker id="ad" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#1E293B"/></marker></defs>
          <rect x="10" y="10" width="940" height="480" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>
          <text x="480" y="38" text-anchor="middle" font-size="17" font-weight="bold">Recruiter Dashboard Navigation Flowchart</text>
          <ellipse cx="480" cy="85" rx="95" ry="25" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/><text x="480" y="90" text-anchor="middle" font-size="12" font-weight="bold">GET /api/v1/dashboard</text>
          <line x1="480" y1="110" x2="480" y2="150" stroke="#1E293B" stroke-width="2" marker-end="url(#ad)"/>
          <rect x="250" y="155" width="460" height="58" rx="6" fill="#F8FAFC" stroke="#334155" stroke-width="2"/><text x="480" y="180" text-anchor="middle" font-size="12" font-weight="bold">Render KPIs, Recent Runs, Processing Alerts &amp; Audit Feed</text><text x="480" y="198" text-anchor="middle" font-size="10">Role-filtered via JWT claims</text>
          <line x1="480" y1="213" x2="480" y2="255" stroke="#1E293B" stroke-width="2" marker-end="url(#ad)"/>
          <polygon points="480,258 610,295 480,332 350,295" fill="#FEF3C7" stroke="#D97706" stroke-width="2"/><text x="480" y="299" text-anchor="middle" font-size="12" font-weight="bold">User Action?</text>

          <line x1="350" y1="295" x2="140" y2="380" stroke="#1E293B" stroke-width="2" marker-end="url(#ad)"/>
          <line x1="440" y1="322" x2="360" y2="380" stroke="#1E293B" stroke-width="2" marker-end="url(#ad)"/>
          <line x1="520" y1="322" x2="600" y2="380" stroke="#1E293B" stroke-width="2" marker-end="url(#ad)"/>
          <line x1="610" y1="295" x2="820" y2="380" stroke="#1E293B" stroke-width="2" marker-end="url(#ad)"/>

          <rect x="45" y="385" width="180" height="56" rx="6" fill="#ECFEFF" stroke="#0D9488" stroke-width="2"/><text x="135" y="410" text-anchor="middle" font-size="12" font-weight="bold">Upload Resumes</text><text x="135" y="427" text-anchor="middle" font-size="10">/resumes/upload</text>
          <rect x="265" y="385" width="180" height="56" rx="6" fill="#ECFEFF" stroke="#0D9488" stroke-width="2"/><text x="355" y="410" text-anchor="middle" font-size="12" font-weight="bold">New / Manage Jobs</text><text x="355" y="427" text-anchor="middle" font-size="10">/jobs &amp; /jobs/new</text>
          <rect x="515" y="385" width="180" height="56" rx="6" fill="#ECFEFF" stroke="#0D9488" stroke-width="2"/><text x="605" y="410" text-anchor="middle" font-size="12" font-weight="bold">Open Ranking Run</text><text x="605" y="427" text-anchor="middle" font-size="10">/jobs/:id/rankings/:runId</text>
          <rect x="735" y="385" width="180" height="56" rx="6" fill="#FFF1F2" stroke="#E11D48" stroke-width="2"/><text x="825" y="410" text-anchor="middle" font-size="12" font-weight="bold">Sign Out</text><text x="825" y="427" text-anchor="middle" font-size="10">Revoke JWT → /</text>
        </svg>""",
        960,
        500,
    )

    # 6. Resume Upload & Parsing Flowchart
    render_svg_to_png(
        "fig_5_resume_upload_flowchart",
        """<svg width="1100" height="520" viewBox="0 0 1100 520" xmlns="http://www.w3.org/2000/svg">
          <defs><marker id="au" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#1E293B"/></marker></defs>
          <rect x="10" y="10" width="1080" height="500" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>
          <text x="550" y="38" text-anchor="middle" font-size="17" font-weight="bold">Resume Upload, Magic-Byte Validation, Parsing &amp; Indexing Flowchart</text>
          <ellipse cx="90" cy="120" rx="60" ry="26" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/><text x="90" y="125" text-anchor="middle" font-size="12" font-weight="bold">Select Files</text>
          <line x1="150" y1="120" x2="200" y2="120" stroke="#1E293B" stroke-width="2" marker-end="url(#au)"/>
          <polygon points="300,75 395,120 300,165 205,120" fill="#FEF3C7" stroke="#D97706" stroke-width="2"/><text x="300" y="116" text-anchor="middle" font-size="11" font-weight="bold">Valid PDF/DOCX</text><text x="300" y="131" text-anchor="middle" font-size="10">&amp; ≤10MB?</text>
          <line x1="300" y1="165" x2="300" y2="235" stroke="#E11D48" stroke-width="2" marker-end="url(#au)"/><text x="312" y="205" font-size="11" font-weight="bold" fill="#E11D48">NO</text>
          <rect x="200" y="240" width="200" height="50" rx="6" fill="#FFF1F2" stroke="#E11D48" stroke-width="2"/><text x="300" y="270" text-anchor="middle" font-size="12" font-weight="bold" fill="#9F1239">Reject Safely</text>
          <line x1="395" y1="120" x2="460" y2="120" stroke="#1E293B" stroke-width="2" marker-end="url(#au)"/><text x="415" y="110" font-size="11" font-weight="bold" fill="#16A34A">YES</text>
          <rect x="465" y="90" width="185" height="60" rx="6" fill="#F8FAFC" stroke="#334155" stroke-width="2"/><text x="557" y="115" text-anchor="middle" font-size="12" font-weight="bold">SHA-256 Store</text><text x="557" y="133" text-anchor="middle" font-size="10">Duplicate Warning Check</text>
          <line x1="650" y1="120" x2="705" y2="120" stroke="#1E293B" stroke-width="2" marker-end="url(#au)"/>
          <rect x="710" y="90" width="185" height="60" rx="6" fill="#ECFEFF" stroke="#0D9488" stroke-width="2"/><text x="802" y="115" text-anchor="middle" font-size="12" font-weight="bold">PyMuPDF / DOCX / OCR</text><text x="802" y="133" text-anchor="middle" font-size="10">Page + Confidence Metadata</text>
          <line x1="802" y1="150" x2="802" y2="235" stroke="#1E293B" stroke-width="2" marker-end="url(#au)"/>
          <rect x="690" y="240" width="225" height="60" rx="6" fill="#F5F3FF" stroke="#7C3AED" stroke-width="2"/><text x="802" y="265" text-anchor="middle" font-size="12" font-weight="bold">Sections, Spans &amp; ESCO Skills</text><text x="802" y="283" text-anchor="middle" font-size="10">Injection &amp; Conflict Warnings</text>
          <line x1="802" y1="300" x2="802" y2="365" stroke="#1E293B" stroke-width="2" marker-end="url(#au)"/>
          <rect x="690" y="370" width="225" height="60" rx="6" fill="#ECFDF5" stroke="#16A34A" stroke-width="2"/><text x="802" y="395" text-anchor="middle" font-size="12" font-weight="bold">Chunk &amp; Embed (bge-m3)</text><text x="802" y="413" text-anchor="middle" font-size="10">Status = indexed (1024-d)</text>
        </svg>""",
        1100,
        520,
    )

    # 7. Human Approval Flowchart
    render_svg_to_png(
        "fig_7_human_approval_flowchart",
        """<svg width="960" height="480" viewBox="0 0 960 480" xmlns="http://www.w3.org/2000/svg">
          <defs><marker id="ah" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#1E293B"/></marker></defs>
          <rect x="10" y="10" width="940" height="460" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>
          <text x="480" y="38" text-anchor="middle" font-size="17" font-weight="bold">Human-in-the-Loop Approval Center Flowchart</text>
          <ellipse cx="110" cy="120" rx="75" ry="26" fill="#EEF2FF" stroke="#4F46E5" stroke-width="2"/><text x="110" y="125" text-anchor="middle" font-size="12" font-weight="bold">Pending Queue</text>
          <line x1="185" y1="120" x2="240" y2="120" stroke="#1E293B" stroke-width="2" marker-end="url(#ah)"/>
          <polygon points="335,76 430,120 335,164 240,120" fill="#FEF3C7" stroke="#D97706" stroke-width="2"/><text x="335" y="116" text-anchor="middle" font-size="11" font-weight="bold">Role is</text><text x="335" y="131" text-anchor="middle" font-size="11" font-weight="bold">Approver/Admin?</text>
          <line x1="335" y1="164" x2="335" y2="235" stroke="#E11D48" stroke-width="2" marker-end="url(#ah)"/><text x="348" y="205" font-size="11" font-weight="bold" fill="#E11D48">NO</text>
          <rect x="235" y="240" width="200" height="54" rx="6" fill="#FFF1F2" stroke="#E11D48" stroke-width="2"/><text x="335" y="264" text-anchor="middle" font-size="12" font-weight="bold" fill="#9F1239">403 Forbidden / Read-Only</text><text x="335" y="280" text-anchor="middle" font-size="10" fill="#9F1239">Agents &amp; Recruiters Blocked</text>
          <line x1="430" y1="120" x2="495" y2="120" stroke="#1E293B" stroke-width="2" marker-end="url(#ah)"/><text x="450" y="110" font-size="11" font-weight="bold" fill="#16A34A">YES</text>
          <rect x="500" y="90" width="195" height="60" rx="6" fill="#ECFEFF" stroke="#0D9488" stroke-width="2"/><text x="597" y="115" text-anchor="middle" font-size="12" font-weight="bold">Inspect Evidence Summary</text><text x="597" y="133" text-anchor="middle" font-size="10">Approve / Decline / Needs Review</text>
          <line x1="695" y1="120" x2="745" y2="120" stroke="#1E293B" stroke-width="2" marker-end="url(#ah)"/>
          <rect x="750" y="90" width="170" height="60" rx="6" fill="#F8FAFC" stroke="#334155" stroke-width="2"/><text x="835" y="115" text-anchor="middle" font-size="12" font-weight="bold">Reason + Re-Auth</text><text x="835" y="133" text-anchor="middle" font-size="10">Password req. on Decline</text>
          <line x1="835" y1="150" x2="835" y2="235" stroke="#1E293B" stroke-width="2" marker-end="url(#ah)"/>
          <rect x="715" y="240" width="210" height="60" rx="6" fill="#ECFDF5" stroke="#16A34A" stroke-width="2"/><text x="820" y="265" text-anchor="middle" font-size="12" font-weight="bold">Persist Approval + supersedes_id</text><text x="820" y="283" text-anchor="middle" font-size="10">Append HUMAN_APPROVAL_RECORDED</text>
        </svg>""",
        960,
        480,
    )

    # 8. Database ERD (based on actual 22 tables)
    render_svg_to_png(
        "fig_8_erd",
        """<svg width="1160" height="720" viewBox="0 0 1160 720" xmlns="http://www.w3.org/2000/svg">
          <rect x="10" y="10" width="1140" height="700" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
          <text x="580" y="40" text-anchor="middle" font-size="18" font-weight="bold" fill="#0F172A">Entity Relationship Diagram (22 Tables — backend/app/models/entities.py)</text>

          <!-- Users -->
          <rect x="40" y="70" width="220" height="115" rx="6" fill="#FFFFFF" stroke="#4F46E5" stroke-width="2"/>
          <rect x="40" y="70" width="220" height="28" rx="6" fill="#4F46E5"/><text x="150" y="89" text-anchor="middle" font-size="12" font-weight="bold" fill="#FFFFFF">users</text>
          <text x="52" y="114" font-size="11" font-family="monospace">PK id, email (UQ)</text>
          <text x="52" y="132" font-size="11" font-family="monospace">name, password_hash</text>
          <text x="52" y="150" font-size="11" font-family="monospace">role, status, created_at</text>

          <!-- Jobs -->
          <rect x="330" y="70" width="240" height="125" rx="6" fill="#FFFFFF" stroke="#4F46E5" stroke-width="2"/>
          <rect x="330" y="70" width="240" height="28" rx="6" fill="#4F46E5"/><text x="450" y="89" text-anchor="middle" font-size="12" font-weight="bold" fill="#FFFFFF">jobs</text>
          <text x="342" y="114" font-size="11" font-family="monospace">PK id, FK recruiter_id</text>
          <text x="342" y="132" font-size="11" font-family="monospace">title, description, status</text>
          <text x="342" y="150" font-size="11" font-family="monospace">version, reqs_confirmed</text>

          <!-- Job Requirements -->
          <rect x="640" y="70" width="240" height="125" rx="6" fill="#FFFFFF" stroke="#0D9488" stroke-width="2"/>
          <rect x="640" y="70" width="240" height="28" rx="6" fill="#0D9488"/><text x="760" y="89" text-anchor="middle" font-size="12" font-weight="bold" fill="#FFFFFF">job_requirements</text>
          <text x="652" y="114" font-size="11" font-family="monospace">PK id, FK job_id</text>
          <text x="652" y="132" font-size="11" font-family="monospace">criterion, type, importance</text>
          <text x="652" y="150" font-size="11" font-family="monospace">source_span, confirmed_by</text>

          <!-- Candidates -->
          <rect x="40" y="250" width="220" height="115" rx="6" fill="#FFFFFF" stroke="#0D9488" stroke-width="2"/>
          <rect x="40" y="250" width="220" height="28" rx="6" fill="#0D9488"/><text x="150" y="269" text-anchor="middle" font-size="12" font-weight="bold" fill="#FFFFFF">candidates</text>
          <text x="52" y="294" font-size="11" font-family="monospace">PK id, privacy_alias</text>
          <text x="52" y="312" font-size="11" font-family="monospace">display_name, contact_fields</text>
          <text x="52" y="330" font-size="11" font-family="monospace">erased, created_at</text>

          <!-- Resumes -->
          <rect x="330" y="250" width="240" height="135" rx="6" fill="#FFFFFF" stroke="#0D9488" stroke-width="2"/>
          <rect x="330" y="250" width="240" height="28" rx="6" fill="#0D9488"/><text x="450" y="269" text-anchor="middle" font-size="12" font-weight="bold" fill="#FFFFFF">resumes</text>
          <text x="342" y="294" font-size="11" font-family="monospace">PK id, FK candidate_id, job_id</text>
          <text x="342" y="312" font-size="11" font-family="monospace">file_key, file_type, checksum</text>
          <text x="342" y="330" font-size="11" font-family="monospace">parse_status, ocr_used, conf</text>
          <text x="342" y="348" font-size="11" font-family="monospace">warnings, page_count, raw_text</text>

          <!-- Evidence Spans & Embeddings & Sections & Skills -->
          <rect x="640" y="240" width="230" height="105" rx="6" fill="#FFFFFF" stroke="#475569" stroke-width="1.5"/>
          <rect x="640" y="240" width="230" height="26" rx="6" fill="#475569"/><text x="755" y="258" text-anchor="middle" font-size="11" font-weight="bold" fill="#FFFFFF">evidence_spans / resume_sections</text>
          <text x="652" y="282" font-size="10" font-family="monospace">PK id, FK resume_id</text>
          <text x="652" y="298" font-size="10" font-family="monospace">page, section, text, offsets</text>
          <text x="652" y="314" font-size="10" font-family="monospace">confidence, extraction_method</text>

          <rect x="900" y="240" width="220" height="105" rx="6" fill="#FFFFFF" stroke="#475569" stroke-width="1.5"/>
          <rect x="900" y="240" width="220" height="26" rx="6" fill="#475569"/><text x="1010" y="258" text-anchor="middle" font-size="11" font-weight="bold" fill="#FFFFFF">embeddings / candidate_skills</text>
          <text x="912" y="282" font-size="10" font-family="monospace">PK id, FK resume_id / cand_id</text>
          <text x="912" y="298" font-size="10" font-family="monospace">vector(1024), model_id</text>
          <text x="912" y="314" font-size="10" font-family="monospace">canonical_skill_id, resolved</text>

          <!-- Ranking Runs -->
          <rect x="40" y="435" width="240" height="130" rx="6" fill="#FFFFFF" stroke="#7C3AED" stroke-width="2"/>
          <rect x="40" y="435" width="240" height="28" rx="6" fill="#7C3AED"/><text x="160" y="454" text-anchor="middle" font-size="12" font-weight="bold" fill="#FFFFFF">ranking_runs</text>
          <text x="52" y="478" font-size="11" font-family="monospace">PK id, FK job_id, requested_by</text>
          <text x="52" y="496" font-size="11" font-family="monospace">status, current_state</text>
          <text x="52" y="514" font-size="11" font-family="monospace">index_version, config_version</text>
          <text x="52" y="532" font-size="11" font-family="monospace">retrieval_snapshot</text>

          <!-- Ranking Results -->
          <rect x="340" y="435" width="250" height="130" rx="6" fill="#FFFFFF" stroke="#7C3AED" stroke-width="2"/>
          <rect x="340" y="435" width="250" height="28" rx="6" fill="#7C3AED"/><text x="465" y="454" text-anchor="middle" font-size="12" font-weight="bold" fill="#FFFFFF">ranking_results &amp; score_breakdowns</text>
          <text x="352" y="478" font-size="11" font-family="monospace">PK id, FK run_id, candidate_id</text>
          <text x="352" y="496" font-size="11" font-family="monospace">rank, overall_score, model_ids</text>
          <text x="352" y="514" font-size="11" font-family="monospace">must_have_gaps, evidence_ids</text>
          <text x="352" y="532" font-size="11" font-family="monospace">decision_status, criterion/weight</text>

          <!-- Approvals -->
          <rect x="650" y="435" width="220" height="115" rx="6" fill="#FFFFFF" stroke="#E11D48" stroke-width="2"/>
          <rect x="650" y="435" width="220" height="28" rx="6" fill="#E11D48"/><text x="760" y="454" text-anchor="middle" font-size="12" font-weight="bold" fill="#FFFFFF">approvals</text>
          <text x="662" y="478" font-size="11" font-family="monospace">PK id, FK result_id, recruiter_id</text>
          <text x="662" y="496" font-size="11" font-family="monospace">decision, action_type, reason</text>
          <text x="662" y="514" font-size="11" font-family="monospace">role_at_time, supersedes_id</text>

          <!-- Traces & Registry & Governance -->
          <rect x="900" y="435" width="220" height="130" rx="6" fill="#FFFFFF" stroke="#334155" stroke-width="1.5"/>
          <rect x="900" y="435" width="220" height="28" rx="6" fill="#334155"/><text x="1010" y="454" text-anchor="middle" font-size="11" font-weight="bold" fill="#FFFFFF">Governance &amp; Registry</text>
          <text x="912" y="478" font-size="10" font-family="monospace">agent_traces, run_checkpoints</text>
          <text x="912" y="496" font-size="10" font-family="monospace">model_registry, model_cards</text>
          <text x="912" y="514" font-size="10" font-family="monospace">audit_logs, deletion_requests</text>
          <text x="912" y="532" font-size="10" font-family="monospace">idempotency_keys, system_settings</text>
          <text x="912" y="550" font-size="10" font-family="monospace">shortlist_entries</text>

          <!-- Connectors -->
          <line x1="260" y1="125" x2="330" y2="125" stroke="#475569" stroke-width="2"/>
          <line x1="570" y1="125" x2="640" y2="125" stroke="#475569" stroke-width="2"/>
          <line x1="260" y1="305" x2="330" y2="305" stroke="#475569" stroke-width="2"/>
          <line x1="570" y1="295" x2="640" y2="295" stroke="#475569" stroke-width="2"/>
          <line x1="870" y1="295" x2="900" y2="295" stroke="#475569" stroke-width="2"/>
          <line x1="450" y1="195" x2="160" y2="435" stroke="#7C3AED" stroke-width="1.5" stroke-dasharray="4"/>
          <line x1="280" y1="495" x2="340" y2="495" stroke="#7C3AED" stroke-width="2"/>
          <line x1="590" y1="495" x2="650" y2="495" stroke="#E11D48" stroke-width="2"/>
          <line x1="160" y1="565" x2="160" y2="620" stroke="#334155" stroke-width="1.5"/>
          <line x1="160" y1="620" x2="1010" y2="620" stroke="#334155" stroke-width="1.5"/>
          <line x1="1010" y1="620" x2="1010" y2="565" stroke="#334155" stroke-width="1.5"/>
        </svg>""",
        1160,
        720,
    )

    # 9. Wireframe Logos (clearly labeled as wireframes)
    render_svg_to_png(
        "fig_9_indigo_logo_wireframe",
        """<svg width="480" height="160" viewBox="0 0 480 160" xmlns="http://www.w3.org/2000/svg">
          <rect x="8" y="8" width="464" height="144" rx="14" fill="#F8FAFC" stroke="#4F46E5" stroke-width="2" stroke-dasharray="6 4"/>
          <rect x="34" y="34" width="76" height="76" rx="18" fill="#4F46E5"/>
          <path d="M72 48 L77 65 L94 70 L77 75 L72 92 L67 75 L50 70 L67 65 Z" fill="#FFFFFF"/>
          <text x="130" y="68" font-size="28" font-weight="bold" fill="#0F172A">Indigo ATS</text>
          <text x="130" y="94" font-size="14" fill="#475569">Advanced Agentic Applicant Tracking System</text>
          <text x="240" y="136" text-anchor="middle" font-size="11" font-weight="bold" fill="#64748B">[WIREFRAME REPRESENTATION — INDIGO ATS WEBSITE LOGO]</text>
        </svg>""",
        480,
        160,
    )

    render_svg_to_png(
        "fig_10_agent_logo_wireframe",
        """<svg width="480" height="160" viewBox="0 0 480 160" xmlns="http://www.w3.org/2000/svg">
          <rect x="8" y="8" width="464" height="144" rx="14" fill="#F8FAFC" stroke="#0D9488" stroke-width="2" stroke-dasharray="6 4"/>
          <circle cx="72" cy="72" r="36" fill="#0D9488"/>
          <rect x="52" y="56" width="40" height="30" rx="8" fill="#FFFFFF"/>
          <circle cx="64" cy="71" r="4" fill="#0D9488"/>
          <circle cx="80" cy="71" r="4" fill="#0D9488"/>
          <text x="130" y="68" font-size="24" font-weight="bold" fill="#0F172A">6-Agent State Engine</text>
          <text x="130" y="94" font-size="13" fill="#475569">Planner · Analyzer · Extractor · Retrieval · Ranking · Critic</text>
          <text x="240" y="136" text-anchor="middle" font-size="11" font-weight="bold" fill="#64748B">[WIREFRAME REPRESENTATION — AI AGENT ORCHESTRATOR LOGO]</text>
        </svg>""",
        480,
        160,
    )

    # Try capturing live screenshots if frontend dev server is running
    capture_live_url("screen_00_welcome", "http://localhost:5173/", 1366, 860)
    capture_live_url("screen_01_login", "http://localhost:5173/login", 1366, 820)
    print("Generated assets:", [p.name for p in sorted(ASSETS.glob("*.png"))])


if __name__ == "__main__":
    main()
