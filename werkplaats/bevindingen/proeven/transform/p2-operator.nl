// PROEF 2 - kan een OPERATOR geplakt worden waar deHet.nl een NAME plakt?
// Dat is de kern: een mutatie verandert een OPERATOR, niet een naam.
import nelumbo.integers

private Boolean ::= mijngt(<Integer>,<Integer>)
Integer x, y
mijngt(x,y) <=> x>y

Root ::= "vergelijking" <OPERATOR> "is" <NAME> #100

OPERATOR op
NAME     f

vergelijking op is f ::> {
    Boolean ::= <Integer> op <Integer> #30
    Integer a, b
    a op b <=> f(a,b)
}

vergelijking >> is mijngt

3 >> 2 ? [()][]
2 >> 3 ? [][()]
