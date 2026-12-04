sibling(X, Y) :- parent(P, X), parent(P, Y), X \= Y.
brother(X, Y) :- sibling(X, Y), man(X).
sister(X, Y) :- sibling(X, Y), woman(X).
child(X, Y) :- parent(Y, X).
son(X, Y) :- child(X, Y), man(X).
daughter(X, Y) :- child(X, Y), woman(X).
grandparent(X, Y) :- parent(X, Z), parent(Z, Y).
grandfather(X, Y) :- grandparent(X, Y), man(X).
grandmother(X, Y) :- grandparent(X, Y), woman(X).
grandchild(X, Y) :- grandparent(Y, X).
grandson(X, Y) :- grandchild(X, Y), man(X).
granddaughter(X, Y) :- grandchild(X, Y), woman(X).
uncle(X, Y) :- brother(X, Z), parent(Z, Y).
aunt(X, Y) :- sister(X, Z), parent(Z, Y).
nephew(X, Y) :- son(X, Z), sibling(Z, Y).
niece(X, Y) :- daughter(X, Z), sibling(Z, Y).
cousin(X, Y) :- parent(Z, X), parent(W, Y), sibling(Z, W), X \= Y.
husband(X, Y) :- spouse(X, Y), man(X).
wife(X, Y) :- spouse(X, Y), woman(X).
father(X, Y) :- parent(X, Y), man(X).
mother(X, Y) :- parent(X, Y), woman(X).