"""Prestations sociales — Allocations familiales (CNSS).

Modélisation du régime des allocations familiales servies par la Caisse Nationale
de Sécurité Sociale (CNSS) aux assurés sociaux ayant des enfants à charge.

Cadre législatif et réglementaire :
- Dahir portant loi n° 1-72-184 du 27 juillet 1972 relatif au régime de sécurité
  sociale (articles 40 et 41 ; article 40 pour l'affiliation de 108 jours, la
  résidence au Maroc, le plafond de six enfants déclarés et l'interdiction du
  cumul, article 41 pour le taux), BO n° 3121 du 23 août 1972, pp. 1153-1154
  (PDF pp. 5-6).
- Décret n° 2-72-541, article 6 (BO n° 3140 du 3 janvier 1973, p. 59), modifié
  par le décret n° 2-96-319 (BO n° 4418 du 3 octobre 1996, p. 635, PDF p. 69) :
  âges limites et situations ouvrant droit (moins de 12 ans à charge exclusive
  et effective ; 12 à moins de 21 ans scolarisé ou en études ; 12 à moins de
  18 ans en apprentissage ; fille ou sœur de moins de 21 ans dans les conditions
  de l'article 6(e) ; enfant handicapé).
- Loi n° 07-92 relative à la protection sociale des personnes handicapées
  (dahir n° 1-92-30 du 10 septembre 1993), articles 2, 21 et 29, BO n° 4225 du
  20 octobre 1993, p. 560 (PDF p. 8) : enfants handicapés sans limite d'âge si
  le père dispose de ressources insuffisantes et que l'enfant handicapé n'a pas
  de revenu stable ; entrée en vigueur le 20 avril 1994. Le décret n° 2-96-319
  (effet 1er janvier 1996) réécrit l'article 6(d) dans ce sens.
- Décret n° 2-08-358 du 9 juillet 2008, modifié par le décret n° 2-19-750 puis
  par le décret n° 2-23-715 du 29 octobre 2025 (BO n° 7453) :
  * 200 DH par mois pour chacun des 3 premiers enfants (rangs 1 à 3) de
    2008-07 à 2019-06, 300 DH depuis 2019-07-01 (décret 2-19-750) ;
  * 36 DH par mois pour les rangs 4 à 6 de 2008-07 à 2022-12 ;
  * 100 DH par mois pour les rangs 4 à 6 depuis 2023-01-01 (effet rétroactif
    du décret 2-23-715) ;
  * plafond légal de 6 enfants par assuré social.
- Régime antérieur (décret 2-63-426, décret royal 1007-65, décrets 2-78-622
  puis 2-79-691 modifié) : montants historisés depuis 1963 (`montant_enfants_*` :
  16 DH, 24 DH en 1966, 36 DH en 1979 ; calcul à partir de 1979), condition de
  salaire en montant fixe (`salaire_minimum_mensuel` : 80 DH, puis 500 DH au
  21 mars 2002), plafond de 6 enfants appliqué depuis 1979 (les 4 enfants non
  déclarés du régime antérieur ne sont pas modélisés). La suppression par la
  loi n° 17-02 de la phrase sur les enfants non déclarés (art. 40, BO n° 5266
  du 18 novembre 2004, p. 2057 / PDF p. 7 ; confirmation BO arabe n° 5263,
  p. 3878) n'a pas de date d'effet explicite : point à vérifier.

Conditions d'ouverture du droit modélisées :
- localisation : l'assuré et l'enfant doivent résider au Maroc (dahir 1-72-184,
  art. 40 ; décret 2-72-541, art. 6). Le modèle réutilise l'input
  `reside_au_maroc` (Person, bool, MONTH, défaut vrai) : l'appelant doit le
  passer à faux lorsque l'adulte ou l'enfant ne réside pas au Maroc. La
  dérogation de résidence par décret (art. 40 al. 2) n'est pas modélisée ;
- âge et situation de l'enfant (`nombre_enfants`) :
  * moins de 12 ans : à charge exclusive et effective de l'assuré, déclarée
    par `enfant_charge_exclusive_effective_cnss` (défaut vrai pour compatibilité
    avec le comportement antérieur ; l'appelant doit le passer à faux lorsque
    la charge n'est pas exclusive et effective) ;
  * de 12 à moins de 21 ans : enfant scolarisé ou poursuivant des études
    (`enfant_scolarise_cnss` ou `enfant_etudes_superieures_cnss`) ;
  * de 12 à moins de 18 ans : enfant placé en apprentissage
    (`enfant_apprenti_cnss`) ;
  * moins de 21 ans : fille ou sœur de l'assuré ou de son conjoint déclarée par
    `enfant_fille_ou_soeur_cnss` (défaut faux ; l'appelant atteste les faits
    non dérivables de l'article 6(e) : vie sous le même toit, travaux ménagers
    exclusifs et éducation d'au moins deux enfants de moins de 12 ans à charge,
    mère travaillant ou frappée d'une incapacité permanente ≥ 70 %) ;
  * enfant handicapé (`enfant_handicape_cnss`) sans revenu stable
    (`enfant_handicape_sans_revenu_cnss`) :
    - avant le 20 avril 1994 : âge inférieur à 21 ans (décret 2-72-541,
      art. 6(d) initial) ;
    - du 20 avril 1994 au 31 décembre 1995 : branche ancienne des moins de
      21 ans ou branche sans limite d'âge de la loi 07-92, art. 21, lorsque le
      père a des ressources insuffisantes
      (`pere_ressources_insuffisantes_handicape_cnss`, défaut vrai) ;
    - depuis le 1er janvier 1996 : sans limite d'âge, sous réserve des deux
      conditions de ressources (père aux ressources insuffisantes et enfant
      sans revenu stable), le handicap devant être survenu avant la limite
      d'âge applicable (assertion portée par `enfant_handicape_cnss`).
    Les périodes étant mensuelles et évaluées au premier jour du mois, la date
    d'effet du 20 avril 1994 s'applique à partir du premier mois plein
    (1994-05) : convention de modélisation. La date de survenance du handicap
    et la preuve médicale ou scolaire ne sont pas vérifiées par le modèle ;
- rémunération (`remplit_condition_salaire_af`) :
  * avant le 1er juillet 2008 : salaire d'au moins 80 DH dans le mois (décret
    2-63-426, art. 2, repris par le décret 2-78-622, art. 2), porté à 500 DH au
    21 mars 2002 (décret 2-01-2722), sans distinction de secteur ; du 21 mars
    2002 au 30 juin 2008, un travailleur saisonnier
    (`travailleur_saisonnier_af`, défaut faux) satisfait la condition si sa
    moyenne mensuelle sur douze mois
    (`salaire_moyen_saisonnier_12_mois_af`, défaut 0) atteint 500 DH ;
  * depuis le 1er juillet 2008 : salaire mensuel au moins égal à 60 % du SMIG
    non agricole ou du SMAG agricole (décret 2-08-358, art. 2) ; pour un
    travailleur saisonnier, la moyenne mensuelle sur six mois
    (`salaire_moyen_saisonnier_6_mois_af`, défaut 0) doit atteindre ce seuil,
    sans repli sur le salaire du mois ;
  * ces inputs de moyenne sont fournis par l'appelant à partir des salaires
    soumis à cotisation ; une moyenne négative est ramenée à zéro et un
    travailleur saisonnier dont la moyenne est nulle n'ouvre pas droit ;
  * dispenses : titulaire d'une pension CNSS de vieillesse ou d'invalidité
    depuis le 1er avril 1983 (décret 2-72-541 art. 8, rédaction du décret
    2-82-667, BO n° 3670, pp. 196-197), bénéficiaire de l'IPE depuis le
    1er décembre 2014 (dahir 1-72-184 art. 40, rédaction de la loi n° 03-14,
    BO n° 6292, p. 4085) ; rente AT/MP ≥ 70 % et ayants cause d'un assuré
    décédé non modélisés ;
- affiliation : 108 jours de cotisations, continus ou discontinus, pendant six
  mois civils d'immatriculation (dahir 1-72-184, art. 40) ; exposé par l'input
  `remplit_condition_108_jours_af` (défaut vrai), sans lien avec
  `jours_cotisation_6_mois` qui concerne les prestations à court terme ;
- au moins un adulte du ménage (rôle `adults`) doit résider au Maroc et remplir
  les conditions de salaire et d'affiliation pour que les allocations soient
  servies.

Limites documentées (non modélisées) : réserve des allocataires de 1961
(décret 2-63-426, art. 2 ; chaîne du décret 2-79-691 / BO n° 3521 non vérifiée,
point à vérifier) ; calcul avant 1979 et règles d'âge antérieures au décret
2-72-541 (l'entrée en vigueur de ce décret n'est pas explicite ; publication le
3 janvier 1973) ; plafond antérieur de six enfants déclarés plus quatre enfants
non déclarés et date d'effet de sa suppression par la loi 17-02 (point à
vérifier) ; dérogation de résidence par décret ; priorité du mari, garde en cas
de séparation ou divorce ; preuve de la scolarité, de l'apprentissage ou du
handicap et date de survenance. Les inputs `enfant_*_cnss` permettent de
déclarer la situation de chaque enfant ; un enfant de moins de 12 ans est
éligible par défaut **si son âge est connu** et si la charge exclusive et
effective n'est pas niée (une date de naissance absente donne un âge bien
au-delà des limites et n'ouvre pas le droit au titre de l'âge ; seule la
branche handicap peut alors s'appliquer).

L'âge est apprécié au premier jour du mois : l'enfant né le 1er atteint la
limite ce mois-là, celui né après le 1er le mois suivant. Un enfant dépendant
doit être placé dans le rôle `children`, y compris lorsqu'il est majeur ou
handicapé : le rôle décrit la dépendance, pas l'âge.

Le rang est la position parmi les enfants éligibles, et non l'ordre de
naissance : des enfants devenus inéligibles ne consomment pas de rang.

Entités :
- `reside_au_maroc` : Résidence au Maroc de l'assuré et de l'enfant (Person, bool, MONTH, défaut vrai ; partagé avec l'IJMat)
- `enfant_charge_exclusive_effective_cnss` : Charge exclusive et effective de l'enfant de moins de 12 ans, déclarée par l'appelant (Person, bool, MONTH, défaut vrai)
- `enfant_fille_ou_soeur_cnss` : Fille ou sœur de moins de 21 ans au sens de l'article 6(e), déclarée par l'appelant (Person, bool, MONTH, défaut faux)
- `pere_ressources_insuffisantes_handicape_cnss` : Ressources insuffisantes du père d'un enfant handicapé, déclarées par l'appelant (Person, bool, MONTH, défaut vrai)
- `travailleur_saisonnier_af` : Activité saisonnière du travailleur (Person, bool, MONTH, défaut faux)
- `salaire_moyen_saisonnier_12_mois_af` : Salaire mensuel moyen sur douze mois du travailleur saisonnier (Person, float, MONTH, currency-MAD, défaut 0)
- `salaire_moyen_saisonnier_6_mois_af` : Salaire mensuel moyen sur six mois du travailleur saisonnier (Person, float, MONTH, currency-MAD, défaut 0)
- `remplit_condition_salaire_af` : Condition de salaire des allocations familiales CNSS (salaire minimum fixe, 60 % du SMIG/SMAG en secteur agricole, moyenne saisonnière, ou dispense pour pensionné CNSS depuis le 1er avril 1983 ou bénéficiaire de l'IPE depuis le 1er décembre 2014) (Person, bool, MONTH)
- `remplit_condition_108_jours_af` : Affiliation de 108 jours déclarée par l'appelant (Person, bool, MONTH, défaut vrai)
- `nombre_enfants` : Nombre d'enfants à charge ouvrant droit (Household, entier, MONTH)
- `allocations_familiales` : Montant mensuel servi au ménage (Household, float, MONTH)
"""

