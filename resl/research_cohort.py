"""Release-48 research adapter. Licensed rows and predictions remain private."""
import argparse
import calendar
from collections import Counter
import csv
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import zipfile

from .data_checks import FEATURES
from .freddie_reader import iter_records, month_index, MISSING_CODES
from .freddie_source import validate_manifest, verify_archives
from .hazim_contract import check_review, validate_application

VERSION = 'resl-first-payment-cohort-v1'
PARTITIONS = {'train': (2016, '2018-12-31'),
              'validation': (2019, '2021-12-31'), 'test': (2022, '2026-06-30')}
CATEGORY_MAPS = {
    'loan_purpose': {'P': 'purchase', 'C': 'cash_out', 'N': 'refinance', 'R': None},
    'occupancy': {'P': 'primary', 'I': 'investment', 'S': 'second_home'},
    'property_type': {'CP': 'cooperative', 'CO': 'condo', 'PU': 'pud',
                      'SF': 'single_family', 'MH': 'manufactured'},
}
DISTRESSED = {'02', '03', '09'}
NONCREDIT = {'15', '16', '96'}
HORIZON_MASK = (1 << 24) - 1
COLUMNS = ('loan_id', 'origination_date', 'first_payment_month', 'vintage_year',
           'split', 'target', 'label_reason', 'label_available_on', *FEATURES)


def month_end(period):
    year, month = period // 12, period % 12 + 1
    return f'{year:04d}-{month:02d}-{calendar.monthrange(year, month)[1]:02d}'


def month_date(period):
    """ISO encoding of a month for the legacy interface; not an origination day."""
    return f'{period // 12:04d}-{period % 12 + 1:02d}-01'


def normalize_inputs(raw):
    values = {}
    for name in FEATURES:
        value = raw[name].strip()
        if value in MISSING_CODES[name]:
            values[name] = None
        elif name in CATEGORY_MAPS:
            if value not in CATEGORY_MAPS[name]:
                raise ValueError(f'{name}: unknown selected-release category')
            values[name] = CATEGORY_MAPS[name][value]
        else:
            values[name] = value
    result = validate_application(values)
    if result['dti'] is not None and result['dti'] > 65:
        raise ValueError('dti: outside selected-release disclosure bounds')
    if result['ltv'] is not None and result['ltv'] < 1:
        raise ValueError('ltv: outside selected-release disclosure bounds')
    return result


@dataclass(slots=True)
class Followup:
    first_month: int
    vintage: int
    inputs: dict = field(default_factory=dict)
    calendar_exception: bool = False
    input_exception: bool = False
    seen: int = 0
    known: int = 0
    unknown: int = 0
    event_report: int | None = None
    event_kind: str | None = None
    payoff_month: int | None = None
    noncredit_month: int | None = None
    terminal_report: int | None = None
    latest_window_report: int | None = None
    records_after_terminal: bool = False
    ambiguous_terminal: bool = False
    duplicate_window_month: bool = False
    anchor_checks: int = 0
    anchor_disagreements: int = 0


def calendar_eligible(first_month, vintage):
    return month_index(f'{vintage}01') <= first_month <= month_index(f'{vintage+1}03')


