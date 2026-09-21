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

- **Hun werk naar ons:** `git fetch origin`, dan `origin/develop` *mergen* in
  `aiworkbench/main`. Niet rebasen: de sub-branches staan op de stam, en een
  rebase herschrijft de commits waarop zij staan.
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

### Wat de hook niet vangt

`git push --no-verify` slaat hem over. Hij bewaakt tegen vergeten, niet tegen
willen. En hij kijkt naar afstamming, niet naar inhoud: wie een werkplaats-
bestand met de hand in een bijdrage-branch kopieert, passeert.

## Bestanden die nooit in een commit horen

`.claude/settings.local.json` is getrackt in het project en wordt door de
harness lokaal gewijzigd (bijvoorbeeld door `/add-dir`). Commit daarom per pad,
nooit met `git add -A`.
