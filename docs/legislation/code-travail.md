# Code du travail: pay items, overtime, paid leave and SMIG/SMAG

This page documents the labour-code pay items computed on the `Person` entity
for **monthly** or **annual** periods from **July 2004**:

- the statutory **seniority bonus** (*prime d'ancienneté*, art. 350) and its
  reconstruction from `date_embauche` and assimilated periods (arts. 351–352);
- the statutory **severance pay** (*indemnité de licenciement*, arts. 52–58);
- **termination pay items**: notice indemnity (arts. 43 and 51, décret
  n° 2-04-469), damages for abusive dismissal (art. 41), the 100 % increase
  for staff representatives (art. 58), the retirement exclusion (art. 60) and
  gross-misconduct exclusion (art. 61);
- **overtime** pay, agricultural bands and the enforced annual cap (arts.
  196–202, décret n° 2-04-570);
- **paid leave** accrual, days taken, leave indemnity and end-of-contract
  balance (arts. 231–255);
- the **SMIG and SMAG** floors, their part-time prorating and compliance checks
  (arts. 356–358).

The rules are encoded from Loi n° 65-99 portant Code du travail (BO n° 5167 du
8 décembre 2003, complété par le BO n° 5210), décret n° 2-04-570 du
29 décembre 2004 (BO n° 5280) and décret n° 2-04-469 du 29 décembre 2004
(BO n° 5280, p. 23) for notice periods. The Code entered into force on
**8 June 2004**, six months after publication (article 589); the model starts
in July 2004, the first full month and the start of the SMIG/SMAG series.
Notice periods are modelled from **January 2005**: décret n° 2-04-469 has no
express entry-into-force article, so 1 January 2005 is a modelling choice
aligned on décret n° 2-04-570. The SMIG and SMAG series are taken from the
decrees fixing the non-agricultural and agricultural minimum wages (arts.
356–358), including décret n° 2.24.1122 for 2025 (BO n° 7367) and décret
n° 2.25.983 for 2026 (BO n° 7469); the 2025 and 2026 SMAG increases take
effect on 1 April.

## Gross pay and taxable pay

`salaire_brut_global` is the CGI article 56 gross salary. When it is not
supplied directly, it is assembled from:

```
salaire_brut_global = salaire_de_base
                    + prime_anciennete_legale
                    + remuneration_heures_supplementaires
                    + avantages_en_nature
                    + indemnite_frais_professionnels
```

Each item enters a different base:

| Item | Gross (`salaire_brut_global`) | IR base (`salaire_brut_imposable`) | Forfait base (art. 59) | CNSS base (`salaire_brut`) |
|---|---|---|---|---|
| `salaire_de_base` | yes | yes | yes | caller |
| `prime_anciennete_legale` | yes | yes | yes | caller |
| `remuneration_heures_supplementaires` | yes | yes | yes | caller |
| `avantages_en_nature` | yes (art. 56) | yes (art. 56) | **no** (art. 59-I-A) | caller |
| `indemnite_frais_professionnels` | yes | **no** (art. 57-1°) | no | caller |
| `elements_exoneres` | caller | **no** (art. 57) | no | caller |

`salaire_brut` (the CNSS/AMO base) is always a caller input: the package does
not derive it from the gross. Dahir n° 1-72-184 art. 19 bases contributions on
all remuneration, including allowances, bonuses, gratuities and benefits in
cash or kind, with no expense-allowance exclusion. The caller is responsible
for its own ceiling and exclusions.

`salaire_brut_imposable` is the annual gross minus `elements_exoneres` and the
justified expense allowance. `frais_professionnels` (annual) and
`frais_professionnels_mensuel` then apply the article 59 rates to that taxable
base **minus the benefits in kind**, because article 59-I-A excludes
"avantages en argent ou en nature" from the forfait base.

## Seniority and its reconstruction (arts. 350–353)

Article 350 sets step rates, not marginal rates. The rate applies to the whole
base once the threshold is reached:

| Service | Rate |
|---|---|
| less than 2 years | 0 % |
| 2 years | 5 % |
| 5 years | 10 % |
| 12 years | 15 % |
| 20 years | 20 % |
| 25 years | 25 % |

The base is `salaire_de_base`. Article 353 defines the legal base as salary,
accessories and overtime increases, excluding family allowances, tips (except
for employees paid only in tips), gratuities, profit sharing, expense
reimbursements and similar items. The package does not decompose those
elements: the caller aggregates the article 353 base in `salaire_de_base`.

The bonus is one of the components of `salaire_brut_global` (see
[Gross pay and taxable pay](#gross-pay-and-taxable-pay)), so it automatically
enters the IR and monthly-withholding pipelines. If the caller supplies
`salaire_brut_global` directly, that input overrides the formula and must
already include the bonus. The bonus is not added to `salaire_brut`, the
CNSS/AMO base; include it there as well when it is subject to contributions.

`anciennete_annees` can still be supplied directly as a monthly input. When it
is not supplied, its formula reconstructs it from `date_embauche` (an
`ETERNITY` date input; the sentinel `1970-01-01` means "not supplied"):

```
anciennete_annees = completed months since date_embauche / 12
                  + periodes_assimilees_anciennete_annees
```

The difference is counted in calendar months, both values are floored at
zero, and a direct `anciennete_annees` input overrides the formula. The
formula covers service since the hire date; periods that a hire date cannot
show — article 352 assimilated periods (contract suspension under article 32,
paid leave, temporary closure by force majeure or administrative/judicial
decision) and article 351 earlier non-contiguous service with the same
employer — are supplied in `periodes_assimilees_anciennete_annees`. The caller
must exclude service already compensated by a prior severance payment
(article 351). For workers paid by commission or turnover, article 354 bases
the bonus on the average net wage of the three months before entitlement; the
caller puts that base in `salaire_de_base`.

## Severance pay (arts. 52–58)

Article 52 opens the right after **six months** in the same enterprise. Article
53 grants, for each year or fraction of a year of effective service:

| Service | Hours of salary per year |
|---|---|
| first 5 years | 96 |
| years 6 to 10 | 144 |
| years 11 to 15 | 192 |
| beyond 15 years | 240 |

A fraction of a year counts as a full year. Article 55 sets the reference wage
as the average wage earned during the **52 weeks preceding termination**.
Article 56 floors it at the legal minimum wage, and article 57 defines the
severance base. The model uses:

```
assiette_indemnite_licenciement =
    max(salaire_brut_global − avantages_en_nature
        − indemnite_frais_professionnels, 0)
salaire_moyen_52_semaines =
    average assiette over the 12 calendar months before termination
salaire_reference =
    max(salaire_moyen_52_semaines, prorated SMIG or SMAG)
heures_travaillees = 191 h (non-agricultural) or 208 h (agricultural),
                      capped at the full-time reference and prorated for part time
salaire_horaire = salaire_reference / heures_travaillees
heures = 96 × min(years, 5)
       + 144 × min(max(years − 5, 0), 5)
       + 192 × min(max(years − 10, 0), 5)
       + 240 × max(years − 15, 0)
indemnite_licenciement_legale =
    heures × salaire_horaire × (1 + 100 % if staff representative)
```

The right is conditioned on `licenciement_sans_faute` (articles 52 and 61: a
dismissal for grave misconduct gives no severance, notice or damages).
`assiette_indemnite_licenciement` defaults to the article 57 base by removing
benefits in kind and expense allowances from `salaire_brut_global`; it can be
overridden directly to remove the other article 57 exclusions (responsibility
allowances except team/group heads, arduous/dangerous work, difficult areas,
temporary higher-category replacement, commissions and gratuities). The
52-week period is approximated by the 12 prior calendar months (both contain
one year, but the model has monthly data). When `date_embauche` is supplied,
months before the hire date are left out of the average; when no prior
history is supplied at all, the termination month's base is used as a
fallback. `representant_salaries_en_mandat` doubles the article 53 severance
for a staff delegate or union representative dismissed during their mandate
(article 58).

## Notice pay, damages and termination exclusions (arts. 41, 43, 51, 59–61)

The `marche_travail.rupture_contrat.preavis` parameters encode décret n° 2-04-469 (article 1):

| Category | Less than 1 year | 1 to 5 years | More than 5 years |
|---|---|---|---|
| Cadres and assimilated (`salarie_cadre = True`) | 1 month | 2 months | 3 months |
| Employees and workers (`salarie_cadre = False`) | 8 days | 1 month | 2 months |

`indemnite_preavis` is due when `licenciement_sans_faute` is true,
`preavis_respecte` is false (notice not worked or paid) and the employee is
not excluded by article 60. `licenciement_sans_faute` is an explicit input;
when it is not supplied and `licenciement_abusif` is true, the model treats the
dismissal as non-gross-misconduct (article 61 only excludes gross misconduct),
while an explicit `licenciement_sans_faute = False` still overrides. The
indemnity equals the wage the worker would have earned during the notice
period (article 51). The 8-day employee period is converted to a month fraction
using the 26-working-day month of article 238. The `indemnite_preavis` formula
raises before January 2005 because the schedule of décret n° 2-04-469 is not
extended backwards to the repealed 1951/1975 texts.

`dommages_interets_licenciement_abusif` implements article 41: when
`licenciement_abusif` is true and the dismissal is not a gross-misconduct
dismissal (same `licenciement_sans_faute` rule), damages equal 1.5 months of
`salaire_brut_global` per year or fraction of service, capped at 36 months. Article 60 sets `exclusion_article_60 = True` when the employee is
entitled to an old-age pension at retirement age under article 526
(`droit_pension_vieillesse_art526`), unless a more favourable contract,
collective agreement or internal rules apply (`regime_plus_favorable_art60`).
The exclusion removes the article 59 items — notice indemnity and
abusive-dismissal damages — but **not** the article 53 severance.

The loss-of-employment allowance mentioned in article 59 is not quantified by
the Code du travail. It is operated through the CNSS *indemnité pour perte
d'emploi* (IPE) created by loi n° 03-14, which is already modelled in
`variables/prestations/contributives/indemnite_perte_emploi.py` and documented in
[`indemnite-perte-emploi.md`](indemnite-perte-emploi.md). No separate
employer-paid variable is added, and the two modules are not automatically
summed, to avoid double counting. The optional article 255 offset of leave
compensation against notice indemnity is not applied automatically.

## SMIG, SMAG, part-time prorating and historical textile SMIG

`smig_horaire` and `smig_mensuel` are dated from July 2004. The monthly amount
is the hourly rate × 191 hours (`marche_travail.smig.heures_mensuelles`). At the time of
writing:

| From | Hourly (MAD) | Monthly, 191 h (MAD) |
|---|---|---|
| 2023-09-01 | 16.29 | 3 111.39 |
| 2025-01-01 | 17.10 | 3 266.10 |
| 2026-01-01 | 17.92 | 3 422.72 |

`salaire_conforme_smig` is a monthly boolean comparing `salaire_brut_global`
with the applicable prorated hourly minimum. At the exact centime the check
allows a half-centime numerical tolerance: an annual amount divided by twelve
can be stored a fraction below the published monthly SMIG in float32. The
tolerance cannot flip a verdict at a whole centime.

`marche_travail.smag` encodes the agricultural minimum daily cash wage
(`smag_journalier`, 2004–2026, excluding benefits in kind per art. 357) and its
26-day monthly reference (`smag_mensuel = smag_journalier × 26`, modelling
convention aligned with art. 184's 2 496 h/year and CNSS practice; art. 238
also gives 208 hours = one agricultural work month). Note that the 2025 and
2026 decrees stagger SMAG increases to **1 April** (`93.00 DH/day` on
`2025-04-01`, `97.44 DH/day` on `2026-04-01`). `salaire_conforme_smag` checks
`salaire_brut_global − max(avantages_en_nature, 0)` against the agricultural
minimum, and setting `secteur_agricole = True` switches the CNSS family
allowance 60 % floor (`remplit_condition_salaire_af`) to `smag_mensuel`
(Décret n° 2-08-358, art. 2).

The Moroccan Labour Code does not regulate part-time work. The model therefore
prorates the statutory hourly/daily minima of article 358 using the monthly
hours or days actually worked:

| Input | Meaning | Default / cap |
|---|---|---|
| `heures_travail_mensuelles` | Monthly hours, non-agricultural worker | `0` = full time (191 h); capped at 191 h |
| `jours_travail_mensuels` | Monthly days, agricultural worker | `0` = full time (26 days); capped at 26 days |

`salaire_conforme_smig` compares the gross against
`smig_horaire × min(heures, 191)`, and `salaire_conforme_smag` compares cash
pay against `smag_journalier × min(jours, 26)`. The same proration feeds the
article 56 severance floor and the 191/208-hour divisor. This is a modelling
choice based on the hourly/daily basis of article 358, not a quoted part-time
statute; the caller remains responsible for supplying the actual part-time
gross.

`marche_travail.smig_textile` preserves the historical 2008–2013 transitional
textile and clothing sector hourly rates (Décrets n° 2-08-292 art. 3 and
n° 2-11-247 art. 3), deactivated from `2014-07-01` upon permanent convergence
with the general SMIG (Décret n° 2-14-343).

## Overtime (arts. 196–202 and décret n° 2-04-570)

Overtime pay is built from four hour inputs, one per article 201 band. The
same premium rates apply in both sectors, but the day/night time bands differ:

| Variable | Non-agricultural band | Agricultural band | Increase |
|---|---|---|---|
| `heures_supplementaires_jour` | 6 h–21 h, working day | 5 h–20 h, working day | 25 % |
| `heures_supplementaires_nuit` | 21 h–6 h, working day | 20 h–5 h, working day | 50 % |
| `heures_supplementaires_repos_jour` | 6 h–21 h, weekly rest day | 5 h–20 h, weekly rest day | 50 % |
| `heures_supplementaires_repos_nuit` | 21 h–6 h, weekly rest day | 20 h–5 h, weekly rest day | 100 % |

The hourly rate is the article 202 base divided by **191** monthly hours in
non-agricultural activities or **208** in agriculture (art. 238):

```
taux_horaire = assiette_heures_supplementaires / (191 or 208)
remuneration = (retained hours × taux_horaire)
             + (retained hours weighted by the band increases × taux_horaire)
```

`assiette_heures_supplementaires` is the caller's aggregation of salary and
accessories, excluding family allowances, tips and expense reimbursements
(art. 202). Nightly rests are classified by the caller according to the sector
band. Negative hour inputs are clamped to zero.

The annual cap of décret n° 2-04-570, article 2 (80 hours, or 100 hours with
the agreement of the staff delegates in `accord_delegues_heures_supplementaires`)
is now enforced on pay:

- `heures_supplementaires_excedees` is the month's overtime above the remaining
  annual cap, counting the months already elapsed in the calendar year;
- `heures_supplementaires_retenues` is the month's declared overtime minus the
  excess; `majoration_heures_supplementaires` and
  `remuneration_heures_supplementaires` use only the retained hours;
- `heures_supplementaires_annuelles` sums the declared monthly bands over the
  year and `heures_supplementaires_conformes` remains a boolean reporting
  whether the annual total respects the cap.

Excess hours are therefore excluded from computed pay and reported, without
pretending that the employer may lawfully assign them. The cap is enforced
from **January 2005** (`DEBUT_PLAFOND_HEURES_SUPPLEMENTAIRES`, the modelling
choice for décret n° 2-04-570): before that date
`heures_supplementaires_excedees` is zero, all declared hours are retained,
and `heures_supplementaires_conformes` reports `True` because no annual cap is
encoded for the earlier regime, which is a *point à vérifier*. Annual
aggregation for 2004 covers only July–December. When the cap is exceeded, the
retained share is applied pro rata to the declared bands in
`majoration_heures_supplementaires` (the decree does not rank bands); this
pro-rata retention is a modelling choice.

## Paid leave (arts. 231–255)

`conges_jours_acquis` (annual) accrues, per month of service, 1.5 working days
after six months of service, or 2 days for an employee under 18 (art. 231).
Each complete five-year period of service adds 1.5 days, and the total is
capped at 30 days (art. 232). The formula assumes a full year of service and a
leave year aligned with the calendar year; it does not reconstruct partial
years from a hire date.

Leave taken is tracked with `jours_conges_pris` (monthly input) and
`jours_conges_pris_annee` (annual sum). `conges_jours_restants` is the annual
balance `conges_jours_acquis − jours_conges_pris_annee`, floored at zero.

`assiette_indemnite_conges_payes` is the remuneration the worker would have
received while working, including salary and accessories in cash or in kind
and excluding expense reimbursements (arts. 249–250). The leave indemnity is:

```
indemnite_conges_payes =
    jours_conges_pris × assiette_indemnite_conges_payes / 26
```

where 26 working days equal one month of actual work (art. 238).

At the end of the contract (`fin_contrat = True` in the termination month),
`indemnite_conges_payes_solde_contrat` compensates untaken leave. An employee
with at least one month of effective work is eligible (art. 252). For an
employee who has acquired annual leave (six months of service under art. 231),
the compensation is the annual entitlement prorated to the months of the
calendar leave year worked up to termination (the starting-month fraction
counts as a full month under art. 251), less days already taken in that year,
floored at zero. This assumes leave earned in earlier years was taken; prior
carryover balances are not reconstructed. For a shorter period, the article
252 formula applies: 1.5 days per month of actual work (2 days under 18),
counting any fraction of the starting month as a full month (art. 251), less
days taken. Without a hire date the model converts `anciennete_annees` into
complete months and counts January to the termination month for the current
year. Compensation is due regardless of the reason for termination (art. 254).

## Example

```python
from openfisca_core.simulations import SimulationBuilder
from openfisca_morocco import CountryTaxBenefitSystem

tbs = CountryTaxBenefitSystem()
simulation = SimulationBuilder().build_from_dict(
    tbs,
    {
        "persons": {
            "Salarie": {
                "salaire_de_base": {"2025-01": 6000},
                "anciennete_annees": {"2025-01": 6},
                "licenciement_sans_faute": {"2025-01": True},
            }
        }
    },
)

print(simulation.calculate("prime_anciennete_legale", "2025-01"))  # [600.]
print(simulation.calculate("salaire_brut_global", "2025-01"))  # [6600.]
print(simulation.calculate("indemnite_licenciement_legale", "2025-01").round(2))
# [21562.3]
print(simulation.calculate("salaire_conforme_smig", "2025-01"))  # [ True]
```

An annual `salaire_de_base` is divided over the months like the other salary
inputs.

## Limitations

- **Article 353 base is caller-built.** The package does not sort salary
  components into the included and excluded categories; `salaire_de_base` is
  the caller's aggregation.
- **52-week average approximated by 12 months.** Article 55 refers to the 52
  weeks before termination; the model averages the 12 prior calendar months on
  `assiette_indemnite_licenciement`. With constant pay the two coincide. The
  caller must supply monthly salary history; without `date_embauche` the
  denominator is the 12 prior calendar months (capped to July 2004), so an
  omitted prior month counts as zero, and when no prior month has a positive
  value the termination month is used as a fallback. With `date_embauche`,
  months before the hire date are excluded from both numerator and
  denominator.
- **Article 57 exclusions beyond benefits in kind and expenses are caller
  overrides.** The default base removes `avantages_en_nature` and
  `indemnite_frais_professionnels`; responsibility, arduous/dangerous,
  difficult-area, temporary-replacement, commission and gratuity exclusions
  require supplying `assiette_indemnite_licenciement` directly (or building
  `salaire_brut_global` without them).
- **Only statutory termination pay.** Contractual or collective provisions
  more favourable than article 53 or article 41 are not computed.
- **Dismissal flags apply to the termination month.** `licenciement_sans_faute`,
  `preavis_respecte`, `licenciement_abusif`, `fin_contrat` and
  `representant_salaries_en_mandat` should be set only for the month of the
  termination event, not for the whole employment.
- **Article 59 loss-of-employment allowance is the CNSS IPE.** The Code does
  not quantify an employer-paid amount; the CNSS IPE (loi n° 03-14) is modelled
  separately in [`indemnite-perte-emploi.md`](indemnite-perte-emploi.md). The
  two modules are not automatically summed. The optional article 255 offset of
  leave compensation against notice indemnity is not modelled.
- **Notice periods start in January 2005.** Décret n° 2-04-469 is silent on
  entry into force; January 2005 is a modelling choice aligned on décret
  n° 2-04-570, and the pre-2005 repealed notice texts are not encoded.
  Collective dismissal procedures and the prior mandatory reconciliation
  referred to by article 41 are not modelled.
- **Seniority is reconstructed at month granularity.** `date_embauche` counts
  calendar months, ignores hire days, and only covers continuous service from
  the hire date. Article 352 assimilated periods and non-contiguous service
  under article 351 are supplied through
  `periodes_assimilees_anciennete_annees`; periods already compensated by a
  prior severance must be excluded by the caller. The three-month average net
  wage for commission/turnover workers (article 354) is not reconstructed.
- **Contractual seniority schemes.** Article 350 does not apply when the
  contract, internal rules or collective agreement already base pay on
  seniority. The model always applies the statutory steps, so a caller in that
  case should supply `salaire_brut_global` directly instead of
  `salaire_de_base`; the direct input overrides the bonus formula.
- **Part-time is a modelling choice.** The Labour Code has no part-time
  regime. The SMIG/SMAG minimum and the article 56 severance floor use the
  monthly hours/days inputs, capped at 191 h / 26 days; the caller supplies the
  actual part-time gross. Partial-month or annualised schedules are not
  reconstructed.
- **Paid leave is calendar-year accrual.** `conges_jours_acquis` assumes a
  full year of service and a leave year aligned with the calendar year; the
  end-of-contract balance prorates it to the months of the current calendar
  year worked, but prior-year carryover, article 251 compensation over the two
  preceding years, article 235 public-holiday/sickness extensions, article 240
  split rules, article 253 seasonal/intermittent workers and the article 261
  unseizability rule are not modelled. The article 255 offset is optional and
  not applied.
- **Agricultural overtime bands are input-classified.** `secteur_agricole`
  switches the hourly divisor to 208 h and selects the agricultural
  parameters; the caller assigns hours to the agricultural 5 h–20 h and
  20 h–5 h bands. The annual 2 496 h distribution, daily 10 h limit and
  works-of-national-interest exception (décret n° 2-04-570 art. 1) are not
  modelled.
- **Overtime cap enforcement caps pay, not work assignment.** Hours beyond the
  80/100-hour annual cap are excluded from computed pay and reported through
  `heures_supplementaires_excedees` and `heures_supplementaires_conformes`;
  sanctions, administrative authorisation and compensatory rest are not
  modelled. Before January 2005 no cap is enforced (earlier regime: *point à
  vérifier*), and the excess is retained pro rata across bands.
- **Seasonal family-allowance averages are explicit inputs.** The package
  models SMAG and the agricultural CNSS family-allowance floor, but does not
  reconstruct seasonal averages from payroll history: eligibility requires
  explicit `travailleur_saisonnier_af` and average inputs
  (`salaire_moyen_saisonnier_12_mois_af`, `salaire_moyen_saisonnier_6_mois_af`).
- **Benefits in kind and allowances are inputs.** `avantages_en_nature` is the
  employer's real-value assessment (art. 58-I); `indemnite_frais_professionnels`
  must contain only the justified fraction. The package cannot verify either.
- **The CNSS base is caller-built.** `salaire_brut` is not derived from the
  gross; see [Gross pay and taxable pay](#gross-pay-and-taxable-pay).
- **Monthly withholding is a payroll estimate.** The pay items feed
  `salaire_brut_global`, but the annual IR assessment and the monthly
  withholding keep the limits described in [coverage](coverage.md).
