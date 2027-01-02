# Taxes locales sur les immeubles et les activités

Le package modélise quatre taxes de la loi n° 47-06 relative à la fiscalité des
collectivités territoriales (dahir n° 1-07-195, *Bulletin Officiel* n° 5584 du
6 décembre 2007) :

- la **taxe d'habitation** (articles 19 à 32) ;
- la **taxe de services communaux** (articles 33 à 38) ;
- la **taxe professionnelle** (articles 5 à 18) ;
- la **taxe sur les terrains urbains non bâtis** (articles 39 à 49).

La loi n° 47-06 abroge à compter du 1er janvier 2008 les textes antérieurs
(articles 176-I, 177 et 178-I) tout en les maintenant applicables aux périodes
antérieures. Le package modélise donc aussi les régimes pré-2008 : la **taxe
urbaine** (loi n° 37-89, 1990–2007), la **taxe d'édilité** (loi n° 30-89,
articles 26 à 29, 1990–2007), l'**impôt des patentes** (dahir n° 1-61-442,
1976–2007 ; droit minimum encodé dès 1964) et la **taxe sur les terrains
urbains non bâtis** de la loi n° 30-89 (articles 86 à 93, 1992–2007), ainsi
que les deux taxes locales indirectes : la **taxe sur les débits de boissons**
(loi n° 47-06, articles 64 à 69 ; loi n° 30-89, articles 49 à 54, avant 2008)
et la **taxe de séjour** (loi n° 47-06, articles 70 à 76 ; loi n° 30-89,
articles 119 à 125, avant 2008).

Les taux, barèmes, planchers, fourchettes et franchises sont fixés par la loi :
ils sont encodés dans `openfisca_morocco/parameters/fiscalite_locale/`, avec leur
date d'application et leur source au Bulletin Officiel. La valeur locative et
le tarif communal de la TUB, eux, sont fixés localement : ce sont des
**entrées** du modèle, jamais des paramètres nationaux.

## Ce qui est national, ce qui est local

| Élément | Qui le fixe | Dans le package |
|---|---|---|
| Taux, barèmes, planchers, franchises | La loi (47-06, modifiée par 07-20 et 14-25) | `parameters/fiscalite_locale/*.yaml`, valeurs datées |
| Valeur locative du logement | Commission de recensement de la commune (art. 23 et 32), d'après les loyers moyens du quartier, révisée de 2 % tous les 5 ans | Entrée `valeur_locative_logement` |
| Valeur locative professionnelle | Mêmes règles pour les immeubles, le matériel et l'outillage (art. 8) | Entrée `valeur_locative_professionnelle` |
| Périmètre urbain, zone périphérique | Délimitation du ressort de la commune | Booléens `commune_avec_perimetre_urbain`, `bien_situe_zone_peripherique` |
| Classe professionnelle | Nomenclature annexée à l'article 5 | Énumération `classe_taxe_professionnelle` (2008+) ou `classe_patente` (avant 2008) |
| Catégorie de commune (patente) | Taille de la commune, article 9 du dahir n° 1-61-442 | Énumération `categorie_commune_patente` (avant 2008) |
| Tarif de la TUB | Délibération du conseil communal, dans la fourchette de l'article 45 (maximum seulement avant 2008) | Entrée `taux_communal_tub` ; bornes dans les paramètres |
| Taux des débits de boissons | Délibération du conseil communal (2 à 10 % depuis 2008 ; 10 % maximum sans minimum avant 2008) | Entrée `taux_communal_debits_boissons` ; bornes dans les paramètres |
| Tarif de la taxe de séjour | Délibération/arrêté local, dans les fourchettes par catégorie (maximums seulement avant 2008) | Entrée `taux_communal_sejour` ; bornes dans les paramètres |
| Prix de la nuitée (taxe de séjour) | Prix par personne, plafond de 10 % pour luxe et 5 étoiles avant 2008 | Entrée `prix_nuitee_par_personne` (0 = non renseigné) |

Aucune commune n'est nommée et aucune valeur locative d'exemple n'est
embarquée : un résultat ne vaut que pour la valeur locative que vous fournissez.

## Taxe d'habitation (articles 19 à 32)

