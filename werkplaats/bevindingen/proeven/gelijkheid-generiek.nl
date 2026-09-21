import nelumbo.logic
Color :: Object
Color ::= red, green, blue
Type T
Box<T> :: Struct
Box<T> ::= box(<T>)
Color c
box(red)=box(red)             ?
box(box(red))=box(box(red))   ?
box(box(red))=box(box(green)) ?
box(c)=box(red)               ?
box(box(c))=box(box(red))     ?
