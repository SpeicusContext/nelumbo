// PROEF 6 - is een term via een variabele te ONTLEDEN?
// Een mutatie moet een bestaande constructie uit elkaar halen.
import nelumbo.logic
Color :: Object
Color ::= red, green, blue
Wrap  :: Struct
Wrap  ::= w(<Color>)

Color c
Wrap  x

// eerst binden, daarna ontleden:
x=w(red) & x=w(c) ? [(x=w(red),c=red)][..]