```
valeur_locative × (1 − 75 % si habitation principale)     (art. 24)
    → barème marginal                                    (art. 27)
    × 50 % si immeuble de l'ex-province de Tanger         (art. 22-I-B)
    → 0 si construction neuve principale de 5 ans ou moins (art. 22-II)
    → 0 si taxe < franchise                              (art. 28)
```

Le barème de l'article 27 est marginal. La DGI le publie avec les montants à
déduire, qui rétablissent la continuité entre les tranches :

| Valeur locative imposable | Taux marginal | Montant à déduire |
|---|---:|---:|
| 0 à 5 000 DH | 0 % | — |
| 5 001 à 20 000 DH | 10 % | 500 DH |
| 20 001 à 40 000 DH | 20 % | 2 500 DH |
| au-delà de 40 000 DH | 30 % | 6 500 DH |

La **franchise** de l'article 28 est de 100 DH jusqu'au 31 décembre 2020 et de
200 DH depuis le 1er janvier 2021 (loi n° 07-20, BO n° 7014, p. 1191). La taxe
inférieure à ce seuil n'est ni établie ni émise.

L'abattement de 75 % n'est cumulable avec aucune autre réduction de la taxe
(art. 24) : la réduction de moitié de Tanger ne vaut que pour les immeubles qui
n'en bénéficient pas.

Exemples de la DGI, valeur locative de 36 000 DH :

- habitation principale : base 9 000 DH, soit 10 % × 4 000 = **400 DH** ;
- résidence secondaire : 10 % × 15 000 + 20 % × 16 000 = **4 700 DH**.

## Taxe de services communaux (articles 33 à 38)

```
valeur locative (celle de la TH ou de la TP)   (art. 35-a)
    × (1 − 75 % si habitation principale)        (art. 24, par renvoi DGI)
    × 10,50 % ou 6,50 %                          (art. 36)
```

