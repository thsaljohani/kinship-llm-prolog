% Basic genealogical relations

% mother(M, C) means M is the mother of C
mother(M, C) :- woman(M), parent(M, C).

% father(F, C) means F is the father of C
father(F, C) :- man(F), parent(F, C).

% child(C, P) means C is the child of P
child(C, P) :- parent(P, C).

% son(S, P) means S is the son of P
son(S, P) :- man(S), child(S, P).

% daughter(D, P) means D is the daughter of P
daughter(D, P) :- woman(D), child(D, P).

% sibling(S1, S2) means S1 is a sibling of S2
sibling(S1, S2) :- parent(P, S1), parent(P, S2), S1 \= S2.

% brother(B, S) means B is the brother of S
brother(B, S) :- man(B), sibling(B, S).

% sister(Sis, S) means Sis is the sister of S
sister(Sis, S) :- woman(Sis), sibling(Sis, S).

% grandchild(GC, GP) means GC is the grandchild of GP
grandchild(GC, GP) :- parent(P, GC), parent(GP, P).

% Crow kinship system relations

% maternal_uncle(U, N) means U is the maternal uncle of N
% Tested on: U = Prince Andrew, N = Prince Harry
% mother(M, N) = Princess Diana, brother(U, M) = Prince Andrew
maternal_uncle(U, N) :- mother(M, N), brother(U, M).

% paternal_uncle(U, N) means U is the paternal uncle of N
% Tested on: U = Prince Edward, N = Prince William
% father(F, N) = King Charles III, brother(U, F) = Prince Edward
paternal_uncle(U, N) :- father(F, N), brother(U, F).

% maternal_aunt(A, N) means A is the maternal aunt of N
% Tested on: A = Lady Sarah Chatto, N = Prince Harry
% mother(M, N) = Princess Diana, sister(A, M) = Lady Sarah Chatto
maternal_aunt(A, N) :- mother(M, N), sister(A, M).

% paternal_aunt(A, N) means A is the paternal aunt of N
% Tested on: A = Princess Anne, N = Prince William
% father(F, N) = King Charles III, sister(A, F) = Princess Anne
paternal_aunt(A, N) :- father(F, N), sister(A, F).

% maternal_grandfather(GF, C) means GF is the maternal grandfather of C
% Tested on: GF = John Spencer, C = Prince Harry
% mother(M, C) = Princess Diana, father(GF, M) = John Spencer
maternal_grandfather(GF, C) :- mother(M, C), father(GF, M).

% paternal_grandfather(GF, C) means GF is the paternal grandfather of C
% Tested on: GF = Prince Philip, C = Prince William
% father(F, C) = King Charles III, father(GF, F) = Prince Philip
paternal_grandfather(GF, C) :- father(F, C), father(GF, F).

% maternal_grandmother(GM, C) means GM is the maternal grandmother of C
% Tested on: GM = Frances Shand Kydd, C = Prince Harry
% mother(M, C) = Princess Diana, mother(GM, M) = Frances Shand Kydd
maternal_grandmother(GM, C) :- mother(M, C), mother(GM, M).

% paternal_grandmother(GM, C) means GM is the paternal grandmother of C
% Tested on: GM = Queen Elizabeth II, C = Prince William
% father(F, C) = King Charles III, mother(GM, F) = Queen Elizabeth II
paternal_grandmother(GM, C) :- father(F, C), mother(GM, F).

% uncle(U, N) means U is the uncle of N
% Tested on: U = Prince Andrew, N = Prince Harry
% sibling(S, P) = Prince Andrew, parent(P, N) = Princess Diana
uncle(U, N) :- sibling(U, P), parent(P, N), man(U).

% aunt(A, N) means A is the aunt of N
% Tested on: A = Princess Anne, N = Prince William
% sibling(S, P) = Princess Anne, parent(P, N) = King Charles III
aunt(A, N) :- sibling(A, P), parent(P, N), woman(A).