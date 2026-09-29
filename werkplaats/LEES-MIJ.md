# Werkplaats

Deze map bestaat alleen op branches onder `aiworkbench/`. Op `develop` en
`master` komt zij niet voor, en dat hoort zo te blijven.

## Twee werkstromen in één repository

**Die van het project.** `develop` en `master` volgen ModelingValueGroup/nelumbo
en blijven onaangeraakt. Een bijdrage aan het project is een branch die van
`origin/develop` geknipt is — nooit van de werkplaats.

**Die van ons.** `aiworkbench/main` is de stam; werk gebeurt op
`aiworkbench/<taak>`. Hier wonen de meetinstrumenten (de testlenzen), hun
rapporten en proefwerk. Niets hiervan gaat naar `origin`: dat is een publieke
fork op GitHub. De werkplaats staat lokaal en op `forgejo`.

Wat er wanneer en onder welke naam naar het project gaat, beslist de eigenaar.
Uit de werkplaats neemt niemand contact op met het project.

## Hoe het verkeer loopt

- **Hun werk naar ons:** `git fetch upstream`, dan `upstream/develop` *mergen*
  in `aiworkbench/main`. Niet rebasen: de sub-branches staan op de stam, en een
  rebase herschrijft de commits waarop zij staan. `upstream` wijst rechtstreeks
  naar ModelingValueGroup/nelumbo en kan alleen lezen. De fork `origin` loopt
  daardoor stil achter; sync hem pas wanneer er een bijdrage-branch naartoe
  gaat.
- **Ons werk naar hen:** `git switch -c bijdrage/<naam> origin/develop`, dan
  `git cherry-pick <commit>`. De cherry-pick is een nieuwe commit zonder
  werkplaats-geschiedenis.

## De grens wordt bewaakt

`werkplaats/hooks/pre-push` weigert een push naar een niet-toegestane remote
als de ref onder `aiworkbench/` valt, of als de commit afstamt van het
**anker** — de commit die dit bestand toevoegde. De rationale staat in de kop
van de hook.

### Installatie

De hook en zijn declaratie leven buiten versiebeheer, dus na een verse kloon
opnieuw:

```sh
cp werkplaats/hooks/pre-push .git/hooks/pre-push && chmod +x .git/hooks/pre-push
git config werkplaats.prefix aiworkbench/
git config werkplaats.toegestaan forgejo
git config werkplaats.anker "$(git log --format=%H --diff-filter=A -- werkplaats/LEES-MIJ.md | tail -1)"
```

Zonder declaratie sluit de hook elke push. Dat is de bedoeling.

Twee dingen horen bij dezelfde opzet en leven evenmin in versiebeheer:

```sh
# Het project van ModelingValueGroup, alleen-lezen. Het push-adres is bewust
# geen repository; hun tags komen niet mee (hun v*-tags starten een release).
git remote add upstream https://github.com/ModelingValueGroup/nelumbo.git
git remote set-url --push upstream GEEN-PUSH
git config remote.upstream.tagOpt --no-tags

# Zie §Bestanden die nooit in een commit horen.
git update-index --skip-worktree .claude/settings.local.json
```

### Wat de hook niet vangt

`git push --no-verify` slaat hem over. Hij bewaakt tegen vergeten, niet tegen
willen. En hij kijkt naar afstamming, niet naar inhoud: wie een werkplaats-
bestand met de hand in een bijdrage-branch kopieert, passeert.

## Bestanden die nooit in een commit horen

`.claude/settings.local.json` is getrackt in het project en wordt door de
harness lokaal gewijzigd (bijvoorbeeld door `/add-dir`, dat er een pad uit de
thuismap in schrijft). Met `skip-worktree` slaat git het bestand over: de
wijziging wordt niet gemeld en niet meegenomen. Commit desondanks per pad, nooit
met `git add -A` — de vlag leeft alleen op deze machine.

Past het project dit bestand zelf aan, dan weigert een merge met een melding
die het bestand noemt. Dan: `--no-skip-worktree`, `git stash`, mergen,
`git stash pop`, en de vlag terugzetten.

## Wat de build van het project met onze bestanden doet

De taak `:mvgcorrector` draait bij elke build mee en zet de LGPL-kop van het
project in bronbestanden die hem missen. Gemeten 2026-09-21: bij een kale
`./gradlew test` wijzigde hij niets. Volgens de `CLAUDE.md` van het project
corrigeert hij de kop automatisch; of hij dat ook doet bij een Java-bestand dat
wij toevoegen is niet gemeten. Controleer `git status` na de eerste build
waarin zo'n bestand meedraait.

## Metingen

`werkplaats/metingen/` bevat wat gemeten is, per datum, zonder duiding.

## Bevindingen

`werkplaats/bevindingen/` bevat de duiding: wat iemand in de code of in een
meting meent te zien, met per bevinding een status (vermoeden, getoetst,
weerlegd, voorgelegd). Op een meting kun je bouwen; een bevinding toets je
eerst. Zie `werkplaats/bevindingen/LEES-MIJ.md`.

## Onderzoek en plannen

`werkplaats/onderzoek/` bevat onderzoek met externe bronnen (methodologie-blok,
bronmarkers), `werkplaats/plannen/` de plannen voor de werkplaats zelf. Een
onderzoeksrapport is geen meting: de markers per claim zeggen wat gecontroleerd is.

## Gereedschap

`werkplaats/GEREEDSCHAP.md` zegt waarmee er gemeten wordt, met welke versies,
en vooral onder welke **vlaggen** — `-ea`, `PARALLEL_COLLECTIONS`,
`RANDOM_NELUMBO`, en welke tests meedraaiden. Drie keer bleek een uitkomst
niet van de code af te hangen maar van een instelling; een meting zonder haar
vlaggen is daarom geen meting. Lees dat bestand voordat je een meting
gebruikt.

## Lenzen

`werkplaats/lenzen/` bevat de meetinstrumenten. Elk init-script legt zich met
`./gradlew -I <script>` van buitenaf over de build van het project; de kop van
elk script zegt wat het meet, hoe je het draait en wat het niet zegt.
