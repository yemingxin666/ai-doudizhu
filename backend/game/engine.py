from __future__ import annotations
import asyncio
import random
import uuid
from enum import Enum, auto
from dataclasses import dataclass, field

from collections import Counter
from .cards import Card, create_deck, sort_cards, cards_to_str, ranks_to_str
from .hand import Hand, identify
from .rules import validate_play, find_valid_plays
from .constants import HandType, RANK_VALUE, RANK_ORDER
from backend.ai.base import BaseAIPlayer
from backend.ai.prompt import (
    SYSTEM_PROMPT, BID_PROMPT, PLAY_PROMPT,
    FREE_PLAY_TEXT, FOLLOW_PLAY_TEXT,
    MEMORY_HINT, NO_MEMORY_HINT,
)
from backend.ws.manager import ConnectionManager
from backend.config import GameConfig


class Phase(Enum):
    WAITING = auto()
    DEALING = auto()
    BIDDING = auto()
    PLAYING = auto()
    FINISHED = auto()


@dataclass
class PlayerState:
    player_id: str
    name: str
    ai: BaseAIPlayer
    hand: list[Card] = field(default_factory=list)
    role: str = "farmer"
    seat: int = 0


class GameEngine:
    def __init__(self, players: list[tuple[str, str, BaseAIPlayer]], ws: ConnectionManager, config: GameConfig):
        self.ws = ws
        self.config = config
        self.round_num = 0
        self.phase = Phase.WAITING
        self.players: list[PlayerState] = []
        for i, (pid, name, ai) in enumerate(players):
            self.players.append(PlayerState(player_id=pid, name=name, ai=ai, seat=i))

        self.dizhu_cards: list[Card] = []
        self.landlord_idx: int = -1
        self.current_idx: int = 0
        self.last_play: Hand | None = None
        self.last_player_idx: int = -1
        self.pass_count: int = 0
        self.history: list[dict] = []
        self.game_id: str = ""
        self.running = False
        self.scores = {p.player_id: 1000 for p in self.players}
        self.bid_score: int = 0
        self.bomb_count: int = 0
        self.landlord_play_count: int = 0
        self.farmer_play_count: int = 0
        self.max_rounds: int = 5
        self.played_cards: list[Card] = []
        self.player_played: dict[str, list[Card]] = {p.player_id: [] for p in self.players}
        self.player_memory: dict[str, str] = {p.player_id: "" for p in self.players}
        self.stats = {p.player_id: {"wins": 0, "rounds": 0, "bombs_used": 0, "landlord_count": 0, "landlord_wins": 0} for p in self.players}

    async def start_loop(self):
        self.running = True
        try:
            while self.running:
                await self._play_one_round()
                if self.round_num >= self.max_rounds:
                    await self._match_over()
                    break
                await asyncio.sleep(8)
        except asyncio.CancelledError:
            self.running = False
            self.phase = Phase.FINISHED

    def stop(self):
        self.running = False

    async def _play_one_round(self):
        self.round_num += 1
        self.game_id = str(uuid.uuid4())[:8]
        self.history = []
        self.last_play = None
        self.last_player_idx = -1
        self.pass_count = 0
        self.bomb_count = 0
        self.bid_score = 0
        self.landlord_play_count = 0
        self.farmer_play_count = 0
        self.played_cards = []
        self.player_played = {p.player_id: [] for p in self.players}
        self.player_memory = {p.player_id: "" for p in self.players}

        await self.ws.broadcast("game_start", {
            "game_id": self.game_id,
            "round": self.round_num,
            "players": [{"id": p.player_id, "name": p.name, "seat": p.seat} for p in self.players],
        })

        await asyncio.sleep(2)
        await self._deal()
        await asyncio.sleep(2)

        landlord = await self._bidding()
        if landlord is None:
            await self.ws.broadcast("bid_failed", {"message": "No one bid, re-dealing"})
            return

        await self._play_phase()

    async def _deal(self):
        self.phase = Phase.DEALING
        deck = create_deck()
        random.shuffle(deck)

        for p in self.players:
            p.hand = []
            p.role = "farmer"

        for i in range(17):
            for p in self.players:
                p.hand.append(deck.pop())

        self.dizhu_cards = deck[:3]

        for p in self.players:
            p.hand = sort_cards(p.hand)

        await self.ws.broadcast("deal", {
            "hands": {
                p.player_id: {
                    "count": len(p.hand),
                    "cards": [c.to_dict() for c in p.hand],
                } for p in self.players
            },
            "dizhu_cards": [c.to_dict() for c in self.dizhu_cards],
        })

    async def _bidding(self) -> PlayerState | None:
        self.phase = Phase.BIDDING
        first = random.randint(0, 2)
        max_bid = 0
        max_bidder = None
        bid_history = []

        for turn in range(3):
            idx = (first + turn) % 3
            p = self.players[idx]

            await self.ws.broadcast("bid_turn", {
                "player_id": p.player_id,
                "player_name": p.name,
                "max_bid": max_bid,
            })

            options = []
            if max_bid == 0:
                options = [0, 1, 2, 3]
            else:
                options = [0] + [i for i in range(max_bid + 1, 4)]

            options_str = "不叫(0)" + "".join(f", 叫{s}分" for s in options if s > 0)

            if bid_history:
                parts = []
                for h in bid_history:
                    bid_val = h['bid']
                    name = h['name']
                    text = '不叫' if bid_val == 0 else f'叫{bid_val}分'
                    parts.append(f"{name}:{text}")
                history_str = " -> ".join(parts)
            else:
                history_str = "还没有人叫过"

            system = SYSTEM_PROMPT.format(
                player_name=p.name,
                opponents=", ".join(op.name for op in self.players if op != p),
            )
            user = BID_PROMPT.format(
                count=len(p.hand),
                hand=cards_to_str(p.hand),
                hand_analysis=self._build_hand_analysis(p),
                bid_history=history_str,
                max_bid=max_bid,
                options=options_str,
            )

            thinking_text = ""
            decision = {"action": "bid", "score": 0}

            start_time = asyncio.get_event_loop().time()

            async for msg_type, content in p.ai.get_decision_stream(system, user):
                if msg_type == "text":
                    thinking_text += content
                    await self.ws.broadcast("thinking", {
                        "player_id": p.player_id,
                        "player_name": p.name,
                        "text": content,
                        "is_final": False,
                    })
                elif msg_type == "decision":
                    decision = content

            await self.ws.broadcast("thinking", {
                "player_id": p.player_id,
                "player_name": p.name,
                "text": "",
                "is_final": True,
            })

            elapsed = asyncio.get_event_loop().time() - start_time
            delay = random.uniform(self.config.think_delay_min, self.config.think_delay_max)
            if elapsed < delay:
                await asyncio.sleep(delay - elapsed)

            bid = int(decision.get("score", 0))
            if bid not in options:
                bid = 0

            bid_history.append({"name": p.name, "bid": bid})

            await self.ws.broadcast("bid_result", {
                "player_id": p.player_id,
                "player_name": p.name,
                "bid": bid,
            })

            if bid > max_bid:
                max_bid = bid
                max_bidder = p
            if bid == 3:
                break

            await asyncio.sleep(1)

        if max_bidder is None:
            return None

        self.landlord_idx = self.players.index(max_bidder)
        self.bid_score = max_bid
        max_bidder.role = "landlord"
        max_bidder.hand.extend(self.dizhu_cards)
        max_bidder.hand = sort_cards(max_bidder.hand)

        await self.ws.broadcast("landlord_decided", {
            "landlord_id": max_bidder.player_id,
            "landlord_name": max_bidder.name,
            "dizhu_cards": [c.to_dict() for c in self.dizhu_cards],
            "landlord_hand": [c.to_dict() for c in max_bidder.hand],
            "landlord_hand_count": len(max_bidder.hand),
            "bid_score": max_bid,
        })

        await asyncio.sleep(3)
        return max_bidder

    async def _play_phase(self):
        self.phase = Phase.PLAYING
        self.current_idx = self.landlord_idx
        self.last_play = None
        self.pass_count = 0

        while self.phase == Phase.PLAYING:
            p = self.players[self.current_idx]
            is_free = self.last_play is None or self.pass_count >= 2

            if is_free:
                self.last_play = None
                self.pass_count = 0

            await self.ws.broadcast("play_turn", {
                "player_id": p.player_id,
                "player_name": p.name,
                "is_free": is_free,
                "last_play": self.last_play.to_dict() if self.last_play else None,
                "hands": {
                    pl.player_id: {
                        "count": len(pl.hand),
                        "cards": [c.to_dict() for c in pl.hand],
                    } for pl in self.players
                },
            })

            # 非自由出牌时，检测是否有能打的牌，没有则自动 pass（省 API 调用）
            if not is_free and self.last_play is not None:
                valid_plays = find_valid_plays(p.hand, self.last_play, False)
                if not valid_plays:
                    await self.ws.broadcast("thinking", {
                        "player_id": p.player_id,
                        "player_name": p.name,
                        "text": f"手中没有能压过的牌，自动跳过。",
                        "is_final": False,
                    })
                    await asyncio.sleep(random.uniform(1.0, 2.0))
                    await self.ws.broadcast("thinking", {
                        "player_id": p.player_id,
                        "player_name": p.name,
                        "text": "",
                        "is_final": True,
                    })
                    self.pass_count += 1
                    self.history.append({
                        "name": p.name,
                        "player_id": p.player_id,
                        "action": "pass",
                        "cards_str": "",
                    })
                    await self.ws.broadcast("play_result", {
                        "player_id": p.player_id,
                        "player_name": p.name,
                        "action": "pass",
                        "remaining": len(p.hand),
                    })
                    await asyncio.sleep(1)
                    self.current_idx = (self.current_idx + 1) % 3
                    continue

            requirement = FREE_PLAY_TEXT if is_free else FOLLOW_PLAY_TEXT.format(
                last_play=cards_to_str(self.last_play.cards) if self.last_play else "",
                last_type=self.last_play.type_name if self.last_play else "",
            )

            recent_history = self.history[-12:] if self.history else []
            history_str = "\n".join(
                f"  {h['name']}: {'不出' if h['action'] == 'pass' else h['cards_str'] + '(' + h.get('type_name', '') + ')'}"
                for h in recent_history
            ) if recent_history else "  (本局开始)"

            prev_memory = self.player_memory.get(p.player_id, "")
            memory_hint = MEMORY_HINT.format(memory=prev_memory) if prev_memory else NO_MEMORY_HINT

            system = SYSTEM_PROMPT.format(
                player_name=p.name,
                opponents=", ".join(op.name for op in self.players if op != p),
            )
            user = PLAY_PROMPT.format(
                role="地主" if p.role == "landlord" else "农民",
                hand_count=len(p.hand),
                hand=cards_to_str(p.hand),
                hand_analysis=self._build_hand_analysis(p),
                player_analysis=self._build_player_analysis(p),
                dizhu_cards=cards_to_str(self.dizhu_cards),
                history=history_str,
                played_cards_summary=self._build_played_summary(),
                requirement=requirement,
                memory_hint=memory_hint,
            )

            played, hand_result = await self._get_ai_play(p, system, user, is_free)

            if played is None:
                self.pass_count += 1
                self.history.append({
                    "name": p.name,
                    "player_id": p.player_id,
                    "action": "pass",
                    "cards_str": "",
                })
                await self.ws.broadcast("play_result", {
                    "player_id": p.player_id,
                    "player_name": p.name,
                    "action": "pass",
                    "remaining": len(p.hand),
                })
            else:
                for c in played:
                    p.hand.remove(c)
                self.played_cards.extend(played)
                self.player_played[p.player_id].extend(played)
                self.last_play = hand_result
                self.last_player_idx = self.current_idx
                self.pass_count = 0

                if hand_result.hand_type in (HandType.BOMB, HandType.ROCKET):
                    self.bomb_count += 1

                if p.role == "landlord":
                    self.landlord_play_count += 1
                else:
                    self.farmer_play_count += 1

                self.history.append({
                    "name": p.name,
                    "player_id": p.player_id,
                    "action": "play",
                    "cards_str": cards_to_str(played),
                    "type_name": hand_result.type_name,
                })

                await self.ws.broadcast("play_result", {
                    "player_id": p.player_id,
                    "player_name": p.name,
                    "action": "play",
                    "cards": [c.to_dict() for c in played],
                    "hand_type": hand_result.hand_type.name,
                    "type_name": hand_result.type_name,
                    "remaining": len(p.hand),
                })

                if len(p.hand) == 0:
                    await self._game_over(p)
                    return

            await asyncio.sleep(1)
            self.current_idx = (self.current_idx + 1) % 3

    # Sentinel: AI explicitly chose to pass (not a failure)
    _PASS = "DELIBERATE_PASS"

    async def _get_ai_play(
        self, p: PlayerState, system: str, user: str, is_free: bool
    ) -> tuple[list[Card] | None, Hand | None]:
        played, hand, thinking, status = await self._try_ai_play_once(p, system, user, is_free)

        # AI 主动 pass（非自由出牌时合法）
        if status == self._PASS:
            self._save_memory(p, thinking)
            return None, None

        # 出牌成功
        if played is not None:
            self._save_memory(p, thinking)
            return played, hand

        # 出牌失败 — 纠错重试一次
        error_msg = "自由出牌时必须出牌，不能pass" if is_free else "出牌不合法或无法压过上家"
        retry_user = user + f"\n\n**你上次出牌无效：{error_msg}。请重新决策。**"
        await self.ws.broadcast("thinking", {
            "player_id": p.player_id,
            "player_name": p.name,
            "text": f"\n[出牌无效: {error_msg}，重试中...]\n",
            "is_final": False,
        })
        played, hand, thinking, status = await self._try_ai_play_once(p, system, retry_user, is_free)

        if status == self._PASS:
            self._save_memory(p, thinking)
            return None, None
        if played is not None:
            self._save_memory(p, thinking)
            return played, hand

        # 最终 fallback
        if is_free:
            fallback = find_valid_plays(p.hand, self.last_play, True)
            if fallback:
                played = fallback[0]
                hand = identify(played)
                if hand:
                    hand.cards = played
                    return played, hand

        return None, None

    def _save_memory(self, p: PlayerState, thinking: str):
        memory = self._extract_strategy_summary(thinking)
        if memory:
            self.player_memory[p.player_id] = memory

    @staticmethod
    def _extract_strategy_summary(thinking: str) -> str:
        if not thinking:
            return ""
        lines = thinking.strip().split("\n")
        filtered = [l for l in lines if not l.strip().startswith("{")]
        text = "\n".join(filtered).strip()
        if len(text) > 200:
            text = "..." + text[-200:]
        return text

    async def _try_ai_play_once(
        self, p: PlayerState, system: str, user: str, is_free: bool
    ) -> tuple[list[Card] | None, Hand | None, str, str]:
        """Returns (played_cards, hand, thinking_text, status).
        status: 'ok' = valid play, 'DELIBERATE_PASS' = AI chose pass, 'fail' = invalid play.
        """
        start_time = asyncio.get_event_loop().time()
        thinking_text = ""
        decision = {"action": "pass"}

        async for msg_type, content in p.ai.get_decision_stream(system, user):
            if msg_type == "text":
                thinking_text += content
                await self.ws.broadcast("thinking", {
                    "player_id": p.player_id,
                    "player_name": p.name,
                    "text": content,
                    "is_final": False,
                })
            elif msg_type == "decision":
                decision = content

        await self.ws.broadcast("thinking", {
            "player_id": p.player_id,
            "player_name": p.name,
            "text": "",
            "is_final": True,
        })

        elapsed = asyncio.get_event_loop().time() - start_time
        delay = random.uniform(self.config.think_delay_min, self.config.think_delay_max)
        if elapsed < delay:
            await asyncio.sleep(delay - elapsed)

        # AI 主动选择 pass
        if decision.get("action") == "pass":
            if not is_free:
                return None, None, thinking_text, self._PASS
            # 自由出牌时 pass 不合法，视为失败
            return None, None, thinking_text, "fail"

        # AI 尝试出牌
        if decision.get("action") == "play":
            card_ranks = decision.get("cards", [])
            played = self._resolve_cards(p, card_ranks)
            if played:
                valid, msg, hand = validate_play(played, p.hand, self.last_play, is_free)
                if valid and hand:
                    return played, hand, thinking_text, "ok"

        return None, None, thinking_text, "fail"

    def _resolve_cards(self, p: PlayerState, card_ranks: list[str]) -> list[Card] | None:
        if not card_ranks:
            return None

        result = []
        available = list(p.hand)

        for rank_str in card_ranks:
            rank_str = str(rank_str).strip().upper()
            rank_map = {
                "JOKER_BLACK": "小王", "JOKER_RED": "大王",
                "BJ": "小王", "RJ": "大王",
                "小王": "小王", "大王": "大王",
            }
            rank = rank_map.get(rank_str, rank_str)

            found = None
            for c in available:
                if c.rank == rank or c.rank.upper() == rank:
                    found = c
                    break
            if found is None:
                for c in available:
                    if str(c.value) == rank:
                        found = c
                        break

            if found is None:
                return None
            result.append(found)
            available.remove(found)

        return result

    def _build_played_summary(self) -> str:
        if not self.played_cards:
            return "  暂无（本局刚开始）"
        freq = Counter(c.rank for c in self.played_cards)
        all_ranks = RANK_ORDER + ["小王", "大王"]
        total_counts = {r: 4 for r in RANK_ORDER}
        total_counts["小王"] = 1
        total_counts["大王"] = 1
        parts = []
        for r in all_ranks:
            played = freq.get(r, 0)
            total = total_counts[r]
            if played > 0:
                parts.append(f"{r}({played}/{total})")
        return "  已出: " + " ".join(parts) if parts else "  暂无"

    def _build_player_analysis(self, current_player: PlayerState) -> str:
        lines = []
        for pl in self.players:
            if pl.player_id == current_player.player_id:
                continue
            role = "地主" if pl.role == "landlord" else "农民"
            relation = "对手" if pl.role != current_player.role else "队友"
            played = self.player_played[pl.player_id]
            played_freq = Counter(c.rank for c in played)

            big_cards_played = sum(played_freq.get(r, 0) for r in ["2", "A", "K"])
            total_counts = {r: 4 for r in RANK_ORDER}
            total_counts["小王"] = 1
            total_counts["大王"] = 1
            all_freq = Counter(c.rank for c in self.played_cards)
            remaining_big = sum(total_counts.get(r, 0) - all_freq.get(r, 0) for r in ["2", "A", "K", "小王", "大王"])

            played_str = cards_to_str(sort_cards(played)) if played else "暂无出牌"
            lines.append(
                f"  {pl.name}({role},{relation}): 剩{len(pl.hand)}张 | "
                f"已出大牌{big_cards_played}张 | 已出: {played_str}"
            )

        lines.append(f"  场上未出的大牌(2/A/K/王)还剩约{self._count_remaining_big()}张")
        return "\n".join(lines)

    def _count_remaining_big(self) -> int:
        total = {"2": 4, "A": 4, "K": 4, "小王": 1, "大王": 1}
        freq = Counter(c.rank for c in self.played_cards)
        return sum(total[r] - freq.get(r, 0) for r in total)

    def _build_hand_analysis(self, p: PlayerState) -> str:
        if not p.hand:
            return "  手牌为空"
        freq = Counter(c.value for c in p.hand)
        singles = []
        pairs = []
        triples = []
        bombs = []
        for val in sorted(freq.keys()):
            rank = next(c.rank for c in p.hand if c.value == val)
            cnt = freq[val]
            if cnt == 1:
                singles.append(rank)
            elif cnt == 2:
                pairs.append(rank)
            elif cnt == 3:
                triples.append(rank)
            elif cnt == 4:
                bombs.append(rank)

        # 检测顺子潜力
        single_vals = sorted(v for v in freq.keys() if v < 15 and freq[v] >= 1)
        max_seq = 0
        cur_seq = 1
        for i in range(1, len(single_vals)):
            if single_vals[i] == single_vals[i - 1] + 1:
                cur_seq += 1
                max_seq = max(max_seq, cur_seq)
            else:
                cur_seq = 1
        if len(single_vals) >= 1:
            max_seq = max(max_seq, cur_seq)

        group_count = len(singles) + len(pairs) + len(triples) + len(bombs)
        lines = [f"  手牌组数: {group_count}组"]
        if bombs:
            lines.append(f"  炸弹: {','.join(bombs)}")
        if triples:
            lines.append(f"  三条: {','.join(triples)}")
        if pairs:
            lines.append(f"  对子: {','.join(pairs)}")
        if singles:
            lines.append(f"  散牌: {','.join(singles)}")
        if max_seq >= 5:
            lines.append(f"  顺子潜力: 最长连续{max_seq}张")
        if max_seq >= 3 and len(pairs) >= 3:
            lines.append(f"  连对潜力: 有可能")

        jokers = [c.rank for c in p.hand if c.value >= 16]
        if len(jokers) == 2:
            lines.append("  火箭: 有大小王!")
        elif jokers:
            lines.append(f"  王牌: {jokers[0]}")

        return "\n".join(lines)

    def _calc_spring(self, winner: PlayerState) -> bool:
        if winner.role == "landlord":
            return self.farmer_play_count == 0
        return self.landlord_play_count <= 1

    async def _game_over(self, winner: PlayerState):
        self.phase = Phase.FINISHED
        winner_side = "landlord" if winner.role == "landlord" else "farmer"

        is_spring = self._calc_spring(winner)
        spring_mult = 2 if is_spring else 1
        base = self.bid_score * 100 * (self.bomb_count + 1) * spring_mult

        score_changes = {}
        for p in self.players:
            self.stats[p.player_id]["rounds"] += 1
            if p.role == "landlord":
                self.stats[p.player_id]["landlord_count"] += 1

            if winner_side == "landlord":
                if p.role == "landlord":
                    score_changes[p.player_id] = base * 2
                    self.stats[p.player_id]["wins"] += 1
                    self.stats[p.player_id]["landlord_wins"] += 1
                else:
                    score_changes[p.player_id] = -base
            else:
                if p.role == "landlord":
                    score_changes[p.player_id] = -base * 2
                else:
                    score_changes[p.player_id] = base
                    self.stats[p.player_id]["wins"] += 1

        for pid, delta in score_changes.items():
            self.scores[pid] = self.scores.get(pid, 1000) + delta

        await self.ws.broadcast("game_over", {
            "winner_side": winner_side,
            "winner_id": winner.player_id,
            "winner_name": winner.name,
            "round": self.round_num,
            "max_rounds": self.max_rounds,
            "total_plays": len(self.history),
            "bid_score": self.bid_score,
            "bomb_count": self.bomb_count,
            "is_spring": is_spring,
            "base_score": base,
            "score_changes": score_changes,
            "scores": dict(self.scores),
            "stats": dict(self.stats),
            "hands": {
                p.player_id: {
                    "cards": [c.to_dict() for c in p.hand],
                    "count": len(p.hand),
                } for p in self.players
            },
        })

    async def _match_over(self):
        ranking = sorted(self.scores.items(), key=lambda x: x[1], reverse=True)
        await self.ws.broadcast("match_over", {
            "total_rounds": self.max_rounds,
            "ranking": [
                {"player_id": pid, "name": next(p.name for p in self.players if p.player_id == pid), "score": score}
                for pid, score in ranking
            ],
            "scores": dict(self.scores),
            "stats": dict(self.stats),
        })
        self.running = False
