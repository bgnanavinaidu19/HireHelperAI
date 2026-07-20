import re
from modules.config import logger

# Comprehensive recruiter-grade skill aliases
skill_aliases = {
    "Java": ["Java", "Core Java", "J2EE"],
    "Python": ["Python", "Python 3", "Python3", "Py"],
    "C++": ["C++", "CPP"],
    "C#": ["C#", "C-Sharp", ".NET"],
    "Spring Boot": ["Spring Boot", "SpringBoot", "Spring Framework", "Spring"],
    "REST APIs": ["REST API", "REST APIs", "RESTful API", "RESTful APIs", "REST", "Web APIs", "API Development"],
    "SQL": ["SQL", "MySQL", "PostgreSQL", "Postgres", "SQLite", "T-SQL", "PL/SQL"],
    "NoSQL": ["NoSQL", "MongoDB", "Mongo", "Cassandra", "DynamoDB"],
    "AWS": ["AWS", "Amazon Web Services", "EC2", "S3", "Lambda"],
    "Azure": ["Azure", "Microsoft Azure"],
    "GCP": ["GCP", "Google Cloud", "Google Cloud Platform"],
    "Docker": ["Docker", "Containerization", "Containers"],
    "Kubernetes": ["Kubernetes", "K8s", "Container Orchestration"],
    "Git": ["Git", "GitHub", "GitLab", "Version Control"],
    "Linux": ["Linux", "Unix", "Bash", "Shell"],
    "Microservices": ["Microservices", "Microservice Architecture", "SOA"],
    "React": ["React", "ReactJS", "React.js", "React Native"],
    "Angular": ["Angular", "AngularJS", "Angular 2+"],
    "Vue": ["Vue", "VueJS", "Vue.js"],
    "Node.js": ["Node.js", "NodeJS", "Node", "Express.js", "Express"],
    "Full Stack Development": ["Full Stack", "Fullstack", "Full Stack Development", "Full Stack Developer", "Full-Stack"],
    "Backend Development": ["Backend", "Back-end", "Backend Development", "Backend Engineer", "Server-Side"],
    "Frontend Development": ["Frontend", "Front-end", "Frontend Development", "Frontend Engineer", "UI/UX"],
    "AI/ML": ["AI/ML", "AI", "ML", "Artificial Intelligence", "Machine Learning", "Deep Learning"],
    "NLP": ["NLP", "Natural Language Processing", "Text Mining", "NLTK", "Spacy"],
    "Data Science": ["Data Science", "Data Analytics", "Pandas", "NumPy", "Scikit-Learn"],
    "Semantic Search": ["Semantic Search", "Vector Search", "FAISS", "Embeddings", "Milvus", "Pinecone"],
    "LLM / Transformers": ["LLM", "Transformers", "BERT", "GPT", "Hugging Face", "HuggingFace", "Large Language Models"],
    "CI/CD": ["CI/CD", "Jenkins", "GitHub Actions", "DevOps"],
    "System Design": ["System Design", "Scalable Systems", "High Availability", "Distributed Systems"]
}


def extract_required_skills(job_description):
    """
    Extract required skills from the Job Description (Legacy/utility function).
    """
    required_skills = []

    for skill, aliases in skill_aliases.items():
        for alias in aliases:
            if re.search(r"\b" + re.escape(alias) + r"\b", job_description, re.IGNORECASE):
                required_skills.append(skill)
                break

    return required_skills


def match_skills(resume_text, required_skills):
    """
    Match resume skills with Job Description skills (Legacy function).
    """
    matched = []
    missing = []

    for skill in required_skills:
        found = False
        aliases = skill_aliases.get(skill, [skill])
        for alias in aliases:
            if re.search(r"\b" + re.escape(alias) + r"\b", resume_text, re.IGNORECASE):
                found = True
                break

        if found:
            matched.append(skill)
        else:
            missing.append(skill)

    return matched, missing


# ==========================================
# Recruiter-Grade Skill Normalization & Matcher
# ==========================================

