from __future__ import annotations
from collections import Counter
from .cards import Card, sort_cards
from .hand import Hand, identify
from .comparator import can_beat
from .constants import HandType


def validate_play(
    played_cards: list[Card],
    player_hand: list[Card],
    last_play: Hand | None,
    is_free: bool,
) -> tuple[bool, str, Hand | None]:
    if not played_cards:
        if is_free:
            return False, "自由出牌时必须出牌", None
        return True, "pass", None

    hand_ids = {c.card_id for c in player_hand}
    for c in played_cards:
        if c.card_id not in hand_ids:
            return False, f"手牌中没有 {c.display}", None

    hand = identify(played_cards)
    if hand is None:
        return False, "不是合法的牌型", None

    hand.cards = sort_cards(played_cards)

    if is_free or last_play is None:
        return True, "ok", hand

    if not can_beat(hand, last_play):
        return False, f"无法压过 {last_play.type_name}", hand

    return True, "ok", hand


def find_valid_plays(player_hand: list[Card], last_play: Hand | None, is_free: bool) -> list[list[Card]]:
    if not player_hand:
        return []

    freq = Counter(c.value for c in player_hand)
    value_cards: dict[int, list[Card]] = {}
    for c in player_hand:
        value_cards.setdefault(c.value, []).append(c)

    if is_free or last_play is None:
        return _find_free_plays(player_hand, freq, value_cards)

    result = []

    if last_play.hand_type in (HandType.SINGLE, HandType.PAIR, HandType.TRIPLE):
        need_count = {HandType.SINGLE: 1, HandType.PAIR: 2, HandType.TRIPLE: 3}[last_play.hand_type]
        for val in sorted(freq.keys()):
            if val > last_play.main_value and freq[val] >= need_count:
                result.append(value_cards[val][:need_count])

    elif last_play.hand_type == HandType.TRIPLE_ONE:
        for val in sorted(freq.keys()):
            if val > last_play.main_value and freq[val] >= 3:
                triple = value_cards[val][:3]
                for kv in sorted(freq.keys()):
                    if kv != val and freq[kv] >= 1:
                        result.append(triple + value_cards[kv][:1])
                        break

    elif last_play.hand_type == HandType.TRIPLE_TWO:
        for val in sorted(freq.keys()):
            if val > last_play.main_value and freq[val] >= 3:
                triple = value_cards[val][:3]
                for kv in sorted(freq.keys()):
                    if kv != val and freq[kv] >= 2:
                        result.append(triple + value_cards[kv][:2])
                        break

    elif last_play.hand_type == HandType.STRAIGHT:
        length = last_play.chain_length
        sorted_vals = sorted(v for v in freq.keys() if v < 15 and freq[v] >= 1)
        for start in sorted_vals:
            if start <= last_play.main_value:
                continue
            seq = []
            for offset in range(length):
                v = start + offset
                if v in freq and v < 15 and freq[v] >= 1:
                    seq.append(v)
                else:
                    break
            if len(seq) == length:
                cards = []
                for v in seq:
                    cards.append(value_cards[v][0])
                result.append(cards)

    elif last_play.hand_type == HandType.CONSECUTIVE_PAIRS:
        pair_count = last_play.chain_length
        sorted_vals = sorted(v for v in freq.keys() if v < 15 and freq[v] >= 2)
        for start in sorted_vals:
            if start <= last_play.main_value:
                continue
            seq = []
            for offset in range(pair_count):
                v = start + offset
                if v in freq and v < 15 and freq[v] >= 2:
                    seq.append(v)
                else:
                    break
            if len(seq) == pair_count:
                cards = []
                for v in seq:
                    cards.extend(value_cards[v][:2])
                result.append(cards)

    elif last_play.hand_type in (HandType.AIRPLANE, HandType.AIRPLANE_SINGLE, HandType.AIRPLANE_PAIR):
        chain_len = last_play.chain_length
        # 找连续 chain_len 组三条，main_value 更大
        triple_vals = sorted(v for v in freq.keys() if v < 15 and freq[v] >= 3)
        for start in triple_vals:
            if start <= last_play.main_value:
                continue
            seq = []
            for offset in range(chain_len):
                v = start + offset
                if v in freq and v < 15 and freq[v] >= 3:
                    seq.append(v)
                else:
                    break
            if len(seq) == chain_len:
                cards = []
                for v in seq:
                    cards.extend(value_cards[v][:3])
                if last_play.hand_type == HandType.AIRPLANE:
                    result.append(cards)
                elif last_play.hand_type == HandType.AIRPLANE_SINGLE:
                    kickers = []
                    for kv in sorted(freq.keys()):
                        if kv not in seq:
                            kickers.extend(value_cards[kv][:min(freq[kv], chain_len - len(kickers))])
                            if len(kickers) >= chain_len:
                                break
                    if len(kickers) >= chain_len:
                        result.append(cards + kickers[:chain_len])
                elif last_play.hand_type == HandType.AIRPLANE_PAIR:
                    pair_kickers = []
                    for kv in sorted(freq.keys()):
                        if kv not in seq and freq[kv] >= 2:
                            pair_kickers.extend(value_cards[kv][:2])
                            if len(pair_kickers) >= chain_len * 2:
                                break
                    if len(pair_kickers) >= chain_len * 2:
                        result.append(cards + pair_kickers[:chain_len * 2])

    elif last_play.hand_type in (HandType.FOUR_TWO_SINGLE, HandType.FOUR_TWO_PAIR):
        for val in sorted(freq.keys()):
            if freq[val] == 4 and val > last_play.main_value:
                four = value_cards[val][:4]
                if last_play.hand_type == HandType.FOUR_TWO_SINGLE:
                    kickers = []
                    for kv in sorted(freq.keys()):
                        if kv != val:
                            kickers.extend(value_cards[kv][:min(freq[kv], 2 - len(kickers))])
                            if len(kickers) >= 2:
                                break
                    if len(kickers) >= 2:
                        result.append(four + kickers[:2])
                else:
                    pair_kickers = []
                    for kv in sorted(freq.keys()):
                        if kv != val and freq[kv] >= 2:
                            pair_kickers.extend(value_cards[kv][:2])
                            if len(pair_kickers) >= 4:
                                break
                    if len(pair_kickers) >= 4:
                        result.append(four + pair_kickers[:4])

    elif last_play.hand_type == HandType.BOMB:
        for val in sorted(freq.keys()):
            if freq[val] == 4 and val > last_play.main_value:
                result.append(value_cards[val])

    # 炸弹和火箭始终可压非火箭牌型
    if last_play.hand_type != HandType.ROCKET:
        if last_play.hand_type != HandType.BOMB:
            for val in sorted(freq.keys()):
                if freq[val] == 4:
                    result.append(value_cards[val])
        jokers = [c for c in player_hand if c.value >= 16]
        if len(jokers) == 2:
            result.append(jokers)

    return result[:8] if result else []


