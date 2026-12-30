"""Déductions sur le revenu global et option foncière libératoire.

Sources : Code Général des Impôts, article 28 (déductions — LF n° 43-06 pour
2007, BO n° 5487 bis ; LF n° 100-14 pour 2015, BO n° 6320 bis) et articles
64-IV et 73-II-F-12° (option foncière libératoire de 20 % — LF n° 60-24 pour
2025, BO n° 7362).

Les dons ne sont pas plafonnés par l'article 28-I. Les intérêts de prêt logement
sont plafonnés à 10 % du revenu global depuis 2007. Les primes d'assurance
retraite sont plafonnées à 6 % du revenu global de 2007 à 2014 puis à 10 % à
compter de 2015 ; pour un contribuable dont les revenus sont uniquement
salariaux, la déduction couvre la totalité du salaire net de 2007 à 2014 puis
50 % à compter de 2015. Pour un contribuable qui a des revenus salariaux et
d'autres catégories, le modèle retient le plus favorable des deux plafonds.

L'option de 20 % sur les loyers bruts est libératoire : les loyers sortent du
revenu global et la retenue n'est plus imputée. Elle n'est modélisée qu'à
compter de 2025 (limite documentée : les taux, seuils et l'exonération de
30 000 DH antérieurs ne sont pas encodés).
"""

from numpy import maximum as max_, minimum as min_, where
from openfisca_core.periods import YEAR
from openfisca_core.variables import Variable

from openfisca_morocco.debuts_modelisation import (
    DEBUT_DEDUCTIONS_GLOBALES,
    DEBUT_OPTION_FONCIER_LIBERATOIRE,
)
from openfisca_morocco.entities import Person


class dons_organismes(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Dons aux organismes visés à l'article 10-I-B-2°"
    reference = "https://www.tax.gov.ma"  # CGI, article 28


class interets_pret_logement(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Intérêts de prêt pour l'habitation principale"
    reference = "https://www.tax.gov.ma"  # CGI, article 28


class primes_assurance_retraite(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Primes d'assurance retraite déductibles"
    reference = "https://www.tax.gov.ma"  # CGI, article 28


class option_foncier_liberatoire(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
    default_value = False
    label = "Option pour l'imposition libératoire des loyers à 20 %"
    reference = "https://www.tax.gov.ma"  # CGI, article 64


def plafond_assurance_retraite(salaire, base, autres_revenus, params):
    """Plafond de l'article 28-III-A, selon la composition du revenu.

    Le taux salaire vaut 1 de 2007 à 2014 (déduction de la totalité des primes
    dans la limite du salaire net) puis 0,50 à compter de 2015.
    """
    plafond_salaire = salaire * params.taux_plafond_retraite_salaire
    plafond_global = base * params.taux_plafond_retraite
    return where(
        salaire > 0,
        where(autres_revenus, max_(plafond_salaire, plafond_global), plafond_salaire),
        plafond_global,
    )


class deductions_revenu_global(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Déductions de l'article 28, après application des plafonds"
    reference = "https://www.tax.gov.ma"  # CGI, article 28

    def formula(person, period, parameters):
        if period.start.year < DEBUT_DEDUCTIONS_GLOBALES:
            provided = (
                (person("dons_organismes", period) != 0)
                | (person("interets_pret_logement", period) != 0)
                | (person("primes_assurance_retraite", period) != 0)
            )
            if provided.any():
                raise ValueError("Article 28 deductions are only modelled from 2007.")
            return person.filled_array(0.0)
        params = parameters(period).impot_revenu.deductions.globales
        base = person("revenu_global_imposable", period)

        logement = min_(
            max_(person("interets_pret_logement", period), 0),
            base * params.taux_plafond_logement,
        )

        salaire = person("salaire_net_imposable", period)
        autres_revenus = (
            (person("revenu_professionnel_net", period) != 0)
            | (person("revenus_fonciers_bruts", period) != 0)
            | (person("chiffre_affaires_professionnel", period) != 0)
            | (person("revenus_etrangers_bruts", period) != 0)
            | (person("revenus_capitaux_etrangers_bruts", period) != 0)
            | (person("dividendes_bruts", period) != 0)
            | (person("interets_bruts", period) != 0)
            | (person("plus_values_actions_cotees", period) != 0)
            | (person("plus_values_titres_non_cotes", period) != 0)
            | (person("profits_capitaux_etrangers", period) != 0)
        )
        # Article 28-III-A : 50 % du salaire net pour un contribuable dont les
        # revenus sont uniquement salariaux ; 10 % du revenu global sinon. Un
        # contribuable qui a aussi des revenus salariaux peut opter pour l'un ou
        # l'autre plafond : le modèle retient le plus favorable.
        plafond_retraite = plafond_assurance_retraite(
            salaire, base, autres_revenus, params
        )
        retraite = min_(
            max_(person("primes_assurance_retraite", period), 0),
            plafond_retraite,
        )

        dons = max_(person("dons_organismes", period), 0)
        return dons + logement + retraite


class revenu_imposable_apres_deductions(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Revenu global imposable après déductions de l'article 28"
    reference = "https://www.tax.gov.ma"  # CGI, article 28

    def formula(person, period, parameters):
        return max_(
            person("revenu_global_imposable", period)
            - person("deductions_revenu_global", period),
            0,
        )


class impot_foncier_liberatoire(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Impôt libératoire de 20 % sur les loyers bruts"
    reference = "https://www.tax.gov.ma"  # CGI, article 73

    def formula(person, period, parameters):
        if period.start.year < DEBUT_OPTION_FONCIER_LIBERATOIRE:
            provided = (person("revenus_fonciers_bruts", period) != 0) | person(
                "option_foncier_liberatoire", period
            )
            if provided.any():
                raise ValueError(
                    "The liberatory rental option is only modelled from 2025; "
                    "earlier rules are not encoded."
                )
            return person.filled_array(0.0)
        params = parameters(period).impot_revenu.deductions.globales
        brut = max_(person("revenus_fonciers_bruts", period), 0)
        return where(
            person("option_foncier_liberatoire", period),
            brut * params.taux_foncier_liberatoire,
            0.0,
        )
