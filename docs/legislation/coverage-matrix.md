# Coverage matrix

Instrument-level register of what `openfisca-morocco` models. `docs/coverage.md`
explains the modeled pipelines in detail; this page is the honest summary: for
each instrument, whether it is modeled, partial, planned, undecided or
excluded, and why.

Statuses:

| Status | Meaning |
|---|---|
| `modeled` | The rules are encoded and tested. |
| `partial` | Some rules are encoded; the missing part is named. |
| `planned` | Tracked by an open issue. |
| `undecided` | Assessed by an open issue before any commitment. |
| `excluded` | Deliberately out of scope, with a reason. |

## Income tax (IR)

| Instrument | Status | Modeled as | Source | Issue |
|---|---|---|---|---|
| Salaries and assimilated income, progressive scale, family deduction | `partial` | `salaire_brut_imposable` → `impot_sur_le_revenu` (2007+, including the 2027–2031 LF 60-26 schedules, 45 % professional expenses and 700 DH family deduction), art. 74-II dependent eligibility from household roles/narrow declarations with legacy override; overtime, allowances and benefits in kind | CGI arts. 56–74, 247-XXXXVII; LF n° 60-26 (BO n° 7568 bis) | Art. 59 B/C categories, 27-year rule, withholding and historical-depth residuals: #303 |
| Monthly payroll withholding | `modeled` | `ir_prelevement_source_mensuel` (2007+) and annual reconciliation/refund (`ir_prelevement_source_annuel`, `credit_retenues_ir`, `remboursement_retenues_ir`, `solde_ir_annuel_apres_retenues`) | CGI arts. 73-I, 241 bis-I, 247-XXXXVII, 74 (monthly scale derived from the annual barème divided by twelve; art. 241 bis-I BO page *point à vérifier*) | CM complement and liberatory withholdings excluded; art. 247-XXXVIII and other residuals: #303 |
| Professional expenses (forfait) | `modeled` | `frais_professionnels`, `frais_professionnels_mensuel` | CGI art. 59-I-A (25 % general rate 2023–2026; flat 45 % from 2027; special 59-I-B forfait abrogated) | Art. 59 B/C categories: #303 |
| Article 28 deductions | `modeled` | `deductions_revenu_global` (2007+: housing-loan interest capped at 10 %; retirement premiums capped at 6 % in 2007–2014 and 10 % from 2015, with the salary-only election) | CGI art. 28; LF n° 43-06 (BO n° 5487 bis), LF n° 100-14 (BO n° 6320 bis) | non-cumulation rules: #303 |
| Rental income and withholding | `modeled` | `revenus_fonciers_bruts`, `revenu_foncier_net` (40 % abatement, 2007+), `retenue_fonciere` (2025+), `retenue_fonciere_imputable`; 40,000 DH (2026) / 60,000 DH (2027) exemption threshold and excess refund via art. 241 bis-I | CGI arts. 64-II, 160 bis, 241 bis-I; LF n° 43-06 (BO n° 5487 bis), LF n° 80-18 (BO n° 6736 bis), LF n° 60-24 (BO n° 7362), LF n° 60-26 (BO n° 7568 bis) art. 7-I | pre-2019 rates/exemption, per-payer disaggregation and art. 15 ter: #303 |
| Capital and investment income (liberatory) | `modeled` | `impot_capitaux_mobiliers`, `impot_sur_le_revenu_menage` (2007+: dividends 10 % 2007–2012, 15 % 2013–2024, 2025–2027 schedule; interest 30 %; listed gains 10 % in 2007 and 15 % from 2008; unlisted gains 20 % from 2010) | CGI arts. 66–69, 73-II, 247-XXXVII-C; finance laws 2007–2025 | pre-2010 unlisted gains and 2023–2024 dividend transition: #303 |
| Real-estate capital gains | `modeled` | `impot_plus_value_immobiliere` (2007+: 20 % rate, 15 % acquisition forfait, 60,000 DH threshold in 2007 and 140,000 DH from 17 May 2012, main residence 8 years 2007–2022 then 5 years from 2023) | CGI arts. 61-II, 63, 65, 73-II-F-6°; finance laws 2007–2023 | revaluation coefficient, art. 65-II interest and other art. 61-II/63 exemptions: #303 |
| Foreign income and foreign capital income | `modeled` | `revenu_etranger_imposable` (gross, 2008+), `impot_capitaux_etrangers` (2008+: 30 %/20 % in 2008–2010, 15 %/20 % from 2011) | CGI arts. 25, 73-II-C-2°, F-5°, G-6°; LF n° 38-07 (BO n° 5591 bis), LF n° 43-10 (BO n° 5904 bis) | treaty relief and foreign tax credits: #303 |
| Professional regimes (net réel, net simplifié, CPU, auto-entrepreneur) | `partial` | `regime_professionnel` → `impot_regimes_professionnels`, `cotisations_independant` (net réel 2007+, simplified/CPU/auto-entrepreneur unified regimes 2022+; earlier 2014/2019/2021 parameter dates are documentary and marked `point à vérifier`); separate liberatory single-client service withholding `surplus_services_client_unique`, `retenue_surplus_services_client_unique` (2023+: 80,000 DH/30 %, from 2027: 100,000 DH/20 %) from two scalar inputs | CGI arts. 40-I, 42 bis, 45 bis-II, 73-II-G-8°/73-II-F-17°, 73-III ; lois 98-15, 99-15; LF n° 50-22 (BO n° 7154 bis), LF n° 60-26 (BO n° 7568 bis), LF n° 76-21 (BO n° 7049 bis) | the forfait income is a caller input (`revenu_forfaitaire_independant`); pre-2022 regimes remain unencoded (#303); the pension opt-in threshold, per-client ledger, ordinary-tax base interaction and art. 247-XXXVIII transitional rates are not modelled: #303 |
| Retirement income | `partial` | Gross pensions `pension_vieillesse_cnss`, `pension_invalidite_cnss`, `pension_survivants_cnss`, `pension_retraite_rcar`; CNSS 2002 +100 DH, 2006 +4 % and 2020 +5 % / 100 DH revalorisations via explicit historical-status flags; RCAR annual rate `taux_revalorisation_annuel_rcar` and opt-in one-year SAMCR application; AMO withheld via `cotisation_amo_pension_cnss`, `cotisation_amo_pension_rcar` and `cotisation_amo_pensions` (from 2006-01; threshold timeline, 2011-10 modelling choice, survivor exemption approximated by `pension_survivants_cnss > 0`, CMR not modelled); IR on pensions via `pension_nette_imposable_annuelle` and `reduction_ir_pensions_regimes_base` (2007+); career reconstruction, pécule and RCAR survivor pension not modelled | Dahir 1-72-184; décret 2-01-2847; décret 2-22-910; décret 2-77-551; décret 2-20-935; Loi 65-00 (arts. 107, 112); décrets 2-05-734 / 2-05-735 / 2-07-233 / 2-11-464 / 2-14-707; CGI arts. 57-27°, 60-I | Art. 76 foreign-pension 80 % reduction: #303; career/pécule/RCAR survivor/CMR/ATMP gaps: #304 |
| Agricultural income | `excluded` | — | CGI arts. 46–51 (forfait fixed by communal commissions) and 91-I-A (VAT exemption); see [`agriculture.md`](agriculture.md) | assessed in #95 (closed) |

## Corporate tax

| Instrument | Status | Modeled as | Source | Issue |
|---|---|---|---|---|
| Impôt sur les sociétés and cotisation minimale | `modeled` | `is_net_a_payer`, `cotisation_minimale` (Company, 2007–2026 IS schedules and CM rates/minimums, 2023–2026 convergence, art. 16 8 % forfait, date-based CM exemption, temporary cessation, split 35 % exclusions, microfinance clock, credit residuals) | CGI arts. 9, 16, 19, 144, 247-XXXVII-A; finance laws 2007–2026 | accounting/instalment mechanics are explicit exclusions in `impot-societes.md` "What is not modelled" (scope reviewed in #261); independent legal review: #87 |

## Indirect taxation

| Instrument | Status | Modeled as | Source | Issue |
|---|---|---|---|---|
| VAT rates, taxable base and deduction prorata | `modeled` | `tva_*` (2004–2026) | CGI arts. 88–106 | — |
| Excise duties (tobacco, alcohol, fuel) and price compensation | `partial` | `fiscalite_indirecte.accises.tic` parameters (cigarettes, drinks, selected energy products) and `produits_subventionnes.compensation` (dated butane, sugar and flour subsidies) | Dahir 1-77-340 art. 9; finance laws; Cour des comptes compensation report | TIC table scope and remaining folio verification: #306 |
| Stamp duties and insurance premium tax | `modeled` | `droit_timbre`, `taxe_assurance` (2026+) | CGI arts. 249–253 and 283–284 | — |

## Social contributions and benefits

| Instrument | Status | Modeled as | Source | Issue |
|---|---|---|---|---|
| CNSS and AMO contributions, employer charges, TFP | `modeled` | `cotisation_cnss_*`, `cotisation_amo_*`, `cotisations_sociales_*`, `cotisation_amo_pension_*` | Dahir 1-59-148 (art. 20, 85), Dahir 1-72-184, Loi 65-00 (arts. 106, 107, 112, 113, 147), Décrets 2-60-312, 1008-65, 2-72-543, 2-78-623 (family-allowance rate history), 2-01-2723, Décrets 2-05-734 / 2-05-735 / 2-07-233 / 2-11-464 / 2-14-707 | CMR pensions not modelled; 2011-10 pension threshold date is a modelling choice |
| Bounded AMO reimbursement (CNSS, TNR, ALD/ALC) | `modeled` | `remboursement_amo`, `reste_a_charge_amo`, `taux_remboursement_amo` | Loi 65-00 (art. 7–9, 12), Décret 2-05-737, Décret 2-05-733 | — |
| Family allowances (CNSS) | `modeled` | `allocations_familiales`, `nombre_enfants`, `remplit_condition_salaire_af`, `remplit_condition_108_jours_af`, `reside_au_maroc`, `enfant_charge_exclusive_effective_cnss`, `pere_ressources_insuffisantes_handicape_cnss`, `enfant_fille_ou_soeur_cnss`, `travailleur_saisonnier_af`, `salaire_moyen_saisonnier_12_mois_af`, `salaire_moyen_saisonnier_6_mois_af`, `enfant_*_cnss` | Dahir 1-72-184 arts. 38–41 (art. 40 as amended by Loi 17-02 — BO 5266 p. 2057/PDF p. 7, BO arabe 5263 p. 3878: double-payment ban and deletion of the four-undeclared-children sentence — and Loi 03-14), Décret 2-72-541 art. 6 (BO 3140 p. 59; rewritten by Décret 2-96-319, BO 4418 p. 635/PDF p. 69) and art. 8 (as rewritten by 2-82-667), Loi 07-92 arts. 2 and 21 (BO 4225 p. 560, PDF p. 8), Décrets 2-63-426 (16 DH and 80 DH from 1963), 1007-65 (24 DH from 1966), 2-78-622, 2-79-691, 2-87-745, 2-91-51, 2-94-529, 2-96-808, 2-01-2722 (BO 4988 p. 159, seasonal 1/12), 2-08-358 arts. 1–3 (BO 5649 p. 2235, seasonal 1/6), 2-19-750, 2-23-715 | 1963-11-29+ (amounts and fixed wage condition; calculations 1979+); residence, exclusive charge, father resources, girl/sister, disability chronology and seasonal averages modelled with caller inputs; limitations: 1961 reserve, older undeclared-child ceiling (deletion date of Loi 17-02 art. 40 unverified), residence derogation, AT/MP/survivors, pre-1979 ages; residual tracker #305 |
| Direct social assistance (ASD) and school allowance | `modeled` | `aide_sociale_directe`, `aide_rentree_scolaire`, `prime_exceptionnelle_asd` | Loi 58-23, Décrets 2-23-1067/1068 | 2023-12+ |
| Unemployment benefit (IPE) | `modeled` | `eligible_ipe`, `salaire_reference_ipe`, `indemnite_perte_emploi_mensuelle`, `mois_restants_ipe` | Loi 03-14 arts. 46 bis–sexies, Décret 2-14-14 | — |
| Self-employed social contributions (AMO/CNSS, Loi 98-15) | `modeled` | `amo_independant`, `retraite_independant`, `cotisations_independant` | Loi 98-15 | — |
| CNSS short-term benefits (sickness, maternity, death grant) | `modeled` | `indemnite_journaliere_maladie`, `indemnite_journaliere_maternite`, `allocation_deces` | Dahir 1-72-184 arts. 32–38 & 43–46; Loi 2-91; Loi 17-02; Décret 2-91-52 | — |

## Labour code

| Instrument | Status | Modeled as | Source | Issue |
|---|---|---|---|---|
| SMIG and SMAG floors, seniority bonus and reconstruction, legal severance, termination pay | `modeled` | `salaire_conforme_smig`, `salaire_conforme_smag`, `prime_anciennete_legale`, `anciennete_annees` (reconstructed or input), `indemnite_licenciement_legale` (2004-07+), `indemnite_preavis` (2005-01+), `dommages_interets_licenciement_abusif` (2004-07+) | Code du travail arts. 41, 43, 51–53, 55–58, 60–61, 350–353, 356–358; Décret 2-04-469 | — |
| Overtime, allowances, benefits in kind, paid leave | `modeled` | `remuneration_heures_supplementaires` (cap enforced from 2005-01), `heures_supplementaires_conformes`, `conges_jours_acquis`, `indemnite_conges_payes`, `indemnite_conges_payes_solde_contrat`; benefits and allowances enter `salaire_brut_global` (2004-07+) | Code du travail arts. 196–202, 231–255; Décret 2-04-570 | — |

## Registration duties

| Instrument | Status | Modeled as | Source | Issue |
|---|---|---|---|---|
| Registration duties and land-conservation fees on acts, acquisitions and company capital | `modeled` | `droits_enregistrement*` (2007+), `frais_conservation_fonciere*` (2016+) | CGI 2007–2026 arts. 127–155; Lois 38-07, 22-12, 115-12, 73-16, 68-17, 65-20, 50-25; Décret 2-16-375 | Folio/entry-into-force verification: #306 |
| Inheritance and donation duties | `modeled` | `droits_transmission_gratuite`, `droits_mutation_par_deces` (2026+); there is no inheritance tax, only registration duties on donations and succession acts | CGI 2026, arts. 127–135 | — |

## Local taxes

| Instrument | Status | Modeled as | Source | Issue |
|---|---|---|---|---|
| Taxe d'habitation, taxe de services communaux, taxe professionnelle | `modeled` | `taxe_habitation`, `taxe_services_communaux`, `taxe_professionnelle` (annual; 2008+ loi 47-06, and pre-2008: taxe urbaine 1990–2007, taxe d'édilité 1990–2007, impôt des patentes rates 1976–2007); the commune valuation and rates are caller inputs | Loi 47-06; Loi 37-89; Loi 30-89 arts. 26–29; Dahir 1-61-442 | — |
| Taxe sur les terrains urbains non bâtis | `modeled` | `taxe_terrains_urbains_non_batis` (annual; 2008+ loi 47-06, and pre-2008 loi 30-89 arts. 86–93 1992–2007); the commune tariff is a caller input within the legal bounds | Loi 47-06 arts. 39–49; Loi 30-89 arts. 86–93 | — |
| Taxe sur les débits de boissons et taxe de séjour | `modeled` | `taxe_debits_boissons`, `taxe_sejour` (Company, annual; 2008+ loi 47-06, and pre-2008 loi 30-89 from 1990); municipal rate/tariff clamped to legal bounds (maximum only before 2008); from 2021 (Loi 07-20) riads category (art. 73-d) and end of the art. 71 establishment exemptions | Loi 47-06 arts. 64–76, mod. Loi 07-20; Loi 30-89 arts. 49–54, 119–125 | — |

## Retirement

| Instrument | Status | Modeled as | Source | Issue |
|---|---|---|---|---|
| CNSS and RCAR pensions, survivors, disability | `partial` | `pension_vieillesse_cnss`, `pension_invalidite_cnss`, `pension_survivants_cnss`, `pension_retraite_rcar`, `taux_revalorisation_annuel_rcar`; CNSS 2002/2006/2020 revalorisation flags and RCAR opt-in SAMCR flag | Dahir 1-72-184 arts. 47–61; décrets 2-01-2847, 2-07-235, 2-22-910; loi 17-02 (orphans, art. 61 repealed); décret 2-77-551; décret 2-20-935 | career reconstruction, pécule, RCAR survivor, CMR/complementary/ATMP gaps: #304 |

## Explicitly excluded

| Instrument | Status | Reason |
|---|---|---|
| Full care-basket health reimbursement | `excluded` | Needs acts, tariffs and consumption patterns; no peer country package models it. A bounded AMO reimbursement calculator (`remboursement_amo`) covers the statutory 70 % / 90 % TNR subset. |
| Public-sector pay and pensions (CMR) | `excluded` | HR-specific scales, not a household tax-benefit rule. |
| Customs duties | `excluded` | Separate legal domain (tariff nomenclature, origin, procedures); no active OpenFisca package models it. |
| Informal-sector income | `excluded` | No assessable base; a proxy would be a guess. |
| Individual survey microdata | `undecided` | Nothing shipped: #146 mapped the public ENCDM files (no income variables) and #147 refreshed the assessment. HCP broad-diffusion files: no microdata licence found, redistribution needs written HCP confirmation. A data repository is tracked by #151. |

## Keeping this page current

A new domain is added here in the same pull request that models it (or that
excludes it with a decision). A `planned` row must link an open issue; if the
issue is closed without modeling, the row becomes `excluded` with the reason.
