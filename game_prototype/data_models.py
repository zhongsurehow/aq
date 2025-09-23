from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any

class CardEffect(BaseModel):
    type: str
    value: int
    target: str

class Card(BaseModel):
    id: str
    name: str
    type: str
    category: Optional[str] = None
    element: str
    cost: int
    power: Optional[int] = 0
    description: str
    effects: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    link: Optional[str] = None

class StatusEffect(BaseModel):
    name: str
    duration: int
    value: int

class Player(BaseModel):
    id: str
    name: str
    health: int = 20
    defense: int = 0
    temp_attack_bonus: int = 0
    qi: int = 100
    dao: int = 50
    sincerity: int = 50
    yin: int = 50
    yang: int = 50
    elements: Dict[str, int] = Field(default_factory=dict)
    hand: List[Card] = Field(default_factory=list)
    status_effects: List[StatusEffect] = Field(default_factory=list)
    is_bot: bool = False
    online: bool = True
    position: int = 5

class GameState(BaseModel):
    game_id: str
    players: Dict[str, Player] = Field(default_factory=dict)
    current_player_id: Optional[str] = None
    action_points: int = 1
    turn: int = 1
    phase: str = "setup"
    board: Dict[str, Optional[str]] = Field(default_factory=dict) # position -> card_id
    season: str = "春"
    wuxing: str = "木"
    ganzhi: str = "甲子"
    jieqi: str = "立春"
    deck: List[Card] = Field(default_factory=list)
    discard_pile: List[str] = Field(default_factory=list)
    logs: List[Dict[str, Any]] = Field(default_factory=list)
    status: str = "waiting_for_players"
    winner: Optional[str] = None

class LogEntry(BaseModel):
    turn: int
    player_id: Optional[str] = None
    action_type: str
    details: Dict[str, Any]
    message: str
