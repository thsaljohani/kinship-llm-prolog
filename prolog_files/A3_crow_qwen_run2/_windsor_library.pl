% mother(M, C) :- M is the mother of C
mother(M, C) :- woman(M), parent(M, C).

% father(F, C) :- F is the father of C
father(F, C) :- man(F), parent(F, C).

% son(S, P) :- S is the son of P
son(S, P) :- man(S), parent(P, S).

% daughter(D, P) :- D is the daughter of P
daughter(D, P) :- woman(D), parent(P, D).

% child(C, P) :- C is the child of P
child(C, P) :- parent(P, C).

% brother(B, S) :- B is the brother of S
brother(B, S) :- man(B), parent(P, B), parent(P, S), B \= S.

% sister(S, B) :- S is the sister of B
sister(S, B) :- woman(S), parent(P, S), parent(P, B), S \= B.

% sibling(S, B) :- S is the sibling of B
sibling(S, B) :- parent(P, S), parent(P, B), S \= B.

% grandchild(GC, GP) :- GC is the grandchild of GP
grandchild(GC, GP) :- parent(P, GC), parent(GP, P).

% maternal_uncle(MU, N) :- MU is the maternal uncle of N
maternal_uncle(MU, N) :- mother(M, N), brother(MU, M).

% maternal_aunt(MA, N) :- MA is the maternal aunt of N
maternal_aunt(MA, N) :- mother(M, N), sister(MA, M).

% maternal_grandfather(MGF, N) :- MGF is the maternal grandfather of N
maternal_grandfather(MGF, N) :- mother(M, N), father(MGF, M).

% maternal_grandmother(MGM, N) :- MGM is the maternal grandmother of N
maternal_grandmother(MGM, N) :- mother(M, N), mother(MGM, M).

% paternal_uncle(PU, N) :- PU is the paternal uncle of N
paternal_uncle(PU, N) :- father(F, N), brother(PU, F).

% paternal_aunt(PA, N) :- PA is the paternal aunt of N
paternal_aunt(PA, N) :- father(F, N), sister(PA, F).

% paternal_grandfather(PGF, N) :- PGF is the paternal grandfather of N
paternal_grandfather(PGF, N) :- father(F, N), father(PGF, F).

% paternal_grandmother(PGM, N) :- PGM is the paternal grandmother of N
paternal_grandmother(PGM, N) :- father(F, N), mother(PGM, F).

% uncle(U, N) :- U is the uncle of N
uncle(U, N) :- maternal_uncle(U, N).
uncle(U, N) :- paternal_uncle(U, N).

% aunt(A, N) :- A is the aunt of N
aunt(A, N) :- maternal_aunt(A, N).
aunt(A, N) :- paternal_aunt(A, N).

% cousin(C1, C2) :- C1 is the cousin of C2
cousin(C1, C2) :- parent(P1, C1), parent(P2, C2), sibling(P1, P2), C1 \= C2.

% mother_in_law(MIL, S) :- MIL is the mother-in-law of S
mother_in_law(MIL, S) :- spouse(S, P), mother(MIL, P).

% father_in_law(FIL, S) :- FIL is the father-in-law of S
father_in_law(FIL, S) :- spouse(S, P), father(FIL, P).

% brother_in_law(BIL, S) :- BIL is the brother-in-law of S
brother_in_law(BIL, S) :- spouse(S, P), brother(BIL, P).
brother_in_law(BIL, S) :- sibling(BIL, P), spouse(P, S).

% sister_in_law(SIL, S) :- SIL is the sister-in-law of S
sister_in_law(SIL, S) :- spouse(S, P), sister(SIL, P).
sister_in_law(SIL, S) :- sibling(SIL, P), spouse(P, S).

% grandparent(GP, C) :- GP is the grandparent of C
grandparent(GP, C) :- maternal_grandfather(GP, C).
grandparent(GP, C) :- maternal_grandmother(GP, C).
grandparent(GP, C) :- paternal_grandfather(GP, C).
grandparent(GP, C) :- paternal_grandmother(GP, C).

% grandchild(GC, GP) :- GC is the grandchild of GP
grandchild(GC, GP) :- grandparent(GP, GC).

% kinship rules specific to the Crow kinship system

% mother's brother (maternal uncle)
% Tested with: maternal_uncle(PrincePhilip, PrincessAnne)
% maternal_uncle(MU, N) :- mother(M, N), brother(MU, M).

% mother's sister (maternal aunt)
% Tested with: maternal_aunt(PrincessMargaret, PrincessAnne)
% maternal_aunt(MA, N) :- mother(M, N), sister(MA, M).

% father's brother (paternal uncle)
% Tested with: paternal_uncle(PrinceCharles, PrinceWilliam)
% paternal_uncle(PU, N) :- father(F, N), brother(PU, F).

% father's sister (paternal aunt)
% Tested with: paternal_aunt(PrincessAnne, PrinceWilliam)
% paternal_aunt(PA, N) :- father(F, N), sister(PA, F).

% mother's brother's children (maternal cousins)
% Tested with: cousin(PrinceAndrew, PrincessAnne)
% cousin(C1, C2) :- parent(P1, C1), parent(P2, C2), maternal_uncle(P1, P2), C1 \= C2.

% father's brother's children (paternal cousins)
% Tested with: cousin(PrinceHarry, PrinceWilliam)
% cousin(C1, C2) :- parent(P1, C1), parent(P2, C2), paternal_uncle(P1, P2), C1 \= C2.

% mother's sister's children (maternal cousins)
% Tested with: cousin(PrincessBeatrice, PrincessAnne)
% cousin(C1, C2) :- parent(P1, C1), parent(P2, C2), maternal_aunt(P1, P2), C1 \= C2.

% father's sister's children (paternal cousins)
% Tested with: cousin(PrincessAnne, PrinceWilliam)
% cousin(C1, C2) :- parent(P1, C1), parent(P2, C2), paternal_aunt(P1, P2), C1 \= C2.