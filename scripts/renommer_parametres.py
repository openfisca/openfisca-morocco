"""Renomme les chemins de paramètres selon une table de correspondance (OUT-03, #174).

    uv run python scripts/renommer_parametres.py docs/api/correspondance-parametres-out03.csv

La table (colonnes `ancien`, `nouveau`, `motif`) donne des chemins pointés de nœuds :
dossier, fichier ou nœud interne d'un fichier. Une ligne s'applique à tout ce qui est
dessous ; la ligne au préfixe le plus long l'emporte ; un `nouveau` vide supprime un
dossier ou un fichier réduit à son titre. Le script, lancé une fois sur l'arbre d'avant :

1. déplace les fichiers YAML (`git mv`) vers le chemin que la table donne à leur nœud ;
2. extrait en fichiers propres les nœuds internes que la table déplace (un fichier dont
   la ligne est vide en-tête le premier nœud extrait de ses commentaires et de sa
   `documentation`) ;
3. réécrit les chemins pointés `a.b.c` et les chemins de fichiers `a/b.yaml` dans les
   formules, tests, documents, notebooks, `mkdocs.yml`, et la colonne `parametres` de
   `scripts/libelles_ar.csv` ;
4. crée un `index.yaml` (description française) pour chaque dossier neuf.

Les feuilles (`taux`, `seuil_*`, `montant_*`…) ne changent pas de nom. Le contrôle
d'invariance est `scripts/controle_invariance_parametres.py`.
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
PARAMETRES = RACINE / "openfisca_morocco" / "parameters"

# Titres (français) des dossiers qui n'existaient pas avant ; les `label_ar` absents
# sont à fournir par un locuteur (voir docs/notes/libelles-ar.md).
NOUVEAUX_DOSSIERS = {
    "fiscalite_indirecte": "Fiscalité indirecte",
    "fiscalite_indirecte/droit_timbre": None,
    "produits_subventionnes": "Produits subventionnés (compensation)",
    "prelevements_sociaux": "Prélèvements sociaux",
    "prelevements_sociaux/autres": "Autres prélèvements sociaux (taxe de formation professionnelle)",
    "prestations": "Prestations",
    "prestations/contributives": "Prestations contributives",
    "prestations/non_contributives": "Prestations non contributives",
    "impot_revenu/deductions": "Déductions de l'impôt sur le revenu",
    "impot_revenu/revenus_categoriels": "Revenus catégoriels de l'impôt sur le revenu",
    "marche_travail/temps_travail": "Temps de travail",
    "marche_travail/rupture_contrat": "Rupture du contrat de travail",
}
DESCRIPTION_DOSSIERS_RENOMMES = {
    "marche_travail": "Marché du travail (Code du travail)"
}


def lire_table(chemin: Path) -> list[tuple[str, str]]:
    with chemin.open(encoding="utf-8", newline="") as f:
        return [(r["ancien"], r["nouveau"]) for r in csv.DictReader(f)]


def nouveau_chemin(table, ancien: str) -> str:
    candidats = [(a, n) for a, n in table if ancien == a or ancien.startswith(a + ".")]
    if not candidats:
        return ancien
    a, n = max(candidats, key=lambda c: len(c[0]))
    return n + ancien[len(a) :]


def git(*args: str) -> None:
    subprocess.run(["git", "-C", str(RACINE), *args], check=True)


def noeud_de(fichier: Path) -> str:
    parties = list(fichier.relative_to(PARAMETRES).with_suffix("").parts)
    return ".".join(parties[:-1] if parties[-1] == "index" else parties)


def cible(table, fichier: Path) -> Path | None:
    nouveau = nouveau_chemin(table, noeud_de(fichier))
    if not nouveau:
        return None
    base = PARAMETRES.joinpath(*nouveau.split("."))
    return (
        base / "index.yaml"
        if fichier.name == "index.yaml"
        else base.with_suffix(".yaml")
    )


def bloc(lignes: list[str], cle: str) -> tuple[int, int]:
    """Bornes [debut, fin) du nœud `cle:` de premier niveau (commentaires de tête exclus)."""
    debut = next(i for i, l in enumerate(lignes) if l.startswith(cle + ":"))
    fin = len(lignes)
    for i in range(debut + 1, len(lignes)):
        if re.match(r"[A-Za-z_]", lignes[i]):
            fin = i
            break
    while fin > debut and (
        not lignes[fin - 1].strip() or lignes[fin - 1].startswith("#")
    ):
        fin -= 1
    return debut, fin


def entete(lignes: list[str]) -> list[str]:
    """Commentaires de tête puis bloc `documentation:` d'un fichier supprimé."""
    premier = next(i for i, l in enumerate(lignes) if re.match(r"[A-Za-z_]", l))
    sortie = [l for l in lignes[:premier]]
    if any(l.startswith("documentation:") for l in lignes):
        d, f = bloc(lignes, "documentation")
        sortie += [""] + lignes[d:f]
    return sortie


