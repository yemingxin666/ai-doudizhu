function triggerBombEffect() {
    const table = document.getElementById('table');
    if (table) {
        table.classList.add('bomb-effect');
        setTimeout(() => table.classList.remove('bomb-effect'), 600);
    }
    const cards = document.querySelectorAll('#last-play .card');
    cards.forEach(c => c.classList.add('card-bomb'));
}

function triggerRocketEffect() {
    const table = document.getElementById('table');
    if (table) {
        table.classList.add('rocket-effect');
        setTimeout(() => table.classList.remove('rocket-effect'), 1000);
    }
}

function triggerPlayAnimation(playerId) {
    const pos = getPlayerPosition(playerId);
    const container = document.getElementById(`cards-${pos}`);
    if (container) {
        container.classList.add('play-anim');
        setTimeout(() => container.classList.remove('play-anim'), 500);
    }
}
