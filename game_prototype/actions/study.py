from .base import Action

class StudyAction(Action):
    """Action to spend Qi to draw a card."""

    def validate(self) -> bool:
        return self.player.qi >= 2 and len(self.game_state.deck) > 0

    def execute(self) -> "GameState":
        if not self.validate():
            # self.game_state.add_log("STUDY", self.player_id, {}, f"Player {self.player.name} tried to study, but could not.")
            return self.game_state

        self.player.qi -= 2
        new_card = self.game_state.deck.pop()
        self.player.hand.append(new_card)

        message = f"{self.player.name} studied and drew {new_card.name}."
        # self.game_state.add_log("STUDY", self.player_id, {"card_drawn": new_card.id}, message)

        return self.game_state