def deplacer_fichiers(table) -> dict[str, str]:
    deplaces: dict[str, str] = {}
    extractions = []
    fichiers = sorted(PARAMETRES.rglob("*.yaml"))
    for fichier in fichiers:
        noeud = noeud_de(fichier)
        for ancien, nouveau in table:
            if ancien.startswith(noeud + ".") and fichier.name != "index.yaml":
                extractions.append((fichier, ancien, nouveau))
    en_cours = {}
    for fichier, ancien, nouveau in extractions:
        en_cours.setdefault(fichier, []).append((ancien, nouveau))
    for fichier in fichiers:
        rel_ancien = str(fichier.relative_to(PARAMETRES))
        cib = cible(table, fichier)
        extraits = en_cours.get(fichier, [])
        # Un nœud extrait ne reste pas dans le fichier d'origine.
        if extraits and cib is not None:
            # Fichier conservé (éventuellement déplacé) : on en retire les blocs extraits (TFP).
            lignes = fichier.read_text(encoding="utf-8").split("\n")
            for ancien, nouveau in extraits:
                cle = ancien.rsplit(".", 1)[1]
                d, f = bloc(lignes, cle)
                ecrire_extrait(
                    lignes[d + 1 : f],
                    PARAMETRES.joinpath(*nouveau.split(".")).with_suffix(".yaml"),
                    [],
                )
                del lignes[d:f]
                while lignes and not lignes[-1].strip():
                    lignes.pop()
            fichier.write_text("\n".join(lignes) + "\n", encoding="utf-8")
            if cib != fichier:
                cib.parent.mkdir(parents=True, exist_ok=True)
                git("mv", str(fichier), str(cib))
                deplaces[rel_ancien] = str(cib.relative_to(PARAMETRES))
        elif extraits:
            lignes = fichier.read_text(encoding="utf-8").split("\n")
            tete = entete(lignes)
            for i, (ancien, nouveau) in enumerate(extraits):
                cle = ancien.rsplit(".", 1)[1]
                d, f = bloc(lignes, cle)
                ecrire_extrait(
                    lignes[d + 1 : f],
                    PARAMETRES.joinpath(*nouveau.split(".")).with_suffix(".yaml"),
                    tete if i == 0 else [],
                )
            git("rm", "-q", "-f", str(fichier))
            deplaces[rel_ancien] = ";".join(
                str(Path(*n.split(".")).with_suffix(".yaml")) for _, n in extraits
            )
        elif cib is None:
            git("rm", "-q", "-f", str(fichier))
        elif cib != fichier:
            cib.parent.mkdir(parents=True, exist_ok=True)
            git("mv", str(fichier), str(cib))
            deplaces[rel_ancien] = str(cib.relative_to(PARAMETRES))
    return deplaces


def cible_rel(table, fichier: Path) -> Path:
    return cible(table, fichier).relative_to(PARAMETRES)


def ecrire_extrait(corps: list[str], destination: Path, tete: list[str]) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    dedente = [l.removeprefix("  ") for l in corps]
    texte = "\n".join(tete + ([""] if tete else []) + dedente).rstrip("\n") + "\n"
    destination.write_text(texte, encoding="utf-8")
    git("add", str(destination))


