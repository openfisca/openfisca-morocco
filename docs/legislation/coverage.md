# Coverage and provenance

This page documents what the package models, the legal sources and the known
limitations. See the [README](../../README.md) for a short overview and
[development](../guides/development.md) for installation and usage.

## Scope

[OpenFisca](https://openfisca.org) model of Moroccan tax and benefit law. The
project started from the [OpenFisca Country Template](https://github.com/openfisca/country-template).

The package models the **impôt sur le revenu (IR)** on salarial income for
**annual** periods from **1 January 2007**, with the historical scales and
deductions of 2007–2008, 2009, 2010–2024, 2025–2026, the 2027–2030
transitional schedules (LF n° 60-26 art. 247-XXXXVII) and the 2031 target
schedule (art. 73-I), and the **monthly payroll withholding** (*retenue à la
source*) from **January 2007**, together with the annual reconciliation and
refund of salary and non-liberatory rental withholdings from 2007 (art. 241
bis-I; BO page *point à vérifier*). The art. 74-II dependent conditions are
computed from 2007 from household roles and narrow declarations, with the
legacy `nombre_personnes_a_charge` override.
Professional income under the
net-réel regime is modelled from 2007, the simplified/CPU/auto-entrepreneur
regimes from 2022, the separate liberatory single-client service withholding
from 2023, the rental net abatement and liberatory capital rates from 2007,
and property gains, article 28 deductions, foreign income and foreign capital
income from 2007–2008 as verified against the finance laws; the historical
rules are dated in the parameter tree and the remaining gaps are listed in
[`impot-revenu-categories.md`](impot-revenu-categories.md).

It also models the **cotisations sociales obligatoires (CNSS + AMO)** and
charges patronales (CNSS from 2002-04-01, AMO from 2006-01-01; the CNSS
family-allowance contribution-rate parameter is dated from 1961-04-01), the
AMO contribution withheld on CNSS and RCAR pensions (from 2006-01-01;
thresholds 1,289/910 DH in 2006–2007, 500 DH in 2007–2011, CNSS minimum
pension from October 2011; CMR pensions not modelled), the contributory
**allocations familiales (CNSS)** and
**aide sociale directe (ASD)** for **monthly** periods, including the September
school-return allowance and the placement and exceptional allowances. **TVA**
is declared by an enterprise for **monthly** periods, with dated rates running
**2004–2026**. **Registration duties** on real-estate acquisitions, company
capital contributions and *fonds de commerce* transfers start in **2007**,
land-conservation fees in **2016** (Décret n° 2-16-375) and gratuitous
transmissions from **2026**. The **impôt sur les sociétés (IS)** and
**cotisation minimale (CM)** on the `Company` entity cover the **2007–2026**
rate history (flat, reduced, proportional and progressive IS schedules;
CM normal/reduced rates and the 1,500/3,000 DH minimum), the art. 16 forfait,
dated CM start-up exemption, temporary cessation, split 35 % exclusions,
microfinance five-year clock and credit-imputation residuals. The
**Code du travail** pay items — seniority bonus, severance, termination pay
(notice, abusive-dismissal damages, article 58/60/61), overtime, paid leave
and the SMIG/SMAG floors — are modelled for **monthly** (and, for paid
leave, **annual**) periods from **July 2004** (notice from January 2005). **Local taxes** cover the
**2008–2026** loi n° 47-06 regime and its predecessors: the taxe urbaine and
taxe d'édilité from **1990**, the taxe sur les débits de boissons from **1990**,
the taxe de séjour from **1991** (first full annual exercise after its June
1990 entry into force), the taxe sur les terrains urbains non bâtis from
**1992** and the impôt des patentes rates from **1976** (the 1964 droit minimum
parameters keep their 1964 date).

ASD eligibility inputs and registry limitations are documented in
[`aide-sociale-directe.md`](aide-sociale-directe.md).

| | |
|---|---|
| Country | Morocco |
| Currency | dirham (MAD), `currency-MAD` |
| Entities | `Person`, `Household`, `Company` |
| Periods | `YEAR` (IR assessment, IS/CM, registration duties, local taxes), `MONTH` (IR withholding, TVA, social contributions, family allowances, direct social assistance, Code du travail) |
| First modelled period | 1961-04-01 (CNSS family-allowance contribution-rate parameter only), 1963-11-29 (CNSS family-allowance amounts and fixed 80 DH wage condition, Décret n° 2-63-426, dated from publication; 24 DH from 1966-01-01), 1976-01-01 (patente rates; droit minimum parameters dated 1964), 1979-01-01 (CNSS family-allowance calculations and six-child cap), 1990-01-01 (taxe urbaine, taxe d'édilité, taxe sur les débits de boissons; taxe de séjour from 1991), 1992-01-01 (pre-2008 TUB), 2002-04-01 (CNSS employee and employer contributions), 2004-01-01 (TVA), 2004-07-01 (Code du travail), 2006-01-01 (AMO employee and employer contributions and AMO contribution on CNSS and RCAR pensions), 2007-01-01 (IR with computed or supplied contributions, monthly IR withholding, pension IR, rental net income, capital income, property gains, article 28 deductions, IS/CM, registration duties, CGI 2007), 2008-01-01 (foreign income and foreign capital income; loi 47-06 local taxes), 2010-01-01 (non-listed securities gains), 2016-07-21 (land-conservation fees, Décret n° 2-16-375), 2022-01-01 (CPU, auto-entrepreneur, net simplifié), 2023-12-01 (direct social assistance), 2025-01-01 (rental withholding and 20 % rental option), 2026-01-01 (gratuitous transmissions) |
| Licence | AGPL-3.0-or-later |

## What is modelled

The IR pipeline of the Code Général des Impôts (CGI), in the order the law
applies it:

```
salaire_brut_global − elements_exoneres            (art. 56, 57)
    = salaire_brut_imposable
    − cotisations_sociales_obligatoires             (art. 58)
    − frais_professionnels                          (art. 59)
    = salaire_net_imposable
    + revenu_professionnel_net                      (arts. 30–39)
    + revenus_fonciers_bruts × (1 − 40 %)           (art. 64-II, 2007+)
    + revenu_etranger_imposable (gross, 2008+)       (art. 25)
    = revenu_global_imposable
    → ir_brut via the progressive scale             (art. 73-I and 247-XXXXVII)
    − deduction_charges_famille                     (art. 74)
    − retenue_fonciere (capped at the tax due, 2025+) (arts. 73-II, 160 bis)
    = impot_sur_le_revenu  (floored at 0)
```

The professional-expense forfait is computed on `salaire_brut_imposable`
(art. 59-I), not on the balance after social contributions; the contributions
are a separate deduction (art. 59-II). `impot_sur_le_revenu` keeps its
historical formula; the annual reconciliation variables
(`impot_revenu_annuel_avant_retenues`, `ir_prelevement_source_annuel`,
`total_retenues_ir_imputables`, `credit_retenues_ir`,
`remboursement_retenues_ir`, `solde_ir_annuel_apres_retenues`) credit the
monthly salary withholdings and the non-liberatory rental withholding up to
the annual tax and refund the excess (CGI art. 241 bis-I; BO page *point à
vérifier*). The cotisation minimale complement is neither credited nor
refunded; liberatory withholdings are excluded.

Dividends, fixed-income interest and capital gains are taxed at liberatory rates
outside this barème; `impot_capitaux_mobiliers` reports them and
`impot_sur_le_revenu_menage` sums the individual liabilities.

### Monthly withholding

Payroll withholding applies the same articles month by month from **January
2007**:

```
salaire_brut_global − elements_exoneres                 (arts. 56–57)
    = salaire_brut_imposable_mensuel
    − cotisations_sociales_salarie                       (art. 58)
    − frais_professionnels_mensuel                       (art. 59)
    = salaire_net_imposable_mensuel
    → ir_brut_mensuel via the monthly scale              (art. 73-I)
    − deduction_charges_famille_mensuelle                (art. 74)
    = ir_prelevement_source_mensuel
salaire_net_a_payer = salaire_brut − cotisations_sociales_salarie
                      − ir_prelevement_source_mensuel
```

The monthly scale is the annual scale (art. 73-I, or art. 247-XXXXVII for
2027–2030) divided by twelve, with the thresholds rounded to the centime,
using the 2007–2008, 2009, 2010–2024, 2025–2026, 2027–2030 transitional and
2031 target scales. Neither a distinct monthly table nor a conversion rule is
published in the *Bulletin officiel*: CGI art. 156 requires withholding on
each payment, and the monthly division is a modelling choice. The
professional-expense ceiling and the 78 000 DH switch (2023–2026; both rates
are 45 % from 2027) are prorated to the month, and the family deduction is the
annual amount divided by twelve. This
is a payroll estimate: the annual `impot_sur_le_revenu` remains the
reference. The annual reconciliation variables (`ir_prelevement_source_annuel`,
`total_retenues_ir_imputables`, `credit_retenues_ir`,
`remboursement_retenues_ir`, `solde_ir_annuel_apres_retenues`) sum the twelve
monthly salary withholdings plus the non-liberatory rental withholding, credit
them up to the annual tax before withholdings and refund the excess (CGI
art. 241 bis-I; BO page *point à vérifier*). With constant pay the twelve
withholdings add up to the annual tax because every base is prorated linearly;
with variable pay the reconciliation outputs report the balance or refund. The
cotisation minimale complement is not credited or refunded and liberatory
withholdings (including the single-client service withholding) are excluded.

### Coverage table

| CGI article | Provision | Variables | Parameters | From |
|---|---|---|---|---|
| 56 | Salaries, wages, benefits in cash or in kind | `salaire_brut_global` (input, or `salaire_de_base` + seniority bonus + overtime + `avantages_en_nature` + expense allowance) | `marche_travail.prime_anciennete`, `marche_travail.temps_travail.heures_supplementaires` | 2007-01-01 |
| 57 | Exempt elements of pay | `elements_exoneres` and `indemnite_frais_professionnels` (inputs) | — | 2007-01-01 |
| 58 | Compulsory social contributions borne by the employee | `cotisations_sociales_obligatoires` (sum of monthly CNSS/AMO contributions, or an explicit override) | — | 2007-01-01 |
| 56–58 | Gross taxable pay | `salaire_brut_imposable` | — | 2007-01-01 |
| 59 | Forfaitary professional-expense deduction | `frais_professionnels` | `impot_revenu.deductions.frais_professionnels` | 2007-01-01 |
| 58–59 | Net taxable pay (the scale's base) | `salaire_net_imposable` | — | 2007-01-01 |
| 73-I | Progressive annual scale (art. 73-I and 247-XXXXVII) | `ir_brut` | `impot_revenu.bareme` | 2007-01-01 |
| 74 | Family-charge deduction | `deduction_charges_famille` | `impot_revenu.deductions.charges_famille` | 2007-01-01 |
| 74-II | Dependent eligibility: spouse, children in the household or legally taken in, age 21 or 25 in studies, disability waiver, exempt-bracket income ceiling | `conjoint_a_charge`, `enfant_legalement_recueilli`, `enfant_poursuit_etudes`, `enfant_handicape_ir`, `enfant_a_charge_ir`, `nombre_enfants_a_charge_ir`, `nombre_personnes_a_charge` (legacy input override) | `impot_revenu.deductions.charges_famille.age_max_enfant`, `age_max_enfant_etudes` | 2007-01-01 |
| 74 | Net income tax payable | `impot_sur_le_revenu` | — | 2007-01-01 |
| 56–58 | Monthly gross taxable pay | `salaire_brut_imposable_mensuel` | — | 2007-01-01 |
| 59 | Monthly professional-expense deduction | `frais_professionnels_mensuel` | `impot_revenu.deductions.frais_professionnels` | 2007-01-01 |
| 58–59 | Monthly net taxable pay | `salaire_net_imposable_mensuel` | — | 2007-01-01 |
| 73-I | Monthly progressive scale | `ir_brut_mensuel` | `impot_revenu.bareme_mensuel` | 2007-01-01 |
| 74 | Monthly family-charge deduction | `deduction_charges_famille_mensuelle` | `impot_revenu.deductions.charges_famille` | 2007-01-01 |
| 73-I–74 | Monthly withholding | `ir_prelevement_source_mensuel` | — | 2007-01-01 |
| 241 bis-I | Annual reconciliation and refund of creditable salary and rental withholdings | `impot_revenu_annuel_avant_retenues`, `ir_prelevement_source_annuel`, `retenue_fonciere_imputable`, `total_retenues_ir_imputables`, `credit_retenues_ir`, `remboursement_retenues_ir`, `solde_ir_annuel_apres_retenues` | — | 2007-01-01 (salary); 2025 (rental) |
| 40-I, 42 bis, 45 bis-II, 73-II-G-8° / 73-II-F-17° | Single-client service surplus withholding (80,000 DH and 30 % in 2023–2026; 100,000 DH and 20 % from 2027) | `chiffre_affaires_services_clients_depassant_seuil`, `nombre_clients_services_depassant_seuil` (inputs), `surplus_services_client_unique`, `retenue_surplus_services_client_unique` | `impot_revenu.regimes_professionnels.services_client_unique` | 2023-01-01 |
| 56–74 | Monthly net pay | `salaire_net_a_payer` | — | 2007-01-01 |
| 25 | Global income; foreign income at gross | `revenu_global_imposable`, `revenu_etranger_imposable` | — | 2008-01-01 (foreign) |
| 28 | Article 28 deductions (donations, housing interest, retirement premiums) | `deductions_revenu_global` | `impot_revenu.deductions.globales` | 2007-01-01 |
| 61-II, 63, 65 | Property gains (profit, forfait, exemptions, 20 % rate) | `plus_value_immobiliere_imposable`, `impot_plus_value_immobiliere` | `impot_revenu.revenus_categoriels.patrimoine` | 2007-01-01 |
| 64-II, 64-IV | Rental net income and 20 % liberatory option | `revenu_foncier_net`, `impot_foncier_liberatoire` | `impot_revenu.revenus_categoriels.taux_et_seuils.revenus_fonciers`, `impot_revenu.deductions.globales` | 2007-01-01 (option 2025-01-01) |
| 66, 69, 73-II | Capital income and net gains (liberatory rates) | `impot_capitaux_mobiliers`, `impot_capitaux_etrangers` | `impot_revenu.revenus_categoriels.taux_et_seuils.capitaux_mobiliers`, `impot_revenu.revenus_categoriels.patrimoine` | 2007-01-01 (non-listed 2010; foreign capital 2008) |
| 160 bis | Rental withholding (10 %/15 %, exemption threshold 40,000 DH in 2025–2026 and 60,000 DH from 2027) applied to aggregate rents | `retenue_fonciere` | `impot_revenu.revenus_categoriels.taux_et_seuils.revenus_fonciers` | 2025-01-01 |

The figures, for reference:

- **Scale, 2007–2008 (art. 73-I, LF 2007):** 0 % up to 24 000 DH, then 15 %
  (24 001–30 000), 25 % (30 001–45 000), 35 % (45 001–60 000), 40 %
  (60 001–120 000), 42 % above.
- **Scale, 2009 (art. 73-I, LF 2009):** 0 % up to 28 000 DH, then 12 %
  (28 001–40 000), 24 % (40 001–50 000), 34 % (50 001–60 000), 38 %
  (60 001–150 000), 40 % above.
- **Scale, 2010–2024 (art. 73-I, LF 2010):** 0 % up to 30 000 DH, then 10 %
  (30 001–50 000), 20 % (50 001–60 000), 30 % (60 001–80 000), 34 %
  (80 001–180 000), 38 % above.
- **Scale, 2025–2026 (art. 73-I, LF 2025):** 0 % up to 40 000 DH, then 10 %
  (40 001–60 000), 20 % (60 001–80 000), 30 % (80 001–100 000), 34 %
  (100 001–180 000), 37 % above.
- **Scale, 2027 (art. 247-XXXXVII, LF 2027):** 0 % up to 60 000 DH, then 10 %
  (60 001–80 000), 20 % (80 001–100 000), 34 % (100 001–180 000), 37 % above.
- **Scale, 2028 (art. 247-XXXXVII, LF 2027):** 0 % up to 60 000 DH, then 10 %
  (60 001–100 000), 25 % (100 001–200 000), 37 % above.
- **Scale, 2029 (art. 247-XXXXVII, LF 2027):** 0 % up to 60 000 DH, then 10 %
  (60 001–130 000), 20 % (130 001–200 000), 35 % above.
- **Scale, 2030 (art. 247-XXXXVII, LF 2027):** 0 % up to 60 000 DH, then 10 %
  (60 001–150 000), 20 % (150 001–200 000), 30 % above.
- **Scale, from 2031 (art. 73-I modified, LF 2027):** 0 % up to 60 000 DH, then
  10 % (60 001–150 000), 20 % (150 001–500 000), 30 % above.
- **Professional expenses (art. 59):** 17 % capped at 24 000 DH in 2007–2008;
  20 % capped at 28 000 DH in 2009; 20 % of gross taxable pay before social
  contributions, capped at 30 000 DH, from 2010 to 2022; 35 % up to 78 000 DH
  and 25 % above, capped at 35 000 DH, from 2023 to 2026 (the 78 000 DH
  threshold is a switch, not a progressive band: 78 001 DH moves the whole
  forfait to 25 %); flat 45 %, capped at 35 000 DH, from 2027 (LF 2027 art.
  59-I-A: the 25 % general rate of 2023–2026 is removed and the special
  forfait of art. 59-I-B is abrogated).
- **Family charges (art. 74):** 180 DH per dependent in 2007–2008 (1 080 DH
  maximum), 360 DH from 2009 to 2024, 500 DH in 2025, 600 DH in 2026 and
  700 DH from 2027, at most 6 dependents (2 160 DH maximum to 2024, 3 000 DH
  in 2025, 3 600 DH in 2026, 4 200 DH from 2027).

`birth` and `age` are also available: they are factual demographics, not
legislation, and carry no legal reference. Moroccan age-based provisions will
build on them.

## What is modelled — Code du travail

The statutory payroll items on the `Person` entity, for **monthly** periods
from July 2004 (paid-leave accrual is annual; notice periods from January
2005):

```
salaire_de_base × taux d'ancienneté                   (arts. 350, 353)
    = prime_anciennete_legale
anciennete_annees = mois depuis date_embauche / 12
                  + periodes_assimilees_anciennete_annees    (arts. 351, 352)
assiette (art. 202) / 191 h (ou 208 h en agriculture) × heures × (1 + majoration)
    = remuneration_heures_supplementaires                (arts. 201, 202, 238)
salaire_brut_global = salaire_de_base + prime_anciennete_legale
                   + remuneration_heures_supplementaires
                   + avantages_en_nature + indemnite_frais_professionnels
heures (art. 53) × max(salaire_moyen_52_semaines, minimum légal proraté)
    / heures mensuelles (191 ou 208)
    = indemnite_licenciement_legale                      (arts. 52–58)
durée de préavis × salaire_brut_global                   (arts. 43, 51, décret 2-04-469)
    = indemnite_preavis
1,5 mois × années (fraction comptée) × salaire, plafonné à 36 mois
    = dommages_interets_licenciement_abusif              (art. 41)
salaire_brut_global >= smig_horaire × heures proratées
    = salaire_conforme_smig                              (arts. 356, 358)
jours acquis = 1,5 (ou 2) × 12 + 1,5 × périodes de 5 ans, ≤ 30
    = conges_jours_acquis                                (arts. 231, 232)
jours pris × assiette / 26 = indemnite_conges_payes      (arts. 238, 249, 250)
```

| Labour Code article | Provision | Variables | Parameters | From |
|---|---|---|---|---|
| 350, 353 | Seniority bonus and its base | `prime_anciennete_legale`, `salaire_de_base` (input) | `marche_travail.prime_anciennete` | 2004-07-01 |
| 351, 352 | Seniority reconstruction from hire date and assimilated periods | `anciennete_annees` (formula or input), `date_embauche`, `periodes_assimilees_anciennete_annees` | — | 2004-07-01 |
| 52–53, 55–57 | Severance after six months, 96/144/192/240 hours per year, 52-week average approximated by 12 months, article 57 base, statutory minimum floor | `indemnite_licenciement_legale`, `assiette_indemnite_licenciement`, `salaire_moyen_52_semaines`, `licenciement_sans_faute` (inputs) | `marche_travail.rupture_contrat.indemnite_licenciement` | 2004-07-01 |
| 58 | 100 % severance increase for staff delegates and union representatives during their mandate | `representant_salaries_en_mandat` (input), `indemnite_licenciement_legale` | `marche_travail.rupture_contrat.indemnite_licenciement.majoration_representant_salaries` | 2004-07-01 |
| 41, 60, 61 | Abusive-dismissal damages (1.5 months per year/fraction, 36-month cap), retirement exclusion, gross-misconduct exclusion | `dommages_interets_licenciement_abusif`, `licenciement_abusif`, `exclusion_article_60`, `droit_pension_vieillesse_art526`, `regime_plus_favorable_art60` | `marche_travail.rupture_contrat.dommages_interets` | 2004-07-01 |
| 43, 51 ; décret 2-04-469 | Notice indemnity and notice periods (8 days to 3 months) | `indemnite_preavis`, `salarie_cadre`, `preavis_respecte` (inputs) | `marche_travail.rupture_contrat.preavis` | 2005-01-01 |
| 59 | Loss-of-employment allowance (not quantified by the Code; served by the CNSS IPE under loi 03-14) | `eligible_ipe`, `indemnite_perte_emploi_mensuelle` in [`indemnite-perte-emploi.md`](indemnite-perte-emploi.md) | `indemnite_perte_emploi` | 2014-12-01 |
| 356–358 | SMIG floor, compliance check and part-time prorating | `salaire_conforme_smig`, `heures_travail_mensuelles` | `marche_travail.smig` | 2004-07-01 |
| 356–358 | SMAG floor, compliance check and part-time prorating (daily cash wage, benefits in kind excluded; 26-day monthly reference) | `salaire_conforme_smag`, `secteur_agricole`, `jours_travail_mensuels` | `marche_travail.smag` | 2004-07-01 |
| 196–202 | Overtime increases by band (including agricultural bands), article 202 base, 191 h/208 h divisor | `heures_supplementaires_*`, `taux_horaire_heures_supplementaires`, `majoration_heures_supplementaires`, `remuneration_heures_supplementaires`, `assiette_heures_supplementaires` (input) | `marche_travail.temps_travail.heures_supplementaires` | 2004-07-01 |
| Décret 2-04-570, art. 2 | Annual overtime cap (80 h or 100 h with delegates) enforced on retained hours from 2005-01-01 and reported; no cap enforced before 2005 | `heures_supplementaires_annuelles`, `heures_supplementaires_excedees`, `heures_supplementaires_retenues`, `heures_supplementaires_conformes`, `accord_delegues_heures_supplementaires` (input) | `marche_travail.temps_travail.heures_supplementaires` | 2005-01-01 |
| 231, 232, 238, 249–252, 254 | Paid-leave accrual, five-year increase, 30-day cap, days taken, leave indemnity and end-of-contract balance | `conges_jours_acquis`, `jours_conges_pris`, `jours_conges_pris_annee`, `conges_jours_restants`, `assiette_indemnite_conges_payes`, `indemnite_conges_payes`, `indemnite_conges_payes_solde_contrat`, `fin_contrat`, `date_embauche` and `birth` (inputs) | `marche_travail.temps_travail.conge_paye` | 2004-07-01 |

The bonus, overtime pay, benefits in kind and the expense allowance are
included in `salaire_brut_global` unless the caller supplies that variable
directly. Severance uses the average of the 12 prior months (approximating
the 52 weeks of article 55) on the article 57 base, floored at the prorated
legal minimum; notice, damages, representation, retirement and gross-misconduct
rules follow articles 41, 51, 58, 60 and 61. See
[`code-travail.md`](code-travail.md) for the rates, tables and limitations.

## What is modelled — TVA

The VAT declaration of an enterprise, on the `Company` entity, for **monthly**
periods (CGI article 112):

```
chiffre_affaires × taux par taux déclaré        (art. 98, 99, 247-XXXXI)
    + tva_collectee_article100
    = tva_collectee_totale
(tva_deductible_charges + tva_deductible_immobilisations)
    × prorata_deduction_calcule de l'année précédente
      (ou prorata_deduction manuel si aucun chiffre d'affaires détaillé)
                                                (art. 101, 104)
    = tva_deductible_autorisee
tva_collectee_totale
    − (tva_deductible_autorisee + credit_tva_anterieur)
    = tva_nette_a_payer / credit_tva_a_reporter  (floored at 0)
```

### Dated rates, not a flat triple

| Period | General rates | Legal basis |
|---|---|---|
| 2004-01-01 → 2023-12-31 | 20 % · 14 % · 10 % · 7 % | Loi n° 30-85, then CGI arts. 98–99 (loi n° 43-06) |
| 2024-01-01 → 2026-12-31 | 20 % · 10 % | CGI art. 99 rewritten by loi de finances n° 55-23; art. 98 abrogated |

The four-rate structure ends on **1 January 2024**, not in 2026: the 2024
finance law rewrites article 99 as `A) 20 %` / `B) 10 %` and abrogates article
98. The 7 % and 14 % parameters therefore stay declared (so 2004–2023 can be
simulated) but carry `en_vigueur = 0` from 2024-01-01, and a chiffre d'affaires
declared on those brackets is reported separately in
`chiffre_affaires_taux_abroge` instead of being taxed at an abrogated rate.

### Article 100 specific rates

The model also computes the Article 100 taxes for quantities that the caller
has already classified under that article. It uses hectolitres for wines and
alcoholic beverages sold otherwise than for consumption on the premises, and
grams of gold/platinum or silver contained in the relevant articles. The amount is included in
`tva_collectee_totale`.

| Effective period | Wine/alcohol | Gold/platinum | Silver |
|---|---:|---:|---:|
| 2007-01-01 → 2010-12-31 | 100 DH/hl | 4 DH/g | 0.05 DH/g |
| 2011-01-01 → 2019-12-31 | 100 DH/hl | 5 DH/g | 0.10 DH/g |
| From 2020-01-01 | Article 100 repealed | Article 100 repealed | Article 100 repealed |

The exact rate periods and amendment quotes are available from
`openfisca_morocco.tva.article100`. `quantites_article100_hors_periode` flags
non-zero quantities before 2007 or from 2020 onward. The catalog does not
reconstruct the pre-CGI regime or decide how a transaction is taxed after the
2020 repeal; use the law in force for that transaction.

### Transitional rates, 2024–2026

Article 247-XXXXI gives seven operation categories their own glide path. They
are selected by the `tva_operation_transitoire` input, and they are *not*
general rates:

| Operation (`tva_operation_transitoire`) | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| `electricite` | 16 % | 18 % | 20 % |
| `compteur_electricite` | 11 % | 15 % | 20 % |
| `electricite_renouvelable` | 12 % | 10 % | 10 % |
| `sucre` | 8 % | 9 % | 10 % |
| `transport_hors_urbain_et_routier` | 16 % | 18 % | 20 % |
| `transport_urbain_et_routier` | 13 % | 12 % | 10 % |
| `courtier_assurances` | 12 % | 10 % | 10 % |

Water and sanitation have no glide path: 10 % from 1 January 2024
(art. 247-XXXXI-A). Before 2024 no transitional rate exists, and
`tva_taux_transitoire` returns 0 rather than an invented value.

### What the TVA module does not do

It does **not** choose an exemption or rate from an arbitrary product
description. Quote-backed Article 91, Article 92 and Article 99 catalogs are
available for the consolidated editions 2007, 2010, 2014, 2018, 2021, 2024 and
2026. Each entry must be requested by its exact edition year and item ID. The
returned quote, rate or exemption treatment, item ID and source path let a
caller inspect the clause. The catalogs do not classify a transaction.

Both exemption catalogs are itemized. Article 91 and 92 expose two levels: the
article-level context and numbered clauses (`list_article_91_items`,
`list_article_92_items`), and the nested bullets and letters printed beneath a
clause (`list_article_91_subitems`, `list_article_92_subitems`). Each sub-item
names the clause it sits under through `parent_item_id`, so a leaf is addressed
directly instead of being flattened into a parent quotation. Article 99 exposes
its `billable_leaf` rows the same way through `list_article_99_subitems`. A
clause the consolidated text prints as `(abrogé)` is retained with
`is_abrogated` true rather than dropped.

`aggregate_article_99_turnover` maps caller-selected exact Article 99 item IDs
to summed taxable bases by rate. It does not take product descriptions as
input. Items that cite a separate Article 247 transitional schedule are
rejected so their turnover can be entered through `tva_operation_transitoire`.

Article 91 entries preserve exemptions without a right to deduct, while
Article 92 entries preserve exemptions with a right to deduct. The annual
`prorata_deduction_calcule` uses turnover categories entered explicitly by the
caller: taxable turnover plus Article 92 and Article 94 turnover in the
numerator; those amounts plus Article 91 and out-of-scope turnover in the
denominator. The year N result applies to monthly deductions in year N+1. If
the previous year has no positive declared turnover total, the existing
monthly `prorata_deduction` input is used. See [`tva-prorata.md`](tva-prorata.md)
for the input list and limitations.

The prorata inputs describe turnover categories; they do not infer a category
from Article 91/92 catalog entries or transaction descriptions. The model does
not implement the capital-goods regularization required by Article 104-II.

The CGI Article 99 catalog has **no 2004 edition**. Article 91 and 92 remain
snapshot-only: their rows carry no effective dates, so an edition year must
never be read as a validity period. A separate pre-CGI Article 15 catalog below
records the lists as of 1 January 2004 and 1 January 2005; it is not part of
Article 99 or the 2006 LAR Article 101 snapshot.

Article 99 rows **do** carry effective dates, but only where a primary source
names the instrument. Each row exposes `effective_attribution`: a rate segment
whose start and end are dated independently. A boundary is either `proven`
(amending instrument, artifact, SHA-256 and a verbatim quote) or `bracketed`
with a machine-readable reason and no date at all. 299 of the 420 rows
(71.2 %) are fully proven; the other 121 cannot be priced on a specific day and
a date query refuses them rather than guessing.

To enumerate the documented clauses for an exact snapshot, then retrieve one
item directly:

```python
from datetime import date
from decimal import Decimal

from openfisca_morocco.tva.article99 import (
    aggregate_article_99_turnover,
    get_article_99_item,
    list_article_99_items,
)

items = list_article_99_items(2024)
print([(item.item_id, item.rate) for item in items])
item = get_article_99_item(2024, "2024-art99-general-20pct")
print(item.rate)  # "20%"
print(item.quote)  # verbatim clause from the 2024 edition
print(item.corpus_file)  # source text path in the consolidated legal corpus
print(item.source_endnote_labels)  # tuple of catalog labels, or None
print(item.amendment_citations[0].law)  # cited finance law, when available
print(item.amendment_citations[0].amending_law_corpus_file)

# The dated segment this row belongs to.
attribution = item.effective_attribution
print(attribution.status)  # "proven" or "bracketed"
print(attribution.valid_from, attribution.valid_to)  # valid_to is exclusive
print(attribution.covers(date(2024, 6, 1)))

turnover_by_rate = aggregate_article_99_turnover(
    2024,
    {
        "2024-art99-general-20pct": Decimal("1000"),
        "2024-art99-10pct-001": Decimal("500"),
    },
)
print(dict(turnover_by_rate))  # 20%: 1000 MAD; 10%: 500 MAD

# With on_date, an item whose effective dates are not proven raises
# Article99UndatedItemError; the general 20 % item above is bracketed.
```

Article 91 and 92 have separate exact-snapshot lookups:

```python
from openfisca_morocco.tva.article91_92 import (
    get_article_92_item,
    get_article_92_subitem,
    list_article_91_items,
    list_article_92_subitems,
)

exemptions_without_deduction = list_article_91_items(2026)
export = get_article_92_item(2026, "2026-art92-clause-001")
print(export.right_to_deduct)  # True
print(export.quote)  # source quotation for the clause itself

leaves = list_article_92_subitems(2007)
leaf = get_article_92_subitem(2007, "2007-art92-clause-005-sub-1")
print(leaf.parent_item_id)  # the clause the bullet sits under
print(leaf.nesting_depth)  # 1 for a bullet directly under a clause
print(leaf.quote)  # the bullet's own text, not the parent's
```

The package-local source catalog is
`openfisca_morocco/data/tva_article91_92_catalog.json` (schema version 2). It is
a verbatim projection of the consolidated DGI CGI dataset: 606 article-level and numbered
clause rows plus 603 nested sub-item rows across the seven snapshots, each row
keeping its corpus `item_id` and quote byte-for-byte. Sub-items get a stable
ASCII ID of the form `<parent>-sub-<n>`; the corpus ID they came from is kept as
`source_item_id`. 45 of the 606 top-level rows and 11 of the 603 sub-items are
printed `(abrogé)` in their edition and are retained as `abrogated`. Snapshots
mark an edition, never a validity period, and the Articles are re-checked by
`openfisca_morocco/data/tva_article91_92_catalog.json` preserves the
projection and fails if the artifact is stale or a quote no longer matches the
corpus.

`list_article_99_items` preserves the source order and returns an immutable
tuple. The package-local catalog is
`openfisca_morocco/data/tva_article99_catalog.json`.
It retains source quotes and provenance but omits the source's one-day
`as_of`, `valid_from` and `valid_to` snapshot markers, which are not validity
periods. Real dates live only inside `effective_attribution`, never on the
snapshot row. When the source quote or parent qualification contains a
verifiable endnote marker, the returned `amendment_citations` includes the named
law/article, citation scope, pinned source hashes, and the amending-law excerpt.
Page-footer notes with ambiguous item association are not linked by proximity.
A clause that the corpus splits into several `billable_leaf` rows is exposed
through `list_article_99_subitems`; a sub-item has no date of its own and
returns its parent's `effective_attribution` object rather than a copy.
`conditions` are projected verbatim from the corpus, including the six
`exclusion` qualifiers that narrow a listed clause.
The catalog is stored in `openfisca_morocco/data/tva_article99_catalog.json` and
fails when the packaged artifact is stale.

### Historical Loi 30-85 Article 15 snapshots

The package also provides distinct Article 15 lists from the former TVA law,
Loi n° 30-85, as of **1 January 2004** and **1 January 2005**. The API preserves
the catalog's 40 and 41 source-ordered quoted items, rates, deduction flags,
conditions, item IDs, source paths, and available endnote and Gazette
amendment citations. These are point-in-time lists; the dates do not imply
continuous validity before, between, or after the snapshots. The API does not
classify products from descriptions or decide which rate applies to a
transaction.

The 2002 DGI compilation used as the baseline is available in this project as
a text-layer transcription from a Scribd-hosted copy, not as locally pinned
DGI or SGG PDF bytes. The 2004 and 2005 amendment excerpts are transcribed from
locally pinned Official Gazette scans and visually checked. The source catalog
records a review of the 2003 Finance Law amendment list and the DGI 2014
reference table; neither identifies an additional non-finance Article 15
amendment. Because the project does not contain the complete 2002–2005 Gazette
run, this search cannot establish an exhaustive negative. The catalog exposes
the reviewed sources and their limitations for callers.

```python
from openfisca_morocco.tva.article15 import (
    get_article_15_item,
    get_article_15_snapshot,
    list_article_15_items,
)

snapshot = get_article_15_snapshot(2005)
print(snapshot.as_of)  # "2005-01-01", a snapshot date
print(len(list_article_15_items(2005)))  # 41
item = get_article_15_item(2005, "2005-art15-10pct-deduct-007")
print(item.article, item.rate, item.quote)  # Article 15, not Article 99
print(item.amendment_citations[0].source_url)
```

The package-local catalog is
`openfisca_morocco/data/tva_article15_catalog.json`. It retains the source
chain audit and acquisition caveats alongside the quoted lists.

The Article 15 lists document two historical snapshots but do not provide a
continuous history. The absence of continuous validity and the other corpus
gaps are recorded in the now-closed issue
[#6](https://github.com/openfisca/openfisca-morocco/issues/6) and in
the consolidated legal corpus.

### Separate 2006 LAR Article 101 snapshot

The package also contains the complete quoted Article 101 list from the
*Livre d’Assiette et de Recouvrement 2006*. It is exposed through a separate,
fixed-snapshot API and is never included in the CGI Article 99 catalog. The
LAR states in Article 212 that its provisions apply from 1 January 2006, and
Article 213 repeals Loi n° 30-85. This remains a distinct source from the 2004
and 2005 Article 15 snapshots and does not establish continuous item validity.

The snapshot contains 38 items: 14 at 7%, 16 at 10%, and 8 at 14%. It retains
the verbatim quotes, Article 101 rate headings, item conditions, deduction
treatment, corpus path, source PDF and extracted-text SHA-256 hashes, source
and retrieval URLs, and the Article 212/213 citations. The retrieval note
states that the local mirror is incomplete at the tail (235 of 241 printed
folios), while the complete Article 101 pages 95–98 were visually checked and
the DGI-hosted edition was also checked. The package does not claim that the
mirror bytes are identical to the DGI-hosted PDF.

The same snapshot now names a live primary source: Bulletin officiel n° 5382
bis (27 kaada 1426 / 29 December 2005), which promulgated loi de finances
n° 35-05. Fetched on 2026-11-14 from
`https://www.sgg.gov.ma/BO/bo_fr/2005/BO_5382-bis_fr.pdf`, the served PDF is
byte-identical to the corpus copy, so the Article 101 wording is checkable
against the enacting text. That comparison also confirms the item list: 37 of
38 rows match the bulletin OCR at 95% token coverage or better, and the last
differs only by `rebia`/`rabii`.

One naming hazard is recorded in the artifact: the 2006 text numbers the TVA
rate articles 99 (base by prior agreement), 100 (20% normal rate), 101
(reduced rates) and 102 (specific rates), whereas the 2007 and later editions
number the same four articles 97, 98, 99 and 100. A 2006 "Article 100" is
therefore *not* the specific-rate article exposed by `openfisca_morocco.tva.article100`.

```python
from openfisca_morocco.tva.article101 import (
    get_lar_2006_article_101_item,
    get_lar_2006_article_101_snapshot,
    list_lar_2006_article_101_items,
)

snapshot = get_lar_2006_article_101_snapshot()
print(snapshot.effective_from)  # "2006-01-01", cited to LAR article 212
print(snapshot.source_pdf_sha256)
print(len(list_lar_2006_article_101_items()))  # 38
print(snapshot.corroborating_source.url)  # live Bulletin officiel PDF
print(snapshot.corroborating_source.article_numbering_note)
item = get_lar_2006_article_101_item("2006-art101-7pct-001")
print(item.article, item.rate, item.quote)  # Article 101, not CGI Article 99
```

The package-local source artifact is
`openfisca_morocco/data/tva_lar_2006_article101.json`.

For a transaction already assigned to an Article 100 category, the monthly
calculation accepts physical quantities directly:

```python
from datetime import date

from openfisca_morocco.tva.article100 import calculate_article_100_tax

tax = calculate_article_100_tax(date(2011, 1, 1), gold_platinum_g=3, silver_g=10)
print(tax)  # Decimal('16.00')
```

The OpenFisca variables are `volume_vins_boissons_alcoolisees_article100`,
`grammes_or_platine_article100`, and `grammes_argent_article100`. These inputs
should only contain quantities the caller has determined fall under Article
100. The total declaration includes their calculated tax for the verified
2007–2019 period.

## What is modelled — local taxes

The four taxes of the loi n° 47-06, for **annual** periods from 1 January
2008: the taxe d'habitation (TH), the taxe de services communaux (TSC) and the
taxe professionnelle (TP) on the `Household` and `Company` entities, and the
taxe sur les terrains urbains non bâtis (TUB) on the `Household` entity. Before
2008 (loi n° 47-06 arts. 176-I, 177 and 178-I, which abrogated the earlier texts
from 1 January 2008 while keeping them applicable to earlier periods), the same
variables compute the taxe urbaine (loi n° 37-89, 1990–2007), the taxe
d'édilité (loi n° 30-89 arts. 26–29, 1990–2007), the impôt des patentes (dahir
n° 1-61-442, rates 1976–2007, droit minimum dated 1964) and the pre-2008 TUB
(loi n° 30-89 arts. 86–93, 1992–2007). The two indirect local taxes —
`taxe_debits_boissons` and `taxe_sejour` on `Company` — also run from 1990
(loi n° 30-89 arts. 49–54 and 119–125; the taxe de séjour's 1990 annual
exercise is zero because it entered into force on 6 June 1990).

The law fixes the rates, scales, floors and franchises throughout Morocco; the
communes only value the property and delimit their urban perimeter. The package
therefore encodes the national framework with its dates and takes the local
elements as inputs:

```
valeur_locative (input, commune valuation)                (arts. 8, 23, 32)
    × (1 − 75 % for the main residence)                    (art. 24)
    → TH marginal scale                                   (art. 27)
    → Tanger half-reduction, 5-year new-build exemption    (arts. 22-I-B, 22-II)
    → 0 below the franchise                               (art. 28)

valeur_locative (same base, exemptions included)          (art. 35)
    × 10.50 % or 6.50 %                                   (art. 36)

valeur_locative_professionnelle × class rate              (art. 9-I)
    → at least the minimum when paid in advance           (arts. 9-II, 10-I-2°-b)
    → 0 below the franchise                               (art. 10-II)

superficie_terrain_urbain_non_bati (m², rounded up)       (art. 43)
    × taux_communal_tub (commune deliberation, legal range) (art. 45)
    → 0 below the franchise                               (art. 45)
```

| 47-06 article | Provision | Variables | Parameters | From |
|---|---|---|---|---|
| 23, 32 | Valeur locative set by the commune | `valeur_locative_logement` (input) | — | 2008-01-01 |
| 24 | 75 % abatement for the main residence | `habitation_principale` (input) | `fiscalite_locale.taxe_habitation.abattement_residence_principale` | 2008-01-01 |
| 27 | Marginal TH scale (0 / 10 / 20 / 30 %) | `taxe_habitation` | `fiscalite_locale.taxe_habitation.bareme` | 2008-01-01 |
| 28 | TH franchise (100 DH, then 200 DH in 2021) | `taxe_habitation` | `fiscalite_locale.taxe_habitation.franchise` | 2008-01-01 |
| 22-I-B | Half-reduction in the ex-province of Tanger | `immeuble_ex_province_tanger` (input) | `fiscalite_locale.taxe_habitation.reduction_ex_province_tanger` | 2008-01-01 |
| 22-II | Five-year exemption of new main residences | `annees_depuis_achevement_construction` (input) | `fiscalite_locale.taxe_habitation.duree_exoneration_construction_neuve` | 2008-01-01 |
| 35, 36 | TSC base and rates (10.50 % / 6.50 %) | `taxe_services_communaux`, `bien_situe_zone_peripherique` (input) | `fiscalite_locale.taxe_services_communaux.taux_urbain`, `taux_peripherie` | 2008-01-01 |
| 8 | Professional valeur locative | `valeur_locative_professionnelle` (input) | — | 2008-01-01 |
| 5 | Activity class (annexed nomenclature) | `classe_taxe_professionnelle` (input) | — | 2008-01-01 |
| 9-I | TP rates (C3 10 %, C2 20 %, C1 30 %) | `taxe_professionnelle` | `fiscalite_locale.taxe_professionnelle.taux_classe_3`, `taux_classe_2`, `taux_classe_1` | 2008-01-01 |
| 9-II | Minimum due on advance payment | `paiement_anticipe_taxe_professionnelle`, `commune_avec_perimetre_urbain` (inputs) | `taxe_professionnelle.minimum_*` | 2008-01-01 |
| 10-II | TP franchise (100 DH, then 200 DH in 2021) | `taxe_professionnelle` | `fiscalite_locale.taxe_professionnelle.franchise` | 2008-01-01 |
| 39 | TUB scope: unbuilt urban land; the taxable surface is an input | `superficie_terrain_urbain_non_bati` (input) | — | 2008-01-01 |
| 43 | TUB base: whole square metres | `taxe_terrains_urbains_non_batis` | — | 2008-01-01 |
| 45 | TUB commune tariff within the legal bounds | `zone_tub`, `taux_communal_tub` (inputs), `taux_tub_legal_minimum`, `taux_tub_legal_maximum`, `taux_communal_tub_dans_intervalle_legal` | `fiscalite_locale.taxe_terrains_urbains_non_batis.tarif_communal`, `franchise` | 2008-01-01 |
| 37-89 art. 12, 13 | Pre-2008 taxe urbaine: 75 % abatement, 7-bracket marginal scale (0/10/16/20/24/28/30 %) | `taxe_habitation` | `fiscalite_locale.taxe_habitation.bareme_taxe_urbaine`, `abattement_residence_principale` | 1990-01-01 |
| 37-89 art. 4, 13 | Pre-2008 five-year new-construction exemption; cotisations < 10 DH not collected | `annees_depuis_achevement_construction` (input), `immeuble_ex_province_tanger` (input) | `fiscalite_locale.taxe_habitation.duree_exoneration_construction_neuve`, `reduction_ex_province_tanger`, `franchise` | 1990-01-01 |
| 30-89 arts. 26–28 | Pre-2008 taxe d'édilité: only properties temporarily exempt from taxe urbaine, rates 10 % / 6 % | `taxe_services_communaux`, `annees_depuis_achevement_construction` (input), `bien_situe_zone_peripherique` (input) | `fiscalite_locale.taxe_services_communaux.taux_urbain`, `taux_peripherie` | 1990-01-01 |
| 1-61-442 art. 5 | Pre-2008 patente rates by Tableau A/B class (30 % to 5 %) | `classe_patente` (input), `taxe_professionnelle` | `patente.taux.*` | 1976-01-01 |
| 1-61-442 arts. 9, 9 bis, 10-II-3° | Pre-2008 droit minimum by class and commune size; < 10 DH not collected; 7th-class physical persons exempt | `categorie_commune_patente`, `patente_personne_physique_7e_classe` (inputs), `taxe_professionnelle` | `patente.droit_minimum.*`, `fiscalite_locale.patente.seuil_non_recouvrement` | 1976-01-01 (parameter dates 1964-01-01) |
| 30-89 arts. 86–93 | Pre-2008 TUB: raw m² × communal tariff (max 2/4 DH), 200 DH inclusive franchise | `taxe_terrains_urbains_non_batis`, `taux_tub_legal_minimum`, `taux_tub_legal_maximum`, `taux_communal_tub_dans_intervalle_legal` | `fiscalite_locale.taxe_terrains_urbains_non_batis.tarif_communal`, `franchise` | 1992-01-01 |
| 30-89 arts. 49–54 | Pre-2008 taxe sur les débits de boissons: base recettes brutes, max 10 %, no statutory minimum | `taxe_debits_boissons`, `recettes_boissons_hors_tva`, `taux_communal_debits_boissons` (inputs) | `fiscalite_locale.taxe_debits_boissons.taux_minimum`, `taux_maximum` | 1990-01-01 |
| 30-89 arts. 119–125 | Pre-2008 taxe de séjour: maximum tariffs, no minimum, 10 % nightly-price cap for luxe/5★, children < 10 exempt, motel in 3★ class | `taxe_sejour`, `taux_communal_sejour`, `prix_nuitee_par_personne`, `nuitees_enfants_moins_10_ans`, `categorie_etablissement_sejour` (inputs) | `taxe_sejour.tarif_communal.*` | 1990-06-06 (1991 first annual exercise) |

The commune-rate gap is explicit: no commune rate, no sample valeur locative
and no reference commune is embedded. See
[`taxes-locales.md`](taxes-locales.md) for the tables, the worked DGI examples
and what is not modelled.

## Provenance

Every modelled figure is traceable to a published text, and every input variable
names the article it comes from.

| Piece | Source |
|---|---|
| Code Général des Impôts (arts. 1–248) | Loi n° 43-06, Dahir n° 1-06-232 of 31 December 2006, *Bulletin Officiel* n° 5487 bis of 31 December 2006, pp. 4153–4210 |
| Art. 73-I scale in force in 2025–2026 | Loi de finances n° 60-24 for the 2025 budget year, Dahir n° 1-24-65 of 13 December 2024, *Bulletin Officiel* n° 7362 bis of 19 December 2024 |
| IR scales, professional expenses and family deduction from 2027 | Loi de finances n° 60-26 pour l'année budgétaire 2027 (dahir n° 1-26-95), art. 7-I, 7-IV-11°, 13° et 14°, *Bulletin Officiel* n° 7568 bis of 11 December 2026 (Arabic text), pp. 9541, 9544–9545, 9554–9555 and 9566: 2027–2030 transitional schedules (art. 247-XXXXVII), 2031 target schedule (art. 73-I), 45 % professional expenses and 700 DH family deduction |
| Art. 73-I scale for 2010–2024 | Loi de finances n° 48-09 for the 2010 budget year, *Bulletin Officiel* n° 5800 bis of 31 December 2009; the same scale appears in the 2010, 2014, 2018, 2021 and 2024 consolidated CGI editions |
| Arts. 59 and 74 figures | CGI arts. 59 and 74, read in the 2010, 2014, 2018, 2021 and 2024 consolidated editions and in Lois de finances n° 40-08 (BO n° 5695 bis), n° 48-09 (BO n° 5800 bis), n° 50-22 (BO n° 7154 bis), n° 60-24 (BO n° 7362 bis), n° 50-25 (BO n° 7465 bis) and n° 60-26 (BO n° 7568 bis, 2027–2030 and 2031 schedules, 45 % professional expenses, 700 DH family deduction) |
| TVA rates 2004–2026 | Consolidated finance-law dataset (`tva_rate_history.json`), where every rate carries a literal quote from the finance-law text layer; cross-checked by `openfisca_morocco/tests/test_tva_taux.py` |
| Article 99 catalog entries | Consolidated snapshots in `tva_article_lists.json`; the package artifact preserves each selected item's quote, rate, ID and corpus path for snapshots 2007, 2010, 2014, 2018, 2021, 2024 and 2026. It has no CGI Article 99 edition for 2004. Effective dates are derived per boundary from the seven consolidated editions and the fifteen finance-law transcriptions, and each dated boundary names its instrument, artifact, SHA-256 and verbatim quote. |
| Articles 91 and 92 exemption entries | Consolidated snapshots from the same parsed source catalog for 2007, 2010, 2014, 2018, 2021, 2024 and 2026; 606 article-level and numbered-clause rows plus 603 nested sub-item rows retain their quotes, deduction treatment and printed `(abrogé)` status. Snapshots do not establish continuous validity. |
| Article 100 specific rates | Five source-backed rate periods from the same catalog, with the 2011 metal-rate amendment and 2020 repeal cited. The model applies the per-unit rates only for 2007–2019 and flags non-zero quantity inputs outside that coverage. |
| Historical Loi 30-85 Article 15 | `historical_article15_2004_2005` in the same corpus dataset; the separate package artifact preserves the 2004/2005 snapshot items, quotes, conditions, available amendment citations and reviewed source-chain evidence. The available-source review found no additional non-finance amendment, but the 2002 DGI baseline PDF is not pinned and the incomplete Gazette run prevents an exhaustive negative. |
| 2006 LAR Article 101 snapshot | `historical_2006_article101` in the same corpus dataset; the separate package artifact retains all 38 quotes, conditions, deduction flags, PDF and text hashes, source URLs, checked pages, and LAR Articles 212/213 citations. It remains a separate 2006 source and does not extend the Article 99 catalog. |
| TVA declaration arithmetic | CGI arts. 98, 99, 101, 104 and 247-XXXXI as encoded in the validated Catala model `laws/ma_tax_law/catala/cgi_tva.catala_fr` and its test `test_tva_multi_rate_and_deductions` (257 000 / 150 000 / 107 000). Article 100 is separately checked against its historical consolidated text and amendment citations. |
| Annual TVA prorata | CGI art. 104-I (2021 consolidated edition): taxable, Article 92 and Article 94 turnover enter the numerator; Article 91 and out-of-scope turnover are added to the denominator; the calendar-year result applies in the following year. Inputs are declared by the caller and are not classified from the catalogs. |
| Social contributions (CNSS & AMO) | Primary legal instruments and consolidated social security rates (`social_security_rates.json`) citing Dahir 1-59-148 (art. 20, 85), Décrets 2-60-312, 1008-65, 2-72-543 and 2-78-623 (family-allowance rate history), Dahir 1-72-184, Décret 2-01-2723, Loi 03-14, Décret 2-73-633 / 2-86-820, Loi 65-00 (arts. 106, 107, 112, 113, 147) et Décrets 2-05-734 / 2-05-735 / 2-07-233 / 2-11-464 / 2-14-707 |
| Allocations familiales (CNSS) | Dahir portant loi n° 1-72-184 (articles 40 et 41 ; article 40 modifié par la Loi n° 17-02, dahir n° 1-04-127, BO n° 5266 p. 2057/PDF p. 7 et BO arabe n° 5263 p. 3878, puis par la Loi n° 03-14, BO n° 6292 du 18 septembre 2014), Décret n° 2-72-541 art. 6 (BO n° 3140 du 3 janvier 1973, p. 59) et art. 8 (rédaction du décret n° 2-82-667, BO n° 3670 du 2 mars 1983, dispense de salaire pour les pensionnés), Loi n° 07-92 arts. 2 et 21 (BO n° 4225 du 20 octobre 1993, p. 560, PDF p. 8), Décret n° 2-96-319 (BO n° 4418 du 3 octobre 1996, p. 635, PDF p. 69), Décrets n° 2-63-426 (16 DH et 80 DH en 1963), n° 1007-65 (24 DH au 1er janvier 1966), n° 2-78-622, n° 2-79-691 modifié (dont n° 2-87-745, n° 2-91-51, n° 2-94-529, n° 2-96-808 et n° 2-01-2722, BO n° 4988 p. 159/PDF p. 11, moyenne saisonnière 1/12), Décret n° 2-08-358 art. 2 al. 1–2 (salaire d'au moins 60 % du SMIG/SMAG ; moyenne saisonnière 1/6, BO n° 5649 p. 2235/PDF p. 7) et arts. 1 à 3 (barème de 2008 : 200 DH/36 DH) modifié par les décrets n° 2-19-750 (300 DH/36 DH) et n° 2-23-715 (100 DH pour les rangs 4 à 6 depuis 2023) |
| Registration duties and conservation fees | CGI 2007 (BO n° 5487 bis) arts. 127–155 and rates from Lois 38-07 (BO n° 5591 bis), 22-12 (BO n° 6048), 115-12 (BO n° 6113 bis), 73-16 (BO n° 6577 bis), 68-17 (BO n° 6633 bis), 65-20 (BO n° 6944 bis) and 50-25 (BO n° 7465 bis); Décret n° 2-16-375 (BO n° 6484) for conservation from 2016; rate history 2.5 %/3 %/4 % built, 2.5 %/3 %/4 %/5 % vacant land, 5 %/6 % fonds de commerce, 0.5 %/1.5 %/1 %/0.5 % capital with 1,000 DH fixed duty from 2013 and 500,000 DH threshold, 1.5 % + 100 DH conservation (500 DH minimum); LF 68-17 exemptions from 2018, unverified art. 129 motives from 2021 (`point à vérifier`) |
| Local taxes (TH, TSC, TP, TUB) | Loi n° 47-06 relative à la fiscalité des collectivités territoriales, BO n° 5584 du 6 décembre 2007, arts. 5–10 (TP), 19–32 (TH), 33–38 (TSC) and 39–49 (TUB), pp. 1264–1271; amended by loi n° 07-20, BO n° 7014 du 19 août 2021, p. 1191–1193, and loi n° 14-25, BO n° 7418 du 3 juillet 2025, p. 2233; TH abatement and scale also in the DGI brochure « Taxe d'habitation et taxe de services communaux ». Pre-2008: loi n° 37-89 (BO n° 4027 du 3 janvier 1990, p. 29–30), dahir n° 1-63-339 (BO n° 2670, p. 2019), loi n° 30-89 (BO n° 4023 du 6 décembre 1989, pp. 368, 372–374), dahir n° 1-61-442 (BO n° 2566 bis), LF 1976 n° 1-75-464 (BO n° 3295 bis, p. 1546) and dahir royal n° 370-65 (BO n° 2751, p. 926). The valeur locative is set by the commune's recensement commission and the TUB tariff by a commune deliberation: both are caller inputs |
| Indirect local taxes (taxe sur les débits de boissons, taxe de séjour) | Loi n° 47-06 arts. 64–76, BO n° 5584 du 6 décembre 2007, p. 1273-1274; loi n° 07-20, BO n° 7014 du 19 août 2021, p. 1194–1197 (riads from 2021); pre-2008 loi n° 30-89 arts. 49–54 and 119–125, BO n° 4023 du 6 décembre 1989, pp. 369–370 and 374 (entry into force art. 211, pp. 378–379). The communal rate/tariff is a caller input clamped to the legal bounds; the 2007 taxe de séjour nightly-price cap uses `prix_nuitee_par_personne` |
| Monthly IR withholding | CGI arts. 73-I and 247-XXXXVII (annual barème divided by twelve) and art. 74, with the LF 2010, LF 2025 and LF 60-26 scales; monthly professional expenses and family deduction are the annual amounts divided by twelve |
| Annual IR reconciliation | CGI art. 241 bis-I (2026 consolidated edition; the enacting BO page is a *point à vérifier*): monthly salary withholding sum, credit limited to the annual tax and automatic refund of the excess; CM complement excluded and non-refundable |
| Single-client service withholding | LF n° 50-22 art. 7-I (BO n° 7154 bis p. 2154 / `#page=28` for the 80,000 DH threshold; art. 73-II-G-8° page *point à vérifier*), LF n° 60-26 art. 7-I (BO n° 7568 bis pp. 9543, 9545 and 9566 / `#page=15`, `#page=17`, `#page=38`: 100,000 DH threshold, 20 % art. 73-II-F-17°, art. 73-II-G abrogated, entry into force 2027-01-01) |
| Code du travail benefits | Loi n° 65-99, arts. 52–53 and 350–358 (BO n° 5167 (8 décembre 2003)); SMIG/SMAG décrets 2.04.421, 2.08.292, 2.11.247, 2.14.343, 2.19.424, 2.22.606, 2.23.799, 2.24.1122 (2025) and 2.25.983 (2026, BO n° 7469) |
| IR categories | CGI 2026 arts. 12, 25, 28, 30–44, 61–65, 66–69, 73, 74-II and 160 bis, read in the 2026 consolidated edition, with dated historical leaves from Lois de finances 43-06 (BO n° 5487 bis), 38-07 (BO n° 5591 bis), 48-09 (BO n° 5800 bis), 43-10 (BO n° 5904 bis), 22-12 (BO n° 6048), 115-12 (BO n° 6113 bis), 100-14 (BO n° 6320 bis), 80-18 (BO n° 6736 bis), 50-22 (BO n° 7154 bis) and 60-24 (BO n° 7362): rental net abatement, capital rates and property gains from 2007, article 28 deductions from 2007, foreign income and foreign capital income from 2008, rental withholding and the 20 % option from 2025; art. 74-II dependent eligibility, annual reconciliation/refund of salary and non-liberatory rental withholdings from 2007; single-client service withholding from 2023 (80,000 DH/30 %, 2027: 100,000 DH/20 %); professional net-réel income whenever the barème exists (2007 onward), the salary scale, professional-expense forfait and family deduction carry the LF n° 60-26 (BO n° 7568 bis) update from 2027 and the 2027 art. 160 bis threshold is 60,000 DH |
| IS and cotisation minimale | CGI 2026 arts. 9, 16, 19 and 144 read with Lois de finances 43-06 (BO n° 5487 bis), 38-07 (BO n° 5591 bis), 43-10 (BO n° 5904 bis), 115-12 (BO n° 6113 bis), 110-13 (BO n° 6217 bis), 70-15 (BO n° 6423 bis), 68-17 (BO n° 6633 bis), 80-18 (BO n° 6736 bis), 70-19 (BO n° 6838 bis), 76-21 (BO n° 7049 bis), 50-22 (BO n° 7154 bis), 55-23 (BO n° 7259 bis) and 50-25 (BO n° 7465 bis): 2007–2022 IS schedules and CM rates/minimums, 2023–2026 convergence (20 % / 35 % at 100,000,000 DH / 40 % financial), art. 16 8 % forfait with CM exclusion, 36/60-month CM start-up exemption, temporary-cessation minimum waiver, split 35 % exclusions, five-year microfinance clock and credit-imputation residuals (CM 0.25 % / 0.15 %); see [`impot-societes.md`](impot-societes.md) |
| Aide sociale directe (ASD) | Loi n° 58-23 (BO n° 7253), Décrets n° 2-23-1067 / 2-23-1068, 2-24-706 (BO n° 7321), 2-25-1064 (BO n° 7468), Loi n° 41-26 (BO n° 7523) and Décret n° 2-26-434 (BO n° 7530), with the ANSS published schedules; parameter references carry the BO number and date |
| Stamp duties and insurance contract tax | CGI 2026 arts. 249–253 and 283–284, read in the 2026 consolidated edition (BO n° 7465 bis); parameter references point to the CGI edition and the DGI pages |
| Parameter values | `metadata.reference` (title + href) on each parameter, or on each of its dated values, under `openfisca_morocco/parameters/` — enforced by `openfisca_morocco/tests/test_parameter_provenance.py` |

The corpus is the source of truth for this package: figures are taken from
the consolidated legal corpus, not from memory or from unversioned web pages. Where a
controlling text has not been captured (for example IR before 2007, pre-2019
rental withholding rates or the pre-2010 non-listed securities gains rate),
the limitation is stated below rather than guessed.

## Limitations

Stated plainly, because they determine what you may conclude from a simulation:

- **Partial IR categories (IR).** The model covers the professional regimes
  (net réel from 2007; simplified/CPU/auto-entrepreneur from 2022), article 28
  deductions from 2007, rental net income and liberatory capital rates from
  2007, property gains from 2007, and foreign income and foreign capital income
  from 2008, with the dated transitions preserved in the parameter tree; from
  2023 it also models the separate liberatory single-client service withholding
  as scalar inputs (not a per-client ledger), leaves the ordinary regime tax
  on the full turnover, and omits the art. 247-XXXVIII transitional rates. The
  regime option procedures, treaty relief and foreign tax credits are not
  modelled, so this is still not a complete IR. Several historical items remain
  unverified or deferred: the 2008 entry-into-force article (the 2008-01-01
  date is a modelling choice), pre-2019 rental withholding rates and the
  30,000 DH gross-rent exemption, the pre-2010 non-listed securities gains
  rate, the 2023–2024 dividend transitional schedule, the 2014 and 2019
  auto-entrepreneur effective dates and the 2021 CPU coefficient table
  (`point à vérifier`), and pre-2007 IGR (out of scope). The 2024 one-off
  regularisation is out of scope. LF n° 60-26 provisions other than the salary
  scale, professional expenses, family deduction, 2027 rental threshold and
  single-client threshold/rate are also not modelled, including the 50 %
  allowance of art. 247-XXXXIX, the pension amendments and the remaining
  art. 241 bis paragraphs. The 27-year age / no-studies rule of art. 74-II in
  the 2026 finding aid is not encoded (BO page *point à vérifier*), nor are
  the woman-taxpayer clause and first-day-of-next-month changes. Tracked in
  #256 (historical depth) and #257 (salary/withholding completeness).
  See [`impot-revenu-categories.md`](impot-revenu-categories.md).
- **Monthly withholding is a payroll estimate (IR).** The monthly pipeline
  applies the annual barème divided by twelve from 2007 (2007–2008, 2009,
  2010–2024, 2025–2026, 2027–2030 transitional and 2031 target scales,
  thresholds rounded to the centime), with prorated professional expenses
  (flat 45 % from 2027) and family deductions. No distinct monthly table or
  conversion rule is published in the *Bulletin officiel*; the division by
  twelve is a modelling choice. `impot_sur_le_revenu` remains the annual tax;
  the separate reconciliation outputs sum the twelve monthly withholdings plus
  the non-liberatory rental withholding, credit them up to the annual tax and
  refund the excess (art. 241 bis-I; BO page *point à vérifier*), excluding
  the CM complement and liberatory withholdings. Before 2007 the monthly
  withholding formulas (`salaire_net_imposable_mensuel` onward) raise.
  Per-payer rental disaggregation and art. 15 ter remain unmodelled (#257).
- **Code du travail approximations.** `salaire_de_base` is the caller's
  article 353 base; the 52-week severance average is approximated by the 12
  prior calendar months on the article 57 base (with benefits in kind and
  expense allowances removed by default); the article 59 loss-of-employment
  allowance is the CNSS IPE modelled separately and not automatically summed;
  article 255 offset is not applied; the pre-2005 notice schedule and overtime
  cap (cap *point à vérifier* before 2005), prior-year paid-leave carryover
  and the modelling choices for part-time prorating, agricultural overtime
  band classification, pro-rata cap retention and the 2005-01 dates are
  documented in [`code-travail.md`](code-travail.md).
- **Historical IR covers salarial income, professional net-réel income and
  the verified non-salary categories with dated rules.** The 2007–2008, 2009,
  2010–2024 and 2025–2026 scales, the 2027–2030 transitional schedules, the
  2031 target schedule, the professional-expense deduction, the family-charge
  deduction, the article 28 ceilings (6 % retirement premiums and full net
  salary for salary-only taxpayers in 2007–2014, 10 % and 50 % from 2015),
  rental net income (40 % abatement), the liberatory capital rates and
  property gains are dated from 2007; foreign income and foreign capital
  income start in 2008 (the 2008-01-01 in-force date is a modelling choice).
  A pre-2007 simulation raises. Pre-2019 rental withholding rates are not
  encoded (`retenue_fonciere` raises on a nonzero pre-2025 rental input), and
  the simplified/CPU/auto-entrepreneur regimes raise before 2022. Pre-2007 IGR
  is out of scope. Tracked in #256.
- **Historical payroll contributions start in 2002-04 (CNSS) and 2006-01
  (AMO), except the family-allowance rate.** The employee and employer
  contribution chains need monthly `salaire_brut` and compute from those
  dates. Before 2006-01 the AMO parameters are absent, so the AMO-based chains
  raise; supply `cotisations_sociales_obligatoires` explicitly if an annual
  deduction is needed before AMO. The employer family-allowance rate parameter
  is dated from 1961-04-01: 8 % (allocations familiales and maternity) with a
  50 000-franc monthly ceiling from 1961-04-01 to 1965-12-31 (the ceiling and
  the 9 % transitional rate of Décret n° 2-60-312 art. 3, abrogated by Décret
  n° 2-62-221, are not modelled), 8 % uncapped (allocations familiales and
  maternity) from 1966-01-01, 9.80 % from 1973-01-01, 10 % from 1979-01-01
  (no intermediate text between 1979 and 2002 was verified), 7.50 % from
  2002-04-01 and 6.40 % from 2009-01-01. The IPE rates start 2014-12-01 (0 %
  before). Family-allowance amounts and the fixed pre-2008 wage condition are
  parameterised from 1963-11-29 through the 2008-07 schedule of Décret
  n° 2-08-358 (see below); the allowance calculations and six-child cap start
  in 1979.
- **Pension AMO contributions have historical and modelling limits.** The
  CNSS contribution uses the decree-set thresholds (1,289 DH non-agricultural
  and 910 DH agricultural from 2006-01 to 2007-07; a single 500 DH threshold
  from 2007-08 under Décret n° 2-07-233) and, from 2011-10, the CNSS minimum
  monthly pension under Décret n° 2-11-464. Because that decree states no
  effective date, its application from 2011-10-01 is a modelling choice. The
  threshold exemption for survivor pensions is approximated by
  `pension_survivants_cnss > 0` (the model has no cessation-of-AMO variable),
  and CMR pensioners are not modelled. The RCAR contribution is 2.5 % with a
  70 DH minimum and a 400 DH ceiling. `pension_nette_annuelle` subtracts only
  the IR withholding, not the AMO or other social contributions.
- **Retirement pensions are input-driven and revalorisation is opt-in.**
  CNSS and RCAR career averages, valid days/years and survivor counts are
  supplied by the caller; full career reconstruction from a contribution ledger
  is not modelled, and the CNSS reference salary is not clamped by the package
  (the pre-2002 ceiling history is unverified). The CNSS 2002 +100 DH
  supplement and 2020 +5 % / 100 DH floor apply only through explicit
  historical-status flags (default false) and never to newly liquidated
  pensions. For RCAR, `taux_revalorisation_annuel_rcar` computes
  `max(0, min(2/3 × salary growth, CPI growth))` from caller inputs from 2022
  (2021 partial year is a `point à vérifier`), and
  `appliquer_revalorisation_annuelle_samcr_rcar` (default false) applies one
  year's rate before the salary cap; no official index series is invented and
  an already revalued SAMCR must not be revalued twice. RCAR pécule, a RCAR
  survivor variable (no-spouse allocation and reversion still to verify), CMR,
  the RCAR complementary regime/CIMR and AT/MP annuities are not modelled.
  Tracked in #258. See [`retraite.md`](retraite.md).
- **CNSS family-allowance eligibility is input-driven.** The model pays only
  when at least one `adults`-role member resides in Morocco (`reside_au_maroc`,
  true by default — residence is also required for the child), meets the
  wage/waiver condition and the 108-day affiliation flag
  (`remplit_condition_108_jours_af`, true by default, not derived from
  `jours_cotisation_6_mois`). It counts `children`-role residents with a known
  birth date who: are under 12 and declared under exclusive and effective
  charge (`enfant_charge_exclusive_effective_cnss`, true by default, Décret
  n° 2-72-541 art. 6(a)); are 12–20 and declared `enfant_scolarise_cnss` (or
  its subset `enfant_etudes_superieures_cnss`); are 12–17 and declared
  `enfant_apprenti_cnss`; are under 21 and declared under the art. 6(e)
  girl/sister case (`enfant_fille_ou_soeur_cnss`, false by default); or are
  disabled (`enfant_handicape_cnss`, asserted by the caller to date from before
  the applicable age limit) without stable income
  (`enfant_handicape_sans_revenu_cnss`). The disability age rule is dated from
  Décret n° 2-72-541 art. 6(d), Loi n° 07-92 art. 21 (BO n° 4225, effective
  1994-04-20) and Décret n° 2-96-319 (BO n° 4418, effective 1996-01-01): under
  21 before 1994-04-20; from 1994-04-20 under-21 or father with insufficient
  resources (`pere_ressources_insuffisantes_handicape_cnss`, true by default);
  from 1996-01-01 no age limit but both the child's lack of stable income and
  the father's insufficient resources. The wage condition is a fixed 80 DH then
  500 DH threshold (Décret n° 2-01-2722 from 2002-03-21) and Décret n° 2-08-358
  art. 2 from 2008-07-01 (monthly salary at least 60 % of the SMIG, or SMAG
  when `secteur_agricole` is true). Seasonal workers use `travailleur_saisonnier_af`
  (false by default) with explicit averages: `salaire_moyen_saisonnier_12_mois_af`
  (1/12 of prior-year contribution wages ≥ 500 DH, 2002-03-21 to 2008-06-30)
  and `salaire_moyen_saisonnier_6_mois_af` (1/6 of previous six months ≥ 60 %
  SMIG/SMAG, from 2008-07-01); with the flag true only the average applies, no
  current-salary fallback. Mid-month effective dates (1994-04-20, 2002-03-21)
  apply from the first full monthly period (1994-05, 2002-04), a documented
  modelling choice. The wage condition is waived from 1983-04-01 for a CNSS
  old-age or invalidity pensioner (Décret n° 2-72-541 art. 8 as rewritten by
  Décret n° 2-82-667) and from 2014-12-01 for an IPE recipient (Dahir
  n° 1-72-184 art. 40 as rewritten by Loi n° 03-14). Not modelled: AT/MP
  annuities of at least 70 % and survivors' beneficiaries, the article 40
  residence derogation by decree (implementing text not identified), husband
  priority and separation/divorce custody rules, documentary proof of schooling
  or disability onset, and the 108-day condition derived from contribution
  records. A child without a birth date defaults to 1970 and is excluded from
  the age-based bands; the disability branch can still apply. Dependent adults
  and disabled children must be placed in the `children` role.
- **CNSS family-allowance values start in 1963; calculations start in 1979.**
  Amounts and the fixed wage condition are parameterised from 1963-11-29:
  16 DH per child and a minimum salary of 80 DH in the month under Décret
  n° 2-63-426 (11 November 1963, art. 1 and 2, BO n° 2666 of 29 November 1963,
  p. 1849); the decree fixes no effective date, so that date is a modelling
  choice taken from publication. Décret royal n° 1007-65 (31 December 1965,
  art. 1 and 2, BO n° 2778 of 26 January 1966, p. 112) raised the amount to
  24 DH with effect from 1 January 1966. No amending text was identified
  between 1966 and Décret n° 2-78-622 (36 DH and 80 DH from 1979-01-01);
  later revisions continue through the 2008-07 schedule of Décret n° 2-08-358
  (200 DH for ranks 1–3, 36 DH for ranks 4–6). The allowance formulas and the
  six-child cap start in 1979, so `allocations_familiales` is not simulated
  before 1979. The age rules pre-dating Décret n° 2-72-541, the reserve for
  1961 beneficiaries (Décret n° 2-63-426 art. 2 al. 2, carried by Décret
  n° 2-78-622 art. 2 al. 2; its continuity 1979–2008 and the original
  Décret n° 2-79-691 of BO n° 3521 remain a point à vérifier) and the older
  ceiling that distinguished six declared and four undeclared children are not
  modelled. The 300 DH amount for ranks 1–3 applies from 2019-07 under Décret
  n° 2-19-750. Visual verification of Loi n° 17-02 (dahir n° 1-04-127 of
  4 November 2004, art. 40: BO n° 5266 of 18 November 2004, p. 2057, PDF p. 7;
  Arabic BO n° 5263 of 8 November 2004, p. 3878) shows that it adds the
  double-payment prohibition and **deletes** the sentence allowing up to four
  undeclared children; the six-declared-children cap remains from Dahir
  portant loi n° 1-72-184 (BO n° 3121 of 23 August 1972). Loi n° 17-02 has no
  explicit entry-into-force clause, so the exact date the four-undeclared
  sentence ceased to apply is a point à vérifier; that branch is not modelled
  (before its deletion, the model understates rights for undeclared families
  above six declared children).
- **CNSS family-allowance amounts changed in 2023.** The 1st–3rd child
  amount was 16 DH in 1963, 24 DH in 1966 and 36 DH in 1979; it rose to 54 DH
  in 1988, 80 DH in 1991, 100 DH in July 1994, 150 DH in July 1996 and 200 DH
  in July 2008, then 300 DH from 2019-07 (Décret n° 2-19-750). The 4th–6th
  child amount was 16 DH in 1963, 24 DH in 1966 and 36 DH/month from 1979 to
  2022-12, and is 100 DH/month from 2023-01-01, following the retroactive
  effect of Décret n° 2-23-715 (BO n° 7453). For six children the parameter
  values give 96 DH/month in 1963 and 144 DH/month in 1966 (not simulated
  before 1979), then 216 DH/month in 1979, 270 in 1988, 348 in 1991, 408 from
  July 1994, 558 from July 1996, 708 from July 2008, 1,008 from July 2019 and
  1,200 from 2023-01-01.
- **Professional-expense special categories are not modelled.** Every salaried
  person gets the general forfait rate (20 % from 2010 to 2022, 35 %/25 % from
  2023 to 2026 under art. 59-I-A, flat 45 % from 2027); the art. 59 B/C rates
  for casino staff, journalists, sales representatives, merchant navy and
  similar categories are absent because the historical chain was not verified,
  and the LF n° 60-26 abrogation of the special forfait of art. 59-I-B is
  noted in the parameters. Benefits in cash or in kind are excluded from the
  forfait base (art. 59-I-A). Tracked in #257.
- **IR before 2007 is not modelled.** Earlier IGR scales, rates and thresholds
  are not encoded; an IR simulation for 2006 or before raises an error. Tracked
  in #256.
- **IS/CM scope and caller assertions.** `benefice_fiscal` is supplied, not
  reconstructed from accounting. The model computes the 8 % art. 16 forfait
  with the art. 144-I-A CM exclusion, the 36/60-month CM start-up exemption
  from supplied dates (excluding public-service concessionaires), the
  temporary-cessation minimum waiver, the microfinance five-year clock from the
  first operating exercise, the three split 35 % exclusion grounds and the
  excess-credit residual. The three-year condition, the microfinance qualifying
  status, investment-convention compliance, the 2020–2022 CM modulation
  indicators and the rate consequence of the art. 19-I-B disposal-gain
  carve-out (indicator exposed, rate not wired) remain caller assertions or
  documented modelling choices. Temporary and sector-specific IS rates (sector
  list, export free zones, offshore/CFC, listed sectors and industry 2019–2022)
  are out of scope, as are CM instalments and the IS withholding/instalment
  schedule; the 4 % (6 % before 2023) IR-profession CM rate lives on `Person`.
  Money is stored as float32, so a profit within a few dirhams of 100,000,000 DH
  should set `benefice_atteint_100m` explicitly. Scope reviewed in #261.
  See [`impot-societes.md`](impot-societes.md).
- **TVA category history is snapshot-scoped.** Articles 91, 92 and 99 support
  exact item IDs for editions 2007, 2010, 2014, 2018, 2021, 2024 and 2026; they
  do not classify descriptions or fill the periods between snapshots. The
  separate Article 15 snapshots cover 2004 and 2005, and the LAR Article 101
  snapshot covers 2006. These sources do not establish a continuous
  transaction-to-category history for every month from 2004 onward. See the
  now-closed [#6](https://github.com/openfisca/openfisca-morocco/issues/6)
  and the consolidated legal corpus.
- **Article 100 has bounded coverage.** The model applies its verified specific
  rates from 2007 through 2019. Its pre-2007 predecessor regime is not encoded:
  the 2006 text does contain the same specific rates but numbers them Article
  102, with 99/100/101/102 where 2007+ has 97/98/99/100, so exposing them as
  Article 100 would conflate the two numberings (BO n° 5382 bis). Article 100 was repealed
  in 2020 and later treatment is not inferred from its former rates. Non-zero
  quantities outside the verified interval are flagged.
- **Registration duties cover 2007 onward, conservation fees 2016 onward.**
  Historical rates (CGI 2007 through LF 65-20) are modelled with date-keyed BO
  citations. Share premium, the 5× land-ratio cap, multiple acquisitions and
  the art. 129 exemptions verified for 2018 (cash apports, current account,
  profits/reserves, art. 129-IV-23°/24°) are modelled. The pre-2016
  conservation regime, pre-2007 duties, bank-credit / art. 193-deposit
  carve-outs, the art. 129 motives not verified for earlier periods, and the
  exact printed folios / entry-into-force of several finance laws remain
  deferred; see [`enregistrement.md`](enregistrement.md) and the parameters'
  `point à vérifier` notes. Tracked in #262.
- **Local taxes model the national framework, not a commune's roll.** The
  TH/TSC/TP rates, scales and floors are the law's; the valeur locative, the
  urban-perimeter classification and the activity class are caller inputs, and
  no commune rate or sample valuation is embedded. The TUB legal bounds are
  parameterised, but its tariff is a commune deliberation supplied by the
  caller, and its article 39 exclusions, article 41–42 exemptions and
  collection are not modelled. The permanent exemptions, the roll's issuance,
  penalties and reliefs, and the 2 %/5-year valuation revision are not
  modelled either. Pre-2008 regimes are modelled from 1976 (patente rates),
  1990 (taxe urbaine, taxe d'édilité, débits de boissons; taxe de séjour from
  the 1991 exercise) and 1992 (pre-2008 TUB). Pre-2008 limitations:
  the 2007 status of the Tanger half-reduction is a `point à vérifier` (and
  applying it with the 75 % abatement remains a modelling choice because no
  non-cumul text was found); the pre-2008 TUB retains fractional square metres
  because the 1989 text has no rounding rule; patente 6th/7th-class minima,
  the décime additionnel and the twelve centimes additionnels are unverified
  `points à vérifier`; the drinking-establishment droit fixe at opening (loi
  n° 30-89 art. 50-a/51-a), the regional 5–10 % surtax on the taxe d'édilité
  and the TVA treatment of pre-2008 drinking-establishment receipts are not
  modelled.
  See [`taxes-locales.md`](taxes-locales.md).
- **TVA before 2004 is not modelled.** The rate dataset starts on 1 January
  2004; before that date the rate lookup raises.
- **No import or export VAT.** Domestic VAT is modelled; import/export
  procedures are not. Registration duties and the Article 100 specific rates
  are modelled, with the coverage limits stated above. See the now-closed
  issue [#6](https://github.com/openfisca/openfisca-morocco/issues/6).
- **Aide sociale directe models published rules, not registry membership.** The
  package takes the RSU index and the administrative conditions as inputs; it
  does not compute the index, decide RNP/RSU registration, or reproduce an ANSS
  award. The September, placement and exceptional allowances are separate
  variables, and their entry-into-force months are not prorated. See
  [`aide-sociale-directe.md`](aide-sociale-directe.md).
- **No microdata.** The package computes on situations you provide; it ships no
  survey or administrative dataset. The survey data available for a future
  incidence layer are assessed in
  [microsimulation-assessment.md](../project/microsimulation-assessment.md).
- **Pre-1.0 API.** The package is published on PyPI as `openfisca-morocco`; the
  API may still change until 1.0
  ([#12](https://github.com/openfisca/openfisca-morocco/issues/12)). See
  [development](../guides/development.md) for installation.
