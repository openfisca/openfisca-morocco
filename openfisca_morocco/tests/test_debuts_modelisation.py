"""Every modelled start agrees with the parameter that carries it.

``openfisca_morocco/debuts_modelisation.py`` names the first year of each rule
area. A formula only receives parameter values at its period, so the binding
is asserted here: this module loads the parameter tree and checks each
constant against the earliest dated instant of its parameter.

The check is exact for a constant bound to one parameter leaf: moving that
date fails. For a constant bound to a node, a scale or a representative leaf,
the earliest instant is a minimum over the children, so moving one child date
fails only when it becomes (or stops being) the earliest one. A guard that
allows a year before a parameter exists is not detected either: parameters
used only in later branches legitimately start after the area's first year.
"""

import re
from pathlib import Path

import pytest
from openfisca_core.parameters import Parameter, ParameterNode, ParameterScale

from openfisca_morocco import CountryTaxBenefitSystem, debuts_modelisation as debuts

TBS = CountryTaxBenefitSystem()
SOURCES = Path(__file__).parents[1]

# Constant name -> dotted path of the parameter that carries the start.
LIES_A_UN_PARAMETRE = [
    ("DEBUT_BAREME_IR", "impot_revenu.bareme"),
    (
        "DEBUT_FRAIS_PROFESSIONNELS",
        "impot_revenu.deductions.frais_professionnels.taux_2010_2022",
    ),
    (
        "DEBUT_FRAIS_PROFESSIONNELS_TAUX_MULTIPLES",
        "impot_revenu.deductions.frais_professionnels.taux_basse_remuneration",
    ),
    (
        "DEBUT_RETENUE_MENSUELLE",
        "impot_revenu.bareme_mensuel",
    ),
    (
        "DEBUT_REVENUS_FONCIERS",
        "impot_revenu.revenus_categoriels.taux_et_seuils.revenus_fonciers.abattement",
    ),
    (
        "DEBUT_RETENUE_FONCIERE",
        "impot_revenu.revenus_categoriels.taux_et_seuils.revenus_fonciers.seuil_exoneration_retenue",
    ),
    (
        "DEBUT_OPTION_FONCIER_LIBERATOIRE",
        "impot_revenu.deductions.globales.taux_foncier_liberatoire",
    ),
    (
        "DEBUT_CAPITAUX_MOBILIERS",
        "impot_revenu.revenus_categoriels.taux_et_seuils.capitaux_mobiliers.taux_interets",
    ),
    (
        "DEBUT_PLUS_VALUES_NON_COTEES",
        "impot_revenu.revenus_categoriels.taux_et_seuils.capitaux_mobiliers.taux_plus_values_non_cotees",
    ),
    (
        "DEBUT_PROFITS_CAPITAUX_ETRANGERS",
        "impot_revenu.revenus_categoriels.patrimoine.taux_profits_capitaux_etrangers",
    ),
    (
        "DEBUT_REVENUS_CAPITAUX_ETRANGERS",
        "impot_revenu.revenus_categoriels.patrimoine.taux_revenus_capitaux_etrangers",
    ),
    (
        "DEBUT_DEDUCTIONS_GLOBALES",
        "impot_revenu.deductions.globales.taux_plafond_logement",
    ),
    ("DEBUT_PATRIMOINE", "impot_revenu.revenus_categoriels.patrimoine"),
    ("DEBUT_IMPOSITION_PENSIONS", "impot_revenu.pensions"),
    (
        "DEBUT_ABATTEMENT_PENSIONS_SEUIL",
        "impot_revenu.pensions.seuil_premiere_tranche",
    ),
    (
        "DEBUT_IMPOT_SOCIETES",
        "impot_societes.taux",
    ),
    (
        "DEBUT_COTISATION_MINIMALE_IS",
        "impot_societes.cotisation_minimale.taux_normal",
    ),
    (
        "DEBUT_TAUX_REDUIT_CA",
        "impot_societes.taux.taux_reduit_chiffre_affaires_3m",
    ),
    (
        "DEBUT_TAUX_REDUIT_BENEFICE",
        "impot_societes.taux.taux_reduit_benefice_300k",
    ),
    (
        "DEBUT_IS_BAREME_TRANCHES",
        "impot_societes.taux.seuil_tranche_3",
    ),
    (
        "DEBUT_REFORME_IS_2023",
        "impot_societes.taux.seuil_taux_eleve",
    ),
    (
        "DEBUT_CM_TAUX_MAJORE",
        "impot_societes.cotisation_minimale.taux_majore",
    ),
    (
        "DEBUT_CM_TAUX_REDUIT_RESULTAT_POSITIF",
        "impot_societes.cotisation_minimale.taux_reduit_resultat_positif",
    ),
    (
        "DEBUT_REGIMES_PROFESSIONNELS",
        "impot_revenu.regimes_professionnels.cpu.coefficients",
    ),
    (
        "DEBUT_COTISATIONS_INDEPENDANTS",
        "prelevements_sociaux.cotisations_sociales.independants.amo.taux_forfaitaire",
    ),
    (
        "DEBUT_RETRAITE_DROITS_INDEPENDANTS",
        "prelevements_sociaux.cotisations_sociales.independants.retraite.coefficient_droits",
    ),
    (
        "DEBUT_SERVICES_CLIENT_UNIQUE",
        "impot_revenu.regimes_professionnels.services_client_unique.seuil_par_client",
    ),
    (
        "DEBUT_ENREGISTREMENT",
        "fiscalite_indirecte.droits_enregistrement.enregistrement.constitution_societe",
    ),
    (
        "DEBUT_CONSERVATION_FONCIERE",
        "fiscalite_indirecte.droits_enregistrement.conservation_fonciere.taux",
    ),
    (
        "DEBUT_DROIT_FIXE_CONSTITUTION",
        "fiscalite_indirecte.droits_enregistrement.enregistrement.droit_fixe_constitution",
    ),
    (
        "DEBUT_TRANSMISSIONS_GRATUITES",
        "fiscalite_indirecte.droits_enregistrement.transmissions_gratuites",
    ),
    ("DEBUT_CODE_TRAVAIL", "marche_travail.smig.smig_mensuel"),
    ("DEBUT_PREAVIS", "marche_travail.rupture_contrat.preavis.cadre_moins_1_an"),
    (
        "DEBUT_PLAFOND_HEURES_SUPPLEMENTAIRES",
        "marche_travail.temps_travail.heures_supplementaires.plafond_annuel",
    ),
    ("DEBUT_TAUX_TRANSITOIRES_TVA", "fiscalite_indirecte.tva.transitoires"),
    (
        "DEBUT_TAXE_URBAINE",
        "fiscalite_locale.taxe_habitation.bareme_taxe_urbaine",
    ),
    (
        "DEBUT_TAXE_EDILITE",
        "fiscalite_locale.taxe_services_communaux.taux_urbain",
    ),
    (
        "DEBUT_TAXE_DEBITS_BOISSONS",
        "fiscalite_locale.taxe_debits_boissons.taux_maximum",
    ),
    (
        "DEBUT_TAXE_SEJOUR",
        "fiscalite_locale.taxe_sejour.tarif_communal",
    ),
    (
        "DEBUT_TAXE_TERRAINS_URBAINS_NON_BATIS",
        "fiscalite_locale.taxe_terrains_urbains_non_batis.tarif_communal.zone_immeuble.minimum",
    ),
    (
        "DEBUT_PATENTE",
        "fiscalite_locale.patente.taux.tableau_a_hors_classe",
    ),
    (
        "DEBUT_REVALORISATION_CNSS_2002",
        "retraite.cnss.revalorisation_2002",
    ),
    (
        "DEBUT_REVALORISATION_CNSS_2006",
        "retraite.cnss.revalorisation_2006",
    ),
    (
        "DEBUT_REVALORISATION_CNSS_2020",
        "retraite.cnss.revalorisation_2020",
    ),
]

