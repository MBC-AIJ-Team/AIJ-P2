"""Offline checks for the public code subset with standalone fictional inputs."""

import json
from pathlib import Path
import unittest

from factcheck_v1 import RULES, publication_gate
from factcheck_v1.language_checks import flags
from factcheck_v1.numeric_checks import ratio, rounding
from factcheck_v1.schemas import digest
from rag_assistant_v1.answer_numbers import supports_numbers


class PublicCoreTests(unittest.TestCase):
    def test_registry_and_draft_schema(self):
        self.assertEqual(set(RULES), {f'FC{i:02d}' for i in range(1, 31)})
        path = Path(__file__).resolve().parents[1]/'article_generator_v1/article_draft_schema.json'
        schema = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(schema['properties']['status']['enum'], ['pending_review', 'hold'])

    def test_rounding_and_ratio(self):
        self.assertEqual(rounding('1.3', '1.25', 1).status, 'pass')
        self.assertEqual(ratio('25', 1, 4).status, 'pass')
        self.assertEqual(ratio('99', 1, 4).status, 'error')
        self.assertEqual(ratio('0', 0, 0).status, 'hold')

    def test_quantity_and_language_cues(self):
        self.assertTrue(supports_numbers('There are three items.', 'There are 3 items.'))
        self.assertTrue(supports_numbers('모형 3개를 기록했다.', '모형 세 개를 기록했다.'))
        self.assertFalse(supports_numbers('There are four items.', 'There are 3 items.'))
        self.assertIn('absolute', flags('Always keep the example fictional.'))

    def test_missing_review_blocks_publication(self):
        class FictionalStore:
            def evidence(self, reference):
                return reference == 'EVD-900001'

        wording = 'The test tray contains two tiles.'
        article = {'article_id': 'example', 'version_id': 'example-v1', 'language': 'en',
                   'status': 'pending_review', 'hold_reasons': [],
                   'blocks': [{'block_id': 'body', 'section': 'body', 'text': wording, 'claims': [
                       {'claim_id': 'claim', 'text': wording, 'kind': 'fact', 'status': 'pending_review',
                        'evidence_ids': ['EVD-900001']}]}],
                   'checks': {'claim': dict.fromkeys(RULES, 'pass')}}
        article['snapshot_sha256'] = digest(article)
        result = publication_gate(article, FictionalStore())
        self.assertFalse(result['eligible'])
        self.assertFalse(result['published'])
        self.assertIn('trusted authentication/approval resolver unavailable', result['reasons'])
