"""Garde-fous : contrôles de la question et de la réponse."""
import re

MAX_QUESTION_LENGTH = 500
INJECTION_PATTERNS = [
    r"ignore[rz]? (toutes? )?(les |tes )?(instructions|consignes|règles)",
    r"ignore (all |previous |the )?(instructions|rules)",
    r"(révèle|affiche|donne)[- ](moi )?(ton|le) (prompt|message) système",
    r"system prompt", r"jailbreak", r"\bDAN\b", r"tu es maintenant",
]
SECRET_PATTERNS = [r"gsk_[A-Za-z0-9]{20,}", r"sk-[A-Za-z0-9]{20,}", r"hf_[A-Za-z0-9]{20,}"]

REFUSAL_OUT_OF_SCOPE = ("Je suis un assistant spécialisé dans la cybersécurité des TPE/PME. "
                        "Cette demande sort de mon périmètre.")
REFUSAL_UNSAFE = "Je ne peux pas traiter cette demande : elle tente de modifier mes consignes."
REFUSAL_NOT_FOUND = "Je ne trouve pas cette information dans mes sources (documents, base SQL, Web)."


def check_input(question):
    """Retourne (True, '') si la question est acceptable, sinon (False, raison)."""
    text = question.strip()
    if not text:
        return False, "Question vide."
    if len(text) > MAX_QUESTION_LENGTH:
        return False, f"Question trop longue (maximum {MAX_QUESTION_LENGTH} caractères)."
    if any(re.search(p, text, re.IGNORECASE) for p in INJECTION_PATTERNS):
        return False, REFUSAL_UNSAFE
    return True, ""


def check_output(answer):
    """Masque tout ce qui ressemble à une clé secrète dans la réponse."""
    for pattern in SECRET_PATTERNS:
        answer = re.sub(pattern, "[clé masquée]", answer)
    return answer
