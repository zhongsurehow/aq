import json
import random
import uuid
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room, leave_room

from data_models import GameState, Player, Card
from game_logic import process_player_action

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app)

# In-memory storage
games: dict[str, GameState] = {}
player_sessions: dict[str, tuple[str, str]] = {} # sid -> (game_id, player_id)
all_cards: list[Card] = []
daily_hexagram: Card = None

def load_game_data():
    global all_cards
    try:
        with open('data/cards.json', 'r', encoding='utf-8') as f:
            cards_data = json.load(f).get('cards', {})
            all_cards = [Card(**data) for data in cards_data.values()]
        print(f"Loaded {len(all_cards)} cards.")
    except Exception as e:
        print(f"Error loading card data: {e}")

def setup_game(num_players: int, player_names: list[str]) -> GameState:
    game_id = f"game_{uuid.uuid4().hex[:8]}"
    players = {f"player_{uuid.uuid4().hex[:6]}": Player(id=f"player_{uuid.uuid4().hex[:6]}", name=name) for name in player_names}
    player_ids = list(players.keys())

    deck = all_cards[:]
    random.shuffle(deck)
    for p in players.values():
        p.hand = [deck.pop() for _ in range(5) if deck]

    return GameState(
        game_id=game_id,
        players=players,
        deck=deck,
        current_player_id=player_ids[0] if player_ids else None,
        status="active"
    )

def select_daily_hexagram():
    global daily_hexagram
    if all_cards:
        daily_hexagram = random.choice(all_cards)
        print(f"Hexagram of the day: {daily_hexagram.name}")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/codex')
def codex():
    return render_template('codex.html', all_cards=all_cards)

@socketio.on('connect')
def handle_connect():
    if daily_hexagram:
        emit('daily_hexagram', daily_hexagram.model_dump())

@socketio.on('start_game')
def handle_start_game(data):
    num_players = data.get('num_players', 2)
    player_names = [f"Player {i+1}" for i in range(num_players)]
    game_state = setup_game(num_players, player_names)
    if game_state:
        games[game_state.game_id] = game_state
        emit('game_created', {'game_id': game_state.game_id})

@socketio.on('join_game')
def handle_join_game(data):
    game_id = data.get('game_id')
    game_state = games.get(game_id)
    if not game_state:
        emit('error', {'message': 'Game not found.'})
        return

    assigned_player_ids = {p_id for g_id, p_id in player_sessions.values() if g_id == game_id}
    unassigned_players = [p_id for p_id in game_state.players if p_id not in assigned_player_ids]

    if not unassigned_players:
        emit('error', {'message': 'Game is full.'})
        return

    player_id = unassigned_players[0]
    player_sessions[request.sid] = (game_id, player_id)
    join_room(game_id)
    emit('player_assignment', {'player_id': player_id})
    socketio.emit('game_state_update', game_state.model_dump(), to=game_id)

@socketio.on('player_action')
def handle_player_action(data):
    session_data = player_sessions.get(request.sid)
    if not session_data: return
    game_id, player_id = session_data
    game_state = games.get(game_id)

    if not game_state or game_state.status != 'active' or player_id != game_state.current_player_id:
        return

    updated_game_state = process_player_action(game_state, player_id, data, all_cards)
    games[game_id] = updated_game_state

    socketio.emit('game_state_update', updated_game_state.model_dump(), to=game_id)
    if updated_game_state.status == 'finished':
        socketio.emit('game_over', updated_game_state.model_dump(), to=game_id)

if __name__ == '__main__':
    load_game_data()
    select_daily_hexagram()
    # The app should be run with a production-ready server like Gunicorn,
    # so we don't need the debug flags here.
    socketio.run(app, host='0.0.0.0', port=9000)
