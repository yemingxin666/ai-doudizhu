const SoundManager = (() => {
    let enabled = true;
    let volume = 0.5;
    const cache = {};

    function load(name, src) {
        const audio = new Audio(src);
        audio.preload = 'auto';
        cache[name] = audio;
    }

    function playSound(name) {
        if (!enabled) return;
        const orig = cache[name];
        if (!orig) return;
        const audio = orig.cloneNode();
        audio.volume = volume;
        audio.play().catch(() => {});
    }

    function playRandom(names) {
        if (!enabled) return;
        const name = names[Math.floor(Math.random() * names.length)];
        playSound(name);
    }

    load('deal', '/static/audio/deal.ogg');
    load('deal2', '/static/audio/deal2.ogg');
    load('play', '/static/audio/play.ogg');
    load('play2', '/static/audio/play2.ogg');
    load('pass', '/static/audio/pass.ogg');
    load('bid', '/static/audio/bid.ogg');
    load('bomb', '/static/audio/bomb.wav');
    load('explosion', '/static/audio/explosion.ogg');
    load('victory', '/static/audio/victory.ogg');
    load('landlord', '/static/audio/landlord.ogg');
    load('shuffle', '/static/audio/shuffle.ogg');

    return {
        deal()      { playRandom(['deal', 'deal2']); },
        play()      { playRandom(['play', 'play2']); },
        pass()      { playSound('pass'); },
        bid()       { playSound('bid'); },
        bomb()      { playSound('bomb'); setTimeout(() => playSound('explosion'), 200); },
        rocket()    { playSound('explosion'); setTimeout(() => playSound('bomb'), 150); },
        victory()   { playSound('victory'); },
        landlord()  { playSound('landlord'); },
        shuffle()   { playSound('shuffle'); },
        click()     { playSound('deal'); },

        setEnabled(val) { enabled = !!val; },
        setVolume(val)  { volume = Math.max(0, Math.min(1, val)); },
        isEnabled()     { return enabled; },
    };
})();
