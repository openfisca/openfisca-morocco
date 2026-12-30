"""First year covered by each modelled rule area.

A formula guard such as ``if period.start.year < DEBUT_REVENUS_FONCIERS``
must agree with the parameter that carries the rule. A formula only receives
the parameter values at its period (``ParameterNodeAtInstant``), not the
valuation dates behind them, so the binding is enforced by
``tests/test_debuts_modelisation.py``: it loads the parameter tree and
asserts that every constant listed there equals the earliest instant of its
parameter. Moving the earliest date of a bound parameter therefore fails CI
until the guard is updated. For a constant bound to a whole node, the
earliest instant is a minimum over its children, so a child date move is
caught only when it changes that minimum.

A constant with no parameter is a modelling decision: the rules before it are
not encoded, and the docstring says why.
"""

# --- Impôt sur le revenu ----------------------------------------------------

DEBUT_BAREME_IR = 2007
"""First year of the progressive IR scale (``impot_revenu.bareme``)."""

DEBUT_FRAIS_PROFESSIONNELS = 2007
"""First year of the article 59 forfait
(``impot_revenu.deductions.frais_professionnels.taux_2010_2022``)."""

DEBUT_FRAIS_PROFESSIONNELS_TAUX_MULTIPLES = 2023
"""First year of the two article 59 rates by remuneration level
(``impot_revenu.deductions.frais_professionnels.taux_basse_remuneration``)."""

DEBUT_RETENUE_MENSUELLE = 2007
"""First year of monthly IR withholding (``impot_revenu.bareme_mensuel``).
The monthly barème is the annual article 73-I scale divided by twelve
(a modelling choice: no distinct monthly table is published), with the
2007–2008, 2009, 2010–2024, 2025–2026, 2027–2030 transitional and 2031
target scales."""

DEBUT_REVENUS_FONCIERS = 2007
"""First year of the net rental income abatement
(``impot_revenu.revenus_categoriels.taux_et_seuils.revenus_fonciers.abattement``). The 2019
rates and the 2025 withholding/option parameters are later leaves of the same
node."""

DEBUT_RETENUE_FONCIERE = 2025
"""First year of the article 160 bis withholding threshold
(``impot_revenu.revenus_categoriels.taux_et_seuils.revenus_fonciers.seuil_exoneration_retenue``).
No pre-2025 threshold is encoded, so a pre-2025 rental input raises when the
withholding itself is requested."""

DEBUT_OPTION_FONCIER_LIBERATOIRE = 2025
"""First year of the optional 20 % rental tax
(``impot_revenu.deductions.globales.taux_foncier_liberatoire``)."""

DEBUT_CAPITAUX_MOBILIERS = 2007
"""First year of the capital income rules
(``impot_revenu.revenus_categoriels.taux_et_seuils.capitaux_mobiliers.taux_interets``).
Dividends, interest and listed-securities gains start in 2007; the non-listed
securities rate starts in 2010
(``DEBUT_PLUS_VALUES_NON_COTEES``)."""

DEBUT_PLUS_VALUES_NON_COTEES = 2010
"""First year of the non-listed securities gains rate
(``impot_revenu.revenus_categoriels.taux_et_seuils.capitaux_mobiliers.taux_plus_values_non_cotees``);
the pre-2010 rate is unverified and not encoded."""

DEBUT_PROFITS_CAPITAUX_ETRANGERS = 2008
"""First year of the foreign capital profits rate
(``impot_revenu.revenus_categoriels.patrimoine.taux_profits_capitaux_etrangers``). The
2008-01-01 date is a modelling choice because the entry-into-force article of
LF 38-07 was not re-read."""

DEBUT_REVENUS_CAPITAUX_ETRANGERS = 2008
"""First year of the foreign capital income rate
(``impot_revenu.revenus_categoriels.patrimoine.taux_revenus_capitaux_etrangers``): 30 % under
LF 38-07 art. 73-II-G-6° (the 2008-01-01 date is a modelling choice because
the entry-into-force article was not re-read), 15 % from 1 January 2011
under LF 43-10 art. 7."""

DEBUT_REVENUS_ETRANGERS = 2008
"""First year of foreign income in the global income. No parameter carries
this start: the variable only clamps its input, and 1 January 2008 is a
modelling choice because the 2007 foreign-income schedule was not verified."""

