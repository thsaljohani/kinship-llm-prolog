% File: kinship_rules.pl

% Variables mapping for testing:
% X: Prince Harry, Duke of Sussex
% Y: Prince William, Duke of Cambridge
% M: Princess Diana, Princess of Wales
% F: Prince Charles, Prince of Wales
% GM: Frances Ruth Burke Roche, Lady Fermoy
% GF: John Spencer, 8th Earl Spencer
% S: Prince Andrew, Duke of York
% D: Princess Anne, Princess Royal
% C: Prince Edward, Earl of Wessex
% W: Camilla Parker Bowles, Duchess of Cornwall

% Generic uncle/aunt
uncle(X, Y) :-
    parent(P, Y),
    brother(X, P).

aunt(X, Y) :-
    parent(P, Y),
    sister(X, P).

% Maternal uncle/aunt
maternal_uncle(X, Y) :-
    mother(M, Y),
    brother(X, M).

maternal_aunt(X, Y) :-
    mother(M, Y),
    sister(X, M).

% Paternal uncle/aunt
paternal_uncle(X, Y) :-
    father(F, Y),
    brother(X, F).

paternal_aunt(X, Y) :-
    father(F, Y),
    sister(X, F).

% Generic grandparent
grandfather(X, Y) :-
    parent(P, Y),
    father(X, P).

grandmother(X, Y) :-
    parent(P, Y),
    mother(X, P).

% Maternal grandparent
maternal_grandfather(X, Y) :-
    mother(M, Y),
    father(X, M).

maternal_grandmother(X, Y) :-
    mother(M, Y),
    mother(X, M).

% Paternal grandparent
paternal_grandfather(X, Y) :-
    father(F, Y),
    father(X, F).

paternal_grandmother(X, Y) :-
    father(F, Y),
    mother(X, F).

% Sibling
sibling(X, Y) :-
    parent(P, X),
    parent(P, Y),
    X \= Y.

% Brother/sister
brother(X, Y) :-
    sibling(X, Y),
    man(X).

sister(X, Y) :-
    sibling(X, Y),
    woman(X).

% Cousin
cousin(X, Y) :-
    parent(PX, X),
    parent(PY, Y),
    sibling(PX, PY),
    X \= Y,
    PX \= PY.

% Nephew/niece
nephew(X, Y) :-
    sibling(S, Y),
    son(X, S).

niece(X, Y) :-
    sibling(S, Y),
    daughter(X, S).

% Son/daughter
son(X, Y) :-
    parent(Y, X),
    man(X).

daughter(X, Y) :-
    parent(Y, X),
    woman(X).

% Father/mother
father(X, Y) :-
    parent(X, Y),
    man(X).

mother(X, Y) :-
    parent(X, Y),
    woman(X).

% Spouse
spouse(X, Y) :-
    spouse(Y, X).

% Testing example:
% Query: cousin(harry, william).
% Expected result: true