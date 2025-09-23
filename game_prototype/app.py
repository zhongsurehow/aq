import json
import random
import uuid
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit

# Import from the renamed data_models.py file
from data_models import GameState, Player, Card
from game_logic import process_player_action

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app)

# In-memory storage for game states and player sessions
games: dict[str, GameState] = {}
player_sessions: dict[str, tuple[str, str]] = {} # sid -> (game_id, player_id)
all_cards: list[Card] = []


def load_game_data():
    """Loads all game data from JSON files."""
    global all_cards
    try:
        with open('data/cards.json', 'r', encoding='utf-8') as f:
            cards_data = json.load(f)
            # The actual card definitions are under the "cards" key.
            # The Card model expects a list of dictionaries, not a dictionary of dictionaries.
            raw_card_list = list(cards_data.get('cards', {}).values())
            all_cards = [Card(**card_data) for card_data in raw_card_list]
        print(f"Loaded {len(all_cards)} cards.")
    except FileNotFoundError:
        print("Error: data/cards.json not found.")
    except json.JSONDecodeError:
        print("Error: Could not decode data/cards.json.")
    except Exception as e:
        print(f"An error occurred while loading card data: {e}")


def setup_game(num_players: int, player_names: list[str]) -> GameState:
    """
    Sets up a new game state, creates players, and deals cards.
    """
    if not all_cards:
        print("Cannot setup game, no cards loaded.")
        return None

    game_id = f"game_{uuid.uuid4().hex[:8]}"
    players = {}
    player_ids = []

    for i in range(num_players):
        player_id = f"player_{uuid.uuid4().hex[:6]}"
        player_ids.append(player_id)
        player_name = player_names[i] if i < len(player_names) and player_names[i] else f"Player {i+1}"

        # Create a new player
        new_player = Player(id=player_id, name=player_name)

        # Deal 5 cards to the player
        random.shuffle(all_cards)
        new_player.hand = all_cards[:5]

        players[player_id] = new_player

    # Create the game state
    new_game_state = GameState(
        game_id=game_id,
        players=players,
        deck=all_cards,
        current_player_id=player_ids[0] if player_ids else None,
        status="active"
    )
    random.shuffle(new_game_state.deck)

    return new_game_state

@app.route('/')
def index():
    """Serve the main game page."""
    # The actual HTML file will be created in a later step
    return render_template('index.html')

from flask_socketio import join_room, leave_room

@socketio.on('connect')
def handle_connect():
    """A new client has connected."""
    print(f"Client connected: {request.sid}")

@socketio.on('disconnect')
def handle_disconnect():
    """A client has disconnected."""
    print(f"Client disconnected: {request.sid}")
    # Remove player from session tracking
    if request.sid in player_sessions:
        del player_sessions[request.sid]

@socketio.on('start_game')
def handle_start_game(data):
    """Starts a new game and returns the game_id."""
    num_players = data.get('num_players', 2)
    player_names = data.get('player_names', [])

    game_state = setup_game(num_players, player_names)
    if game_state:
        game_id = game_state.game_id
        games[game_id] = game_state
        print(f"New game created with ID: {game_id}")
        emit('game_created', {'game_id': game_id})
    else:
        emit('error', {'message': 'Failed to start game.'})

@socketio.on('join_game')
def handle_join_game(data):
    """Assigns a player to a game and a player slot."""
    game_id = data.get('game_id')
    game_state = games.get(game_id)

    if not game_state:
        emit('error', {'message': 'Game not found.'})
        return

    # Find an unassigned player slot
    assigned_player_ids = {p_id for g_id, p_id in player_sessions.values()}
    unassigned_players = [p_id for p_id in game_state.players if p_id not in assigned_player_ids]

    if not unassigned_players:
        emit('error', {'message': 'Game is full.'})
        return

    player_id = unassigned_players[0]
    player_sessions[request.sid] = (game_id, player_id)
    join_room(game_id)

    print(f"Client {request.sid} joined game {game_id} as player {player_id}")

    # Notify the client of their assignment and send the initial game state
    emit('player_assignment', {'player_id': player_id})
    socketio.emit('game_state_update', game_state.model_dump(), to=game_id)


@socketio.on('player_action')
def handle_player_action(data):
    """Handles actions sent by players by delegating to the game logic module."""
    session_data = player_sessions.get(request.sid)
    if not session_data:
        emit('error', {'message': 'You are not in a game.'})
        return

    game_id, player_id = session_data
    game_state = games.get(game_id)

    if not game_state or game_state.status != 'active':
        return

    if player_id != game_state.current_player_id:
        emit('error', {'message': 'Not your turn!'})
        return

    # Delegate action processing to the game logic module
    games[game_id] = process_player_action(game_state, player_id, data, all_cards)

    # Broadcast the updated game state to the room
    socketio.emit('game_state_update', games[game_id].model_dump(), to=game_id)


if __name__ == '__main__':
    load_game_data()
    socketio.run(app, host='0.0.0.0', port=9000, debug=True, allow_unsafe_werkzeug=True)
