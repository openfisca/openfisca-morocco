# Retirement pensions (CNSS and RCAR)

This page describes the retirement model: what the package computes, what
the caller must supply, and what is out of scope.

## Two schemes, one package

- **CNSS** covers private-sector employees: dahir portant loi n° 1-72-184 of
  27 July 1972 (BO n° 3121, effective `1972-10-01` per art. 87), articles 47
  to 61, as amended by loi n° 02-24 (BO n° 7383) and décret n° 2-25-265
  (BO n° 7399).
- **RCAR** covers public-sector contract staff: dahir portant loi n° 1-77-216
  and its application decree n° 2-77-551 (BO n° 3389 bis, effective `1978-01-13`
  per arts. 63 / 68), modified by decree n° 2-20-935 (BO n° 7036, effective
  `2021-08-19` per art. 4 and BO ar n° 7014).

The two schemes stay in the core package rather than an extension. They are two
statutory base regimes of the same country, like the IR and the IS already
shipped here, and their parameters live in separate files
(`retraite/cnss.yaml` and `rcar.yaml`). An extension
package would add an installation step for a household calculation that
already needs the IR pipeline. The decision is recorded here; if the pension
model later grows a career reconstruction engine, it can move to
`openfisca_morocco_pension` without changing the variables' names.

## CNSS

