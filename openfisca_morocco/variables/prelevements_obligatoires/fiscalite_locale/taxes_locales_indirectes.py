"""Taxes locales indirectes (loi n° 47-06).

Modèle de deux taxes indirectes locales de la loi n° 47-06 relative à la
fiscalité des collectivités territoriales, et avant 2008 des taxes abrogées
qu'elle remplace (loi n° 47-06, articles 176 à 178) :

- taxe sur les débits de boissons (articles 64 à 69 ; loi n° 30-89, articles
  49 à 54, avant 2008) ;
- taxe de séjour (articles 70 à 76 ; loi n° 30-89, articles 119 à 125, avant
  2008).
"""

from numpy import clip, maximum as max_, minimum as min_, round as round_, select, where
from openfisca_core.indexed_enums import Enum
from openfisca_core.periods import YEAR
from openfisca_core.variables import Variable

from openfisca_morocco.debuts_modelisation import (
    DEBUT_TAXE_DEBITS_BOISSONS,
    DEBUT_TAXE_SEJOUR,
)
from openfisca_morocco.entities import Company

BO_5584_DEBITS = "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5584_fr.pdf#page=19"
BO_5584_SEJOUR = "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5584_fr.pdf#page=20"
BO_7014_SEJOUR = "https://www.sgg.gov.ma/BO/bo_fr/2021/BO_7014_fr.pdf#page=12"
BO_4023_DEBITS = "https://www.sgg.gov.ma/BO/bo_fr/1989/bo_4023_fr.pdf#page=64"
BO_4023_SEJOUR = "https://www.sgg.gov.ma/BO/bo_fr/1989/bo_4023_fr.pdf#page=68"


