"""Droits d'enregistrement et droits de conservation foncière.

Sources : Code Général des Impôts (BO n° 5487 bis du 1er janvier 2007),
articles 127 à 155 ; lois de finances n° 38-07 pour 2008 (BO n° 5591 bis,
taux applicables au 1er janvier 2008), n° 22-12 pour 2012 (BO n° 6048, 4 %
pour les immeubles bâtis et terrains nus à compter du 17 mai 2012), n° 115-12
pour 2013 (BO n° 6113 bis, droit fixe de 1 000 DH et seuil de 500 000 DH ;
date d'effet non confirmée, point à vérifier), n° 73-16 pour 2017 (BO n° 6577
bis, 5 % pour les terrains nus à compter du 12 juin 2017), n° 68-17 pour 2018
(BO n° 6633 bis, exonération des apports en numéraire et taux de 1 % pour les
apports en capital au 1er janvier 2018), n° 65-20 pour 2021 (BO n° 6944 bis,
0,5 % pour les apports en capital au 1er janvier 2021) et n° 50-25 pour 2026
(supplément de 2 %, BO n° 7465 bis) ; Décret n° 2-16-375 (BO n° 6484 du
21 juillet 2016 ; date d'effet et folios imprimés à vérifier) pour la
conservation foncière.

Taux d'enregistrement :

- locaux construits (habitation, commercial, professionnel, administratif) :
  2,5 % en 2007, 3 % du 1er janvier 2008 au 16 mai 2012, 4 % depuis le
  17 mai 2012 (art. 133-I-B puis 133-I-F-1°) ; les terrains supportant ces
  locaux bénéficient aussi du taux des locaux dans la limite de cinq fois la
  superficie couverte, l'excédent relevant du taux des terrains nus
  (art. 133-I-F-1°) ;
- terrains nus ou constructions destinées à être démolies : 2,5 % en 2007,
  3 % du 1er janvier 2008 au 16 mai 2012, 4 % du 17 mai 2012 au 11 juin 2017,
  5 % depuis le 12 juin 2017 (art. 133-I-B, 133-I-F-2° puis 133-I-G-1°) ;
- fonds de commerce : 5 % en 2007, 6 % depuis le 1er janvier 2008
  (art. 133-I-A-1°) ; les marchandises en stock cédées avec le fonds, lorsqu'elles
  font l'objet d'un inventaire détaillé et d'une estimation séparée, sont
  taxées à 1 % en 2007 puis 1,5 % (art. 133-I-C-10°) ;
- biens meubles : 2,5 % en 2007, 3 % depuis le 1er janvier 2008
  (art. 133-I-B-5°) ;
- apports en capital : 0,5 % en 2007, 1,5 % du 1er janvier 2008 au
  31 décembre 2017, 1 % du 1er janvier 2018 au 31 décembre 2020 et 0,5 %
  depuis le 1er janvier 2021 (art. 133-I-D-8°, D-10° puis H). Les apports en
  numéraire purs et simples sont exonérés à compter du 1er janvier 2018
  (art. 129-IV-23°) et étaient donc imposables auparavant. Le droit fixe de
  1 000 DH pour un capital souscrit total n'excédant pas 500 000 DH s'applique
  à partir de 2013 (art. 135-I-1°) ; avant 2013, le droit proportionnel
  s'applique avec le minimum de 1 000 DH. La prime d'émission est exclue du
  seuil de 500 000 DH mais entre dans l'assiette du droit sur les apports
  (circulaire 721 ; application à l'ensemble de la période comme choix de
  modélisation, point à vérifier avant 2018). Le passif affectant les apports
  est exclu de l'assiette du droit sur les apports et taxé comme une mutation
  selon la nature des biens auxquels il se rapporte (art. 133-I-H ; application
  avant 2018 comme choix de modélisation, point à vérifier).

Les droits proportionnels ont un minimum de perception de 100 DH
(art. 133-II), et un supplément de 2 % s'applique, pour les actes établis à
compter du 1er juillet 2026 (LF n° 50-25 pour 2026, art. 7-I et IV-15, BO
n° 7465 bis pp. 3836 et 3842), lorsque l'acte ne mentionne pas les modalités et
références de règlement (`references_paiement_omises`), ou lorsque le prix n'est
pas acquitté par un moyen traçable prévu à l'article 11-II (`paiement_par_moyen_tracable`).
En cas de paiement mixte, le supplément ne s'applique qu'à la partie payée en
espèces (`montant_paye_en_especes`, art. 133-III, dernier alinéa). Pour les
immeubles, seul un prix total supérieur à 300 000 DH est concerné ; le fonds de
commerce n'a pas de seuil.

Les exonérations de l'article 129 encodées sont sélectionnées par un motif
énuméré (`motif_exoneration_enregistrement`) : le caller atteste que les
conditions légales propres au motif (réciprocité, convention, engagement de
construction, attestation, etc.) sont remplies. Les exonérations de
l'article 129-IV-23° (apports en numéraire, apports en nature purs et simples
évalués par un commissaire aux apports) et 129-IV-24° (terrains d'établissement
hôtelier) sont datées du 1er janvier 2018 (LF n° 68-17) et refusées avant
cette date. Les autres motifs de l'article 129 ne sont appliqués qu'à partir de
2021 : leur date d'édiction antérieure est un point à vérifier et une
simulation antérieure qui les invoque lève une erreur.

Conservation foncière (Décret n° 2-16-375, chapitre II-A) : 1,5 % ad valorem
+ 100 DH de droit fixe, avec un minimum de perception de 500 DH. Le certificat
de propriété (100 DH, chapitre IV-H-1) est une formalité distincte et
optionnelle, exposée par `demande_certificat_propriete`. Le décret est publié
le 21 juillet 2016 ; le modèle annuel retient 2016 comme premier exercice et
lit le tarif à cette date (point à vérifier). Avant 2016, le frais est nul :
l'ancien régime de conservation n'est pas modélisé (limitation).

Le type d'acquisition n'a pas de valeur par défaut : sans `type_acquisition`,
aucun droit n'est calculé. Le pipeline d'enregistrement est encodé à partir de
2007 (CGI 2007 et lois de finances successives) ; une simulation antérieure à
2007 qui fournit l'un des inputs du droit concerné lève une erreur. Deux
acquisitions au plus peuvent être déclarées par entité et par année (champs
primaires et champs suffixés `_2`). Le supplément de 2 % de l'article 133-III
ne s'applique qu'à compter du 1er juillet 2026.
"""

