import random
from data_models import GameState, Player, Card, StatusEffect, LogEntry
from .actions import ACTION_CLASSES

class Game:
    """
    Represents a single game session, encapsulating its state and logic.
    """
    def __init__(self, players: list[Player], all_cards: list[Card]):
        self.state = self._setup_game(players, all_cards)
        self._initialize_effect_handlers()

    def _setup_game(self, players_data: list[Player], all_cards: list[Card]) -> GameState:
        """Initializes the game state."""
        game_id = f"game_{random.randint(1000, 9999)}"
        players = {p.id: p for p in players_data}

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

    def process_player_action(self, player_id: str, action_data: dict) -> GameState:
        """Processes a player's action using the Command Pattern."""
        action_type = action_data.get('action')
        action_class = ACTION_CLASSES.get(action_type)

        if not action_class:
            return self.state # Or raise an error

        if self.state.action_points <= 0 and action_type != 'end_turn':
            return self.state

        action = action_class(self.state, player_id, action_data)

        if action.validate():
            self.state = action.execute()
            if action_type != 'end_turn':
                self.state.action_points -= 1

        if self.state.action_points <= 0 or action_type == 'end_turn':
            self._end_turn(player_id)

        return self.state

    def _end_turn(self, player_id: str):
        player = self.state.players[player_id]
        player.temp_attack_bonus = 0
        player.defense = 0
        self._process_status_effects(player)

        pos = player.position
        # ... palace effects

        player_ids = list(self.state.players.keys())
        current_index = player_ids.index(player_id)
        next_index = (current_index + 1) % len(player_ids)
        self.state.current_player_id = player_ids[next_index]
        self.state.action_points = 1

        if next_index == 0:
            self.state.turn += 1
            # ... wuxing cycle

    def _process_status_effects(self, player: Player):
        new_status_effects = []
        for effect in player.status_effects:
            if effect.name == "defense_up":
                player.defense += effect.value
            effect.duration -= 1
            if effect.duration > 0:
                new_status_effects.append(effect)
        player.status_effects = new_status_effects

    # --- Effect System ---
    def _initialize_effect_handlers(self):
        self.EFFECT_HANDLERS = {
            "MODIFY_ATTRIBUTE": self._effect_modify_attribute,
            "DRAW_CARDS": self._effect_draw_cards,
            "GAIN_ACTION_POINT": self._effect_gain_action_point,
            "APPLY_STATUS": self._effect_apply_status,
            "HEAL": self._effect_heal,
        }

    def apply_effects(self, player_id: str, card_effects: list[dict], card_element: str):
        is_boosted = (card_element == self.state.wuxing)
        if is_boosted:
            # self._add_log(...)
            pass
        for effect in card_effects:
            handler = self.EFFECT_HANDLERS.get(effect.get("type"))
            if handler:
                handler(player_id, effect, is_boosted)

    def _get_targets(self, source_player_id: str, target_type: str) -> list[Player]:
        targets = []
        source_player = self.state.players.get(source_player_id)
        if not source_player: return []
        if target_type == "self": targets.append(source_player)
        # ... other target logic
        return targets

    def _effect_modify_attribute(self, player_id: str, effect: dict, is_boosted: bool):
        amount = effect.get("value", 0) + (1 if is_boosted else 0)
        attribute = effect.get("attribute")
        targets = self._get_targets(player_id, effect.get("target", "self"))
        for target_player in targets:
            if attribute and hasattr(target_player, attribute):
                current_val = getattr(target_player, attribute)
                setattr(target_player, attribute, current_val + amount)

    def _effect_draw_cards(self, player_id: str, effect: dict, is_boosted: bool):
        amount = effect.get("amount", 0) + (1 if is_boosted else 0)
        player = self.state.players.get(player_id)
        if player and self.state.deck:
            for _ in range(amount):
                if self.state.deck:
                    player.hand.append(self.state.deck.pop())

    def _effect_gain_action_point(self, player_id: str, effect: dict, is_boosted: bool):
        self.state.action_points += effect.get("amount", 0) + (1 if is_boosted else 0)

    def _effect_apply_status(self, player_id: str, effect: dict, is_boosted: bool):
        targets = self._get_targets(player_id, effect.get("target", "self"))
        for target_player in targets:
            status = StatusEffect(
                name=effect.get("status"),
                duration=effect.get("duration", 0) + (1 if is_boosted else 0),
                value=effect.get("value", 0)
            )
            target_player.status_effects.append(status)

    def _effect_heal(self, player_id: str, effect: dict, is_boosted: bool):
        amount = effect.get("amount", 0) + (1 if is_boosted else 0)
        targets = self._get_targets(player_id, effect.get("target", "self"))
        for target_player in targets:
            target_player.health += amount
