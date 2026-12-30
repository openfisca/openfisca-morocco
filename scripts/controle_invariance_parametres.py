"""Contrôle d'invariance des paramètres avant/après un renommage de chemins (OUT-03, #174).

    uv run python scripts/controle_invariance_parametres.py instantane AVANT.json
    # ... renommage ...
    uv run python scripts/controle_invariance_parametres.py comparer AVANT.json \
        docs/api/correspondance-parametres-out03.csv

`instantane` charge tous les paramètres du modèle et écrit, pour chaque feuille (paramètre
ou tranche de barème), toutes les valeurs à toutes les dates de début, ainsi que les
métadonnées (`metadata` complet : reference, label_ar, unit…, et `description`).
`comparer` charge l'arbre courant, rapporte chaque feuille de l'instantané à son
nouveau chemin par la table (préfixe le plus long) et signale tout écart : feuille
manquante ou en trop, valeur, date ou métadonnée différente. Code de sortie 1 s'il y a
un écart.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from openfisca_core.parameters import ParameterNode, ParameterScale

from openfisca_morocco import CountryTaxBenefitSystem


def _plat(valeur):
    return json.loads(json.dumps(valeur, default=str, sort_keys=True))


def _feuille(parametre) -> dict:
    return {
        "description": parametre.description,
        "metadata": _plat(parametre.metadata),
        "valeurs": [
            [v.instant_str, _plat(v.value), _plat(getattr(v, "metadata", None))]
            for v in parametre.values_list
        ],
    }


def instantane() -> dict[str, dict]:
    """Toutes les feuilles du modèle courant, par chemin pointé."""
    resultat: dict[str, dict] = {}

    def parcourir(noeud):
        for enfant in noeud.children.values():
            if isinstance(enfant, ParameterNode):
                parcourir(enfant)
            elif isinstance(enfant, ParameterScale):
                resultat[enfant.name] = {
                    "description": enfant.description,
                    "metadata": _plat(enfant.metadata),
                    "tranches": [
                        {
                            cle: _feuille(getattr(tranche, cle))
                            for cle in ("threshold", "rate", "amount")
                            if hasattr(tranche, cle)
                        }
                        for tranche in enfant.brackets
                    ],
                }
            else:
                resultat[enfant.name] = _feuille(enfant)

    parcourir(CountryTaxBenefitSystem().parameters)
    return resultat


def lire_table(chemin: Path) -> list[tuple[str, str]]:
    with chemin.open(encoding="utf-8", newline="") as f:
        return [(r["ancien"], r["nouveau"]) for r in csv.DictReader(f)]


def nouveau_chemin(table: list[tuple[str, str]], ancien: str) -> str:
    """Applique la ligne de la table au préfixe le plus long (frontière de nœud)."""
    candidats = [(a, n) for a, n in table if ancien == a or ancien.startswith(a + ".")]
    if not candidats:
        return ancien
    a, n = max(candidats, key=lambda c: len(c[0]))
    return n + ancien[len(a) :]


def comparer(avant: dict, table: list[tuple[str, str]]) -> list[str]:
    apres = instantane()
    ecarts = []
    attendus = {}
    for ancien, contenu in avant.items():
        nouveau = nouveau_chemin(table, ancien)
        if nouveau in attendus:
            ecarts.append(f"collision : {ancien} et {attendus[nouveau]} -> {nouveau}")
        attendus[nouveau] = ancien
        if nouveau not in apres:
            ecarts.append(f"manquante : {ancien} -> {nouveau}")
        elif _plat(apres[nouveau]) != _plat(contenu):
            ecarts.append(f"différente : {ancien} -> {nouveau}")
    for nouveau in sorted(set(apres) - set(attendus)):
        ecarts.append(f"en trop : {nouveau}")
    return ecarts


def main() -> int:
    commande, *args = sys.argv[1:]
    if commande == "instantane":
        donnees = instantane()
        Path(args[0]).write_text(
            json.dumps(donnees, ensure_ascii=False, sort_keys=True, indent=0),
            encoding="utf-8",
        )
        valeurs = sum(
            len(f["valeurs"])
            if "valeurs" in f
            else sum(len(t[k]["valeurs"]) for t in f["tranches"] for k in t)
            for f in donnees.values()
        )
        print(f"{len(donnees)} feuilles, {valeurs} valeurs datées -> {args[0]}")
        return 0
    avant = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    ecarts = comparer(avant, lire_table(Path(args[1])))
    renommees = sum(
        1 for a in avant if nouveau_chemin(lire_table(Path(args[1])), a) != a
    )
    print(
        f"{len(avant)} feuilles avant, dont {renommees} renommées ; "
        f"{len(ecarts)} écart(s)"
    )
    for e in ecarts[:50]:
        print(" ", e)
    return 1 if ecarts else 0


if __name__ == "__main__":
    sys.exit(main())
