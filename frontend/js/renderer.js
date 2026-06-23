const MODEL_COLORS = {
    claude: { bg: 'linear-gradient(135deg, #d97706, #b45309)', glow: '#d97706', letter: 'C' },
    gpt: { bg: 'linear-gradient(135deg, #10a37f, #0d8060)', glow: '#10a37f', letter: 'G' },
    gemini: { bg: 'linear-gradient(135deg, #8b5cf6, #7c3aed)', glow: '#8b5cf6', letter: 'Ge' },
    zhipu: { bg: 'linear-gradient(135deg, #3b82f6, #2563eb)', glow: '#3b82f6', letter: 'Z' },
};

const ROBOT_SVG = `<svg viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="14" y="22" width="36" height="30" rx="6" fill="currentColor" opacity="0.15" stroke="currentColor" stroke-width="2"/>
  <rect x="18" y="28" width="10" height="8" rx="3" fill="currentColor" opacity="0.9"/>
  <rect x="36" y="28" width="10" height="8" rx="3" fill="currentColor" opacity="0.9"/>
  <circle cx="23" cy="32" r="2" fill="#fff"/>
  <circle cx="41" cy="32" r="2" fill="#fff"/>
  <rect x="24" y="40" width="16" height="3" rx="1.5" fill="currentColor" opacity="0.5"/>
  <line x1="32" y1="14" x2="32" y2="22" stroke="currentColor" stroke-width="2"/>
  <circle cx="32" cy="12" r="3" fill="currentColor" opacity="0.8"/>
  <line x1="10" y1="34" x2="14" y2="34" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
  <line x1="50" y1="34" x2="54" y2="34" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
</svg>`;

const CROWN_SVG = `<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M3 18h18L19 8l-5 4-2-6-2 6-5-4-2 10z" fill="#ffd700" stroke="#b8860b" stroke-width="1"/>
  <rect x="3" y="18" width="18" height="3" rx="1" fill="#ffd700" stroke="#b8860b" stroke-width="0.5"/>
</svg>`;

function buildPlayerAreas() {
    const seats = ['left', 'top', 'right'];
    seats.forEach((seat, i) => {
        const existing = document.getElementById(`player-${seat}`);
        if (existing) existing.remove();
    });

    const table = document.getElementById('table');
    const centerArea = document.getElementById('center-area');

    GameState.playerOrder.forEach((pid, i) => {
        const seat = seats[i];
        const p = GameState.players[pid];
        const modelKey = GameState.selections[i];
        const style = MODEL_COLORS[modelKey] || MODEL_COLORS.gpt;
        const score = GameState.scores[pid] != null ? GameState.scores[pid] : 1000;

        const div = document.createElement('div');
        div.id = `player-${seat}`;
        div.className = `player-area ${seat}`;
        div.innerHTML = `
            <div class="player-info">
                <div class="avatar-wrap">
                    <div class="avatar robot-avatar" id="avatar-${pid}" style="color:${style.glow};border-color:${style.glow}">${ROBOT_SVG}</div>
                    <div class="crown-badge" id="crown-${pid}" style="display:none">${CROWN_SVG}</div>
                </div>
                <div class="player-meta">
                    <div class="player-name" id="name-${pid}">${p.name}</div>
                    <div class="player-role" id="role-${pid}"></div>
                    <div class="player-stats">
                        <span class="stat-score" id="stat-score-${pid}">${score}</span>
                        <span class="stat-sep">|</span>
                        <span class="card-count" id="count-${pid}">17张</span>
                    </div>
                </div>
            </div>
            <div class="player-cards" id="cards-${pid}"></div>
            <div class="player-action" id="action-${pid}"></div>
        `;
        table.insertBefore(div, centerArea);
    });
}

function renderPlayerInfo(playerId, name, role) {
    const nameEl = document.getElementById(`name-${playerId}`);
    const roleEl = document.getElementById(`role-${playerId}`);
    const crownEl = document.getElementById(`crown-${playerId}`);

    if (nameEl) nameEl.textContent = name;
    if (crownEl) crownEl.style.display = role === 'landlord' ? 'block' : 'none';
    if (roleEl) {
        if (role === 'landlord') {
            roleEl.textContent = '\u5730\u4e3b';
            roleEl.className = 'player-role landlord';
        } else if (role === 'farmer') {
            roleEl.textContent = '\u519c\u6c11';
            roleEl.className = 'player-role farmer';
        } else {
            roleEl.textContent = '';
            roleEl.className = 'player-role';
        }
    }
}

