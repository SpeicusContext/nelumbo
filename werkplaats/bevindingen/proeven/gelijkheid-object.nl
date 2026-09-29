import nelumbo.logic
Color :: Object
Color ::= red, green, blue
Wrap :: Object
Wrap ::= w(<Color>)
Deep :: Object
Deep ::= d(<Wrap>)
Color c
w(red)=w(red)           ?
w(red)=w(green)         ?
d(w(red))=d(w(red))     ?
d(w(red))=d(w(green))   ?
w(c)=w(red)             ?
d(w(c))=d(w(red))       ?
