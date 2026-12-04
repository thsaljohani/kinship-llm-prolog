% rel(X, Y) means X is the <relation> of Y
% Example: father(X, Y) means X is the father of Y

% father(X, Y) :- X is the father of Y
% Example: father(charles, william)
father(X, Y) :-
    man(X),
    parent(X, Y).

% mother(X, Y) :- X is the mother of Y
% Example: mother(diana, william)
mother(X, Y) :-
    woman(X),
    parent(X, Y).

% spouse(X, Y) :- X is the spouse of Y
% Example: spouse(charles, diana)
spouse(X, Y) :-
    man(X), woman(Y), spouse(X, Y).
spouse(X, Y) :-
    woman(X), man(Y), spouse(X, Y).

% brother(X, Y) :- X is the brother of Y
% Example: brother(andrew, edward)
brother(X, Y) :-
    man(X),
    parent(P, X),
    parent(P, Y),
    X \= Y.

% sister(X, Y) :- X is the sister of Y
% Example: sister(beatrice, eugenie)
sister(X, Y) :-
    woman(X),
    parent(P, X),
    parent(P, Y),
    X \= Y.

% uncle(X, Y) :- X is the uncle of Y
% Example: uncle(andrew, william)
uncle(X, Y) :-
    man(X),
    parent(P, Y),
    brother(X, P).

% aunt(X, Y) :- X is the aunt of Y
% Example: aunt(beatrice, william)
aunt(X, Y) :-
    woman(X),
    parent(P, Y),
    sister(X, P).

% maternal_uncle(X, Y) :- X is the maternal uncle of Y
% Example: maternal_uncle(mark, beatrice)
maternal_uncle(X, Y) :-
    man(X),
    mother(M, Y),
    brother(X, M).

% maternal_aunt(X, Y) :- X is the maternal aunt of Y
% Example: maternal_aunt(sarah, beatrice)
maternal_aunt(X, Y) :-
    woman(X),
    mother(M, Y),
    sister(X, M).

% paternal_uncle(X, Y) :- X is the paternal uncle of Y
% Example: paternal_uncle(andrew, william)
paternal_uncle(X, Y) :-
    man(X),
    father(F, Y),
    brother(X, F).

% paternal_aunt(X, Y) :- X is the paternal aunt of Y
% Example: paternal_aunt(anne, william)
paternal_aunt(X, Y) :-
    woman(X),
    father(F, Y),
    sister(X, F).

% cousin(X, Y) :- X is the cousin of Y
% Example: cousin(george, eugenie)
cousin(X, Y) :-
    man(X),
    parent(PX, X),
    parent(PY, Y),
    PX \= PY,
    parent(GP, PX),
    parent(GP, PY).

% cousin(X, Y) :- X is the cousin of Y
% Example: cousin(george, eugenie)
cousin(X, Y) :-
    woman(X),
    parent(PX, X),
    parent(PY, Y),
    PX \= PY,
    parent(GP, PX),
    parent(GP, PY).

% first_cousin(X, Y) :- X is the first cousin of Y
% Example: first_cousin(george, eugenie)
first_cousin(X, Y) :-
    cousin(X, Y).

% second_cousin(X, Y) :- X is the second cousin of Y
% Example: second_cousin(george, louis)
second_cousin(X, Y) :-
    cousin(PX, PY),
    parent(PX, X),
    parent(PY, Y).

% third_cousin(X, Y) :- X is the third cousin of Y
% Example: third_cousin(george, arthur)
third_cousin(X, Y) :-
    cousin(PX, PY),
    parent(PX, CX),
    parent(PY, CY),
    parent(CX, X),
    parent(CY, Y).

% common_ancestor(X, Y, A) :- A is a common ancestor of X and Y
% Example: common_ancestor(george, eugenie, elizabeth)
common_ancestor(X, Y, A) :-
    parent(A, PX),
    parent(A, PY),
    parent(PX, X),
    parent(PY, Y),
    PX \= PY.

% kin_within_three_generations(X, Y) :- X and Y share a common ancestor at most three generations back
% Example: kin_within_three_generations(george, eugenie)
kin_within_three_generations(X, Y) :-
    common_ancestor(X, Y, A),
    (parent(A, _); parent(_, A); parent(_, B), parent(B, A)).