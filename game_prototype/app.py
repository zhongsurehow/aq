import json
import random
import uuid
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room, leave_room

from data_models import Player, Card
from game_logic import Game

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app)

class GameManager:
    """Manages all active games and player sessions."""
    def __init__(self):
        self.games: dict[str, Game] = {}
        self.player_sessions: dict[str, tuple[str, str]] = {} # sid -> (game_id, player_id)
        self.all_cards: list[Card] = []
        self._load_game_data()

    def _load_game_data(self):
        """Loads card data from JSON file."""
        try:
            with open('data/cards.json', 'r', encoding='utf-8') as f:
                cards_data = json.load(f).get('cards', {})
                self.all_cards = [Card(**data) for data in cards_data.values()]
            print(f"Loaded {len(self.all_cards)} cards.")
        except Exception as e:
            print(f"Error loading card data: {e}")

    def create_game(self, num_players: int, player_names: list[str]) -> Game:
        """Creates a new game and adds it to the manager."""
        players = [Player(id=f"player_{uuid.uuid4().hex[:6]}", name=name) for name in player_names]
        game = Game(players, self.all_cards)
        self.games[game.state.game_id] = game
        print(f"New game created with ID: {game.state.game_id}")
        return game

    def join_game(self, sid: str, game_id: str) -> tuple[Game, str] | tuple[None, None]:
        """Assigns a session to a player slot in a game."""
        game = self.games.get(game_id)
        if not game:
            return None, None

        assigned_player_ids = {p_id for g_id, p_id in self.player_sessions.values() if g_id == game_id}
        unassigned_players = [p.id for p in game.state.players.values() if p.id not in assigned_player_ids]

        if not unassigned_players:
            return None, None

        player_id = unassigned_players[0]
        self.player_sessions[sid] = (game_id, player_id)
        return game, player_id

    def get_game_and_player_for_sid(self, sid: str) -> tuple[Game, str] | tuple[None, None]:
        """Gets the game and player ID for a given session ID."""
        session_data = self.player_sessions.get(sid)
        if not session_data:
            return None, None
        game_id, player_id = session_data
        return self.games.get(game_id), player_id

    def remove_session(self, sid: str):
        """Removes a player session."""
        if sid in self.player_sessions:
            del self.player_sessions[sid]

# --- Global Instance ---
game_manager = GameManager()
daily_hexagram: Card = None

def select_daily_hexagram():
    """Selects a random hexagram for the day."""
    global daily_hexagram
    if game_manager.all_cards:
        # For now, just pick a random card. Later, this could be based on the date.
        daily_hexagram = random.choice(game_manager.all_cards)
        print(f"Hexagram of the day: {daily_hexagram.name}")

# --- Socket.IO Event Handlers ---

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('connect')
def handle_connect():
    print(f"Client connected: {request.sid}")
    if daily_hexagram:
        emit('daily_hexagram', daily_hexagram.model_dump())

@socketio.on('disconnect')
def handle_disconnect():
    print(f"Client disconnected: {request.sid}")
    game_manager.remove_session(request.sid)

@socketio.on('start_game')
def handle_start_game(data):
    num_players = data.get('num_players', 2)
    player_names = [f"Player {i+1}" for i in range(num_players)]
    game = game_manager.create_game(num_players, player_names)
    if game:
        emit('game_created', {'game_id': game.state.game_id})

@socketio.on('join_game')
def handle_join_game(data):
    game_id = data.get('game_id')
    game, player_id = game_manager.join_game(request.sid, game_id)
    if game and player_id:
        join_room(game_id)
        print(f"Client {request.sid} joined game {game_id} as player {player_id}")
        emit('player_assignment', {'player_id': player_id})
        socketio.emit('game_state_update', game.state.model_dump(), to=game_id)
    elif not game:
        emit('error', {'message': 'Game not found.'})
    else:
        emit('error', {'message': 'Game is full.'})

@socketio.on('player_action')
def handle_player_action(data):
    game, player_id = game_manager.get_game_and_player_for_sid(request.sid)
    if not game:
        emit('error', {'message': 'You are not in a game.'})
        return

    if player_id != game.state.current_player_id:
        emit('error', {'message': 'Not your turn!'})
        return

    game.process_player_action(player_id, data)
    socketio.emit('game_state_update', game.state.model_dump(), to=game.state.game_id)

    if game.state.status == 'finished':
        socketio.emit('game_over', game.state.model_dump(), to=game.state.game_id)

if __name__ == '__main__':
    select_daily_hexagram()
    socketio.run(app, host='0.0.0.0', port=9000, debug=True, allow_unsafe_werkzeug=True)
