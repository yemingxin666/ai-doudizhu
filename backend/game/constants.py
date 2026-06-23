from enum import Enum, auto


class Suit(Enum):
    SPADE = "S"
    HEART = "H"
    DIAMOND = "D"
    CLUB = "C"
    JOKER = "J"


class HandType(Enum):
    SINGLE = auto()
    PAIR = auto()
    TRIPLE = auto()
    TRIPLE_ONE = auto()
    TRIPLE_TWO = auto()
    STRAIGHT = auto()
    CONSECUTIVE_PAIRS = auto()
    AIRPLANE = auto()
    AIRPLANE_SINGLE = auto()
    AIRPLANE_PAIR = auto()
    BOMB = auto()
    ROCKET = auto()
    FOUR_TWO_SINGLE = auto()
    FOUR_TWO_PAIR = auto()


RANK_ORDER = ["3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A", "2"]
RANK_VALUE = {r: i + 3 for i, r in enumerate(RANK_ORDER)}
RANK_VALUE["小王"] = 16
RANK_VALUE["大王"] = 17

SUIT_SYMBOLS = {
    Suit.SPADE: "♠",
    Suit.HEART: "♥",
    Suit.DIAMOND: "♦",
    Suit.CLUB: "♣",
    Suit.JOKER: "",
}

HAND_TYPE_NAMES = {
    HandType.SINGLE: "单张",
    HandType.PAIR: "对子",
    HandType.TRIPLE: "三条",
    HandType.TRIPLE_ONE: "三带一",
    HandType.TRIPLE_TWO: "三带二",
    HandType.STRAIGHT: "顺子",
    HandType.CONSECUTIVE_PAIRS: "连对",
    HandType.AIRPLANE: "飞机",
    HandType.AIRPLANE_SINGLE: "飞机带单",
    HandType.AIRPLANE_PAIR: "飞机带对",
    HandType.BOMB: "炸弹",
    HandType.ROCKET: "火箭",
    HandType.FOUR_TWO_SINGLE: "四带二",
    HandType.FOUR_TWO_PAIR: "四带二对",
}
