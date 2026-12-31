"""Unit tests for discussion_slack.py.

Run with: python -m pytest .github/jobs/discussion_slack
"""

import json
import stat
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import discussion_slack as ds  # noqa: E402

MT = ds.MOUNTAIN

# Weekdays of the week of Monday Dec 7 2026 (MST) and Monday Jul 6 2026 (MDT)
WINTER_MONDAY = date(2026, 12, 7)
SUMMER_MONDAY = date(2026, 7, 6)


def weekday_assignments(first, weeks=4, holidays=()):
    """Return assignments for every weekday, except holidays."""
    names = ['Mon Person', 'Tue Person', 'Wed Person', 'Thu Person',
             'Fri Person']
    assignments = {}
    for offset in range(-7, weeks * 7):
        day = first + timedelta(days=offset)
        if day.weekday() < 5 and day not in holidays:
            assignments[day] = [names[day.weekday()]]
    return assignments


def mountain(day, hour, minute=0):
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=MT)


# --------------------------------------------------------------------------
# Response windows
# --------------------------------------------------------------------------

# (days after Monday, hour, minute, expected due weekday name)
WINDOW_CASES = [
    (-1, 16, 59, 'Monday'),     # Sunday before 5pm
    (-1, 17, 0, 'Tuesday'),     # Sunday at 5pm
    (0, 16, 59, 'Tuesday'),
    (0, 17, 0, 'Wednesday'),
    (1, 16, 59, 'Wednesday'),
    (1, 17, 0, 'Thursday'),
    (2, 16, 59, 'Thursday'),
    (2, 17, 0, 'Friday'),
    (3, 16, 59, 'Friday'),
    (3, 17, 0, 'Monday'),       # Thursday at 5pm
    (4, 10, 0, 'Monday'),       # Friday daytime
    (4, 17, 0, 'Monday'),
    (5, 12, 0, 'Monday'),       # Saturday
    (6, 16, 59, 'Monday'),      # Sunday before 5pm
    (6, 17, 0, 'Tuesday'),
]


@pytest.mark.parametrize('monday', [WINTER_MONDAY, SUMMER_MONDAY])
@pytest.mark.parametrize('offset, hour, minute, expected', WINDOW_CASES)
def test_due_date_windows(monday, offset, hour, minute, expected):
    assignments = weekday_assignments(monday)
    posted = mountain(monday + timedelta(days=offset), hour, minute)
    due = ds.due_date(posted.astimezone(timezone.utc), assignments)
    assert due.strftime('%A') == expected
    assert due > posted.date()
    assert (due - posted.date()).days <= 4


def test_due_date_evening_utc_rollover():
    # 6pm MST on Monday is 01:00 UTC on Tuesday; it is still due Wednesday.
    posted = datetime(2026, 12, 8, 1, 0, tzinfo=timezone.utc)
    due = ds.due_date(posted, weekday_assignments(WINTER_MONDAY))
    assert due == date(2026, 12, 9)


def test_due_date_holiday_monday():
    holiday = WINTER_MONDAY + timedelta(days=7)
    assignments = weekday_assignments(WINTER_MONDAY, holidays={holiday})
    tuesday = holiday + timedelta(days=1)
    for posted in (mountain(WINTER_MONDAY + timedelta(days=3), 17),
                   mountain(WINTER_MONDAY + timedelta(days=6), 16),
                   mountain(holiday, 16, 59)):
        assert ds.due_date(posted, assignments) == tuesday
    assert ds.due_date(mountain(holiday, 17), assignments) == (
        tuesday + timedelta(days=1))


def test_due_date_none_without_assignments():
    assert ds.due_date(mountain(WINTER_MONDAY, 9), {}) is None


def test_format_time():
    moment = datetime(2026, 12, 8, 23, 59, tzinfo=timezone.utc)
    assert ds.format_time(moment) == 'Tue Dec 8 4:59pm MST'
    assert ds.format_day(date(2026, 7, 6)) == 'Mon Jul 6'


# --------------------------------------------------------------------------
# Calendar
# --------------------------------------------------------------------------

