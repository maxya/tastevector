import copy
import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tastevector import core

FIXTURES = Path(__file__).parent / 'fixtures'


class TestHardening(unittest.TestCase):
    def setUp(self):
        self.data = core.load(FIXTURES / 'dataset-v1.json')

    def reject_data(self, data, code):
        with self.assertRaisesRegex(core.Invalid, '^' + code + '$'):
            core.validate_data(data)

    def test_dataset_conformance(self):
        self.assertEqual(set(core.validate_data(self.data)), {'a', 'b'})
        for key, value, code in [('version', True, 'dataset_version'),
                                 ('scope', 'x' * 65, 'scope'),
                                 ('features', ['same', 'same'], 'features'),
                                 ('candidates', [], 'candidate_count'),
                                 ('votes', [{}] * 10001, 'vote_count')]:
            with self.subTest(key=key):
                self.reject_data(dict(self.data, **{key: value}), code)
        self.reject_data(dict(self.data, unexpected=1), 'dataset_keys')
        for value in [True, float('nan'), float('inf'), -0.01, 1.01, 10**400]:
            data = copy.deepcopy(self.data)
            data['candidates'][0]['features'] = [value]
            self.reject_data(data, 'vector')
        data = copy.deepcopy(self.data)
        data['candidates'][0]['features'] = [0, 1]
        self.reject_data(data, 'vector')
        data = copy.deepcopy(self.data)
        data['votes'][0]['b'] = 'unknown'
        self.reject_data(data, 'vote_id')
        data['votes'][0]['b'] = 'b'
        data['votes'][0]['choice'] = []
        self.reject_data(data, 'vote_choice')

    def test_parse_conformance_and_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.json'
            for raw in [b'{"a":1,"a":2}', b'{"x":NaN}', b'{"x":Infinity}',
                        b'\xff', b'{', b'[' * 2000]:
                path.write_bytes(raw)
                with self.subTest(raw=raw[:20]), self.assertRaises(core.Invalid):
                    core.load(path)
            raw = json.dumps(self.data).encode()
            path.write_bytes(raw + b' ' * (core.MAX_JSON - len(raw)))
            self.assertEqual(core.load(path), self.data)
            with path.open('ab') as stream:
                stream.write(b' ')
            with self.assertRaisesRegex(core.Invalid, 'json_limit'):
                core.load(path)

    def test_candidate_and_vote_count_limits(self):
        candidates = [{'id': f'c{i}', 'task_id': 'task', 'features': [i % 2]}
                      for i in range(2000)]
        data = dict(self.data, candidates=candidates, votes=[])
        self.assertEqual(len(core.validate_data(data)), 2000)
        self.reject_data(dict(data, candidates=candidates + [dict(candidates[0])]), 'candidate_count')
        votes = [{'a': f'c{i // 199 + 1}', 'b': f'c{200 + i % 199}', 'choice': 'tie'}
                 for i in range(10000)]
        data['votes'] = votes
        core.validate_data(data)
        self.reject_data(dict(data, votes=votes + [votes[0]]), 'vote_count')

    def test_gradient_against_independent_finite_difference(self):
        differences = [[1, -1], [-.7, .2], [.1, .9]]
        weights = [.35, -.8]

        def objective(values):
            return sum(math.log1p(math.exp(-sum(w * x for w, x in zip(values, row))))
                       for row in differences) / len(differences) + .05 * sum(w * w for w in values)

        loss, gradient = core.loss_gradient(weights, differences)
        self.assertAlmostEqual(loss, objective(weights), places=12)
        for index in range(2):
            plus, minus = list(weights), list(weights)
            plus[index] += 1e-6
            minus[index] -= 1e-6
            numerical = (objective(plus) - objective(minus)) / 2e-6
            self.assertAlmostEqual(gradient[index], numerical, places=8)
        for weights in ([1000, -1000], [-1000, 1000]):
            loss, gradient = core.loss_gradient(weights, differences)
            self.assertTrue(math.isfinite(loss))
            self.assertTrue(all(math.isfinite(value) for value in gradient))

    def test_deterministic_gold_against_scalar_optimum(self):
        # The one-dimensional optimum solves 0.1*w = 1/(1+exp(w)).
        low, high = 0., 10.
        for _ in range(100):
            middle = (low + high) / 2
            if .1 * middle < 1 / (1 + math.exp(middle)):
                low = middle
            else:
                high = middle
        profile = core.train(self.data)
        self.assertAlmostEqual(profile['weights'][0], (low + high) / 2, places=10)
        self.assertEqual(profile, core.train(self.data))
        opposite = dict(self.data, votes=[dict(self.data['votes'][0], choice='b')])
        self.assertAlmostEqual(core.train(opposite)['weights'][0], -profile['weights'][0], places=12)

    def test_identical_contradictory_and_nondiscriminating_votes(self):
        data = copy.deepcopy(self.data)
        data['candidates'][1]['features'] = [1]
        self.assertEqual(core.train(data)['weights'], [0.])
        for choice in ('tie', 'skip'):
            profile = core.train(dict(self.data, votes=[dict(self.data['votes'][0], choice=choice)]))
            self.assertEqual(profile['weights'], [0.])
            self.assertEqual(profile['nondecisive_votes'], 1)
            self.assertIsNone(core.next_pair(profile, dict(self.data, votes=[dict(self.data['votes'][0], choice=choice)]), 't')['pair'])
        data = copy.deepcopy(self.data)
        data['candidates'] += [dict(candidate, id=candidate['id'] + '2', task_id='t2')
                               for candidate in self.data['candidates']]
        data['votes'].append({'a': 'a2', 'b': 'b2', 'choice': 'b'})
        self.assertEqual(core.train(data)['weights'], [0.])
        result = core.rank(core.train(data), data, 't')
        self.assertTrue(all(math.isfinite(row['score']) for row in result['ranking']))
        self.assertEqual(result['reason'], 'insufficient_feedback')

    def test_profile_versions_provenance_and_mutations(self):
        profile = core.train(self.data)
        self.assertEqual(profile['version'], 2)
        raw = json.dumps(self.data, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()
        self.assertEqual(profile['provenance']['dataset_sha256'], hashlib.sha256(raw).hexdigest())
        reordered = dict(reversed(list(self.data.items())))
        self.assertEqual(core.train(reordered), profile)
        changed = dict(self.data, votes=[dict(self.data['votes'][0], choice='b')])
        other = core.train(changed)
        self.assertNotEqual(profile['provenance']['dataset_sha256'], other['provenance']['dataset_sha256'])
        self.assertEqual(profile['provenance']['candidates_sha256'], other['provenance']['candidates_sha256'])
        changed = copy.deepcopy(self.data)
        changed['candidates'][0]['features'] = [.9]
        self.assertNotEqual(profile['provenance']['candidates_sha256'], core.train(changed)['provenance']['candidates_sha256'])
        legacy = {key: value for key, value in profile.items() if key not in ('algorithm', 'provenance')}
        legacy['version'] = 1
        before = copy.deepcopy(legacy)
        self.assertEqual(core.rank(profile, self.data, 't'), core.rank(legacy, self.data, 't'))
        self.assertEqual(core.next_pair(profile, self.data, 't'), core.next_pair(legacy, self.data, 't'))
        self.assertEqual(legacy, before)
        mutations = [('algorithm', dict(profile['algorithm'], steps=1)),
                     ('algorithm', dict(profile['algorithm'], version=True)),
                     ('provenance', dict(profile['provenance'], dataset_sha256='x' * 64)),
                     ('weights', [float('inf')]), ('ranges', [[1, 0]]),
                     ('tasks', 0), ('decisive_votes', 10001), ('version', True)]
        for key, value in mutations:
            with self.subTest(key=key), self.assertRaises(core.Invalid):
                core.validate_profile(dict(profile, **{key: value}), self.data)
        for key, value in [('features', ['different']), ('scope', 'drift'), ('rubric_id', 'rubric-v2')]:
            with self.subTest(key=key), self.assertRaisesRegex(core.Invalid, 'profile_scope_mismatch'):
                core.rank(profile, dict(self.data, **{key: value}), 't')

    def test_group_isolation_and_harder_holdout(self):
        data = core.load(FIXTURES / 'grouped-holdout.json')
        original_train = core.train
        observed = []

        def capture(training):
            observed.append(copy.deepcopy(training))
            return original_train(training)

        with patch.object(core, 'train', side_effect=capture):
            result = core.evaluate(data)
        self.assertEqual(result['decisive_pairs'], 12)
        self.assertEqual(len(observed), 4)
        for index, training in enumerate(observed):
            heldout = f't{index}'
            by = {candidate['id']: candidate for candidate in training['candidates']}
            self.assertEqual(len(by), 9)
            self.assertEqual(len(training['votes']), 9)
            self.assertTrue(all(candidate['task_id'] != heldout for candidate in by.values()))
            self.assertTrue(all(vote['a'] in by and vote['b'] in by for vote in training['votes']))
        self.assertGreater(result['accuracy'], 0)
        self.assertLess(result['accuracy'], 1)

    def test_empty_and_single_task_evaluation_denominators(self):
        result = core.evaluate(self.data)
        self.assertEqual(result['decisive_pairs'], 1)
        self.assertEqual(result['accuracy'], 0.)
        self.assertEqual(result['coverage'], 0.)
        self.assertIsNone(result['selective_accuracy'])
        result = core.evaluate(dict(self.data, votes=[]))
        self.assertIsNone(result['accuracy'])
        self.assertIsNone(result['random_expected_accuracy'])

    def test_evaluation_runtime_limits_before_training(self):
        data = core.load(FIXTURES / 'grouped-holdout.json')
        data['candidates'] = [{'id': f'{i}-{j}', 'task_id': f't{i}', 'features': [j, j]}
                              for i in range(31) for j in (0, 1)]
        data['votes'] = [{'a': f'{i}-0', 'b': f'{i}-1', 'choice': 'a'} for i in range(31)]
        with patch.object(core, 'train') as train:
            with self.assertRaisesRegex(core.Invalid, 'evaluation_limit'):
                core.evaluate(data)
            train.assert_not_called()
        data = dict(self.data, candidates=[{'id': f'c{i}', 'task_id': 't', 'features': [i % 2]}
                                          for i in range(34)])
        data['votes'] = [{'a': f'c{i}', 'b': f'c{j}', 'choice': 'tie'}
                         for i in range(34) for j in range(i + 1, 34)][:501]
        with patch.object(core, 'train') as train:
            with self.assertRaisesRegex(core.Invalid, 'evaluation_limit'):
                core.evaluate(data)
            train.assert_not_called()

    def test_ordered_features_and_extreme_dimensions(self):
        data = dict(self.data, features=[f'f{i}' for i in range(16)],
                    candidates=[dict(self.data['candidates'][0], features=[1] * 16),
                                dict(self.data['candidates'][1], features=[0] * 16)])
        profile = core.train(data)
        self.assertTrue(all(math.isfinite(weight) and weight > 0 for weight in profile['weights']))
        result = core.rank(profile, data, 't')
        self.assertTrue(all(math.isfinite(row['score']) for row in result['ranking']))
        with self.assertRaisesRegex(core.Invalid, 'profile_scope_mismatch'):
            core.rank(profile, dict(data, features=list(reversed(data['features']))), 't')
        self.reject_data(dict(data, features=data['features'] + ['extra']), 'features')

    def test_trained_profile_does_not_share_mutable_feature_names(self):
        data = copy.deepcopy(self.data)
        profile = core.train(data)
        data['features'][0] = 'renamed'
        self.assertEqual(profile['features'], self.data['features'])
        self.assertEqual(profile['provenance']['dataset_sha256'], core.canonical_digest(self.data))

    def test_evaluation_group_limit_boundary(self):
        data = dict(self.data,
                    candidates=[{'id': f'{i}-{j}', 'task_id': f't{i}', 'features': [j]}
                                for i in range(30) for j in (0, 1)],
                    votes=[{'a': f'{i}-0', 'b': f'{i}-1', 'choice': 'a'} for i in range(30)])
        result = core.evaluate(data)
        self.assertEqual(result['tasks'], 30)
        self.assertEqual(result['decisive_pairs'], 30)
        self.assertEqual(result['correct'], 30)
