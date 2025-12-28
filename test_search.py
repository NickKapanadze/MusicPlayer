import requests

try:
    response = requests.post('http://localhost:5000/search', json={'query': 'test song'}, timeout=30)
    print('Status:', response.status_code)
    data = response.json()
    print('Results count:', len(data.get('results', [])))
    if data.get('results'):
        first = data['results'][0]
        print('First result keys:', list(first.keys()))
        print('Title:', first.get('title'))
        print('ID:', first.get('id'))
        print('Thumbnail:', first.get('thumbnail'))
except Exception as e:
    print('Error:', e)