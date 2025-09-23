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
    const startControlsEl = document.getElementById('start-controls');

    // --- Game State ---
    let selected_card_id = null;
    let my_player_id = null;

    // --- Socket Event Handlers ---
    socket.on('connect', () => {
        console.log('Connected to server!');
    });

    socket.on('player_assignment', (data) => {
        my_player_id = data.player_id;
        console.log(`Assigned to player: ${my_player_id}`);
    });

    socket.on('game_state_update', (gameState) => {
        console.log('Received game state update:', gameState);
        updateUI(gameState);
    });

    socket.on('error', (data) => {
        console.error('Server Error:', data.message);
        addLog(`Error: ${data.message}`);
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

        // Show/hide controls
        if (gameState.status === 'active') {
            startControlsEl.style.display = 'none';
            gameActionsEl.style.display = 'block';
        } else {
            startControlsEl.style.display = 'block';
            gameActionsEl.style.display = 'none';
        }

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

        // Update this client's player hand
        const me = gameState.players[my_player_id];
        playerHandEl.innerHTML = '';
        if (me) {
            me.hand.forEach(card => {
                const cardDiv = document.createElement('div');
                cardDiv.className = 'card';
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
    }

    function addLog(message) {
        const logEntry = document.createElement('p');
        logEntry.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
        gameLogEl.appendChild(logEntry);
        gameLogEl.scrollTop = gameLogEl.scrollHeight; // Auto-scroll
    }

    // --- Event Listeners ---
    startGameBtn.addEventListener('click', () => {
        const numPlayers = parseInt(numPlayersInput.value, 10);
        if (numPlayers > 0 && numPlayers <= 4) {
            const playerNames = Array.from({ length: numPlayers }, (_, i) => `Player ${i + 1}`);
            addLog(`Starting game with ${numPlayers} players...`);
            socket.emit('start_game', { num_players: numPlayers, player_names: playerNames });
        } else {
            alert('Please enter a number of players between 1 and 4.');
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

    document.getElementById('end-turn-btn').addEventListener('click', () => {
        socket.emit('player_action', { action: 'end_turn' });
    });

});
