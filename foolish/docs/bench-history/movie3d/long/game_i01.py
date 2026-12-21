"""The game of scene I01, as the real kernel plays and codes it: tools/imsg_facts/run.sh prints these rows (with IMSG_BOARDS=1 for the boards and IMSG_PARTS=1 for the parts).
Two seats, the bot robusta on both, deal seed number 1 of shared/c/rng.h. facts.py holds the single numbers (F110 to F121)."""

# One row for each coded move: the place of the choice, the number of choices, the notches of the choice, all notches, the first notch of the choice, the kind.
WHEELS = [
    (1, 6, 2, 7, 0, "attack"), (2, 4, 16, 25, 6, "pass"), (5, 8, 6, 23, 11, "cover"), (1, 5, 6, 13, 0, "cover"),
    (2, 3, 2, 7, 2, "attack"), (1, 3, 6, 9, 0, "cover"), (2, 2, 3, 5, 2, "round end"), (4, 6, 1, 7, 4, "attack"),
    (1, 3, 6, 9, 0, "cover"), (1, 4, 2, 8, 0, "attack"), (2, 3, 2, 5, 2, "pickup"), (1, 6, 2, 7, 0, "attack"),
    (2, 6, 3, 29, 6, "cover"), (1, 3, 2, 7, 0, "attack"), (1, 5, 6, 13, 0, "cover"), (1, 3, 2, 7, 0, "attack"),
    (2, 4, 3, 12, 6, "cover"), (3, 3, 3, 7, 4, "round end"), (3, 6, 1, 7, 3, "attack"), (2, 5, 16, 27, 6, "pass"),
    (1, 4, 6, 25, 0, "cover"), (2, 3, 2, 5, 2, "pickup"), (3, 6, 1, 7, 3, "attack"), (1, 4, 6, 12, 0, "cover"),
    (2, 2, 3, 5, 2, "round end"), (5, 6, 1, 7, 5, "attack"), (2, 4, 16, 25, 6, "pass"), (1, 4, 6, 15, 0, "cover"),
    (1, 2, 2, 3, 0, "pickup"), (5, 6, 1, 7, 5, "attack"), (2, 4, 6, 11, 2, "cover"), (2, 4, 1, 8, 2, "attack"),
    (1, 4, 2, 11, 0, "attack"), (1, 3, 6, 9, 0, "cover"), (1, 2, 2, 3, 0, "pickup"), (2, 6, 1, 7, 2, "attack"),
    (2, 7, 6, 16, 2, "cover"), (2, 4, 1, 8, 2, "attack"), (2, 4, 6, 11, 2, "cover"), (1, 3, 2, 7, 0, "attack"),
    (2, 4, 3, 12, 6, "cover"), (2, 2, 3, 5, 2, "round end"), (3, 7, 1, 8, 3, "attack"), (1, 7, 6, 16, 0, "cover"),
    (5, 6, 1, 10, 6, "attack"), (1, 13, 6, 36, 0, "cover"), (2, 8, 3, 24, 6, "cover"), (2, 5, 3, 14, 6, "cover"),
    (2, 3, 2, 7, 2, "attack"), (1, 2, 2, 3, 0, "pickup"), (2, 5, 1, 6, 2, "attack"), (2, 8, 3, 17, 6, "cover"),
    (2, 4, 2, 8, 2, "attack"), (1, 8, 6, 17, 0, "cover"), (2, 3, 2, 7, 2, "attack"), (2, 4, 3, 12, 6, "cover"),
    (2, 2, 3, 5, 2, "round end"), (2, 8, 1, 9, 2, "attack"), (2, 5, 1, 12, 2, "attack"), (1, 4, 6, 15, 0, "cover"),
    (1, 2, 2, 3, 0, "pickup"), (3, 6, 1, 7, 3, "attack"), (1, 4, 2, 11, 0, "attack"), (1, 5, 6, 18, 0, "cover"),
    (1, 3, 6, 9, 0, "cover"), (1, 3, 2, 7, 0, "attack"), (1, 2, 2, 3, 0, "pickup"), (3, 3, 1, 4, 3, "attack"),
    (1, 3, 6, 9, 0, "cover"), (2, 2, 3, 5, 2, "round end"), (2, 6, 1, 7, 2, "attack"), (1, 5, 6, 27, 0, "cover"),
    (2, 3, 2, 7, 2, "attack"), (1, 2, 2, 3, 0, "pickup"), (2, 4, 1, 5, 2, "attack"), (1, 4, 6, 11, 0, "cover"),
    (2, 3, 2, 7, 2, "attack"), (1, 2, 2, 3, 0, "pickup"), (1, 2, 2, 3, 0, "attack"), (1, 3, 2, 5, 0, "pickup"),
    (1, 1, 2, 2, 0, "attack"),
]

