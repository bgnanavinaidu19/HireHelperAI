import json
import pandas as pd
import streamlit as st
from modules.pipeline import analyze_candidates
from modules.config import logger, DEFAULT_WEIGHTS
from modules.comparison_engine import compare_candidates_structured, generate_comparison_recommendation
from modules.ai_assistant import ask_recruiter_assistant
from modules.history_manager import get_all_runs, get_run_details, delete_run

# ---- Page Configuration ----
st.set_page_config(
    page_title="HireHelper AI — Premium ATS",
    page_icon="🚀",
    layout="wide",
)

# Initialize Session States
if "results" not in st.session_state:
    st.session_state.results = []
if "job_description" not in st.session_state:
    st.session_state.job_description = ""
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "weights" not in st.session_state:
    st.session_state.weights = DEFAULT_WEIGHTS.copy()
if "active_run_id" not in st.session_state:
    st.session_state.active_run_id = None

# ---- Unified Fresh Canopy (#2D3E2C) & Pure Cyber Mint Lime (#C5F86C) Design System ----
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@700;800&display=swap" rel="stylesheet" />
<style>
    /* Global Reset & Base Deep Fresh Canopy Background */
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
        color: #e2f0e0 !important;
    }
    
    .stApp {
        background-color: #2D3E2C !important;
    }
    
    /* Sidebar Overrides */
    [data-testid="stSidebar"] {
        background-color: #1b271c !important;
        border-right: 1px solid rgba(197, 248, 108, 0.2) !important;
    }
    
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
        color: #C5F86C !important;
    }
    
    [data-testid="stSidebar"] p, [data-testid="stSidebar"] span {
        color: #e2f0e0 !important;
    }
    
    /* Section Headings in Pure Cyber Mint Lime (#C5F86C) */
    h1, h2, h3 {
        color: #C5F86C !important;
        font-family: 'Space Grotesk', sans-serif !important;
        font-weight: 800 !important;
        letter-spacing: -0.5px !important;
    }
    
    h4, h5, h6 {
        color: #C5F86C !important;
        font-weight: 700 !important;
    }
    
    .stWidgetLabel p {
        color: #C5F86C !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
    }

    /* Executive Hero Header Container */
    .hero {
        text-align: center;
        padding: 3.2rem 2rem 2.8rem 2rem;
        background: #1b271c;
        border-radius: 20px;
        margin-bottom: 2.4rem;
        border: 1.5px solid #C5F86C;
        box-shadow: 0 18px 45px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(197, 248, 108, 0.15);
    }
    
    /* Hero Title in Pure Cyber Mint Lime (#C5F86C) */
    .hero h1 {
        font-size: 3.6rem;
        font-weight: 800;
        margin-bottom: 0.8rem;
        letter-spacing: -1.2px;
        line-height: 1.1;
        color: #C5F86C !important;
        text-shadow: 0 0 25px rgba(197, 248, 108, 0.45);
    }
    
    .brand-hirehelper {
        color: #ffffff;
    }
    
    .brand-ai {
        color: #C5F86C;
    }
    
    /* Subtitle Pill Badge */
    .hero-subtitle-badge {
        display: inline-block;
        background: rgba(197, 248, 108, 0.12);
        border: 1.5px solid #C5F86C;
        border-radius: 50px;
        padding: 8px 24px;
        color: #C5F86C;
        font-weight: 600;
        font-size: 1.02rem;
        letter-spacing: 0.3px;
        backdrop-filter: blur(10px);
    }
    
    /* Seamless File Uploader Outer Box */
    [data-testid="stFileUploader"] {
        background-color: transparent !important;
        border: none !important;
        padding: 0 !important;
    }
    
    [data-testid="stFileUploader"] > div {
        background-color: #1b271c !important;
        border: 1.5px dashed #C5F86C !important;
        border-radius: 14px !important;
        padding: 1.2rem !important;
    }
    
    [data-testid="stFileUploader"] section {
        background-color: #1b271c !important;
        border: none !important;
    }
    
    [data-testid="stFileUploader"] section * {
        color: #C5F86C !important;
    }

    /* ------------------------------------------------------------- */
    /* UNIFIED SIGNATURE BUTTON STYLING ACROSS ALL BUTTONS          */
    /* ------------------------------------------------------------- */
    .stButton>button,
    [data-testid="stFileUploader"] button,
    [data-testid="stDownloadButton"]>button {
        background: linear-gradient(135deg, #1b271c 0%, #142015 100%) !important;
        color: #C5F86C !important;
        font-weight: 800 !important;
        font-size: 1rem !important;
        border: 1.5px solid #C5F86C !important;
        border-radius: 12px !important;
        padding: 0.75rem 1.8rem !important;
        box-shadow: 0 4px 15px rgba(197, 248, 108, 0.25) !important;
        transition: all 0.25s ease !important;
    }
    
    .stButton>button *,
    .stButton>button span,
    .stButton>button p,
    [data-testid="stFileUploader"] button *,
    [data-testid="stFileUploader"] button span,
    [data-testid="stFileUploader"] button p,
    [data-testid="stDownloadButton"]>button *,
    [data-testid="stDownloadButton"]>button span,
    [data-testid="stDownloadButton"]>button p {
        color: #C5F86C !important;
        font-weight: 800 !important;
    }

    .stButton>button:hover,
    [data-testid="stFileUploader"] button:hover,
    [data-testid="stDownloadButton"]>button:hover {
        background: #C5F86C !important;
        color: #1b271c !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 25px rgba(197, 248, 108, 0.5) !important;
    }
    
    .stButton>button:hover *,
    .stButton>button:hover span,
    .stButton>button:hover p,
    [data-testid="stFileUploader"] button:hover *,
    [data-testid="stFileUploader"] button:hover span,
    [data-testid="stFileUploader"] button:hover p,
    [data-testid="stDownloadButton"]>button:hover *,
    [data-testid="stDownloadButton"]>button:hover span,
    [data-testid="stDownloadButton"]>button:hover p {
        color: #1b271c !important;
    }

    /* Seamless Textarea Styling */
    .stTextArea textarea {
        background: #1b271c !important;
        border: 1.5px solid #C5F86C !important;
        border-radius: 14px !important;
        color: #ffffff !important;
        font-size: 0.95rem !important;
        font-weight: 500 !important;
    }
    
    .stTextArea textarea:focus {
        border-color: #ffffff !important;
        box-shadow: 0 0 0 3px rgba(197, 248, 108, 0.35) !important;
    }

    /* Metric Cards in Deep Forest Slate (#1f2c1f) */
    .metric-card {
        background: #1f2c1f;
        border: 1px solid rgba(197, 248, 108, 0.3);
        border-top: 4px solid #C5F86C;
        border-radius: 16px;
        padding: 1.4rem;
        text-align: center;
        box-shadow: 0 8px 25px rgba(0, 0, 0, 0.4);
    }
    
    .metric-val {
        font-family: 'Space Grotesk', sans-serif !important;
        font-size: 2.5rem;
        font-weight: 800;
        color: #C5F86C;
        text-shadow: 0 0 16px rgba(197, 248, 108, 0.35);
    }
    
    .metric-label {
        font-size: 0.82rem;
        color: #b4d4b2;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-top: 6px;
    }
    
    /* Clean Skill Badges */
    .skill-tag-matched {
        display: inline-block;
        background: rgba(197, 248, 108, 0.15);
        color: #C5F86C;
        border: 1px solid rgba(197, 248, 108, 0.4);
        padding: 5px 12px;
        border-radius: 8px;
        margin: 3px;
        font-size: 0.85rem;
        font-weight: 700;
    }
    
    .skill-tag-missing {
        display: inline-block;
        background: rgba(248, 113, 113, 0.16);
        color: #f87171;
        border: 1px solid rgba(248, 113, 113, 0.4);
        padding: 5px 12px;
        border-radius: 8px;
        margin: 3px;
        font-size: 0.85rem;
        font-weight: 700;
    }
    
    .skill-tag-bonus {
        display: inline-block;
        background: rgba(192, 132, 252, 0.16);
        color: #c084fc;
        border: 1px solid rgba(192, 132, 252, 0.4);
        padding: 5px 12px;
        border-radius: 8px;
        margin: 3px;
        font-size: 0.85rem;
        font-weight: 700;
    }

    /* Container Cards in Deep Forest Slate (#1f2c1f) */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #1f2c1f !important;
        border: 1px solid rgba(197, 248, 108, 0.25) !important;
        border-radius: 18px !important;
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.4) !important;
    }
    
    /* Text inside cards */
    [data-testid="stVerticalBlockBorderWrapper"] p, 
    [data-testid="stVerticalBlockBorderWrapper"] span,
    [data-testid="stVerticalBlockBorderWrapper"] label {
        color: #e2f0e0 !important;
    }
    
    /* Score Breakdown Bar */
    .score-breakdown-bar {
        font-size: 0.9rem;
        color: #e2f0e0;
        background: #142015;
        padding: 12px 18px;
        border-radius: 12px;
        border: 1.5px solid rgba(197, 248, 108, 0.3);
        margin-bottom: 1.2rem;
    }
    
    .score-highlight-sem { color: #38bdf8; font-weight: 800; }
    .score-highlight-skl { color: #C5F86C; font-weight: 800; }
    .score-highlight-req { color: #fbbf24; font-weight: 800; }
    .score-highlight-bon { color: #c084fc; font-weight: 800; }
    
    /* Custom Progress Bar Fill */
    .stProgress > div > div > div > div {
        background: linear-gradient(90deg, #C5F86C 0%, #34d399 100%) !important;
    }
    
    /* Alert Banner */
    .stAlert {
        background: #1f2c1f !important;
        border: 1.5px solid #C5F86C !important;
        color: #ffffff !important;
        border-radius: 14px !important;
    }
</style>
""", unsafe_allow_html=True)

# ---- Sidebar Controls ----
with st.sidebar:
    st.image("https://img.icons8.com/nolan/96/artificial-intelligence.png", width=70)
    st.markdown("<h2 style='margin:0;'><span style='color:#ffffff;'>HireHelper</span> <span style='color:#C5F86C;'>AI</span></h2>", unsafe_allow_html=True)
    st.subheader("Navigation")
    
    menu = st.radio(
        "",
        ["📋 ATS Dashboard", "⚖️ Candidate Comparison", "💬 Recruiter Assistant", "📜 Analysis History"],
        label_visibility="collapsed"
    )
    
    st.divider()
    
    st.subheader("⚙️ Scoring Configuration")
    st.info("Tune weights for the Hybrid Match Score. Scores dynamically normalize to sum up to 100%.")
    
    w_sem = st.slider("Semantic Similarity Weight", 0.0, 1.0, st.session_state.weights.get("semantic", 0.35), 0.05)
    w_skl = st.slider("Required Skills Weight", 0.0, 1.0, st.session_state.weights.get("skills", 0.40), 0.05)
    w_req = st.slider("Requirements Validation Weight", 0.0, 1.0, st.session_state.weights.get("requirements", 0.20), 0.05)
    w_bon = st.slider("Bonus Skills Weight", 0.0, 1.0, st.session_state.weights.get("bonus", 0.05), 0.05)
    
    total_w = w_sem + w_skl + w_req + w_bon
    if total_w > 0:
        st.session_state.weights = {
            "semantic": w_sem / total_w,
            "skills": w_skl / total_w,
            "requirements": w_req / total_w,
            "bonus": w_bon / total_w
        }
    else:
        st.session_state.weights = DEFAULT_WEIGHTS.copy()
        
    st.caption("Normalized Weights applied:")
    st.caption(f"Semantic: {round(st.session_state.weights['semantic']*100)}% | "
               f"Skills: {round(st.session_state.weights['skills']*100)}%")
    st.caption(f"Requirements: {round(st.session_state.weights['requirements']*100)}% | "
               f"Bonus: {round(st.session_state.weights['bonus']*100)}%")
               
    st.divider()
    st.caption("🚀 Premium ATS v2.0 - Powered by Google Antigravity & LLMs")

# ---- Main Layout Header ----
st.markdown("""
<div class="hero">
    <h1><span class="brand-hirehelper">HireHelper</span> <span class="brand-ai">AI</span></h1>
    <div class="hero-subtitle-badge">AI-Powered Hybrid Applicant Tracking System (ATS)</div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# TAB 1: ATS DASHBOARD
# ==========================================
if menu == "📋 ATS Dashboard":
    st.markdown("<h3>📂 Candidate Resumes Upload</h3>", unsafe_allow_html=True)
    
    uploaded_files = st.file_uploader(
        "Upload Resume PDFs to evaluate (Multiple files supported)",
        type=["pdf"],
        accept_multiple_files=True,
        help="Upload applicant resumes in PDF format.",
        key="resume_uploader",
    )
    
    st.markdown("<h3>📄 Job Description Requirements</h3>", unsafe_allow_html=True)
    job_desc = st.text_area(
        "Paste the Job Description (include specific requirements like CGPA, Degree, Experience, and Skills)",
        height=200,
        value=st.session_state.job_description,
        placeholder="Enter Job Description requirements here...",
        key="jd_input"
    )
    st.session_state.job_description = job_desc
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        run_analysis = st.button("🚀 Run Intelligent Screening", use_container_width=True)
        
    if run_analysis:
        if not job_desc.strip():
            st.warning("⚠️ Please paste a Job Description before proceeding.")
        elif not uploaded_files:
            st.warning("⚠️ Please upload at least one resume PDF.")
        else:
            with st.spinner("🧠 Processing Resumes... Running structured extraction, rule-matching, and semantic analysis."):
                try:
                    results = analyze_candidates(
                        job_description=job_desc,
                        uploaded_files=uploaded_files,
                        weights=st.session_state.weights
                    )
                    st.session_state.results = results
                    st.session_state.chat_history = []
                    st.success("✅ Analysis completed successfully!")
                except Exception as e:
                    st.error(f"❌ Pipeline failed: {e}")
                    logger.exception(e)
                    
    if st.session_state.results:
        results = st.session_state.results
        
        st.divider()
        st.markdown("<h3>📈 Screening Summary Analytics</h3>", unsafe_allow_html=True)
        
        total_candidates = len(results)
        top_score = max(c["hybrid_score"] for c in results)
        avg_score = round(sum(c["hybrid_score"] for c in results) / total_candidates, 1)
        avg_skills = round(sum(len(c["matched_skills"]) for c in results) / total_candidates, 1)
        
        m_col1, m_col2, m_col3, m_col4 = st.columns(4)
        with m_col1:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-val'>{total_candidates}</div>
                <div class='metric-label'>Candidates Parsed</div>
            </div>
            """, unsafe_allow_html=True)
        with m_col2:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-val'>{top_score}%</div>
                <div class='metric-label'>Top Match Score</div>
            </div>
            """, unsafe_allow_html=True)
        with m_col3:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-val'>{avg_score}%</div>
                <div class='metric-label'>Average Match Score</div>
            </div>
            """, unsafe_allow_html=True)
        with m_col4:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-val'>{avg_skills}</div>
                <div class='metric-label'>Avg Required Skills Matched</div>
            </div>
            """, unsafe_allow_html=True)
            
        st.divider()
        st.markdown("<h3>🏆 Candidate Rankings</h3>", unsafe_allow_html=True)
        
        for candidate in results:
            badge_icon = "🔴"
            match_lvl = candidate.get("Match Level", "")
            badge_style = "background:rgba(239,68,68,0.18); border:1px solid #f87171; color:#f87171;"
            
            if "Tier 1" in match_lvl or "Excellent" in match_lvl:
                badge_icon = "🟢"
                badge_style = "background:rgba(197,248,108,0.18); border:1px solid #C5F86C; color:#C5F86C;"
            elif "Tier 2" in match_lvl or "Good" in match_lvl:
                badge_icon = "🟡"
                badge_style = "background:rgba(245,158,11,0.18); border:1px solid #fbbf24; color:#fbbf24;"
            elif "Tier 3" in match_lvl or "Average" in match_lvl:
                badge_icon = "🟠"
                badge_style = "background:rgba(249,115,22,0.18); border:1px solid #fb923c; color:#fb923c;"
                
            with st.container(border=True):
                col_h1, col_h2 = st.columns([3, 1])
                with col_h1:
                    st.markdown(f"### {badge_icon} Rank #{candidate['Rank']} — <span style='color:#C5F86C; font-weight:800;'>{candidate['name']}</span>", unsafe_allow_html=True)
                    st.markdown(f"<span style='color:#b4d4b2; font-size:0.9rem;'>📄 <b>File:</b> <span style='color:#e2f0e0;'>{candidate['Resume']}</span> | 📧 <b>Email:</b> <span style='color:#e2f0e0;'>{candidate['email'] or 'N/A'}</span> | 📞 <b>Phone:</b> <span style='color:#e2f0e0;'>{candidate['phone'] or 'N/A'}</span></span>", unsafe_allow_html=True)
                with col_h2:
                    st.markdown(f"<div style='text-align:right; margin-top:5px;'><span style='{badge_style} padding:7px 16px; border-radius:10px; font-weight:800; font-size:0.9rem;'>{candidate['Match Level']}</span></div>", unsafe_allow_html=True)
                
                progress_val = max(0.0, min(1.0, float(candidate['hybrid_score']) / 100.0))
                st.progress(progress_val)
                
                sub_items = [
                    f"🧠 <b>Semantic Similarity:</b> <span class='score-highlight-sem'>{candidate['semantic_score']}%</span>"
                ]
                if candidate.get('has_skills'):
                    sub_items.append(f"🛠️ <b>Required Skills:</b> <span class='score-highlight-skl'>{candidate['skill_score']}%</span>")
                if candidate.get('has_requirements'):
                    sub_items.append(f"📋 <b>Hard Requirements:</b> <span class='score-highlight-req'>{candidate['requirement_score']}%</span>")
                if candidate.get('has_bonus'):
                    sub_items.append(f"🎁 <b>Preferred Skills:</b> <span class='score-highlight-bon'>{candidate['bonus_score']}%</span>")

                st.markdown(f"<div class='score-breakdown-bar'>{' &nbsp;|&nbsp; '.join(sub_items)}</div>", unsafe_allow_html=True)
                
                st.divider()
                
                col_d1, col_d2 = st.columns([1, 1])
                with col_d1:
                    st.markdown("##### 🛠️ Key Skills Profile")
                    st.markdown("<span style='color:#C5F86C; font-weight:700; font-size:0.92rem;'>Required Skills Matched:</span>", unsafe_allow_html=True)
                    if candidate["matched_skills"]:
                        tags = " ".join(f"<span class='skill-tag-matched'>{s}</span>" for s in candidate["matched_skills"])
                        st.markdown(tags, unsafe_allow_html=True)
                    else:
                        st.write("_None matched_")
                        
                    st.markdown("<span style='color:#f87171; font-weight:700; font-size:0.92rem;'>Required Skills Missing:</span>", unsafe_allow_html=True)
                    if candidate["missing_skills"]:
                        tags = " ".join(f"<span class='skill-tag-missing'>{s}</span>" for s in candidate["missing_skills"])
                        st.markdown(tags, unsafe_allow_html=True)
                    else:
                        st.write("_None missing_")
                        
                    if candidate.get("matched_preferred"):
                        st.markdown("<span style='color:#c084fc; font-weight:700; font-size:0.92rem;'>Bonus/Preferred Skills Matched:</span>", unsafe_allow_html=True)
                        tags = " ".join(f"<span class='skill-tag-bonus'>{s}</span>" for s in candidate["matched_preferred"])
                        st.markdown(tags, unsafe_allow_html=True)
                    elif candidate.get("has_bonus"):
                        st.markdown("<span style='color:#c084fc; font-weight:700; font-size:0.92rem;'>Bonus/Preferred Skills Matched:</span>", unsafe_allow_html=True)
                        st.markdown("<span style='color:#94a3b8; font-size:0.88rem; font-style:italic;'>No bonus skills matched</span>", unsafe_allow_html=True)
                        
                with col_d2:
                    st.markdown("##### 📋 Hard Requirements Validation")
                    active_req_checks = {k: v for k, v in candidate["requirement_checks"].items() if v.get("status") != "N/A"}
                    if active_req_checks and candidate.get("has_requirements", True):
                        req_md = "| Requirement | Status | Details |\n| :--- | :--- | :--- |\n"
                        for req, check in active_req_checks.items():
                            status = check["status"]
                            status_icon = "✅ Pass" if status == "PASS" else "❌ Fail"
                            req_md += f"| **{req}** | {status_icon} | {check['details']} |\n"
                        st.markdown(req_md)
                    else:
                        st.info("ℹ️ No explicit hard requirements (CGPA, Experience, Graduation Year, Degree) were specified in this Job Description. Weighting dynamically assigned to Skills & Semantic match.")
                    
                st.divider()
                
                with st.expander("📝 AI Resume Summary"):
                    summary_text = candidate.get("Summary") or candidate.get("summary") or "# 📋 Executive Summary\nSummary evaluation available on dashboard metrics."
                    st.markdown(summary_text)
                    
                with st.expander("❓ Tailored Interview Questions"):
                    interview_text = candidate.get("interview_questions") or candidate.get("Interview Questions") or "### 1. 🛠️ Personalized Technical Questions\n- Walk through key technical projects listed on your resume."
                    st.markdown(interview_text)
            
        st.divider()
        st.markdown("<h3>📥 Export Screening Reports</h3>", unsafe_allow_html=True)
        
        csv_data = []
        for c in results:
            csv_data.append({
                "Rank": c["Rank"],
                "Name": c["name"],
                "Email": c["email"],
                "Phone": c["phone"],
                "Overall Hybrid Score (%)": c["hybrid_score"],
                "Semantic Similarity (%)": c["semantic_score"],
                "Required Skills Match (%)": c["skill_score"],
                "Requirements Match (%)": c["requirement_score"],
                "Bonus Skills Match (%)": c["bonus_score"],
                "Matched Skills": ", ".join(c["matched_skills"]),
                "Missing Skills": ", ".join(c["missing_skills"]),
                "Degree": c["degree"],
                "CGPA": c["cgpa"],
                "Experience": c["experience"]
            })
        df_export = pd.DataFrame(csv_data)
        
        e_col1, e_col2, e_col3 = st.columns(3)
        with e_col1:
            st.download_button(
                label="📥 Download CSV Report",
                data=df_export.to_csv(index=False),
                file_name="ATS_Candidate_Rankings.csv",
                mime="text/csv",
                use_container_width=True
            )
        with e_col2:
            st.download_button(
                label="📥 Download JSON Report",
                data=json.dumps(results, indent=2),
                file_name="ATS_Candidate_Rankings.json",
                mime="application/json",
                use_container_width=True
            )
        with e_col3:
            md_rep = "# HireHelper AI — Candidate Screening Report\n\n"
            md_rep += f"Generated on: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            md_rep += "## Candidate Rankings\n"
            for c in results:
                md_rep += f"### Rank #{c['Rank']}: {c['name']} (Score: {c['hybrid_score']}%)\n"
                md_rep += f"- **File**: {c['Resume']} | **Email**: {c['email']} | **Phone**: {c['phone']}\n"
                md_rep += f"- **Match Level**: {c['Match Level']}\n"
                md_rep += f"- **Scores**: Semantic {c['semantic_score']}%, Skills {c['skill_score']}%, Requirements {c['requirement_score']}%, Bonus {c['bonus_score']}%\n"
                md_rep += f"- **Education**: {c['degree']} (CGPA: {c['cgpa']}) | **Experience**: {c['experience']}\n"
                md_rep += f"- **Matched Skills**: {', '.join(c['matched_skills'])}\n"
                md_rep += f"- **Missing Skills**: {', '.join(c['missing_skills'])}\n"
                md_rep += f"- **AI Summary**:\n{c['Summary']}\n"
                md_rep += f"- **Interview Questions**:\n{c['interview_questions']}\n"
                md_rep += "---\n\n"
                
            st.download_button(
                label="📥 Download Markdown Summary",
                data=md_rep,
                file_name="ATS_Candidate_Report.md",
                mime="text/markdown",
                use_container_width=True
            )


# ==========================================
# TAB 2: CANDIDATE COMPARISON
# ==========================================
elif menu == "⚖️ Candidate Comparison":
    st.subheader("⚖️ Side-by-Side Candidate Comparison")
    
    if not st.session_state.results:
        st.warning("⚠️ No active analysis found. Please upload resumes and run the analysis on the 'ATS Dashboard' first, or load a run from 'Analysis History'.")
    else:
        results = st.session_state.results
        names = [c["name"] for c in results]
        
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            cand_a_name = st.selectbox("Select Candidate A", names, index=0)
        with col_c2:
            cand_b_name = st.selectbox("Select Candidate B", names, index=min(1, len(names)-1))
            
        if cand_a_name == cand_b_name:
            st.info("💡 Select two different candidates to see their side-by-side comparison.")
        else:
            cand_a = next(c for c in results if c["name"] == cand_a_name)
            cand_b = next(c for c in results if c["name"] == cand_b_name)
            
            comp_data = compare_candidates_structured(cand_a, cand_b)
            df_comp = pd.DataFrame(comp_data)
            
            st.divider()
            st.markdown("##### 📊 Metric Matrix Comparison")
            
            st.dataframe(
                df_comp,
                hide_index=True,
                use_container_width=True
            )
            
            st.divider()
            st.markdown("##### 🧠 AI Recruiter Comparative Analysis & Recommendation")
            with st.spinner("🤖 Consulting AI Recruiter Assistant..."):
                recommendation = generate_comparison_recommendation(
                    cand_a=cand_a,
                    cand_b=cand_b,
                    job_description=st.session_state.job_description
                )
                st.markdown(recommendation)


# ==========================================
# TAB 3: RECRUITER ASSISTANT
# ==========================================
elif menu == "💬 Recruiter Assistant":
    st.subheader("💬 AI Recruiter Chat Assistant")
    
    if not st.session_state.results:
        st.warning("⚠️ No active analysis found. Please upload resumes and run the analysis on the 'ATS Dashboard' first, or load a run from 'Analysis History'.")
    else:
        st.info("💡 Ask questions about the parsed candidates pool. Examples: \n"
                "- *'Which candidates have experience with Docker or AWS?'*\n"
                "- *'Why is the top candidate ranked first?'*\n"
                "- *'Summarize the education background of all candidates.'*")
        
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                
        question = st.chat_input("Ask a question about the candidates...")
        if question:
            with st.chat_message("user"):
                st.markdown(question)
            st.session_state.chat_history.append({"role": "user", "content": question})
            
            with st.chat_message("assistant"):
                with st.spinner("🤖 Analyzing pool..."):
                    answer = ask_recruiter_assistant(
                        question=question,
                        candidates_list=st.session_state.results,
                        job_description=st.session_state.job_description,
                        chat_history=st.session_state.chat_history[:-1]
                    )
                    st.markdown(answer)
            st.session_state.chat_history.append({"role": "assistant", "content": answer})


# ==========================================
# TAB 4: ANALYSIS HISTORY
# ==========================================
elif menu == "📜 Analysis History":
    st.subheader("📜 Saved Analysis Runs")
    
    runs = get_all_runs()
    
    if not runs:
        st.info("📂 No previous runs found in the database. When you run analysis on the Dashboard, it will be saved here automatically.")
    else:
        st.write("Browse and reload past screening runs from the SQLite history database:")
        
        for r in runs:
            run_id = r["run_id"]
            timestamp = r["timestamp"]
            jd_snippet = r["job_description"][:100] + "..."
            
            col_r1, col_r2, col_r3 = st.columns([5, 1, 1])
            with col_r1:
                st.markdown(f"**Run #{run_id}** — *{timestamp}*\n\n`Job Description`: {jd_snippet}")
            with col_r2:
                load_btn = st.button("📂 Load", key=f"load_{run_id}", use_container_width=True)
            with col_r3:
                del_btn = st.button("🗑️ Delete", key=f"del_{run_id}", use_container_width=True)
                
            if load_btn:
                run_details = get_run_details(run_id)
                if run_details:
                    st.session_state.results = run_details["candidates"]
                    st.session_state.job_description = run_details["meta"]["job_description"]
                    st.session_state.active_run_id = run_id
                    st.session_state.chat_history = []
                    st.success(f"✅ Loaded Run #{run_id} successfully! You can view rankings in the 'ATS Dashboard' tab, compare in the 'Candidate Comparison' tab, or chat in the 'Recruiter Assistant' tab.")
                    st.rerun()
                    
            if del_btn:
                delete_run(run_id)
                st.success(f"🗑️ Run #{run_id} deleted successfully.")
                st.rerun()
            st.divider()