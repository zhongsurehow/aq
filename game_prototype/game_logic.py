from data_models import GameState, Player, Card, StatusEffect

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

def apply_effects(game_state: GameState, player_id: str, card_effects: list[dict], card_element: str):
    """Applies a list of card effects to the game state using a data-driven approach."""
    is_boosted = (card_element == game_state.wuxing)
    for effect in card_effects:
        effect_type = effect.get("type")
        handler = EFFECT_HANDLERS.get(effect_type)
        if handler:
            handler(game_state, player_id, effect, is_boosted)

def _process_status_effects(game_state: GameState, player: Player):
    """Processes and ticks down status effects for a player."""
    new_status_effects = []
    for effect in player.status_effects:
        if effect.name == "defense_up":
            player.defense += effect.value

        effect.duration -= 1
        if effect.duration > 0:
            new_status_effects.append(effect)
    player.status_effects = new_status_effects

def process_player_action(game_state: GameState, player_id: str, action_data: dict, all_cards: list[Card]) -> GameState:
    """Processes a player's action and returns the updated game state."""
    action_type = action_data.get('action')
    player = game_state.players[player_id]

    if game_state.action_points <= 0 and action_type != 'end_turn':
        # This should not happen if the UI is correct, but as a safeguard
        return game_state

    if action_type == 'play_card':
        card_id = action_data.get('card_id')
        card_to_play = next((card for card in player.hand if card.id == card_id), None)
        if card_to_play:
            player.hand.remove(card_to_play)
            game_state.discard_pile.append(card_id)
            if card_to_play.effects:
                apply_effects(game_state, player.id, card_to_play.effects, card_to_play.element)
            game_state.logs.append(f"Player {player.name} played {card_to_play.name}.")
        else:
            # In a real app, you might raise an exception or return an error message
            pass

    elif action_type == 'meditate':
        player.qi += 3
        game_state.logs.append(f"Player {player.name} meditated and gained 3 Qi.")

    elif action_type == 'study':
        if player.qi >= 2:
            if game_state.deck:
                player.qi -= 2
                new_card = game_state.deck.pop()
                player.hand.append(new_card)
                game_state.logs.append(f"Player {player.name} studied and drew {new_card.name}.")
            else:
                game_state.logs.append(f"Player {player.name} tried to study, but the deck is empty.")
        else:
            game_state.logs.append(f"Player {player.name} does not have enough Qi to study.")

    elif action_type == 'move':
        position = action_data.get('position')
        if player.qi >= 1:
            player.qi -= 1
            player.position = position
            game_state.logs.append(f"Player {player.name} moved to palace {position}.")
        else:
            game_state.logs.append(f"Player {player.name} does not have enough Qi to move.")

    if action_type != 'end_turn':
        game_state.action_points -= 1

    if game_state.action_points > 0 and action_type != 'end_turn':
        return game_state # Player can take another action

    # End of turn logic
    # Reset temporary stats
    player.temp_attack_bonus = 0
    player.defense = 0

    # Process status effects at the end of the turn
    _process_status_effects(game_state, player)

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
    game_state.action_points = 1 # Reset action points for the new turn

    if next_index == 0:
        game_state.turn += 1
        wuxing_cycle = ['木', '火', '土', '金', '水']
        current_wuxing_index = wuxing_cycle.index(game_state.wuxing)
        next_wuxing_index = (current_wuxing_index + 1) % len(wuxing_cycle)
        game_state.wuxing = wuxing_cycle[next_wuxing_index]
        game_state.logs.append(f"It is now the {game_state.wuxing} round.")

    return game_state
