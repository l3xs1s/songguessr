
const state = {
    currentTrack: null,
    audio: document.getElementById('audioPlayer'),
    isPlaying: false,
    isRevealed: false,
    baseListenTime: 0.1,
    currentListenTime: 0.1,
    actualDuration: 0.1,
    difficulty: 'easy',
    timer: null,
    allTracks: [],
    theme: 'light',
    audioLoaded: false,
    animationId: null,
    bars: [],
    timeLevels: [0.1, 1, 3, 10, 15, 18],
    currentLevelIndex: 0,
    isWaitingForAnswer: false,
    isDragging: false,
    playedTrackIds: []
};


const dom = {
    playBtn: document.getElementById('playBtn'),
    answerInput: document.getElementById('answerInput'),
    suggestions: document.getElementById('suggestions'),
    progressSlider: document.getElementById('progressSlider'),
    progressFill: document.getElementById('progressFill'),
    currentTime: document.getElementById('currentTime'),
    totalTime: document.getElementById('totalTime'),
    volumeSlider: document.getElementById('volumeSlider'),
    themeToggle: document.getElementById('themeToggle'),
    modal: document.getElementById('modal'),
    modalTitle: document.getElementById('modalTitle'),
    modalArtist: document.getElementById('modalArtist'),
    modalStatus: document.getElementById('modalStatus'),
    modalNextBtn: document.getElementById('modalNextBtn'),
    difficultyBtns: document.querySelectorAll('.sidebar-btn[data-difficulty]'),
    timeBtns: document.querySelectorAll('.sidebar-btn[data-time]'),
    playerContainer: document.getElementById('playerContainer'),
    equalizerCanvas: document.getElementById('equalizerCanvas'),
    skipBtn: document.getElementById('skipBtn')
};

const ctx = dom.equalizerCanvas.getContext('2d');
const numBars = 36;
const barWidth = 6;
const spacing = 4;

function initEqualizer() {
    const size = dom.equalizerCanvas.parentElement.clientWidth || 500;
    dom.equalizerCanvas.width = size;
    dom.equalizerCanvas.height = size;
    state.bars = Array.from({length: numBars}, () => Math.random() * 0.5 + 0.1);
}

function drawEqualizer() {
    const canvas = dom.equalizerCanvas;
    const ctx = canvas.getContext('2d');
    const width = canvas.width;
    const height = canvas.height;
    const centerX = width / 2;
    const centerY = height / 2;
    const radius = width / 2 - 30;

    ctx.clearRect(0, 0, width, height);

    if (state.isPlaying) {
        state.bars = state.bars.map(b => {
            const target = Math.random() * 0.8 + 0.2;
            return b + (target - b) * 0.1;
        });
    } else {
        state.bars = state.bars.map(b => b * 0.95);
    }

    const angleStep = (Math.PI * 2) / numBars;
    const barMaxHeight = radius * 0.6;

    for (let i = 0; i < numBars; i++) {
        const angle = i * angleStep - Math.PI / 2;
        const barHeight = state.bars[i] * barMaxHeight;
        const x1 = centerX + Math.cos(angle) * (radius - barHeight);
        const y1 = centerY + Math.sin(angle) * (radius - barHeight);
        const x2 = centerX + Math.cos(angle) * radius;
        const y2 = centerY + Math.sin(angle) * radius;

        const gradient = ctx.createLinearGradient(x1, y1, x2, y2);
        gradient.addColorStop(0, 'rgba(201, 168, 76, 0.3)');
        gradient.addColorStop(1, '#c9a84c');

        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.strokeStyle = gradient;
        ctx.lineWidth = barWidth;
        ctx.lineCap = 'round';
        ctx.stroke();
    }

    state.animationId = requestAnimationFrame(drawEqualizer);
}