function renderPlayerCards(playerId) {
    const data = GameState.hands[playerId];
    if (!data) return;

    const container = document.getElementById(`cards-${playerId}`);
    const countEl = document.getElementById(`count-${playerId}`);
    if (!container) return;

    if (data.cards && data.cards.length > 0) {
        renderCards(container, data.cards, true, true);
    } else {
        renderCardBacks(container, data.count, true);
    }

    if (countEl) countEl.textContent = `${data.count}\u5f20`;
}

function renderAllHands() {
    for (const pid of Object.keys(GameState.hands)) {
        renderPlayerCards(pid);
    }
}

function renderAllHandsAnimated() {
    const players = GameState.playerOrder;
    const totalPerPlayer = 17;

    players.forEach((pid, playerIdx) => {
        const data = GameState.hands[pid];
        if (!data) return;

        const container = document.getElementById(`cards-${pid}`);
        const countEl = document.getElementById(`count-${pid}`);
        if (!container) return;

        const baseDelay = playerIdx * 120;

        if (data.cards && data.cards.length > 0) {
            renderCardsAnimated(container, data.cards, true, baseDelay);
        } else {
            renderCardBacksAnimated(container, data.count, true, baseDelay);
        }

        if (countEl) {
            countEl.style.opacity = '0';
            setTimeout(() => {
                countEl.textContent = `${data.count}\u5f20`;
                countEl.style.transition = 'opacity 0.3s';
                countEl.style.opacity = '1';
            }, baseDelay + totalPerPlayer * 60);
        }
    });
}

function renderDizhuCards(cards) {
    const container = document.getElementById('dizhu-cards');
    if (!container) return;

    const existing = container.querySelectorAll('.card-back');
    if (existing.length > 0) {
        existing.forEach((back, i) => {
            setTimeout(() => {
                back.style.transition = 'transform 0.4s ease, opacity 0.2s';
                back.style.transform = 'rotateY(90deg)';
                back.style.opacity = '0';
                setTimeout(() => {
                    const cardEl = createCardElement(cards[i], true);
                    cardEl.style.transform = 'rotateY(-90deg)';
                    cardEl.style.opacity = '0';
                    back.replaceWith(cardEl);
                    requestAnimationFrame(() => {
                        cardEl.style.transition = 'transform 0.4s ease, opacity 0.2s';
                        cardEl.style.transform = 'rotateY(0deg)';
                        cardEl.style.opacity = '1';
                    });
                }, 250);
            }, i * 200);
        });
    } else {
        renderCards(container, cards, true, false);
    }
}

function renderDizhuCardBacks(count) {
    const container = document.getElementById('dizhu-cards');
    if (!container) return;
    container.innerHTML = '';
    for (let i = 0; i < count; i++) {
        container.appendChild(createCardBack(true));
    }
}

function renderLastPlay(cards, typeName) {
    const container = document.getElementById('last-play');
    if (!container) return;

    container.innerHTML = '';
    if (cards && cards.length > 0) {
        const wrapper = document.createElement('div');
        wrapper.className = 'fade-in';
        wrapper.style.display = 'flex';
        wrapper.style.gap = '4px';
        wrapper.style.justifyContent = 'center';
        wrapper.style.flexWrap = 'wrap';
        cards.forEach(card => {
            wrapper.appendChild(createCardElement(card, false));
        });
        if (typeName) {
            const label = document.createElement('div');
            label.style.cssText = 'position:absolute;bottom:-25px;width:100%;text-align:center;color:#ffd700;font-size:14px;';
            label.textContent = typeName;
            wrapper.style.position = 'relative';
            wrapper.appendChild(label);
        }
        container.appendChild(wrapper);
    }
}

function renderPassAction(playerId) {
    const el = document.getElementById(`action-${playerId}`);
    if (el) {
        el.innerHTML = '<span class="pass-text">\u4e0d\u51fa</span>';
        setTimeout(() => { el.innerHTML = ''; }, 3000);
    }
}

function renderBidAction(playerId, bid) {
    const el = document.getElementById(`action-${playerId}`);
    if (el) {
        const text = bid === 0 ? '\u4e0d\u53eb' : `\u53eb${bid}\u5206`;
        el.innerHTML = `<span class="bid-text">${text}</span>`;
        setTimeout(() => { el.innerHTML = ''; }, 3000);
    }
}

function setActivePlayer(playerId) {
    document.querySelectorAll('.player-area').forEach(el => el.classList.remove('active'));
    if (playerId) {
        const pos = getPlayerPosition(playerId);
        const el = document.getElementById(`player-${pos}`);
        if (el) el.classList.add('active');
    }
}

