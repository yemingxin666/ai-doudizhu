const SUIT_MAP = {
    'S': { symbol: '\u2660', color: 'black', name: 'spade' },
    'H': { symbol: '\u2665', color: 'red', name: 'heart' },
    'D': { symbol: '\u2666', color: 'red', name: 'diamond' },
    'C': { symbol: '\u2663', color: 'black', name: 'club' },
    'J': { symbol: '', color: '', name: 'joker' },
};

function createCardElement(card, mini) {
    const div = document.createElement('div');
    const sizeClass = mini ? ' card-mini' : '';

    if (card.suit === 'J') {
        const isRed = card.rank === '\u5927\u738b';
        div.className = `card${sizeClass} ${isRed ? 'joker-red' : 'joker-black'}`;
        div.innerHTML = `
            <div class="card-corner card-corner-tl">
                <span class="card-rank">${card.rank === '\u5927\u738b' ? '\u738b' : '\u738b'}</span>
            </div>
            <div class="card-center">${card.rank === '\u5927\u738b' ? '\u5927' : '\u5c0f'}</div>
            <div class="card-corner card-corner-br">
                <span class="card-rank">${card.rank === '\u5927\u738b' ? '\u738b' : '\u738b'}</span>
            </div>
        `;
    } else {
        const suitInfo = SUIT_MAP[card.suit] || SUIT_MAP['S'];
        div.className = `card${sizeClass} ${suitInfo.color}`;
        div.innerHTML = `
            <div class="card-corner card-corner-tl">
                <span class="card-rank">${card.rank}</span>
                <span class="card-suit-small">${suitInfo.symbol}</span>
            </div>
            <div class="card-center">${suitInfo.symbol}</div>
            <div class="card-corner card-corner-br">
                <span class="card-rank">${card.rank}</span>
                <span class="card-suit-small">${suitInfo.symbol}</span>
            </div>
        `;
    }

    return div;
}

function createCardBack(mini) {
    const div = document.createElement('div');
    div.className = 'card-back' + (mini ? ' card-mini' : '');
    return div;
}

function renderCards(container, cards, mini, stacked) {
    container.innerHTML = '';
    if (stacked) {
        const stack = document.createElement('div');
        stack.className = 'card-stack';
        cards.forEach(card => {
            stack.appendChild(createCardElement(card, mini));
        });
        container.appendChild(stack);
    } else {
        cards.forEach(card => {
            container.appendChild(createCardElement(card, mini));
        });
    }
}

function renderCardsAnimated(container, cards, mini, baseDelay) {
    container.innerHTML = '';
    const stack = document.createElement('div');
    stack.className = 'card-stack';
    container.appendChild(stack);

    cards.forEach((card, i) => {
        const el = createCardElement(card, mini);
        el.style.opacity = '0';
        el.style.transform = 'scale(0.3) translateY(-40px)';
        stack.appendChild(el);

        setTimeout(() => {
            el.style.transition = 'opacity 0.25s ease-out, transform 0.3s ease-out';
            el.style.opacity = '1';
            el.style.transform = 'scale(1) translateY(0)';
        }, baseDelay + i * 60);
    });
}

function renderCardBacksAnimated(container, count, mini, baseDelay) {
    container.innerHTML = '';
    const stack = document.createElement('div');
    stack.className = 'card-stack';
    container.appendChild(stack);

    const show = Math.min(count, 10);
    for (let i = 0; i < show; i++) {
        const el = createCardBack(mini);
        el.style.opacity = '0';
        el.style.transform = 'scale(0.3) translateY(-40px)';
        stack.appendChild(el);

        setTimeout(() => {
            el.style.transition = 'opacity 0.25s ease-out, transform 0.3s ease-out';
            el.style.opacity = '1';
            el.style.transform = 'scale(1) translateY(0)';
        }, baseDelay + i * 60);
    }
}

function renderCardBacks(container, count, mini) {
    container.innerHTML = '';
    const stack = document.createElement('div');
    stack.className = 'card-stack';
    const show = Math.min(count, 10);
    for (let i = 0; i < show; i++) {
        stack.appendChild(createCardBack(mini));
    }
    container.appendChild(stack);
    return container;
}
