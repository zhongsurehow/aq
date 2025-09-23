import random
from data_models import GameState, Player, Card, StatusEffect, LogEntry

class Game:
    """
    Represents a single game session, encapsulating its state and logic.
    """
    def __init__(self, players: list[Player], all_cards: list[Card]):
        self.state = self._setup_game(players, all_cards)

    def _setup_game(self, players_data: list[Player], all_cards: list[Card]) -> GameState:
        """Initializes the game state."""
        game_id = f"game_{random.randint(1000, 9999)}"
        players = {p.id: p for p in players_data}

        # Deal cards
        deck = all_cards[:]
        random.shuffle(deck)
        for p in players.values():
            p.hand = [deck.pop() for _ in range(5) if deck]

        return GameState(
            game_id=game_id,
            players=players,
            deck=deck,
            current_player_id=players_data[0].id if players_data else None,
            status="active"
        )

    def apply_effects(self, player_id: str, card_effects: list[dict], card_element: str):
        """Applies a list of card effects to the game state using a data-driven approach."""
        is_boosted = (card_element == self.state.wuxing)
        if is_boosted:
            message = f"Heavenly Opportunity! The power of {card_element} is amplified."
            self._add_log("WUXING_BONUS", player_id, {"element": card_element}, message)

        for effect in card_effects:
            effect_type = effect.get("type")
            handler = EFFECT_HANDLERS.get(effect_type)
            if handler:
                handler(self.state, player_id, effect, is_boosted)

    def process_player_action(self, player_id: str, action_data: dict) -> GameState:
        """Processes a player's action and returns the updated game state."""
        action_type = action_data.get('action')

        if self.state.action_points <= 0 and action_type != 'end_turn':
            return self.state

        if action_type == 'play_card':
            self._play_card(player_id, action_data)
        elif action_type == 'meditate':
            self._meditate(player_id)
        elif action_type == 'study':
            self._study(player_id)
        elif action_type == 'move':
            self._move(player_id, action_data)

        if action_type != 'end_turn':
            self.state.action_points -= 1

        if self.state.action_points <= 0 or action_type == 'end_turn':
            self.end_turn(player_id)

        return self.state

    def _add_log(self, action_type: str, player_id: str = None, details: dict = None, message: str = ""):
        """Adds a structured log entry."""
        log = LogEntry(
            turn=self.state.turn,
            player_id=player_id,
            action_type=action_type,
            details=details or {},
            message=message
        )
        self.state.logs.append(log)

    def _play_card(self, player_id: str, data: dict):
        player = self.state.players[player_id]
        card_id = data.get('card_id')
        card_to_play = next((card for card in player.hand if card.id == card_id), None)
        if card_to_play:
            player.hand.remove(card_to_play)
            self.state.discard_pile.append(card_id)
            if card_to_play.effects:
                self.apply_effects(player.id, card_to_play.effects, card_to_play.element)
            message = f"{player.name} played {card_to_play.name}. {card_to_play.description}"
            self._add_log("PLAY_CARD", player_id, {"card_id": card_id, "card_name": card_to_play.name}, message)

    def _meditate(self, player_id: str):
        player = self.state.players[player_id]
        player.qi += 3
        message = f"{player.name} meditated and gained 3 Qi."
        self._add_log("MEDITATE", player_id, {"qi_gained": 3}, message)

    def _study(self, player_id: str):
        player = self.state.players[player_id]
        if player.qi >= 2:
            if self.state.deck:
                player.qi -= 2
                new_card = self.state.deck.pop()
                player.hand.append(new_card)
                message = f"{player.name} studied and drew {new_card.name}."
                self._add_log("STUDY", player_id, {"card_drawn": new_card.id}, message)
            else:
                self._add_log("STUDY", player_id, {}, f"Player {player.name} tried to study, but the deck is empty.")
        else:
            self._add_log("STUDY", player_id, {}, f"Player {player.name} does not have enough Qi to study.")

    def _move(self, player_id: str, data: dict):
        player = self.state.players[player_id]
        position = data.get('position')
        if player.qi >= 1:
            player.qi -= 1
            player.position = position
            message = f"{player.name} moved to palace {position}."
            self._add_log("MOVE", player_id, {"position": position}, message)
        else:
            self._add_log("MOVE", player_id, {}, f"Player {player.name} does not have enough Qi to move.")

    def end_turn(self, player_id: str):
        player = self.state.players[player_id]
        player.temp_attack_bonus = 0
        player.defense = 0
        self._process_status_effects(player)

        pos = player.position
        log_message = f"{player.name} ends their turn."
        if pos == 1: player.qi += 2
        elif pos == 2: player.defense += 1
        # ... (other palace effects)
        self._add_log("END_TURN", player_id, {}, log_message)

        player_ids = list(self.state.players.keys())
        current_index = player_ids.index(player_id)
        next_index = (current_index + 1) % len(player_ids)
        self.state.current_player_id = player_ids[next_index]
        self.state.action_points = 1

        if next_index == 0:
            self.state.turn += 1
            # ... (wuxing cycle)

    def _process_status_effects(self, player: Player):
        new_status_effects = []
        for effect in player.status_effects:
            if effect.name == "defense_up":
                player.defense += effect.value
            effect.duration -= 1
            if effect.duration > 0:
                new_status_effects.append(effect)
        player.status_effects = new_status_effects

