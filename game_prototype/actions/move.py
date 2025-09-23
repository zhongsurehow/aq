from .base import Action

class MoveAction(Action):
    """Action to move to a new palace."""

    def validate(self) -> bool:
        return self.player.qi >= 1

    def execute(self) -> "GameState":
        if not self.validate():
            # self.game_state.add_log("MOVE", self.player_id, {}, f"Player {self.player.name} does not have enough Qi to move.")
            return self.game_state

        position = self.action_data.get('position')
        self.player.qi -= 1
        self.player.position = position

        message = f"{self.player.name} moved to palace {position}."
        # self.game_state.add_log("MOVE", self.player_id, {"position": position}, message)

        return self.game_state