def _find_free_plays(
    player_hand: list[Card],
    freq: Counter,
    value_cards: dict[int, list[Card]],
) -> list[list[Card]]:
    result = []
    sorted_vals = sorted(freq.keys())

    # 单张（最小的）
    if sorted_vals:
        result.append(value_cards[sorted_vals[0]][:1])

    # 对子（最小的）
    for v in sorted_vals:
        if freq[v] >= 2:
            result.append(value_cards[v][:2])
            break

    # 三条/三带一（最小的）
    for v in sorted_vals:
        if freq[v] >= 3:
            triple = value_cards[v][:3]
            kicker = None
            for kv in sorted_vals:
                if kv != v and freq[kv] >= 1:
                    kicker = value_cards[kv][:1]
                    break
            if kicker:
                result.append(triple + kicker)
            else:
                result.append(triple)
            break

    # 顺子（最短5张，找最小的）
    straight_vals = sorted(v for v in freq.keys() if v < 15 and freq[v] >= 1)
    if len(straight_vals) >= 5:
        for start_idx in range(len(straight_vals)):
            seq = [straight_vals[start_idx]]
            for j in range(start_idx + 1, len(straight_vals)):
                if straight_vals[j] == seq[-1] + 1:
                    seq.append(straight_vals[j])
                else:
                    break
            if len(seq) >= 5:
                cards = [value_cards[v][0] for v in seq[:5]]
                result.append(cards)
                break

    return result[:1] if result else []
