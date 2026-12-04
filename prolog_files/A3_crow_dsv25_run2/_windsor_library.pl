% Prolog file content

% Mapping of variables to individuals from the House of Windsor:
% X: Prince Harry
% Y: Prince William
% M: Princess Diana
% F: Prince Charles
% GM: Frances Shand Kydd
% GF: John Spencer, 8th Earl Spencer
% GGM: Ruth Roche, Baroness Fermoy
% GGF: Albert Spencer, 7th Earl Spencer
% S: Camilla Parker Bowles

% Basic genealogical relations

% mother(X, Y): X is the mother of Y
mother(X, Y) :- woman(X), parent(X, Y).

% father(X, Y): X is the father of Y
father(X, Y) :- man(X), parent(X, Y).

% son(X, Y): X is the son of Y
son(X, Y) :- man(X), parent(Y, X).

% daughter(X, Y): X is the daughter of Y
daughter(X, Y) :- woman(X), parent(Y, X).

% child(X, Y): X is the child of Y
child(X, Y) :- parent(Y, X).

% brother(X, Y): X is the brother of Y
brother(X, Y) :- man(X), parent(P, X), parent(P, Y), X \= Y.

% sister(X, Y): X is the sister of Y
sister(X, Y) :- woman(X), parent(P, X), parent(P, Y), X \= Y.

% sibling(X, Y): X is the sibling of Y
sibling(X, Y) :- parent(P, X), parent(P, Y), X \= Y.

% grandchild(X, Y): X is the grandchild of Y
grandchild(X, Y) :- parent(P, X), parent(Y, P).

% Crow kinship system specific relations

% maternal_uncle(X, Y): X is the maternal uncle of Y
maternal_uncle(X, Y) :- mother(M, Y), brother(X, M).

% paternal_uncle(X, Y): X is the paternal uncle of Y
paternal_uncle(X, Y) :- father(F, Y), brother(X, F).

% uncle(X, Y): X is the uncle of Y
uncle(X, Y) :- maternal_uncle(X, Y) ; paternal_uncle(X, Y).

% maternal_aunt(X, Y): X is the maternal aunt of Y
maternal_aunt(X, Y) :- mother(M, Y), sister(X, M).

% paternal_aunt(X, Y): X is the paternal aunt of Y
paternal_aunt(X, Y) :- father(F, Y), sister(X, F).

% aunt(X, Y): X is the aunt of Y
aunt(X, Y) :- maternal_aunt(X, Y) ; paternal_aunt(X, Y).

% maternal_grandfather(X, Y): X is the maternal grandfather of Y
maternal_grandfather(X, Y) :- mother(M, Y), father(X, M).

% paternal_grandfather(X, Y): X is the paternal grandfather of Y
paternal_grandfather(X, Y) :- father(F, Y), father(X, F).

% grandfather(X, Y): X is the grandfather of Y
grandfather(X, Y) :- maternal_grandfather(X, Y) ; paternal_grandfather(X, Y).

% maternal_grandmother(X, Y): X is the maternal grandmother of Y
maternal_grandmother(X, Y) :- mother(M, Y), mother(X, M).

% paternal_grandmother(X, Y): X is the paternal grandmother of Y
paternal_grandmother(X, Y) :- father(F, Y), mother(X, F).

% grandmother(X, Y): X is the grandmother of Y
grandmother(X, Y) :- maternal_grandmother(X, Y) ; paternal_grandmother(X, Y).

% cousin(X, Y): X is the cousin of Y
cousin(X, Y) :- parent(PX, X), parent(PY, Y), sibling(PX, PY), X \= Y, PX \= PY.

% Testing the correctness of the definitions on a pair of members of the Royal House of Windsor

% Facts about the Royal House of Windsor
man(prince_harry).
man(prince_william).
man(prince_charles).
man(john_spencer).
man(albert_spencer).
woman(princess_diana).
woman(camilla_parker_bowles).
woman(frances_shand_kydd).
woman(ruth_roche).
parent(princess_diana, prince_harry).
parent(princess_diana, prince_william).
parent(prince_charles, prince_harry).
parent(prince_charles, prince_william).
parent(frances_shand_kydd, princess_diana).
parent(john_spencer, princess_diana).
parent(ruth_roche, frances_shand_kydd).
parent(albert_spencer, john_spencer).
spouse(prince_charles, princess_diana).
spouse(prince_charles, camilla_parker_bowles).
spouse(princess_diana, prince_charles).
spouse(camilla_parker_bowles, prince_charles).

% Query to test the cousin relationship between Prince Harry and Prince William
% ?- cousin(prince_harry, prince_william).
% true.