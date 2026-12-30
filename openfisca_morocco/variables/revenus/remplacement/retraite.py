"""Retirement pensions: CNSS (private sector) and RCAR (public contract staff).

The two schemes are separate rule sets with separate parameters:

- CNSS, dahir portant loi n° 1-72-184 of 27 July 1972 (BO n° 3121), articles
  47 to 61, as amended by loi n° 02-24 (BO n° 7383) and décret n° 2-25-265
  (BO n° 7399): invalidity, old-age (including proportional pension from 1 320
  days since 2023-01-01) and survivors' pensions, with minimum pensions fixed
  by decree.
- RCAR, dahir portant loi n° 1-77-216 of 4 October 1977 and its application
  decree n° 2-77-551 (BO n° 3389 bis), modified by decree n° 2-20-935
  (BO n° 7036). The liquidation rules summarised here are the ones published
  by the RCAR on its "Régime général" page.

Career reconstruction is out of scope: the caller supplies the reference
salary and the number of valid days or years, and the package applies the
statutory rate. ``docs/legislation/retraite.md`` states what is and is not modelled.
"""

from numpy import (
    datetime64,
    floor,
    maximum as max_,
    minimum as min_,
    round as round_,
    select,
    where,
)
from openfisca_core.indexed_enums import Enum
from openfisca_core.periods import MONTH, YEAR
from openfisca_core.variables import Variable

from openfisca_morocco.debuts_modelisation import (
    DEBUT_REVALORISATION_CNSS_2002,
    DEBUT_REVALORISATION_CNSS_2006,
    DEBUT_REVALORISATION_CNSS_2020,
    DEBUT_TAUX_REVALORISATION_RCAR,
)
from openfisca_morocco.entities import Person

# Un an compte douze mois; les taux annuels RCAR sont ramenés au mois.
MOIS_PAR_AN = 12

CNSS = [
    "https://www.sgg.gov.ma/BO/bo_fr/1972/bo_3121_fr.pdf",  # Dahir 1-72-184, articles 47 to 61
    "https://www.sgg.gov.ma/BO/AR/3111/2025/BO_7383_Ar.pdf#page=8",  # Loi 02-24
    "https://www.sgg.gov.ma/BO/AR/3111/2025/BO_7399_Ar.pdf#page=3",  # Décret 2-25-265
]
RCAR = "https://www.sgg.gov.ma/BO/bo_fr/1977/bo_3389-bis_fr.pdf"  # RCAR régime général
RCAR_REVALORISATION = "https://www.sgg.gov.ma/BO/bo_fr/2021/BO_7036_fr.pdf#page=60"  # Décret 2-20-935 art. 35
RCAR_REFERENCES = [RCAR, RCAR_REVALORISATION]


# ---------------------------------------------------------------------------
# CNSS
# ---------------------------------------------------------------------------


