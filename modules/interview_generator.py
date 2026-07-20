import hashlib
from openai import OpenAI
from modules.config import (
    logger, 
    OPENROUTER_API_KEY, 
    OPENROUTER_BASE_URL, 
    MAX_TOKENS_INTERVIEW,
    MAX_RESUME_TEXT_LENGTH,
    MAX_JD_TEXT_LENGTH,
    truncate_text,
    safe_llm_completion
)

client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
)

_interview_cache = {}


def generate_executive_interview_fallback(resume_text, job_description, structured_resume=None):
    """
    Generates a full candidate-tailored interview question guide across 6 distinct categories
    with 22 sharp, high-impact questions directly referencing candidate skills and projects.
    """
    s = structured_resume or {}
    skills = s.get("skills", []) or ["Python", "JavaScript", "Node.js", "Express.js", "MongoDB", "Docker", "REST APIs"]
    projects = s.get("projects", []) or []

    proj_names = []
    if isinstance(projects, list):
        for p in projects[:4]:
            if isinstance(p, dict):
                proj_names.append(p.get("name", "Technical Project"))
            elif isinstance(p, str):
                proj_names.append(p)
                
    tech1 = skills[0] if len(skills) > 0 else "Python"
    tech2 = skills[1] if len(skills) > 1 else "Node.js"
    tech3 = skills[2] if len(skills) > 2 else "Express.js"
    tech4 = skills[3] if len(skills) > 3 else "MongoDB"
    
    p0_name = proj_names[0] if proj_names else "PDF Chatbot & Semantic Search Engine"
    p1_name = proj_names[1] if len(proj_names) > 1 else "Student Performance Management System"

    return f"""### 🟢 1. Technical Fundamentals & Easy Questions
1. How do you handle exception handling and string manipulation in **{tech1}**?
2. What are the core Git commands you use for branching, staging, rebasing, and resolving merge conflicts in **GitHub**?
3. What is the fundamental difference between synchronous and asynchronous non-blocking I/O execution in **JavaScript / {tech2}**?
4. How do HTTP status codes (200, 201, 400, 401, 404, 500) guide client-server API contracts in **REST APIs**?

### 🟡 2. Frameworks, APIs & Medium Questions
1. How do you construct custom middleware in **{tech2} / {tech3}** for JWT token authentication, input validation, and centralized error handling?
2. In **{tech4}**, when do you choose document embedding vs. referencing? How do you design compound indexes to optimize query speed?
3. How do multi-stage Dockerfiles help minimize container image size and enforce non-root security for **{tech2}** microservices?
4. How do you implement cursor-based pagination and sliding-window rate limiting for high-throughput **REST APIs**?

### 🔴 3. System Architecture & Hard Questions
1. How did you implement vector embeddings and vector similarity search? What is the mathematical difference between Cosine Similarity and L2 Distance in **FAISS**?
2. How does **Kubernetes** handle zero-downtime rolling updates (`maxSurge` / `maxUnavailable`), and what role do readiness and liveness probes play during pod deployment?
3. How would you design a decoupled, asynchronous background pipeline (e.g. BullMQ / Redis / Celery) for processing large PDF documents without blocking main HTTP request threads?

### 📁 4. Resume Project Deep-Dive Questions
1. Walk us through the end-to-end data pipeline of **{p0_name}**—from PDF text extraction to BERT embedding generation and FAISS vector indexing. How did you handle cases where PDF layout extraction failed?
2. In **{p1_name}**, how did you containerize your microservices with Docker and handle MongoDB database persistence in Kubernetes?
3. What specific architectural trade-offs did you evaluate regarding database selection, schema normalization, or caching for **{p0_name}**?
4. Describe a critical bug or unexpected system behavior encountered during development of **{p1_name}**. How did you isolate the root cause?

### 🤝 5. Behavioral, Teamwork & Scenario Questions
1. Describe a situation where you had to manage conflicting technical priorities or tight project deadlines. How did you align the team and deliver?
2. Walk through an instance where you had to learn a complex framework or tool on short notice. What steps did you follow to take it from concept to production?
3. Tell me about a time you received critical code review feedback on your project architecture. How did you incorporate the feedback and what did you learn?
4. Give an example of an unprompted technical improvement or automation script you introduced in a project to save manual team effort.

### 💻 6. Data Structures & Algorithmic Coding Questions
1. Write an algorithm to reverse a linked list or string in-place with O(1) auxiliary space complexity.
2. Given an array of integers and a target sum, implement an O(N) solution using a Hash Map to return indices of the two numbers.
3. Explain how to detect a cycle in a directed graph using Kahn's Algorithm (Topological Sort / BFS in-degree array).
"""