async function init() {
    initEqualizer();
    drawEqualizer();
    await loadAllTracks();

    dom.difficultyBtns.forEach(btn => {
        btn.classList.toggle('active', btn.dataset.difficulty === 'easy');
    });

    setActiveTimeBtn(state.baseListenTime);
    updateActualDuration();

    dom.playBtn.addEventListener('click', handlePlayClick);
    dom.playerContainer.addEventListener('click', (e) => {
        if (e.target === dom.playerContainer || e.target === dom.equalizerCanvas) {
            handlePlayClick();
        }
    });
    dom.answerInput.addEventListener('input', handleInput);
    dom.answerInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            const selected = document.querySelector('.suggestion-item.selected');
            if (selected) {
                selectSuggestion(selected);
            } else {
                checkAnswer();
            }
        }
    });
    dom.skipBtn.addEventListener('click', handleSkip);
    dom.themeToggle.addEventListener('click', toggleTheme);
    dom.modalNextBtn.addEventListener('click', closeModal);

    dom.progressSlider.addEventListener('input', handleProgressSlider);
    dom.progressSlider.addEventListener('mousedown', () => { state.isDragging = true; });
    dom.progressSlider.addEventListener('mouseup', () => { state.isDragging = false; });
    dom.progressSlider.addEventListener('touchstart', () => { state.isDragging = true; });
    dom.progressSlider.addEventListener('touchend', () => { state.isDragging = false; });

    dom.volumeSlider.addEventListener('input', () => {
        state.audio.volume = parseFloat(dom.volumeSlider.value);
    });
    state.audio.volume = 0.8;

    dom.difficultyBtns.forEach(btn => {
        btn.addEventListener('click', async () => {
            dom.difficultyBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            state.difficulty = btn.dataset.difficulty;
            await fetch('/api/reset_history', { method: 'POST' });
            resetGame();
            newTrack();
        });
    });

    dom.timeBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            if (state.isRevealed) return;
            if (state.currentTrack && (state.isPlaying || state.isWaitingForAnswer)) {
                return;
            }
            const time = parseFloat(btn.dataset.time);
            state.baseListenTime = time;
            state.currentListenTime = time;
            setActiveTimeBtn(time);
            updateActualDuration();
            dom.progressSlider.max = state.actualDuration;
            dom.progressSlider.value = 0;
            dom.progressFill.style.width = '0%';
            dom.currentTime.textContent = '0:00';
        });
    });

    state.audio.addEventListener('ended', handleAudioEnd);
    state.audio.addEventListener('timeupdate', updateProgress);
    state.audio.addEventListener('loadedmetadata', () => {
        dom.totalTime.textContent = formatTime(state.actualDuration);
        dom.progressSlider.max = state.actualDuration;
    });

    loadTheme();
    await newTrack();
}

function updateActualDuration() {
    if (Math.abs(state.currentListenTime - 0.1) < 0.001) {
        state.actualDuration = 0.2;
    } else {
        state.actualDuration = state.currentListenTime;
    }
}

function setActiveTimeBtn(time) {
    const strTime = String(time);
    dom.timeBtns.forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.time === strTime) {
            btn.classList.add('active');
        }
    });
}

async function loadAllTracks() {
    try {
        const resp = await fetch('/api/tracks?difficulty=all');
        const data = await resp.json();
        state.allTracks = data.tracks || [];
        console.log(`Loaded ${state.allTracks.length} tracks`);
    } catch (e) {
        console.error('Error loading tracks:', e);
        state.allTracks = [];
    }
}

async function newTrack() {
    resetPlayer();
    state.isRevealed = false;
    state.isWaitingForAnswer = false;
    state.audioLoaded = false;
    state.currentLevelIndex = 0;
    state.currentListenTime = state.baseListenTime;
    updateActualDuration();
    dom.answerInput.value = '';
    dom.suggestions.classList.remove('show');
    dom.answerInput.disabled = false;
    dom.skipBtn.disabled = false;
    dom.playBtn.disabled = false;
    dom.playBtn.style.opacity = '1';

    setActiveTimeBtn(state.currentListenTime);
    dom.progressSlider.max = state.actualDuration;
    dom.progressSlider.value = 0;
    dom.progressFill.style.width = '0%';
    dom.currentTime.textContent = '0:00';

    try {
        const resp = await fetch(`/api/random?difficulty=${state.difficulty}`);
        const track = await resp.json();

        if (track.error) {
            console.error(track.error);
            return;
        }

        state.currentTrack = track;
        state.audio.src = `/api/audio/${track.id}`;
        state.audio.load();

        state.audio.onloadedmetadata = () => {
            state.audioLoaded = true;
            dom.totalTime.textContent = formatTime(state.actualDuration);
            dom.progressSlider.max = state.actualDuration;
        };

        state.audio.onerror = () => {
            console.error('Audio load error');
        };

    } catch (error) {
        console.error(error);
    }
}

function handlePlayClick() {
    if (!state.currentTrack) {
        newTrack();
        return;
    }

    if (!state.audioLoaded) return;
    if (state.isRevealed) return;

    if (state.isPlaying) {
        pauseTrack();
    } else {
        playTrack();
    }
}

function playTrack() {
    if (!state.currentTrack || !state.audioLoaded || state.isRevealed) return;
    if (state.isPlaying) return;

    state.audio.currentTime = 0;
    state.audio.play();
    state.isPlaying = true;
    updatePlayButton();

    if (state.timer) clearTimeout(state.timer);

    let duration = state.actualDuration;
    state.timer = setTimeout(() => {
        if (state.isPlaying && !state.isRevealed) {
            pauseTrack();
            state.isWaitingForAnswer = true;
            dom.progressFill.style.width = '100%';
            dom.progressSlider.value = duration;
            dom.currentTime.textContent = formatTime(duration);
        }
    }, duration * 1000);
}