# --- Effect Handlers ---

def _get_targets(game_state: GameState, source_player_id: str, target_type: str) -> list[Player]:
    """Helper function to get target players based on target_type."""
    targets = []
    source_player = game_state.players.get(source_player_id)
    if not source_player:
        return []

    if target_type == "self":
        targets.append(source_player)
    elif target_type == "opponent":
        opponents = [p for p_id, p in game_state.players.items() if p_id != source_player_id]
        if opponents:
            targets.append(opponents[0])
    elif target_type == "all_opponents":
        targets.extend([p for p_id, p in game_state.players.items() if p_id != source_player_id])
    elif target_type == "all_allies":
        targets.append(source_player)
    return targets

def _effect_modify_attribute(game_state: GameState, source_player_id: str, effect: dict, is_boosted: bool):
    amount = effect.get("value", 0) + (1 if is_boosted else 0)
    attribute = effect.get("attribute")
    targets = _get_targets(game_state, source_player_id, effect.get("target", "self"))
    for target_player in targets:
        if attribute and hasattr(target_player, attribute):
            current_val = getattr(target_player, attribute)
            setattr(target_player, attribute, current_val + amount)

def _effect_draw_cards(game_state: GameState, source_player_id: str, effect: dict, is_boosted: bool):
    amount = effect.get("amount", 0) + (1 if is_boosted else 0)
    player = game_state.players.get(source_player_id)
    if player and game_state.deck:
        for _ in range(amount):
            if game_state.deck:
                new_card = game_state.deck.pop()
                player.hand.append(new_card)

def _effect_gain_action_point(game_state: GameState, source_player_id: str, effect: dict, is_boosted: bool):
    amount = effect.get("amount", 0) + (1 if is_boosted else 0)
    game_state.action_points += amount

def _effect_apply_status(game_state: GameState, source_player_id: str, effect: dict, is_boosted: bool):
    targets = _get_targets(game_state, source_player_id, effect.get("target", "self"))
    for target_player in targets:
        status = StatusEffect(
            name=effect.get("status"),
            duration=effect.get("duration", 0) + (1 if is_boosted else 0),
            value=effect.get("value", 0)
        )
        target_player.status_effects.append(status)

def _effect_heal(game_state: GameState, source_player_id: str, effect: dict, is_boosted: bool):
    amount = effect.get("amount", 0) + (1 if is_boosted else 0)
    targets = _get_targets(game_state, source_player_id, effect.get("target", "self"))
    for target_player in targets:
        target_player.health += amount

EFFECT_HANDLERS = {
    "MODIFY_ATTRIBUTE": _effect_modify_attribute,
    "DRAW_CARDS": _effect_draw_cards,
    "GAIN_ACTION_POINT": _effect_gain_action_point,
    "APPLY_STATUS": _effect_apply_status,
    "HEAL": _effect_heal,
}