# The notches of every part of each wheel, in the order of the list (IMSG_PARTS=1).
PARTS = [
    (2, 1, 1, 1, 1, 1), (6, 16, 2, 1), (6, 3, 1, 1, 6, 3, 2, 1), (6, 3, 1, 2, 1), (2, 2, 3), (6, 2, 1), (2, 3), (2, 1, 1, 1, 1, 1), (6, 2, 1),
    (2, 1, 2, 3), (2, 2, 1), (2, 1, 1, 1, 1, 1), (6, 3, 1, 16, 2, 1), (2, 2, 3), (6, 3, 1, 2, 1), (2, 2, 3), (6, 3, 2, 1), (2, 2, 3),
    (2, 1, 1, 1, 1, 1), (6, 16, 2, 2, 1), (6, 16, 2, 1), (2, 2, 1), (2, 1, 1, 1, 1, 1), (6, 3, 2, 1), (2, 3), (2, 1, 1, 1, 1, 1), (6, 16, 2, 1),
    (6, 6, 2, 1), (2, 1), (2, 1, 1, 1, 1, 1), (2, 6, 2, 1), (2, 1, 2, 3), (2, 6, 2, 1), (6, 2, 1), (2, 1), (2, 1, 1, 1, 1, 1), (2, 6, 3, 1, 1, 2, 1),
    (2, 1, 2, 3), (2, 6, 2, 1), (2, 2, 3), (6, 3, 2, 1), (2, 3), (2, 1, 1, 1, 1, 1, 1), (6, 3, 1, 2, 2, 1, 1), (2, 2, 1, 1, 1, 3),
    (6, 3, 1, 1, 6, 3, 6, 3, 1, 1, 2, 2, 1), (6, 3, 6, 3, 1, 2, 2, 1), (6, 3, 2, 2, 1), (2, 2, 3), (2, 1), (2, 1, 1, 1, 1), (6, 3, 1, 1, 2, 2, 1, 1),
    (2, 2, 1, 3), (6, 3, 1, 1, 1, 2, 2, 1), (2, 2, 3), (6, 3, 2, 1), (2, 3), (2, 1, 1, 1, 1, 1, 1, 1), (2, 1, 6, 2, 1), (6, 6, 2, 1), (2, 1),
    (2, 1, 1, 1, 1, 1), (2, 6, 2, 1), (6, 6, 3, 2, 1), (6, 2, 1), (2, 2, 3), (2, 1), (2, 1, 1), (6, 2, 1), (2, 3), (2, 1, 1, 1, 1, 1),
    (6, 16, 2, 2, 1), (2, 2, 3), (2, 1), (2, 1, 1, 1), (6, 2, 2, 1), (2, 2, 3), (2, 1), (2, 1), (2, 2, 1), (2,),
]

# The menu of move 10 in its own order: (words, notches). The first one is the choice.
MENU_10 = (("Player A: the ace of hearts", 2), ("Player A: the ace of clubs", 1), ("Player B takes the cards", 2), ("the round ends", 3))

