import unittest
import requests
from tests import test_v18_runtime_http as http


class FailureTests(unittest.TestCase):
    setUp = http.LocalHttpTests.setUp
    translate = http.LocalHttpTests.translate

    def test_denial_outage_and_server_failure(self):
        source = {'a': 'Oak plank', 'b': 'House'}
        for fault, count in [(403, 1), (500, 4), ('offline', 4)]:
            with self.subTest(fault=fault):
                self.send.reset_mock()
                if fault == 'offline':
                    self.send.side_effect = requests.ConnectionError('synthetic-only')
                else:
                    self.send.return_value = http.response(status=fault)
                self.assertEqual(self.translate(source), source)
                self.assertEqual(self.send.call_count, count)
                self.assertNotIn('synthetic-only', str(self.log.call_args_list))

    def test_bad_reply_does_not_add_keys(self):
        for i, body in enumerate(['', '{', '{"k":"Дом","foreign":"Лишнее"}']):
            with self.subTest(body=body):
                self.send.reset_mock()
                self.send.side_effect = [http.response(body), http.response('{"k":"Дом"}')]
                self.assertEqual(self.translate({'k':'House'}, context=str(i)), {'k':'Дом'})
                self.assertIn(self.send.call_count, (1, 2))