DEBUT_DEDUCTIONS_GLOBALES = 2007
"""First year of the article 28 deductions
(``impot_revenu.deductions.globales.taux_plafond_logement``)."""

DEBUT_PATRIMOINE = 2007
"""First year of the property gains rules and the foreign capital income node
(``impot_revenu.revenus_categoriels.patrimoine``). Foreign capital income and profits start in
2008 (later leaves of the node)."""

DEBUT_IMPOSITION_PENSIONS = 2007
"""First year of pension taxation (``impot_revenu.pensions``): art. 60-I
abatement from 2007, 50 % IR reduction on base schemes in 2025 (LF 60-24
art. 8-IV-8), and art. 57-27° exemption from 2026."""

DEBUT_ABATTEMENT_PENSIONS_SEUIL = 2014
"""First year of the 168 000 DH split threshold in CGI art. 60-I
(``impot_revenu.pensions.seuil_premiere_tranche``); 2007-2013 used a flat
rate across the full taxable pension."""

# --- Impôt sur les sociétés et cotisation minimale --------------------------

DEBUT_IMPOT_SOCIETES = 2007
"""First year of the corporate income tax schedule
(``impot_societes.taux``): flat rates from 2007, reduced CA/profit rates
2011–2015, proportional/progressive schedules 2016–2022 and convergence from
2023."""

DEBUT_COTISATION_MINIMALE_IS = 2007
"""First year of the corporate minimum contribution
(``impot_societes.cotisation_minimale.taux_normal``: 2007 rate history)."""

DEBUT_TAUX_REDUIT_CA = 2011
"""First year of the 15 % reduced IS rate for turnover <= 3,000,000 DH
(``impot_societes.taux.taux_reduit_chiffre_affaires_3m``)."""

DEBUT_TAUX_REDUIT_BENEFICE = 2013
"""First year of the 10 % reduced IS rate for profit <= 300,000 DH
(``impot_societes.taux.taux_reduit_benefice_300k``)."""

DEBUT_IS_BAREME_TRANCHES = 2016
"""First year of the multi-bracket IS schedule
(``impot_societes.taux.seuil_tranche_3``; proportional 2016–2017,
progressive 2018–2021, proportional 2022)."""

DEBUT_IS_TAUX_PROGRESSIFS = 2018
"""First year of the progressive-by-tranche IS schedule (LF 68-17). No
parameter starts in 2018: the rates and thresholds continue the 2016 leaves and
the 2018 rate change is carried by ``taux_normal_tranche_3``."""

DEBUT_IS_TAUX_PROPORTIONNELS_2022 = 2022
"""First year the IS schedule returns to proportional rates (LF 76-21). No
parameter starts in 2022: the 2022 rates reuse the 2016–2020 leaves."""

DEBUT_REFORME_IS_2023 = 2023
"""First year of the 2023–2026 IS convergence regime, including the
100,000,000 DH threshold (``impot_societes.taux.seuil_taux_eleve``)."""

DEBUT_CM_TAUX_MAJORE = 2020
"""First year of the 0.60 % increased CM rate for a negative current result
over two consecutive exercises
(``impot_societes.cotisation_minimale.taux_majore``)."""

DEBUT_CM_TAUX_REDUIT_RESULTAT_POSITIF = 2022
"""First year of the 0.40 % reduced CM rate for a positive current result
(``impot_societes.cotisation_minimale.taux_reduit_resultat_positif``)."""

DEBUT_CESSATION_TEMPORAIRE_CM = 2018
"""First year of the temporary-cessation waiver of the CM minimum
(art. 144-I-C-3° inserted by LF n° 68-17 pour 2018, applicable to exercises
opened from 2018-01-01). No parameter starts in 2018: the minimum and rates
continue their earlier leaves."""

DEBUT_DEROGATION_SEUIL_CESSION_IMMOBILISATIONS = 2024
"""First year of the art. 19-I-B final-paragraph carve-out for a 100,000,000 DH
threshold crossing caused by art. 9-I-C-1° non-current disposal gains
(LF n° 55-23 pour 2024, applicable from 2024-01-01). No parameter starts in
2024: the threshold continues its 2023 leaf."""

# --- Régimes professionnels et indépendants ---------------------------------

