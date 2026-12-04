% Parent-child relationships
father(X, Y) :- man(X), parent(X, Y).
mother(X, Y) :- woman(X), parent(X, Y).
child(X, Y) :- parent(Y, X).
son(X, Y) :- man(X), child(X, Y).
daughter(X, Y) :- woman(X), child(X, Y).

% Sibling relationships
sibling(X, Y) :- parent(Z, X), parent(Z, Y), X \= Y.
brother(X, Y) :- man(X), sibling(X, Y).
sister(X, Y) :- woman(X), sibling(X, Y).

% Grandparent-grandchild relationships
grandparent(X, Y) :- parent(X, Z), parent(Z, Y).
grandfather(X, Y) :- man(X), grandparent(X, Y).
grandmother(X, Y) :- woman(X), grandparent(X, Y).
grandchild(X, Y) :- grandparent(Y, X).
grandson(X, Y) :- man(X), grandchild(X, Y).
granddaughter(X, Y) :- woman(X), grandchild(X, Y).

% Aunt-uncle relationships
uncle(X, Y) :- brother(X, Z), parent(Z, Y).
uncle(X, Y) :- spouse(X, W), sister(W, Z), parent(Z, Y).
aunt(X, Y) :- sister(X, Z), parent(Z, Y).
aunt(X, Y) :- spouse(X, W), brother(W, Z), parent(Z, Y).

% Niece-nephew relationships
nephew(X, Y) :- man(X), sibling(Z, Y), parent(Z, X).
niece(X, Y) :- woman(X), sibling(Z, Y), parent(Z, X).

% Cousin relationships
cousin(X, Y) :- parent(Z, X), sibling(Z, W), parent(W, Y).

% In-law relationships
father_in_law(X, Y) :- father(X, Z), spouse(Z, Y).
mother_in_law(X, Y) :- mother(X, Z), spouse(Z, Y).
brother_in_law(X, Y) :- brother(X, Z), spouse(Z, Y).
brother_in_law(X, Y) :- spouse(X, Z), sibling(Z, Y), man(X).
sister_in_law(X, Y) :- sister(X, Z), spouse(Z, Y).
sister_in_law(X, Y) :- spouse(X, Z), sibling(Z, Y), woman(X).

% Spouse relationships
husband(X, Y) :- man(X), spouse(X, Y).
wife(X, Y) :- woman(X), spouse(X, Y).