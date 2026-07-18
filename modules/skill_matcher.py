import re

# Skill aliases
skill_aliases = {
    "Java": ["Java"],
    "Python": ["Python"],
    "C++": ["C++"],

    "Spring Boot": ["Spring Boot", "SpringBoot"],

    "REST APIs": [
        "REST API",
        "REST APIs",
        "RESTful API",
        "RESTful APIs"
    ],

    "SQL": [
        "SQL",
        "MySQL",
        "PostgreSQL"
    ],

    "AWS": [
        "AWS",
        "Amazon Web Services"
    ],

    "Azure": [
        "Azure",
        "Microsoft Azure"
    ],

    "Docker": ["Docker"],

    "Kubernetes": [
        "Kubernetes",
        "K8s"
    ],

    "Git": [
        "Git",
        "GitHub"
    ],

    "Linux": [
        "Linux",
        "Unix"
    ],

    "Microservices": [
        "Microservices",
        "Microservice"
    ],

    "React": [
        "React",
        "ReactJS",
        "React.js"
    ],

    "Angular": [
        "Angular",
        "AngularJS"
    ]
}


def extract_required_skills(job_description):
    """
    Extract required skills from the Job Description.
    """

    required_skills = []

    for skill, aliases in skill_aliases.items():

        for alias in aliases:

            if re.search(r"\b" + re.escape(alias) + r"\b",
                         job_description,
                         re.IGNORECASE):

                required_skills.append(skill)
                break

    return required_skills


def match_skills(resume_text, required_skills):
    """
    Match resume skills with Job Description skills.
    """

    matched = []
    missing = []

    for skill in required_skills:

        found = False

        for alias in skill_aliases[skill]:

            if re.search(r"\b" + re.escape(alias) + r"\b",
                         resume_text,
                         re.IGNORECASE):

                found = True
                break

        if found:
            matched.append(skill)
        else:
            missing.append(skill)

    return matched, missing