DEBUT_REGIMES_PROFESSIONNELS = 2022
"""First year of the encoded unified simplified, CPU and auto-entrepreneur
formulas (``impot_revenu.regimes_professionnels.cpu.coefficients``, LF 76-21
pour 2022). Net simplifié (2007), auto-entrepreneur rates/thresholds
(2014/2019) and CPU rates/thresholds (2021) carry earlier BO dates in the
parameter tree, but the 2014 and 2019 auto-entrepreneur effective dates and
the 2021 CPU coefficient table remain ``point à vérifier``; those earlier
values are documentary only."""

DEBUT_SERVICES_CLIENT_UNIQUE = 2023
"""First year of the liberatory withholding on annual service turnover above
the per-client threshold
(``impot_revenu.regimes_professionnels.services_client_unique.seuil_par_client``,
LF 50-22 pour 2023, 80 000 DH / 30 %; LF 60-26 pour 2027, 100 000 DH / 20 %)."""

DEBUT_COTISATIONS_INDEPENDANTS = 2019
"""First year of the independent workers' AMO and pension contributions
(``prelevements_sociaux.cotisations_sociales.independants.amo.taux_forfaitaire``)."""

DEBUT_RETRAITE_DROITS_INDEPENDANTS = 2022
"""First year of the independent workers' pension rights coefficient
(``prelevements_sociaux.cotisations_sociales.independants.retraite.coefficient_droits``)."""

# --- Enregistrement et transmissions ----------------------------------------

DEBUT_ENREGISTREMENT = 2007
"""First year of the registration duties pipeline
(``fiscalite_indirecte.droits_enregistrement.enregistrement.constitution_societe``), with the
BO-verified rate history: CGI 2007 (BO n° 5487 bis), LF n° 38-07 for 2008
(BO n° 5591 bis), LF n° 22-12 for 2012 (BO n° 6048), LF n° 115-12 for 2013
(BO n° 6113 bis; entry into force not confirmed, point à vérifier), LF n° 73-16
for 2017 (BO n° 6577 bis), LF n° 68-17 for 2018 (BO n° 6633 bis) and LF n° 65-20
for 2021 (BO n° 6944 bis). The art. 133-III 2 % non-traceable surcharge starts
on 1 July 2026 (LF n° 50-25, BO n° 7465 bis)."""

DEBUT_CONSERVATION_FONCIERE = 2016
"""First year of the land-conservation tariff
(``fiscalite_indirecte.droits_enregistrement.conservation_fonciere.taux``, Décret n° 2-16-375,
BO n° 6484, published on 21 July 2016; entry-into-force date and printed folio
remain a point à vérifier). The annual model anchors the first year to 2016 and
reads the tariff at its 21 July 2016 publication date."""

DEBUT_DROIT_FIXE_CONSTITUTION = 2013
"""First year of the 1,000 DH fixed duty and 500,000 DH threshold for company
formations (``fiscalite_indirecte.droits_enregistrement.enregistrement.droit_fixe_constitution``,
LF n° 115-12, BO n° 6113 bis). Its entry-into-force date is not confirmed
(point à vérifier); 2013-01-01 is the modelling date retained here. Before 2013
the proportional capital rate applies with the 1,000 DH minimum."""

DEBUT_EXONERATIONS_LF_68_17 = 2018
"""First year of the art. 129-IV-23° and 24° exemptions introduced by
LF n° 68-17 (BO n° 6633 bis): cash apports, apports en nature pur et simple
evaluated by a commissaire aux apports, and hotel-establishment vacant land.
No parameter starts in 2018: the 1 % capital rate changes on the same date."""

DEBUT_EXONERATIONS_ARTICLE_129_NON_DATEES = 2021
"""First year the other art. 129 exemptions are applied. Their pre-2021
enactment dates have not been traced in this change (point à vérifier), so they
are gated to the former modelled start and raise before it rather than being
back-projected silently."""

DEBUT_TRANSMISSIONS_GRATUITES = 2026
"""First year of the gift and succession duties
(``fiscalite_indirecte.droits_enregistrement.transmissions_gratuites``)."""

# --- Code du travail --------------------------------------------------------

DEBUT_CODE_TRAVAIL = (2004, 7)
"""First month of the Code du travail and of the SMIG/SMAG series
(``marche_travail.smig`` and ``marche_travail.smag``): the code entered into force
in June 2004 (article 589) and July 2004 is the first full month."""

