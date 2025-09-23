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
            return self.state

        if self.state.action_points <= 0 and action_type != 'end_turn':
            return self.state

        action = action_class(self, player_id, action_data)

        if action.validate():
            # I need to re-assign self.state because the action returns a new state
            self.state = action.execute()
            if action_type != 'end_turn':
                self.state.action_points -= 1

        if self.state.action_points <= 0 or action_type == 'end_turn':
            self._end_turn(player_id)

        self._check_game_over()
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

    def _end_turn(self, player_id: str):
        player = self.state.players[player_id]
        player.temp_attack_bonus = 0
        player.defense = 0
        self._process_status_effects(player)

        pos = player.position
        log_message = f"{player.name} ends their turn."
        if pos == 1: player.qi += 2
        elif pos == 2: player.defense += 1
        elif pos == 3: player.temp_attack_bonus += 1
        elif pos == 6: player.yang += 1
        elif pos == 8: player.defense += 2
        elif pos == 9: player.dao += 1
        self._add_log("END_TURN", player_id, {}, log_message)

        player_ids = list(self.state.players.keys())
        current_index = player_ids.index(player_id)
        next_index = (current_index + 1) % len(player_ids)
        self.state.current_player_id = player_ids[next_index]
        self.state.action_points = 1

        if next_index == 0:
            self.state.turn += 1
            wuxing_cycle = ['木', '火', '土', '金', '水']
            current_wuxing_index = wuxing_cycle.index(self.state.wuxing)
            next_wuxing_index = (current_wuxing_index + 1) % len(wuxing_cycle)
            self.state.wuxing = wuxing_cycle[next_wuxing_index]
            self._add_log("WUXING_SHIFT", details={"new_wuxing": self.state.wuxing}, message=f"It is now the {self.state.wuxing} round.")

    def _process_status_effects(self, player: Player):
        new_status_effects = []
        for effect in player.status_effects:
            if effect.name == "defense_up":
                player.defense += effect.value
            effect.duration -= 1
            if effect.duration > 0:
                new_status_effects.append(effect)
        player.status_effects = new_status_effects

    def _check_game_over(self):
        if self.state.status == 'finished': return
        living_players = [p for p in self.state.players.values() if p.health > 0]
        if len(living_players) <= 1:
            self.state.status = 'finished'
            winner = living_players[0] if living_players else None
            if winner:
                self.state.winner = winner.id
                self._add_log("GAME_OVER", details={"winner": winner.id}, message=f"Game Over! The winner is {winner.name}!")
            else:
                self._add_log("GAME_OVER", details={}, message="Game Over! It's a draw.")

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
            self._add_log("WUXING_BONUS", player_id, {"element": card_element}, f"Heavenly Opportunity! The power of {card_element} is amplified.")
        for effect in card_effects:
            handler = self.EFFECT_HANDLERS.get(effect.get("type"))
            if handler:
                handler(player_id, effect, is_boosted)

    def _get_targets(self, source_player_id: str, target_type: str) -> list[Player]:
        targets = []
        source_player = self.state.players.get(source_player_id)
        if not source_player: return []
        if target_type == "self": targets.append(source_player)
        elif target_type == "opponent":
            opponents = [p for p_id, p in self.state.players.items() if p_id != source_player_id]
            if opponents: targets.append(opponents[0])
        elif target_type == "all_opponents":
            targets.extend([p for p_id, p in self.state.players.items() if p_id != source_player_id])
        elif target_type == "all_allies":
            targets.append(source_player)
        return targets

    def _effect_modify_attribute(self, player_id: str, effect: dict, is_boosted: bool):
        amount = effect.get("value", 0) + (1 if is_boosted else 0)
        attribute = effect.get("attribute")
        targets = self._get_targets(player_id, effect.get("target", "self"))
        for target_player in targets:
            if attribute and hasattr(target_player, attribute):
                setattr(target_player, attribute, getattr(target_player, attribute) + amount)

    def _effect_draw_cards(self, player_id: str, effect: dict, is_boosted: bool):
        amount = effect.get("amount", 0) + (1 if is_boosted else 0)
        player = self.state.players.get(player_id)
        if player and self.state.deck:
            for _ in range(amount):
                if self.state.deck: player.hand.append(self.state.deck.pop())

    def _effect_gain_action_point(self, player_id: str, effect: dict, is_boosted: bool):
        self.state.action_points += effect.get("amount", 0) + (1 if is_boosted else 0)

    def _effect_apply_status(self, player_id: str, effect: dict, is_boosted: bool):
        targets = self._get_targets(player_id, effect.get("target", "self"))
        for target_player in targets:
            target_player.status_effects.append(StatusEffect(
                name=effect.get("status"),
                duration=effect.get("duration", 0) + (1 if is_boosted else 0),
                value=effect.get("value", 0)
            ))

    def _effect_heal(self, player_id: str, effect: dict, is_boosted: bool):
        amount = effect.get("amount", 0) + (1 if is_boosted else 0)
        targets = self._get_targets(player_id, effect.get("target", "self"))
        for target_player in targets:
            target_player.health += amount