# Modelling decisions: no parameter starts at that date. The completeness
# test only checks that each constant is classified; it cannot prove that a
# constant listed here really has no parameter.
SANS_PARAMETRE = {
    "DEBUT_REVENUS_ETRANGERS",
    "DEBUT_IS_TAUX_PROGRESSIFS",
    "DEBUT_IS_TAUX_PROPORTIONNELS_2022",
    "DEBUT_CESSATION_TEMPORAIRE_CM",
    "DEBUT_DEROGATION_SEUIL_CESSION_IMMOBILISATIONS",
    "DEBUT_EXONERATIONS_LF_68_17",
    "DEBUT_EXONERATIONS_ARTICLE_129_NON_DATEES",
    "DEBUT_TAUX_REVALORISATION_RCAR",
}

# A period start compared with a number is a start guard that bypasses
# debuts_modelisation.py. The optional ``)`` catches the
# ``(period.start.year, period.start.month) < (2004, 7)`` shape.
GARDE_LITTERALE = re.compile(r"period\.start(?:\.\w+)?\)?\s*(?:<|>|<=|>=)\s*\(?\s*\d")


def _premier_instant(parameter):
    """Earliest dated instant of a parameter, scale or node."""
    if isinstance(parameter, Parameter):
        # values_list is sorted from the most recent instant to the oldest.
        return min(value.instant_str for value in parameter.values_list)
    if isinstance(parameter, ParameterScale):
        return min(
            _premier_instant(child)
            for bracket in parameter.brackets
            for child in bracket.children.values()
        )
    assert isinstance(parameter, ParameterNode)
    return min(_premier_instant(child) for child in parameter.children.values())


def _parametre(chemin):
    node = TBS.parameters
    for part in chemin.split("."):
        node = node.children[part]
    return node


def test_chaque_constante_est_classee():
    """A new start constant must be bound to a parameter or declared free."""
    declarees = {nom for nom, _ in LIES_A_UN_PARAMETRE} | SANS_PARAMETRE
    attendues = {nom for nom in dir(debuts) if nom.startswith("DEBUT_")}
    assert declarees == attendues


def test_aucune_annee_litterale_dans_une_garde():
    """A start comparison must go through a named constant."""
    fautes = [
        f"{path.relative_to(SOURCES)}:{numero}: {ligne.strip()}"
        for path in SOURCES.rglob("*.py")
        if "tests" not in path.parts
        for numero, ligne in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if GARDE_LITTERALE.search(ligne)
    ]
    assert fautes == []


@pytest.mark.parametrize(
    ("nom", "chemin"),
    LIES_A_UN_PARAMETRE,
    ids=[nom for nom, _ in LIES_A_UN_PARAMETRE],
)
def test_debut_egal_premier_instant_du_parametre(nom, chemin):
    debut = getattr(debuts, nom)
    instant = _premier_instant(_parametre(chemin))
    if isinstance(debut, tuple):
        assert (int(instant[:4]), int(instant[5:7])) == debut
    else:
        assert int(instant[:4]) == debut
