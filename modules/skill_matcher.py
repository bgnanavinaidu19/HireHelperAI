import re
from modules.config import logger

# Comprehensive recruiter-grade skill alias dictionary
skill_aliases = {
    "Java": ["Java", "Core Java", "J2EE", "Java 8", "Java 11", "Java 17"],
    "Python": ["Python", "Python 3", "Python3", "Py"],
    "JavaScript": ["JavaScript", "JS", "ES6", "ES6+"],
    "TypeScript": ["TypeScript", "TS"],
    "C++": ["C++", "CPP"],
    "C#": ["C#", "C-Sharp", ".NET", "ASP.NET"],
    "Go": ["Go", "Golang"],
    "Rust": ["Rust"],
    "PHP": ["PHP"],
    "Ruby": ["Ruby", "Ruby on Rails", "Rails"],
    "Spring Boot": ["Spring Boot", "SpringBoot", "Spring Framework", "Spring"],
    "Node.js": ["Node.js", "NodeJS", "Node"],
    "Express.js": ["Express.js", "ExpressJS", "Express"],
    "React.js": ["React", "ReactJS", "React.js", "React Native"],
    "Angular": ["Angular", "AngularJS", "Angular 2+"],
    "Vue.js": ["Vue", "VueJS", "Vue.js"],
    "Next.js": ["Next.js", "NextJS", "Next"],
    "Django": ["Django"],
    "Flask": ["Flask"],
    "FastAPI": ["FastAPI"],
    "REST APIs": ["REST API", "REST APIs", "RESTful API", "RESTful APIs", "REST", "Web APIs", "API Development"],
    "GraphQL": ["GraphQL"],
    "SQL": ["SQL", "MySQL", "PostgreSQL", "Postgres", "SQLite", "T-SQL", "PL/SQL", "Oracle"],
    "NoSQL": ["NoSQL", "MongoDB", "Mongo", "Cassandra", "DynamoDB", "CouchDB"],
    "Redis": ["Redis", "In-Memory Database"],
    "MongoDB": ["MongoDB", "Mongo"],
    "AWS": ["AWS", "Amazon Web Services", "EC2", "S3", "Lambda", "DynamoDB", "CloudFormation"],
    "Azure": ["Azure", "Microsoft Azure"],
    "GCP": ["GCP", "Google Cloud", "Google Cloud Platform"],
    "Docker": ["Docker", "Containerization", "Containers"],
    "Kubernetes": ["Kubernetes", "K8s", "Container Orchestration"],
    "Git": ["Git", "GitHub", "GitLab", "Bitbucket", "Version Control"],
    "GitHub": ["GitHub"],
    "Linux": ["Linux", "Unix", "Bash", "Shell", "Ubuntu"],
    "Microservices": ["Microservices", "Microservice Architecture", "SOA"],
    "Full Stack Development": ["Full Stack", "Fullstack", "Full Stack Development", "Full Stack Developer", "Full-Stack"],
    "Backend Development": ["Backend", "Back-end", "Backend Development", "Backend Engineer", "Server-Side"],
    "Frontend Development": ["Frontend", "Front-end", "Frontend Development", "Frontend Engineer", "UI/UX"],
    "AI/ML": ["AI/ML", "AI", "ML", "Artificial Intelligence", "Machine Learning", "Deep Learning"],
    "Machine Learning": ["Machine Learning", "ML", "Supervised Learning", "Unsupervised Learning"],
    "Deep Learning": ["Deep Learning", "Neural Networks", "CNN", "RNN", "LSTM"],
    "NLP": ["NLP", "Natural Language Processing", "Text Mining", "NLTK", "Spacy"],
    "LLM / Transformers": ["LLM", "Transformers", "BERT", "GPT", "Hugging Face", "HuggingFace", "Large Language Models"],
    "Semantic Search": ["Semantic Search", "Vector Search", "FAISS", "Embeddings", "Milvus", "Pinecone", "Chroma"],
    "Data Science": ["Data Science", "Data Analytics", "Pandas", "NumPy", "Scikit-Learn"],
    "PyTorch": ["PyTorch", "Torch"],
    "TensorFlow": ["TensorFlow", "Keras"],
    "CI/CD": ["CI/CD", "Jenkins", "GitHub Actions", "GitLab CI", "DevOps"],
    "System Design": ["System Design", "Scalable Systems", "High Availability", "Distributed Systems"],
    "Data Structures & Algorithms": ["Data Structures", "Algorithms", "DSA", "Data Structures & Algorithms"],
    "Object-Oriented Programming": ["Object-Oriented Programming", "OOP", "Object Oriented Programming"]
}


def extract_required_skills(text):
    """
    Extracts skills mentioned anywhere in the given text by matching against full alias dictionary.
    """
    if not text:
        return []
    
    extracted_skills = []
    for skill, aliases in skill_aliases.items():
        for alias in aliases:
            if re.search(r"\b" + re.escape(alias) + r"\b", text, re.IGNORECASE):
                extracted_skills.append(skill)
                break

    return extracted_skills


def normalize_skill_name(name):
    """
    Normalizes a skill name by lowercasing, stripping punctuation, and mapping synonyms.
    """
    if not name:
        return ""
    
    cleaned = str(name).lower().strip()
    cleaned = re.sub(r"[^a-z0-9+#/]", "", cleaned)
    
    synonyms = {
        "nodejs": "node.js",
        "node": "node.js",
        "expressjs": "express.js",
        "express": "express.js",
        "reactjs": "react.js",
        "react": "react.js",
        "reactnative": "react.js",
        "angularjs": "angular",
        "vuejs": "vue.js",
        "vue": "vue.js",
        "nextjs": "next.js",
        "next": "next.js",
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
        "kubernetes": "kubernetes",
        "github": "github",
        "git": "git",
        "gitlab": "git",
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
        "postgres": "sql",
        "postgresql": "sql",
        "mysql": "sql",
        "sqlite": "sql",
        "mongodb": "mongodb",
        "mongo": "mongodb",
        "nosql": "nosql",
        "huggingface": "llm / transformers",
        "bert": "llm / transformers",
        "faiss": "semantic search",
        "dsa": "data structures & algorithms",
        "datastructures": "data structures & algorithms",
        "oop": "object-oriented programming",
        "objectorientedprogramming": "object-oriented programming"
    }
    return synonyms.get(cleaned, cleaned)


def _split_compound_skill(skill):
    if not skill:
        return []
    parts = re.split(r"[/,&]| and ", str(skill))
    return [p.strip() for p in parts if p.strip()]


def _is_single_skill_matched(target_skill, candidate_skills, candidate_norm, candidate_lower_set):
    target_norm = normalize_skill_name(target_skill)
    target_lower = target_skill.lower().strip()
    
    if target_norm and target_norm in candidate_norm:
        return True
        
    if target_lower in candidate_lower_set:
        return True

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
    if _is_single_skill_matched(target_skill, candidate_skills, candidate_norm, candidate_lower_set):
        return True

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