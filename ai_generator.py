import json
import requests
from datetime import date, timedelta

MODEL = 'qwen2.5:1.5b'
URL = 'http://127.0.0.1:11434'
SCHEMA = {
    'type': 'object',
    'properties': {k: {'type': 'string'} for k in ('title', 'description', 'detail')},
    'required': ['title', 'description', 'detail']
}


def generate_plan(settings, previous=None):
    items = []
    total = int(settings['days'])
    exam = date.fromisoformat(settings['date'])
    hours = float(settings['hours'])
    previous = previous or []
    for i in range(total):
        day = exam - timedelta(days=total-i)
        stage = 'Learn and practise' if i < total * .6 else 'Revise and self-test'
        recent = [x['title'] for x in items[-5:]]
        prompt = f'''Create ONE daily study session for day {i+1} of {total}.
Subjects: {settings['name']}
Syllabus: {settings['syllabus']}
Focus: {stage}. Available time: {hours:g} hours including breaks.
Avoid recent titles: {recent}. Previous plan title: {previous[i] if i < len(previous) else ''}.
Return JSON with title (short topic), description (study and revision tasks), detail (one practice question).
All three values must be nonempty strings. Keep it concise.'''
        print(f'Generating day {i+1}/{total}...', flush=True)
        for attempt in range(3):
            try:
                response = requests.post(URL+'/api/generate', json={
                    'model': MODEL, 'prompt': prompt, 'stream': False,
                    'format': SCHEMA, 'options': {'temperature': 0.6, 'num_predict': 512}
                }, timeout=180)
                response.raise_for_status()
                data = json.loads(response.json()['response'])
                if not isinstance(data, dict) or not all(isinstance(data.get(k), str) and data[k].strip() for k in SCHEMA['required']):
                    raise ValueError('Missing AI fields')
                items.append({'title': f'Day {i+1}: '+data['title'].strip(),
                              'description': data['description'].strip(), 'detail': data['detail'].strip(),
                              'time': f'{hours:g} hours including breaks', 'date': day.isoformat()})
                print(f'Day {i+1} generated!', flush=True)
                break
            except (ValueError, KeyError, TypeError, requests.RequestException) as error:
                print(f'Attempt {attempt+1} failed: {error}', flush=True)
                if attempt == 2:
                    raise RuntimeError(f'AI generation failed on day {i+1}. Check Ollama and retry.') from error
    return items


if __name__ == '__main__':
    result = generate_plan({'name': 'Python', 'syllabus': 'Loops and functions', 'date': (date.today()+timedelta(days=7)).isoformat(), 'hours': 2, 'days': 7})
    print('AI connected successfully!')
    print(json.dumps(result, indent=4))