function pauseTrack() {
    state.audio.pause();
    state.isPlaying = false;
    updatePlayButton();

    if (state.timer) {
        clearTimeout(state.timer);
        state.timer = null;
    }
}

function updatePlayButton() {
    if (state.isPlaying) {
        dom.playBtn.innerHTML = `
            <svg width="60" height="60" viewBox="0 0 40 40">
                <rect x="12" y="10" width="6" height="20" fill="#c9a84c"/>
                <rect x="22" y="10" width="6" height="20" fill="#c9a84c"/>
            </svg>
        `;
    } else {
        dom.playBtn.innerHTML = `
            <svg width="60" height="60" viewBox="0 0 40 40">
                <polygon points="15,8 32,20 15,32" fill="#c9a84c"/>
            </svg>
        `;
    }
}

function resetPlayer() {
    pauseTrack();
    dom.progressFill.style.width = '0%';
    dom.currentTime.textContent = '0:00';
    dom.totalTime.textContent = '0:00';
    dom.suggestions.classList.remove('show');
    state.audioLoaded = false;
    state.isWaitingForAnswer = false;
    dom.answerInput.disabled = false;
    dom.skipBtn.disabled = false;
}

function resetGame() {
    resetPlayer();
    state.isRevealed = false;
    state.currentLevelIndex = 0;
    state.currentListenTime = state.baseListenTime;
    updateActualDuration();
    dom.answerInput.value = '';
    dom.suggestions.classList.remove('show');
    dom.answerInput.disabled = false;
    dom.skipBtn.disabled = false;
    setActiveTimeBtn(state.currentListenTime);
    dom.progressSlider.max = state.actualDuration;
    dom.progressSlider.value = 0;
    dom.progressFill.style.width = '0%';
    dom.currentTime.textContent = '0:00';
}

function handleSkip() {
    if (state.isRevealed) return;
    if (!state.currentTrack) return;

    if (state.isPlaying) {
        pauseTrack();
    }

    state.currentLevelIndex++;
    state.isWaitingForAnswer = false;

    if (state.currentLevelIndex >= state.timeLevels.length) {
        loseGame();
        return;
    }

    state.currentListenTime = state.timeLevels[state.currentLevelIndex];
    updateActualDuration();
    setActiveTimeBtn(state.currentListenTime);

    dom.answerInput.value = '';
    dom.suggestions.classList.remove('show');
    dom.progressSlider.max = state.actualDuration;
    dom.progressSlider.value = 0;
    dom.progressFill.style.width = '0%';
    dom.currentTime.textContent = '0:00';

    dom.answerInput.disabled = false;
    dom.skipBtn.disabled = false;

    setTimeout(() => {
        if (!state.isRevealed && state.audioLoaded) {
            playTrack();
        }
    }, 400);
}

function loseGame() {
    state.isRevealed = true;
    dom.answerInput.disabled = true;
    dom.skipBtn.disabled = true;
    dom.playBtn.disabled = true;
    dom.playBtn.style.opacity = '0.5';
    dom.suggestions.classList.remove('show');
    pauseTrack();

    showModal(state.currentTrack.title, state.currentTrack.artist, false);

    state.audio.currentTime = 0;
    state.audio.play();
    state.isPlaying = true;
    updatePlayButton();
}

function updateProgress() {
    if (state.isDragging) return;
    if (state.audio.duration) {
        let current = Math.min(state.audio.currentTime, state.actualDuration);
        if (current >= state.actualDuration - 0.01) {
            current = state.actualDuration;
            dom.progressFill.style.width = '100%';
            dom.progressSlider.value = current;
            dom.currentTime.textContent = formatTime(current);
            return;
        }
        const progress = (current / state.actualDuration) * 100;
        dom.progressFill.style.width = `${Math.min(progress, 100)}%`;
        dom.progressSlider.value = current;
        dom.currentTime.textContent = formatTime(current);
    }
}

function handleProgressSlider() {
    const val = parseFloat(dom.progressSlider.value);
    const max = parseFloat(dom.progressSlider.max);
    const progress = (val / max) * 100;
    dom.progressFill.style.width = `${Math.min(progress, 100)}%`;
    dom.currentTime.textContent = formatTime(val);

    if (state.audioLoaded && state.audio.duration) {
        state.audio.currentTime = val;
    }
}

