# Assistant documentaire cybersécurité TPE/PME

Application de question-réponse (RAG) en Python. Elle répond uniquement à partir de documents publics de l'ANSSI et de Cybermalveillance.gouv.fr, cite le document et la page, et refuse de répondre si l'information est absente.

## Corpus

| Fichier (`data/`) | Document | Source |
|---|---|---|
| `anssi_tpe_pme.pdf` | La cybersécurité pour les TPE/PME en 13 questions (ANSSI) | [PDF](https://draaf.grand-est.agriculture.gouv.fr/IMG/pdf/20221001_anssi-guide-tpe_pme-2.pdf) |
| `fiche_hameconnage.pdf` | Fiche réflexe Hameçonnage | [PDF](https://www.cybermalveillance.gouv.fr/medias/2026/02/260129_FicheReflexe_Hameconnage.pdf) |
| `fiche_rancongiciels.pdf` | Fiche réflexe Rançongiciels | [PDF](https://www.cybermalveillance.gouv.fr/medias/2025/06/260204_FicheReflexe_Rancongiciels_Pro_SCREEN.pdf) |

Documents sous Licence Ouverte (Etalab).

## Pipeline

| Étape | Fichier | Fonction |
|---|---|---|
| 1. Loading | `src/loading.py` | `load_documents()` |
| 2. Parsing & Preprocessing | `src/preprocessing.py` | `extract_and_clean_text()`, `clean_text()`, `split_page()` |
| 3. Chunking & Metadata | `src/chunking.py` | `create_chunks()` |
| 4. Embeddings | `src/embeddings.py` | `embed_passages()`, `embed_query()` |
| 5. Indexing & Storage | `src/indexing.py` | `build_index()`, `load_index()` |
| 6. Retrieval | `src/retrieval.py` | `retrieve_top_k()` |
| Opération avancée : reranking | `src/reranking.py` | `rerank_chunks()` |
| 7. Context Augmentation | `src/augmentation.py` | `build_prompt()` |
| 8. Answer Generation | `src/generation.py` | `generate_answer()`, `extract_sources()` |
| Interface | `app.py` | `main()` |

## Installation (Windows)

```bat
git clone https://github.com/firasfarhat10/mini-projet-rag.git
cd mini-projet-rag
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Sous Mac ou Linux, utilisez `source .venv/bin/activate` et `cp .env.example .env`.

Dans `.env`, remplacez la valeur par une clé gratuite créée sur [console.groq.com](https://console.groq.com). Ce fichier n'est jamais envoyé sur GitHub.

## Lancement

```bat
streamlit run app.py
```

Au premier lancement, les modèles sont téléchargés et l'index FAISS est créé.

## Résultats intermédiaires

```bat
python -m src.loading
python -m src.preprocessing
python -m src.chunking
python -m src.embeddings
python -m src.indexing
python -m src.retrieval
python -m src.reranking
python -m src.generation
python run_tests.py
```

Après une modification du corpus ou du chunking, relancez `python -m src.indexing`.
