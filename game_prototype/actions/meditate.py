from .base import Action

class MeditateAction(Action):
    """Action to gain Qi."""

    def validate(self) -> bool:
        # Meditate is always a valid action
        return True

    def execute(self) -> "GameState":
        self.player.qi += 3
        # self.game_state.add_log("MEDITATE", self.player_id, {"qi_gained": 3}, f"{self.player.name} meditated and gained 3 Qi.")
        return self.game_state