function renderHistory() {
    const list = document.getElementById('history-list');
    if (!list) return;

    const recent = GameState.history.slice(-20);
    list.innerHTML = recent.map(h => {
        const displayName = GameState.players[h.name]?.name || h.name;
        if (h.action === 'pass') {
            return `<div class="history-item"><span class="h-name">${displayName}</span>: <span class="h-pass">\u4e0d\u51fa</span></div>`;
        } else {
            const isBomb = h.hand_type === 'BOMB';
            const isRocket = h.hand_type === 'ROCKET';
            const highlight = (isBomb || isRocket) ? ' h-bomb' : '';
            const typeBadge = h.type_name ? `<span class="h-type${highlight}">${h.type_name}</span>` : '';
            return `<div class="history-item${highlight}"><span class="h-name">${displayName}</span>: <span class="h-cards">${h.cards_str || ''}</span> ${typeBadge}</div>`;
        }
    }).join('');

    const panel = document.getElementById('history-panel');
    if (panel) panel.scrollTop = panel.scrollHeight;
}

function renderScores() {
    const list = document.getElementById('score-list');
    if (!list) return;
    list.innerHTML = '';

    const sorted = [...GameState.playerOrder].sort((a, b) =>
        (GameState.scores[b] || 1000) - (GameState.scores[a] || 1000)
    );

    sorted.forEach((pid, idx) => {
        const p = GameState.players[pid];
        const name = p ? p.name : pid;
        const score = GameState.scores[pid] != null ? GameState.scores[pid] : 1000;
        const delta = GameState.scoreChanges[pid] || 0;
        const stat = GameState.stats[pid];

        const row = document.createElement('div');
        row.className = 'score-row' + (idx === 0 ? ' score-first' : '');

        const rankEl = `<span class="score-rank">#${idx + 1}</span>`;
        const nameEl = `<span class="score-name">${name}</span>`;
        const scoreEl = `<span class="score-value">${score}</span>`;

        let deltaEl = '';
        if (delta !== 0) {
            const cls = delta > 0 ? 'score-up' : 'score-down';
            const sign = delta > 0 ? '+' : '';
            deltaEl = `<span class="score-delta ${cls}">${sign}${delta}</span>`;
        }

        let statsEl = '';
        if (stat && stat.rounds > 0) {
            const winRate = Math.round((stat.wins / stat.rounds) * 100);
            const landlordRate = stat.landlord_count > 0
                ? Math.round((stat.landlord_wins / stat.landlord_count) * 100) + '%'
                : '-';
            statsEl = `<div class="score-stats">${stat.wins}胜${stat.rounds - stat.wins}负 (${winRate}%) | 地主胜率:${landlordRate}</div>`;
        }

        row.innerHTML = `${rankEl}<div class="score-info">${nameEl}${statsEl}</div><span class="score-right">${deltaEl}${scoreEl}</span>`;
        list.appendChild(row);
    });

    for (const pid of GameState.playerOrder) {
        const el = document.getElementById(`stat-score-${pid}`);
        if (el) {
            const s = GameState.scores[pid] != null ? GameState.scores[pid] : 1000;
            el.textContent = s;
        }
    }
}

function showGameOver(data) {
    const overlay = document.getElementById('game-over');
    const title = document.getElementById('winner-text');
    const detail = document.getElementById('winner-detail');

    const sideName = data.winner_side === 'landlord' ? '\u5730\u4e3b' : '\u519c\u6c11';
    title.textContent = `${data.winner_name} \u83b7\u80dc\uff01`;
    title.className = 'winner-glow';

    const springText = data.is_spring ? ' | \u6625\u5929' : '';
    const bombText = data.bomb_count > 0 ? ` | ${data.bomb_count}\u4e2a\u70b8\u5f39` : '';
    detail.textContent = `${sideName}\u80dc | \u53eb${data.bid_score}\u5206 | \u5e95\u5206\u00d7${data.base_score}${bombText}${springText}`;

    overlay.style.display = 'flex';
    setTimeout(() => { overlay.style.display = 'none'; }, 8000);
}

function showMatchOver(data) {
    const overlay = document.getElementById('game-over');
    const title = document.getElementById('winner-text');
    const detail = document.getElementById('winner-detail');

    const champion = data.ranking[0];
    title.textContent = `${champion.name} \u8868\u73b0\u6700\u4f73\uff01`;
    title.className = 'winner-glow';

    const lines = data.ranking.map((r, i) =>
        `#${i + 1} ${r.name}: ${r.score}\u5206`
    ).join('  |  ');
    detail.textContent = `${data.total_rounds}\u5c40\u5bf9\u5f08\u7ed3\u675f | ${lines}`;

    const hint = overlay.querySelector('.next-hint');
    if (hint) hint.textContent = '\u5bf9\u5f08\u5df2\u7ed3\u675f';

    overlay.style.display = 'flex';
}

function updateRoundInfo(text) {
    const el = document.getElementById('round-info');
    if (el) el.textContent = text;
}
