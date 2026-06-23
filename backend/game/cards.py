from __future__ import annotations
from dataclasses import dataclass
from .constants import Suit, RANK_VALUE, SUIT_SYMBOLS, RANK_ORDER


@dataclass(frozen=True)
class Card:
    suit: Suit
    rank: str
    value: int
    card_id: str

    @property
    def display(self) -> str:
        if self.suit == Suit.JOKER:
            return self.rank
        return f"{SUIT_SYMBOLS[self.suit]}{self.rank}"

    def to_dict(self) -> dict:
        return {
            "id": self.card_id,
            "suit": self.suit.value,
            "rank": self.rank,
            "value": self.value,
            "display": self.display,
        }

    def __repr__(self) -> str:
        return self.display


def create_deck() -> list[Card]:
    cards = []
    for suit in [Suit.SPADE, Suit.HEART, Suit.DIAMOND, Suit.CLUB]:
        for rank in RANK_ORDER:
            card_id = f"{suit.value}{rank}"
            cards.append(Card(suit=suit, rank=rank, value=RANK_VALUE[rank], card_id=card_id))
    cards.append(Card(suit=Suit.JOKER, rank="小王", value=16, card_id="JB"))
    cards.append(Card(suit=Suit.JOKER, rank="大王", value=17, card_id="JR"))
    return cards


def sort_cards(cards: list[Card]) -> list[Card]:
    return sorted(cards, key=lambda c: (c.value, c.suit.value), reverse=True)


def cards_to_str(cards: list[Card]) -> str:
    return " ".join(c.display for c in sort_cards(cards))


def ranks_to_str(cards: list[Card]) -> str:
    return ",".join(c.rank for c in sort_cards(cards))