from datetime import date

from numpy import clip, datetime64, maximum as max_, minimum as min_, select, where
from openfisca_core.indexed_enums import Enum
from openfisca_core.periods import ETERNITY, YEAR
from openfisca_core.variables import Variable

from openfisca_morocco.debuts_modelisation import (
    DEBUT_CONSERVATION_FONCIERE,
    DEBUT_DROIT_FIXE_CONSTITUTION,
    DEBUT_ENREGISTREMENT,
    DEBUT_EXONERATIONS_ARTICLE_129_NON_DATEES,
    DEBUT_EXONERATIONS_LF_68_17,
)
from openfisca_morocco.entities import Company, Household

BO_CGI = "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5487-bis_fr.pdf"
BO_50_25 = "https://www.sgg.gov.ma/BO/FR/2873/2025/BO_7465-bis_fr.pdf#page=28"
BO_6484 = "https://www.sgg.gov.ma/BO/bo_fr/2016/BO_6484_Fr.pdf"


class TypeAcquisition(Enum):
    non_renseigne = "Non renseigné"
    immeuble_bati = "Local construit"
    terrain_nu = "Terrain nu ou construction à démolir"
    fonds_commerce = "Fonds de commerce"


class MotifExonerationEnregistrement(Enum):
    aucune = "Aucune exonération"
    etat_etranger_representation = (
        "État étranger — représentation diplomatique ou consulaire (art. 129-I-1°)"
    )
    etat_habous_collectivites = (
        "État, Habous ou collectivités territoriales (art. 129-II)"
    )
    associations_handicapes = (
        "Association reconnue s'occupant de personnes handicapées (art. 129-III-6°)"
    )
    organismes_interet_public = (
        "Organisme d'intérêt public ou fondation assimilée (art. 129-III-7° et 10°)"
    )
    promoteur_immobilier_terrains = "Promoteur immobilier — terrains à bâtir (art. 129-IV-2°, conditions art. 130-II)"
    etablissement_hotelier_terrains = "Établissement hôtelier — terrains nus (art. 129-IV-24°, conditions art. 130-VII)"
    zone_acceleration_industrielle = (
        "Société installée en zone d'accélération industrielle (art. 129-IV-5°)"
    )
    casablanca_finance_city = "Société Casablanca Finance City (art. 129-IV-22°)"
    apport_nature_pur_simple = (
        "Apport en nature pur et simple évalué par un commissaire aux apports "
        "(art. 129-IV-23°, second alinéa)"
    )
    passif_restructuration = (
        "Prise en charge du passif lors d'une restructuration (art. 129-IV-8°)"
    )


# Exonérations datées par LF n° 68-17 (applicables au 1er janvier 2018) et
# exonérations dont la date d'édiction antérieure à 2021 n'a pas été tracée
# (point à vérifier ; elles ne sont appliquées qu'à partir de 2021).
_EXONERATIONS_ACQUISITION_2018 = (
    MotifExonerationEnregistrement.etablissement_hotelier_terrains,
)
_EXONERATIONS_ACQUISITION_NON_DATEES = (
    MotifExonerationEnregistrement.etat_etranger_representation,
    MotifExonerationEnregistrement.etat_habous_collectivites,
    MotifExonerationEnregistrement.associations_handicapes,
    MotifExonerationEnregistrement.organismes_interet_public,
    MotifExonerationEnregistrement.promoteur_immobilier_terrains,
    MotifExonerationEnregistrement.zone_acceleration_industrielle,
)
_EXONERATIONS_ACQUISITION = (
    _EXONERATIONS_ACQUISITION_2018 + _EXONERATIONS_ACQUISITION_NON_DATEES
)

