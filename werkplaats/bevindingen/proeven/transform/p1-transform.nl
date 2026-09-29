// PROEF 1 - werkt het transform-mechanisme, en kan een NAME in een
// gegenereerde REGEL geplakt worden (niet alleen in een fact)?
import nelumbo.integers

Root ::= "dubbel" <NAME> #100

NAME n

dubbel n ::> {
    private Boolean ::= n(<Integer>,<Integer>)
    Integer a, b
    n(a,b) <=> b=a+a
}

dubbel twee

Integer r
twee(3,r) ? [(r=6)][..]
