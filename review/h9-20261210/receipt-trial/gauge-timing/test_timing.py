"""Clock and missing-data regressions; no external service or new run."""
import unittest
from copy import deepcopy
from datetime import timedelta

from audit import fresh, latest, matched, read_shift, START, STEP, usable_following
from outcomes import sample_outcome


class Timing(unittest.TestCase):
    def test_receipt_and_expiration_are_both_required(self):
        valid = START-timedelta(minutes=10)
        self.assertTrue(fresh(valid, START, START))
        self.assertFalse(fresh(valid, START, START+timedelta(microseconds=1)))
        self.assertFalse(fresh(valid, START+timedelta(microseconds=1), START))
        self.assertFalse(fresh(valid, START-timedelta(seconds=45), START+timedelta(seconds=4)))
        self.assertFalse(fresh(START+STEP, START, START))

    def test_modification_is_not_a_receipt(self):
        first = START-STEP
        later = START
        series = {first: (START, {}), later: (START+STEP, {'last_modified_utc': START})}
        self.assertIsNone(latest(series, START-timedelta(seconds=1)))
        self.assertEqual(latest(series, START)[0], first)

    def test_decision_and_slot_both_required(self):
        beats, clocks, _ = read_shift()
        self.assertEqual(len(matched(beats, clocks)),72)
        for bad in (beats[:-1], beats+[beats[-1]]):
            with self.assertRaises(ValueError):
                matched(bad,clocks)
        duplicate = deepcopy(beats)
        duplicate[-2]['decision_utc'] = beats[-1]['decision_utc']
        with self.assertRaises(ValueError):
            matched(duplicate,clocks)

    def test_no_zero_fill_and_no_peak_past_horizon(self):
        flow = {START+i*STEP:dict(value=i+5,approval='Provisional') for i in range(14)}
        decision = START+timedelta(seconds=4)
        outcome = sample_outcome(flow, START, decision)
        self.assertEqual(outcome['positive_rise_cfs'],12)
        self.assertEqual(outcome['approval'],'Provisional')
        del flow[START+STEP]
        self.assertEqual(sample_outcome(flow, START, decision)['status'],'missing_sample')
        self.assertFalse(usable_following(START-2*STEP, decision,flow))


if __name__ == '__main__':
    unittest.main()