_EXONERATIONS_CAPITAL_2018 = (MotifExonerationEnregistrement.apport_nature_pur_simple,)
_EXONERATIONS_CAPITAL_ENTIER = (
    MotifExonerationEnregistrement.casablanca_finance_city,
    MotifExonerationEnregistrement.zone_acceleration_industrielle,
)
_EXONERATIONS_CAPITAL_NON_DATEES = _EXONERATIONS_CAPITAL_ENTIER + (
    MotifExonerationEnregistrement.passif_restructuration,
)
_EXONERATIONS_ASSIETTE_CAPITAL = _EXONERATIONS_CAPITAL_2018
_EXONERATIONS_PASSIF = (
    MotifExonerationEnregistrement.passif_restructuration,
) + _EXONERATIONS_CAPITAL_ENTIER


def _est_dans(valeur, options):
    resultat = valeur == options[0]
    for option in options[1:]:
        resultat = resultat | (valeur == option)
    return resultat


def _verifier_exonerations_datees(motif, period, motifs_2018, motifs_non_datees):
    """Refuse d'appliquer un motif d'exonération avant sa date modélisée."""
    annee = period.start.year
    if annee >= DEBUT_EXONERATIONS_ARTICLE_129_NON_DATEES:
        return
    interdits = motifs_non_datees
    if annee < DEBUT_EXONERATIONS_LF_68_17:
        interdits = motifs_2018 + motifs_non_datees
    if _est_dans(motif, interdits).any():
        raise ValueError(
            "Article 129 exemptions are modelled from 2018 for the LF 68-17 "
            "provisions and from 2021 for the other motives (pre-2021 "
            "enactment dates are a point à vérifier)."
        )


def _parametres_conservation(parameters, period):
    """Tarif de conservation foncière applicable à l'année ``period``.

    Le décret est publié le 21 juillet 2016 ; pour l'année 2016 la période
    annuelle commence avant cette date, on lit donc le tarif à la date de
    publication. À partir de 2017 la lecture au 1er janvier suffit.
    """
    if period.start.year == DEBUT_CONSERVATION_FONCIERE:
        return parameters(
            f"{DEBUT_CONSERVATION_FONCIERE}-07-21"
        ).fiscalite_indirecte.droits_enregistrement.conservation_fonciere
    return parameters(
        period
    ).fiscalite_indirecte.droits_enregistrement.conservation_fonciere


def _droits_enregistrement(
    nature,
    valeur,
    terrain_attache,
    superficie_couverte,
    superficie_terrain,
    marchandises_stock,
    inventaire_detaille_stock,
    tracable,
    montant_especes,
    references_omises,
    exonere,
    date_acte,
    params,
):
    valeur = max_(valeur, 0)
    terrain_attache = clip(terrain_attache, 0, valeur)
    superficie_couverte = max_(superficie_couverte, 0)
    superficie_terrain = max_(superficie_terrain, 0)
    marchandises_stock = clip(marchandises_stock, 0, valeur)

    # Art. 133-I-F-1° : le terrain supportant des locaux construits bénéficie
    # du taux des locaux construits dans la limite de cinq fois la superficie
    # couverte. La fraction excédentaire est taxée comme un terrain nu
    # (art. 133-I-G).
    limite_superficie = 5.0 * superficie_couverte
    superficie_eligible = min_(superficie_terrain, limite_superficie)
    part_eligible = where(
        superficie_terrain > 0,
        superficie_eligible / where(superficie_terrain > 0, superficie_terrain, 1.0),
        1.0,
    )
    base_construite_4 = (valeur - terrain_attache) + terrain_attache * part_eligible
    base_terrain_5 = terrain_attache * (1.0 - part_eligible)
    droits_immeuble_bati = (
        base_construite_4 * params.immeuble_bati + base_terrain_5 * params.terrain_nu
    )
    droits_terrain_nu = valeur * params.terrain_nu

    # Art. 133-I-C-10° : les marchandises en stock cédées avec le fonds de
    # commerce sont taxées au taux des marchandises en stock (1 % en 2007,
    # 1,5 % depuis 2008) si elles font l'objet d'un inventaire détaillé et
    # d'une estimation séparée.
    stock_taxable = where(inventaire_detaille_stock, marchandises_stock, 0.0)
    droits_fonds_commerce = (
        valeur - stock_taxable
    ) * params.fonds_commerce + stock_taxable * params.marchandises_stock

    droits_bruts = select(
        [
            nature == TypeAcquisition.immeuble_bati,
            nature == TypeAcquisition.terrain_nu,
            nature == TypeAcquisition.fonds_commerce,
        ],
        [
            droits_immeuble_bati,
            droits_terrain_nu,
            droits_fonds_commerce,
        ],
        0.0,
    )
    actif = (nature != TypeAcquisition.non_renseigne) & (valeur > 0)
    droits = where(actif, max_(droits_bruts, params.minimum_proportionnel), 0.0)
    droits = where(exonere, 0.0, droits)

    # CGI art. 133-III (LF n° 50-25, art. 7-I & IV-15, BO n° 7465 bis pp. 3836
    # & 3842) : supplément de 2 % pour les actes établis à compter du 1er
    # juillet 2026. Le seuil de 300 000 DH s'apprécie sur le prix total de
    # l'immeuble ; le fonds de commerce est visé sans seuil.
    # - Si l'acte omet les modalités/références de règlement, ou si le prix
    #   n'est pas traçable sans fraction espèces isolée, les 2 % portent sur
    #   tout le prix.
    # - En cas de paiement mixte (espèces + moyen traçable art. 11-II), les 2 %
    #   ne portent que sur la partie payée en espèces (dernier alinéa).
    if not hasattr(params, "supplement_non_tracable"):
        return droits
    seuil_applicable = (nature == TypeAcquisition.fonds_commerce) | (
        valeur > params.seuil_non_tracable
    )
    especes = clip(montant_especes, 0, valeur)
    base_supplement = where(
        references_omises | ((~tracable) & (especes <= 0)),
        valeur,
        especes,
    )
    supplement = where(
        (date_acte >= datetime64("2026-07-01")) & seuil_applicable,
        base_supplement * params.supplement_non_tracable,
        0.0,
    )
    return droits + where(droits > 0, supplement, 0.0)


