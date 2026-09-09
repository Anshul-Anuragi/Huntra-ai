import re
from typing import List, Optional, Set, Tuple

STOP_WORDS: Set[str] = {
    "a", "an", "the", "and", "or", "for", "in", "at", "of", "with", "to", "on", "by", "as", "is"
}

ROLE_CLUSTERS: List[Set[str]] = [
    {
        "ml engineer", "machine learning engineer", "ai engineer", "artificial intelligence engineer",
        "deep learning engineer", "mlops engineer", "llm engineer", "generative ai engineer", "ai/ml engineer"
    },
    {
        "data scientist", "data science", "applied scientist", "research scientist",
        "machine learning scientist", "ai scientist"
    },
    {
        "data engineer", "big data engineer", "analytics engineer", "data platform engineer", "etl developer"
    },
    {
        "software engineer", "software engineering", "swe", "sde", "software developer",
        "software development engineer", "developer", "programmer", "application developer"
    },
    {
        "backend engineer", "backend developer", "back end engineer", "back end developer",
        "server engineer", "backend software engineer", "backend"
    },
    {
        "frontend engineer", "frontend developer", "front end engineer", "front end developer",
        "ui engineer", "ui developer", "web developer", "react developer", "frontend"
    },
    {
        "full stack engineer", "full stack developer", "fullstack engineer", "fullstack developer",
        "full stack", "fullstack"
    },
    {
        "devops engineer", "site reliability engineer", "sre", "platform engineer",
        "infrastructure engineer", "cloud engineer", "devops"
    },
    {
        "mobile engineer", "mobile developer", "ios engineer", "ios developer",
        "android engineer", "android developer", "flutter developer", "react native developer"
    },
    {
        "intern", "internship", "engineering intern", "software intern", "sde intern", "swe intern",
        "data science intern", "ai intern", "ml intern", "trainee", "co-op", "fellow"
    },
    {
        "product manager", "technical product manager", "pm", "associate product manager", "apm"
    },
    {
        "security engineer", "cybersecurity engineer", "infosec engineer", "application security engineer"
    },
]

MEANINGFUL_KEYWORDS: Set[str] = {
    "engineer", "developer", "scientist", "analyst", "intern", "internship",
    "manager", "lead", "architect", "designer", "researcher", "consultant",
    "administrator", "specialist", "fellow"
}


def normalize_role_text(text: str) -> str:
    """Normalize role string by lowercasing and standardizing whitespace and punctuation."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"[^\w\s/+-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_role_tokens(text: str) -> Set[str]:
    """Extract non-stopword alphanumeric tokens from role string."""
    norm = normalize_role_text(text)
    tokens = set(re.findall(r"\b[a-z0-9+#/.-]+\b", norm))
    return {t for t in tokens if t not in STOP_WORDS and len(t) > 1}


def are_in_same_cluster(role1: str, role2: str) -> bool:
    """Check if two role strings belong to the same semantic synonym cluster."""
    r1 = normalize_role_text(role1)
    r2 = normalize_role_text(role2)
    for cluster in ROLE_CLUSTERS:
        has_r1 = any(c in r1 or r1 in c for c in cluster)
        has_r2 = any(c in r2 or r2 in c for c in cluster)
        if has_r1 and has_r2:
            return True
    return False


def evaluate_role_match(target_roles: Optional[List[str]], title: str) -> Tuple[float, bool, str]:
    """
    Evaluates role match according to the 30-point formula:
    - Exact or alias match: 30.0 points (role_match=True)
    - Related/partial match: 20.0 points (role_match=True)
    - Weak match: 10.0 points (role_match=False)
    - No match: 0.0 points (role_match=False)
    """
    if not target_roles:
        return 30.0, True, "No target roles specified (neutral full score: 30/30 pts)"

    clean_title = normalize_role_text(title)
    title_tokens = extract_role_tokens(title)

    best_score = 0.0
    best_match = False
    best_reason = f"No role match: '{title}' does not match target roles"

    for target in target_roles:
        clean_target = normalize_role_text(target)
        target_tokens = extract_role_tokens(target)

        # 1. Exact or substring match -> 30 pts
        if clean_target and (clean_target == clean_title or clean_target in clean_title or clean_title in clean_target):
            return 30.0, True, f"Exact role match: '{target}' directly matches '{title}' (30/30 pts)"

        # 2. Synonym / Alias cluster match -> 30 pts
        if are_in_same_cluster(clean_target, clean_title):
            if 30.0 > best_score:
                best_score = 30.0
                best_match = True
                best_reason = f"Role alias match: '{target}' synonym matches '{title}' (30/30 pts)"
            continue

        # 3. Related / Partial match (multiple overlapping tokens or full target token subset) -> 20 pts
        common_tokens = target_tokens & title_tokens
        if (len(common_tokens) >= 2) or (len(common_tokens) == len(target_tokens) and len(target_tokens) > 0):
            if best_score < 20.0:
                best_score = 20.0
                best_match = True
                best_reason = f"Related role match: tokens {sorted(list(common_tokens))} overlap between '{target}' and '{title}' (20/30 pts)"
            continue

        # 4. Weak match (single meaningful keyword overlap) -> 10 pts
        if common_tokens & MEANINGFUL_KEYWORDS or len(common_tokens) >= 1:
            if best_score < 10.0:
                best_score = 10.0
                best_match = False
                best_reason = f"Weak role match: generic keyword {sorted(list(common_tokens))} overlap between '{target}' and '{title}' (10/30 pts)"

    if best_score == 0.0:
        return 0.0, False, f"No role match: '{title}' does not match target roles {target_roles} (0/30 pts)"

    return best_score, best_match, best_reason