from numpy import clip, datetime64, float32, maximum, where
from openfisca_core.periods import MONTH
from openfisca_core.variables import Variable

from openfisca_morocco.entities import Household, Person

# Bornes d'âge du Décret 2-72-541, art. 6 (modifié par le décret 2-96-319).
AGE_LIMITE_SANS_SCOLARITE = 12
AGE_LIMITE_SCOLARITE = 21
AGE_LIMITE_APPRENTISSAGE = 18
# Rangs couverts par chaque barème : 1 à 3, puis 4 à 6 (Décret 2-08-358).
DERNIER_RANG_PREMIER_BAREME = 3

BO_DAHIR_1972_ART_40 = "https://www.sgg.gov.ma/BO/bo_fr/1972/bo_3121_fr.pdf#page=5"
BO_DECRET_2_72_541_ART_6 = "https://www.sgg.gov.ma/BO/bo_fr/1973/bo_3140_fr.pdf#page=59"
BO_LOI_07_92_ART_21 = "https://www.sgg.gov.ma/BO/bo_fr/1993/bo_4225_fr.pdf#page=8"
BO_DECRET_2_96_319 = "https://www.sgg.gov.ma/BO/bo_fr/1996/bo_4418_fr.pdf#page=69"


class enfant_scolarise_cnss(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = "Enfant scolarisé ou poursuivant des études de 12 à moins de 21 ans au sens des allocations familiales CNSS"
    reference = (BO_DECRET_2_72_541_ART_6, BO_DECRET_2_96_319)


class enfant_apprenti_cnss(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = "Enfant en apprentissage de 12 à moins de 18 ans au sens des allocations familiales CNSS"
    reference = (BO_DECRET_2_72_541_ART_6, BO_DECRET_2_96_319)


class enfant_etudes_superieures_cnss(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = "Enfant de 12 à moins de 21 ans poursuivant des études supérieures (variante de enfant_scolarise_cnss)"
    reference = (BO_DECRET_2_72_541_ART_6, BO_DECRET_2_96_319)


class enfant_handicape_cnss(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Enfant en situation de handicap survenu avant la limite d'âge applicable, "
        "au sens des allocations familiales CNSS (assertion de l'appelant)"
    )
    reference = (
        BO_DECRET_2_72_541_ART_6,
        BO_DECRET_2_96_319,
        BO_LOI_07_92_ART_21,
    )


class enfant_handicape_sans_revenu_cnss(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Enfant handicapé sans revenu stable (loi n° 07-92, art. 21) ; "
        "le handicap est déclaré par enfant_handicape_cnss"
    )
    reference = (BO_DECRET_2_96_319, BO_LOI_07_92_ART_21)


class pere_ressources_insuffisantes_handicape_cnss(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = True
    label = (
        "Père de l'enfant handicapé dépourvu de ressources suffisantes (loi "
        "n° 07-92, art. 21 ; vrai par défaut pour compatibilité, à passer à "
        "faux lorsque le père dispose de ressources suffisantes)"
    )
    reference = (BO_LOI_07_92_ART_21, BO_DECRET_2_96_319)


class enfant_charge_exclusive_effective_cnss(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = True
    label = (
        "Enfant de moins de 12 ans à charge exclusive et effective de "
        "l'assuré (décret 2-72-541, art. 6(a) ; vrai par défaut pour "
        "compatibilité, à passer à faux si la charge n'est pas exclusive et "
        "effective)"
    )
    reference = (BO_DECRET_2_72_541_ART_6, BO_DECRET_2_96_319)


class enfant_fille_ou_soeur_cnss(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Fille ou sœur de l'assuré ou de son conjoint, âgée de moins de 21 "
        "ans, vivant sous son toit et se consacrant exclusivement aux travaux "
        "ménagers et à l'éducation d'au moins deux enfants de moins de 12 ans "
        "à charge, dont la mère travaille ou est incapable permanente à 70 % "
        "ou plus (décret 2-72-541, art. 6(e), assertion de l'appelant)"
    )
    reference = (BO_DECRET_2_72_541_ART_6, BO_DECRET_2_96_319)


class travailleur_saisonnier_af(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Travailleur exerçant une activité saisonnière au sens de la "
        "condition de salaire des allocations familiales CNSS"
    )
    reference = (
        # Décret 2-01-2722, art. 1 (BO 4988 p. 159, PDF p. 11)
        "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf#page=11",
        # Décret 2-08-358, art. 2 (BO 5649 arabe p. 2235, PDF p. 7)
        "https://www.sgg.gov.ma/BO/bo_ar/2008/BO_5649_ar.pdf#page=7",
    )


class salaire_moyen_saisonnier_12_mois_af(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    default_value = 0.0
    unit = "currency-MAD"
    label = (
        "Salaire mensuel moyen d'un travailleur saisonnier égal au douzième "
        "des salaires soumis à cotisation perçus l'année précédente (décret "
        "2-01-2722, BO 4988 p. 159 ; utilisé du 21 mars 2002 au 30 juin 2008)"
    )
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf#page=11"


class salaire_moyen_saisonnier_6_mois_af(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    default_value = 0.0
    unit = "currency-MAD"
    label = (
        "Salaire mensuel moyen d'un travailleur saisonnier égal au sixième "
        "des salaires soumis à cotisation payés pendant les six mois "
        "précédents (décret 2-08-358, art. 2, BO 5649 p. 2235 ; depuis le "
        "1er juillet 2008)"
    )
    reference = "https://www.sgg.gov.ma/BO/bo_ar/2008/BO_5649_ar.pdf#page=7"


def _titulaire_pension_cnss(person, period):
    """Titulaire d'une pension de vieillesse ou d'invalidité CNSS (> 0)."""
    return (person("pension_vieillesse_cnss", period) > 0) | (
        person("pension_invalidite_cnss", period) > 0
    )


def _condition_salaire_forfait(person, period, parameters):
    cnss = parameters(period).prestations.contributives.allocations_familiales.cnss
    return person("salaire_brut", period) >= cnss.salaire_minimum_mensuel


def _condition_salaire_forfait_saisonnier(person, period, parameters):
    """Condition de salaire fixe, avec moyenne annuelle pour les saisonniers."""
    cnss = parameters(period).prestations.contributives.allocations_familiales.cnss
    moyenne = maximum(0.0, person("salaire_moyen_saisonnier_12_mois_af", period))
    return where(
        person("travailleur_saisonnier_af", period),
        moyenne >= cnss.salaire_minimum_mensuel,
        _condition_salaire_forfait(person, period, parameters),
    )


def _condition_salaire_smig(person, period, parameters):
    cnss = parameters(period).prestations.contributives.allocations_familiales.cnss
    smig_mensuel = parameters(period).marche_travail.smig.smig_mensuel
    smag_mensuel = parameters(period).marche_travail.smag.smag_mensuel
    salaire_minimum = where(
        person("secteur_agricole", period), smag_mensuel, smig_mensuel
    )
    # Les variables monétaires sont stockées en float32 : aligner le seuil
    # pour que la borne exacte de 60 % ne soit pas rejetée par arrondi.
    seuil = (cnss.part_smig_minimale * salaire_minimum).astype(float32)
    return person("salaire_brut", period) >= seuil


def _condition_salaire_smig_saisonnier(person, period, parameters):
    """60 % du SMIG/SMAG, avec moyenne sur six mois pour les saisonniers."""
    cnss = parameters(period).prestations.contributives.allocations_familiales.cnss
    smig_mensuel = parameters(period).marche_travail.smig.smig_mensuel
    smag_mensuel = parameters(period).marche_travail.smag.smag_mensuel
    salaire_minimum = where(
        person("secteur_agricole", period), smag_mensuel, smig_mensuel
    )
    seuil = (cnss.part_smig_minimale * salaire_minimum).astype(float32)
    moyenne = maximum(0.0, person("salaire_moyen_saisonnier_6_mois_af", period))
    return where(
        person("travailleur_saisonnier_af", period),
        moyenne >= seuil,
        person("salaire_brut", period) >= seuil,
    )


class remplit_condition_salaire_af(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    label = (
        "Assuré remplissant la condition de salaire des allocations "
        "familiales CNSS : montant fixe de 80 DH puis 500 DH avant le "
        "1er juillet 2008 (ou moyenne annuelle de 500 DH pour un travailleur "
        "saisonnier depuis le 21 mars 2002), 60 % du SMIG ou du SMAG en "
        "secteur agricole depuis le 1er juillet 2008 (ou moyenne sur six mois "
        "pour un travailleur saisonnier), ou dispense pour titulaire d'une "
        "pension CNSS de vieillesse ou d'invalidité depuis le 1er avril 1983 "
        "ou bénéficiaire de l'IPE depuis le 1er décembre 2014"
    )
    reference = (
        # Décret 2-78-622, art. 2 (BO 3469 p. 258, PDF p. 10) : 80 DH
        "https://www.sgg.gov.ma/BO/bo_fr/1979/bo_3469_fr.pdf#page=10",
        # Décret 2-72-541, art. 8 rédaction du décret 2-82-667, art. 1 p. 196
        # (effet 1er avril 1983, art. 2 p. 197, PDF p. 9)
        "https://www.sgg.gov.ma/BO/bo_fr/1983/BO_3670_fr.pdf#page=8",
        # Décret 2-01-2722, art. 1 (BO 4988 p. 159, PDF p. 11) : 500 DH et
        # moyenne annuelle des saisonniers
        "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf#page=11",
        # Décret 2-08-358, art. 2 (BO 5649 p. 2235, PDF p. 7) : 60 % SMIG/SMAG
        # et moyenne sur six mois des saisonniers
        "https://www.sgg.gov.ma/BO/bo_ar/2008/BO_5649_ar.pdf#page=7",
        # Loi n° 03-14, art. 40 (BO n° 6292 du 18 septembre 2014, pp. 4085-4086, PDF p. 11)
        "https://www.sgg.gov.ma/BO/bo_fr/2014/BO_6292_fr.pdf#page=11",
    )

    def formula_1979_01_01(person, period, parameters):
        """Avant le 1er avril 1983 : montant fixe, sans distinction de secteur.

        80 DH dans le mois (décret 2-63-426, art. 2, repris par le décret
        2-78-622, art. 2), 500 DH au 21 mars 2002 (décret 2-01-2722). La
        réserve des allocataires de 1961 et le salaire moyen des saisonniers
        ne sont pas modélisés avant le 21 mars 2002. Aucune dispense pour les
        pensionnés avant le 1er avril 1983 (rédaction du décret 2-82-667),
        faute de source sur l'état antérieur.
        """
        return _condition_salaire_forfait(person, period, parameters)

    def formula_1983_04_01(person, period, parameters):
        """Depuis le 1er avril 1983 : le titulaire d'une pension CNSS est dispensé.

        Décret 2-72-541, art. 8, rédaction du décret 2-82-667 (BO n° 3670
        du 2 mars 1983, art. 1 p. 196 ; effet au 1er avril 1983, art. 2
        p. 197) : allocation due pour les enfants de l'assuré titulaire d'une
        pension d'invalidité ou de vieillesse. Rente AT/MP ≥ 70 % et ayants
        cause de l'assuré décédé non modélisés. Avant le 1er juillet 2008 :
        montant fixe (80 DH, puis 500 DH au 21 mars 2002, décret 2-01-2722) ;
        ensuite 60 % du SMIG/SMAG (décret 2-08-358, art. 2).
        """
        return _titulaire_pension_cnss(person, period) | _condition_salaire_forfait(
            person, period, parameters
        )

    def formula_2002_03_21(person, period, parameters):
        """Depuis le 21 mars 2002 : seuil de 500 DH et moyenne annuelle saisonnière.

        Décret 2-01-2722, art. 1, réécrivant l'art. 5 du décret 2-79-691 (BO
        n° 4988 p. 159, PDF p. 11) : salaire mensuel d'au moins 500 DH, ou pour
        un travailleur saisonnier, douzième des salaires soumis à cotisation
        perçus l'année précédente au moins égal à 500 DH. Les périodes étant
        mensuelles, cette version s'applique à partir du premier mois plein
        (2002-04). La rédaction antérieure de l'art. 5 du décret 2-79-691 n'a
        pas été vérifiée (point à vérifier).
        """
        return _titulaire_pension_cnss(
            person, period
        ) | _condition_salaire_forfait_saisonnier(person, period, parameters)

    def formula_2008_07_01(person, period, parameters):
        """Depuis le 1er juillet 2008 : 60 % du SMIG/SMAG et moyenne sur six mois.

        Décret 2-08-358, art. 2 et 3 (BO n° 5649 du 21 juillet 2008, p. 2235,
        PDF p. 7) : salaire mensuel d'au moins 60 % du SMIG (industrie et
        commerce) ou du SMAG (agriculture) ; pour un travailleur saisonnier,
        sixième des salaires soumis à cotisation payés pendant les six mois
        précédents. Le décret abroge le décret 2-79-691.
        """
        return _titulaire_pension_cnss(
            person, period
        ) | _condition_salaire_smig_saisonnier(person, period, parameters)

    def formula_2014_12_01(person, period, parameters):
        """Depuis le 1er décembre 2014 : le bénéficiaire de l'IPE est dispensé aussi.

        Dahir 1-72-184, art. 40, rédaction de la loi n° 03-14 (BO n° 6292 du
        18 septembre 2014, p. 4085 ; entrée en vigueur le 1er décembre 2014,
        art. 4) : l'allocation est versée pendant la perception de l'IPE, quel
        qu'en soit le montant mensuel, y compris pour un travailleur saisonnier
        dont la moyenne est inférieure au seuil.
        """
        return (
            person("eligible_ipe", period)
            | _titulaire_pension_cnss(person, period)
            | _condition_salaire_smig_saisonnier(person, period, parameters)
        )


class remplit_condition_108_jours_af(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = True
    label = (
        "Assuré justifiant de 108 jours de cotisations, continus ou "
        "discontinus, pendant six mois civils d'immatriculation à la CNSS "
        "(condition d'affiliation, vrai par défaut)"
    )
    reference = BO_DAHIR_1972_ART_40


def _base_eligibility(household, period):
    """Conditions communes d'âge, de statut et de résidence des enfants."""
    age = household.members("age", period)
    birth = household.members("birth", period)
    reside = household.members("reside_au_maroc", period)
    charge = household.members("enfant_charge_exclusive_effective_cnss", period)
    fille_soeur = household.members("enfant_fille_ou_soeur_cnss", period)
    scolarise = household.members("enfant_scolarise_cnss", period)
    apprenti = household.members("enfant_apprenti_cnss", period)
    superieur = household.members("enfant_etudes_superieures_cnss", period)
    handicape = household.members("enfant_handicape_cnss", period)
    sans_revenu = household.members("enfant_handicape_sans_revenu_cnss", period)
    pere_insuffisant = household.members(
        "pere_ressources_insuffisantes_handicape_cnss", period
    )
    # A child born during the month is entitled for that month, even though
    # `age` (computed at the period start) is still negative.
    alive = birth <= datetime64(str(period.stop))
    base = (
        ((age < AGE_LIMITE_SANS_SCOLARITE) & charge)
        | (
            (age >= AGE_LIMITE_SANS_SCOLARITE)
            & (age < AGE_LIMITE_SCOLARITE)
            & (scolarise | superieur)
        )
        | (
            (age >= AGE_LIMITE_SANS_SCOLARITE)
            & (age < AGE_LIMITE_APPRENTISSAGE)
            & apprenti
        )
        | ((age < AGE_LIMITE_SCOLARITE) & fille_soeur)
    )
    return alive, reside, base, handicape, sans_revenu, pere_insuffisant, age


def _count_eligible_children(household, eligible):
    is_child = household.members_role == Household.CHILD
    return household.sum(eligible & is_child)


class nombre_enfants(Variable):
    value_type = int
    entity = Household
    definition_period = MONTH
    label = (
        "Nombre d'enfants à charge remplissant les conditions d'âge et de "
        "résidence (rôle children, non plafonné ; le plafond de 6 s'applique "
        "au montant)"
    )
    reference = (
        BO_DAHIR_1972_ART_40,
        BO_DECRET_2_72_541_ART_6,
        BO_LOI_07_92_ART_21,
        BO_DECRET_2_96_319,
    )

    def formula(household, period, parameters):
        """Compte les enfants du rôle CHILD éligibles avant le 20 avril 1994.

        Avant l'entrée en vigueur de la loi n° 07-92 (art. 29 : 20 avril
        1994), l'enfant handicapé sans revenu doit avoir moins de 21 ans
        (décret 2-72-541, art. 6(d) initial). La condition de ressources du
        père n'est pas prise en compte. Un enfant de moins de 12 ans doit être
        à charge exclusive et effective ; l'enfant doit résider au Maroc.
        """
        (
            alive,
            reside,
            base,
            handicape,
            sans_revenu,
            _pere_insuffisant,
            age,
        ) = _base_eligibility(household, period)
        eligible = (
            alive
            & reside
            & (base | (handicape & sans_revenu & (age < AGE_LIMITE_SCOLARITE)))
        )
        return _count_eligible_children(household, eligible)

    def formula_1994_04_20(household, period, parameters):
        """Du 20 avril 1994 au 31 décembre 1995 : branche loi 07-92, art. 21.

        Loi n° 07-92, art. 21 (BO n° 4225 p. 560, PDF p. 8) : sans limite
        d'âge lorsque le père a des ressources insuffisantes et que l'enfant
        handicapé n'a pas de revenu stable ; l'ancienne branche des moins de
        21 ans est conservée. Période mensuelle évaluée au premier jour du
        mois : cette version s'applique à partir de 1994-05 (convention de
        modélisation pour une entrée en vigueur en cours de mois).
        """
        (
            alive,
            reside,
            base,
            handicape,
            sans_revenu,
            pere_insuffisant,
            age,
        ) = _base_eligibility(household, period)
        eligible = (
            alive
            & reside
            & (
                base
                | (
                    handicape
                    & sans_revenu
                    & ((age < AGE_LIMITE_SCOLARITE) | pere_insuffisant)
                )
            )
        )
        return _count_eligible_children(household, eligible)

    def formula_1996_01_01(household, period, parameters):
        """Depuis le 1er janvier 1996 : enfant handicapé sans limite d'âge.

        Décret n° 2-96-319, art. 1 et 2 (BO n° 4418 p. 635, PDF p. 69 ; effet
        1er janvier 1996) : l'article 6(d) réécrit ouvre droit sans limite
        d'âge à l'enfant handicapé au sens des articles 2 et 21 de la loi
        n° 07-92, c'est-à-dire sans revenu stable et avec un père aux
        ressources insuffisantes. La survenance du handicap avant la limite
        d'âge applicable reste déclarée par `enfant_handicape_cnss`.
        """
        (
            alive,
            reside,
            base,
            handicape,
            sans_revenu,
            pere_insuffisant,
            _age,
        ) = _base_eligibility(household, period)
        eligible = (
            alive & reside & (base | (handicape & sans_revenu & pere_insuffisant))
        )
        return _count_eligible_children(household, eligible)


class allocations_familiales(Variable):
    value_type = float
    entity = Household
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Montant mensuel des allocations familiales CNSS servies au ménage"
    reference = (
        BO_DAHIR_1972_ART_40,
        "https://www.sgg.gov.ma/BO/bo_ar/2008/BO_5649_ar.pdf#page=7",
    )

    def formula(household, period, parameters):
        """Calcule les allocations familiales mensuelles de la CNSS selon le barème réglementaire.

        Barème fixé par le Décret n° 2-08-358, modifié par les décrets
        n° 2-19-750 et n° 2-23-715 :
        - Rangs 1 à 3 : 200 MAD / mois par enfant de 2008-07 à 2019-06,
          300 MAD / mois depuis 2019-07
        - Rangs 4 à 6 : 36 MAD / mois de 2008-07 à 2022-12, 100 MAD / mois
          depuis 2023-01-01 (effet rétroactif du décret 2-23-715)
        - Au-delà du 6ème enfant : 0 MAD (plafond légal de 6 enfants)

        Le droit est ouvert si au moins un adulte du ménage réside au Maroc
        (dahir 1-72-184, art. 40) et remplit les conditions de salaire et
        d'affiliation de 108 jours.
        """
        params = parameters(
            period
        ).prestations.contributives.allocations_familiales.cnss
        nb_enfants = household("nombre_enfants", period)

        condition_remplie = (
            household.members.has_role(Household.ADULT)
            & household.members("reside_au_maroc", period)
            & household.members("remplit_condition_salaire_af", period)
            & household.members("remplit_condition_108_jours_af", period)
        )
        droit_ouvert = household.any(condition_remplie)

        plafond = params.plafond_enfants
        montant_t1 = params.montant_enfants_1_a_3
        montant_t2 = params.montant_enfants_4_a_6

        enfants_eligibles = clip(nb_enfants, 0, plafond)
        enfants_t1 = clip(enfants_eligibles, 0, DERNIER_RANG_PREMIER_BAREME)
        enfants_t2 = clip(
            enfants_eligibles - DERNIER_RANG_PREMIER_BAREME,
            0,
            DERNIER_RANG_PREMIER_BAREME,
        )

        montant = (enfants_t1 * montant_t1) + (enfants_t2 * montant_t2)
        return where(droit_ouvert, montant, 0.0)