def creer_index() -> None:
    for dossier, description in NOUVEAUX_DOSSIERS.items():
        chemin = PARAMETRES / dossier / "index.yaml"
        if (
            description
            and PARAMETRES.joinpath(dossier).is_dir()
            and not chemin.exists()
        ):
            chemin.write_text(f"description: {description}\n", encoding="utf-8")
            git("add", str(chemin))
    for dossier, description in DESCRIPTION_DOSSIERS_RENOMMES.items():
        chemin = PARAMETRES / dossier / "index.yaml"
        texte = chemin.read_text(encoding="utf-8")
        chemin.write_text(
            re.sub(
                r"^description: .*$",
                f"description: {description}",
                texte,
                flags=re.MULTILINE,
            ),
            encoding="utf-8",
        )


PREMIERS = None


def reecrire_texte(
    texte: str, table, deplaces: dict[str, str], premiers: set[str]
) -> str:
    # Chemins de fichiers : `accises/tic.yaml`, `parameters/tva/taux.yaml`…
    for ancien, nouveau in sorted(deplaces.items(), key=lambda c: -len(c[0])):
        for cible_ in nouveau.split(";")[:1]:
            texte = re.sub(
                r"(?<![\w/.])" + re.escape(ancien) + r"(?![\w])", cible_, texte
            )
    motif = re.compile(
        r"(?<![\w])("
        + "|".join(sorted(premiers, key=len, reverse=True))
        + r")((?:\.(?!(?:yaml|py|md|json|csv|ipynb|yml|toml)\b)[a-z_0-9]+)*)(?![\w])"
    )

    def remplacer(m: re.Match) -> str:
        debut = texte[max(0, m.start() - 20) : m.start()]
        if debut.endswith(("openfisca_morocco.", "openfisca_morocco/")):
            return m.group(0)
        chemin = m.group(0)
        if "." not in chemin:
            return chemin
        nouveau = nouveau_chemin(table, chemin)
        return nouveau if nouveau else chemin

    return motif.sub(remplacer, texte)


def reecrire_csv_libelles(table) -> None:
    chemin = RACINE / "scripts" / "libelles_ar.csv"
    with chemin.open(encoding="utf-8", newline="") as f:
        lignes = list(csv.reader(f))
    for ligne in lignes[1:]:
        ligne[4] = ";".join(
            n for n in (nouveau_chemin(table, n) for n in ligne[4].split(";")) if n
        )
    # Les titres de nœuds supprimés (dossiers vidés) n'ont plus de paramètre : lignes retirées.
    lignes[1:] = [ligne for ligne in lignes[1:] if ligne[4]]
    with chemin.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(lignes)


def nettoyer_dossiers_vides() -> None:
    for dossier in sorted(PARAMETRES.rglob("*"), key=lambda p: -len(p.parts)):
        if dossier.is_dir() and not any(dossier.iterdir()):
            dossier.rmdir()


def main() -> None:
    table = lire_table(Path(sys.argv[1]))
    premiers = {a.split(".")[0] for a, _ in table}
    deplaces = deplacer_fichiers(table)
    nettoyer_dossiers_vides()
    creer_index()
    reecrire_csv_libelles(table)
    suffixes = {".py", ".md", ".yaml", ".yml", ".json", ".ipynb", ".toml"}
    exclus = {"CHANGELOG.md", "libelles_ar.csv"}
    fichiers = subprocess.run(
        ["git", "-C", str(RACINE), "ls-files"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    for nom in fichiers:
        chemin = RACINE / nom
        if (
            chemin.suffix not in suffixes
            or chemin.name in exclus
            or chemin.name == "correspondance-parametres-out03.csv"
            or chemin.name
            in {"renommer_parametres.py", "controle_invariance_parametres.py"}
            or not chemin.exists()
            or nom.startswith("changelog.d/")
        ):
            continue
        avant = chemin.read_text(encoding="utf-8")
        apres = reecrire_texte(avant, table, deplaces, premiers)
        if apres != avant:
            chemin.write_text(apres, encoding="utf-8")
            print("réécrit", nom)
    print(json.dumps(deplaces, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
