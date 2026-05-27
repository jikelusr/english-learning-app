import sqlite3
import json
from datetime import datetime
from models import Word, Scene, SceneSentence, DialogueNode, UserProgress
from typing import List, Optional


class Database:
    def __init__(self, db_path='instance/learning.db'):
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS words (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    word TEXT NOT NULL,
                    word_type TEXT CHECK(word_type IN ('word', 'phrase')),
                    level INTEGER DEFAULT 1,
                    meaning_cn TEXT,
                    example_en TEXT,
                    example_cn TEXT,
                    audio_url TEXT,
                    emoji TEXT
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS scenes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    icon TEXT,
                    description TEXT,
                    difficulty INTEGER DEFAULT 1
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS scene_sentences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scene_id INTEGER,
                    sentence_en TEXT,
                    sentence_cn TEXT,
                    blank_word TEXT,
                    sentence_order INTEGER,
                    FOREIGN KEY(scene_id) REFERENCES scenes(id)
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS dialogue_nodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scene_id INTEGER,
                    node_level INTEGER,
                    speaker TEXT,
                    text_en TEXT,
                    text_cn TEXT,
                    option_a_id INTEGER,
                    option_a_text TEXT,
                    option_b_id INTEGER,
                    option_b_text TEXT,
                    option_c_id INTEGER,
                    option_c_text TEXT,
                    is_end BOOLEAN DEFAULT 0,
                    FOREIGN KEY(scene_id) REFERENCES scenes(id)
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_progress (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scene_id INTEGER UNIQUE,
                    completed_sentences TEXT DEFAULT '[]',
                    score INTEGER DEFAULT 0,
                    last_played TIMESTAMP,
                    FOREIGN KEY(scene_id) REFERENCES scenes(id)
                )
            ''')

            conn.commit()

    def _row_to_word(self, row) -> Word:
        return Word(
            id=row['id'], word=row['word'], word_type=row['word_type'],
            level=row['level'], meaning_cn=row['meaning_cn'],
            example_en=row['example_en'], example_cn=row['example_cn'],
            audio_url=row['audio_url'] or '', emoji=row['emoji'] or ''
        )

    def _row_to_scene(self, row) -> Scene:
        return Scene(
            id=row['id'], name=row['name'], icon=row['icon'] or '',
            description=row['description'] or '', difficulty=row['difficulty']
        )

    def _row_to_sentence(self, row) -> SceneSentence:
        return SceneSentence(
            id=row['id'], scene_id=row['scene_id'],
            sentence_en=row['sentence_en'], sentence_cn=row['sentence_cn'],
            blank_word=row['blank_word'], sentence_order=row['sentence_order']
        )

    def _row_to_dialogue_node(self, row) -> DialogueNode:
        return DialogueNode(
            id=row['id'], scene_id=row['scene_id'], node_level=row['node_level'],
            speaker=row['speaker'], text_en=row['text_en'], text_cn=row['text_cn'],
            option_a_id=row['option_a_id'], option_a_text=row['option_a_text'],
            option_b_id=row['option_b_id'], option_b_text=row['option_b_text'],
            option_c_id=row['option_c_id'], option_c_text=row['option_c_text'],
            is_end=bool(row['is_end'])
        )

    # ========== Scene queries ==========

    def get_all_scenes(self) -> List[Scene]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM scenes ORDER BY difficulty, id')
            return [self._row_to_scene(row) for row in cursor.fetchall()]

    def get_scene(self, scene_id: int) -> Optional[Scene]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM scenes WHERE id = ?', (scene_id,))
            row = cursor.fetchone()
            return self._row_to_scene(row) if row else None

    def get_scene_sentences(self, scene_id: int) -> List[SceneSentence]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM scene_sentences WHERE scene_id = ? ORDER BY sentence_order',
                (scene_id,)
            )
            return [self._row_to_sentence(row) for row in cursor.fetchall()]

    def get_dialogue_node(self, node_id: int) -> Optional[DialogueNode]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM dialogue_nodes WHERE id = ?', (node_id,))
            row = cursor.fetchone()
            return self._row_to_dialogue_node(row) if row else None

    def get_first_dialogue_node(self, scene_id: int) -> Optional[DialogueNode]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM dialogue_nodes WHERE scene_id = ? ORDER BY node_level, id LIMIT 1',
                (scene_id,)
            )
            row = cursor.fetchone()
            return self._row_to_dialogue_node(row) if row else None

    # ========== Word queries ==========

    def get_words_by_level(self, level: int, limit: int = 50) -> List[Word]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM words WHERE level <= ? ORDER BY RANDOM() LIMIT ?',
                (level, limit)
            )
            return [self._row_to_word(row) for row in cursor.fetchall()]

    def get_random_word(self, exclude_id: int = None) -> Optional[Word]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if exclude_id:
                cursor.execute(
                    'SELECT * FROM words WHERE id != ? ORDER BY RANDOM() LIMIT 1',
                    (exclude_id,)
                )
            else:
                cursor.execute('SELECT * FROM words ORDER BY RANDOM() LIMIT 1')
            row = cursor.fetchone()
            return self._row_to_word(row) if row else None

    def get_random_words(self, exclude_id: int = None, limit: int = 3) -> List[Word]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if exclude_id:
                cursor.execute(
                    'SELECT * FROM words WHERE id != ? ORDER BY RANDOM() LIMIT ?',
                    (exclude_id, limit)
                )
            else:
                cursor.execute('SELECT * FROM words ORDER BY RANDOM() LIMIT ?', (limit,))
            return [self._row_to_word(row) for row in cursor.fetchall()]

    def get_core_words(self, max_level: int = 4) -> List[Word]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM words WHERE level <= ?', (max_level,))
            return [self._row_to_word(row) for row in cursor.fetchall()]

    def get_blank_answer(self, sentence_id: int) -> str:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT blank_word FROM scene_sentences WHERE id = ?', (sentence_id,))
            row = cursor.fetchone()
            return row['blank_word'] if row else ''

    # ========== Progress queries ==========

    def get_user_progress(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM user_progress')
            return [dict(row) for row in cursor.fetchall()]

    def get_scene_progress(self, scene_id: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM user_progress WHERE scene_id = ?', (scene_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def update_user_progress(self, scene_id: int, sentence_id: int = None, score: int = 0):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute(
                'SELECT * FROM user_progress WHERE scene_id = ?', (scene_id,)
            ).fetchone()

            if existing:
                completed = json.loads(existing['completed_sentences'] or '[]')
                if sentence_id and sentence_id not in completed:
                    completed.append(sentence_id)
                new_score = existing['score'] + score
                cursor.execute(
                    '''UPDATE user_progress
                       SET completed_sentences = ?, score = ?, last_played = ?
                       WHERE scene_id = ?''',
                    (json.dumps(completed), new_score, datetime.now(), scene_id)
                )
            else:
                completed = [sentence_id] if sentence_id else []
                cursor.execute(
                    '''INSERT INTO user_progress (scene_id, completed_sentences, score, last_played)
                       VALUES (?, ?, ?, ?)''',
                    (scene_id, json.dumps(completed), score, datetime.now())
                )
            conn.commit()

    def get_all_words(self) -> List[Word]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM words ORDER BY level, id')
            return [self._row_to_word(row) for row in cursor.fetchall()]
