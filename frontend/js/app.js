let ws = null;
let reconnectTimer = null;
let openSeat = -1;

function connectWS() {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(`${protocol}//${location.host}/ws`);

    ws.onopen = () => {
        console.log('WebSocket connected');
        updateRoundInfo('\u5df2\u8fde\u63a5 - \u70b9\u51fb\u201c\u5f00\u59cb\u5bf9\u5c40\u201d');
    };

    ws.onclose = () => {
        console.log('WebSocket disconnected');
        updateRoundInfo('\u8fde\u63a5\u65ad\u5f00 - \u91cd\u8fde\u4e2d...');
        reconnectTimer = setTimeout(connectWS, 3000);
    };

    ws.onerror = (err) => {
        console.error('WebSocket error', err);
    };

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        handleMessage(msg);
    };
}

function handleMessage(msg) {
    const { type, data } = msg;

    switch (type) {
        case 'game_start':
            handleGameStart(data);
            break;
        case 'deal':
            handleDeal(data);
            break;
        case 'bid_turn':
            handleBidTurn(data);
            break;
        case 'bid_result':
            handleBidResult(data);
            break;
        case 'landlord_decided':
            handleLandlordDecided(data);
            break;
        case 'play_turn':
            handlePlayTurn(data);
            break;
        case 'thinking':
            handleThinking(data);
            break;
        case 'play_result':
            handlePlayResult(data);
            break;
        case 'game_over':
            handleGameOver(data);
            break;
        case 'bid_failed':
            updateRoundInfo('\u65e0\u4eba\u53eb\u5730\u4e3b\uff0c\u91cd\u65b0\u53d1\u724c...');
            break;
        case 'match_over':
            handleMatchOver(data);
            break;
        case 'status':
            updateRoundInfo(data.message);
            break;
    }
}

function handleGameStart(data) {
    resetGameState();
    GameState.gameId = data.game_id;
    GameState.round = data.round;
    GameState.phase = 'starting';
    GameState.playerOrder = data.players.map(p => p.id);

    data.players.forEach(p => {
        GameState.players[p.id] = p;
        if (GameState.scores[p.id] == null) GameState.scores[p.id] = 1000;
    });

    buildPlayerAreas();

    data.players.forEach(p => {
        renderPlayerInfo(p.id, p.name, '');
    });

    document.getElementById('last-play').innerHTML = '';
    document.getElementById('dizhu-cards').innerHTML = '';
    clearThinking();
    GameState.history = [];
    renderHistory();
    renderScores();

    closeSeatMenu();
    setSelectorGameMode(true);

    updateRoundInfo(`\u7b2c ${data.round}/${GameState.maxRounds} \u5c40 - \u53d1\u724c\u4e2d...`);
    document.getElementById('btn-start').style.display = 'none';
    document.getElementById('btn-stop').style.display = 'inline-block';
}

function handleDeal(data) {
    GameState.phase = 'dealt';
    updateHands(data.hands);
    GameState.dizhuCards = data.dizhu_cards;
    renderAllHandsAnimated();
    renderDizhuCardBacks(3);
    const totalCards = 17 * 3;
    for (let i = 0; i < totalCards; i++) {
        setTimeout(() => SoundManager.deal(), i * 60);
    }
    updateRoundInfo(`\u7b2c ${GameState.round}/${GameState.maxRounds} \u5c40 - \u53eb\u5730\u4e3b\u4e2d...`);
}

function handleBidTurn(data) {
    GameState.phase = 'bidding';
    setActivePlayer(data.player_id);
    startThinking(data.player_name);
    updateRoundInfo(`\u7b2c ${GameState.round}/${GameState.maxRounds} \u5c40 - ${data.player_name} \u6b63\u5728\u53eb\u5206...`);
}

function handleBidResult(data) {
    SoundManager.bid(data.bid);
    renderBidAction(data.player_id, data.bid);
}

function handleLandlordDecided(data) {
    GameState.landlordId = data.landlord_id;
    GameState.bidScore = data.bid_score || 0;
    GameState.phase = 'playing';

    for (const pid of Object.keys(GameState.players)) {
        const role = pid === data.landlord_id ? 'landlord' : 'farmer';
        const p = GameState.players[pid];
        renderPlayerInfo(pid, p.name, role);
    }

    if (data.landlord_hand) {
        GameState.hands[data.landlord_id] = {
            count: data.landlord_hand_count,
            cards: data.landlord_hand,
        };
    }

    renderAllHands();
    renderDizhuCards(data.dizhu_cards);
    SoundManager.landlord();
    updateRoundInfo(`\u7b2c ${GameState.round}/${GameState.maxRounds} \u5c40 - ${data.landlord_name} \u662f\u5730\u4e3b (\u53eb${data.bid_score}\u5206) - \u5bf9\u6218\u4e2d`);
}

