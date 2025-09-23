import random
from data_models import GameState, Player, Card, StatusEffect, LogEntry

def apply_effects(game_state: GameState, player_id: str, card_effects: list[dict], card_element: str):
    # This is a simplified version for now.
    # A full implementation would use a dictionary of handlers.
    pass

def process_player_action(game_state: GameState, player_id: str, action_data: dict, all_cards: list[Card]) -> GameState:
    """Processes a player's action and returns the updated game state."""
    action_type = action_data.get('action')
    player = game_state.players[player_id]

    if game_state.action_points <= 0 and action_type != 'end_turn':
        return game_state

    if action_type == 'play_card':
        card_id = action_data.get('card_id')
        card_to_play = next((card for card in player.hand if card.id == card_id), None)
        if card_to_play:
            player.hand.remove(card_to_play)
            game_state.discard_pile.append(card_id)
            if card_to_play.effects:
                apply_effects(game_state, player.id, card_to_play.effects, card_to_play.element)
            # Add log entry

    elif action_type == 'meditate':
        player.qi += 3
        # Add log entry

    elif action_type == 'study':
        if player.qi >= 2 and game_state.deck:
            player.qi -= 2
            player.hand.append(game_state.deck.pop())
            # Add log entry

    elif action_type == 'move':
        position = action_data.get('position')
        if player.qi >= 1:
            player.qi -= 1
            player.position = position
            # Add log entry

    if action_type != 'end_turn':
        game_state.action_points -= 1

    if game_state.action_points <= 0 or action_type == 'end_turn':
        # End of turn logic
        player_ids = list(game_state.players.keys())
        current_index = player_ids.index(player_id)
        next_index = (current_index + 1) % len(player_ids)
        game_state.current_player_id = player_ids[next_index]
        game_state.action_points = 1

    return game_state