function handleInput(e) {
    const query = e.target.value.toLowerCase().trim();
    const container = dom.suggestions;

    if (!query || !state.allTracks.length || state.isRevealed) {
        container.classList.remove('show');
        return;
    }

    const matches = state.allTracks
        .filter(t =>
            t.title.toLowerCase().includes(query) ||
            t.artist.toLowerCase().includes(query)
        )
        .slice(0, 30);

    if (!matches.length) {
        container.classList.remove('show');
        return;
    }

    container.innerHTML = matches.map(t => `
        <div class="suggestion-item" data-id="${t.id}">
            <span class="suggestion-title">${t.title}</span>
            <span class="suggestion-artist">${t.artist}</span>
        </div>
    `).join('');

    container.classList.add('show');

    container.querySelectorAll('.suggestion-item').forEach(item => {
        item.addEventListener('click', () => selectSuggestion(item));
        item.addEventListener('mouseenter', () => {
            container.querySelectorAll('.suggestion-item').forEach(i => i.classList.remove('selected'));
            item.classList.add('selected');
        });
    });
}

function selectSuggestion(item) {
    const title = item.querySelector('.suggestion-title').textContent;
    dom.answerInput.value = title;
    dom.suggestions.classList.remove('show');
    checkAnswer();
}

function checkAnswer() {
    if (!state.currentTrack || state.isRevealed) return;

    const userInput = dom.answerInput.value.trim().toLowerCase();
    if (!userInput) return;

    if (state.isPlaying) {
        pauseTrack();
    }

    const correctTitle = state.currentTrack.title.toLowerCase();
    const correctArtist = state.currentTrack.artist.toLowerCase();

    const isCorrect = userInput === correctTitle ||
                     userInput === correctArtist ||
                     correctTitle.includes(userInput) ||
                     correctArtist.includes(userInput) ||
                     userInput.includes(correctTitle) ||
                     userInput.includes(correctArtist);

    if (isCorrect) {
        state.isRevealed = true;
        state.isWaitingForAnswer = false;
        dom.answerInput.disabled = true;
        dom.skipBtn.disabled = true;
        dom.playBtn.disabled = true;
        dom.playBtn.style.opacity = '0.5';
        dom.suggestions.classList.remove('show');

        showModal(state.currentTrack.title, state.currentTrack.artist, true);

        state.audio.currentTime = 0;
        state.audio.play();
        state.isPlaying = true;
        updatePlayButton();
    } else {
        dom.answerInput.disabled = true;
        dom.skipBtn.disabled = true;
        dom.answerInput.placeholder = 'Неправильно! Переход к следующей попытке...';
        dom.answerInput.value = '';
        dom.suggestions.classList.remove('show');

        setTimeout(() => {
            if (!state.isRevealed) {
                dom.answerInput.disabled = false;
                dom.skipBtn.disabled = false;
                if (state.currentLevelIndex >= state.timeLevels.length - 1) {
                    loseGame();
                } else {
                    handleSkip();
                }
            }
        }, 1200);
    }
}

function showModal(title, artist, isWin) {
    dom.modalTitle.textContent = title;
    dom.modalArtist.textContent = artist;
    dom.modalStatus.textContent = isWin ? 'Правильно!' : 'Не угадал :(';
    dom.modalStatus.className = 'modal-status ' + (isWin ? 'win' : 'lose');
    dom.modal.classList.add('show');
}

function closeModal() {
    dom.modal.classList.remove('show');
    resetGame();
    fetch('/api/reset_history', { method: 'POST' });
    setTimeout(() => {
        newTrack();
    }, 300);
}

function toggleTheme() {
    const body = document.body;
    if (state.theme === 'light') {
        body.classList.remove('light');
        body.classList.add('dark');
        state.theme = 'dark';
        dom.themeToggle.textContent = '☀️';
        localStorage.setItem('theme', 'dark');
    } else {
        body.classList.remove('dark');
        body.classList.add('light');
        state.theme = 'light';
        dom.themeToggle.textContent = '🌙';
        localStorage.setItem('theme', 'light');
    }
}

function loadTheme() {
    const saved = localStorage.getItem('theme') || 'light';
    if (saved === 'dark') {
        document.body.classList.add('dark');
        document.body.classList.remove('light');
        state.theme = 'dark';
        dom.themeToggle.textContent = '☀️';
    } else {
        document.body.classList.add('light');
        document.body.classList.remove('dark');
        state.theme = 'light';
        dom.themeToggle.textContent = '🌙';
    }
}

function formatTime(seconds) {
    if (!seconds || isNaN(seconds)) return '0:00';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

function handleAudioEnd() {
    if (state.isRevealed) {
        state.isPlaying = false;
        updatePlayButton();
    }
}


init();

window.addEventListener('resize', () => {
    initEqualizer();
});
