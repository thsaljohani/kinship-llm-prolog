% Tested with: Charles (X), William (Y)
% Charles is the father of William
father(X, Y) :-
    man(X),
    parent(X, Y).

% Tested with: Elizabeth (X), Charles (Y)
% Elizabeth is the mother of Charles
mother(X, Y) :-
    woman(X),
    parent(X, Y).

% Tested with: Philip (X), Charles (Y)
% Philip is the paternal grandfather of Charles
paternal_grandfather(X, Y) :-
    man(X),
    father(X, P),
    father(P, Y).

% Tested with: Elizabeth (X), William (Y)
% Elizabeth is the paternal grandmother of William
paternal_grandmother(X, Y) :-
    woman(X),
    father(P, Y),
    mother(X, P).

% Tested with: Diana (X), William (Y)
% Diana is the mother of William
maternal_grandmother(X, Y) :-
    woman(X),
    mother(X, P),
    mother(P, Y).

% Tested with: Philip (X), Harry (Y)
% Philip is the grandfather of Harry
grandfather(X, Y) :-
    man(X),
    parent(X, P),
    parent(P, Y).

% Tested with: Elizabeth (X), Harry (Y)
% Elizabeth is the grandmother of Harry
grandmother(X, Y) :-
    woman(X),
    parent(X, P),
    parent(P, Y).

% Tested with: Anne (X), William (Y)
% Anne is the aunt of William
aunt(X, Y) :-
    woman(X),
    parent(P, Y),
    sibling(X, P).

% Tested with: Andrew (X), William (Y)
% Andrew is the uncle of William
uncle(X, Y) :-
    man(X),
    parent(P, Y),
    sibling(X, P).

% Tested with: Harry (X), William (Y)
% Harry is the brother of William
brother(X, Y) :-
    man(X),
    parent(P, X),
    parent(P, Y),
    X \= Y.

% Tested with: Anne (X), Charles (Y)
% Anne is the sister of Charles
sister(X, Y) :-
    woman(X),
    parent(P, X),
    parent(P, Y),
    X \= Y.

% Tested with: George (X), Charlotte (Y)
% George is the cousin of Charlotte
cousin(X, Y) :-
    parent(PX, X),
    parent(PY, Y),
    sibling(PX, PY),
    X \= Y.

% Tested with: Charles (X), Camilla (Y)
% Charles is the spouse of Camilla
spouse(X, Y) :-
    spouse(Y, X).

% Tested with: Charles (X), William (Y)
% Charles is the parent of William
parent(X, Y) :-
    father(X, Y);
    mother(X, Y).

% Tested with: Charles (X), Anne (Y)
% Charles is the sibling of Anne
sibling(X, Y) :-
    parent(P, X),
    parent(P, Y),
    X \= Y.