DEBUT_PREAVIS = (2005, 1)
"""First month of the notice-period schedule
(``marche_travail.rupture_contrat.preavis.cadre_moins_1_an``): décret n° 2-04-469 of
29 December 2004 has no entry-into-force article; 1 January 2005 is a
modelling choice aligned on décret n° 2-04-570."""

DEBUT_PLAFOND_HEURES_SUPPLEMENTAIRES = 2005
"""First year of the annual overtime cap
(``marche_travail.temps_travail.heures_supplementaires.plafond_annuel``): décret n° 2-04-570 of
29 December 2004 has no entry-into-force article; 1 January 2005 is a
modelling choice. The cap is not enforced before that year."""

# --- TVA -------------------------------------------------------------------

DEBUT_TAUX_TRANSITOIRES_TVA = 2024
"""First year of the transitional TVA rates (``fiscalite_indirecte.tva.transitoires``)."""

# --- Fiscalité locale -------------------------------------------------------

DEBUT_TAXE_URBAINE = 1990
"""First year of the taxe urbaine (loi n° 37-89, article 27: 1 January 1990),
encoded in ``fiscalite_locale.taxe_habitation.bareme_taxe_urbaine`` and applied
before the 2008 taxe d'habitation."""

DEBUT_TAXE_EDILITE = 1990
"""First year of the taxe d'édilité (loi n° 30-89, article 211-I: first day of
the month following publication, i.e. 1 January 1990), encoded in
``fiscalite_locale.taxe_services_communaux.taux_urbain``."""

DEBUT_TAXE_DEBITS_BOISSONS = 1990
"""First year of the taxe sur les débits de boissons (loi n° 30-89, article
211-III: 1 January of the year following publication, i.e. 1 January 1990),
encoded in ``fiscalite_locale.taxe_debits_boissons.taux_maximum``."""

DEBUT_TAXE_SEJOUR = (1990, 6)
"""First month of the taxe de séjour (loi n° 30-89, article 211-II: six months
after publication of 6 December 1989, computed as 6 June 1990),
encoded in ``fiscalite_locale.taxe_sejour.tarif_communal``. The tax is modelled
annually, so the 1990 tax year (entry into force mid-year) returns zero and
1991 is the first modelled tax year (modelling choice)."""

DEBUT_TAXE_TERRAINS_URBAINS_NON_BATIS = 1992
"""First year of the taxe sur les terrains urbains non bâtis (loi n° 30-89,
article 211-IV: 1 January of the third year following publication, i.e.
1 January 1992), encoded in
``fiscalite_locale.taxe_terrains_urbains_non_batis.tarif_communal.zone_immeuble.minimum``."""

DEBUT_PATENTE = 1976
"""First year of the encoded patente rate schedule (article 5 as modified by
the 1976 finance law, in force on 1 January 1976),
encoded in ``fiscalite_locale.patente.taux.tableau_a_hors_classe``. The droit
minimum and non-recouvrement parameters keep their 1964 consolidation dates."""

# --- Retraites --------------------------------------------------------------

DEBUT_REVALORISATION_CNSS_2002 = (2001, 7)
"""First month of the CNSS 2002 +100 DH supplement
(``retraite.cnss.revalorisation_2002``, Décret
n° 2-01-2847 art. 4, effect 1 July 2001)."""

DEBUT_REVALORISATION_CNSS_2006 = (2006, 1)
"""First month of the CNSS 2006 +4 % revalorisation
(``retraite.cnss.revalorisation_2006``, Décret
n° 2-07-235 art. 1er, effect 1 January 2006)."""

DEBUT_REVALORISATION_CNSS_2020 = 2020
"""First year of the CNSS 2020 +5 % / 100 DH revalorisation
(``retraite.cnss.revalorisation_2020``, Décret
n° 2-22-910 art. 1er, effect 1 January 2020)."""

DEBUT_TAUX_REVALORISATION_RCAR = 2022
"""First full year for which the RCAR annual revalorisation rate is computed
(``retraite.rcar.revalorisation`` starts 2021-08-19;
application to the partial year 2021 is a ``point à vérifier``). A modelling
choice: the parameter exists from 2021-08-19, so this constant is not bound
to it."""
