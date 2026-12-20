"""Build the sanitized FR-01F evidence record from the private trial summaries.

The committed JSON contains only source-neutral trial names, hashes, structures,
direct observations, timing and publication metadata. It does not include
private paths, tokens, material captures or raw transcripts. Run after all
native trials and the publication steps:

    PYTHONPATH=src python experiments/fr01f-filer-selected-comparisons/make_evidence.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIVATE = Path('C:/DeskMateLab/private-evidence/fr01f-filer-selected-records')
OUT = ROOT / 'docs/evidence/fr01f-selected-comparisons-20261217.json'

_spec = importlib.util.spec_from_file_location('fr01f_structure', HERE / 'structure.py')
structure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(structure)

#: Find observations directly enumerated with Ctrl+First/Next/Previous/Last on
#: the selected set after Find and cross-checked against the Count message box
#: and full save digest. ``membership`` is the unique selected identifier set
#: in the order observed while traversing the selected records; the synthetic
#: record identifiers are the Car values on CARMAINT and the unique Txx keys on
#: the 16-record QRECORD membership fixture. Leave-note duplicates caused by
#: the initial Find focus and the first Ctrl+First capture are collapsed.
FIND_OBSERVATIONS = {
    'membership-pilot': {
        'fixture': 'membership-16',
        'field': 'FTXT_A', 'operator': 'Greater or equal', 'value': 'T09',
        'selected': 8, 'total': 16,
        'count_text': '8 records are selected out of the 16 in the file.',
        'membership': ['T11', 'T14', 'T09', 'T12', 'T15', 'T13', 'T16', 'T10'],
        'display_order': ['T07', 'T02', 'T11', 'T05', 'T14', 'T01', 'T09', 'T12',
                          'T04', 'T15', 'T06', 'T03', 'T13', 'T08', 'T16', 'T10'],
        'next_saturates_at': 'T10',
        'previous_saturates_at': 'T11',
        'previous_saturation_trial': 'membership-backward-unsorted',
        'directly_observed_membership': True,
        'reading': 'Selected membership is T09-T16 (8 of 16) traversed forward in physical selected order T11,T14,T09,T12,T15,T13,T16,T10; Ctrl+Next and Ctrl+Previous skip nonselected rows and Ctrl+Next saturated at T10 in this trial. The dedicated 2026-12-18 follow-up membership-backward-unsorted observed the complete backward traversal from Ctrl+Last and direct Ctrl+Previous saturation at T11. Display order is the candidate physical order, distinct from selection membership and count.',
    },
    'membership-sorted-find': {
        'fixture': 'membership-sort native save',
        'field': 'FTXT_A', 'operator': 'Greater or equal', 'value': 'T09',
        'selected': 8, 'total': 16,
        'count_text': '8 records are selected out of the 16 in the file.',
        'membership': ['T09', 'T10', 'T11', 'T12', 'T13', 'T14', 'T15', 'T16'],
        'display_order': ['T01', 'T02', 'T03', 'T04', 'T05', 'T06', 'T07', 'T08',
                          'T09', 'T10', 'T11', 'T12', 'T13', 'T14', 'T15', 'T16'],
        'next_saturates_at': 'T16',
        'previous_saturates_at': 'T09',
        'previous_saturation_trial': 'membership-backward-sorted',
        'saved_equal_to_candidate': True,
        'directly_observed_membership': True,
        'reading': 'On the natively sorted 16-record membership save, Find GE T09 selects the same eight T09-T16 membership as the unsorted pilot, but Ctrl+Next traverses T09,T10,T11,T12,T13,T14,T15,T16 in sorted index/display order and saturated at T16 in this trial. The dedicated 2026-12-18 follow-up membership-backward-sorted observed the complete backward traversal from Ctrl+Last and direct Ctrl+Previous saturation at T09. Membership, count and display order are distinct; saved bytes remained byte-identical to the sorted candidate.',
    },
    'membership-backward-unsorted': {
        'fixture': 'membership-16',
        'field': 'FTXT_A', 'operator': 'Greater or equal', 'value': 'T09',
        'selected': 8, 'total': 16,
        'count_text': '8 records are selected out of the 16 in the file.',
        'selected_membership': ['T09', 'T10', 'T11', 'T12', 'T13', 'T14', 'T15', 'T16'],
        'membership': ['T10', 'T16', 'T13', 'T15', 'T12', 'T09', 'T14', 'T11'],
        'backward_traversal_order': ['T10', 'T16', 'T13', 'T15', 'T12', 'T09', 'T14', 'T11'],
        'ctrl_first': 'T11',
        'ctrl_previous_after_first': 'T11',
        'ctrl_last': 'T10',
        'previous_steps': ['T16', 'T13', 'T15', 'T12', 'T09', 'T14', 'T11',
                           'T11', 'T11', 'T11'],
        'previous_steps_to_first': 7,
        'extra_previous_steps_after_first': 3,
        'previous_saturates_at': 'T11',
        'previous_after_first_saturated': True,
        'saved_equal_to_candidate': True,
        'directly_observed_membership': True,
        'reading': 'Dedicated 2026-12-18 backward-navigation follow-up on the unsorted 16-record fixture. Count message 8 of 16. Ctrl+First showed T11 and a following Ctrl+Previous stayed on T11. Ctrl+Last showed T10; ten Ctrl+Previous presses showed T16, T13, T15, T12, T09, T14, T11 (the complete eight-record selected set in reverse of the forward order) and then stayed on T11 on the eighth, ninth and tenth presses beyond the first selected record. The lower bound saturated at the first selected record without wrapping; membership, backward traversal order, count message and display order were recorded separately.',
    },
    'membership-backward-sorted': {
        'fixture': 'membership-sort native save',
        'field': 'FTXT_A', 'operator': 'Greater or equal', 'value': 'T09',
        'selected': 8, 'total': 16,
        'count_text': '8 records are selected out of the 16 in the file.',
        'selected_membership': ['T09', 'T10', 'T11', 'T12', 'T13', 'T14', 'T15', 'T16'],
        'membership': ['T16', 'T15', 'T14', 'T13', 'T12', 'T11', 'T10', 'T09'],
        'backward_traversal_order': ['T16', 'T15', 'T14', 'T13', 'T12', 'T11', 'T10', 'T09'],
        'ctrl_first': 'T09',
        'ctrl_previous_after_first': 'T09',
        'ctrl_last': 'T16',
        'previous_steps': ['T15', 'T14', 'T13', 'T12', 'T11', 'T10', 'T09',
                           'T09', 'T09', 'T09'],
        'previous_steps_to_first': 7,
        'extra_previous_steps_after_first': 3,
        'previous_saturates_at': 'T09',
        'previous_after_first_saturated': True,
        'saved_equal_to_candidate': True,
        'directly_observed_membership': True,
        'reading': 'Dedicated 2026-12-18 backward-navigation follow-up on the natively sorted 16-record membership save. Count message 8 of 16. Ctrl+First showed T09 and a following Ctrl+Previous stayed on T09. Ctrl+Last showed T16; ten Ctrl+Previous presses showed T15, T14, T13, T12, T11, T10, T09 (the complete eight-record selected set in reverse sorted order) and then stayed on T09 on the eighth, ninth and tenth presses beyond the first selected record. The lower bound saturated at the first selected record without wrapping; membership, backward traversal order, count message and display order were recorded separately.',
    },
    'cmp-text-eq': {
        'field': 'Serviced by:', 'operator': 'Equal', 'value': 'ALPHA',
        'selected': 4, 'total': 13,
        'count_text': '4 records are selected out of the 13 in the file.',
        'membership': ['R01', 'R02', 'R03', 'R04'],
        'directly_observed_membership': True,
        'reading': 'Direct membership R01 alpha, R02 ALPHA, R03 Alpha, R04 aLPHA: K-column text equality is case-insensitive.',
    },
    'cmp-text-ne': {
        'field': 'Serviced by:', 'operator': 'Not equal', 'value': 'ALPHA',
        'selected': 9, 'total': 13,
        'count_text': '9 records are selected out of the 13 in the file.',
        'membership': ['ALFA2', 'MIKE7Q9', 'R05', 'R06', 'R07', 'R08', 'R09', 'R10',
                       'ZULU7Q9'],
        'directly_observed_membership': True,
        'reading': 'Direct membership is the 9-record complement of the four ALPHA case variants R01-R04; case-insensitive inequality.',
    },
    'cmp-text-le': {
        'field': 'Serviced by:', 'operator': 'Less or equal', 'value': 'beta',
        'selected': 9, 'total': 13,
        'count_text': '9 records are selected out of the 13 in the file.',
        'membership': ['ALFA2', 'R01', 'R02', 'R03', 'R04', 'R05', 'R06', 'R07',
                       'R08'],
        'directly_observed_membership': True,
        'reading': 'Direct membership includes ALFA2 (Serviced by BAY2), the four alpha variants, three beta variants and R08 aardvark; excludes CCC3 (MIKE7Q9), SHOP7Q9 (ZULU7Q9), ZOO and zz. Inclusive bound beta and case-insensitive lexical order.',
    },
    'cmp-text-ge': {
        'field': 'Serviced by:', 'operator': 'Greater or equal', 'value': 'beta',
        'selected': 7, 'total': 13,
        'count_text': '7 records are selected out of the 13 in the file.',
        'membership': ['MIKE7Q9', 'R05', 'R06', 'R07', 'R09', 'R10', 'ZULU7Q9'],
        'directly_observed_membership': True,
        'reading': 'Direct membership includes the bounds beta/BETA/Beta and lexical greater values CCC3 (MIKE7Q9), SHOP7Q9 (ZULU7Q9), ZOO and zz; excludes aardvark below beta. Inclusive case-insensitive bound.',
    },
    'cmp-text-range': {
        'field': 'Serviced by:', 'operator': 'From... to...', 'value': 'alpha',
        'value2': 'beta', 'selected': 8, 'total': 13,
        'count_text': '8 records are selected out of the 13 in the file.',
        'membership': ['ALFA2', 'R01', 'R02', 'R03', 'R04', 'R05', 'R06', 'R07'],
        'directly_observed_membership': True,
        'reading': 'Direct membership includes BAY2 (ALFA2) and all four alpha variants plus three beta variants; both bounds are inclusive and case-insensitive, and both endpoint groups are selected.',
    },
    'cmp-comments-ne': {
        'field': 'Comments', 'operator': 'Not equal', 'value': 'ONE',
        'selected': 12, 'total': 13,
        'count_text': '12 records are selected out of the 13 in the file.',
        'membership': ['ALFA2', 'MIKE7Q9', 'R02', 'R03', 'R04', 'R05', 'R06', 'R07',
                       'R08', 'R09', 'R10', 'ZULU7Q9'],
        'directly_observed_membership': True,
        'reading': 'Direct membership excludes only R01 (Comments ONE) and includes the three blank Comments rows ALFA2, MIKE7Q9 and ZULU7Q9: a blank value satisfies Not equal.',
    },
    'cmp-comments-ge': {
        'field': 'Comments', 'operator': 'Greater or equal', 'value': 'A',
        'selected': 10, 'total': 13,
        'count_text': '10 records are selected out of the 13 in the file.',
        'membership': ['R01', 'R02', 'R03', 'R04', 'R05', 'R06', 'R07', 'R08', 'R09',
                       'R10'],
        'directly_observed_membership': True,
        'reading': 'Direct membership is R01-R10 (Comments ONE-TEN) and excludes all three blank Comments rows: a blank compares below nonblank text.',
    },
    'cmp-mileage-eq': {
        'field': 'Mileage', 'operator': 'Equal', 'value': '10',
        'selected': 1, 'total': 13,
        'count_text': '1 records are selected out of the 13 in the file.',
        'membership': ['R04'],
        'value_display': ',  1.0',
        'directly_observed_membership': True,
        'reading': 'Direct membership is R04 only (stored Mileage "10"). The K-column Value control applies a numeric-looking display mask (typed 10 displays as ",  1.0") but still matches the stored raw string "10".',
    },
    'cmp-mileage-ne': {
        'field': 'Mileage', 'operator': 'Not equal', 'value': '10',
        'selected': 12, 'total': 13,
        'count_text': '12 records are selected out of the 13 in the file.',
        'membership': ['ALFA2', 'MIKE7Q9', 'R01', 'R02', 'R03', 'R05', 'R06', 'R07',
                       'R08', 'R09', 'R10', 'ZULU7Q9'],
        'value_display': ',  1.0',
        'directly_observed_membership': True,
        'reading': 'Direct membership is all 12 records except R04, including the three blank Mileage rows and R01 with stored "0".',
    },
    'cmp-mileage-le': {
        'field': 'Mileage', 'operator': 'Less or equal', 'value': '20',
        'selected': 10, 'total': 13,
        'count_text': '10 records are selected out of the 13 in the file.',
        'membership': ['ALFA2', 'MIKE7Q9', 'R01', 'R02', 'R04', 'R05', 'R06', 'R08',
                       'R10', 'ZULU7Q9'],
        'value_display': ',  2.0',
        'directly_observed_membership': True,
        'reading': 'Direct membership is blanks plus stored strings "0", "2", "10", "20", "100", "1000" and "11"; excludes "5", "9" and "200". This is string ordering where "100" and "1000" sort below "20" and blanks sort below nonblank; not numeric <= 20.',
    },
    'cmp-mileage-ge': {
        'field': 'Mileage', 'operator': 'Greater or equal', 'value': '10',
        'selected': 9, 'total': 13,
        'count_text': '9 records are selected out of the 13 in the file.',
        'membership': ['R02', 'R03', 'R04', 'R05', 'R06', 'R07', 'R08', 'R09', 'R10'],
        'value_display': ',  1.0',
        'directly_observed_membership': True,
        'reading': 'Direct membership excludes blanks and R01 "0" but includes "2", "5" and "9" plus "10","20","100","200","1000","11". String "2","5","9" > "10" at the first character; this is lexical comparison, not numeric >= 10 (which would select only R04,R05,R06,R07,R08,R10).',
    },
    'cmp-mileage-range': {
        'field': 'Mileage', 'operator': 'From... to...', 'value': '10',
        'value2': '20', 'selected': 6, 'total': 13,
        'count_text': '6 records are selected out of the 13 in the file.',
        'membership': ['R02', 'R04', 'R05', 'R06', 'R08', 'R10'],
        'value_display': ',  1.0', 'value2_display': ',  2.0',
        'directly_observed_membership': True,
        'reading': 'Direct membership matches raw strings between "10" and "20" inclusive: "2","10","20","100","1000","11". Both bounds are inclusive at the string level; numeric bounds would select only R04,R05,R10.',
    },
    'cmp-cost-ge': {
        'field': 'Cost', 'operator': 'Greater or equal', 'value': '10',
        'selected': 9, 'total': 13,
        'count_text': '9 records are selected out of the 13 in the file.',
        'membership': ['R02', 'R03', 'R04', 'R05', 'R06', 'R07', 'R08', 'R09', 'R10'],
        'value_display': '$    .10',
        'directly_observed_membership': True,
        'reading': 'Direct membership equals the lexical Mileage result: R02-R10, excluding blanks and R01 "0". Cost is a K column with a currency display mask; the comparison is still lexical on stored strings.',
    },
    'cmp-cost-range': {
        'field': 'Cost', 'operator': 'From... to...', 'value': '10',
        'value2': '20', 'selected': 6, 'total': 13,
        'count_text': '6 records are selected out of the 13 in the file.',
        'membership': ['R02', 'R04', 'R05', 'R06', 'R08', 'R10'],
        'value_display': '$    .10', 'value2_display': '$    .20',
        'directly_observed_membership': True,
        'reading': 'Direct membership matches the lexical Mileage range: raw strings "2","10","20","100","1000","11"; masked currency input does not switch to numeric comparison.',
    },
    'cmp-next-ge': {
        'field': 'Next Scheduled :', 'operator': 'Greater or equal', 'value': '10',
        'selected': 6, 'total': 13,
        'count_text': '6 records are selected out of the 13 in the file.',
        'membership': ['R04', 'R05', 'R06', 'R07', 'R08', 'R10'],
        'value_display': ',  1.0',
        'directly_observed_membership': True,
        'reading': 'Direct membership is stored numeric values 10,20,100,200,1000,11; excludes 0,2,5,9 and blanks. This N-column field compares numerically, unlike K-column masked Mileage and Cost.',
    },
    'cmp-next-range': {
        'field': 'Next Scheduled :', 'operator': 'From... to...', 'value': '10',
        'value2': '20', 'selected': 3, 'total': 13,
        'count_text': '3 records are selected out of the 13 in the file.',
        'membership': ['R04', 'R05', 'R10'],
        'value_display': ',  1.0', 'value2_display': ',  2.0',
        'directly_observed_membership': True,
        'reading': 'Direct membership is numeric 10,20,11 (R04,R05,R10) with both numeric bounds inclusive; excludes 100,200,1000 above and 0,2,5,9 and blanks below.',
    },
    'cmp-date-eq': {
        'field': 'Date', 'operator': 'Equal', 'value': '01022026',
        'selected': 1, 'total': 13,
        'count_text': '1 records are selected out of the 13 in the file.',
        'membership': ['R02'],
        'value_display': '01/02/2026',
        'directly_observed_membership': True,
        'reading': 'Direct membership is R02 only. The Date Value control displays typed digits under the MM/DD/YYYY mask.',
    },
    'cmp-date-ne': {
        'field': 'Date', 'operator': 'Not equal', 'value': '01022026',
        'selected': 12, 'total': 13,
        'count_text': '12 records are selected out of the 13 in the file.',
        'membership': ['ALFA2', 'MIKE7Q9', 'R01', 'R03', 'R04', 'R05', 'R06', 'R07',
                       'R08', 'R09', 'R10', 'ZULU7Q9'],
        'value_display': '01/02/2026',
        'directly_observed_membership': True,
        'reading': 'Direct membership is every record except R02, including the three blank Date rows.',
    },
    'cmp-date-le': {
        'field': 'Date', 'operator': 'Less or equal', 'value': '01022026',
        'selected': 7, 'total': 13,
        'count_text': '7 records are selected out of the 13 in the file.',
        'membership': ['ALFA2', 'MIKE7Q9', 'R01', 'R02', 'R05', 'R10', 'ZULU7Q9'],
        'value_display': '01/02/2026',
        'directly_observed_membership': True,
        'reading': 'Direct membership is the three blank rows plus stored strings 01012026 (R01), 01022026 (R02), 01012027 (R05) and 01012028 (R10). R05 and R10 are chronologically later than the bound but compare lower as raw MMDDYYYY strings; comparison is lexical on stored digits, not chronological date.',
    },
    'cmp-date-ge': {
        'field': 'Date', 'operator': 'Greater or equal', 'value': '01012027',
        'selected': 9, 'total': 13,
        'count_text': '9 records are selected out of the 13 in the file.',
        'membership': ['R02', 'R03', 'R04', 'R05', 'R06', 'R07', 'R08', 'R09', 'R10'],
        'value_display': '01/01/2027',
        'directly_observed_membership': True,
        'reading': 'Direct membership is R02-R10. R02 (01022026), R03 (11052026) and R04 (12312026) are chronologically before 2027 but raw strings compare greater than 01012027; comparison is lexical on stored MMDDYYYY digits, not chronological.',
    },
    'cmp-date-range': {
        'field': 'Date', 'operator': 'From... to...', 'value': '01012027',
        'value2': '12312027', 'selected': 9, 'total': 13,
        'count_text': '9 records are selected out of the 13 in the file.',
        'membership': ['R02', 'R03', 'R04', 'R05', 'R06', 'R07', 'R08', 'R09', 'R10'],
        'value_display': '01/01/2027', 'value2_display': '12/31/2027',
        'directly_observed_membership': True,
        'reading': 'Direct membership is R02-R10: raw string range between stored MMDDYYYY bounds inclusive. Chronological 2027 dates R05,R06,R07,R08,R09 (5 rows) would differ; raw lexical range includes 2026 rows with months 02,11,12 and 2028-01-01 R10.',
    },
    'cmp-date-equal-range': {
        'field': 'Date', 'operator': 'From... to...', 'value': '01022026',
        'value2': '01022026', 'selected': 1, 'total': 13,
        'count_text': '1 records are selected out of the 13 in the file.',
        'membership': ['R02'],
        'value_display': '01/02/2026', 'value2_display': '01/02/2026',
        'directly_observed_membership': True,
        'reading': 'Direct membership is R02 only for equal lower and upper bounds: both From...to... bounds are inclusive.',
    },
}

#: Interaction probe observations, read directly from the stopped session
#: screenshots. Filled from the native captures; no state beyond the captures is
#: inferred.
PROBE_OBSERVATIONS = {
    'probe-tab-from-to': {
        'field': 'Car', 'operator': 'From... to...',
        'sequence': ['Field list', 'Operators', 'Value1', 'Value2', 'OK', 'CLEAR'],
        'observed': 'From the Car field and From... to... operator, Tab moved from Operators to Value1, typed R01; Tab moved to Value2; typed R10; Tab moved focus to the OK button and the predicate line updated from "from R01 to" to "from R01 to R10"; a further Tab moved focus to CLEAR.',
        'predicate_update': 'The predicate line did not show the typed Value1 text while Value1 still had focus and did not show the typed Value2 text while Value2 still had focus; it updated when focus left each Value control.',
        'validation_message': None,
        'reading': 'Tab order in the Find dialog is Fields/Operators -> Value1 -> Value2 (only for From... to...) -> OK -> CLEAR. Predicate text is committed on leaving a Value control.',
    },
    'probe-tab-ge': {
        'field': 'Car', 'operator': 'Greater or equal',
        'sequence': ['Field list', 'Operators', 'Value1', 'OK', 'CLEAR'],
        'observed': 'With Greater or equal selected, Tab from Operators reached Value1; Tab from Value1 moved to OK; the next Tab moved to CLEAR. No second Value control was reachable for this single-bound operator.',
        'predicate_update': 'The predicate line showed "greater than or equal to" with an empty value.',
        'validation_message': None,
        'reading': 'Only From... to... exposes a second Value control in the Tab order.',
    },
    'probe-none-enter': {
        'field': 'Car', 'operator': 'None',
        'observed': 'With a field selected but operator None still marked, Enter in the Operators group dismissed the Find dialog and returned directly to the record view. No validation message and no Count message box appeared.',
        'validation_message': None,
        'reading': 'Enter with operator None closes the dialog without executing a predicate or showing a value validation error.',
    },
    'probe-from-blank-second': {
        'field': 'Car', 'operator': 'From... to...', 'value': 'R01', 'value2': '',
        'observed': 'With R01 in Value1, the second Value left blank and focus on Value2, Enter did not execute the Find. Filer showed the message "You must enter a value in the edit field." with an OK button.',
        'validation_message': 'You must enter a value in the edit field.',
        'reading': 'Both Value controls are required for From... to...; a blank upper bound is rejected with the edit-field validation message before any Find runs.',
    },
    'probe-mileage-letters': {
        'field': 'Mileage', 'operator': 'Greater or equal', 'typed': 'AB',
        'displayed': 'blank masked numeric value',
        'validation_message': 'You must enter a value in the edit field.',
        'observed': 'Typing AB into the Mileage Value control entered neither letter; the masked field stayed blank. Enter then showed "You must enter a value in the edit field."',
        'reading': 'The K-column numeric-looking Mileage mask rejects letters, leaving the value empty so submit fails validation.',
    },
    'probe-next-letters': {
        'field': 'Next Scheduled :', 'operator': 'Greater or equal', 'typed': 'AB12',
        'displayed': ',  1.2',
        'validation_message': None,
        'observed': 'Typing AB12 into the Next Scheduled : (kind N) Value control discarded A and B, kept digits 1 and 2 and displayed them masked as ",  1.2". Enter then executed the Find and returned to the record view without a validation message.',
        'reading': 'The kind N Next Scheduled : mask rejects letters and keeps digits with the same numeric-looking display mask; a nonblank numeric value passes validation.' ,
    },
}

#: Index-boundary observations, filled from the native saves and captures.
INDEX_OBSERVATIONS = {
    'membership-sort': {
        'summary': 'Explicit Sort on FTXT_A of the 16 unique membership keys T07,T02,T11,T05,T14,T01,T09,T12,T04,T15,T06,T03,T13,T08,T16,T10 saved 16 records with DATA sort ordinal [1], one group of 16 and all-sentinel routes.',
        'index_keys': ['T01', 'T02', 'T03', 'T04', 'T05', 'T06', 'T07', 'T08',
                       'T09', 'T10', 'T11', 'T12', 'T13', 'T14', 'T15', 'T16'],
        'index_record_ids': [21, 17, 27, 24, 19, 26, 16, 29, 22, 31, 18, 23, 28,
                             20, 25, 30],
        'physical_keys_by_id': {'16': 'T07', '17': 'T02', '18': 'T11', '19': 'T05',
                                '20': 'T14', '21': 'T01', '22': 'T09', '23': 'T12',
                                '24': 'T04', '25': 'T15', '26': 'T06', '27': 'T03',
                                '28': 'T13', '29': 'T08', '30': 'T16', '31': 'T10'},
        'reading': 'Sort reorders the index keys while preserving each record ID and physical row; display/navigation order follows the sorted index, distinct from record identity and membership.',
    },
    'sort-prefix-long': {
        'keys': 'ABCDEFGHIJKL00-ABCDEFGHIJKL41 (14 bytes, shared 12-byte prefix)',
        'saved_groups': [20, 22, 0, 0],
        'finite_route_hex': '41424344454647484901',
        'expected_index_prefix_hex': '41424344454647484901',
        'matched_index_prefix': True,
        'reading': 'The native finite route is the first nine bytes ABCDEFGHI followed by separator 01, not ten literal key bytes. The remaining key bytes beyond byte 9 (JKL...) do not enter the ten-byte route; shared reader index_prefix matches and accepts the save.'},
    'sort-prefix-long-split': {
        'keys': 'SHAREDPREA00-SHAREDPREE41 (12 bytes, shared 9-byte prefix SHAREDPRE)',
        'saved_groups': [20, 22, 0, 0],
        'finite_route_hex': '53484152454450524501',
        'expected_index_prefix_hex': '53484152454450524501',
        'matched_index_prefix': True,
        'reading': 'Keys differ at byte 10 (A-E) after the shared nine-byte prefix, but the native route is SHAREDPRE + 01 and contains no tenth key byte. The shared reader index_prefix matches and accepts the save.',
    },
    'ids-230-add10': {
        'input_records': 230,
        'input_max_id': 245,
        'saved_records': 240,
        'saved_min_id': 16,
        'saved_max_id': 255,
        'all_ids_16_255_present': True,
        'added_keys_by_id': {'246': 'N01', '247': 'N02', '248': 'N03', '249': 'N04',
                             '250': 'N05', '251': 'N06', '252': 'N07', '253': 'N08',
                             '254': 'N09', '255': 'N10'},
        'saved_groups': [41, 41, 41, 41, 41, 35, 0, 0],
        'saved_data_pages': [6, 8],
        'saved_index_pages': [7, 9],
        'saved_next_id_token': '00272',
        'candidate_next_id_token': '00246',
        'reading': 'Native Filer opened a 230-record candidate with IDs through 245 and added ten records through ID 255, saving all 240 live one-byte identifiers contiguously. The next-ID token changed from 00246 to 00272; the counter rule after these adds is not traced.',
    },
}

#: Find observation basis.
FIND_OBSERVATION_BASIS = (
    'Each Find trial recorded the native Count message box and then enumerated '
    'the selected records with keyboard-only Ctrl+First, Ctrl+Next, Ctrl+Previous, '
    'and Ctrl+Last captures on the CARMAINT or membership-16 fixture; the unique '
    'captured Car/key identifiers establish membership directly, separate from '
    'the candidate display order and count. The 2026-12-18 follow-up trials '
    'membership-backward-unsorted and membership-backward-sorted additionally '
    'captured Ctrl+First followed by Ctrl+Previous, then Ctrl+Last followed by '
    'ten Ctrl+Previous presses through the complete eight-record selected set and '
    'three further presses beyond the first selected record, so lower-bound '
    'saturation was observed directly and not inferred from forward symmetry. '
    'Saved bytes were compared by SHA-256; the internal comparison routine itself '
    'was not traced.')

#: The published documentary captures, filled after register_images.py selects
#: the representative images.
CAPTURES = [
    {'id': 'ui.filer.fr01f-membership-count',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-count.png',
     'trial': 'membership-pilot',
     'demonstrates': 'Find count message 8 of 16 for FTXT_A Greater or equal T09 on the synthetic 16-record QRECORD fixture'},
    {'id': 'ui.filer.fr01f-membership-first',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-first.png',
     'trial': 'membership-pilot',
     'demonstrates': 'Ctrl+First selected record T11 after the unsorted Find'},
    {'id': 'ui.filer.fr01f-membership-last',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-last.png',
     'trial': 'membership-pilot',
     'demonstrates': 'Ctrl+Last selected record T10 after the unsorted Find'},
    {'id': 'ui.filer.fr01f-membership-sorted-first',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-sorted-first.png',
     'trial': 'membership-sorted-find',
     'demonstrates': 'Ctrl+First selected record T09 on the natively sorted 16-record save with the same Find'},
    {'id': 'ui.filer.fr01f-membership-backward-lower-bound',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-backward-lower-bound.png',
     'trial': 'membership-backward-unsorted',
     'demonstrates': 'After Ctrl+Last T10 and eight Ctrl+Previous presses from the complete unsorted selected set, the current record stayed at the first selected record T11'},
    {'id': 'ui.filer.fr01f-membership-sorted-backward-lower-bound',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-membership-sorted-backward-lower-bound.png',
     'trial': 'membership-backward-sorted',
     'demonstrates': 'After Ctrl+Last T16 and eight Ctrl+Previous presses from the complete natively sorted selected set, the current record stayed at the first selected record T09'},
    {'id': 'ui.filer.fr01f-compare-text-range',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-compare-text-range.png',
     'trial': 'cmp-text-range',
     'demonstrates': 'Find count 8 of 13 for Serviced by: From alpha to beta on the CARMAINT comparison save'},
    {'id': 'ui.filer.fr01f-compare-mileage-ge',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-compare-mileage-ge.png',
     'trial': 'cmp-mileage-ge',
     'demonstrates': 'Find count 9 of 13 for Mileage Greater or equal 10, showing lexical comparison of masked K-column strings'},
    {'id': 'ui.filer.fr01f-compare-next-ge',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-compare-next-ge.png',
     'trial': 'cmp-next-ge',
     'demonstrates': 'Find count 6 of 13 for Next Scheduled : (kind N) Greater or equal 10, showing numeric comparison'},
    {'id': 'ui.filer.fr01f-compare-date-range',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-compare-date-range.png',
     'trial': 'cmp-date-range',
     'demonstrates': 'Find dialog with Date From 01012027 to 12312027 masked as 01/01/2027 and 12/31/2027; trial count 9 of 13'},
    {'id': 'ui.filer.fr01f-probe-range-tab',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-probe-range-tab.png',
     'trial': 'probe-tab-from-to',
     'demonstrates': 'Tab from the second Value reached OK and the predicate line updated to from R01 to R10'},
    {'id': 'ui.filer.fr01f-probe-blank-second',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-probe-blank-second.png',
     'trial': 'probe-from-blank-second',
     'demonstrates': 'Blank second range Value rejected with You must enter a value in the edit field.'},
    {'id': 'ui.filer.fr01f-probe-letter-mask',
     'path': 'website/src/assets/reference/format-fr01f/ui.filer.fr01f-probe-letter-mask.png',
     'trial': 'probe-next-letters',
     'demonstrates': 'Next Scheduled : Value typed AB12 keeps digits and displays them masked as 1.2'},
]

#: Sessions that reached launch and then ended without a completed stable
#: trial summary. Their guest time is unknown, not zero.
FAILED_ATTEMPTS = [
    {'trial': 'cmp-next-ge (orphaned first attempt)',
     'kind': 'find',
     'reason': 'host shell stopped while the emulator child was still alive; guest shut down separately and reservation released',
     'ownership': 'verified shutdown; released in registry',
     'guest_time_ms': None, 'guest_time_note': 'unknown, not zero'},
]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def route_for(key_values):
    if not key_values:
        return None
    raw = ''.join(str(item) for item in key_values).encode('ascii', 'replace')
    return (raw[:9] + b'\x01').ljust(10, b'\x00').hex()


def trial_entry(name, data):
    saved_path = PRIVATE / 'native' / 'saved' / name / 'QRECORD.FIL'
    if saved_path.is_file():
        try:
            summary = structure.summary(saved_path.read_bytes())
        except Exception:
            summary = data.get('receipt_structure') or {}
    else:
        summary = data.get('receipt_structure') or {}
    descriptor = summary.get('data_table') or {}
    groups = summary.get('group_ranges') or {}
    routes = {}
    route_matches = {}
    for key, group in groups.items():
        if not group.get('tuples'):
            continue
        if group.get('sentinel'):
            routes[key] = 'sentinel'
            continue
        routes[key] = group['routing_hex']
        expected = route_for(group.get('last_key'))
        route_matches[key] = bool(expected and expected == group['routing_hex'])
    ids = summary.get('index_order_ids') or []
    keys = summary.get('index_order_keys') or []
    compact_keys = [item[0] if len(item) == 1 else item for item in keys]
    entry = {
        'trial': name,
        'kind': data.get('kind'),
        'candidate': data.get('candidate'),
        'candidate_sha256': data.get('candidate_sha256'),
        'records': descriptor.get('count'),
        'data_sort_ordinals': descriptor.get('sort_ordinals'),
        'index_pages': summary.get('index_pages'),
        'data_pages': summary.get('data_pages'),
        'group_occupancy': [group['tuples'] for group in groups.values()],
        'routes': routes,
        'routes_match_ten_byte_prefix': route_matches,
        'size': data.get('saved', {}).get('size'),
        'sha256': data.get('saved', {}).get('sha256'),
        'saved_equal_to_candidate': data.get('saved', {}).get('equal_to_candidate'),
        'next_id_token': summary.get('next_id_token'),
        'window': 'visible',
        'ownership': data.get('ownership'),
        'emulated_guest_ms': data.get('emulated_guest_ms'),
        'structure_error': data.get('structure_error'),
    }
    if ids:
        if len(ids) <= 45:
            entry['index_order_ids'] = ids
        else:
            entry['index_order_ids_sample'] = {'first': ids[:10], 'last': ids[-10:]}
    if compact_keys:
        if len(compact_keys) <= 45:
            entry['index_order_keys'] = compact_keys
        else:
            entry['index_order_keys_sample'] = {
                'first': compact_keys[:5], 'last': compact_keys[-5:]}
    return entry


def main():
    trials_dir = PRIVATE / 'native' / 'trials'
    entries = []
    for path in sorted(trials_dir.glob('*.json')):
        entries.append(trial_entry(path.stem, json.loads(path.read_text(encoding='utf-8'))))
    by_name = {entry['trial']: entry for entry in entries}
    measured_ms = sum(entry['emulated_guest_ms'] or 0 for entry in entries)
    measured_count = sum(1 for entry in entries if entry['emulated_guest_ms'] is not None)
    for name, observation in FIND_OBSERVATIONS.items():
        if name in by_name:
            by_name[name]['find_observation'] = observation
    for name, observation in PROBE_OBSERVATIONS.items():
        if name in by_name:
            by_name[name]['probe_observation'] = observation
    for name, observation in INDEX_OBSERVATIONS.items():
        if name in by_name:
            by_name[name]['index_observation'] = observation
    record = {
        'schema_version': 1,
        'campaign': 'format-fr01f-filer-selected-records',
        'as_of': '2026-12-18',
        'branch': 'freebuff/format-fr01f-filer-selected-records',
        'base_commit': '2326e1c4dda4b4a53e35357f8ba13fd50501479d',
        'follow_up': {
            'date': '2026-12-18',
            'trigger': 'independent review of PR #333 requested direct native evidence for backward saturation at the first selected record',
            'scope': 'dedicated backward selected-set navigation and lower-bound saturation on the unsorted and natively sorted 16-record membership fixtures',
            'trials': ['membership-backward-unsorted', 'membership-backward-sorted'],
            'base_reuse': 'retained reusable baseline fr01f-mouse-ready-20261217 copied to a disposable working base; image SHA-256 53ff39c492b8929c2b1b163704190a27533bf0c4a5d20f74dff7af7b33b43eb2 and config SHA-256 39f83906156d7aabc1cbabfaf0769788dbbc3da5fa069edfd2ee798898b35d47 verified; no preflight rebuild',
            'main_integration': 'merged origin/main 692de8d (PR #331 laboratory lifecycle guidance) before the follow-up trials; disposable working copies reclaimed after evidence extraction under docs/lab-lifecycle-management.md',
            'unrelated_trials_rerun': False,
            'accounting_delta': {
                'completed_trials': 2,
                'measured_sessions_ms': 338642,
                'recorded_launches': 2,
                'published_captures': 2,
            },
        },
        'purpose': 'Enumerate selected Find membership directly, measure typed text/numeric/date comparison semantics, qualify Find interaction conventions and long-prefix, high-ID and stale-tail index boundaries',
        'reuse': {
            'base': 'fresh FR-01F mouse-ready campaign base built from the sealed DeskMate 3.05 host baseline, reused read-only by every trial',
            'interaction': 'DIALOG-INPUT-001 and FR-01E qualified keyboard-only Records -> Find, Count and Sort sequences and visible session runner',
            'copy': 'shared guarded FC.EXE DOS copy helper',
            'preflight': 'MDIAG plus resident MOUSE.COM and INT 33h advancing-tick check before Filer',
            'interaction_requalification_performed': False,
        },
        'environment': {
            'application': 'Tandy DeskMate Filer / Form Setup 3.05',
            'desktop': 'DeskMate 3.05.00',
            'guest_os': 'MS-DOS 5.00',
            'emulator': '86Box automation build',
            'window': 'visible',
            'host_os': 'Windows laboratory host',
            'mouse_driver': 'Logitech Mouse Driver V6.00 PS/2',
        },
        'trials': entries,
        'find_observation_basis': FIND_OBSERVATION_BASIS,
        'failed_attempts': FAILED_ATTEMPTS,
        'accounting': {
            'completed_trials': len(entries),
            'successful_sessions': len(entries),
            'measured_sessions': measured_count,
            'measured_sessions_ms': measured_ms,
            'failed_sessions': len(FAILED_ATTEMPTS),
            'failed_sessions_guest_ms': None,
            'failed_sessions_guest_time': 'unknown, not zero',
            'recorded_launches': len(entries) + len(FAILED_ATTEMPTS),
            'recorded_guest_ms': measured_ms,
            'prelaunch_conflicts': [
                {'reason': 'early attempts encountered the port or global laboratory concurrency limit held by other campaigns before launch; the campaign moved to port 8899 and ran sequentially',
                 'counted_as_launch': False}
            ],
            'reservations_held': 0,
            'unrelated_uncertain_reservation_untouched': True,
        },
        'reusable_baseline': {
            'id': 'fr01f-mouse-ready-20261217',
            'classification': 'reusable qualified mouse-ready research baseline',
            'retention': 'retain across campaign cleanup and storage review; do not delete merely because the producing campaign completed',
            'public_locator': 'C:/DeskMateLab/baselines/fr01f-mouse-ready-20261217 (private laboratory storage)',
            'image_sha256': '53ff39c492b8929c2b1b163704190a27533bf0c4a5d20f74dff7af7b33b43eb2',
            'config_sha256': '39f83906156d7aabc1cbabfaf0769788dbbc3da5fa069edfd2ee798898b35d47',
            'sealed_parent': {'id': 'applib-001-host-desk305-20261128', 'image_sha256': 'cd530f8f9cbb7fd550d5af69632bdb0480d5eca0a5426c654bcb58d40cb32e41'},
            'diagnostic_sha256': 'b79d1f1379cdde704c2b00c8ca51a837e836476313d0c9969794207c6bbf6066',
            'mouse_driver': 'Logitech Mouse Driver V6.00 PS/2 resident from C:\\DOS\\MOUSE.COM; cold-boot INT 33h ticks advanced (2 ticks over 120 emulated ms)',
            'provenance': 'built by experiments/fr01f-filer-selected-comparisons/preflight.py from the sealed DeskMate 3.05 host baseline; patched clone added ECHO MOUSE to AUTOEXEC.BAT and installed digest-checked MDIAG.COM; cold-boot verification passed 2026-12-17',
            'reconstruction': 'run preflight.py against the sealed baseline on a disposable clone, or copy the registered baseline and remove baseline-manifest.json before use as a mutable working machine',
        },
        'tooling_observations': {
            'port_allocation_contention': 'The campaign shared the laboratory global concurrency limit of 3 with an active campaign and a stale uncertain reservation from DIALOG-INPUT-001. An early 14-trial batch exited in 3-5 seconds per trial before launch, and a second worker had four prelaunch refusals; moving to loopback port 8899 and running trials sequentially avoided contention. Those prelaunch refusals produced no receipts and are not counted as launches.',
            'orphaned_emulator_recovery': 'One early cmp-next-ge attempt left an 86Box child alive when its host shell stopped. The process was identified, shut down through the verified ownership path and the reservation was released; guest time for that attempt is unknown, not zero.',
            'follow_up': 'A laboratory tooling improvement should add clearer port-allocation and prelaunch-refusal diagnostics and a bounded orphaned-emulator check; no controller redesign was attempted in this campaign.',
        },
        'publication': {
            'fixtures': 'tests/fixtures/application-generated/filer/qrecord-*-20261217.fil and tests/fixtures/example-derived/filer/carmaint-fr01f-comparison-13-20261217.fil',
            'manifest': 'tests/fixtures/application-generated/manifest.json and tests/fixtures/example-derived/manifest.json',
            'captures': 'website/src/assets/reference/format-fr01f/',
            'capture_manifest': 'website/reference-images.json',
            'observations': CAPTURES,
            'grant': 'standing synthetic-research and documentary-image permissions; no commercial media and no personal data',
        },
    }
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('wrote', OUT.name, 'trials', len(entries), 'measured_ms', measured_ms)


if __name__ == '__main__':
    main()