function handlePlayTurn(data) {
    GameState.currentTurn = data.player_id;
    if (data.hands) updateHands(data.hands);
    renderAllHands();
    setActivePlayer(data.player_id);
    startThinking(data.player_name);

    const freeText = data.is_free ? '(\u81ea\u7531\u51fa\u724c)' : '';
    updateRoundInfo(`\u7b2c ${GameState.round}/${GameState.maxRounds} \u5c40 - ${data.player_name} \u6b63\u5728\u51fa\u724c${freeText}...`);
}

function handleThinking(data) {
    if (data.is_final) {
        finishThinking();
    } else {
        appendThinking(data.text);
    }
}

function handlePlayResult(data) {
    setActivePlayer(null);

    if (data.action === 'pass') {
        SoundManager.pass();
        renderPassAction(data.player_id);
        addHistory({ name: data.player_id, action: 'pass' });
    } else {
        SoundManager.play();
        renderLastPlay(data.cards, data.type_name);
        addHistory({
            name: data.player_id,
            action: 'play',
            cards_str: data.cards.map(c => c.display || c.rank).join(' '),
            type_name: data.type_name || '',
            hand_type: data.hand_type || '',
        });

        if (data.hand_type === 'BOMB') { triggerBombEffect(); SoundManager.bomb(); }
        if (data.hand_type === 'ROCKET') { triggerRocketEffect(); SoundManager.rocket(); }
    }

    GameState.hands[data.player_id] = GameState.hands[data.player_id] || {};
    GameState.hands[data.player_id].count = data.remaining;
    if (data.action === 'play' && GameState.hands[data.player_id].cards) {
        const playedIds = new Set((data.cards || []).map(c => c.id));
        GameState.hands[data.player_id].cards =
            GameState.hands[data.player_id].cards.filter(c => !playedIds.has(c.id));
    }

    renderAllHands();
    renderHistory();
}

function handleGameOver(data) {
    GameState.phase = 'finished';
    if (data.scores) {
        GameState.scores = data.scores;
    }
    if (data.score_changes) {
        GameState.scoreChanges = data.score_changes;
    }
    if (data.stats) {
        GameState.stats = data.stats;
    }
    if (data.max_rounds) {
        GameState.maxRounds = data.max_rounds;
    }
    SoundManager.victory();
    renderScores();
    showGameOver(data);

    setActivePlayer(null);
    setSelectorGameMode(false);
    updateRoundInfo(`\u7b2c ${data.round}/${data.max_rounds || 15} \u5c40 - ${data.winner_name} \u83b7\u80dc!`);
}

function handleMatchOver(data) {
    GameState.phase = 'match_over';
    if (data.scores) GameState.scores = data.scores;
    if (data.stats) GameState.stats = data.stats;
    GameState.scoreChanges = {};
    renderScores();
    showMatchOver(data);
    setActivePlayer(null);
    setSelectorGameMode(false);
    document.getElementById('btn-start').style.display = 'inline-block';
    document.getElementById('btn-stop').style.display = 'none';
    updateRoundInfo(`${data.total_rounds} \u5c40\u5bf9\u5f08\u7ed3\u675f!`);
}

// --- Model selector (chip + dropdown) ---

async function loadModels() {
    try {
        const resp = await fetch('/api/models');
        GameState.availableModels = await resp.json();
        updateChips();
    } catch (e) {
        console.error('Failed to load models', e);
    }
}

function updateChips() {
    const seatNames = ['\u5de6', '\u4e0a', '\u53f3'];
    for (let i = 0; i < 3; i++) {
        const el = document.getElementById(`chip-model-${i}`);
        if (!el) continue;
        const m = GameState.availableModels.find(x => x.key === GameState.selections[i]);
        el.textContent = m ? m.display : GameState.selections[i];
        el.style.color = m ? m.color : '#e0e0e0';
    }
}