class salaire_moyen_reference_retraite(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Salaire mensuel moyen de référence de la pension CNSS (moyenne des "
        "meilleures années, à fournir déjà plafonné par l'appelant)"
    )
    reference = CNSS

    # The average itself is reconstructed outside the package: the dahir
    # (articles 50 and 55) defines it as the total of the salaries subject to
    # contribution over the best 1 or 5 years (invalidity) or 3 or 5 years
    # (old age), divided by 12, 36 or 60. The caller supplies it already capped
    # at the contribution ceiling: the encoded ceiling starts 2002-04-01 and is
    # not clamped backwards (pre-2002 ceiling history is a point à vérifier).


class duree_assurance_retraite(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Durée d'assurance retraite, en jours (CNSS)"
    reference = CNSS


class invalidite_reconnue(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = "Invalidité permanente totale reconnue par la CNSS"
    reference = CNSS


class invalidite_origine_accident(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = "Invalidité consécutive à un accident (dispense de durée d'assurance)"
    reference = CNSS


class jours_assurance_douze_mois_invalidite(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    default_value = 0.0
    label = (
        "Jours d'assurance dans les douze mois précédant l'incapacité "
        "(condition d'ouverture de la pension d'invalidité CNSS)"
    )
    reference = CNSS


class assistance_tierce_personne(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = "Recours obligatoire à l'assistance permanente d'une tierce personne"
    reference = CNSS


class nombre_conjoints_survivants(Variable):
    value_type = int
    entity = Person
    definition_period = MONTH
    default_value = 0
    label = "Nombre de conjoints survivants ouvrant droit à pension"
    reference = CNSS


class nombre_orphelins_pere_et_mere(Variable):
    value_type = int
    entity = Person
    definition_period = MONTH
    default_value = 0
    label = "Nombre d'orphelins de père et de mère ouvrant droit à pension"
    reference = CNSS


class nombre_orphelins_pere_ou_mere(Variable):
    value_type = int
    entity = Person
    definition_period = MONTH
    default_value = 0
    label = "Nombre d'orphelins de père ou de mère ouvrant droit à pension"
    reference = CNSS


class pension_reference_survivants(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Pension d'invalidité ou de vieillesse du défunt servant de base à la "
        "pension de survivants"
    )
    reference = CNSS


class pension_cnss_servie_avant_2002(Variable):
    """Pension CNSS d'invalidité ou de vieillesse déjà servie avant 2002-04-01.

    Drapeau de statut historique : il indique que la pension était en service
    avant le 1er avril 2002 (Décret n° 2-01-2847, art. 3) et non qu'elle est
    liquidée pendant le mois simulé. Par défaut `False` : aucune majoration
    n'est ajoutée à une pension nouvellement liquidée.
    """

    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = "Pension CNSS servie avant le 1er avril 2002 (statut historique)"
    reference = CNSS


class pension_cnss_servie_avant_2007_08(Variable):
    """Pension CNSS d'invalidité, de vieillesse ou de survivants liquidée avant 2007-08-01.

    Drapeau de statut historique : il indique que la pension a été liquidée
    avant le premier jour du mois qui suit la publication au BO (12 juillet
    2007) du décret n° 2-07-235, soit avant le 1er août 2007 (art. 2), et donc
    qu'elle bénéficie de la hausse de 4 % due à compter du 1er janvier 2006.
    Par défaut `False` : aucune majoration n'est ajoutée à une pension
    liquidée à partir du 1er août 2007.
    """

    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = "Pension CNSS liquidée avant le 1er août 2007 (statut historique)"
    reference = CNSS


class pension_cnss_servie_avant_2020(Variable):
    """Pension CNSS d'invalidité ou de vieillesse en vigueur avant 2020-01-01.

    Drapeau de statut historique : il indique que la pension était en vigueur
    avant le 1er janvier 2020 (Décret n° 2-22-910, art. 1er) et non qu'elle
    est liquidée pendant le mois simulé. Par défaut `False` : aucune
    revalorisation n'est ajoutée à une pension nouvellement liquidée.
    """

    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = "Pension CNSS en vigueur avant le 1er janvier 2020 (statut historique)"
    reference = CNSS


class pension_reference_survivants_servie_avant_2002(Variable):
    """Pension de référence des survivants servie avant le 1er avril 2002.

    Drapeau de statut historique pour la pension du défunt servant de base à
    la pension de survivants (Décret n° 2-01-2847, art. 2). Par défaut
    `False`.
    """

    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Pension de référence des survivants servie avant le 1er avril 2002 "
        "(statut historique)"
    )
    reference = CNSS


class pension_reference_survivants_servie_avant_2007_08(Variable):
    """Pension de référence des survivants liquidée avant le 1er août 2007.

    Drapeau de statut historique pour la pension du défunt servant de base à
    la pension de survivants (Décret n° 2-07-235, art. 1er et 2). Par défaut
    `False`.
    """

    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Pension de référence des survivants liquidée avant le 1er août 2007 "
        "(statut historique)"
    )
    reference = CNSS


class pension_reference_survivants_servie_avant_2020(Variable):
    """Pension de référence des survivants en vigueur avant le 1er janvier 2020.

    Drapeau de statut historique pour la pension du défunt servant de base à
    la pension de survivants (Décret n° 2-22-910, art. 1er). Par défaut
    `False`.
    """

    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Pension de référence des survivants en vigueur avant le 1er janvier "
        "2020 (statut historique)"
    )
    reference = CNSS


def _revaloriser_pension_cnss(
    montant, period, parameters, avant_2002, avant_2007_08, avant_2020
):
    """Apply the CNSS 2002 (+100 DH), 2006 (+4 %) and 2020 (+5 %, floor 100 DH) increases.

    Applied in that order. Only positive entitlements flagged as already in
    payment are uplifted; a zero pension stays zero. Parameter access is
    guarded before each decree's first effect date so old periods do not
    raise.
    """
    if (
        period.start.year,
        period.start.month,
    ) < DEBUT_REVALORISATION_CNSS_2002:
        return montant
    cnss = parameters(period).retraite.cnss
    base = where(
        avant_2002 & (montant > 0),
        montant + cnss.revalorisation_2002.montant_mensuel,
        montant,
    )
    if (
        period.start.year,
        period.start.month,
    ) >= DEBUT_REVALORISATION_CNSS_2006:
        base = where(
            avant_2007_08 & (base > 0),
            base * (1 + cnss.revalorisation_2006.taux),
            base,
        )
    if period.start.year < DEBUT_REVALORISATION_CNSS_2020:
        return base
    parametres_2020 = cnss.revalorisation_2020
    augmentation = max_(parametres_2020.taux * base, parametres_2020.minimum_mensuel)
    return where(avant_2020 & (base > 0), base + augmentation, base)


def _taux_cnss(jours, parametres):
    """Statutory rate: 50 % plus 1 % per 216-day period beyond 3 240 days."""
    tranches = floor(
        max_(jours - parametres.seuil_majoration_jours, 0) / parametres.tranche_jours
    )
    return min_(
        parametres.taux_base + tranches * parametres.majoration_par_tranche,
        parametres.taux_maximum,
    )


def _pension_cnss(salaire, taux, eligible, minimum=None):
    """Apply the rate and, when a statutory minimum applies, the floor."""
    pension = salaire * taux
    if minimum is not None:
        pension = max_(pension, minimum)
    return where(eligible, pension, 0.0)


class pension_vieillesse_cnss(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Pension de vieillesse mensuelle servie par la CNSS"
    reference = CNSS

    def formula_1972_10_01(person, period, parameters):
        """Before 1996-01-01: no statutory minimum (loi n° 18-96)."""
        parametres = parameters(period).retraite.cnss.vieillesse
        age = person("age", period)
        jours = max_(person("duree_assurance_retraite", period.start.year), 0)
        salaire = max_(person("salaire_moyen_reference_retraite", period), 0)
        eligible = (age >= parametres.age_legal) & (
            jours >= parametres.seuil_majoration_jours
        )
        pension = _pension_cnss(salaire, _taux_cnss(jours, parametres), eligible)
        return _revaloriser_pension_cnss(
            pension,
            period,
            parameters,
            person("pension_cnss_servie_avant_2002", period),
            person("pension_cnss_servie_avant_2007_08", period),
            person("pension_cnss_servie_avant_2020", period),
        )

    def formula_1996_01_01(person, period, parameters):
        """From 1996-01-01: statutory minimum (loi n° 18-96, décret 2-96-318)."""
        parametres = parameters(period).retraite.cnss.vieillesse
        age = person("age", period)
        jours = max_(person("duree_assurance_retraite", period.start.year), 0)
        salaire = max_(person("salaire_moyen_reference_retraite", period), 0)
        minimum = parameters(period).retraite.cnss.minimum_mensuel
        eligible = (age >= parametres.age_legal) & (
            jours >= parametres.seuil_majoration_jours
        )
        pension = _pension_cnss(
            salaire, _taux_cnss(jours, parametres), eligible, minimum
        )
        return _revaloriser_pension_cnss(
            pension,
            period,
            parameters,
            person("pension_cnss_servie_avant_2002", period),
            person("pension_cnss_servie_avant_2007_08", period),
            person("pension_cnss_servie_avant_2020", period),
        )

    def formula_2023_01_01(person, period, parameters):
        """Loi n° 02-24 (BO 7383) et Décret n° 2-25-265 (BO 7399).

        Note : la limite d'âge de 55 ans pour les mineurs de fond (art. 13 de
        la loi n° 02-24) n'est pas modélisée, conformément à docs/legislation/retraite.md.
        """
        parametres = parameters(period).retraite.cnss.vieillesse
        age = person("age", period)
        birth = person("birth", period)
        jours = max_(person("duree_assurance_retraite", period.start.year), 0)
        salaire = max_(person("salaire_moyen_reference_retraite", period), 0)

        # Art. 13 de la loi n° 02-24 : les assurés ayant atteint 60 ans avant
        # le 1er janvier 2023 (nés avant le 1er janvier 1963) restent soumis au
        # seuil de 3 240 jours.
        exclu_art13 = birth < datetime64("1963-01-01")
        duree_requise = where(
            exclu_art13,
            parametres.seuil_majoration_jours,
            parametres.duree_minimum_jours,
        )
        eligible = (age >= parametres.age_legal) & (jours >= duree_requise)

        # Décret n° 2-25-265 art. 1 : taux proportionnel arrondi à 2 décimales
        # en pourcentage (4 décimales en ratio) entre 1 320 et 3 239 jours.
        taux_proportionnel = round_(
            parametres.taux_base * (jours / parametres.seuil_majoration_jours), 4
        )
        taux = where(
            jours < parametres.seuil_majoration_jours,
            taux_proportionnel,
            _taux_cnss(jours, parametres),
        )

        # Décret n° 2-25-265 art. 2 : minimum mensuel échelonné selon la durée.
        tranches = parametres.minimum_mensuel_tranches
        minimum = select(
            [
                jours >= 2857,
                jours >= 2473,
                jours >= 2089,
                jours >= 1705,
                jours >= 1320,
            ],
            [
                tranches.tranche_2857_et_plus,
                tranches.tranche_2473_2856,
                tranches.tranche_2089_2472,
                tranches.tranche_1705_2088,
                tranches.tranche_1320_1704,
            ],
            default=0.0,
        )
        pension = max_(salaire * taux, minimum)
        pension = where(eligible, pension, 0.0)
        return _revaloriser_pension_cnss(
            pension,
            period,
            parameters,
            person("pension_cnss_servie_avant_2002", period),
            person("pension_cnss_servie_avant_2007_08", period),
            person("pension_cnss_servie_avant_2020", period),
        )


class pension_invalidite_cnss(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Pension d'invalidité mensuelle servie par la CNSS"
    reference = CNSS

    def formula_1972_10_01(person, period, parameters):
        """Before 1996-01-01: no statutory minimum (loi n° 18-96)."""
        return _formule_invalidite_cnss(person, period, parameters)

    def formula_1996_01_01(person, period, parameters):
        """From 1996-01-01: statutory minimum (loi n° 18-96, décret 2-96-318)."""
        minimum = parameters(period).retraite.cnss.minimum_mensuel
        return _formule_invalidite_cnss(person, period, parameters, minimum)


def _formule_invalidite_cnss(person, period, parameters, minimum=None):
    parametres = parameters(period).retraite.cnss.invalidite
    jours = person("duree_assurance_retraite", period.start.year)
    jours_douze_mois = person(
        "jours_assurance_douze_mois_invalidite", period.start.year
    )
    salaire = max_(person("salaire_moyen_reference_retraite", period), 0)
    accident = person("invalidite_origine_accident", period)
    age = person("age", period)
    # Article 47: at least 1 080 days of insurance, of which 108 in the
    # twelve months before the incapacity, unless the invalidity results
    # from an accident.
    duree_requise = (jours >= parametres.duree_minimum_jours) & (
        jours_douze_mois >= parametres.duree_minimum_douze_mois
    )
    eligible = (
        person("invalidite_reconnue", period)
        & (age < parametres.age_legal)
        & (accident | duree_requise)
    )
    taux = _taux_cnss(jours, parametres)
    taux = taux + where(
        person("assistance_tierce_personne", period),
        parametres.majoration_tierce_personne,
        0.0,
    )
    pension = _pension_cnss(salaire, taux, eligible, minimum)
    return _revaloriser_pension_cnss(
        pension,
        period,
        parameters,
        person("pension_cnss_servie_avant_2002", period),
        person("pension_cnss_servie_avant_2007_08", period),
        person("pension_cnss_servie_avant_2020", period),
    )


def _reference_survivants_revalorisee(person, period, parameters):
    """Deceased's pension, floored at 0 and uplifted by the 2002/2006/2020 increases."""
    reference = max_(person("pension_reference_survivants", period), 0.0)
    return _revaloriser_pension_cnss(
        reference,
        period,
        parameters,
        person("pension_reference_survivants_servie_avant_2002", period),
        person("pension_reference_survivants_servie_avant_2007_08", period),
        person("pension_reference_survivants_servie_avant_2020", period),
    )


class pension_survivants_cnss(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Pension de survivants mensuelle servie par la CNSS"
    reference = CNSS

    def formula_1972_10_01(person, period, parameters):
        """Dahir n° 1-72-184 art. 60 and 61 as enacted (BO 3121, 1972).

        Shares are per orphan; the total may not exceed the deceased's pension
        (art. 61), each category being reduced proportionally.
        """
        parametres = parameters(period).retraite.cnss.survivants
        conjoints = max_(person("nombre_conjoints_survivants", period), 0)
        doubles = max_(person("nombre_orphelins_pere_et_mere", period), 0)
        simples = max_(person("nombre_orphelins_pere_ou_mere", period), 0)
        parts = (
            where(conjoints > 0, parametres.part_conjoint, 0.0)
            + doubles * parametres.part_orphelin_pere_et_mere
            + simples * parametres.part_orphelin_pere_ou_mere
        )
        reference = _reference_survivants_revalorisee(person, period, parameters)
        reduction = where(parts > 1, 1 / max_(parts, 1), 1.0)
        return reference * parts * reduction

    def formula_2004_11_08(person, period, parameters):
        """Loi n° 17-02, BO n° 5263 (AR) of 8 Nov 2004, pp. 3879-3880.

        New art. 60: orphans' pension computed for all orphans together, at
        50 % (orphans of father and mother) or 25 % (orphans of father or
        mother), i.e. one share for all orphans, not per head; art. 3 repeals
        art. 61, so there is no ceiling at the deceased's pension. Literal
        reading: the orphans' share is 50 % of the deceased's pension; it
        cannot exceed 25 % when all orphans are orphans of father or mother.
        So 50 % if there is at least one orphan of father and mother, else
        25 % if there is at least one orphan of father or mother, else 0.
        """
        parametres = parameters(period).retraite.cnss.survivants
        conjoints = max_(person("nombre_conjoints_survivants", period), 0)
        doubles = max_(person("nombre_orphelins_pere_et_mere", period), 0)
        simples = max_(person("nombre_orphelins_pere_ou_mere", period), 0)
        parts = where(conjoints > 0, parametres.part_conjoint, 0.0) + where(
            doubles > 0,
            parametres.part_orphelin_pere_et_mere,
            where(simples > 0, parametres.part_orphelin_pere_ou_mere, 0.0),
        )
        reference = _reference_survivants_revalorisee(person, period, parameters)
        return reference * parts


# ---------------------------------------------------------------------------
# RCAR
# ---------------------------------------------------------------------------


class TypeLiquidationRcar(Enum):
    normale = "Retraite normale"
    proportionnelle = "Retraite proportionnelle"
    anticipee = "Retraite anticipée"
    invalidite = "Pension d'invalidité"


class type_liquidation_rcar(Variable):
    value_type = Enum
    entity = Person
    definition_period = YEAR
    possible_values = TypeLiquidationRcar
    default_value = TypeLiquidationRcar.normale
    label = "Type de liquidation de la pension RCAR"
    reference = RCAR


class salaire_annuel_moyen_carriere_rcar(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Salaire annuel moyen de carrière revalorisé (SAMCR) du régime RCAR"
    reference = RCAR


class annees_services_valables_rcar(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    label = "Années de services valables au RCAR (affiliation, validation, rachat)"
    reference = RCAR


class annees_validation_services_anterieurs_rcar(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    default_value = 0.0
    label = "Années de validation de services antérieurs au RCAR"
    reference = RCAR


class age_liquidation_rcar(Variable):
    value_type = int
    entity = Person
    definition_period = YEAR
    label = "Âge à la liquidation de la pension RCAR"
    reference = RCAR


class croissance_salaire_annuel_moyen_regime_rcar(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    default_value = 0.0
    unit = "/1"
    label = (
        "Taux de croissance du salaire annuel moyen du régime RCAR pour "
        "l'année (saisi par l'appelant)"
    )
    reference = RCAR_REFERENCES


class inflation_annuelle_rcar(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    default_value = 0.0
    unit = "/1"
    label = (
        "Taux d'évolution annuel de l'indice des prix à la consommation "
        "(saisi par l'appelant)"
    )
    reference = RCAR_REFERENCES


class appliquer_revalorisation_annuelle_samcr_rcar(Variable):
    """Option explicite d'application du taux annuel de revalorisation au SAMCR.

    À n'activer que si le SAMCR fourni n'est pas déjà revalorisé pour l'année
    considérée ; ne pas cumuler avec un SAMCR revalorisé en externe. Le taux
    s'applique une seule année et ne remplace pas la correction complète d'une
    carrière année par année.
    """

    value_type = bool
    entity = Person
    definition_period = YEAR
    default_value = False
    label = (
        "Appliquer le taux annuel de revalorisation RCAR au SAMCR fourni pour l'année"
    )
    reference = RCAR_REFERENCES


class taux_revalorisation_annuel_rcar(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "/1"
    label = "Taux annuel de revalorisation du régime général du RCAR"
    reference = RCAR_REFERENCES

    def formula(person, period, parameters):
        croissance = person("croissance_salaire_annuel_moyen_regime_rcar", period)
        inflation = person("inflation_annuelle_rcar", period)
        # Le paramètre rcar.revalorisation commence le 2021-08-19 ; l'application
        # au millésime partiel 2021 est un point à vérifier, on retient 2022.
        if period.start.year < DEBUT_TAUX_REVALORISATION_RCAR:
            return person.filled_array(0.0)
        parametres = parameters(period).retraite.rcar.revalorisation
        taux = min_(parametres.fraction_salaire * croissance, inflation)
        return max_(parametres.plancher, taux)


class pension_retraite_rcar(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Pension mensuelle du régime général du RCAR"
    reference = RCAR

    def formula(person, period, parameters):
        parametres = parameters(period).retraite.rcar
        samcr = max_(
            person("salaire_annuel_moyen_carriere_rcar", period.start.year), 0.0
        )
        appliquer = person(
            "appliquer_revalorisation_annuelle_samcr_rcar", period.start.year
        )
        taux_revalorisation = person(
            "taux_revalorisation_annuel_rcar", period.start.year
        )
        samcr = where(
            appliquer,
            samcr * (1 + taux_revalorisation),
            samcr,
        )
        # Dahir 1-77-216 art. 17 & Décret 2-77-551 arts. 28 et 35 (mod. Décret
        # 2-20-935 arts. 35 et 36) : le SAMCR est plafonné au salaire annuel
        # plafond du régime (4 fois le salaire annuel moyen, publié depuis 1978).
        if hasattr(parametres, "salaire_plafond_annuel"):
            samcr = min_(samcr, parametres.salaire_plafond_annuel)
        annees = max_(person("annees_services_valables_rcar", period.start.year), 0.0)
        validation = max_(
            person("annees_validation_services_anterieurs_rcar", period.start.year),
            0.0,
        )
        age = person("age_liquidation_rcar", period.start.year)
        type_liquidation = person("type_liquidation_rcar", period.start.year)

        # 2 % per valid year, plus 1 % per validated prior year once the rate
        # exceeds 60 % (RCAR régime général).
        taux = parametres.taux_par_annee * annees
        taux = taux + where(
            taux > parametres.seuil_taux_validation,
            parametres.taux_par_annee_validation * validation,
            0.0,
        )

        annees_invalidite = annees + max_(parametres.age_legal - age, 0)
        taux_invalidite = min_(
            parametres.taux_par_annee * annees_invalidite,
            parametres.taux_maximum_invalidite,
        )

        mois_anticipation = max_((parametres.age_legal - age) * MOIS_PAR_AN, 0)
        abattement_anticipation = min_(
            mois_anticipation * parametres.reduction_anticipation_par_mois,
            parametres.reduction_anticipation_maximum,
        )

        pension_normale = samcr * taux / MOIS_PAR_AN
        # Dahir 1-77-216 art. 21: proportional retirement at age 60 is fixed at
        # 2 % per valid year with no flat abatement (abattement_proportionnelle = 0).
        # Early retirement before 60 uses type_liquidation = anticipee.
        pension_proportionnelle = (
            samcr * taux * (1 - parametres.abattement_proportionnelle) / MOIS_PAR_AN
        )
        pension_anticipee = pension_normale * (1 - abattement_anticipation)
        pension_invalidite = samcr * taux_invalidite / MOIS_PAR_AN

        pension = select(
            [
                type_liquidation == TypeLiquidationRcar.normale,
                type_liquidation == TypeLiquidationRcar.proportionnelle,
                type_liquidation == TypeLiquidationRcar.anticipee,
                type_liquidation == TypeLiquidationRcar.invalidite,
            ],
            [
                pension_normale,
                pension_proportionnelle,
                pension_anticipee,
                pension_invalidite,
            ],
            default=0.0,
        )
        # Below three years of valid service the RCAR pays a pécule, not a
        # pension; the pécule is not modelled (see docs/legislation/retraite.md).
        pension = where(annees >= parametres.duree_minimum_annees, pension, 0.0)

        # Dahir 1-77-216 art. 35 bis (loi 91-12, then loi 96-15): minimum monthly
        # retirement or invalidity pension from 2012-07-01, for at least five
        # years of valid service; the full amount needs ten years. Death in
        # service, the cumul rule and survivors' pensions are not modelled.
        minimum = parametres.pension_minimale
        mois = (period.start.year, period.start.month)
        if mois < (2012, 7):
            return pension
        if mois < (2016, 9):
            # Until loi 96-15, the single minimum (1 000 DH) applied to every
            # duration of at least five years.
            montant_minimum = minimum.moins_de_10_ans
        else:
            montant_minimum = where(
                annees >= minimum.duree_plein_montant_annees,
                minimum.plus_de_10_ans,
                minimum.moins_de_10_ans,
            )
        ouvre_minimum = annees >= minimum.duree_minimum_annees
        return where(ouvre_minimum, max_(pension, montant_minimum), pension)
