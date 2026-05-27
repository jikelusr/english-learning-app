import json
import sqlite3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def import_seed_data():
    db_path = os.path.join(os.path.dirname(__file__), 'instance', 'learning.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    seed_path = os.path.join(os.path.dirname(__file__), 'data', 'seed_data.json')
    with open(seed_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    for scene in data.get('scenes', []):
        cursor.execute('''
            INSERT OR REPLACE INTO scenes (id, name, icon, description, difficulty)
            VALUES (?, ?, ?, ?, ?)
        ''', (scene['id'], scene['name'], scene['icon'],
              scene['description'], scene['difficulty']))

    for word in data.get('words', []):
        cursor.execute('''
            INSERT OR REPLACE INTO words (id, word, word_type, level, meaning_cn,
                                          example_en, example_cn, emoji)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (word.get('id'), word['word'], word['word_type'], word['level'],
              word['meaning_cn'], word.get('example_en', ''),
              word.get('example_cn', ''), word.get('emoji', '')))

    for sent in data.get('scene_sentences', []):
        cursor.execute('''
            INSERT OR REPLACE INTO scene_sentences
            (id, scene_id, sentence_en, sentence_cn, blank_word, sentence_order)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (sent.get('id'), sent['scene_id'], sent['sentence_en'],
              sent['sentence_cn'], sent.get('blank_word'), sent['sentence_order']))

    for node in data.get('dialogue_nodes', []):
        cursor.execute('''
            INSERT OR REPLACE INTO dialogue_nodes
            (id, scene_id, node_level, speaker, text_en, text_cn,
             option_a_id, option_a_text, option_b_id, option_b_text,
             option_c_id, option_c_text, is_end)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (node['id'], node['scene_id'], node['node_level'],
              node['speaker'], node['text_en'], node['text_cn'],
              node.get('option_a_id'), node.get('option_a_text'),
              node.get('option_b_id'), node.get('option_b_text'),
              node.get('option_c_id'), node.get('option_c_text'),
              node.get('is_end', False)))

    conn.commit()
    conn.close()
    print(f"Imported: {len(data.get('scenes', []))} scenes, "
          f"{len(data.get('words', []))} words, "
          f"{len(data.get('scene_sentences', []))} sentences, "
          f"{len(data.get('dialogue_nodes', []))} dialogue nodes.")


if __name__ == '__main__':
    import_seed_data()
