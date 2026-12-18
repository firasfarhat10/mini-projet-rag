"""Étape 2 - Parsing & Preprocessing : extraire et nettoyer le texte."""
import re

import pymupdf

from src.loading import load_documents


def clean_text(text):
    """Corrige les défauts laissés par l'extraction du PDF."""
    text = re.sub(r"[\x00-\x08\x0b-\x1f]", " ", text)                 # caractères invisibles
    text = re.sub(r"[\u00a0\u2000-\u200a\u202f\t]", " ", text)        # espaces spéciaux
    text = re.sub(r"^\s*\d{1,3}\s*$", "", text, flags=re.MULTILINE)   # numéros de page seuls
    text = re.sub(r"(?<!\bnon)(?<=[a-zà-ÿ])-\s*\n\s*(?=[a-zà-ÿ])", "", text)  # mots coupés (sauf "non-")
    text = re.sub(r"-\s*\n\s*", "-", text)                            # autres tirets
    text = re.sub(r"\s*[▶•]\s*", "\n- ", text)                        # puces
    text = re.sub(r"(?<![.!?:;])[ ]*\n(?!- |\s*QUESTION|\s*POUR )", " ", text)  # lignes coupées
    text = re.sub(r" {2,}", " ", text)                                # espaces multiples
    text = re.sub(r"\s*\n\s*", "\n", text)                            # lignes vides
    return text.strip()


def split_page(page, index, is_double):
    """Retourne [(numéro, zone)] : une double page donne deux pages imprimées."""
    if not is_double:
        return [(index + 1, page.rect)]
    left_number = 2 * (index - 1)
    width, height = page.rect.width, page.rect.height
    if width < height:  # couverture ou dos du guide
        return [(max(left_number, 0), page.rect)]
    return [
        (left_number, pymupdf.Rect(0, 0, width / 2, height)),
        (left_number + 1, pymupdf.Rect(width / 2, 0, width, height)),
    ]


def extract_and_clean_text(documents, min_chars=100):
    """Retourne une liste de pages : source, page, texte brut et texte nettoyé."""
    pages = []
    for doc in documents:
        with pymupdf.open(doc["path"]) as pdf:
            is_double = any(p.rect.width > p.rect.height for p in pdf)
            for index, page in enumerate(pdf):
                for number, zone in split_page(page, index, is_double):
                    raw = page.get_text(clip=zone)
                    text = clean_text(raw)
                    if len(text) >= min_chars:  # ignore les pages presque vides
                        pages.append({"source": doc["source"], "page": number,
                                      "raw_text": raw, "text": text})
    return pages


if __name__ == "__main__":
    pages = extract_and_clean_text(load_documents())
    example = next(p for p in pages if p["source"] == "anssi_tpe_pme.pdf" and p["page"] == 2)
    print("=== ETAPE 2 : EXTRACTION ET NETTOYAGE ===")
    print(f"{len(pages)} pages de texte conservées")
    print(f"\nExemple : {example['source']}, page {example['page']}")
    print("\n--- AVANT ---")
    print(example["raw_text"][:450])
    print("\n--- APRES ---")
    print(example["text"][:450])