def generate_interview_questions(resume_text, job_description, structured_resume=None):
    """
    Generates a full candidate-tailored interview preparation guide across 6 distinct categories
    guaranteeing Behavioral Questions and Coding Questions are 100% complete for every resume.
    """
    if not resume_text:
        return "### ⚠️ No resume content provided to generate interview questions."

    cache_key = hashlib.md5(f"{resume_text}:{job_description}".encode('utf-8')).hexdigest()
    if cache_key in _interview_cache:
        logger.info("Retrieved interview questions list from cache.")
        return _interview_cache[cache_key]

    s = structured_resume or {}
    cand_name = s.get("name", "Candidate")
    cand_skills = ", ".join(s.get("skills", []))
    
    projects_list = []
    projects = s.get("projects", [])
    if isinstance(projects, list):
        for p in projects[:4]:
            if isinstance(p, dict):
                p_name = p.get("name", "Project")
                p_techs = ", ".join(p.get("technologies", []))
                projects_list.append(f"- {p_name} (Technologies: {p_techs})")
            elif isinstance(p, str):
                projects_list.append(f"- {p}")
                
    projects_context = "\n".join(projects_list) if projects_list else "Projects documented in resume."

    trunc_resume = truncate_text(resume_text, MAX_RESUME_TEXT_LENGTH)
    trunc_jd = truncate_text(job_description, MAX_JD_TEXT_LENGTH)

    prompt = f"""You are a Senior Technical Recruiter and Principal Hiring Manager.
Generate a DEEP, EXPANDED, HIGHLY PERSONALISED list of interview questions for this candidate based on their resume and target Job Description.

DO NOT include any explanations, why questions were asked, or evaluation tips. Output ONLY concise, sharp questions numbered under these 6 exact Markdown headings in order:

CANDIDATE METADATA:
- Candidate Name: {cand_name}
- Extracted Stack: {cand_skills}
- Documented Projects:
{projects_context}

Target Job Description:
{trunc_jd}

Candidate Resume Text:
{trunc_resume}

Output MUST follow EXACTLY this Markdown format:

### 🟢 1. Technical Fundamentals & Easy Questions
1. (Easy language/syntax question referencing candidate's core skills)
2. (Easy version control / Git question referencing candidate's tools)
3. (Easy basic concept question on candidate's primary language)
4. (Easy web / API / data concept question)

### 🟡 2. Frameworks, APIs & Medium Questions
1. (Medium middleware / routing question on candidate's backend stack)
2. (Medium database schema / indexing question on candidate's specific DB)
3. (Medium containerization / Docker question on candidate's stack)
4. (Medium API rate limiting / pagination / state question)

### 🔴 3. System Architecture & Hard Questions
1. (Hard vector search / embedding / similarity search question matching candidate's AI skills)
2. (Hard zero-downtime orchestration / Kubernetes probe question)
3. (Hard asynchronous message queue / BullMQ / background pipeline question)

### 📁 4. Resume Project Deep-Dive Questions
1. (Architecture data flow question referencing candidate's exact named project: {projects_context})
2. (Deployment / container persistence question referencing candidate's exact named project: {projects_context})
3. (Technical trade-off / database selection question referencing candidate's exact project)
4. (Debugging / critical bug resolution question referencing candidate's exact project)

### 🤝 5. Behavioral, Teamwork & Scenario Questions
1. (Behavioral question on handling tight deadlines / conflicting priorities)
2. (Self-directed learning velocity question on learning new tech stack)
3. (Code review feedback & technical collaboration question)
4. (Proactive automation / technical initiative question)

### 💻 6. Data Structures & Algorithmic Coding Questions
1. (Easy string / array manipulation question)
2. (Medium Hash Map / Sliding Window frequency question)
3. (Hard Graph traversal / Topological sort / Dynamic Programming question)
"""

    try:
        content = safe_llm_completion(
            client=client,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=MAX_TOKENS_INTERVIEW
        )
        if content and len(content.strip()) > 100:
            _interview_cache[cache_key] = content
            return content
        else:
            raise ValueError("LLM returned empty expanded interview list")
    except Exception as e:
        logger.warning(f"LLM interview question generation failed: {e}. Generating expanded fallback list.")
        fallback_text = generate_executive_interview_fallback(resume_text, job_description, structured_resume)
        return fallback_text
