father(X, Y) :- man(X), parent(X, Y).
mother(X, Y) :- woman(X), parent(X, Y).

child(X, Y) :- parent(Y, X).
son(X, Y) :- man(X), child(X, Y).
daughter(X, Y) :- woman(X), child(X, Y).

sibling(X, Y) :- parent(Z, X), parent(Z, Y), X \= Y.
brother(X, Y) :- man(X), sibling(X, Y).
sister(X, Y) :- woman(X), sibling(X, Y).

grandparent(X, Y) :- parent(X, Z), parent(Z, Y).
grandfather(X, Y) :- man(X), grandparent(X, Y).
grandmother(X, Y) :- woman(X), grandparent(X, Y).

grandchild(X, Y) :- grandparent(Y, X).
grandson(X, Y) :- man(X), grandchild(X, Y).
granddaughter(X, Y) :- woman(X), grandchild(X, Y).

uncle(X, Y) :- brother(X, Z), parent(Z, Y).
aunt(X, Y) :- sister(X, Z), parent(Z, Y).

nephew(X, Y) :- man(X), sibling(X, Z), child(X, Z).
niece(X, Y) :- woman(X), sibling(X, Z), child(X, Z).

cousin(X, Y) :- parent(Z, X), parent(W, Y), sibling(Z, W).

spouse(X, Y) :- spouse(Y, X).
husband(X, Y) :- man(X), spouse(X, Y).
wife(X, Y) :- woman(X), spouse(X, Y).

mother_in_law(X, Y) :- spouse(Y, Z), mother(X, Z).
father_in_law(X, Y) :- spouse(Y, Z), father(X, Z).

son_in_law(X, Y) :- man(X), spouse(X, Z), child(Z, Y).
daughter_in_law(X, Y) :- woman(X), spouse(X, Z), child(Z, Y).

step_parent(X, Y) :- parent(X, Y), spouse(X, Z), parent(Z, Y), X \= Z.
step_father(X, Y) :- man(X), step_parent(X, Y).
step_mother(X, Y) :- woman(X), step_parent(X, Y).

step_child(X, Y) :- step_parent(Y, X).
step_son(X, Y) :- man(X), step_child(X, Y).
step_daughter(X, Y) :- woman(X), step_child(X, Y).