def normalize_skill_name(name):
    """
    Normalizes a skill name by lowercasing, stripping punctuation, and mapping synonyms.
    """
    if not name:
        return ""
    
    cleaned = name.lower().strip()
    cleaned = re.sub(r"[^a-z0-9+#/]", "", cleaned)
    
    synonyms = {
        "nodejs": "node.js",
        "node": "node.js",
        "expressjs": "node.js",
        "express": "node.js",
        "reactjs": "react",
        "react": "react",
        "angularjs": "angular",
        "springboot": "spring boot",
        "spring": "spring boot",
        "restapi": "rest apis",
        "restapis": "rest apis",
        "restfulapi": "rest apis",
        "restfulapis": "rest apis",
        "aws": "aws",
        "amazonwebservices": "aws",
        "azure": "azure",
        "microsoftazure": "azure",
        "k8s": "kubernetes",
        "github": "git",
        "gitlab": "git",
        "git": "git",
        "gcp": "gcp",
        "googlecloudplatform": "gcp",
        "ml": "machine learning",
        "machinelearning": "machine learning",
        "ai": "artificial intelligence",
        "artificialintelligence": "artificial intelligence",
        "aiml": "ai/ml",
        "nlp": "nlp",
        "naturallanguageprocessing": "nlp",
        "fullstack": "full stack development",
        "fullstackdevelopment": "full stack development",
        "fullstackdeveloper": "full stack development",
        "postgres": "sql",
        "postgresql": "sql",
        "mysql": "sql",
        "sqlite": "sql",
        "mongodb": "nosql",
        "nosql": "nosql",
        "huggingface": "llm / transformers",
        "bert": "llm / transformers",
        "faiss": "semantic search"
    }
    return synonyms.get(cleaned, cleaned)


def _split_compound_skill(skill):
    """
    Splits compound skills like 'AI/ML' or 'Full Stack Development / Machine Learning' into sub-components.
    """
    if not skill:
        return []
    parts = re.split(r"[/,&]| and ", str(skill))
    return [p.strip() for p in parts if p.strip()]


def _is_single_skill_matched(target_skill, candidate_skills, candidate_norm, candidate_lower_set):
    target_norm = normalize_skill_name(target_skill)
    target_lower = target_skill.lower().strip()
    
    # 1. Direct canonical normalized match
    if target_norm and target_norm in candidate_norm:
        return True
        
    # 2. Direct case-insensitive match
    if target_lower in candidate_lower_set:
        return True

    # 3. Alias dictionary check
    for canonical_name, aliases in skill_aliases.items():
        if target_norm == normalize_skill_name(canonical_name) or target_lower == canonical_name.lower():
            for alias in aliases:
                alias_lower = alias.lower()
                alias_norm = normalize_skill_name(alias)
                if alias_norm in candidate_norm or alias_lower in candidate_lower_set:
                    return True
                for cand_str in candidate_lower_set:
                    if re.search(r"\b" + re.escape(alias_lower) + r"\b", cand_str):
                        return True

    # 4. Token & Substring / Word Boundary fallback
    if target_norm and len(target_norm) > 2:
        for cand_norm in candidate_norm.keys():
            if target_norm in cand_norm or cand_norm in target_norm:
                return True

    for cand_str in candidate_lower_set:
        if target_lower and len(target_lower) > 2:
            if re.search(r"\b" + re.escape(target_lower) + r"\b", cand_str):
                return True
                
    return False


def _is_skill_matched(target_skill, candidate_skills, candidate_norm, candidate_lower_set):
    """
    Checks if a target skill (or any of its compound parts) matches candidate skills.
    """
    if _is_single_skill_matched(target_skill, candidate_skills, candidate_norm, candidate_lower_set):
        return True

    # If target skill is compound (e.g. 'AI/ML' or 'Full Stack Development'), check if any sub-part matches
    parts = _split_compound_skill(target_skill)
    if len(parts) > 1:
        for p in parts:
            if _is_single_skill_matched(p, candidate_skills, candidate_norm, candidate_lower_set):
                return True

    return False


def match_skills_advanced(candidate_skills, required_skills, preferred_skills):
    """
    Advanced normalized skill matcher with compound skill splitting, synonym expansion, and boundary checks.
    """
    logger.info("Running advanced recruiter-grade skill matching.")
    
    candidate_skills = [s for s in candidate_skills if s and str(s).strip()]
    candidate_norm = {normalize_skill_name(s): s for s in candidate_skills if normalize_skill_name(s)}
    candidate_lower_set = {str(s).lower().strip() for s in candidate_skills}
    
    matched_required = []
    missing_required = []
    matched_preferred = []
    missing_preferred = []
    
    for req in required_skills:
        if not req or not str(req).strip():
            continue
        if _is_skill_matched(req, candidate_skills, candidate_norm, candidate_lower_set):
            matched_required.append(req)
        else:
            missing_required.append(req)
            
    for pref in preferred_skills:
        if not pref or not str(pref).strip():
            continue
        if _is_skill_matched(pref, candidate_skills, candidate_norm, candidate_lower_set):
            matched_preferred.append(pref)
        else:
            missing_preferred.append(pref)
            
    logger.info(f"Advanced skill matching complete. Matched required: {len(matched_required)}/{len(required_skills)}, Preferred: {len(matched_preferred)}/{len(preferred_skills)}")
    return {
        "matched_required": matched_required,
        "missing_required": missing_required,
        "matched_preferred": matched_preferred,
        "missing_preferred": missing_preferred
    }