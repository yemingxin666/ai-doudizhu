const GameState = {
    gameId: null,
    round: 0,
    maxRounds: 5,
    players: {},
    playerOrder: [],
    hands: {},
    dizhuCards: [],
    landlordId: null,
    currentTurn: null,
    lastPlay: null,
    history: [],
    scores: {},
    scoreChanges: {},
    stats: {},
    bidScore: 0,
    phase: 'waiting',
    selections: ['claude', 'gpt', 'zhipu'],
    availableModels: [],
};

const SEAT_POSITIONS = ['left', 'top', 'right'];

function getPlayerPosition(playerId) {
    const idx = GameState.playerOrder.indexOf(playerId);
    if (idx >= 0) return SEAT_POSITIONS[idx];
    return SEAT_POSITIONS[0];
}

function resetGameState() {
    GameState.gameId = null;
    GameState.hands = {};
    GameState.dizhuCards = [];
    GameState.landlordId = null;
    GameState.currentTurn = null;
    GameState.lastPlay = null;
    GameState.history = [];
    GameState.scoreChanges = {};
    GameState.bidScore = 0;
    GameState.phase = 'waiting';
}

function updateHands(handsData) {
    for (const [pid, data] of Object.entries(handsData)) {
        GameState.hands[pid] = data;
    }
}

function addHistory(entry) {
    GameState.history.push(entry);
    if (GameState.history.length > 50) {
        GameState.history.shift();
    }
}
