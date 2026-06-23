from .hand import Hand
from .constants import HandType


def can_beat(play: Hand, last_play: Hand) -> bool:
    if play.hand_type == HandType.ROCKET:
        return True

    if play.hand_type == HandType.BOMB:
        if last_play.hand_type == HandType.ROCKET:
            return False
        if last_play.hand_type == HandType.BOMB:
            return play.main_value > last_play.main_value
        return True

    if play.hand_type != last_play.hand_type:
        return False
    if play.chain_length != last_play.chain_length:
        return False
    return play.main_value > last_play.main_value