def _conservation(nature, valeur, certificat, params):
    inscription = max_(valeur * params.taux + params.droit_fixe, params.minimum)
    return where(
        (nature == TypeAcquisition.non_renseigne)
        | (nature == TypeAcquisition.fonds_commerce)
        | (valeur <= 0),
        0.0,
        inscription + where(certificat, params.certificat, 0.0),
    )


def _noms_acquisition(societe, suffixe=""):
    suffixe_entite = ("_societe" if societe else "") + suffixe
    return {
        "nature": "type_acquisition_immobiliere" + suffixe_entite,
        "valeur": "valeur_bien_acquis" + suffixe_entite,
        "paiement_tracable": "paiement_par_moyen_tracable" + suffixe_entite,
        "especes": "montant_paye_en_especes" + suffixe_entite,
        "references": "references_paiement_omises" + suffixe_entite,
        "certificat": "demande_certificat_propriete" + suffixe_entite,
        "date": "date_acte_enregistrement" + suffixe_entite,
        "motif": "motif_exoneration_enregistrement" + suffixe_entite,
        "terrain_attache": "valeur_terrain_attache" + suffixe_entite,
        "superficie_couverte": "superficie_couverte_batie" + suffixe_entite,
        "superficie_terrain": "superficie_terrain_attache" + suffixe_entite,
        "stock": "valeur_marchandises_stock" + suffixe_entite,
        "inventaire_stock": "inventaire_detaille_marchandises_stock" + suffixe_entite,
    }


def _acquisition_renseignee(entity, period, societe, suffixe=""):
    noms = _noms_acquisition(societe, suffixe)
    return (
        (entity(noms["valeur"], period) != 0)
        | (entity(noms["nature"], period) != TypeAcquisition.non_renseigne)
        | ~entity(noms["paiement_tracable"], period)
        | (entity(noms["especes"], period) != 0)
        | entity(noms["references"], period)
        | entity(noms["certificat"], period)
        | (entity(noms["motif"], period) != MotifExonerationEnregistrement.aucune)
        | (entity(noms["terrain_attache"], period) != 0)
        | (entity(noms["superficie_couverte"], period) != 0)
        | (entity(noms["superficie_terrain"], period) != 0)
        | (entity(noms["stock"], period) != 0)
        | entity(noms["inventaire_stock"], period)
    )


def _droits_acquisition_entite(entity, period, parameters, societe, suffixe=""):
    noms = _noms_acquisition(societe, suffixe)
    params = parameters(period).fiscalite_indirecte.droits_enregistrement.enregistrement
    nature = entity(noms["nature"], period)
    motif = entity(noms["motif"], period)
    _verifier_exonerations_datees(
        motif,
        period,
        _EXONERATIONS_ACQUISITION_2018,
        _EXONERATIONS_ACQUISITION_NON_DATEES,
    )
    exonere = _est_dans(motif, _EXONERATIONS_ACQUISITION)
    return _droits_enregistrement(
        nature,
        max_(entity(noms["valeur"], period), 0),
        entity(noms["terrain_attache"], period),
        entity(noms["superficie_couverte"], period),
        entity(noms["superficie_terrain"], period),
        entity(noms["stock"], period),
        entity(noms["inventaire_stock"], period),
        entity(noms["paiement_tracable"], period),
        entity(noms["especes"], period),
        entity(noms["references"], period),
        exonere,
        entity(noms["date"], period),
        params,
    )


def _conservation_entite(entity, period, parameters, societe, suffixe=""):
    noms = _noms_acquisition(societe, suffixe)
    params = _parametres_conservation(parameters, period)
    return _conservation(
        entity(noms["nature"], period),
        max_(entity(noms["valeur"], period), 0),
        entity(noms["certificat"], period),
        params,
    )


