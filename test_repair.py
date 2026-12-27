import copy
import json
import unittest
from repair import PATHS, ROUTE, repair

REQUEST = dict(max_duration_secs=900, tts={'voice':'coral'},
               privacy={'redaction':'full'}, welcome_message='New greeting')
BEFORE = dict(max_duration_secs=600, tts={'voice':'ash','speed':1},
              privacy={'redaction':'pci','recording':True}, welcome_message='Old greeting')
AFTER = dict(max_duration_secs=900, tts={'voice':'coral','speed':1},
             privacy={'redaction':'full','recording':True}, welcome_message='New greeting')


def content(value):
    return {'content': {'application/json': {'example': copy.deepcopy(value)}}}


def spec():
    patch = {'requestBody': content(REQUEST), 'responses': {'200': content(BEFORE)}}
    return {'openapi':'3.1.0', 'paths':{ROUTE:{'patch':patch, 'get':content(BEFORE)}}}


def postman():
    req = {'method':'PATCH', 'url':{'raw':'{{baseUrl}}/v1/agents/:agent_id'},
           'body':{'raw':json.dumps(REQUEST)}}
    saved = {'originalRequest':copy.deepcopy(req), 'code':200, 'body':json.dumps(BEFORE)}
    item = {'request':req, 'response':[saved, {'code':422,'body':'{}'}]}
    return {'item':[{'item':[item]}]}


class ExampleTests(unittest.TestCase):
    def test_openapi(self):
        source = spec()
        result, changes = repair(source)
        self.assertEqual(changes, list(PATHS))
        expected = spec()
        expected['paths'][ROUTE]['patch']['responses']['200'] = content(AFTER)
        self.assertEqual(result, expected)
        self.assertEqual(source, spec())

    def test_postman(self):
        fixed, changes = repair(postman())
        self.assertEqual(changes, list(PATHS))
        item = fixed['item'][0]['item'][0]
        self.assertEqual(json.loads(item['response'][0]['body']), AFTER)
        self.assertEqual(item['response'][1], {'code':422,'body':'{}'})

    def test_idempotent(self):
        for source in (spec(),postman()):
            fixed, _ = repair(source)
            self.assertEqual(repair(fixed), (fixed, []))

    def test_saved_request_wins(self):
        doc = postman()
        doc['item'][0]['item'][0]['request']['body']['raw'] = '{}'
        self.assertEqual(len(repair(doc)[1]), 4)

    def test_null_greeting(self):
        doc = spec()
        op = doc['paths'][ROUTE]['patch']
        op['requestBody']['content']['application/json']['example']['welcome_message'] = None
        fixed, _ = repair(doc)
        response = fixed['paths'][ROUTE]['patch']['responses']['200']
        self.assertIsNone(response['content']['application/json']['example']['welcome_message'])

    def test_ambiguous_target(self):
        doc = postman()
        doc['item'] *= 2
        with self.assertRaises(ValueError):
            repair(doc)

    def test_changed_schema(self):
        doc = spec()
        del doc['paths'][ROUTE]['patch']['requestBody']
        with self.assertRaises(KeyError):
            repair(doc)
