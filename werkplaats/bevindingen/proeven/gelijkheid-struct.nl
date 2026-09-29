import nelumbo.logic
Color :: Object
Color ::= red, green, blue
Wrap :: Struct
Wrap ::= w(<Color>)
Deep :: Struct
Deep ::= d(<Wrap>)
Color c
w(red)=w(red)           ?
w(red)=w(green)         ?
d(w(red))=d(w(red))     ?
d(w(red))=d(w(green))   ?
w(c)=w(red)             ?
d(w(c))=d(w(red))       ?
