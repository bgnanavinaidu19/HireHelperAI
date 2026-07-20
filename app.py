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

# ---- Custom CSS for Premium Glassmorphism Theme ----
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&display=swap" rel="stylesheet" />
<style>
    /* Styling overrides */
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    /* Premium Header */
    .hero {
        text-align: center;
        padding: 2.5rem 1rem;
        background: linear-gradient(135deg, rgba(0, 191, 165, 0.1), rgba(108, 92, 231, 0.1));
        border-radius: 16px;
        margin-bottom: 2rem;
        border: 1px solid rgba(255, 255, 255, 0.05);
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        backdrop-filter: blur(8px);
    }
    .hero h1 {
        font-size: 3.2rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
        background: linear-gradient(90deg, #00bfa5, #6c5ce7);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .hero h2 {
        font-size: 1.4rem;
        font-weight: 400;
        color: #b0b0c0;
        margin-top: 0;
    }
    
    /* Metrics section */
    .metric-card {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    .metric-val {
        font-size: 2rem;
        font-weight: 700;
        color: #00bfa5;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #a0a0b0;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    /* Glassmorphic Cards */
    .card {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 16px;
        padding: 1.8rem;
        margin-bottom: 1.8rem;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.2);
        backdrop-filter: blur(8px);
        transition: transform 0.3s, border 0.3s;
    }
    .card:hover {
        transform: translateY(-2px);
        border: 1px solid rgba(0, 191, 165, 0.3);
    }
    
    /* Badges */
    .badge-excellent {
        background: rgba(0, 191, 165, 0.15);
        color: #00bfa5;
        border: 1px solid #00bfa5;
        padding: 3px 10px;
        border-radius: 8px;
        font-weight: 600;
    }
    .badge-good {
        background: rgba(255, 171, 0, 0.15);
        color: #ffab00;
        border: 1px solid #ffab00;
        padding: 3px 10px;
        border-radius: 8px;
        font-weight: 600;
    }
    .badge-average {
        background: rgba(255, 110, 64, 0.15);
        color: #ff6e40;
        border: 1px solid #ff6e40;
        padding: 3px 10px;
        border-radius: 8px;
        font-weight: 600;
    }
    .badge-weak {
        background: rgba(255, 23, 68, 0.15);
        color: #ff1744;
        border: 1px solid #ff1744;
        padding: 3px 10px;
        border-radius: 8px;
        font-weight: 600;
    }
    
    /* Skills styling */
    .skill-tag-matched {
        display: inline-block;
        background: rgba(0, 191, 165, 0.1);
        color: #00bfa5;
        border: 1px solid rgba(0, 191, 165, 0.2);
        padding: 4px 10px;
        border-radius: 6px;
        margin: 3px;
        font-size: 0.85rem;
    }
    .skill-tag-missing {
        display: inline-block;
        background: rgba(255, 23, 68, 0.08);
        color: #ff1744;
        border: 1px solid rgba(255, 23, 68, 0.15);
        padding: 4px 10px;
        border-radius: 6px;
        margin: 3px;
        font-size: 0.85rem;
    }
    .skill-tag-bonus {
        display: inline-block;
        background: rgba(108, 92, 231, 0.1);
        color: #a29bfe;
        border: 1px solid rgba(108, 92, 231, 0.2);
        padding: 4px 10px;
        border-radius: 6px;
        margin: 3px;
        font-size: 0.85rem;
    }
    
    /* Table styling for requirement checks */
    .req-table {
        width: 100%;
        border-collapse: collapse;
        margin-top: 10px;
    }
    .req-table th {
        text-align: left;
        padding: 10px;
        background: rgba(255,255,255,0.02);
        border-bottom: 2px solid rgba(255,255,255,0.06);
        color: #a0a0b0;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .req-table td {
        padding: 12px 10px;
        border-bottom: 1px solid rgba(255,255,255,0.04);
        font-size: 0.9rem;
    }
    
    /* Custom progress bar */
    .custom-progress {
        height: 10px;
        border-radius: 5px;
        background: rgba(255, 255, 255, 0.05);
        overflow: hidden;
        margin-top: 8px;
        border: 1px solid rgba(255,255,255,0.03);
    }
    .custom-progress-fill {
        height: 100%;
        background: linear-gradient(90deg, #00bfa5, #6c5ce7);
        border-radius: 5px;
    }
</style>
""", unsafe_allow_html=True)

# ---- Sidebar Navigation & Controls ----
with st.sidebar:
    st.image("https://img.icons8.com/nolan/96/artificial-intelligence.png", width=70)
    st.title("HireHelper AI")
    st.subheader("Navigation")
    
    menu = st.radio(
        "",
        ["📋 ATS Dashboard", "⚖️ Candidate Comparison", "💬 Recruiter Assistant", "📜 Analysis History"],
        label_visibility="collapsed"
    )
    
    st.divider()
    
    # Custom Weight Configuration
    st.subheader("⚙️ Scoring Configuration")
    st.info("Tune weights for the Hybrid Match Score. Scores dynamically normalize to sum up to 100%.")
    
    w_sem = st.slider("Semantic Similarity Weight", 0.0, 1.0, st.session_state.weights.get("semantic", 0.35), 0.05)
    w_skl = st.slider("Required Skills Weight", 0.0, 1.0, st.session_state.weights.get("skills", 0.40), 0.05)
    w_req = st.slider("Requirements Validation Weight", 0.0, 1.0, st.session_state.weights.get("requirements", 0.20), 0.05)
    w_bon = st.slider("Bonus Skills Weight", 0.0, 1.0, st.session_state.weights.get("bonus", 0.05), 0.05)
    
    # Calculate sum and normalize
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

# ---- Main Layout / Header ----
st.markdown("""
<div class="hero">
    <h1>HireHelper AI</h1>
    <h2>AI-Powered Hybrid Applicant Tracking System (ATS)</h2>
</div>
""", unsafe_allow_html=True)


# ==========================================
# TAB 1: ATS DASHBOARD
# ==========================================
if menu == "📋 ATS Dashboard":
    st.subheader("📂 Candidate Resumes Upload")
    
    uploaded_files = st.file_uploader(
        "Upload Resume PDFs to evaluate (Multiple files supported)",
        type=["pdf"],
        accept_multiple_files=True,
        help="Upload applicant resumes in PDF format.",
        key="resume_uploader",
    )
    
    st.subheader("📄 Job Description Requirements")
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
                    # Execute pipeline with custom weights
                    results = analyze_candidates(
                        job_description=job_desc,
                        uploaded_files=uploaded_files,
                        weights=st.session_state.weights
                    )
                    st.session_state.results = results
                    st.session_state.chat_history = []  # reset chat for new runs
                    st.success("✅ Analysis completed successfully!")
                except Exception as e:
                    st.error(f"❌ Pipeline failed: {e}")
                    logger.exception(e)
                    
    # Render results if available
    if st.session_state.results:
        results = st.session_state.results
        
        st.divider()
        st.subheader("📈 Screening Summary Analytics")
        
        # Calculate summary metrics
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
        st.subheader("🏆 Candidate Rankings")
        
        for candidate in results:
            # Set badge style based on Match Level
            badge_icon = "🔴"
            match_lvl = candidate.get("Match Level", "")
            if "Tier 1" in match_lvl or "Excellent" in match_lvl:
                badge_icon = "🟢"
            elif "Tier 2" in match_lvl or "Good" in match_lvl:
                badge_icon = "🟡"
            elif "Tier 3" in match_lvl or "Average" in match_lvl:
                badge_icon = "🟠"
                
            # Render card using native Streamlit container
            with st.container(border=True):
                # Header row
                col_h1, col_h2 = st.columns([3, 1])
                with col_h1:
                    st.markdown(f"### {badge_icon} Rank #{candidate['Rank']} — {candidate['name']}")
                    st.markdown(f"<span style='color:#a0a0b0; font-size:0.9rem;'>📄 File: {candidate['Resume']} | 📧 Email: {candidate['email']} | 📞 Phone: {candidate['phone']}</span>", unsafe_allow_html=True)
                with col_h2:
                    st.markdown(f"<div style='text-align:right; margin-top:5px;'><span style='background:rgba(255,255,255,0.05); padding:6px 12px; border-radius:8px; font-weight:bold; font-size:0.9rem;'>{candidate['Match Level']}</span></div>", unsafe_allow_html=True)
                
                # Overall Match Progress Bar
                progress_val = max(0.0, min(1.0, float(candidate['hybrid_score']) / 100.0))
                st.progress(progress_val)
                
                # Component scores details
                req_display = f"{candidate['requirement_score']}%" if candidate.get('has_requirements', True) else "N/A (not specified)"
                bonus_display = f"{candidate['bonus_score']}%" if candidate.get('has_bonus', True) else "N/A (not specified)"
                skill_display = f"{candidate['skill_score']}%" if candidate.get('has_skills', True) else "N/A (not specified)"
                st.markdown(
                    f"<div style='font-size:0.85rem; color:#b0b0c0; margin-bottom:1rem;'>"
                    f"🧠 Semantic Similarity: <b>{candidate['semantic_score']}%</b> &nbsp;|&nbsp; "
                    f"🛠️ Required Skills: <b>{skill_display}</b> &nbsp;|&nbsp; "
                    f"📋 Hard Requirements: <b>{req_display}</b> &nbsp;|&nbsp; "
                    f"🎁 Preferred Skills: <b>{bonus_display}</b>"
                    f"</div>", 
                    unsafe_allow_html=True
                )
                
                st.divider()
                
                # Subcard content
                col_d1, col_d2 = st.columns([1, 1])
                with col_d1:
                    # Skills Display
                    st.markdown("##### 🛠️ Key Skills Profile")
                    st.markdown("**Required Skills Matched:**")
                    if candidate["matched_skills"]:
                        tags = "".join(f"<span class='skill-tag-matched'>{s}</span>" for s in candidate["matched_skills"])
                        st.markdown(tags, unsafe_allow_html=True)
                    else:
                        st.write("_None matched_")
                        
                    st.markdown("**Required Skills Missing:**")
                    if candidate["missing_skills"]:
                        tags = "".join(f"<span class='skill-tag-missing'>{s}</span>" for s in candidate["missing_skills"])
                        st.markdown(tags, unsafe_allow_html=True)
                    else:
                        st.write("_None missing_")
                        
                    st.markdown("**Bonus/Preferred Skills Matched:**")
                    if candidate.get("matched_preferred"):
                        tags = "".join(f"<span class='skill-tag-bonus'>{s}</span>" for s in candidate["matched_preferred"])
                        st.markdown(tags, unsafe_allow_html=True)
                    else:
                        st.write("_None matched_")
                        
                with col_d2:
                    # Requirements validation using a clean markdown table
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
                
                # Expanders for Summaries & Interview Questions
                with st.expander("📝 AI Resume Summary"):
                    st.markdown(candidate["Summary"])
                    
                with st.expander("❓ Tailored Interview Questions"):
                    st.markdown(candidate["interview_questions"])
            
        # Export Buttons
        st.divider()
        st.subheader("📥 Export Screening Reports")
        
        # Prepare CSV Data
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
        
        # Export options columns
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
            # Markdown Report Generation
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
            
            # Structured attributes table
            comp_data = compare_candidates_structured(cand_a, cand_b)
            df_comp = pd.DataFrame(comp_data)
            
            st.divider()
            st.markdown("##### 📊 Metric Matrix Comparison")
            
            # Format comparison table visually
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
        
        # Display chat history
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                
        # Chat input
        question = st.chat_input("Ask a question about the candidates...")
        if question:
            # Display user question
            with st.chat_message("user"):
                st.markdown(question)
            st.session_state.chat_history.append({"role": "user", "content": question})
            
            # Generate and display assistant answer
            with st.chat_message("assistant"):
                with st.spinner("🤖 Analyzing pool..."):
                    answer = ask_recruiter_assistant(
                        question=question,
                        candidates_list=st.session_state.results,
                        job_description=st.session_state.job_description,
                        chat_history=st.session_state.chat_history[:-1] # exclude current question
                    )
                    st.markdown(answer)
            st.session_state.chat_history.append({"role": "assistant", "content": answer})


# ==========================================
# TAB 4: ANALYSIS HISTORY
# ==========================================
elif menu == "📜 Analysis History":
    st.subheader("📜 Saved Analysis Runs")
    
    # Reload listings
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
                    st.session_state.chat_history = []  # reset chat history
                    st.success(f"✅ Loaded Run #{run_id} successfully! You can view rankings in the 'ATS Dashboard' tab, compare in the 'Candidate Comparison' tab, or chat in the 'Recruiter Assistant' tab.")
                    st.rerun()
                    
            if del_btn:
                delete_run(run_id)
                st.success(f"🗑️ Run #{run_id} deleted successfully.")
                st.rerun()
            st.divider()