La base comprend les immeubles qui bénéficient d'une exonération permanente ou
temporaire de taxe d'habitation ou de taxe professionnelle : ainsi une
construction neuve exonérée de TH pendant cinq ans reste soumise à la taxe de
services communaux. Le taux est de 10,50 % dans le périmètre des communes
urbaines, les centres délimités et les stations, et de 6,50 % dans les zones
périphériques des communes urbaines. Les exonérations de l'article 34
(exonération totale permanente de TH et TP, partis politiques, syndicats,
établissements publics pour les logements à usage d'habitation, etc.) ne sont
pas modélisées.

## Taxe professionnelle (articles 5 à 18)

```
valeur_locative_professionnelle × taux de la classe   (art. 9-I)
    → au moins le droit minimum si paiement anticipé   (art. 9-II, 10-I-2°-b)
    → 0 si taxe < franchise                            (art. 10-II)
```

| Classe | Taux |
|---|---:|
| Classe 3 (C3) | 10 % |
| Classe 2 (C2) | 20 % |
| Classe 1 (C1) | 30 % |

Le **droit minimum** ne vise que les redevables de l'article 10-I-2°-b
(paiement par anticipation : ambulants, représentants non imposés à l'IR sur
leurs salaires, personnes exerçant hors de locaux imposables, etc.). Pour un
redevable établi dans des locaux, la taxe est le taux appliqué à la valeur
locative, sans plancher.

| Classe | Commune avec périmètre urbain | Commune sans périmètre urbain |
|---|---:|---:|
| Classe 3 (C3) | 300 DH | 200 DH |
| Classe 2 (C2) | 600 DH | 300 DH |
| Classe 1 (C1) | 1 200 DH | 400 DH |

Dans le texte de 2007 (BO n° 5584, p. 1264), les colonnes étaient « communes
urbaines » / « communes rurales » et les montants étaient de 300, 600 et
1 200 DH (urbaines) et de 100, 200 et 400 DH (rurales) pour C3, C2 et C1. Le
tableau réécrit par la loi n° 07-20 (BO n° 7014, p. 1190) n'imprime que deux
montants, hors périmètre urbain : 200 DH (C3) et 300 DH (aligné sur C2) ; les
autres cases sont en pointillés et le modèle y garde les montants de 2007, faute
de texte coordonné. La franchise de l'article 10-II est passée de 100 à 200 DH
le 1er janvier 2021 (BO n° 7014, p. 1190).

## Taxe sur les terrains urbains non bâtis (articles 39 à 49)

```
superficie du terrain non bâti, arrondie au m² entier   (art. 43)
    × tarif communal                                    (art. 45)
    → 0 si la taxe est inférieure à la franchise         (art. 45)
```

Le tarif n'est pas national : l'article 45 renvoie aux « formes et conditions
prévues à l'article 168 », c'est-à-dire à une délibération du conseil communal.
La loi ne fixe qu'une fourchette par zone :

| Zone | Fourchette | Période |
|---|---:|---|
| Zone immeuble | 4 à 20 DH/m² | 2008 au 11 juin 2025 |
| Zone villa, logement individuel et autres zones | 2 à 12 DH/m² | 2008 au 11 juin 2025 |
| Zone équipée (services et réseaux essentiels) | 15 à 30 DH/m² | depuis le 12 juin 2025 |
| Zone à équipement intermédiaire (voirie, électricité, eau) | 5 à 15 DH/m² | depuis le 12 juin 2025 |
| Zone à équipement faible | 0,5 à 2 DH/m² | depuis le 12 juin 2025 |

La loi n° 14-25 entre en vigueur à sa publication au Bulletin officiel
(article 4) : le texte arabe a paru au BO n° 7412 du 12 juin 2025 (édition
générale), la traduction française au BO n° 7418 du 3 juillet 2025. Pour une
année entière, le modèle applique le tarif de l'année d'après les faits au
1er janvier (art. 44) : les nouvelles zones valent à partir de 2026.

Depuis 2025, les zones sont délimitées par décision du président du conseil
communal, visée par le gouverneur. La **franchise** est de 100 DH jusqu'au
31 décembre 2020 puis de 200 DH (loi n° 07-20). La taxe est due pour l'année
entière d'après les faits existants au 1er janvier (art. 44).

Vous fournissez `superficie_terrain_urbain_non_bati` (la surface taxable, après
application des exclusions de l'article 39 : terrains affectés à une
exploitation professionnelle ou agricole dans la limite de cinq fois la
superficie exploitée, terrains dépendants des constructions au-delà de cinq fois
la surface couverte), `zone_tub` et `taux_communal_tub`. Les variables
`taux_tub_legal_minimum` et `taux_tub_legal_maximum` donnent la fourchette
applicable à la zone et à la période, et `taux_communal_tub_dans_intervalle_legal`
signale un tarif fourni hors fourchette (il est faux aussi quand la zone
n'existe pas pour la période).

Un terrain entièrement bâti n'est pas un terrain urbain non bâti : laissez
`superficie_terrain_urbain_non_bati` à zéro et la taxe vaut zéro.

## Régimes antérieurs à 2008

L'article 178-I de la loi n° 47-06 maintient les textes abrogés applicables
aux périodes antérieures au 1er janvier 2008. Le package encode donc les
régimes suivants, avec leurs entrées propres lorsque la base ou la structure
diffère de 2008 :

| Taxe depuis 2008 | Régime avant 2008 | Période modélisée |
|---|---|---|
| Taxe d'habitation | Taxe urbaine (loi n° 37-89) | 1990–2007 |
| Taxe de services communaux | Taxe d'édilité (loi n° 30-89, art. 26 à 29) | 1990–2007 |
| Taxe professionnelle | Impôt des patentes (dahir n° 1-61-442) | taux 1976–2007 ; droit minimum daté dès 1964 |
| Taxe sur les terrains urbains non bâtis | TUB (loi n° 30-89, art. 86 à 93) | 1992–2007 |
| Taxe sur les débits de boissons | Loi n° 30-89, art. 49 à 54 | 1990–2007 |
| Taxe de séjour | Loi n° 30-89, art. 119 à 125 | 1990–2007 (exercice 1990 nul, voir ci-dessous) |

Avant le début des périodes ci-dessus, les variables renvoient zéro (ou faux
pour `taux_communal_tub_dans_intervalle_legal`). Les dates d'effet sont celles
des textes : 1er janvier 1990 pour la taxe urbaine, la taxe d'édilité et les
débits de boissons, 6 juin 1990 pour la taxe de séjour (six mois après la
publication du 6 décembre 1989), 1er janvier 1992 pour la TUB de la loi
n° 30-89 et 1er janvier 1976 pour les taux des patentes (le droit minimum de
l'article 9 est daté du 1er janvier 1964).

### Taxe urbaine (loi n° 37-89, 1990–2007)

```
valeur locative × (1 − 75 % si habitation principale)   (art. 12)
    → barème marginal de l'article 13
    × 50 % si immeuble de l'ex-province de Tanger         (dahir n° 1-63-339, art. 3)
    → 0 si construction, addition ou machine de 5 ans ou moins (art. 4)
    → 0 si cotisation < 10 DH                              (art. 13)
```

| Valeur locative imposable | Taux marginal |
|---|---:|
| 0 à 3 000 DH | 0 % |
| 3 001 à 6 000 DH | 10 % |
| 6 001 à 12 000 DH | 16 % |
| 12 001 à 24 000 DH | 20 % |
| 24 001 à 36 000 DH | 24 % |
| 36 001 à 60 000 DH | 28 % |
| au-delà de 60 000 DH | 30 % |

Le barème est encodé dans `fiscalite_locale.taxe_habitation.bareme_taxe_urbaine` (le barème de
2008 reste dans `fiscalite_locale.taxe_habitation.bareme`). L'exonération de l'article 4 vise
toutes les constructions neuves, additions et machines, sans la limiter à
l'habitation principale. Aucun texte de non-cumul entre la réduction de moitié
de Tanger et l'abattement de 75 % n'a été relevé avant 2008 : la réduction
s'applique aussi à l'habitation principale (choix de modélisation) ; la
portée exacte de la réduction de Tanger en 2007 reste un point à vérifier.
Les cotisations inférieures à 10 DH ne sont pas recouvrées.

### Taxe d'édilité (loi n° 30-89, art. 26 à 29, 1990–2007)

La taxe d'édilité ne frappe que les immeubles, machines et appareils
temporairement exonérés de taxe urbaine (art. 26), notamment les constructions
neuves, additions et machines/appareils pendant les cinq ans de l'article 4
de la loi n° 37-89. Pour les personnes physiques, la base est la valeur
locative retenue en matière de taxe urbaine (art. 27), soit la valeur locative
après l'abattement de 75 % de l'habitation principale. Les taux de l'article 28
sont de 10 % dans le périmètre urbain et de 6 % en zone périphérique ; ils
restent dans `fiscalite_locale.taxe_services_communaux.taux_urbain` et `taux_peripherie`, datés
au 1er janvier 1990 et remplacés par 10,5 % / 6,5 % au 1er janvier 2008. Les
autres exonérations temporaires de la taxe urbaine ne sont pas modélisées. La
taxe additionnelle régionale de 5 à 10 % créée par la loi n° 47-96 (art. 68)
n'est pas modélisée.

### Impôt des patentes (dahir n° 1-61-442, taux 1976–2007)

```
valeur_locative_professionnelle × taux du tableau et de la classe  (art. 5)
    → au moins le droit minimum de la classe et de la catégorie de commune (art. 9)
    → 0 pour la 7e classe du tableau A exercée par une personne physique (art. 10-II-3°)
    → 0 si la taxe est < 10 DH                                    (art. 9 bis)
```

Le tableau et la classe sont fournis par `classe_patente` (énumération
`ClassePatente`), et la taille de la commune par `categorie_commune_patente`
(énumération `CategorieCommunePatente`). Les classes Tableau A/B ne se
projettent pas sur les classes C1/C2/C3 de 2008 : aucune correspondance légale
n'existe.

| Tableau / classe | Taux |
|---|---:|
| Tableau A, hors classe | 30 % |
| Tableau A, 1re classe | 25 % |
| Tableau A, 2e à 4e classes | 15 % |
| Tableau A, 5e et 6e classes | 10 % |
| Tableau A, 7e classe | 5 % |
| Tableau B, 1re classe | 20 % |
| Tableau B, 2e classe | 10 % |

Le **droit minimum** de l'article 9 est dû par tout établissement, et non
seulement par les redevables qui paient par anticipation comme en 2008. Les
montants encodés dans `fiscalite_locale.patente.droit_minimum` sont ceux du tableau imprimé au
BO n° 2751 (p. 926), par classe et par catégorie de commune :

| Tableau / classe | Urbaine > 150 000 hab. | Urbaine 50 000–150 000 | Urbaine 20 000–50 000 | Urbaine < 20 000 | Rurale |
|---|---:|---:|---:|---:|---:|
| Tableau A, hors classe | 750 | 625 | 500 | 375 | 250 |
| Tableau A, 1re classe | 500 | 425 | 350 | 275 | 200 |
| Tableau A, 2e classe | 250 | 200 | 150 | 120 | 90 |
| Tableau A, 3e classe | 180 | 150 | 120 | 100 | 75 |
| Tableau A, 4e classe | 120 | 100 | 80 | 70 | 50 |
| Tableau A, 5e classe | 60 | 50 | 40 | 35 | 25 |
| Tableau B, 1re classe | 750 | 625 | 500 | 425 | 350 |
| Tableau B, 2e classe | 500 | 400 | 300 | 200 | 100 |

Le tableau imprimé de 1965 omet les 6e et 7e classes du tableau A : aucun
plancher n'est encodé pour ces classes (`point à vérifier`). Une catégorie de
commune non renseignée donne un droit minimum nul (aucun plancher inventé). Le
décime additionnel de la loi n° 22-97 (art. 1) et les douze centimes
additionnels de la loi n° 45-95 (art. 20-II) ne sont pas ajoutés, faute de base
chiffrée vérifiée dans le texte lu (`point à vérifier`). La taxe n'est pas
modélisée avant 1976 (le droit minimum de 1964 reste daté dans les paramètres).

### Taxe sur les terrains urbains non bâtis (loi n° 30-89, art. 86 à 93, 1992–2007)

```
superficie du terrain non bâti (m², sans arrondi avant 2008)
    × tarif communal (maximum légal, aucun minimum)     (art. 92)
    → 0 si la cote est inférieure ou égale à 200 DH      (art. 92)
```

La loi n° 30-89 ne connaît que la « zone villa » (maximum 2 DH/m²) et la
« zone immeuble » (maximum 4 DH/m²), sans minimum légal ; la franchise est de
200 DH et s'applique aux cotes inférieures ou égales à ce montant. L'article 91
ne prévoit pas d'arrondi des fractions de mètre carré, contrairement à
l'article 43 de la loi n° 47-06 : la superficie est retenue telle quelle
(choix de modélisation). Les variables `taux_tub_legal_minimum`,
`taux_tub_legal_maximum` et `taux_communal_tub_dans_intervalle_legal`
appliquent ces bornes avant 2008.

### Taxe sur les débits de boissons (loi n° 30-89, art. 49 à 54, 1990–2007)

La base est le montant des « recettes brutes de toute nature » (art. 50) et le
taux communal est plafonné à 10 %, sans minimum statutaire (art. 51-b). Le
texte de 1989 ne précise pas si la TVA est exclue de l'assiette (la mention
expresse « hors TVA » n'apparaît qu'en 2008, article 65) : l'entrée
`recettes_boissons_hors_tva` est utilisée telle quelle, point à vérifier. Le
droit fixe exigible à l'ouverture de l'établissement (art. 50-a et 51-a) n'est
pas modélisé.

### Taxe de séjour (loi n° 30-89, art. 119 à 125, 1990–2007)

La loi n° 30-89 ne fixe que des tarifs maximums par personne et par nuitée,
aucun minimum statutaire : le tarif effectif relève de l'arrêté local (art.
6-II) et reste l'entrée `taux_communal_sejour`. Les catégories de
`categorie_etablissement_sejour` s'appliquent ainsi avant 2008 :

| Catégorie | Tarif maximum |
|---|---:|
| Luxe (maisons d'hôtes, centres et palais de congrès, hôtels de luxe) | 30 DH |
| Hôtels 5 étoiles et clubs privés | 25 DH |
| Hôtels 4 étoiles et villages de vacances | 7 DH |
| Hôtels 3 étoiles, résidences touristiques et motels | 5 DH |
| Hôtels 2 étoiles et 1 étoile | 3 DH |

Pour les catégories luxe et 5 étoiles/clubs privés, le tarif ne peut excéder
10 % du prix de la nuitée par personne (art. 120, deuxième alinéa) : fournissez
`prix_nuitee_par_personne` (laisser zéro revient à ne pas appliquer le
plafond). Les enfants de moins de dix ans sont exonérés (art. 121) : indiquez
leurs nuitées dans `nuitees_enfants_moins_10_ans`. L'énumération `motel`
relève, avant 2008, de la catégorie des hôtels 3 étoiles (maximum 5 DH) ; depuis
2008, elle relève de la catégorie des hôtels 1-2 étoiles. La catégorie `riad`
n'existe qu'à partir de 2021 et les établissements `exonere` ne sont pas
imposés avant 2008. La taxe étant modélisée à l'année, l'exercice 1990
(entrée en vigueur le 6 juin 1990) renvoie zéro : le premier exercice modélisé
est 1991 (choix de modélisation).

## Ce qui n'est pas modélisé

- l'émission du rôle, les échéances de paiement, les pénalités et intérêts de
  retard, les réclamations et dégrèvements (art. 15, 26, 31) ;
- la révision de 2 % tous les cinq ans de la valeur locative : fournissez la
  valeur locative en vigueur pour l'année simulée ;
- les exonérations permanentes et temporaires de la TH et de la TP (art. 20,
  22-I) et celles de la taxe de services communaux (art. 34) ;
- les exonérations de la TUB (art. 41 et 42) et la détermination
  administrative de la surface taxable : la surface fournie doit déjà tenir
  compte des exclusions de l'article 39 ;
- le recouvrement de la TUB (paiement spontané avant le 1er mars, art. 46) ;
- la classification des activités professionnelles : la classe est une entrée ;
- avant 2008 : le droit fixe à l'ouverture des débits de boissons, le décime
  additionnel et les centimes additionnels des patentes (point à vérifier),
  les minima de 6e et 7e classes des patentes (point à vérifier), la taxe
  additionnelle régionale de la taxe d'édilité (loi n° 47-96, art. 68) et les
  exonérations temporaires de la taxe urbaine autres que les constructions
  neuves de cinq ans.

## Sources

- Loi n° 47-06 relative à la fiscalité des collectivités territoriales,
  BO n° 5584 du 6 décembre 2007 :
  <https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5584_fr.pdf> (articles 176 à 178
  d'abrogation : <https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5584_fr.pdf#page=34>)
- Loi n° 07-20 modifiant et complétant la loi n° 47-06, BO n° 7014 du
  19 août 2021 : <https://www.sgg.gov.ma/BO/bo_fr/2021/BO_7014_fr.pdf>
- Loi n° 14-25 modifiant et complétant la loi n° 47-06, BO n° 7412 du
  12 juin 2025 (texte arabe) :
  <https://www.sgg.gov.ma/BO/AR/3111/2025/BO_7412_Ar.pdf> ; traduction
  française au BO n° 7418 du 3 juillet 2025 :
  <https://www.sgg.gov.ma/BO/FR/2873/2025/BO_7418_fr.pdf>
- Loi n° 37-89 relative à la taxe urbaine, BO n° 4027 du 3 janvier 1990 :
  <https://www.sgg.gov.ma/BO/bo_fr/1990/bo_4027_fr.pdf#page=29>
- Loi n° 30-89 relative à la fiscalité des collectivités locales et de leurs
  groupements, BO n° 4023 du 6 décembre 1989 :
  <https://www.sgg.gov.ma/BO/bo_fr/1989/bo_4023_fr.pdf#page=58>
- Dahir n° 1-63-339 du 16 novembre 1963 (réduction de moitié dans l'ex-province
  de Tanger), BO n° 2670 du 27 décembre 1963 :
  <https://www.sgg.gov.ma/BO/bo_fr/1963/bo_2670_fr.pdf#page=3>
- Dahir n° 1-61-442 portant réglementation de l'impôt des patentes, BO
  n° 2566 bis du 30 décembre 1961 :
  <https://www.sgg.gov.ma/BO/bo_fr/1961/bo_2566-bis_fr.pdf>
- Dahir portant loi de finances n° 1-75-464 (article 5 des patentes), BO
  n° 3295 bis du 29 décembre 1975 :
  <https://www.sgg.gov.ma/BO/bo_fr/1975/bo_3295-bis_fr.pdf#page=2>
- Dahir royal n° 370-65 (droit minimum des patentes), BO n° 2751 du
  21 juillet 1965 : <https://www.sgg.gov.ma/BO/bo_fr/1965/bo_2751_fr.pdf#page=4>
- Direction générale des impôts, brochure « Taxe d'habitation et taxe de
  services communaux ».