class date_acte_enregistrement(Variable):
    value_type = date
    entity = Household
    definition_period = ETERNITY
    default_value = date(2026, 7, 1)
    label = "Date de l'acte d'acquisition (pour le supplément de 2 % à compter du 1er juillet 2026)"
    reference = BO_50_25


class date_acte_enregistrement_2(Variable):
    value_type = date
    entity = Household
    definition_period = ETERNITY
    default_value = date(2026, 7, 1)
    label = "Date de la deuxième acquisition du ménage (supplément de 2 % à compter du 1er juillet 2026)"
    reference = BO_50_25


class type_acquisition_immobiliere(Variable):
    value_type = Enum
    entity = Household
    definition_period = YEAR
    possible_values = TypeAcquisition
    default_value = TypeAcquisition.non_renseigne
    label = "Nature du bien acquis par le ménage"
    reference = BO_CGI


class type_acquisition_immobiliere_2(Variable):
    value_type = Enum
    entity = Household
    definition_period = YEAR
    possible_values = TypeAcquisition
    default_value = TypeAcquisition.non_renseigne
    label = "Nature du deuxième bien acquis par le ménage dans l'année"
    reference = BO_CGI


class valeur_bien_acquis(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Valeur d'acquisition du bien"
    reference = BO_CGI


class valeur_bien_acquis_2(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Valeur d'acquisition du deuxième bien du ménage dans l'année"
    reference = BO_CGI


class paiement_par_moyen_tracable(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    default_value = True
    label = "Prix acquitté par un moyen de paiement traçable"
    reference = BO_50_25


class paiement_par_moyen_tracable_2(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    default_value = True
    label = "Prix de la deuxième acquisition du ménage acquitté par un moyen traçable"
    reference = BO_50_25


class montant_paye_en_especes(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Partie du prix acquittée en espèces lors d'un règlement mixte "
        "(base du droit supplémentaire de 2 %, CGI art. 133-III dernier alinéa)"
    )
    reference = BO_50_25


class montant_paye_en_especes_2(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Partie du prix de la deuxième acquisition payée en espèces (CGI art. 133-III)"
    )
    reference = BO_50_25


class references_paiement_omises(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    default_value = False
    label = (
        "Acte ne mentionnant pas les modalités et références de règlement "
        "(entraîne le droit supplémentaire de 2 % sur tout le prix, CGI art. 133-III)"
    )
    reference = BO_50_25


class references_paiement_omises_2(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    default_value = False
    label = "Acte de la deuxième acquisition omettant les références de règlement (CGI art. 133-III)"
    reference = BO_50_25


class demande_certificat_propriete(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    default_value = False
    label = "Demande d'un certificat de propriété"
    reference = BO_6484


class demande_certificat_propriete_2(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    default_value = False
    label = "Demande d'un certificat de propriété pour la deuxième acquisition"
    reference = BO_6484


class motif_exoneration_enregistrement(Variable):
    value_type = Enum
    entity = Household
    definition_period = YEAR
    possible_values = MotifExonerationEnregistrement
    default_value = MotifExonerationEnregistrement.aucune
    label = "Motif d'exonération des droits d'enregistrement (CGI art. 129)"
    reference = BO_CGI


class motif_exoneration_enregistrement_2(Variable):
    value_type = Enum
    entity = Household
    definition_period = YEAR
    possible_values = MotifExonerationEnregistrement
    default_value = MotifExonerationEnregistrement.aucune
    label = "Motif d'exonération applicable à la deuxième acquisition (CGI art. 129)"
    reference = BO_CGI


class valeur_terrain_attache(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Part de la valeur d'acquisition correspondant au terrain supportant "
        "les locaux construits (limite de 5 fois la superficie couverte, "
        "CGI art. 133-I-F-1°)"
    )
    reference = BO_CGI


class valeur_terrain_attache_2(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Part terrain du prix de la deuxième acquisition (CGI art. 133-I-F-1°)"
    reference = BO_CGI


class superficie_couverte_batie(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "m2"
    label = "Superficie couverte des locaux construits (CGI art. 133-I-F-1°)"
    reference = BO_CGI


class superficie_couverte_batie_2(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "m2"
    label = "Superficie couverte des locaux de la deuxième acquisition (CGI art. 133-I-F-1°)"
    reference = BO_CGI


class superficie_terrain_attache(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "m2"
    label = "Superficie du terrain attaché aux locaux construits (CGI art. 133-I-F-1°)"
    reference = BO_CGI


class superficie_terrain_attache_2(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "m2"
    label = (
        "Superficie du terrain attaché à la deuxième acquisition (CGI art. 133-I-F-1°)"
    )
    reference = BO_CGI


class valeur_marchandises_stock(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Valeur des marchandises en stock cédées avec le fonds de commerce, "
        "taxées au taux des marchandises en stock (1 % en 2007, 1,5 % depuis "
        "2008) si inventaire détaillé et estimation séparée "
        "(CGI art. 133-I-C-10°)"
    )
    reference = BO_CGI


class valeur_marchandises_stock_2(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Valeur du stock cédé avec le fonds de commerce lors de la deuxième acquisition (CGI art. 133-I-C-10°)"
    reference = BO_CGI


class inventaire_detaille_marchandises_stock(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    default_value = False
    label = (
        "Les marchandises en stock font l'objet d'un inventaire détaillé et "
        "d'une estimation séparée (CGI art. 133-I-C-10°)"
    )
    reference = BO_CGI


class inventaire_detaille_marchandises_stock_2(Variable):
    value_type = bool
    entity = Household
    definition_period = YEAR
    default_value = False
    label = "Inventaire détaillé et estimation séparée du stock de la deuxième acquisition (CGI art. 133-I-C-10°)"
    reference = BO_CGI


class droits_enregistrement(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Droits d'enregistrement dus par le ménage"
    reference = BO_CGI

    def formula(household, period, parameters):
        if period.start.year < DEBUT_ENREGISTREMENT:
            provided = _acquisition_renseignee(
                household, period, False, ""
            ) | _acquisition_renseignee(household, period, False, "_2")
            if provided.any():
                raise ValueError("Registration duties are only modelled from 2007.")
            return household.filled_array(0.0)
        return _droits_acquisition_entite(
            household, period, parameters, False, ""
        ) + _droits_acquisition_entite(household, period, parameters, False, "_2")


class frais_conservation_fonciere(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Droits de conservation foncière dus par le ménage"
    reference = BO_6484

    def formula(household, period, parameters):
        if period.start.year < DEBUT_CONSERVATION_FONCIERE:
            return household.filled_array(0.0)
        return _conservation_entite(
            household, period, parameters, False, ""
        ) + _conservation_entite(household, period, parameters, False, "_2")


class frais_acquisition_immobiliere_totaux(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Total des droits et frais d'acquisition immobilière du ménage"
    reference = BO_CGI

    def formula(household, period, parameters):
        return household("droits_enregistrement", period) + household(
            "frais_conservation_fonciere", period
        )


class date_acte_enregistrement_societe(Variable):
    value_type = date
    entity = Company
    definition_period = ETERNITY
    default_value = date(2026, 7, 1)
    label = "Date de l'acte d'acquisition de la société (supplément de 2 % à compter du 1er juillet 2026)"
    reference = BO_50_25


class date_acte_enregistrement_societe_2(Variable):
    value_type = date
    entity = Company
    definition_period = ETERNITY
    default_value = date(2026, 7, 1)
    label = "Date de la deuxième acquisition de la société (supplément de 2 % à compter du 1er juillet 2026)"
    reference = BO_50_25


class type_acquisition_immobiliere_societe(Variable):
    value_type = Enum
    entity = Company
    definition_period = YEAR
    possible_values = TypeAcquisition
    default_value = TypeAcquisition.non_renseigne
    label = "Nature du bien acquis par la société"
    reference = BO_CGI


class type_acquisition_immobiliere_societe_2(Variable):
    value_type = Enum
    entity = Company
    definition_period = YEAR
    possible_values = TypeAcquisition
    default_value = TypeAcquisition.non_renseigne
    label = "Nature du deuxième bien acquis par la société dans l'année"
    reference = BO_CGI


class valeur_bien_acquis_societe(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Valeur d'acquisition du bien par la société"
    reference = BO_CGI


class valeur_bien_acquis_societe_2(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Valeur d'acquisition du deuxième bien par la société dans l'année"
    reference = BO_CGI


class paiement_par_moyen_tracable_societe(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = True
    label = "Prix acquitté par la société au moyen d'un paiement traçable"
    reference = BO_50_25


class paiement_par_moyen_tracable_societe_2(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = True
    label = (
        "Prix de la deuxième acquisition de la société acquitté par un moyen traçable"
    )
    reference = BO_50_25


class montant_paye_en_especes_societe(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Partie du prix acquittée en espèces par la société lors d'un "
        "règlement mixte (CGI art. 133-III dernier alinéa)"
    )
    reference = BO_50_25


class montant_paye_en_especes_societe_2(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Partie du prix de la deuxième acquisition payée en espèces par la société (CGI art. 133-III)"
    reference = BO_50_25


class references_paiement_omises_societe(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = (
        "Acte de la société ne mentionnant pas les modalités et références de "
        "règlement (CGI art. 133-III)"
    )
    reference = BO_50_25


class references_paiement_omises_societe_2(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = "Acte de la deuxième acquisition de la société omettant les références de règlement (CGI art. 133-III)"
    reference = BO_50_25


class demande_certificat_propriete_societe(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = "Demande d'un certificat de propriété par la société"
    reference = BO_6484


class demande_certificat_propriete_societe_2(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = "Demande d'un certificat de propriété pour la deuxième acquisition de la société"
    reference = BO_6484


class motif_exoneration_enregistrement_societe(Variable):
    value_type = Enum
    entity = Company
    definition_period = YEAR
    possible_values = MotifExonerationEnregistrement
    default_value = MotifExonerationEnregistrement.aucune
    label = (
        "Motif d'exonération des droits d'enregistrement de la société (CGI art. 129)"
    )
    reference = BO_CGI


class motif_exoneration_enregistrement_societe_2(Variable):
    value_type = Enum
    entity = Company
    definition_period = YEAR
    possible_values = MotifExonerationEnregistrement
    default_value = MotifExonerationEnregistrement.aucune
    label = "Motif d'exonération applicable à la deuxième acquisition de la société (CGI art. 129)"
    reference = BO_CGI


class valeur_terrain_attache_societe(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Part terrain du prix d'acquisition de la société (CGI art. 133-I-F-1°)"
    reference = BO_CGI


class valeur_terrain_attache_societe_2(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Part terrain du prix de la deuxième acquisition de la société (CGI art. 133-I-F-1°)"
    reference = BO_CGI


class superficie_couverte_batie_societe(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "m2"
    label = (
        "Superficie couverte des locaux construits par la société (CGI art. 133-I-F-1°)"
    )
    reference = BO_CGI


class superficie_couverte_batie_societe_2(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "m2"
    label = "Superficie couverte des locaux de la deuxième acquisition de la société (CGI art. 133-I-F-1°)"
    reference = BO_CGI


class superficie_terrain_attache_societe(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "m2"
    label = "Superficie du terrain attaché aux locaux construits par la société (CGI art. 133-I-F-1°)"
    reference = BO_CGI


class superficie_terrain_attache_societe_2(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "m2"
    label = "Superficie du terrain attaché à la deuxième acquisition de la société (CGI art. 133-I-F-1°)"
    reference = BO_CGI


class valeur_marchandises_stock_societe(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Valeur du stock cédé avec le fonds de commerce par la société (CGI art. 133-I-C-10°)"
    reference = BO_CGI


class valeur_marchandises_stock_societe_2(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Valeur du stock cédé lors de la deuxième acquisition de la société (CGI art. 133-I-C-10°)"
    reference = BO_CGI


class inventaire_detaille_marchandises_stock_societe(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = "Inventaire détaillé et estimation séparée du stock cédé par la société (CGI art. 133-I-C-10°)"
    reference = BO_CGI


class inventaire_detaille_marchandises_stock_societe_2(Variable):
    value_type = bool
    entity = Company
    definition_period = YEAR
    default_value = False
    label = "Inventaire détaillé et estimation séparée du stock de la deuxième acquisition de la société (CGI art. 133-I-C-10°)"
    reference = BO_CGI


class droits_enregistrement_societe(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Droits d'enregistrement dus par la société"
    reference = BO_CGI

    def formula(company, period, parameters):
        if period.start.year < DEBUT_ENREGISTREMENT:
            provided = _acquisition_renseignee(
                company, period, True, ""
            ) | _acquisition_renseignee(company, period, True, "_2")
            if provided.any():
                raise ValueError("Registration duties are only modelled from 2007.")
            return company.filled_array(0.0)
        return _droits_acquisition_entite(
            company, period, parameters, True, ""
        ) + _droits_acquisition_entite(company, period, parameters, True, "_2")


class frais_conservation_fonciere_societe(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Droits de conservation foncière dus par la société"
    reference = BO_6484

    def formula(company, period, parameters):
        if period.start.year < DEBUT_CONSERVATION_FONCIERE:
            return company.filled_array(0.0)
        return _conservation_entite(
            company, period, parameters, True, ""
        ) + _conservation_entite(company, period, parameters, True, "_2")


class frais_acquisition_immobiliere_totaux_societe(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Total des droits et frais d'acquisition immobilière de la société"
    reference = BO_CGI

    def formula(company, period, parameters):
        return company("droits_enregistrement_societe", period) + company(
            "frais_conservation_fonciere_societe", period
        )


class apport_capital_numeraires(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Apports en numéraire purs et simples : imposables avant 2018, "
        "exonérés à compter du 1er janvier 2018 (art. 129-IV-23°) ; inclus "
        "dans le capital souscrit total du seuil de 500 000 DH"
    )
    reference = BO_CGI


class apport_capital_non_exonere(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Apports non exonérés (valeur brute, passif inclus) lors d'une "
        "constitution ou augmentation de capital"
    )
    reference = BO_CGI


class apport_capital_prime_emission(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Prime d'émission : exclue du seuil de 500 000 DH mais incluse dans "
        "l'assiette du droit sur les apports en capital (circulaire 721)"
    )
    reference = BO_CGI


class passif_apport_immeuble_bati(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Part du passif affectant les apports correspondant à des immeubles "
        "bâtis, taxée au taux des immeubles bâtis (CGI art. 133-I-H)"
    )
    reference = BO_CGI


class passif_apport_terrain_nu(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Part du passif affectant les apports correspondant à des terrains "
        "nus, taxée au taux des terrains nus (CGI art. 133-I-H)"
    )
    reference = BO_CGI


class passif_apport_fonds_commerce(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Part du passif affectant les apports correspondant à un fonds de "
        "commerce, taxée au taux des fonds de commerce (CGI art. 133-I-H)"
    )
    reference = BO_CGI


class passif_apport_biens_meubles(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Part du passif affectant les apports correspondant à des biens "
        "meubles, taxée au taux des biens meubles (CGI art. 133-I-H)"
    )
    reference = BO_CGI


class apport_capital_total(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Capital souscrit total (apports en numéraire et apports non "
        "exonérés, hors prime d'émission)"
    )
    reference = BO_CGI

    def formula(company, period, parameters):
        return max_(company("apport_capital_numeraires", period), 0) + max_(
            company("apport_capital_non_exonere", period), 0
        )


class passif_apport_capital_total(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Passif total affectant les apports en capital (CGI art. 133-I-H)"
    reference = BO_CGI

    def formula(company, period, parameters):
        return (
            max_(company("passif_apport_immeuble_bati", period), 0)
            + max_(company("passif_apport_terrain_nu", period), 0)
            + max_(company("passif_apport_fonds_commerce", period), 0)
            + max_(company("passif_apport_biens_meubles", period), 0)
        )


class assiette_apport_capital(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Assiette du droit sur les apports en capital : apports non exonérés, "
        "apports en numéraire avant 2018 et prime d'émission, diminués du "
        "passif affectant les apports (CGI art. 133-I-D-8°, D-10° puis H)"
    )
    reference = BO_CGI

    def formula(company, period, parameters):
        numeraires = (
            max_(company("apport_capital_numeraires", period), 0)
            if period.start.year < DEBUT_EXONERATIONS_LF_68_17
            else 0.0
        )
        return max_(
            max_(company("apport_capital_non_exonere", period), 0)
            + numeraires
            + max_(company("apport_capital_prime_emission", period), 0)
            - company("passif_apport_capital_total", period),
            0,
        )


class droits_enregistrement_constitution_societe(Variable):
    value_type = float
    entity = Company
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Droits sur les apports non exonérés en capital et le passif affecté"
    reference = BO_CGI

    def formula(company, period, parameters):
        if period.start.year < DEBUT_ENREGISTREMENT:
            provided = (
                (company("apport_capital_non_exonere", period) != 0)
                | (company("apport_capital_numeraires", period) != 0)
                | (company("apport_capital_prime_emission", period) != 0)
                | (company("passif_apport_immeuble_bati", period) != 0)
                | (company("passif_apport_terrain_nu", period) != 0)
                | (company("passif_apport_fonds_commerce", period) != 0)
                | (company("passif_apport_biens_meubles", period) != 0)
                | (
                    company("motif_exoneration_enregistrement_societe", period)
                    != MotifExonerationEnregistrement.aucune
                )
            )
            if provided.any():
                raise ValueError("Registration duties are only modelled from 2007.")
            return company.filled_array(0.0)
        params = parameters(
            period
        ).fiscalite_indirecte.droits_enregistrement.enregistrement
        total = company("apport_capital_total", period)
        assiette = company("assiette_apport_capital", period)
        motif = company("motif_exoneration_enregistrement_societe", period)
        _verifier_exonerations_datees(
            motif,
            period,
            _EXONERATIONS_CAPITAL_2018,
            _EXONERATIONS_CAPITAL_NON_DATEES,
        )
        exonere_capital = _est_dans(motif, _EXONERATIONS_CAPITAL_ENTIER) | _est_dans(
            motif, _EXONERATIONS_ASSIETTE_CAPITAL
        )
        # Art. 135-I-1° reads "le capital social souscrit au titre dudit
        # apport" ; DGI circular 721 clarifies that the 500,000 DH is the
        # amount of the capital increase, not the post-increase share capital,
        # and that the prime d'émission is excluded from the threshold while
        # included in the capital duty base. The total includes cash apports,
        # while only the non-exempt apport (plus prime, less liabilities) is
        # taxable from 2018; before 2018 cash apports are also in the base.
        # Before 2013 there is no fixed duty: the proportional rate applies
        # with the 1,000 DH constitution minimum (art. 133-II).
        if period.start.year < DEBUT_DROIT_FIXE_CONSTITUTION:
            droits_capital = where(
                (assiette <= 0) | exonere_capital,
                0.0,
                max_(
                    assiette * params.constitution_societe,
                    params.minimum_constitution,
                ),
            )
        else:
            droits_capital = where(
                (assiette <= 0) | exonere_capital,
                0.0,
                where(
                    total <= params.seuil_droit_fixe_constitution,
                    params.droit_fixe_constitution,
                    max_(
                        assiette * params.constitution_societe,
                        params.minimum_constitution,
                    ),
                ),
            )
        passif = company("passif_apport_capital_total", period)
        droits_passif_bruts = (
            max_(company("passif_apport_immeuble_bati", period), 0)
            * params.immeuble_bati
            + max_(company("passif_apport_terrain_nu", period), 0) * params.terrain_nu
            + max_(company("passif_apport_fonds_commerce", period), 0)
            * params.fonds_commerce
            + max_(company("passif_apport_biens_meubles", period), 0)
            * params.biens_meubles
        )
        exonere_passif = _est_dans(motif, _EXONERATIONS_PASSIF)
        droits_passif = where(
            (passif <= 0) | exonere_passif,
            0.0,
            max_(droits_passif_bruts, params.minimum_proportionnel),
        )
        return droits_capital + droits_passif
