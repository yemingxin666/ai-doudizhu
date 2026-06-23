from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from .cards import Card
from .constants import HandType, HAND_TYPE_NAMES


@dataclass
class Hand:
    hand_type: HandType
    cards: list[Card]
    main_value: int
    chain_length: int = 1

    @property
    def type_name(self) -> str:
        return HAND_TYPE_NAMES.get(self.hand_type, "未知")

    def to_dict(self) -> dict:
        return {
            "type": self.hand_type.name,
            "type_name": self.type_name,
            "cards": [c.to_dict() for c in self.cards],
            "main_value": self.main_value,
            "chain_length": self.chain_length,
        }


def identify(cards: list[Card]) -> Hand | None:
    n = len(cards)
    if n == 0:
        return None

    freq = Counter(c.value for c in cards)
    groups: dict[int, list[int]] = {}
    for val, cnt in freq.items():
        groups.setdefault(cnt, []).append(val)
    for k in groups:
        groups[k].sort()

    if n == 1:
        return Hand(HandType.SINGLE, cards, cards[0].value)

    if n == 2:
        vals = [c.value for c in cards]
        if vals[0] == vals[1]:
            return Hand(HandType.PAIR, cards, vals[0])
        if set(vals) == {16, 17}:
            return Hand(HandType.ROCKET, cards, 17)
        return None

    if n == 3:
        if len(freq) == 1:
            return Hand(HandType.TRIPLE, cards, list(freq.keys())[0])
        return None

    if n == 4:
        if len(freq) == 1:
            return Hand(HandType.BOMB, cards, list(freq.keys())[0])
        if 3 in groups and len(groups[3]) == 1:
            return Hand(HandType.TRIPLE_ONE, cards, groups[3][0])
        return None

    if n == 5:
        if 3 in groups and 2 in groups and len(groups[3]) == 1 and len(groups[2]) == 1:
            return Hand(HandType.TRIPLE_TWO, cards, groups[3][0])
        straight = _check_straight(freq, n)
        if straight:
            return straight
        return None

    straight = _check_straight(freq, n)
    if straight:
        return straight

    consec_pairs = _check_consecutive_pairs(freq, n)
    if consec_pairs:
        return consec_pairs

    airplane = _check_airplane(freq, groups, n, cards)
    if airplane:
        return airplane

    four_two = _check_four_two(freq, groups, n, cards)
    if four_two:
        return four_two

    return None


def _check_straight(freq: Counter, n: int) -> Hand | None:
    if n < 5:
        return None
    values = sorted(freq.keys())
    if not all(freq[v] == 1 for v in values):
        return None
    if len(values) != n:
        return None
    if any(v >= 15 for v in values):
        return None
    if values[-1] - values[0] != n - 1:
        return None
    return Hand(HandType.STRAIGHT, [], values[0], chain_length=n)


def _check_consecutive_pairs(freq: Counter, n: int) -> Hand | None:
    if n < 6 or n % 2 != 0:
        return None
    values = sorted(freq.keys())
    if not all(freq[v] == 2 for v in values):
        return None
    pair_count = n // 2
    if len(values) != pair_count:
        return None
    if any(v >= 15 for v in values):
        return None
    if values[-1] - values[0] != pair_count - 1:
        return None
    return Hand(HandType.CONSECUTIVE_PAIRS, [], values[0], chain_length=pair_count)


def _check_airplane(freq: Counter, groups: dict, n: int, cards: list[Card]) -> Hand | None:
    triples = sorted(groups.get(3, []))
    if len(triples) < 2:
        fours = sorted(groups.get(4, []))
        combined = []
        for v in fours:
            combined.append(v)
        for v in triples:
            combined.append(v)
        combined.sort()
        triples = combined
        if len(triples) < 2:
            return None

    sequences = _find_consecutive_sequences(triples)

    for seq in sequences:
        seq_len = len(seq)
        if seq_len < 2:
            continue

        triple_total = seq_len * 3
        remaining = n - triple_total

        extra_per_group = remaining / seq_len if seq_len > 0 else -1

        if remaining == 0:
            return Hand(HandType.AIRPLANE, cards, seq[0], chain_length=seq_len)

        if extra_per_group == 1 and remaining == seq_len:
            remaining_values = []
            for v, cnt in freq.items():
                if v in seq:
                    extra = cnt - 3
                    remaining_values.extend([v] * extra)
                else:
                    remaining_values.extend([v] * cnt)
            if len(remaining_values) == seq_len:
                return Hand(HandType.AIRPLANE_SINGLE, cards, seq[0], chain_length=seq_len)

        if extra_per_group == 2 and remaining == seq_len * 2:
            remaining_freq = Counter()
            for v, cnt in freq.items():
                if v in seq:
                    extra = cnt - 3
                    if extra > 0:
                        remaining_freq[v] = extra
                else:
                    remaining_freq[v] = cnt
            pair_count = sum(1 for cnt in remaining_freq.values() if cnt >= 2)
            if pair_count >= seq_len:
                return Hand(HandType.AIRPLANE_PAIR, cards, seq[0], chain_length=seq_len)

    return None


def _check_four_two(freq: Counter, groups: dict, n: int, cards: list[Card]) -> Hand | None:
    fours = groups.get(4, [])
    if len(fours) != 1:
        return None
    four_val = fours[0]

    if n == 6:
        return Hand(HandType.FOUR_TWO_SINGLE, cards, four_val)

    if n == 8:
        remaining_freq = Counter()
        for v, cnt in freq.items():
            if v != four_val:
                remaining_freq[v] = cnt
            elif cnt > 4:
                remaining_freq[v] = cnt - 4
        pair_count = sum(1 for cnt in remaining_freq.values() if cnt >= 2)
        if pair_count >= 2:
            return Hand(HandType.FOUR_TWO_PAIR, cards, four_val)
        return None

    return None


def _find_consecutive_sequences(values: list[int]) -> list[list[int]]:
    if not values:
        return []
    filtered = [v for v in values if v < 15]
    if not filtered:
        return []
    filtered.sort()
    sequences = []
    current = [filtered[0]]
    for i in range(1, len(filtered)):
        if filtered[i] == filtered[i - 1] + 1:
            current.append(filtered[i])
        else:
            if len(current) >= 2:
                sequences.append(current)
            current = [filtered[i]]
    if len(current) >= 2:
        sequences.append(current)
    return sequences
