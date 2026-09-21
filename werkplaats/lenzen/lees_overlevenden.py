#!/usr/bin/env python3
"""Leeshulp: de bron van elke methode met overlevende mutanten, per pakket.

WAAROM DIT BESTAAT
  Een overlevende mutant is een plek om te kijken, geen oordeel. Dat kijken is
  leeswerk, en leeswerk op naam of op aantal gaat mis (zie
  werkplaats/bevindingen/20260922-pseudo-getest-gelezen.md, §wat er eerst
  misging). Dit script haalt per methode de broncode op en zet achter elke
  regel welke mutanten daar overleefden, zodat lezen het hele geval laat zien.

WAT HET OVERSLAAT
  Methoden die Descartes al als pseudo- of deels getest aanmerkte; die zijn
  apart gelezen.

GEBRUIK (vanuit de wortel; verwacht de rapporten van de twee kern-runs onder
build/lenzen/diepte-kern/ en build/lenzen/oracle-kern/)
  python3 werkplaats/lenzen/lees_overlevenden.py logic
  python3 werkplaats/lenzen/lees_overlevenden.py syntax
  Pakketnamen: logic, syntax, lang, patterns, datetime, collections, integers,
  rationals, strings, of '(wortel)'.
"""
import sys, re, collections, xml.etree.ElementTree as ET
sys.path.insert(0,'werkplaats/lenzen'); import oracle_descartes as od
from pathlib import Path
pakket=sys.argv[1]
gelezen={(x.klasse,x.naam,x.beschrijving) for x in od.lees(Path('build/lenzen/oracle-kern/mutations.xml')) if x.soort in('pseudo-getest','deels getest')}
per=collections.defaultdict(list); alle=collections.Counter()
for m in ET.parse('build/lenzen/diepte-kern/mutations.xml').getroot().iter('mutation'):
    k=(m.findtext('mutatedClass'),m.findtext('mutatedMethod'),m.findtext('methodDescription'))
    alle[k]+=1
    if m.get('status')=='SURVIVED' and k not in gelezen:
        per[k].append((int(m.findtext('lineNumber')), m.findtext('mutator').split('.')[-1].replace('Mutator',''), (m.findtext('description') or '')[:60]))
def pk(c):
    p=c.replace('org.modelingvalue.nelumbo.',''); return p.split('.')[0] if '.' in p else '(wortel)'
sel=sorted((k for k in per if pk(k[0])==pakket), key=lambda k:(k[0],min(l for l,_,_ in per[k])))
print(f"pakket {pakket}: {sum(len(per[k]) for k in sel)} overlevenden in {len(sel)} methoden")
for i,k in enumerate(sel,1):
    p=Path('src/main/java')/(k[0].split('$')[0].replace('.','/')+'.java'); regels=p.read_text(encoding='utf-8').splitlines()
    ls=sorted(per[k]); lo,hi=ls[0][0],ls[-1][0]
    a=lo-1
    if not k[1].startswith('lambda$'):
        while a>0 and not re.search(r'\)\s*(throws [\w., ]+)?\s*\{\s*$', regels[a]): a-=1
    else: a=max(0,lo-3)
    b=min(len(regels), max(hi+2, a+3)); b=min(b, a+45)
    merk=collections.defaultdict(list)
    for l,mu,_ in ls: merk[l].append(mu)
    print(f"\n##### {i}/{len(sel)}  {k[0].replace('org.modelingvalue.nelumbo.','')}.{k[1]}   {len(ls)} van {alle[k]} mutanten overleven")
    for n in range(a,b):
        t=('   <<< '+', '.join(merk[n+1])) if n+1 in merk else ''
        print(f"{n+1:>5}  {regels[n]}{t}")
