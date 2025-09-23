document.addEventListener('DOMContentLoaded', () => {
    const socket = io();

    // --- DOM Elements ---
    const gameStatusEl = document.getElementById('game-status');
    const currentPlayerEl = document.getElementById('current-player');
    const playersListEl = document.getElementById('players-list');
    const playerHandEl = document.getElementById('player-hand');
    const gameLogEl = document.getElementById('game-log');

    const numPlayersInput = document.getElementById('num-players');
    const startGameBtn = document.getElementById('start-game-btn');

    const gameActionsEl = document.getElementById('game-actions');
    const lobbyControlsEl = document.getElementById('lobby-controls');
    const gameIdInput = document.getElementById('game-id-input');
    const joinGameBtn = document.getElementById('join-game-btn');

    // --- Game State ---
    let selected_card_id = null;
    let my_player_id = null;
    let is_moving = false;
    let current_game_id = null;

    // --- Socket Event Handlers ---
    socket.on('connect', () => {
        console.log('Connected to server!');
    });

    socket.on('daily_hexagram', (hexagram) => {
        const nameEl = document.getElementById('daily-hexagram-name');
        const descEl = document.getElementById('daily-hexagram-desc');
        if (nameEl && descEl) {
            nameEl.textContent = `今日之卦: ${hexagram.name}`;
            descEl.textContent = hexagram.description;
        }
    });

    socket.on('game_created', (data) => {
        current_game_id = data.game_id;
        addLog(`Game created with ID: ${current_game_id}. Joining game...`);
        socket.emit('join_game', { game_id: current_game_id });
    });

    socket.on('player_assignment', (data) => {
        my_player_id = data.player_id;
        console.log(`Assigned to player: ${my_player_id}`);
        addLog(`You have been assigned to player: ${my_player_id}`);
    });

    socket.on('game_state_update', (gameState) => {
        console.log('Received game state update:', gameState);
        lobbyControlsEl.style.display = 'none';
        gameActionsEl.style.display = 'block';
        document.getElementById('game-info').innerHTML = `
            <p><strong>Game ID:</strong> ${gameState.game_id}</p>
            <p><strong>Status:</strong> <span id="game-status">${gameState.status}</span></p>
            <p><strong>Current Player:</strong> <span id="current-player"></span></p>
            <p><strong>Deck:</strong> ${gameState.deck.length} cards</p>
        `;
        updateUI(gameState);
    });

    socket.on('error', (data) => {
        console.error('Server Error:', data.message);
        addLog(`Error: ${data.message}`);
    });

    socket.on('game_over', (gameState) => {
        const modal = document.getElementById('game-over-modal');
        const winnerEl = document.getElementById('winner-announcement');
        const winner = gameState.players[gameState.winner];
        winnerEl.textContent = `The winner is ${winner.name}!`;
        modal.style.display = 'flex';
    });

    // --- UI Update Functions ---
    function updateUI(gameState) {
        if (!gameState) {
            gameStatusEl.textContent = 'Game not started';
            return;
        }

        // Update game status
        gameStatusEl.textContent = gameState.status;
        const currentPlayer = gameState.players[gameState.current_player_id];
        currentPlayerEl.textContent = currentPlayer ? currentPlayer.name : 'N/A';

        // This logic is now handled by the game_state_update handler

        // Update players list
        playersListEl.innerHTML = '';
        for (const playerId in gameState.players) {
            const player = gameState.players[playerId];
            const playerDiv = document.createElement('div');
            playerDiv.className = 'player';
            if (playerId === gameState.current_player_id) {
                playerDiv.classList.add('active');
            }
            playerDiv.innerHTML = `
                <h4>${player.name} ${playerId === my_player_id ? '(You)' : ''}</h4>
                <p>Health: ${player.health}</p>
                <p>Qi: ${player.qi}</p>
                <p>Dao: ${player.dao}</p>
                <p>Hand: ${player.hand.length} cards</p>
            `;
            playersListEl.appendChild(playerDiv);
        }

        // Update Wuxing element display
        const wuxingEl = document.getElementById('wuxing-element');
        if (wuxingEl) {
            wuxingEl.textContent = gameState.wuxing;
        }

        // Update this client's player hand
        const me = gameState.players[my_player_id];
        playerHandEl.innerHTML = '';
        if (me) {
            me.hand.forEach(card => {
                const cardDiv = document.createElement('div');
                cardDiv.className = 'card';
                if (card.element === gameState.wuxing) {
                    cardDiv.classList.add('boosted');
                }
                cardDiv.dataset.cardId = card.id;
                cardDiv.innerHTML = `
                    <strong>${card.name}</strong>
                    <p>${card.description}</p>
                    <small>Cost: ${card.cost}</small>
                `;
                cardDiv.addEventListener('click', () => {
                    // Deselect previous card
                    const currentlySelected = document.querySelector('.card.selected');
                    if (currentlySelected) {
                        currentlySelected.classList.remove('selected');
                    }
                    // Select new card
                    cardDiv.classList.add('selected');
                    selected_card_id = card.id;
                });
                playerHandEl.appendChild(cardDiv);
            });
        }

        // Update logs
        gameLogEl.innerHTML = '';
        if (gameState.logs) {
            gameState.logs.forEach(log => addLog(log));
        }

        // Update board highlights
        document.querySelectorAll('.palace').forEach(p => p.classList.remove('player-here'));
        if (me && me.position) {
            const playerPalace = document.querySelector(`.palace[data-pos="${me.position}"]`);
            if (playerPalace) {
                playerPalace.classList.add('player-here');
            }
        }
    }

    function addLog(log) {
        const logEntry = document.createElement('div');
        logEntry.classList.add('log-entry', `log-action-${log.action_type.toLowerCase()}`);

        let html = `<span class="log-turn">T${log.turn}</span>`;
        if (log.player_id) {
            html += `<span class="log-player">P${log.player_id.slice(-2)}</span>`;
        }
        html += `<span class="log-message">${log.message}</span>`;

        logEntry.innerHTML = html;
        gameLogEl.appendChild(logEntry);
        gameLogEl.scrollTop = gameLogEl.scrollHeight; // Auto-scroll
    }

    // --- Event Listeners ---
    startGameBtn.addEventListener('click', () => {
        const numPlayers = parseInt(numPlayersInput.value, 10);
        if (numPlayers > 0 && numPlayers <= 4) {
            const playerNames = Array.from({ length: numPlayers }, (_, i) => `Player ${i + 1}`);
            addLog(`Creating game with ${numPlayers} players...`);
            socket.emit('start_game', { num_players: numPlayers, player_names: playerNames });
        } else {
            alert('Please enter a number of players between 1 and 4.');
        }
    });

    joinGameBtn.addEventListener('click', () => {
        const gameId = gameIdInput.value.trim();
        if (gameId) {
            addLog(`Joining game: ${gameId}`);
            socket.emit('join_game', { game_id: gameId });
        } else {
            alert('Please enter a Game ID.');
        }
    });

    document.getElementById('play-card-btn').addEventListener('click', () => {
        if (selected_card_id) {
            socket.emit('player_action', { action: 'play_card', card_id: selected_card_id });
            selected_card_id = null; // Deselect after playing
        } else {
            alert('Please select a card to play.');
        }
    });

    document.getElementById('meditate-btn').addEventListener('click', () => {
        socket.emit('player_action', { action: 'meditate' });
    });

    document.getElementById('move-btn').addEventListener('click', () => {
        is_moving = true;
        addLog('Select a palace to move to.');
        // Maybe add a visual indicator that we are in "move mode"
    });

    document.querySelectorAll('.palace').forEach(palace => {
        palace.addEventListener('click', () => {
            if (is_moving) {
                const position = parseInt(palace.dataset.pos, 10);
                socket.emit('player_action', { action: 'move', position: position });
                is_moving = false;
            }
        });
    });

    document.getElementById('study-btn').addEventListener('click', () => {
        socket.emit('player_action', { action: 'study' });
    });

    document.getElementById('end-turn-btn').addEventListener('click', () => {
        socket.emit('player_action', { action: 'end_turn' });
    });

    document.getElementById('close-modal-btn').addEventListener('click', () => {
        document.getElementById('game-over-modal').style.display = 'none';
        // Maybe reset the lobby UI here
        lobbyControlsEl.style.display = 'block';
    });
});