class recettes_boissons_hors_tva(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    default_value = 0.0
    label = (
        "Recettes brutes annuelles des ventes de boissons à consommer sur place "
        "(hors TVA depuis 2008, article 65 ; avant 2008, recettes brutes de "
        "toute nature, article 50 de la loi n° 30-89)"
    )
    reference = (BO_5584_DEBITS, BO_4023_DEBITS)


class taux_communal_debits_boissons(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "/1"
    default_value = 0.0
    label = (
        "Taux communal de la taxe sur les débits de boissons (10 % maximum et "
        "aucun minimum avant 2008, article 51-b de la loi n° 30-89 ; 2 % à 10 % "
        "depuis 2008, article 66 de la loi n° 47-06)"
    )
    reference = (BO_5584_DEBITS, BO_4023_DEBITS)


class taxe_debits_boissons(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Taxe annuelle sur les débits de boissons (articles 64 à 69 ; loi "
        "n° 30-89, articles 49 à 54, avant 2008)"
    )
    reference = (BO_5584_DEBITS, BO_4023_DEBITS)

    def formula(entreprise, period, parameters):
        if period.start.year < DEBUT_TAXE_DEBITS_BOISSONS:
            return entreprise.filled_array(0.0)
        p = parameters(period).fiscalite_locale.taxe_debits_boissons
        recettes = max_(entreprise("recettes_boissons_hors_tva", period), 0.0)
        taux_saisi = entreprise("taux_communal_debits_boissons", period)
        taux_effectif = where(
            taux_saisi > 0.0,
            clip(taux_saisi, p.taux_minimum, p.taux_maximum),
            0.0,
        )
        return round_(recettes * taux_effectif, 2)


class CategorieEtablissementSejour(Enum):
    non_renseignee = "Non renseignée"
    luxe = "Maisons d'hôtes, centres/palais de congrès, hôtels de luxe"
    hotel_5_etoiles = "Hôtels 5 étoiles et clubs privés (clubs hôteliers depuis 2021)"
    hotel_4_etoiles = "Hôtels 4 étoiles et villages de vacances"
    hotel_3_etoiles = "Hôtels 3 étoiles et résidences touristiques"
    hotel_1_2_etoiles = (
        "Hôtels 2 étoiles et 1 étoile, gîtes, relais et autres ; depuis 2021, "
        "établissements et autres formes d'hébergement touristique"
    )
    motel = (
        "Motels (avant 2008 : catégorie des hôtels 3 étoiles, maximum 5 DH ; "
        "depuis 2008 : catégorie des hôtels 1-2 étoiles)"
    )
    riad_maison_touristes = "Riads et maisons loués aux touristes (depuis 2021)"
    exonere = (
        "Hôtel non classé, pension, camping-caravaning, auberge de jeunesse "
        "(exonérés jusqu'en 2020 ; depuis 2021, tarif des autres formes "
        "d'hébergement touristique)"
    )


class categorie_etablissement_sejour(Variable):
    value_type = Enum
    possible_values = CategorieEtablissementSejour
    default_value = CategorieEtablissementSejour.non_renseignee
    entity = Company
    definition_period = YEAR
    label = (
        "Catégorie de l'établissement d'hébergement touristique pour la taxe "
        "de séjour (articles 71 et 73 ; articles 119 et 120 de la loi n° 30-89 "
        "avant 2008)"
    )
    reference = (BO_4023_SEJOUR, BO_5584_SEJOUR, BO_7014_SEJOUR)


class nuitees_totales(Variable):
    value_type = int
    entity = Company
    definition_period = YEAR
    default_value = 0
    label = "Nombre total annuel de nuitées enregistrées dans l'établissement"
    reference = BO_5584_SEJOUR


class nuitees_enfants_moins_12_ans(Variable):
    value_type = int
    entity = Company
    definition_period = YEAR
    default_value = 0
    label = (
        "Nombre annuel de nuitées exonérées d'enfants de moins de 12 ans (article 71)"
    )
    reference = BO_5584_SEJOUR


class nuitees_enfants_moins_10_ans(Variable):
    value_type = int
    entity = Company
    definition_period = YEAR
    default_value = 0
    label = (
        "Nombre annuel de nuitées exonérées d'enfants de moins de 10 ans "
        "(article 121 de la loi n° 30-89, avant 2008)"
    )
    reference = BO_4023_SEJOUR


class prix_nuitee_par_personne(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    default_value = 0.0
    label = (
        "Prix de la nuitée par personne, utilisé pour le plafond de 10 % des "
        "catégories luxe et 5 étoiles avant 2008 (article 120 de la loi "
        "n° 30-89) ; zéro si non renseigné"
    )
    reference = BO_4023_SEJOUR


class taux_communal_sejour(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    default_value = 0.0
    label = (
        "Tarif communal de la taxe de séjour par personne et par nuitée, "
        "fixé par délibération du conseil communal (article 73 ; avant 2008, "
        "arrêté local dans les maximums de l'article 120 de la loi n° 30-89)"
    )
    reference = (BO_4023_SEJOUR, BO_5584_SEJOUR)


class taxe_sejour(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Taxe de séjour annuelle (articles 70 à 76 ; loi n° 30-89, articles "
        "119 à 125, avant 2008)"
    )
    reference = (BO_4023_SEJOUR, BO_5584_SEJOUR, BO_7014_SEJOUR)

    def formula(entreprise, period, parameters):
        if (period.start.year, period.start.month) < DEBUT_TAXE_SEJOUR:
            return entreprise.filled_array(0.0)
        # Loi n° 30-89, articles 119 à 121 : taux maximums seulement ;
        # enfants de moins de 10 ans exonérés ; plafond de 10 % du prix de la
        # nuitée par personne pour les catégories luxe et 5 étoiles/clubs
        # privés ; les motels relèvent de la catégorie des hôtels 3 étoiles.
        p = parameters(period).fiscalite_locale.taxe_sejour.tarif_communal
        categorie = entreprise("categorie_etablissement_sejour", period)
        categories = [
            (CategorieEtablissementSejour.luxe, p.luxe),
            (CategorieEtablissementSejour.hotel_5_etoiles, p.hotel_5_etoiles),
            (CategorieEtablissementSejour.hotel_4_etoiles, p.hotel_4_etoiles),
            (CategorieEtablissementSejour.hotel_3_etoiles, p.hotel_3_etoiles),
            (CategorieEtablissementSejour.hotel_1_2_etoiles, p.hotel_1_2_etoiles),
            (CategorieEtablissementSejour.motel, p.hotel_3_etoiles),
        ]
        return _taxe_sejour_avant_2008(entreprise, period, categorie, categories)

    def formula_2008_01_01(entreprise, period, parameters):
        # Texte de 2007 : les établissements de la catégorie « exonere » ne
        # paient pas (article 71 initial) ; les motels relèvent de la
        # catégorie des hôtels 1-2 étoiles.
        p = parameters(period).fiscalite_locale.taxe_sejour.tarif_communal
        categorie = entreprise("categorie_etablissement_sejour", period)
        categories = [
            (CategorieEtablissementSejour.luxe, p.luxe),
            (CategorieEtablissementSejour.hotel_5_etoiles, p.hotel_5_etoiles),
            (CategorieEtablissementSejour.hotel_4_etoiles, p.hotel_4_etoiles),
            (CategorieEtablissementSejour.hotel_3_etoiles, p.hotel_3_etoiles),
            (CategorieEtablissementSejour.hotel_1_2_etoiles, p.hotel_1_2_etoiles),
            (CategorieEtablissementSejour.motel, p.hotel_1_2_etoiles),
        ]
        return _taxe_sejour(entreprise, period, categorie, categories)

    def formula_2021_01_01(entreprise, period, parameters):
        # Loi n° 07-20 : l'article 71 n'exonère plus que les enfants de moins
        # de 12 ans ; les anciens établissements exonérés relèvent de la
        # catégorie résiduelle g) « établissements et autres formes
        # d'hébergement touristique » ; les riads et maisons loués aux
        # touristes forment la catégorie d) (article 73).
        p = parameters(period).fiscalite_locale.taxe_sejour.tarif_communal
        categorie = entreprise("categorie_etablissement_sejour", period)
        categories = [
            (CategorieEtablissementSejour.luxe, p.luxe),
            (CategorieEtablissementSejour.hotel_5_etoiles, p.hotel_5_etoiles),
            (CategorieEtablissementSejour.hotel_4_etoiles, p.hotel_4_etoiles),
            (CategorieEtablissementSejour.hotel_3_etoiles, p.hotel_3_etoiles),
            (CategorieEtablissementSejour.hotel_1_2_etoiles, p.hotel_1_2_etoiles),
            (CategorieEtablissementSejour.motel, p.hotel_1_2_etoiles),
            (
                CategorieEtablissementSejour.riad_maison_touristes,
                p.riad_maison_touristes,
            ),
            (CategorieEtablissementSejour.exonere, p.hotel_1_2_etoiles),
        ]
        return _taxe_sejour(entreprise, period, categorie, categories)


def _taxe_sejour(entreprise, period, categorie, categories):
    """Nuitées imposables × tarif communal borné à la fourchette de la catégorie."""
    nuitees_tot = max_(entreprise("nuitees_totales", period), 0)
    nuitees_enf = max_(entreprise("nuitees_enfants_moins_12_ans", period), 0)
    nuitees_imposables = max_(nuitees_tot - nuitees_enf, 0)

    conditions = [categorie == valeur for valeur, _ in categories]
    tarif_min = select(conditions, [noeud.minimum for _, noeud in categories], 0.0)
    tarif_max = select(conditions, [noeud.maximum for _, noeud in categories], 0.0)

    taux_saisi = entreprise("taux_communal_sejour", period)
    tarif_effectif = where(
        (taux_saisi > 0.0) & (tarif_max > 0.0),
        clip(taux_saisi, tarif_min, tarif_max),
        0.0,
    )
    return round_(nuitees_imposables * tarif_effectif, 2)


def _taxe_sejour_avant_2008(entreprise, period, categorie, categories):
    """Taxe de séjour de la loi n° 30-89 (taux maximums et plafond de 10 %)."""
    nuitees_tot = max_(entreprise("nuitees_totales", period), 0)
    nuitees_enf = max_(entreprise("nuitees_enfants_moins_10_ans", period), 0)
    nuitees_imposables = max_(nuitees_tot - nuitees_enf, 0)

    conditions = [categorie == valeur for valeur, _ in categories]
    tarif_min = select(conditions, [noeud.minimum for _, noeud in categories], 0.0)
    tarif_max = select(conditions, [noeud.maximum for _, noeud in categories], 0.0)

    # Article 120, deuxième alinéa : pour les catégories luxe et 5 étoiles /
    # clubs privés, le tarif ne peut excéder 10 % du prix de la nuitée par
    # personne.
    plafonnee = (categorie == CategorieEtablissementSejour.luxe) | (
        categorie == CategorieEtablissementSejour.hotel_5_etoiles
    )
    prix = max_(entreprise("prix_nuitee_par_personne", period), 0.0)
    tarif_max = where(
        plafonnee & (prix > 0.0),
        min_(tarif_max, 0.10 * prix),
        tarif_max,
    )

    taux_saisi = entreprise("taux_communal_sejour", period)
    tarif_effectif = where(
        (taux_saisi > 0.0) & (tarif_max > 0.0),
        clip(taux_saisi, tarif_min, tarif_max),
        0.0,
    )
    return round_(nuitees_imposables * tarif_effectif, 2)
