import re
from typing import Dict, List, Optional, Set, Tuple

SKILL_ALIASES: Dict[str, str] = {
    # Databases & Backend
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "psql": "postgresql",
    "mysql": "mysql",
    "mongodb": "mongodb",
    "mongo": "mongodb",
    "redis": "redis",
    "elasticsearch": "elasticsearch",
    "sqlite": "sqlite",
    "sql": "sql",
    "nosql": "nosql",
    "graphql": "graphql",
    "rest": "rest",
    "rest api": "rest",
    "restful": "rest",
    
    # Languages
    "py": "python",
    "python": "python",
    "python3": "python",
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "golang": "go",
    "go": "go",
    "rust": "rust",
    "cpp": "cpp",
    "c++": "cpp",
    "c#": "csharp",
    "csharp": "csharp",
    "java": "java",
    "kotlin": "kotlin",
    "swift": "swift",
    "ruby": "ruby",
    "php": "php",
    "scala": "scala",
    "r": "r",

    # Frameworks & Libraries
    "react": "react",
    "reactjs": "react",
    "react.js": "react",
    "next": "nextjs",
    "nextjs": "nextjs",
    "next.js": "nextjs",
    "node": "nodejs",
    "nodejs": "nodejs",
    "node.js": "nodejs",
    "vue": "vue",
    "vuejs": "vue",
    "vue.js": "vue",
    "angular": "angular",
    "angularjs": "angular",
    "fastapi": "fastapi",
    "flask": "flask",
    "django": "django",
    "express": "express",
    "expressjs": "express",
    "spring": "spring",
    "spring boot": "spring boot",
    "tailwind": "tailwindcss",
    "tailwindcss": "tailwindcss",

    # AI / Machine Learning
    "ml": "machine learning",
    "machine learning": "machine learning",
    "dl": "deep learning",
    "deep learning": "deep learning",
    "ai": "artificial intelligence",
    "artificial intelligence": "artificial intelligence",
    "genai": "generative ai",
    "generative ai": "generative ai",
    "llm": "llm",
    "llms": "llm",
    "large language models": "llm",
    "large language model": "llm",
    "nlp": "nlp",
    "natural language processing": "nlp",
    "cv": "computer vision",
    "computer vision": "computer vision",
    "pytorch": "pytorch",
    "torch": "pytorch",
    "tensorflow": "tensorflow",
    "tf": "tensorflow",
    "keras": "keras",
    "scikit-learn": "scikit-learn",
    "sklearn": "scikit-learn",
    "pandas": "pandas",
    "numpy": "numpy",
    "scipy": "scipy",
    "huggingface": "hugging face",
    "hugging face": "hugging face",
    "langchain": "langchain",
    "llamaindex": "llamaindex",

    # DevOps / Cloud / Tools
    "docker": "docker",
    "containerization": "docker",
    "k8s": "kubernetes",
    "kubernetes": "kubernetes",
    "aws": "aws",
    "amazon web services": "aws",
    "gcp": "gcp",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "azure": "azure",
    "microsoft azure": "azure",
    "git": "git",
    "github": "git",
    "gitlab": "gitlab",
    "ci/cd": "cicd",
    "cicd": "cicd",
    "terraform": "terraform",
    "linux": "linux",
    "bash": "bash",
}

# Reverse mapping for multi-variant text searching
ALIAS_VARIANTS: Dict[str, List[str]] = {}
for alias, canon in SKILL_ALIASES.items():
    ALIAS_VARIANTS.setdefault(canon, []).append(alias)


def normalize_skill(skill: str) -> str:
    """Normalize a skill name to its canonical identifier."""
    if not skill:
        return ""
    cleaned = skill.strip().lower()
    return SKILL_ALIASES.get(cleaned, cleaned)


def evaluate_skills_overlap(
    target_skills: Optional[List[str]],
    opp_skills: List[str],
    title: Optional[str] = None,
    description: Optional[str] = None,
) -> Tuple[float, List[str], List[str], str]:
    """
    Evaluates skill overlap according to the 30-point formula:
    fraction = matched_skills / total_target_skills * 30.0
    Returns (score, matched_skills, missing_skills, reason).
    """
    if not target_skills:
        return 30.0, [], [], "No target skills specified (neutral full score: 30/30 pts)"

    clean_target_skills = [s.strip() for s in target_skills if s and s.strip()]
    if not clean_target_skills:
        return 30.0, [], [], "No target skills specified (neutral full score: 30/30 pts)"

    # Build canonical set from opportunity explicit skills
    canonical_opp_skills: Set[str] = {normalize_skill(s) for s in opp_skills if s and s.strip()}

    combined_text = f"{title or ''} {description or ''}".lower()

    matched: List[str] = []
    missing: List[str] = []

    for target in clean_target_skills:
        canon_target = normalize_skill(target)

        # Check explicit skills list
        if canon_target in canonical_opp_skills:
            matched.append(target)
            continue

        # Check in title and description text using whole-word regex
        variants = list(set([target.lower(), canon_target] + ALIAS_VARIANTS.get(canon_target, [])))
        found = False
        for var in variants:
            if not var:
                continue
            # Use negative lookbehind and lookahead to match boundary without breaking on # or +
            pattern = rf"(?<![a-zA-Z0-9]){re.escape(var)}(?![a-zA-Z0-9])"
            if re.search(pattern, combined_text):
                matched.append(target)
                found = True
                break

        if not found:
            missing.append(target)

    score = round((len(matched) / len(clean_target_skills)) * 30.0, 2)
    reason = f"Matched {len(matched)}/{len(clean_target_skills)} target skills ({score:.1f}/30 pts)"
    return score, matched, missing, reason

