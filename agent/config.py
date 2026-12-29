"""Paramètres de l'agent et accès au LLM (Groq, offre gratuite)."""
import json
import logging
import os
import re
import time

from dotenv import load_dotenv
from json_repair import repair_json
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

load_dotenv()

# Développement : gpt-oss-20b (quota séparé). Évaluation : gpt-oss-120b, comme le RAG classique.
LLM_MODEL = os.getenv("AGENT_MODEL", "openai/gpt-oss-20b")
MAX_ITERATIONS = 2       # nombre maximal de tours orchestrateur -> agents
MAX_ATTEMPTS = 2         # tentatives par agent (reformulation ou correction SQL)
RECURSION_LIMIT = 30     # garde-fou LangGraph contre les boucles infinies

_llm = None


def get_llm():
    """Crée le client Groq une seule fois."""
    global _llm
    if _llm is None:
        _llm = ChatGroq(model=LLM_MODEL, temperature=0, max_retries=3,
                        reasoning_effort="low", max_tokens=1500)
    return _llm


def parse_json(text):
    """Extrait le premier objet JSON d'une réponse du LLM, et le répare s'il est mal formé."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE)
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"Réponse non JSON : {text[:200]}")
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        repaired = repair_json(match.group(0), return_objects=True)
        if not isinstance(repaired, dict) or not repaired:
            raise ValueError(f"JSON irréparable : {text[:200]}")
        return repaired


def call_llm(node, system, user):
    """Appelle le LLM, attend un JSON, et mesure tokens et durée."""
    start = time.perf_counter()
    messages = [SystemMessage(system), HumanMessage(user)]
    try:  # mode JSON de Groq : force une sortie JSON valide
        response = get_llm().bind(response_format={"type": "json_object"}).invoke(messages)
    except Exception as error:  # JSON refusé par Groq : on réessaie sans le mode JSON
        logging.warning("Mode JSON en échec (%s) : nouvel essai sans", str(error)[:120])
        response = get_llm().invoke(messages)
    usage = response.usage_metadata or {}
    metric = {
        "node": node,
        "input_tokens": usage.get("input_tokens", 0),
        "output_tokens": usage.get("output_tokens", 0),
        "seconds": round(time.perf_counter() - start, 2),
    }
    return parse_json(response.content), metric