| Element | Rule | Source |
| --- | --- | --- |
| Old-age age | 60 years (55 for miners with five underground years, not modelled) | art. 53 |
| Old-age duration | at least 1 320 days since 1 January 2023 (3 240 days before 2023, and for insured persons born before 1 January 1963 under art. 13) | art. 53, loi 02-24 |
| Old-age rate | 50 % × days / 3 240 (rounded to 2 decimal places) between 1 320 and 3 239 days; 50 % at 3 240 days + 1 % per 216-day period beyond, capped at 70 % | arts. 55-56, décret 2-25-265 art. 1 |
| Invalidity duration | 1 080 days, of which 108 in the twelve months before the incapacity; waived for an accident | art. 47 |
| Invalidity rate | 50 % + 1 % per 216-day period beyond 3 240 days, capped at 70 %; + 10 % of the average salary for permanent third-person assistance | arts. 50-52 |
| Survivors | 1 320 days minimum since 1 January 2023 (3 240 days before; loi 02-24 art. 57 / arts. 11 & 13); 50 % for all spouses together; orphans: from 1972 to 7 November 2004, 50 % per double orphan and 25 % per single orphan with the total capped at the deceased's pension (art. 61, proportional reduction); from 8 November 2004 (publication date, [loi 17-02](https://www.sgg.gov.ma/BO/bo_ar/2004/BO_5263_ar.pdf#page=5), BO n° 5263 (AR) pp. 3879-3880), one share for all orphans together, not per head: 50 % if at least one orphan of father and mother, else 25 % if at least one orphan of father or mother (literal reading of art. 60: 50 % « pour l'ensemble des orphelins », not above 25 % if all are single orphans; the categories are not added) and no cap (art. 61 repealed by art. 3) | arts. 57, 60-61, loi 17-02 arts. 1 and 3, loi 02-24 |
| Minimum pension | No statutory minimum before `1996-01-01` (loi 18-96 and décret 2-96-318); 500 DH (`1996-01-01`); 600 DH (`2008-07-01`, décret 2-08-360); 1 000 DH (`2011-07-01`, décret 2-11-342); from 1 January 2023: 1 000 DH for invalidity, and tiered 600 / 700 / 800 / 900 / 1 000 DH for old age | art. 68, décret 2-25-265 art. 2 |
| 2002 supplement | + 100 DH per month to invalidity and old-age pensions served before 1 April 2002, and to the pension used as the survivor base; effect 1 July 2001 | [décret 2-01-2847](https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf#page=10), arts. 1–4, BO n° 4988 pp. 158–159 |
| 2006 revalorisation | + 4 % from `2006-01-01` on invalidity, old-age and survivors pensions liquidated before 1 August 2007 (first day of the month following publication on 12 July 2007); same increase on the pension used as the survivor base | [décret 2-07-235](https://www.sgg.gov.ma/BO/bo_ar/2007/BO_5542_Ar.pdf#page=9), arts. 1 and 2, BO n° 5542 (AR) p. 2307; [BO n° 5548 (FR) p. 985](https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5548_fr.pdf#page=7) |
| 2020 revalorisation | + 5 % from `2020-01-01` on invalidity and old-age pensions in force before 1 January 2020, with a 100 DH monthly floor; same increase on the pension used as the survivor base | [décret 2-22-910](https://www.sgg.gov.ma/BO/FR/2873/2024/BO_7344_fr.pdf#page=7), art. 1er, BO n° 7344 p. 2501 |

The CNSS revalorisations apply to **pensions already in payment**, not to a
pension newly liquidated from current salaries. They are therefore opt-in via
explicit monthly flags, all defaulting to `False`:
`pension_cnss_servie_avant_2002`, `pension_cnss_servie_avant_2007_08` and `pension_cnss_servie_avant_2020` for
`pension_vieillesse_cnss` / `pension_invalidite_cnss`, and
`pension_reference_survivants_servie_avant_2002` /
`pension_reference_survivants_servie_avant_2007_08` /
`pension_reference_survivants_servie_avant_2020` for the deceased's reference
pension. The 2002 supplement is added first, then the 2006 increase (+4 %), then the 2020 increase; the
survivor reference pension is revalued **before** the survivor shares (and, before 8 November 2004, the
article 61 cap). Only positive entitlements are increased.

The reference salary is the average of the salaries subject to contribution
over the best 3 or 5 years (old age, art. 55) or the best 1 or 5 years
(invalidity, art. 50), with each salary capped by the CNSS contribution
ceiling. The package does **not** clamp `salaire_moyen_reference_retraite`:
the caller supplies it already capped. The encoded contribution ceiling
(6 000 DH per month, `prelevements_sociaux/cotisations_sociales/cnss.yaml`) starts on
`2002-04-01`; the pre-2002 ceiling history is a `point à vérifier` and
6 000 DH is not applied backwards.

## RCAR

The RCAR rules implemented here are the ones published on its official
"Régime général" page (updated 1 April 2023) and the 2021 decree:

- minimum 3 years of valid service; normal age 60, early retirement from 55;
- annual pension = min(SAMCR, `salaire_plafond_annuel`) × rate, where SAMCR is
  the revalued average career salary capped at 4× the regime average salary
  (dahir n° 1-77-216 art. 17; décret n° 2-77-551 arts. 28 and 35; décret
  n° 2-20-935 arts. 35 and 36 — official CNRA series encoded from 1978
  [36,000 DH/year] to 2025 [257,328 DH/year], carried forward for 2026 until
  the 2026 ceiling is published) and the rate is 2 % per valid year, plus 1 %
  per validated prior year once the rate exceeds 60 %;
- proportional pension (dahir n° 1-77-216, art. 21): 2 % per valid year at
  age 60 with no flat abatement;
- early pension (décret n° 2-77-551, art. 33): 0.4 % reduction per month before
  60 (max 24 %) from `1978-01-13`, raised by décret n° 2-20-935 (`2021-08-19`)
  to 0.5 % per month capped at 30 % of the normal or proportional allocation;
- invalidity: the years left until 60 are added free, capped at a 60 % rate;
- death: 50 % to the spouses together, 50 % to the orphans;
- below 3 years, a lump-sum *pécule* replaces the pension;
- minimum pension (dahir n° 1-77-216 art. 35 bis, loi n° 91-12 and décret
  n° 2-13-437 art. 37 bis, then loi n° 96-15): `pension_retraite_rcar` is raised
  to `retraite.rcar.pension_minimale` for retirement and invalidity pensions with at
  least 5 valid years of service, from `2012-07-01`: 1,000 DH, then for 10 years
  or more 1,200 DH from `2016-09-01` (first day of the month after the
  publication of BO n° 6495 bis AR of 30 August 2016), 1,350 DH in 2017 and
  1,500 DH from `2018-01-01`; 1,000 DH between 5 and under 10 years. Not
  modelled: death in service (no length condition) and survivors' pensions
  (RCAR death pensions are not modelled), the cumul rule with another
  social-security pension (art. 35 bis, formula-based supplement) and the
  pro-rata of coordinated pensions;
- annual revalorisation rate (décret n° 2-20-935 art. 2, new art. 35, 2°):
  `max(0, min(2/3 × salary growth, CPI growth))`. The rate is computed by
  `taux_revalorisation_annuel_rcar` from caller-supplied annual
  `croissance_salaire_annuel_moyen_regime_rcar` and `inflation_annuelle_rcar`
  inputs. It returns `0` before 2022: the decree took effect on `2021-08-19`
  and the treatment of the partial year 2021 is a `point à vérifier`. The
  supplied `salaire_annuel_moyen_carriere_rcar` is expected to be already
  revalued; setting `appliquer_revalorisation_annuelle_samcr_rcar` to `True`
  applies one year's rate to that raw SAMCR before the `salaire_plafond_annuel`
  cap and must not be combined with an externally revalued SAMCR.

## IR on pensions

The income-tax treatment is documented in
[income categories](impot-revenu-categories.md#pensions-and-life-annuities):
the CNSS and RCAR base pensions are exempt from 2026, other schemes are taxed
after the article 60-I abatement, and the withholding is computed in
`revenus_categoriels/pensions.py`. This page covers the pension amounts only.

## What is not modelled

Tracked in #258, except where noted.

- **Career reconstruction.** The package does not rebuild a career from
  payroll records. The caller supplies the reference salary and the number of
  valid days or years; the statutes' averaging and validation rules are
  documented above but not computed and the annual contribution ledger is not
  modelled.
- **Historical revalorisation series and automatic indexation.** The CNSS
  2002 and 2020 increases are applied only through the explicit historical
  flags described above; they are not inferred from the simulation month. For
  RCAR, only the statutory annual rate formula is computed from caller inputs.
  The package does not publish official salary-growth or CPI series, does not
  automatically apply multi-year revaluation to an already revalued SAMCR, and
  the one-year opt-in flag is not a full career correction.
- **Pécule and capitalisation.** The RCAR lump sum (contributions capitalised
  at 4.75 %, arrêté n° 168-78) is not computed: it needs the contribution
  history and exact amount mechanics are still a `point à vérifier`.
- **RCAR survivor pension.** The parameters for the 50 % spouse / 50 %
  orphan shares exist, but no `pension_survivants_rcar` variable is provided:
  the allocation when no spouse survives and the article 40 reversion rules
  remain to be verified against the *Bulletin officiel*.
- **CMR and complementary regimes.** Civil-servant pensions (CMR) and the
  RCAR complementary regime or CIMR contracts are separate schemes. Only the
  RCAR general regime and the CNSS base regime are modelled. The AMO
  contribution withheld on CNSS and RCAR pensions is modelled since PR #266;
  CMR/TNS pensioners are not covered and the survivor exemption is
  approximated by `pension_survivants_cnss > 0` (see
  [`coverage.md`](coverage.md)).
- **Work-accident and occupational-disease annuities** (loi n° 18-12, private
  insurance), and the family-allowance side of the CNSS.
- **The 108-day recent period for invalidity** is an input
  (`jours_assurance_douze_mois_invalidite`), not a reconstruction from a
  payroll history. CNSS survivor eligibility conditions (ages, student or
  apprentice status, marriage duration) are likewise represented by the
  caller-supplied eligible survivor counts rather than reconstructed.

## Parameters and dates

Every parameter file is dated in `openfisca_morocco/data/parameter_vintage.json`.
The CNSS rules start on 27 July 1972, the RCAR rules on 4 October 1977, the
statutory minimum pension on 1 January 1996 (loi 18-96 and décret 2-96-318;
old-age and invalidity pensions use no minimum before that date), the CNSS 2002
supplement on 1 July 2001 (Décret n° 2-01-2847, BO n° 4988), the RCAR revision
on 27 July 2021 (effective in the package on 19 August 2021), and the CNSS 2020
revalorisation with effect from 1 January 2020 (Décret n° 2-22-910, BO
n° 7344). The RCAR annual rate variable starts in 2022 (first full year; 2021
is a `point à vérifier`). Simulating a period before the first encoded date
raises `ParameterNotFoundError` instead of applying an anachronistic rate,
except the additive revalorisations, which are skipped before their own start
date.