# The board after move 0 (the deal) to move 81: Player A's hand, Player B's hand, the table ("QH/AS" is a queen of hearts with a cover).
BOARDS = [tuple(x.split() for x in row.split("|")) for row in """
8H JS QS KH AH JD|AS 6C 8C 9C TD KD|
JS QS KH AH JD|AS 6C 8C 9C TD KD|8H
JS QS KH AH JD|AS 6C 9C TD KD|8H 8C
QS KH AH JD|AS 6C 9C TD KD|8H 8C/JS
QS AH JD|AS 6C 9C TD KD|8H/KH 8C/JS
QS AH JD|AS 6C 9C TD|8H/KH 8C/JS KD
AH JD|AS 6C 9C TD|8H/KH 8C/JS KD/QS
AH JD QH TH AC 6D|AS 6C 9C TD 8D KC|
AH JD TH AC 6D|AS 6C 9C TD 8D KC|QH
AH JD TH AC 6D|6C 9C TD 8D KC|QH/AS
JD TH AC 6D|6C 9C TD 8D KC|QH/AS AH
JD TH AC 6D QC 9S|6C 9C TD 8D KC QH AS AH|
JD TH AC QC 9S|6C 9C TD 8D KC QH AS AH|6D
JD TH AC QC 9S|6C 9C 8D KC QH AS AH|6D/TD
JD AC QC 9S|6C 9C 8D KC QH AS AH|6D/TD TH
JD AC QC 9S|6C 9C 8D KC AS AH|6D/TD TH/QH
JD AC 9S|6C 9C 8D KC AS AH|6D/TD TH/QH QC
JD AC 9S|6C 9C 8D KC AH|6D/TD TH/QH QC/AS
JD AC 9S TC 7C 7D|6C 9C 8D KC AH 9H|
JD AC 9S TC 7C 7D|6C 9C 8D KC AH|9H
JD AC TC 7C 7D|6C 9C 8D KC AH|9H 9S
JD AC TC 7C 7D|6C 9C 8D KC|9H/AH 9S
JD AC TC 7C 7D JH|6C 9C 8D KC 9H AH 9S|
JD AC 7C 7D JH|6C 9C 8D KC 9H AH 9S|TC
JD AC 7C 7D JH|6C 9C 8D 9H AH 9S|TC/KC
JD AC 7C 7D JH 8S|6C 9C 8D 9H AH 9S|
JD AC 7C 7D JH 8S|6C 9C 8D 9H 9S|AH
JD 7C 7D JH 8S|6C 9C 8D 9H 9S|AH AC
JD 7C 7D JH 8S|6C 9C 8D 9H|AH/9S AC
JD 7C 7D JH 8S 9D|6C 9C 8D 9H AH 9S AC|
7C 7D JH 8S 9D|6C 9C 8D 9H AH 9S AC|JD
7C 7D JH 8S 9D|6C 9C 8D 9H AH AC|JD/9S
7C 7D 8S 9D|6C 9C 8D 9H AH AC|JD/9S JH
7C 7D 8S|6C 9C 8D 9H AH AC|JD/9S JH 9D
7C 7D 8S|6C 9C 8D 9H AC|JD/9S JH/AH 9D
7C 7D 8S JC QD KS|6C 9C 8D 9H AC JD 9S JH AH 9D|
7C 8S JC QD KS|6C 9C 8D 9H AC JD 9S JH AH 9D|7D
7C 8S JC QD KS|6C 9C 9H AC JD 9S JH AH 9D|7D/8D
7C JC QD KS|6C 9C 9H AC JD 9S JH AH 9D|7D/8D 8S
7C JC QD KS|6C 9C 9H AC JD JH AH 9D|7D/8D 8S/9S
JC QD KS|6C 9C 9H AC JD JH AH 9D|7D/8D 8S/9S 7C
JC QD KS|6C 9C 9H JD JH AH 9D|7D/8D 8S/9S 7C/AC
JC QD KS 7S AD 7H|6C 9C 9H JD JH AH 9D|
JC QD KS 7S AD 7H|6C 9H JD JH AH 9D|9C
QD KS 7S AD 7H|6C 9H JD JH AH 9D|9C/JC
QD KS 7S AD 7H|6C 9H AH|9C/JC JD JH 9D
KS 7S AD 7H|6C 9H AH|9C/JC JD/QD JH 9D
7S AD 7H|6C 9H AH|9C/JC JD/QD JH/KS 9D
AD 7H|6C 9H AH|9C/JC JD/QD JH/KS 9D/7S
AD 7H|6C AH|9C/JC JD/QD JH/KS 9D/7S 9H
AD 7H 9C JC JD QD JH KS 9D 7S 9H|6C AH 6H TS 6S|
AD 7H 9C JC JD QD JH KS 9D 7S 9H|AH 6H TS 6S|6C
AD 7H 9C JD QD JH KS 9D 7S 9H|AH 6H TS 6S|6C/JC
AD 7H 9C JD QD JH KS 9D 7S 9H|AH TS 6S|6C/JC 6H
AD 9C JD QD JH KS 9D 7S 9H|AH TS 6S|6C/JC 6H/7H
AD 9C JD QD JH KS 9D 7S 9H|AH TS|6C/JC 6H/7H 6S
AD 9C JD QD JH 9D 7S 9H|AH TS|6C/JC 6H/7H 6S/KS
AD 9C JD QD JH 9D 7S 9H|AH TS|
AD JD QD JH 9D 7S 9H|AH TS|9C
AD JD QD JH 7S 9H|AH TS|9C 9D
AD JD QD JH 7S 9H|AH|9C/TS 9D
AD JD QD JH 7S 9H|AH 9C TS 9D|
AD QD JH 7S 9H|AH 9C TS 9D|JD
AD QD 7S 9H|AH 9C TS 9D|JD JH
AD QD 7S 9H|AH 9C 9D|JD/TS JH
AD QD 7S 9H|9C 9D|JD/TS JH/AH
QD 7S 9H|9C 9D|JD/TS JH/AH AD
QD 7S 9H|9C 9D JD TS JH AH AD|
QD 9H|9C 9D JD TS JH AH AD|7S
QD 9H|9C 9D JD JH AH AD|7S/TS
QD 9H|9C 9D JD JH AH AD|
QD 9H|9C JD JH AH AD|9D
9H|9C JD JH AH AD|9D/QD
9H|JD JH AH AD|9D/QD 9C
9H 9D QD 9C|JD JH AH AD|
9H 9D QD 9C|JH AH AD|JD
9H 9D 9C|JH AH AD|JD/QD
9H 9D 9C|AH AD|JD/QD JH
9H 9D 9C JD QD JH|AH AD|
9H 9D 9C JD QD JH|AD|AH
9H 9D 9C JD QD JH AH|AD|
9H 9D 9C JD QD JH AH||AD
""".strip().split("\n")]

NUMBER = "16498595234752118471352967268265981145904526208321293387353103346548221478979313202714631708"
LINK = ("https://foolish.cards/m/1", "64CQAA7PZWVYSZ2FEMAVCAABAIARAAAAAAAAAAAAABIVZHIM3JUM6PNYDKXONNU23MLKLVRBDALLZDZATANMRTMYMNTFQAAAAABAACCQNRQXSZLSEBAQCCCQNRQXSZLSEBBFCAEBS3FOSX75JLNUJYKNUBHE7NGB5K2T3LA7RYSPSXEEPALISDAOEH5COBD73YOA")