function toggleSeatMenu(seat) {
    if (openSeat === seat) {
        closeSeatMenu();
        return;
    }

    openSeat = seat;
    const chip = document.getElementById(`chip-${seat}`);
    const dropdown = document.getElementById('seat-dropdown');

    document.querySelectorAll('.seat-chip').forEach(c => c.classList.remove('menu-open'));
    chip.classList.add('menu-open');

    const rect = chip.getBoundingClientRect();
    dropdown.style.left = rect.left + 'px';
    dropdown.style.bottom = (window.innerHeight - rect.top + 8) + 'px';
    dropdown.style.display = 'block';

    dropdown.innerHTML = '';
    GameState.availableModels.forEach(m => {
        const item = document.createElement('button');
        item.className = 'dropdown-item';
        if (GameState.selections[seat] === m.key) item.classList.add('active');
        if (!m.configured) item.classList.add('unconfigured');
        item.innerHTML = `
            <span class="dropdown-dot" style="background:${m.color}">${m.letter}</span>
            <span class="dropdown-name">${m.display}</span>
            ${!m.configured ? '<span class="dropdown-warn">(未配置)</span>' : ''}
        `;
        item.onclick = (e) => {
            e.stopPropagation();
            GameState.selections[seat] = m.key;
            updateChips();
            closeSeatMenu();
        };
        dropdown.appendChild(item);
    });
}

function closeSeatMenu() {
    openSeat = -1;
    const dropdown = document.getElementById('seat-dropdown');
    if (dropdown) dropdown.style.display = 'none';
    document.querySelectorAll('.seat-chip').forEach(c => c.classList.remove('menu-open'));
}

function setSelectorGameMode(inGame) {
    const sel = document.getElementById('model-selector');
    if (!sel) return;
    if (inGame) {
        sel.classList.add('hidden-in-game');
    } else {
        sel.classList.remove('hidden-in-game');
    }
}

document.addEventListener('click', (e) => {
    if (openSeat >= 0) {
        const dropdown = document.getElementById('seat-dropdown');
        const chip = document.getElementById(`chip-${openSeat}`);
        if (dropdown && !dropdown.contains(e.target) && chip && !chip.contains(e.target)) {
            closeSeatMenu();
        }
    }
});

async function testAllModels() {
    const btn = document.getElementById('btn-test');
    btn.disabled = true;
    btn.textContent = '测试中...';

    const unique = [...new Set(GameState.selections)];
    const results = {};

    for (const key of unique) {
        const indices = GameState.selections
            .map((s, i) => s === key ? i : -1)
            .filter(i => i >= 0);
        indices.forEach(i => setChipStatus(i, 'testing'));
    }

    const tests = unique.map(async (key) => {
        try {
            const resp = await fetch(`/api/test-model/${key}`);
            const data = await resp.json();
            results[key] = { ok: data.ok, error: data.error, reply: data.reply };
        } catch (e) {
            results[key] = { ok: false, error: e.message };
        }
    });

    await Promise.all(tests);

    const failures = [];
    for (let i = 0; i < 3; i++) {
        const key = GameState.selections[i];
        const r = results[key];
        setChipStatus(i, r.ok ? 'ok' : 'fail');
    }

    for (const key of unique) {
        const r = results[key];
        if (!r.ok) {
            const m = GameState.availableModels.find(x => x.key === key);
            failures.push(`${m ? m.display : key}: ${r.error || '未知错误'}`);
        }
    }

    if (failures.length > 0) {
        showTestResults(failures);
    }

    btn.disabled = false;
    btn.textContent = '测试连接';
}

function showTestResults(failures) {
    let panel = document.getElementById('test-result-panel');
    if (!panel) {
        panel = document.createElement('div');
        panel.id = 'test-result-panel';
        document.getElementById('app').appendChild(panel);
    }
    panel.innerHTML = `
        <div class="test-result-header">
            <span>连接测试失败</span>
            <button onclick="this.parentElement.parentElement.style.display='none'">&times;</button>
        </div>
        <div class="test-result-body">
            ${failures.map(f => `<div class="test-result-item">${f}</div>`).join('')}
        </div>
    `;
    panel.style.display = 'block';
}

function setChipStatus(seatIndex, state) {
    const el = document.getElementById(`chip-status-${seatIndex}`);
    if (!el) return;
    el.className = 'chip-status ' + state;
}

function startGame() {
    if (ws && ws.readyState === WebSocket.OPEN) {
        GameState.scores = {};
        GameState.scoreChanges = {};
        ws.send(JSON.stringify({
            type: 'start_game',
            selections: GameState.selections,
        }));
    }
}

function stopGame() {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'stop_game' }));
    }
    document.getElementById('btn-start').style.display = 'inline-block';
    document.getElementById('btn-stop').style.display = 'none';
    setSelectorGameMode(false);
}

function toggleMute() {
    const btn = document.getElementById('btn-mute');
    const muted = SoundManager.isEnabled();
    SoundManager.setEnabled(!muted);
    btn.textContent = muted ? '\u{1f507}' : '\u{1f50a}';
    btn.title = muted ? '取消静音' : '静音';
}

function toggleSidebar() {
    const sidebar = document.getElementById('right-sidebar');
    if (sidebar) sidebar.classList.toggle('sidebar-open');
}

// Init
connectWS();
loadModels();
