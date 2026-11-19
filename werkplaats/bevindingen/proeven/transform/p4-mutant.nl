// PROEF 4 - de mutatie als DECLARATIEVE KEUZE.
// Twee transforms op dezelfde syntaxis, onderscheiden door een literal.
// De "mutatie" is dan het wisselen van dat ene woord.
import nelumbo.integers

Richting :: Object
Richting ::= oplopend, aflopend

Root ::= "vergelijking" <OPERATOR> "is" <Richting> #100

OPERATOR op

vergelijking op is oplopend ::> {
    Boolean ::= <Integer> op <Integer> #30
    Integer a, b
    a op b <=> a > b
}

vergelijking op is aflopend ::> {
    Boolean ::= <Integer> op <Integer> #30
    Integer a, b
    a op b <=> a < b
}

vergelijking >> is aflopend

3 >> 2 ? [()][]
2 >> 3 ? [][()]
