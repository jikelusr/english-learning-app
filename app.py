from flask import Flask, render_template, request, jsonify, session
from database import Database
from config import Config
import random
import re

app = Flask(__name__)
app.config.from_object(Config)
db = Database()


@app.route('/')
def index():
    scenes = db.get_all_scenes()
    progress_list = db.get_user_progress()
    progress_map = {p['scene_id']: p for p in progress_list}
    return render_template('index.html', scenes=scenes, progress=progress_map)


@app.route('/scene/<int:scene_id>')
def scene_learning(scene_id):
    scene = db.get_scene(scene_id)
    if not scene:
        return "Scene not found", 404
    sentences = db.get_scene_sentences(scene_id)
    progress = db.get_scene_progress(scene_id)
    completed_ids = []
    if progress:
        import json
        completed_ids = json.loads(progress.get('completed_sentences', '[]'))
    return render_template('scene.html', scene=scene, sentences=sentences,
                           completed_ids=completed_ids)


@app.route('/dialogue/<int:scene_id>')
def dialogue_tree(scene_id):
    scene = db.get_scene(scene_id)
    if not scene:
        return "Scene not found", 404
    first_node = db.get_first_dialogue_node(scene_id)
    if not first_node:
        return "No dialogue nodes found for this scene", 404
    return render_template('dialogue.html', scene=scene, start_node=first_node)


@app.route('/radio')
def radio():
    level = request.args.get('level', 3, type=int)
    words = db.get_words_by_level(level=level, limit=50)
    return render_template('radio.html', words=words, current_level=level)


@app.route('/reader')
def reader():
    return render_template('reader.html')


@app.route('/game')
def game():
    return render_template('game.html')


# ========== API ==========

@app.route('/api/check_answer', methods=['POST'])
def check_answer():
    data = request.json
    sentence_id = data.get('sentence_id')
    user_answer = data.get('answer', '').strip().lower()
    scene_id = data.get('scene_id', 1)

    correct_answer = db.get_blank_answer(sentence_id)
    is_correct = (user_answer == correct_answer.lower())

    if is_correct:
        db.update_user_progress(scene_id, sentence_id=sentence_id, score=10)

    return jsonify({
        'correct': is_correct,
        'correct_answer': correct_answer,
        'score_gained': 10 if is_correct else 0
    })


@app.route('/api/dialogue_choice', methods=['POST'])
def dialogue_choice():
    data = request.json
    current_node_id = data.get('node_id')
    choice = data.get('choice', '').upper()

    current_node = db.get_dialogue_node(current_node_id)
    if not current_node:
        return jsonify({'error': 'Node not found'}), 404

    node_map = {
        'A': (current_node.option_a_id, current_node.option_a_text),
        'B': (current_node.option_b_id, current_node.option_b_text),
        'C': (current_node.option_c_id, current_node.option_c_text),
    }

    next_node_id, _ = node_map.get(choice, (None, None))

    if next_node_id:
        next_node = db.get_dialogue_node(next_node_id)
        if not next_node:
            return jsonify({'is_end': True})

        has_options = not next_node.is_end and any([
            next_node.option_a_text, next_node.option_b_text, next_node.option_c_text
        ])

        return jsonify({
            'next_node': {
                'id': next_node.id,
                'speaker': next_node.speaker,
                'text_en': next_node.text_en,
                'text_cn': next_node.text_cn,
                'options': {
                    'A': next_node.option_a_text,
                    'B': next_node.option_b_text,
                    'C': next_node.option_c_text
                } if has_options else None,
                'is_end': next_node.is_end or not has_options
            }
        })
    else:
        return jsonify({'is_end': True})


