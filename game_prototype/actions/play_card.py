from .base import Action
from game_prototype.game_logic import apply_effects

class PlayCardAction(Action):
    """Action to play a card from a player's hand."""

    def validate(self) -> bool:
        card_id = self.action_data.get('card_id')
        if not card_id:
            return False
        card_to_play = next((card for card in self.player.hand if card.id == card_id), None)
        if not card_to_play:
            return False
        # Add cost validation in the future if needed
        return True

    def execute(self) -> "GameState":
        if not self.validate():
            return self.game_state

        card_id = self.action_data.get('card_id')
        card_to_play = next((card for card in self.player.hand if card.id == card_id), None)

        self.player.hand.remove(card_to_play)
        self.game_state.discard_pile.append(card_id)

        if card_to_play.effects:
            apply_effects(self.game_state, self.player_id, card_to_play.effects, card_to_play.element)

        message = f"{self.player.name} played {card_to_play.name}. {card_to_play.description}"
        # self.game_state.add_log("PLAY_CARD", self.player_id, {"card_id": card_id, "card_name": card_to_play.name}, message)

        return self.game_state
