import unittest
from resl.research_cohort import (Followup, calendar_eligible, label_followup,
                                  normalize_inputs, update_followup, frozen_model_record)
from resl.freddie_reader import month_index


FIRST = month_index('201601')
CUTOFF = month_index('201812')


def record(mob, delinquency='00', terminal='', effective='', modified=''):
    period = FIRST+mob-1
    return {'reporting_month': f'{period//12:04d}{period%12+1:02d}',
            'delinquency_code': delinquency, 'loan_age': str(mob),
            'modification_flag': modified, 'zero_balance_code': terminal,
            'zero_balance_month': effective}


class ResearchCohortTests(unittest.TestCase):
    def test_source_property_categories_and_units(self):
        raw = dict(credit_score='720', dti='35', ltv='80', original_balance='250000',
                   original_rate='4.125', original_term='360', loan_purpose='N',
                   occupancy='P', property_type='CP')
        self.assertEqual(normalize_inputs(raw)['property_type'], 'cooperative')
        raw['property_type'] = 'CO'
        self.assertEqual(normalize_inputs(raw)['property_type'], 'condo')
        self.assertEqual(normalize_inputs(raw)['original_balance'], 250000)
        raw.update(dti='999', credit_score='9999')
        self.assertIsNone(normalize_inputs(raw)['dti'])
        self.assertIsNone(normalize_inputs(raw)['credit_score'])

    def test_unknown_category_and_invalid_dti_rejected(self):
        raw = dict(credit_score='720', dti='66', ltv='80', original_balance='250000',
                   original_rate='4', original_term='360', loan_purpose='P',
                   occupancy='P', property_type='SF')
        with self.assertRaises(ValueError): normalize_inputs(raw)
        raw.update(dti='30', property_type='INVALID')
        with self.assertRaises(ValueError): normalize_inputs(raw)

    def test_all_24_known_months_required_for_negative(self):
        state = Followup(FIRST, 2016)
        for mob in range(1, 25): update_followup(state, record(mob), CUTOFF)
        self.assertEqual(label_followup(state, CUTOFF),
                         (0, 'complete_followup_no_event', '2017-12-31'))

    def test_bucket_three_is_90_days_and_positive_survives_gaps(self):
        state = Followup(FIRST, 2016)
        update_followup(state, record(24, '03'), CUTOFF)
        self.assertEqual(label_followup(state, CUTOFF)[0], 1)
        other = Followup(FIRST, 2016)
        update_followup(other, record(25, '99'), CUTOFF)
        self.assertIsNone(label_followup(other, CUTOFF)[0])

    def test_unknown_is_never_a_negative(self):
        state = Followup(FIRST, 2016)
        for mob in range(1, 25):
            update_followup(state, record(mob, 'XX' if mob == 12 else '00'), CUTOFF)
        self.assertEqual(label_followup(state, CUTOFF)[1], 'censored_unknown_status')

    def test_payoff_before_24_censored_at_24_can_be_negative(self):
        for last in [23, 24]:
            state = Followup(FIRST, 2016)
            period = FIRST+last-1
            effective = f'{period//12:04d}{period%12+1:02d}'
            for mob in range(1, last+1):
                update_followup(state, record(mob, terminal='01' if mob == last else '',
                                              effective=effective if mob == last else ''), CUTOFF)
            self.assertEqual(label_followup(state, CUTOFF)[0], 0 if last == 24 else None)

    def test_distress_uses_effective_month_and_report_availability(self):
        state = Followup(FIRST, 2016)
        update_followup(state, record(25, terminal='03', effective='201712'), CUTOFF)
        self.assertEqual(label_followup(state, CUTOFF)[0], 1)
        self.assertEqual(label_followup(state, CUTOFF)[2], '2018-01-31')
        future = Followup(FIRST, 2016)
        update_followup(future, record(25, terminal='03', effective='201712'), month_index('201712'))
        self.assertIsNone(label_followup(future, CUTOFF)[0])

    def test_loan_age_reset_does_not_change_clock(self):
        state = Followup(FIRST, 2016)
        row = record(12, '03', modified='Y')
        row['loan_age'] = '1'
        update_followup(state, row, CUTOFF)
        self.assertEqual(state.first_month, FIRST)
        self.assertEqual(label_followup(state, CUTOFF)[0], 1)

    def test_unmodified_calendar_conflict_is_quarantined(self):
        state = Followup(FIRST, 2016)
        row = record(12, '03')
        row['loan_age'] = '1'
        update_followup(state, row, CUTOFF)
        self.assertEqual(label_followup(state, CUTOFF)[1], 'excluded_calendar_ambiguity')

    def test_duplicates_and_post_terminal_rows_are_not_silently_accepted(self):
        state = Followup(FIRST, 2016)
        update_followup(state, record(1), CUTOFF)
        update_followup(state, record(1), CUTOFF)
        self.assertEqual(label_followup(state, CUTOFF)[1], 'excluded_ambiguous_performance')
        state = Followup(FIRST, 2016)
        update_followup(state, record(1, terminal='01', effective='201601'), CUTOFF)
        update_followup(state, record(2), CUTOFF)
        self.assertEqual(label_followup(state, CUTOFF)[1], 'excluded_ambiguous_performance')
        reverse = Followup(FIRST, 2016)
        update_followup(reverse, record(2), CUTOFF)
        update_followup(reverse, record(1, terminal='01', effective='201601'), CUTOFF)
        self.assertEqual(label_followup(reverse, CUTOFF)[1], 'excluded_ambiguous_performance')

    def test_calendar_filter_and_missing_test_freeze(self):
        self.assertTrue(calendar_eligible(month_index('201703'), 2016))
        self.assertFalse(calendar_eligible(month_index('201704'), 2016))
        with self.assertRaises(ValueError): frozen_model_record(None)


if __name__ == '__main__': unittest.main()
