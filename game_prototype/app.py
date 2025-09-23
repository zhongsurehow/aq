import json
import random
import uuid
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit

# Import from the renamed data_models.py file
from data_models import GameState, Player, Card

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app)

# Global game state
game_state: GameState = None
all_cards: list[Card] = []
# Map session IDs to player IDs
player_sessions: dict[str, str] = {}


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
        current_player_id=player_ids[0] if player_ids else None,
        status="active"
    )

    return new_game_state

@app.route('/')
def index():
    """Serve the main game page."""
    # The actual HTML file will be created in a later step
    return render_template('index.html')

@socketio.on('connect')
def handle_connect():
    """A new client has connected. Assign them to a player slot if available."""
    print(f"Client connected: {request.sid}")
    if game_state and game_state.status == "active":
        unassigned_players = [p_id for p_id in game_state.players if p_id not in player_sessions.values()]
        if unassigned_players:
            player_id = unassigned_players[0]
            player_sessions[request.sid] = player_id
            print(f"Client {request.sid} assigned to player {player_id}")
            # Send the current player their ID
            emit('player_assignment', {'player_id': player_id})

        # Send the game state to the newly connected client
        emit('game_state_update', game_state.model_dump())

@socketio.on('start_game')
def handle_start_game(data):
    """
    Starts a new game.
    Data should be {'num_players': 2, 'player_names': ['Player 1', 'AI']}
    """
    global game_state, player_sessions
    player_sessions = {} # Reset player sessions
    num_players = data.get('num_players', 2)
    player_names = data.get('player_names', [])

    print(f"Starting a new game with {num_players} players: {player_names}")
    game_state = setup_game(num_players, player_names)

    if game_state:
        # Broadcast the new game state to all clients
        socketio.emit('game_state_update', game_state.model_dump())
        print("New game state broadcasted.")
    else:
        emit('error', {'message': 'Failed to start game. Check server logs.'})

def _apply_effects(player_id: str, card_effects: list[dict], card_element: str):
    """Applies a list of card effects to the game state."""
    source_player = game_state.players.get(player_id)
    if not source_player:
        return

    for effect in card_effects:
        effect_type = effect.get("type")
        target_type = effect.get("target", "self")
        amount = effect.get("amount", 0)
        attribute = effect.get("attribute")

        # --- 天时 (Timing) Bonus ---
        if card_element == game_state.wuxing:
            amount += 1 # Boost effect amount by 1

        targets = []
        if target_type == "self":
            targets.append(source_player)
        elif target_type == "opponent":
            opponents = [p for p_id, p in game_state.players.items() if p_id != player_id]
            if opponents:
                targets.append(opponents[0]) # Simplified: picks the first opponent
        elif target_type == "all_opponents":
            targets.extend([p for p_id, p in game_state.players.items() if p_id != player_id])
        elif target_type == "all_allies":
            targets.append(source_player) # Simplified: no teams yet

        for target_player in targets:
            if effect_type == "MODIFY_ATTRIBUTE" and attribute and hasattr(target_player, attribute):
                current_val = getattr(target_player, attribute)
                setattr(target_player, attribute, current_val + amount)
            elif effect_type == "DAMAGE":
                damage_dealt = max(0, (amount + source_player.temp_attack_bonus) - target_player.defense)
                target_player.health -= damage_dealt
            elif effect_type == "HEAL":
                target_player.health += amount

@socketio.on('player_action')
def handle_player_action(data):
    """Handles actions sent by players."""
    if not game_state or game_state.status != 'active':
        return

    player_id = player_sessions.get(request.sid)
    if not player_id or player_id != game_state.current_player_id:
        emit('error', {'message': 'Not your turn!'})
        return

    action_type = data.get('action')
    player = game_state.players[player_id]

    if action_type == 'play_card':
        card_id = data.get('card_id')
        card_to_play = next((card for card in player.hand if card.id == card_id), None)
        if card_to_play:
            print(f"Player {player_id} plays card {card_id}")
            player.hand.remove(card_to_play)
            game_state.discard_pile.append(card_id)

            # Apply card effects
            if card_to_play.effects:
                _apply_effects(player.id, card_to_play.effects, card_to_play.element)

            game_state.logs.append(f"Player {player.name} played {card_to_play.name}.")
        else:
            emit('error', {'message': 'Card not in hand.'})
            return

    elif action_type == 'end_turn':
        # Logic from _process_end_turn_action
        player.temp_attack_bonus = 0
        player.defense = 0
        pos = player.position
        log_message = f"{player.name} ends their turn."

        if pos == 1: player.qi += 2
        elif pos == 2: player.defense += 1
        elif pos == 3: player.temp_attack_bonus += 1
        elif pos == 6: player.yang += 1
        elif pos == 8: player.defense += 2
        elif pos == 9: player.dao += 1

        game_state.logs.append(log_message)

        player_ids = list(game_state.players.keys())
        current_index = player_ids.index(player_id)
        next_index = (current_index + 1) % len(player_ids)
        game_state.current_player_id = player_ids[next_index]

        if next_index == 0:
            game_state.turn += 1
            wuxing_cycle = ['木', '火', '土', '金', '水']
            current_wuxing_index = wuxing_cycle.index(game_state.wuxing)
            next_wuxing_index = (current_wuxing_index + 1) % len(wuxing_cycle)
            game_state.wuxing = wuxing_cycle[next_wuxing_index]
            game_state.logs.append(f"It is now the {game_state.wuxing} round.")

    # Broadcast the updated game state to all clients
    socketio.emit('game_state_update', game_state.model_dump())


if __name__ == '__main__':
    load_game_data()
    socketio.run(app, host='0.0.0.0', port=9000, debug=True, allow_unsafe_werkzeug=True)