def update_followup(state, row, cutoff):
    """Use the original payment calendar; never use reset Loan Age as time zero."""
    period = month_index(row['reporting_month'])
    if period > cutoff:
        return
    mob = period - state.first_month + 1
    in_window = 1 <= mob <= 24
    if in_window:
        bit = 1 << (mob-1)
        state.duplicate_window_month |= bool(state.seen & bit)
        state.seen |= bit
        state.latest_window_report = max(state.latest_window_report or period, period)
        flag, age = row['modification_flag'].strip(), row['loan_age'].strip()
        if flag == '' and age.isdigit():
            state.anchor_checks += 1
            state.anchor_disagreements += int(int(age) != mob)
        if state.terminal_report is not None and period > state.terminal_report:
            state.records_after_terminal = True
        code = row['delinquency_code'].strip()
        if code == 'RA' or (code.isdigit() and 0 <= int(code) <= 99):
            state.known |= bit
            if code == 'RA' or int(code) >= 3:
                if state.event_report is None or period < state.event_report:
                    state.event_report = period
                    state.event_kind = 'reo_acquisition' if code == 'RA' else '90_plus_days'
        else:
            state.unknown |= bit

    terminal = row['zero_balance_code'].strip()
    if not terminal:
        return
    terminal = terminal.zfill(2) if terminal.isdigit() else terminal
    date = row['zero_balance_month'].strip()
    if terminal not in DISTRESSED | NONCREDIT | {'01'}:
        if in_window:
            state.ambiguous_terminal = True
        return
    try:
        effective = month_index(date)
    except ValueError:
        if in_window:
            state.ambiguous_terminal = True
        return
    event_mob = effective - state.first_month + 1
    if not 1 <= event_mob <= 24:
        return
    if effective > period:
        state.ambiguous_terminal = True
        return
    state.terminal_report = min(state.terminal_report or period, period)
    if terminal in DISTRESSED:
        if state.event_report is None or period < state.event_report:
            state.event_report, state.event_kind = period, f'distressed_exit_{terminal}'
    elif terminal == '01':
        state.payoff_month = min(state.payoff_month or event_mob, event_mob)
    else:
        state.noncredit_month = min(state.noncredit_month or event_mob, event_mob)


def label_followup(state, cutoff):
    """Known events are observed; unknown/gapped negatives remain censored."""
    if state.calendar_exception or state.anchor_disagreements:
        return None, 'excluded_calendar_ambiguity', ''
    if state.input_exception:
        return None, 'excluded_invalid_origination_input', ''
    # Do not depend on source row ordering when auditing post-termination records.
    after_terminal = (state.terminal_report is not None and state.latest_window_report is not None
                      and state.latest_window_report > state.terminal_report)
    if state.duplicate_window_month or after_terminal or state.ambiguous_terminal:
        return None, 'excluded_ambiguous_performance', ''
    if state.event_report is not None:
        return 1, 'observed_adverse_outcome', month_end(state.event_report)
    if state.payoff_month is not None and state.payoff_month < 24:
        return None, 'censored_early_payoff', ''
    if state.noncredit_month is not None and state.noncredit_month < 24:
        return None, 'censored_noncredit_exit', ''
    if state.unknown:
        return None, 'censored_unknown_status', ''
    if state.known == HORIZON_MASK and state.first_month + 23 <= cutoff:
        return 0, 'complete_followup_no_event', month_end(state.first_month+23)
    if state.seen and state.seen != (1 << state.seen.bit_length()) - 1:
        return None, 'censored_followup_gap', ''
    return None, 'censored_incomplete_followup', ''


def frozen_model_record(path):
    if path is None:
        raise ValueError('Final-test labels stay sealed until an exact model is frozen')
    record = json.loads(Path(path).read_text())
    if record.get('frozen') is not True or record.get('final_test_used') is not False:
        raise ValueError('A fresh frozen-selection record is required')
    artifact = Path(record['model_artifact'])
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    if digest != record.get('model_file_sha256'):
        raise ValueError('Frozen model file checksum differs')
    payload = json.loads(artifact.read_text())
    from .research_model import ResearchModel
    ResearchModel(payload)
    for key in ('model_name', 'calibration', 'review_cutoff'):
        if key not in payload or payload[key] != record.get(key):
            raise ValueError('Frozen selection settings differ from the exact model package')
    return record


