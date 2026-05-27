from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Word:
    id: int
    word: str
    word_type: str
    level: int
    meaning_cn: str
    example_en: str
    example_cn: str
    audio_url: str
    emoji: str


@dataclass
class Scene:
    id: int
    name: str
    icon: str
    description: str
    difficulty: int


@dataclass
class SceneSentence:
    id: int
    scene_id: int
    sentence_en: str
    sentence_cn: str
    blank_word: Optional[str]
    sentence_order: int


@dataclass
class DialogueNode:
    id: int
    scene_id: int
    node_level: int
    speaker: str
    text_en: str
    text_cn: str
    option_a_id: Optional[int]
    option_a_text: Optional[str]
    option_b_id: Optional[int]
    option_b_text: Optional[str]
    option_c_id: Optional[int]
    option_c_text: Optional[str]
    is_end: bool


@dataclass
class UserProgress:
    id: int
    scene_id: int
    completed_sentences: str
    score: int
    last_played: datetime
