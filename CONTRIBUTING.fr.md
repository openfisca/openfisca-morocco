# Contribuer

Merci de vouloir contribuer à OpenFisca Morocco ! :smiley:

Ce fichier reprend
[CONTRIBUTING.md](https://github.com/openfisca/openfisca-morocco/blob/main/CONTRIBUTING.md)
en français. La version anglaise reste la référence en cas de divergence ;
mettez les deux à jour ensemble. Le site de documentation inclut les deux
fichiers sur ses pages de contribution.

En bref : ouvrez d'abord une issue, suivez le
[GitHub Flow](https://guides.github.com/introduction/flow/) et
[SemVer](http://semver.org/), préfixez les titres d'issue et de pull request
par `[tier N]`, liez l'issue dans le corps de la pull request et ajoutez un
fragment de journal des changements quand vous modifiez des fichiers
fonctionnels.

## Commencer par une issue

Trouvez ou ouvrez une issue avant chaque pull request, y compris les pull requests de
release.

- Les titres d'issue et de pull request utilisent `[tier N] type(scope): summary`.
  Utilisez le palier applicable le plus élevé (voir
  [Paliers de relecture](#paliers-de-relecture)) ; sur une issue, le palier est
  provisoire et un relecteur peut le reclasser. Dans les formulaires d'issue,
  remplacez `N` par le palier provisoire et `scope` par la zone concernée.
- Valeurs de `type` courantes : `fix`, `feat`, `docs`, `refactor`, `test` et
  `chore`, par exemple `[tier 2] fix(ir): corriger la date de déduction familiale 2025`.
- Le palier décrit uniquement la profondeur de relecture. Ce n'est pas
  l'incrément de version de release ; voir
  [Version et journal des changements](#version-et-journal-des-changements).
- Les relecteurs vérifient le titre et le palier. Pour chaque pull request,
  la CI utilise `GH_TOKEN` pour vérifier que les numéros indiqués en texte
  brut après `Refs` ou `Closes` correspondent à de vraies issues GitHub et
  non à des pull requests.

## Pull requests

Nous suivons le [GitHub Flow](https://guides.github.com/introduction/flow/) :
toute contribution passe par une pull request vers la branche `main`.

Ouvrir une Pull Request signifie que vous voulez que ce code soit mergé. Pour
seulement en discuter, envoyez un lien vers votre branche avec vos questions
par le canal de communication de votre choix.

### Issue liée

Chaque pull request, y compris les pull requests de documentation, de release
et des bots, doit référencer une issue réelle dans son corps. Écrivez la
référence en texte brut avec le numéro réel de l'issue, hors blocs de code :
`Refs #123` ou `Closes #123`. Remplacez le numéro d'exemple par celui de l'issue.
Une URL seule, un numéro de pull request ou un exemple comme `#N` ne suffit pas.

- `Closes #123` uniquement si la pull request termine l'issue.
- Pour un travail partiel, écrivez `Refs #123` dans le corps uniquement.
  N'ajoutez pas l'issue dans la barre latérale Development : un lien manuel
  Development peut aussi clôturer l'issue à la fusion.
- Si un lien formel est requis pour un travail partiel, ouvrez une issue de
  tranche dédiée que la pull request termine (`Closes #124`) et référencez
  l'issue parente avec `Refs #123`.
- Les pull requests de release référencent chaque issue contributrice avec de
  simples références `Refs` et ne reclôturent jamais un travail déjà clôturé
  par une autre pull request.

### Paliers de relecture

Chaque pull request est classée dans l'un des trois paliers, indiqué dans son
titre. Reclassez le diff final avant la relecture et retenez le palier
applicable le plus élevé.

| Palier | Portée | Condition de fusion |
| --- | --- | --- |
| 1 | Changements non substantiels tels que mise en forme ou prose, sans changement légal, de calcul, d'interface ou de dépendance | 48 heures sans objection |
| 2 | Corrections de source ou de date correspondant exactement au texte officiel cité | 72 heures sans objection et un ping au relecteur |
| 3 | Changements de calcul ou d'interface, nouveaux paramètres, changements de dépendance ou tout ce qui demande interprétation | Approbation explicite d'un mainteneur, sans délai maximal |

Le délai d'attente commence lorsque la pull request est prête pour relecture,
qu'une relecture a été demandée et que la CI requise est verte. Revérifiez ces
trois points sur la tête actuelle avant de demander la fusion. Les délais
d'attente des paliers 1 et 2 ne sont disponibles que pour les collaborateurs
humains autorisés ; l'expiration du délai ne vaut pas approbation explicite et
ne remplace pas la relecture par les pairs.

Pour une correction de palier 2, citez la disposition opérante et la disposition
d'entrée en vigueur pertinente du *Bulletin officiel*, avec un lien direct vers
le PDF officiel se terminant par `#page=N` à côté de chaque citation.

Après cinq pull requests propres dans un palier, le délai du palier suivant
peut être réduit de moitié uniquement avec confirmation humaine. Le palier 3
n'est jamais dispensé : il demande toujours l'approbation explicite d'un
mainteneur, sans délai maximal. Toute objection renvoie le changement à une
relecture préalable. Les mainteneurs approuvent et fusionnent les pull requests.
Les agents ne peuvent ni approuver, ni fusionner, ni publier ; la fusion d'une
pull request de release approuvée déclenche le flux CD automatisé qui publie la
release.

### Relecture par les pairs

Chaque pull request doit être relue par quelqu'un d'autre que son auteur. Il
est interdit d'approuver sa propre pull request. La relecture par les pairs est
distincte des délais d'attente et de l'approbation explicite.

Pour aider les relecteurs, ajoutez une **explication claire** de vos changements
avec le modèle de pull request : issue liée, impact, tests et, pour un
changement cassant, étapes de migration. Exécutez les contrôles que vous
rapportez (par exemple `make test` et `uv run pre-commit run --all-files`) et
indiquez les commandes et leurs résultats.

En cas de changement cassant, vous **devez** fournir des instructions de
migration sous un titre `## Migration:` dans le corps de la pull request et
dans le fragment `changelog.d/<issue>.md`. Indiquez ce qui a été déprécié, ce
qui a changé, et les étapes concrètes pour adapter son code à la nouvelle
version.

## Version et journal des changements

Nous suivons la spécification semantic versioning : la compatibilité de l'API
détermine la version de release, indépendamment du palier de relecture.

- `patch` : corriger ou améliorer un calcul existant.
- `minor` : ajouter une variable ou une autre capacité rétrocompatible.
- `breaking` : renommer ou supprimer une variable ou changer une interface.
  (Pour une version 0.x, un changement cassant peut sortir en incrément mineur ;
  indiquez l'intention dans le marqueur du fragment.)

### Fragments du journal des changements

Ne modifiez pas `CHANGELOG.md` et ne changez pas la version de `pyproject.toml`
à la main dans une pull request de fonctionnalité ou de correction.

Chaque pull request de fonctionnalité ou de correction ajoute
`changelog.d/<issue>.md`. La première ligne est un marqueur d'incrément,
`<!-- bump: patch -->`, `<!-- bump: minor -->` ou `<!-- bump: breaking -->` ;
les lignes suivantes sont des puces qui décrivent le changement du point de vue
de l'utilisateur :

```markdown
<!-- bump: patch -->
- **Category**: concise description of the change (#123).
```

Précisez les périodes concernées avec les bornes au jour près
(`from 01/01/2017`, pas `from 2017`) et les zones concernées par le chemin
relatif des fichiers modifiés sans l'extension `.py`. Ajoutez une puce
distincte par changement dans une même pull request.

Un changement cassant utilise `<!-- bump: breaking -->` et demande des
instructions de migration sous un titre `## Migration:` dans le fragment et
dans le corps de la pull request.

### Pull requests de release

Une pull request de release est générée avec le titre
`[tier 3] chore(release): prepare X.Y.Z`. Son corps référence chaque issue
contributrice avec de simples références `Refs` et ne reclôture jamais un
travail déjà clôturé par une autre pull request. Elle est relue au palier 3 et
demande l'approbation explicite d'un mainteneur ; la fusion de la pull request
de release approuvée déclenche le flux CD automatisé qui publie la release.
Aucun agent ne peut approuver, fusionner ou publier. Voir
[changelog.d/README.md](https://github.com/openfisca/openfisca-morocco/blob/main/changelog.d/README.md)
pour les fragments et l'outillage de release.