def prepare_partition(archive_path, partition, review, access, *, frozen_selection=None):
    """Return private normalized loan rows and an aggregate quality record."""
    check_review(review, access, synthetic=False)
    year, cutoff_date = PARTITIONS[partition]
    if partition == 'test':
        frozen_model_record(frozen_selection)
    cutoff = month_index(cutoff_date[:4] + cutoff_date[5:7])
    states = {}
    with zipfile.ZipFile(archive_path) as archive:
        with archive.open(f'sample_orig_{year}.txt') as source:
            for raw in iter_records(source, 'origination'):
                loan = raw['loan_id']
                if loan in states:
                    raise ValueError('Duplicate source loan identifier')
                first = month_index(raw['first_payment_month'])
                state = Followup(first, year, calendar_exception=not calendar_eligible(first, year))
                try:
                    state.inputs = normalize_inputs(raw)
                except ValueError:
                    state.input_exception = True
                states[loan] = state
        performance_rows = 0
        with archive.open(f'sample_perf_{year}.txt') as source:
            for raw in iter_records(source, 'performance'):
                performance_rows += 1
                if raw['loan_id'] not in states:
                    raise ValueError('Source performance has an unmatched identifier')
                update_followup(states[raw['loan_id']], raw, cutoff)

    counts, missing, output = Counter(), Counter(), []
    for loan, state in sorted(states.items()):
        target, reason, available = label_followup(state, cutoff)
        counts[reason] += 1
        if reason.startswith('excluded_'):
            continue
        missing.update(name for name, value in state.inputs.items() if value is None)
        output.append(dict(loan_id=loan, origination_date=month_date(state.first_month),
                           first_payment_month=f'{state.first_month//12:04d}{state.first_month%12+1:02d}',
                           vintage_year=year, split=partition, target=target,
                           label_reason=reason, label_available_on=available, **state.inputs))
    observed = [row for row in output if row['target'] is not None]
    summary = {
        'format': VERSION, 'partition': partition, 'vintage_year': year,
        'source_origination_rows': len(states), 'source_performance_rows': performance_rows,
        'normalized_rows': len(output), 'observed_rows': len(observed),
        'positive_rows': sum(row['target'] == 1 for row in observed),
        'negative_rows': sum(row['target'] == 0 for row in observed),
        'reason_counts': dict(counts), 'missing_inputs': dict(missing),
        'calendar_audit_checks': sum(s.anchor_checks for s in states.values()),
        'calendar_disagreement_loans': sum(s.anchor_disagreements > 0 for s in states.values()),
        'label_cutoff': cutoff_date, 'raw_rows_published': False,
        'date_encoding': 'origination_date is a legacy ISO encoding of first-payment month, not a true origination day',
        'population_limit': 'Observed-outcome conditional cohort; early payoff and incomplete histories are censored',
    }
    assert sum(counts.values()) == len(states)
    return output, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--partition', choices=PARTITIONS, required=True)
    parser.add_argument('--archive-dir', type=Path, required=True)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--access-record', type=Path, default=Path('docs/data_access.json'))
    parser.add_argument('--manifest', type=Path, default=Path('docs/freddie_source_manifest.json'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--frozen-selection', type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if not args.out.resolve().is_relative_to(root/'data/processed'):
        parser.error('Prepared loan rows must remain in ignored data/processed storage')
    if args.partition == 'test':
        frozen_model_record(args.frozen_selection)
    review, access, manifest = (json.loads(p.read_text()) for p in
                                (args.review, args.access_record, args.manifest))
    check_review(review, access, synthetic=False)
    validate_manifest(manifest)
    verified = verify_archives(manifest, args.archive_dir)
    year = PARTITIONS[args.partition][0]
    rows, summary = prepare_partition(args.archive_dir/f'sample_{year}.zip', args.partition,
                                      review, access, frozen_selection=args.frozen_selection)
    args.out.mkdir(parents=True, exist_ok=True)
    csv_path = args.out/f'{args.partition}.csv'
    with csv_path.open('w', newline='', encoding='utf-8') as sink:
        writer = csv.DictWriter(sink, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    summary['csv_sha256'] = hashlib.sha256(csv_path.read_bytes()).hexdigest()
    summary['verified_archive'] = next(v for v in verified if v['vintage_year'] == year)
    (args.out/f'{args.partition}_quality.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
