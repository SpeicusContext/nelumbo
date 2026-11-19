// Bug: equality between generic struct terms nested two levels deep does not
// bind the variable: box(box(c))=box(box(red)) stays unknown instead of c=red.
// One level deep binds, and the non-generic struct binds at both levels.
import nelumbo.logic

Color :: Object
Color ::= red, green, blue
Type T
Box<T> :: Object
struct Box<T> ::= box(<T>)

Color c

box(c)=box(red)           ? [(c=red)][..]
box(box(c))=box(box(red)) ? [(c=red)][..]
