"""Offline check and repair of the NexaVoxa agent update example."""
import argparse
import copy
import json
from pathlib import Path

ROUTE = '/v1/agents/{agent_id}'
PATHS = ('max_duration_secs', 'tts.voice', 'privacy.redaction', 'welcome_message')


def read(obj, path):
    for part in path.split('.'):
        obj = obj[part]
    return obj


def repair(document):
    doc = copy.deepcopy(document)
    if 'openapi' in doc:
        operation = doc['paths'][ROUTE]['patch']
        request = operation['requestBody']['content']['application/json']['example']
        response = operation['responses']['200']['content']['application/json']['example']
        saved = None
    else:
        candidates = []
        for group in doc['item']:
            for item in group.get('item', []):
                req = item['request']
                if (req['method'] == 'PATCH' and
                        req['url']['raw'] == '{{baseUrl}}/v1/agents/:agent_id'):
                    candidates.extend(r for r in item['response'] if r['code'] == 200)
        if len(candidates) != 1:
            raise ValueError('Expected exactly one saved agent PATCH success response')
        saved = candidates[0]
        request = json.loads(saved['originalRequest']['body']['raw'])
        response = json.loads(saved['body'])

    changed = []
    for path in PATHS:
        value = read(request, path)
        if read(response, path) != value:
            parent, _, key = path.rpartition('.')
            target = read(response, parent) if parent else response
            target[key] = value
            changed.append(path)
    if saved is not None and changed:
        saved['body'] = json.dumps(response, indent=2, ensure_ascii=False)
    return doc, changed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path, help='Write a new file only')
    args = parser.parse_args()
    original = json.loads(args.input.read_text(encoding='utf-8'))
    result, changes = repair(original)
    print(f'{len(changes)} mismatches', *changes)
    if args.output:
        with args.output.open('x', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
            f.write('\n')
    elif changes:
        raise SystemExit(1)
