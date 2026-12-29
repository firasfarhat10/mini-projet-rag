"""Tableaux et graphiques de l'étude comparative (RAG classique contre Agentic RAG).
Lit resultats_comparaison.json (mesures) et resultats_comparaison.csv (notes de qualité)."""
import csv
import json
from pathlib import Path
from statistics import mean

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

DIR = Path(__file__).resolve().parent
OUT = DIR / "graphiques"
SYSTEMS = {"rag_classique": ("RAG classique", "#257de0"), "agentic_rag": ("Agentic RAG", "#f47230")}
SETS = {"docs": "Documents seuls\n(sources identiques)", "multi": "Questions multi-sources\n(SQL + Web)"}
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"


def load_grades():
    """Notes saisies à la main dans le CSV (Excel peut l'enregistrer en UTF-8 ou en ANSI)."""
    path = DIR / "resultats_comparaison.csv"
    if not path.exists():
        return {}
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            rows = list(csv.reader(path.open(encoding=encoding), delimiter=";"))
            break
        except UnicodeDecodeError:
            continue
    grades = {}
    for row in rows[1:]:
        if len(row) >= 13 and row[11].strip() in ("0", "1", "2"):
            grades[f"{row[0]}|{row[2]}"] = (int(row[11]), row[12].strip().lower().startswith("o"))
    return grades


def summarize(results, grades):
    """Moyennes par jeu de questions et par système."""
    table = {}
    for qset in SETS:
        for system in SYSTEMS:
            keys = [k for k in results if k.startswith(("D" if qset == "docs" else "M"))
                    and k.endswith(f"|{system}")]
            if not keys:
                continue
            graded = [grades[k] for k in keys if k in grades]
            table[(qset, system)] = {
                "n": len(keys),
                "secondes": mean(results[k]["seconds"] for k in keys),
                "appels": mean(results[k]["llm_calls"] for k in keys),
                "tokens_entree": mean(results[k]["input_tokens"] for k in keys),
                "tokens_sortie": mean(results[k]["output_tokens"] for k in keys),
                "tokens_total": sum(results[k]["input_tokens"] + results[k]["output_tokens"] for k in keys),
                "exactitude": mean(g[0] for g in graded) if graded else None,
                "hallucinations": sum(g[1] for g in graded) if graded else None,
                "notees": len(graded),
            }
    return table


def bar_chart(table, metric, title, unit, filename, fmt="{:.1f}"):
    """Barres groupées : un groupe par jeu de questions, une barre par système."""
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=150)
    width, gap = 0.36, 0.03
    present = [s for s in SETS if any((s, sys) in table for sys in SYSTEMS)]
    for i, (system, (label, color)) in enumerate(SYSTEMS.items()):
        xs, ys = [], []
        for j, qset in enumerate(present):
            value = table.get((qset, system), {}).get(metric)
            if value is not None:
                xs.append(j + (i - 0.5) * (width + gap))
                ys.append(value)
        bars = ax.bar(xs, ys, width, color=color, label=label, zorder=3)
        for bar, value in zip(bars, ys):
            ax.annotate(fmt.format(value), (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                        xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                        fontsize=9, color=TEXT)
    ax.set_xticks(range(len(present)), [SETS[s] for s in present], color=TEXT, fontsize=9)
    ax.set_ylabel(unit, color=MUTED, fontsize=9)
    ax.set_title(title, loc="left", color=TEXT, fontsize=11, fontweight="bold", pad=28)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    top = max([b.get_height() for b in ax.patches] + [0])
    ax.set_ylim(0, top * 1.18 if top else 1)
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=metric in ("hallucinations",)))
    ax.legend(frameon=False, fontsize=9, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2,
              borderaxespad=0.2)
    fig.tight_layout()
    fig.savefig(OUT / filename)
    plt.close(fig)


def write_table(table):
    """Tableau récapitulatif en Markdown, à copier dans le rapport."""
    lines = ["| Jeu | Système | Questions | Exactitude moy. (/2) | Hallucinations | Durée moy. (s) "
             "| Appels LLM moy. | Tokens entrée moy. | Tokens sortie moy. | Tokens total (jeu) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for (qset, system), r in table.items():
        quality = f"{r['exactitude']:.2f} ({r['notees']} notées)" if r["exactitude"] is not None else "à noter"
        halluc = r["hallucinations"] if r["hallucinations"] is not None else "à noter"
        lines.append(f"| {qset} | {SYSTEMS[system][0]} | {r['n']} | {quality} | {halluc} | {r['secondes']:.1f} "
                     f"| {r['appels']:.1f} | {r['tokens_entree']:.0f} | {r['tokens_sortie']:.0f} "
                     f"| {r['tokens_total']} |")
    (OUT / "tableau_comparatif.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    results = json.loads((DIR / "resultats_comparaison.json").read_text(encoding="utf-8"))
    table = summarize(results, load_grades())
    write_table(table)
    bar_chart(table, "secondes", "Temps moyen par question", "secondes", "1_temps.png")
    bar_chart(table, "appels", "Nombre moyen d'appels au LLM par question", "appels", "2_appels_llm.png")
    bar_chart(table, "tokens_entree", "Tokens d'entrée moyens par question", "tokens", "3_tokens_entree.png",
              "{:.0f}")
    bar_chart(table, "tokens_sortie", "Tokens de sortie moyens par question", "tokens", "4_tokens_sortie.png",
              "{:.0f}")
    if any(r["exactitude"] is not None for r in table.values()):
        bar_chart(table, "exactitude", "Exactitude moyenne des réponses (0 = faux, 2 = juste)", "note sur 2",
                  "5_exactitude.png", "{:.2f}")
        bar_chart(table, "hallucinations", "Nombre de réponses avec hallucination", "réponses",
                  "6_hallucinations.png", "{:.0f}")
    else:
        print("\nNotes de qualité absentes : remplissez les 2 dernières colonnes du CSV, puis relancez.")
    print(f"\nGraphiques enregistrés dans {OUT}")
