// PROEF 3 - DE BESLISSENDE. Twee operatoren geplakt: een in de gegenereerde
// SYNTAXIS, een in de gegenereerde REGEL. Een mutatie is dan niets anders dan
// een ander tweede argument.
import nelumbo.integers

Root ::= "vergelijking" <OPERATOR> "betekent" <OPERATOR> #100

OPERATOR op, basis

vergelijking op betekent basis ::> {
    Boolean ::= <Integer> op <Integer> #30
    Integer a, b
    a op b <=> a basis b
}

vergelijking >> betekent >

3 >> 2 ? [()][]
2 >> 3 ? [][()]