@app.route('/api/get_game_question')
def get_game_question():
    game_type = request.args.get('type', 'image_match')

    if game_type == 'image_match':
        word = db.get_random_word()
        if not word:
            return jsonify({'error': 'No words in database'}), 404
        distractors = db.get_random_words(exclude_id=word.id, limit=3)
        options = [word.word] + [d.word for d in distractors]
        random.shuffle(options)

        return jsonify({
            'type': 'image_match',
            'question': f'Match the emoji: {word.emoji}',
            'emoji': word.emoji,
            'correct': word.word,
            'options': options,
            'meaning': word.meaning_cn
        })

    elif game_type == 'listen_match':
        word = db.get_random_word()
        if not word:
            return jsonify({'error': 'No words in database'}), 404
        all_emojis = [w.emoji for w in db.get_random_words(limit=4) if w.emoji]
        if word.emoji and word.emoji not in all_emojis:
            all_emojis.append(word.emoji)
        if len(all_emojis) < 3:
            all_emojis = ['😴', '😩', '☕', '⏰']
        random.shuffle(all_emojis)

        return jsonify({
            'type': 'listen_match',
            'audio_text': word.word,
            'options': all_emojis[:4],
            'correct_emoji': word.emoji,
            'meaning': word.meaning_cn
        })

    elif game_type == 'meaning_match':
        word = db.get_random_word()
        if not word:
            return jsonify({'error': 'No words in database'}), 404
        distractors = db.get_random_words(exclude_id=word.id, limit=2)
        options = [word.meaning_cn] + [d.meaning_cn for d in distractors]
        random.shuffle(options)

        return jsonify({
            'type': 'meaning_match',
            'question': word.word,
            'correct': word.meaning_cn,
            'options': options
        })

    return jsonify({'error': 'Invalid game type'}), 400


@app.route('/api/process_text', methods=['POST'])
def process_text():
    data = request.json
    user_text = data.get('text', '')

    if not user_text.strip():
        return jsonify({'highlighted': '', 'replacements': {}, 'core_word_count': 0})

    core_words = db.get_core_words(max_level=4)

    highlighted_text = user_text
    for word_info in core_words:
        w = word_info.word
        pattern = re.compile(r'\b' + re.escape(w) + r'\b', re.IGNORECASE)
        if pattern.search(highlighted_text):
            highlighted_text = pattern.sub(
                lambda m: f'<mark class="core-word">{m.group()}</mark>',
                highlighted_text
            )

    all_words_in_text = set(re.findall(r'\b[a-zA-Z]+\b', user_text.lower()))
    core_word_set = set(w.word.lower() for w in core_words)
    rare_words = [w for w in all_words_in_text if w not in core_word_set and len(w) > 5]

    simple_dict = {
        'purchase': 'buy', 'commence': 'start', 'utilize': 'use',
        'additional': 'extra', 'demonstrate': 'show', 'obtain': 'get',
        'require': 'need', 'attempt': 'try', 'sufficient': 'enough',
        'numerous': 'many', 'assistance': 'help', 'request': 'ask',
        'frequently': 'often', 'immediately': 'now', 'located': 'found',
    }
    replacements = {}
    for rare in rare_words:
        if rare in simple_dict:
            replacements[rare] = simple_dict[rare]

    return jsonify({
        'highlighted': highlighted_text,
        'replacements': replacements,
        'core_word_count': len(core_word_set)
    })


@app.route('/api/external/dictionary')
def external_dictionary():
    import requests
    word = request.args.get('word', '')

    if not word:
        return jsonify({'error': 'No word provided'}), 400

    try:
        url = f'https://api.dictionaryapi.dev/api/v2/entries/en/{word}'
        response = requests.get(url, timeout=5)

        if response.status_code == 200:
            data = response.json()
            phonetic = data[0].get('phonetic', '')
            definition = data[0]['meanings'][0]['definitions'][0]['definition']
            return jsonify({
                'word': word,
                'phonetic': phonetic,
                'definition': definition,
                'source': 'Free Dictionary API'
            })
        else:
            return jsonify({'error': 'Word not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/tts')
def tts():
    """Return word text for browser-based TTS"""
    word = request.args.get('word', '')
    return jsonify({'text': word})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
