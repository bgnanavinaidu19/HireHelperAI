import streamlit as st
from modules.pipeline import analyze_candidates

st.set_page_config(
    page_title="HireHelper AI",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 HireHelper AI")
st.subheader("AI-Powered Resume Screening System")

st.divider()

# -------------------------------
# Job Description
# -------------------------------
st.header("📄 Job Description")

job_description = st.text_area(
    "Paste the Job Description",
    height=220,
    placeholder="Paste the complete Job Description here..."
)

st.divider()

# -------------------------------
# Upload Resumes
# -------------------------------
st.header("📂 Upload Candidate Resumes")

uploaded_files = st.file_uploader(
    "Upload one or more resumes (PDF)",
    type=["pdf"],
    accept_multiple_files=True
)

if uploaded_files:
    st.success(f"{len(uploaded_files)} resume(s) uploaded.")

    for file in uploaded_files:
        st.write("📄", file.name)

st.divider()

# -------------------------------
# Analyze Button
# -------------------------------
analyze = st.button(
    "🚀 Analyze Candidates",
    use_container_width=True
)

# -------------------------------
# Backend Analysis
# -------------------------------
if analyze:

    if not job_description.strip():
        st.warning("Please enter a Job Description.")

    elif not uploaded_files:
        st.warning("Please upload at least one resume.")

    else:

        with st.spinner("Analyzing resumes... Please wait."):

            results = analyze_candidates(
                job_description,
                uploaded_files
            )

        st.success("Analysis Completed Successfully!")

        st.divider()

        st.header("🏆 Candidate Rankings")

        for candidate in results:

            st.subheader(
                f"#{candidate['Rank']} - {candidate['Resume']}"
            )

            st.write(
                f"**Similarity Score:** {candidate['Similarity Score']}%"
            )

            st.write(
                f"**Match Level:** {candidate['Match Level']}"
            )

            st.write("### ✅ Matched Skills")

            if candidate["Matched Skills"]:
                for skill in candidate["Matched Skills"]:
                    st.write(f"✔ {skill}")
            else:
                st.write("No matched skills found.")

            st.write("### ❌ Missing Skills")

            if candidate["Missing Skills"]:
                for skill in candidate["Missing Skills"]:
                    st.write(f"✘ {skill}")
            else:
                st.write("No missing skills.")

            st.write("### 🤖 AI Resume Summary")

            st.write(candidate["Summary"])

            st.divider()