ICS = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//test//EN
BEGIN:VEVENT
UID:wed-series@test
DTSTART;VALUE=DATE:20261202
DTEND;VALUE=DATE:20261203
RRULE:FREQ=WEEKLY;BYDAY=WE
EXDATE;VALUE=DATE:20261216
SUMMARY:METplus Support: First4 Last4
END:VEVENT
BEGIN:VEVENT
UID:wed-series@test
RECURRENCE-ID;VALUE=DATE:20261209
DTSTART;VALUE=DATE:20261209
DTEND;VALUE=DATE:20261210
SUMMARY:METplus Support: Someone Else
END:VEVENT
BEGIN:VEVENT
UID:wed-series@test
RECURRENCE-ID;VALUE=DATE:20261223
DTSTART;VALUE=DATE:20261223
DTEND;VALUE=DATE:20261224
STATUS:CANCELLED
SUMMARY:METplus Support: First4 Last4
END:VEVENT
BEGIN:VEVENT
UID:thu-series@test
DTSTART;VALUE=DATE:20261203
DTEND;VALUE=DATE:20261204
RRULE:FREQ=WEEKLY;BYDAY=TH
SUMMARY:METplus Support: Thursday Person
END:VEVENT
BEGIN:VEVENT
UID:extra@test
DTSTART;VALUE=DATE:20261217
DTEND;VALUE=DATE:20261218
SUMMARY:METplus Support: Thursday Person
END:VEVENT
BEGIN:VEVENT
UID:other@test
DTSTART;VALUE=DATE:20261209
DTEND;VALUE=DATE:20261210
SUMMARY:METplus team meeting
END:VEVENT
BEGIN:VEVENT
UID:trip@test
DTSTART;VALUE=DATE:20261228
DTEND;VALUE=DATE:20261230
SUMMARY:METplus Support: Two Day Person
END:VEVENT
END:VCALENDAR
"""


def test_parse_assignments_recurring_with_changes():
    assignments = ds.parse_assignments(
        ICS.replace('\n', '\r\n').encode(), date(2026, 12, 1),
        date(2026, 12, 31))
    assert assignments[date(2026, 12, 2)] == ['First4 Last4']
    # Occurrence edited to another person
    assert assignments[date(2026, 12, 9)] == ['Someone Else']
    # Occurrence deleted with EXDATE
    assert date(2026, 12, 16) not in assignments
    # Occurrence cancelled with RECURRENCE-ID
    assert date(2026, 12, 23) not in assignments
    assert assignments[date(2026, 12, 30)] == ['First4 Last4']
    # Weekly series, with a duplicate single event on the same day ignored
    assert assignments[date(2026, 12, 17)] == ['Thursday Person']
    assert assignments[date(2026, 12, 24)] == ['Thursday Person']
    # A two-day all-day event covers both days
    assert assignments[date(2026, 12, 28)] == ['Two Day Person']
    assert assignments[date(2026, 12, 29)] == ['Two Day Person']
    # Events that are not support assignments are ignored, and nothing
    # outside the requested range is returned
    assert all(date(2026, 12, 1) <= day <= date(2026, 12, 31)
               for day in assignments)


def test_ucar_holidays():
    assert sorted(ds.ucar_holidays(date(2026, 1, 1), date(2026, 12, 31))) == [
        date(2026, 1, 1), date(2026, 1, 19), date(2026, 2, 16),
        date(2026, 5, 25), date(2026, 6, 19),
        date(2026, 7, 3),    # July 4 is a Saturday
        date(2026, 9, 7), date(2026, 11, 26), date(2026, 11, 27),
        date(2026, 12, 25)]
    assert sorted(ds.ucar_holidays(date(2027, 1, 1), date(2027, 12, 31))) == [
        date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15),
        date(2027, 5, 31),
        date(2027, 6, 18),   # June 19 is a Saturday
        date(2027, 7, 5),    # July 4 is a Sunday
        date(2027, 9, 6), date(2027, 11, 25), date(2027, 11, 26),
        date(2027, 12, 24),  # December 25 is a Saturday
        # New Year's Day 2028 is a Saturday, so it is observed in 2027
        date(2027, 12, 31)]
    assert ds.ucar_holidays(date(2026, 12, 26), date(2027, 1, 17)) == {
        date(2027, 1, 1)}


FULL_NAMES = {'First1 Last1', 'First4 Last4', 'First2 Last2',
              'Shared Last', 'Shared Middle Other', 'First3 Last3'}


# Titles in the forms used on the METplus team calendar, with placeholder names
@pytest.mark.parametrize('text, name', [
    ('First1 Last1', 'First1 Last1'),
    ('First2 for First1 Last1', 'First2 Last2'),
    ('First2 L. for First1 Last1', 'First2 Last2'),
    ('First2 L (swap with First1)', 'First2 Last2'),
    ('First1 sub for First2', 'First1 Last1'),
    ('First1 L (covering for Shared Last)', 'First1 Last1'),
    ('Shared MO (for First1 Last1)', 'Shared Middle Other'),
    ('Shared MO for First2 L.', 'Shared Middle Other'),
    ('Shared Middle Other (sub for First3 Last3)', 'Shared Middle Other'),
    ('Shared L. (covering for First2 Last2)', 'Shared Last'),
    ('Shared L', 'Shared Last'),
    ('First3 sub for First2', 'First3 Last3'),
    ('First2 Last2 for Shared MO', 'First2 Last2'),
    # A name that could be more than one person is left as written
    ('Shared for First1', 'Shared'),
    # A name not used elsewhere on the calendar is left as written
    ('First6 Last6', 'First6 Last6'),
    ('Unknown for First1', 'Unknown'),
])
def test_assignee_name(text, name):
    assert ds.assignee_name(text, FULL_NAMES) == name


def test_parse_assignments_holidays_and_cover():
    ics = '\n'.join([
        'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//test//EN',
        'BEGIN:VEVENT', 'UID:fri@test', 'DTSTART;VALUE=DATE:20261218',
        'DTEND;VALUE=DATE:20261219', 'RRULE:FREQ=WEEKLY',
        'SUMMARY:METplus Support: First5 Last5', 'END:VEVENT',
        'BEGIN:VEVENT', 'UID:fri@test', 'RECURRENCE-ID;VALUE=DATE:20270108',
        'DTSTART;VALUE=DATE:20270108', 'DTEND;VALUE=DATE:20270109',
        'SUMMARY:METplus Support: First1 for First5', 'END:VEVENT',
        'BEGIN:VEVENT', 'UID:mon@test', 'DTSTART;VALUE=DATE:20250106',
        'DTEND;VALUE=DATE:20250107',
        'SUMMARY:METplus Support: First1 Last1', 'END:VEVENT',
        'END:VCALENDAR', ''])
    assignments = ds.parse_assignments(ics.encode(), date(2026, 12, 18),
                                       date(2027, 1, 15))
    assert assignments == {
        date(2026, 12, 18): ['First5 Last5'],
        # December 25 and January 1 are UCAR holidays
        date(2027, 1, 8): ['First1 Last1'],
        date(2027, 1, 15): ['First5 Last5'],
    }


def test_read_assignments_from_file(tmp_path, monkeypatch):
    path = tmp_path / 'calendar.ics'
    path.write_text(ICS)
    monkeypatch.setenv('METPLUS_SUPPORT_CALENDAR_ICS_FILE', str(path))
    assignments = ds.read_assignments(date(2026, 12, 2), date(2026, 12, 2))
    assert assignments == {date(2026, 12, 2): ['First4 Last4']}


def test_read_assignments_unconfigured(monkeypatch):
    monkeypatch.delenv('METPLUS_SUPPORT_CALENDAR_ICS_FILE', raising=False)
    monkeypatch.delenv('METPLUS_SUPPORT_CALENDAR_ICS_URL', raising=False)
    assert ds.read_assignments(date(2026, 12, 2), date(2026, 12, 9)) == {}


# --------------------------------------------------------------------------
# Discussion state
# --------------------------------------------------------------------------

def post(when, association='NONE', **kwargs):
    return dict(createdAt=when, authorAssociation=association, **kwargs)


def make_discussion(comments=(), **kwargs):
    discussion = {
        'number': 101, 'title': 'Grid-Stat <question> | help',
        'url': 'https://github.com/dtcenter/METplus/discussions/101',
        'body': 'How do I set the mask?', 'createdAt': '2026-12-07T16:00:00Z',
        'closed': False, 'isAnswered': False,
        'category': {'name': 'Configuration'}, 'author': {'login': 'user1'},
        'authorAssociation': 'NONE', 'comments': {'nodes': list(comments)},
    }
    discussion.update(kwargs)
    return discussion


@pytest.mark.parametrize('association, expected', [
    ('OWNER', True), ('MEMBER', True), ('COLLABORATOR', True),
    ('member', True), ('CONTRIBUTOR', False), ('FIRST_TIMER', False),
    ('NONE', False), (None, False)])
def test_is_team(association, expected):
    assert ds.is_team(association) is expected


def test_is_team_by_login(monkeypatch):
    monkeypatch.setenv('TEAM_LOGINS', '["StaffOne", "staff2"]')
    # dtcenter memberships are private, so team members are often reported
    # as CONTRIBUTOR or NONE and are recognized by login instead
    assert ds.is_team('CONTRIBUTOR', 'staffone') is True
    assert ds.is_team('NONE', 'Staff2') is True
    assert ds.is_team('NONE', 'someone') is False
    assert ds.is_team('NONE', None) is False
    assert ds.is_team('MEMBER', 'someone') is True


@pytest.mark.parametrize('value', ['', 'not json', '{"a": 1}'])
def test_team_logins_invalid_or_unset(monkeypatch, value):
    monkeypatch.setenv('TEAM_LOGINS', value)
    assert ds.team_logins() == frozenset()
    assert ds.is_team('NONE', 'staffone') is False


@pytest.mark.parametrize('category, expected', [
    ('Announcements', True), ('Release Acceptance Testing', True),
    ('Polls', True), ('Configuration', False), ('Incoming', False),
    (None, False)])
def test_skip_category(category, expected):
    assert ds.skip_category(category) is expected


def test_latest_post_includes_replies():
    reply = post('2026-12-09T00:00:00Z', 'MEMBER')
    comment = post('2026-12-08T00:00:00Z', replies={'nodes': [reply]})
    later = post('2026-12-08T12:00:00Z', replies={'nodes': []})
    discussion = make_discussion([comment, later])
    assert ds.latest_post(discussion) is reply
    assert not ds.waiting_on_team(discussion)


def test_waiting_on_team():
    assert ds.waiting_on_team(make_discussion())
    assert not ds.waiting_on_team(make_discussion(closed=True))
    assert not ds.waiting_on_team(make_discussion(isAnswered=True))
    assert not ds.waiting_on_team(
        make_discussion(category={'name': 'Polls'}))
    assert not ds.waiting_on_team(make_discussion(
        [post('2026-12-08T00:00:00Z', 'MEMBER', replies={'nodes': []})]))
    # A follow-up from the user after the team replied
    assert ds.waiting_on_team(make_discussion([
        post('2026-12-08T00:00:00Z', 'MEMBER', replies={'nodes': [
            post('2026-12-08T06:00:00Z', 'NONE')]})]))


def test_waiting_on_team_listed_login(monkeypatch):
    monkeypatch.setenv('TEAM_LOGINS', '["staff"]')
    reply = make_discussion([post('2026-12-08T00:00:00Z', 'CONTRIBUTOR',
                                  author={'login': 'staff'},
                                  replies={'nodes': []})])
    assert not ds.waiting_on_team(reply)
    monkeypatch.delenv('TEAM_LOGINS')
    assert ds.waiting_on_team(reply)


def test_reminder_for():
    assignments = weekday_assignments(WINTER_MONDAY)
    oldest = mountain(WINTER_MONDAY, 0) - timedelta(days=90)
    # Posted Monday 9am MST, due Tuesday Dec 8
    discussion = make_discussion()
    assert ds.reminder_for(discussion, assignments, date(2026, 12, 7),
                           oldest) is None
    due, latest = ds.reminder_for(discussion, assignments,
                                  date(2026, 12, 8), oldest)
    assert due == date(2026, 12, 8) and latest is discussion
    assert ds.reminder_for(discussion, assignments, date(2026, 12, 10),
                           oldest)[0] == date(2026, 12, 8)
    # A new follow-up from the user starts a new due date
    follow_up = make_discussion([post(
        '2026-12-08T01:00:00Z', 'MEMBER', replies={'nodes': [
            post('2026-12-10T18:00:00Z', 'NONE')]})])
    assert ds.reminder_for(follow_up, assignments, date(2026, 12, 10),
                           oldest) is None
    assert ds.reminder_for(follow_up, assignments, date(2026, 12, 11),
                           oldest)[0] == date(2026, 12, 11)
    # Too old to remind about
    assert ds.reminder_for(discussion, assignments, date(2026, 12, 8),
                           mountain(date(2026, 12, 8), 0)) is None


def test_already_reminded():
    today = date(2026, 12, 8)
    reminder = {'metadata': {'event_type': ds.REMINDER_EVENT,
                             'event_payload': {'number': 1,
                                               'date': '2026-12-08'}}}
    yesterday = {'metadata': {'event_type': ds.REMINDER_EVENT,
                              'event_payload': {'number': 1,
                                                'date': '2026-12-07'}}}
    assert ds.already_reminded([{'text': 'x'}, reminder], today)
    assert not ds.already_reminded([{'text': 'x'}, yesterday], today)


# --------------------------------------------------------------------------
# Slack
# --------------------------------------------------------------------------

MEMBERS = [
    {'id': 'U1', 'real_name': 'First4 Last4',
     'profile': {'display_name': 'first4'}},
    {'id': 'U2', 'real_name': 'Pat Smith', 'profile': {}},
    {'id': 'U3', 'real_name': 'Pat Smith', 'profile': {}},
    {'id': 'U4', 'real_name': 'Gone Person', 'deleted': True, 'profile': {}},
    {'id': 'B1', 'real_name': 'Bot Person', 'is_bot': True, 'profile': {}},
]


class FakeSlack(ds.Slack):
    """Slack client that records calls instead of making them."""

    def __init__(self, thread=None, replies=(), members=MEMBERS):
        super().__init__('xoxb-test', 'C123')
        self.thread = thread
        self._replies = list(replies)
        self._members = list(members)
        self.posts = []
        self.updates = []

    def post(self, text, thread_ts=None, metadata=None, mrkdwn=True,
             attachments=None):
        self.posts.append({'text': text, 'thread_ts': thread_ts,
                           'metadata': metadata, 'mrkdwn': mrkdwn,
                           'attachments': attachments})
        return '1000.{:06d}'.format(len(self.posts))

    def update(self, ts, text, metadata=None):
        self.updates.append({'ts': ts, 'text': text, 'metadata': metadata})

    def find_thread(self, number, created_at):
        return self.thread

    def replies(self, ts):
        return self._replies


def test_find_member_id():
    slack = FakeSlack()
    assert ds.find_member_id('First4 Last4', slack, {}) == 'U1'
    assert ds.find_member_id('  first4  last4 ', slack, {}) == 'U1'
    assert ds.find_member_id('first4', slack, {}) == 'U1'
    assert ds.find_member_id('Pat Smith', slack, {}) is None
    assert ds.find_member_id('Pat Smith', slack, {'pat smith': 'U2'}) == 'U2'
    assert ds.find_member_id('Gone Person', slack, {}) is None
    assert ds.find_member_id('Bot Person', slack, {}) is None
    assert ds.find_member_id('Nobody', slack, {}) is None


def test_mention_assignees():
    slack = FakeSlack()
    text, problems = ds.mention_assignees(['First4 Last4'], slack, {})
    assert text == '<@U1>' and problems == []
    text, problems = ds.mention_assignees(['First4 Last4', 'Nobody'],
                                          slack, {})
    assert text == '<@U1> and Nobody'
    assert len(problems) == 2
    assert 'Nobody' in problems[0] and 'correct the calendar' in problems[1]


def test_member_overrides(monkeypatch):
    monkeypatch.setenv('SLACK_MEMBER_IDS', '{"Pat Smith": "U2"}')
    assert ds.member_overrides() == {'Pat Smith': 'U2'}
    monkeypatch.setenv('SLACK_MEMBER_IDS', 'not json')
    assert ds.member_overrides() == {}
    monkeypatch.setenv('SLACK_MEMBER_IDS', '["U2"]')
    assert ds.member_overrides() == {}
    monkeypatch.delenv('SLACK_MEMBER_IDS')
    assert ds.member_overrides() == {}


def test_slack_find_thread_paginates(monkeypatch):
    slack = ds.Slack('xoxb-test', 'C123')
    pages = [
        {'ok': True, 'has_more': True,
         'response_metadata': {'next_cursor': 'abc'},
         'messages': [{'ts': '1', 'metadata': ds.thread_metadata(100)},
                      {'ts': '2', 'text': 'no metadata'}]},
        {'ok': True, 'has_more': False,
         'messages': [{'ts': '3', 'metadata': ds.thread_metadata(101)}]},
    ]
    calls = []

    def fake_call(method, params, post=True):
        calls.append((method, dict(params), post))
        return pages[len(calls) - 1]

    monkeypatch.setattr(slack, 'call', fake_call)
    created = datetime(2026, 12, 7, 16, tzinfo=timezone.utc)
    assert slack.find_thread(101, created)['ts'] == '3'
    assert [c[0] for c in calls] == ['conversations.history'] * 2
    assert calls[1][1]['cursor'] == 'abc'
    assert calls[0][1]['include_all_metadata'] == 'true'
    assert float(calls[0][1]['oldest']) < created.timestamp()
    assert float(calls[0][1]['latest']) > created.timestamp()
    assert not calls[0][2]


def test_slack_find_thread_searches_recent_history(monkeypatch):
    slack = ds.Slack('xoxb-test', 'C123')
    calls = []

    def fake_call(method, params, post=True):
        calls.append(dict(params))
        if len(calls) == 1:
            return {'ok': True, 'has_more': False, 'messages': []}
        return {'ok': True, 'has_more': False,
                'messages': [{'ts': '9', 'metadata': ds.thread_metadata(5)}]}

    monkeypatch.setattr(slack, 'call', fake_call)
    created = datetime.now(timezone.utc) - timedelta(days=400)
    assert slack.find_thread(5, created)['ts'] == '9'
    # The creation-time window, then the last 90 days up to now
    assert float(calls[0]['latest']) < float(calls[1]['oldest'])
    now = datetime.now(timezone.utc).timestamp()
    assert abs(float(calls[1]['oldest']) - (now - 90 * 86400)) < 60
    assert abs(float(calls[1]['latest']) - now) < 60


def test_slack_find_thread_recent_discussion_one_window(monkeypatch):
    slack = ds.Slack('xoxb-test', 'C123')
    calls = []
    monkeypatch.setattr(slack, 'call', lambda method, params, post=True: (
        calls.append(params) or {'ok': True, 'has_more': False,
                                 'messages': []}))
    assert slack.find_thread(5, datetime.now(timezone.utc)) is None
    assert len(calls) == 1


def test_slack_requires_credentials_unless_dry_run():
    with pytest.raises(RuntimeError):
        ds.Slack(None, None)
    slack = ds.Slack(None, None, dry_run=True)
    assert slack.find_thread(1, datetime.now(timezone.utc)) is None
    assert slack.replies('1.0') == []
    assert slack.members() == []


def test_slack_dry_run_prints(capsys):
    slack = ds.Slack(None, None, dry_run=True)
    assert slack.post('hello', thread_ts='1.0') == ds.DRYRUN_TS
    slack.update('1.0', 'new text')
    out = capsys.readouterr().out
    assert 'chat.postMessage' in out and 'chat.update' in out
    assert '"thread_ts": "1.0"' in out


def test_slack_retries_rate_limit(monkeypatch):
    import urllib.error
    slack = ds.Slack('xoxb-test', 'C123')
    attempts = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b'{"ok": true, "ts": "9.9"}'

    def fake_urlopen(request, timeout):
        attempts.append(request)
        if len(attempts) == 1:
            raise urllib.error.HTTPError(request.full_url, 429, 'limited',
                                         {'Retry-After': '0'}, None)
        return Response()

    monkeypatch.setattr(ds.urllib.request, 'urlopen', fake_urlopen)
    monkeypatch.setattr(ds.time, 'sleep', lambda seconds: None)
    assert slack.post('hi') == '9.9'
    assert len(attempts) == 2


def test_truncate_and_excerpt():
    assert ds.truncate('abc', 5) == 'abc'
    assert ds.truncate('abcdefgh', 5) == 'abcd…'
    assert ds.excerpt('line one\n\n  line two') == 'line one line two'
    assert len(ds.excerpt('x' * 1000)) == ds.EXCERPT_LENGTH


def test_opening_text_escapes_title():
    text = ds.opening_text(make_discussion(), 'due line')
    assert '#101 Grid-Stat &lt;question&gt; / help>' in text
    assert text.endswith('due line')


# --------------------------------------------------------------------------
# Subcommands
# --------------------------------------------------------------------------

def event_payload(**discussion):
    payload = {'discussion': {
        'number': 101, 'title': 'Grid-Stat question',
        'html_url': 'https://github.com/dtcenter/METplus/discussions/101',
        'body': 'How do I set the mask?',
        'created_at': '2026-12-07T16:00:00Z',   # Monday 9am MST
        'category': {'name': 'Configuration'}, 'user': {'login': 'user1'},
        'author_association': 'NONE'}}
    payload['discussion'].update(discussion)
    return payload


def make_args(tmp_path, action, payload, **kwargs):
    event = tmp_path / 'event.json'
    event.write_text(json.dumps(payload))
    args = ds.make_parser().parse_args(
        ['--context-dir', str(tmp_path / 'context'), 'prepare', action,
         '--event-path', str(event)])
    for key, value in kwargs.items():
        setattr(args, key, value)
    return args


@pytest.fixture
def calendar(monkeypatch):
    assignments = weekday_assignments(WINTER_MONDAY)
    assignments[date(2026, 12, 8)] = ['First4 Last4']
    monkeypatch.setattr(ds, 'read_assignments',
                        lambda start, end: assignments)
    return assignments


@pytest.fixture
def outputs(tmp_path, monkeypatch):
    path = tmp_path / 'github_output'
    path.write_text('')
    monkeypatch.setenv('GITHUB_OUTPUT', str(path))
    return path


def test_prepare_created(tmp_path, calendar, outputs):
    slack = FakeSlack()
    ds.prepare(make_args(tmp_path, 'created', event_payload()), slack)

    opening = slack.posts[0]
    assert opening['thread_ts'] is None
    assert opening['metadata'] == ds.thread_metadata(101)
    assert 'Initial response due Tue Dec 8 from <@U1>' in opening['text']
    assert len(slack.posts) == 1
    assert 'draft=true' in outputs.read_text()

    state = ds.read_state(tmp_path / 'context')
    assert state == {'number': 101, 'thread_ts': opening_ts(slack),
                     'kind': 'initial'}
    text = (tmp_path / 'context' / '_input' / 'discussion.md').read_text()
    assert 'How do I set the mask?' in text
    assert 'Draft the initial response' in text


def opening_ts(slack):
    return '1000.000001'


def test_prepare_created_by_hand_omits_comments(tmp_path, calendar, outputs,
                                                monkeypatch):
    answered = make_discussion([post(
        '2026-12-08T18:00:00Z', 'MEMBER', url='https://example.com/c1',
        body='The answer is X', author={'login': 'staff'}, isAnswer=True,
        replies={'nodes': []})])
    monkeypatch.setattr(ds, 'fetch_discussion',
                        lambda repo, number: answered)
    args = make_args(tmp_path, 'created', {}, discussion_number=101)
    ds.prepare(args, FakeSlack())
    text = (tmp_path / 'context' / '_input' / 'discussion.md').read_text()
    assert 'How do I set the mask?' in text
    assert 'The answer is X' not in text


def test_prepare_created_without_calendar(tmp_path, monkeypatch, outputs):
    monkeypatch.setattr(ds, 'read_assignments', lambda start, end: {})
    slack = FakeSlack()
    ds.prepare(make_args(tmp_path, 'created', event_payload()), slack)
    assert 'no support assignee was found' in slack.posts[0]['text']
    assert slack.posts[1]['thread_ts'] == opening_ts(slack)
    assert 'nobody was tagged' in slack.posts[1]['text']


def test_prepare_skipped_category(tmp_path, calendar, outputs):
    slack = FakeSlack()
    ds.prepare(make_args(tmp_path, 'created', event_payload(
        category={'name': 'Announcements'})), slack)
    assert slack.posts == []
    assert 'draft=false' in outputs.read_text()


def test_prepare_comment_from_team_is_skipped(tmp_path, calendar, outputs):
    payload = event_payload()
    payload['comment'] = {'author_association': 'MEMBER',
                          'user': {'login': 'staff'}, 'body': 'x',
                          'html_url': 'https://example.com/c1'}
    slack = FakeSlack(thread={'ts': '5.5', 'text': 'opening'})
    ds.prepare(make_args(tmp_path, 'comment', payload), slack)
    assert slack.posts == []
    assert 'draft=false' in outputs.read_text()


def test_prepare_comment_from_listed_team_login_is_skipped(
        tmp_path, calendar, outputs, monkeypatch):
    monkeypatch.setenv('TEAM_LOGINS', '["staff"]')
    payload = event_payload()
    payload['comment'] = {'author_association': 'CONTRIBUTOR',
                          'user': {'login': 'staff'}, 'body': 'x',
                          'html_url': 'https://example.com/c1'}
    slack = FakeSlack(thread={'ts': '5.5', 'text': 'opening'})
    ds.prepare(make_args(tmp_path, 'comment', payload), slack)
    assert slack.posts == []
    assert 'draft=false' in outputs.read_text()


def test_prepare_comment_from_user(tmp_path, calendar, outputs, monkeypatch):
    payload = event_payload()
    payload['comment'] = {'author_association': 'NONE',
                          'user': {'login': 'user1'},
                          'body': 'It still fails <here>',
                          'html_url': 'https://example.com/c2'}
    full = make_discussion([post('2026-12-08T18:00:00Z', 'MEMBER',
                                 url='https://example.com/c1', body='Try X',
                                 author={'login': 'staff'}, isAnswer=False,
                                 replies={'nodes': [post(
                                     '2026-12-09T18:00:00Z', 'NONE',
                                     url='https://example.com/c2',
                                     body='It still fails <here>',
                                     author={'login': 'user1'})]})])
    monkeypatch.setattr(ds, 'fetch_discussion', lambda repo, number: full)
    slack = FakeSlack(thread={'ts': '5.5', 'text': 'opening'})
    ds.prepare(make_args(tmp_path, 'comment', payload), slack)

    assert len(slack.posts) == 1
    assert slack.posts[0]['thread_ts'] == '5.5'
    assert '&lt;here&gt;' in slack.posts[0]['text']
    assert 'draft=true' in outputs.read_text()
    state = ds.read_state(tmp_path / 'context')
    assert state['kind'] == 'follow-up' and state['thread_ts'] == '5.5'
    text = (tmp_path / 'context' / '_input' / 'discussion.md').read_text()
    assert 'Comment by staff (METplus team member)' in text
    assert 'Reply by user1 (user)' in text
    assert 'most recent post from the user, at https://example.com/c2' in text


def test_prepare_comment_without_thread_falls_back(tmp_path, calendar,
                                                   outputs, monkeypatch):
    payload = event_payload(created_at='2025-01-01T00:00:00Z')
    payload['comment'] = {'author_association': 'NONE',
                          'user': {'login': 'user1'}, 'body': 'Hi',
                          'html_url': 'https://example.com/c2'}
    monkeypatch.setattr(ds, 'fetch_discussion',
                        lambda repo, number: make_discussion())
    slack = FakeSlack(thread=None)
    ds.prepare(make_args(tmp_path, 'comment', payload), slack)
    assert slack.posts[0]['thread_ts'] is None
    assert 'posted before it was tracked' in slack.posts[0]['text']
    # The new opening message carries the thread metadata, so later events
    # for this discussion find it instead of posting another one
    assert slack.posts[0]['metadata'] == ds.thread_metadata(101)
    assert slack.posts[1]['thread_ts'] == '1000.000001'


@pytest.mark.parametrize('action, text, expected', [
    ('answered', 'opening', ds.ANSWERED_MARK + 'opening'),
    ('answered', ds.ANSWERED_MARK + 'opening', None),
    ('unanswered', ds.ANSWERED_MARK + 'opening', 'opening'),
    ('unanswered', 'opening', None),
])
def test_prepare_answered(tmp_path, calendar, outputs, action, text,
                          expected):
    payload = event_payload()
    payload['answer'] = {'html_url': 'https://example.com/a',
                         'body': 'Set MASK_POLY.', 'user': {'login': 'staff'}}
    slack = FakeSlack(thread={'ts': '5.5', 'text': text})
    ds.prepare(make_args(tmp_path, action, payload), slack)
    assert slack.posts[0]['thread_ts'] == '5.5'
    if action == 'answered':
        assert 'Answer by staff' in slack.posts[0]['text']
    if expected is None:
        assert slack.updates == []
    else:
        assert slack.updates == [{'ts': '5.5', 'text': expected,
                                  'metadata': ds.thread_metadata(101)}]
    assert 'draft=false' in outputs.read_text()


def write_fake_claude(tmp_path, body):
    script = tmp_path / 'fake_claude'
    script.write_text('#!{}\n{}'.format(sys.executable, body))
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script


FAKE_CLAUDE = """
import json, os, sys
from pathlib import Path
record = {
    'argv': sys.argv[1:],
    'cwd': os.getcwd(),
    'env': sorted(os.environ),
    'past': sorted(p.name for p in Path('past_discussions').iterdir()),
    'question': Path('_input/discussion.md').read_text(),
}
Path(os.environ['HOME'], 'record.json').write_text(json.dumps(record))
print('Here is the **draft**.')
"""


def test_draft_runs_claude_without_other_credentials(tmp_path, monkeypatch):
    context = tmp_path / 'context'
    ds.write_state(context, {'number': 101, 'thread_ts': '5.5',
                             'kind': 'initial'})
    ds.write_discussion_file(context, make_discussion())
    past = context / 'past_discussions'
    past.mkdir()
    (past / 'discussion_101.md').write_text('itself')
    (past / 'discussion_7.md').write_text('older')

    home = tmp_path / 'home'
    home.mkdir()
    monkeypatch.setenv('HOME', str(home))
    monkeypatch.setenv('CLAUDE_CODE_OAUTH_TOKEN', 'oauth')
    monkeypatch.setenv('GITHUB_TOKEN', 'ghs_secret')
    monkeypatch.setenv('SLACK_BOT_TOKEN', 'xoxb-secret')
    claude = write_fake_claude(tmp_path, FAKE_CLAUDE)

    ds.main(['--context-dir', str(context), 'draft', '--claude', str(claude),
             '--model', 'test-model'])

    record = json.loads((home / 'record.json').read_text())
    assert 'GITHUB_TOKEN' not in record['env']
    assert 'SLACK_BOT_TOKEN' not in record['env']
    assert 'CLAUDE_CODE_OAUTH_TOKEN' in record['env']
    assert Path(record['cwd']) == context.resolve()
    assert record['past'] == ['discussion_7.md']
    # The discussion is put back afterwards, so the day's cache keeps it
    assert sorted(p.name for p in past.iterdir()) == [
        'discussion_101.md', 'discussion_7.md']
    assert (past / 'discussion_101.md').read_text() == 'itself'
    assert '--restricted' in record['argv']
    assert record['argv'][record['argv'].index('--tools') + 1] == (
        'Read,Grep,Glob')
    assert record['argv'][record['argv'].index('--model') + 1] == (
        'test-model')
    assert 'How do I set the mask?' in record['question']
    assert (context / '_input' / 'draft.md').read_text() == (
        'Here is the **draft**.\n')


def test_draft_fails_without_output(tmp_path, monkeypatch):
    context = tmp_path / 'context'
    ds.write_state(context, {'number': 1, 'thread_ts': '5.5',
                             'kind': 'initial'})
    claude = write_fake_claude(tmp_path, 'import sys\nsys.exit(1)\n')
    with pytest.raises(RuntimeError):
        ds.main(['--context-dir', str(context), 'draft', '--claude',
                 str(claude)])
    assert not (context / '_input' / 'draft.md').exists()


def test_post_draft(tmp_path, monkeypatch):
    context = tmp_path / 'context'
    ds.write_state(context, {'number': 1, 'thread_ts': '5.5',
                             'kind': 'follow-up'})
    (context / '_input' / 'draft.md').write_text('**Draft** text\n')
    slack = FakeSlack()
    ds.post_draft(ds.make_parser().parse_args(
        ['--context-dir', str(context), 'post-draft']), slack)
    assert len(slack.posts) == 1
    assert slack.posts[0]['thread_ts'] == '5.5'
    assert 'follow-up response' in slack.posts[0]['text']
    assert slack.posts[0]['attachments'] == [
        (ds.REPLY_COLOR, 'Proposed reply (GitHub Markdown)', '**Draft** text')]


@pytest.mark.parametrize('text, reply, notes', [
    ('Hi there.\n', 'Hi there.', ''),
    ('Hi there.\n\n---\n\nNotes for the reviewer:\n- Check X.\n',
     'Hi there.', '- Check X.'),
    ('Hi.\n\n**Notes for the reviewer:**\nCheck Y.', 'Hi.', 'Check Y.'),
    ('Hi.\nThe notes for the reviewer: are inline here.',
     'Hi.\nThe notes for the reviewer: are inline here.', ''),
    ('', '', ''),
    # An opening paragraph about the draft is dropped.
    ("Here's my draft reply:\n\n---\n\nHi.\n\n---\n\n"
     "Notes for the reviewer:\nCheck Z.\n", 'Hi.', 'Check Z.'),
    ('I found the answer. Here is the draft:\n---\nHi.\n', 'Hi.', ''),
    # A first paragraph followed by a rule is kept unless it is about the
    # draft, and so is one about the draft with no rule after it.
    ('Thanks for asking.\n\n---\n\nHi.\n',
     'Thanks for asking.\n\n---\n\nHi.', ''),
    ('A draft of the plan is attached.\nHi.\n',
     'A draft of the plan is attached.\nHi.', ''),
    # Tagged output: anything outside the tags is dropped.
    ('I found the cause.\n\n<reply>\nHi.\n\nSee [docs](x).\n</reply>\n'
     '\n<notes>\n- Check X.\n</notes>\nDone.\n',
     'Hi.\n\nSee [docs](x).', '- Check X.'),
    ('<reply>\nHi.\n</reply>\n', 'Hi.', ''),
    ('<reply>\nHi.\n</reply>\nNotes for the reviewer:\nCheck Y.\n',
     'Hi.', 'Check Y.'),
    ('<reply>\nHi.\n</reply>\n<notes>\nCheck Y.\n', 'Hi.', 'Check Y.'),
    # An unclosed reply tag falls back to the untagged rules.
    ('<reply>\nHi.\n', '<reply>\nHi.', ''),
])
def test_split_draft(text, reply, notes):
    assert ds.split_draft(text) == (reply, notes)


def test_post_draft_with_notes(tmp_path):
    context = tmp_path / 'context'
    ds.write_state(context, {'number': 1, 'thread_ts': '5.5',
                             'kind': 'initial'})
    (context / '_input' / 'draft.md').write_text(
        'Reply text\n\n---\nNotes for the reviewer:\nCheck <this>.\n')
    slack = FakeSlack()
    ds.post_draft(ds.make_parser().parse_args(
        ['--context-dir', str(context), 'post-draft']), slack)
    assert len(slack.posts) == 1
    reply, notes = slack.posts[0]['attachments']
    assert reply[0] == ds.REPLY_COLOR and reply[2] == 'Reply text'
    assert notes[0] == ds.NOTES_COLOR and notes[2] == 'Check <this>.'


def test_post_attachments(monkeypatch):
    calls = []

    def fake_call(self, method, params, post=True):
        calls.append((method, params))
        return {'ok': True, 'ts': '1.2'}

    monkeypatch.setattr(ds.Slack, 'call', fake_call)
    slack = ds.Slack('xoxb-test', 'C123')
    slack.post('Header', thread_ts='5.5', attachments=[
        ('#F5831F', 'Reply', 'See <@U123> & <!channel> **here**.')])
    params = calls[0][1]
    assert params['attachments'] == [{
        'color': '#F5831F', 'title': 'Reply',
        # Escaped so Slack shows the text as written and pings no one
        'text': 'See &lt;@U123&gt; &amp; &lt;!channel&gt; **here**.',
        'fallback': 'Reply', 'mrkdwn_in': []}]
    assert params['thread_ts'] == '5.5'


def test_post_draft_failure_note(tmp_path, monkeypatch):
    context = tmp_path / 'context'
    ds.write_state(context, {'number': 1, 'thread_ts': '5.5',
                             'kind': 'initial'})
    monkeypatch.setenv('GITHUB_REPOSITORY', 'dtcenter/METplus')
    monkeypatch.setenv('GITHUB_RUN_ID', '42')
    slack = FakeSlack()
    ds.post_draft(ds.make_parser().parse_args(
        ['--context-dir', str(context), 'post-draft']), slack)
    assert len(slack.posts) == 1
    assert 'could not draft the initial response' in slack.posts[0]['text']
    assert slack.posts[0]['text'].endswith(
        'https://github.com/dtcenter/METplus/actions/runs/42.')


def remind_args(now, *extra):
    return ds.make_parser().parse_args(['remind', '--now', now] + list(extra))


@pytest.fixture
def open_discussions(monkeypatch):
    discussions = [
        make_discussion(),                                   # due Tue Dec 8
        make_discussion(number=102, isAnswered=True),
        make_discussion(number=103, comments=[post(
            '2026-12-07T20:00:00Z', 'MEMBER', replies={'nodes': []})]),
        make_discussion(number=104, createdAt='2026-12-08T20:00:00Z'),
    ]
    monkeypatch.setattr(ds, 'github_graphql', lambda query, variables: {
        'repository': {'discussions': {'nodes': discussions}}})
    return discussions


def test_remind(calendar, open_discussions):
    slack = FakeSlack(thread={'ts': '5.5'})
    # Tuesday Dec 8 at 5:01pm MST
    ds.remind(remind_args('2026-12-09T00:01:00Z'), slack)
    assert len(slack.posts) == 1
    reminder = slack.posts[0]
    assert reminder['thread_ts'] == '5.5'
    assert reminder['text'].startswith(':alarm_clock: Reminder for <@U1>')
    assert 'since Mon Dec 7 9:00am MST' in reminder['text']
    assert reminder['metadata'] == {
        'event_type': ds.REMINDER_EVENT,
        'event_payload': {'number': 101, 'date': '2026-12-08'}}


def test_remind_before_5pm(calendar, open_discussions):
    slack = FakeSlack(thread={'ts': '5.5'})
    ds.remind(remind_args('2026-12-08T23:59:00Z'), slack)   # 4:59pm MST
    assert slack.posts == []
    ds.remind(remind_args('2026-12-08T23:59:00Z', '--any-time'), slack)
    assert len(slack.posts) == 1


def test_remind_not_on_weekends(calendar, open_discussions):
    slack = FakeSlack(thread={'ts': '5.5'})
    ds.remind(remind_args('2026-12-13T00:30:00Z'), slack)   # Sat 5:30pm
    assert slack.posts == []


def test_remind_once_per_day(calendar, open_discussions):
    reminded = {'metadata': {'event_type': ds.REMINDER_EVENT,
                             'event_payload': {'number': 101,
                                               'date': '2026-12-08'}}}
    slack = FakeSlack(thread={'ts': '5.5'}, replies=[reminded])
    ds.remind(remind_args('2026-12-09T01:00:00Z'), slack)
    assert slack.posts == []


def test_remind_skips_discussions_without_thread(calendar, open_discussions):
    slack = FakeSlack(thread=None)
    ds.remind(remind_args('2026-12-09T00:01:00Z'), slack)
    assert slack.posts == []


def test_export_past(tmp_path, monkeypatch):
    pages = [
        {'pageInfo': {'hasNextPage': True, 'endCursor': 'c1'}, 'nodes': [
            {'number': 5, 'title': 'Team answered', 'url': 'u5',
             'body': 'Q5', 'createdAt': '2025-01-02T00:00:00Z',
             'category': {'name': 'Use Cases'},
             'answer': {'url': 'a5', 'body': 'A5',
                        'authorAssociation': 'MEMBER',
                        'author': {'login': 'staff'}}},
            {'number': 6, 'title': 'User answered', 'url': 'u6',
             'body': 'Q6', 'createdAt': '2025-01-03T00:00:00Z',
             'category': {'name': 'Use Cases'},
             'answer': {'url': 'a6', 'body': 'A6',
                        'authorAssociation': 'NONE',
                        'author': {'login': 'user'}}}]},
        {'pageInfo': {'hasNextPage': False, 'endCursor': None}, 'nodes': [
            {'number': 7, 'title': 'Owner answered', 'url': 'u7',
             'body': 'Q7', 'createdAt': '2025-01-04T00:00:00Z',
             'category': {'name': 'Installation'},
             'answer': {'url': 'a7', 'body': 'A7',
                        'authorAssociation': 'OWNER',
                        'author': {'login': 'lead'}}}]},
    ]
    cursors = []

    def fake_graphql(query, variables):
        cursors.append(variables['cursor'])
        return {'repository': {'discussions': pages[len(cursors) - 1]}}

    monkeypatch.setattr(ds, 'github_graphql', fake_graphql)
    ds.main(['--context-dir', str(tmp_path), 'export-past'])
    past = tmp_path / 'past_discussions'
    assert sorted(p.name for p in past.iterdir()) == [
        'discussion_5.md', 'discussion_7.md']
    assert cursors == [None, 'c1']
    text = (past / 'discussion_5.md').read_text()
    assert 'Q5' in text and 'Accepted answer by staff' in text


LABELING_PAGES = [
    {'repository': {
        'discussionCategories': {'nodes': [
            {'name': 'Announcements', 'description': ''},
            {'name': 'Incoming', 'description': 'Post new questions here'},
            {'name': 'File I/O', 'description': 'Input and output files'}]},
        'discussion': {'category': {'name': 'Incoming'},
                       'labels': {'nodes': [{'name': 'MET: Regridding'}]}},
        'labels': {'pageInfo': {'hasNextPage': True, 'endCursor': 'c1'},
                   'nodes': [
                       {'name': 'MET: Regridding', 'color': '1D76DB',
                        'description': 'Regrid tools'},
                       {'name': 'type: bug', 'color': 'e5bf7e'},
                       {'name': 'METplus 6.0 Coordinated Release',
                        'color': '1d76db'}]}}},
    {'repository': {
        'discussionCategories': {'nodes': []},
        'discussion': {'category': {'name': 'Incoming'},
                       'labels': {'nodes': []}},
        'labels': {'pageInfo': {'hasNextPage': False, 'endCursor': None},
                   'nodes': [{'name': 'component: docker',
                              'color': '1d76db', 'description': None}]}}},
]


def test_fetch_labeling(monkeypatch):
    cursors = []

    def fake_graphql(query, variables):
        cursors.append(variables['cursor'])
        return LABELING_PAGES[len(cursors) - 1]

    monkeypatch.setattr(ds, 'github_graphql', fake_graphql)
    labeling = ds.fetch_labeling('dtcenter/METplus', 3443)
    assert cursors == [None, 'c1']
    assert labeling['category'] == 'Incoming'
    assert labeling['labels'] == ['MET: Regridding']
    # Skipped categories, non-blue labels, and release labels are left out
    assert [c[0] for c in labeling['categories']] == ['Incoming', 'File I/O']
    assert labeling['component_labels'] == [
        ('component: docker', ''), ('MET: Regridding', 'Regrid tools')]


def test_write_labeling_file(tmp_path, monkeypatch):
    pages = iter(LABELING_PAGES)
    monkeypatch.setattr(ds, 'github_graphql', lambda q, v: next(pages))
    (tmp_path / '_input').mkdir()
    text = ds.write_labeling_file(tmp_path, 'dtcenter/METplus',
                                  3443).read_text()
    assert '- Current category: Incoming' in text
    assert '- Current labels: MET: Regridding' in text
    assert '- File I/O: Input and output files' in text
    assert '- MET: Regridding: Regrid tools' in text
    assert '- component: docker\n' in text
    assert 'Announcements' not in text and 'type: bug' not in text


def test_write_labeling_file_failure(tmp_path, monkeypatch):
    def broken(query, variables):
        raise RuntimeError('GitHub is down')

    monkeypatch.setattr(ds, 'github_graphql', broken)
    (tmp_path / '_input').mkdir()
    text = ds.write_labeling_file(tmp_path, 'dtcenter/METplus',
                                  1).read_text()
    assert 'could not be read' in text


def test_prompt_requires_category_and_label_lines():
    prompt = ds.PROMPT_FILE.read_text()
    assert '`Category: keep <current category>`' in prompt
    assert '`Labels: add <label>, <label>`' in prompt
    assert '_input/labeling.md' in prompt


def test_workflow_matches_script():
    """The workflow's job filter uses the same lists as the script."""
    workflow = (Path(__file__).resolve().parents[2] / 'workflows' /
                'discussion_slack.yml').read_text()
    for category in ds.SKIP_CATEGORIES:
        assert '"{}"'.format(category) in workflow
    for association in ds.TEAM_ASSOCIATIONS:
        assert '"{}"'.format(association) in workflow
    assert 'vars.METPLUS_SUPPORT_TEAM_LOGINS' in workflow
    team_env = 'TEAM_LOGINS: ${{ vars.METPLUS_SUPPORT_TEAM_LOGINS }}'
    assert workflow.count(team_env) == 3
