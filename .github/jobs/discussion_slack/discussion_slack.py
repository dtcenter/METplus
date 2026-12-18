#! /usr/bin/env python3
"""Post METplus GitHub Discussions to Slack with Claude-drafted responses.

Run by the Discussion Slack workflow (.github/workflows/discussion_slack.yml).
See dtcenter/METplus#3445 and the Continuous Integration chapter of the
Contributor's Guide for the design. Each subcommand handles one step:

  prepare    Handle a discussion event: post or update the Slack thread and,
             when a response should be drafted, write the discussion for
             Claude to read.
  draft      Run Claude Code on the discussion written by prepare. This step
             is given no GitHub or Slack credentials.
  post-draft Post the draft written by draft in the discussion's Slack thread.
  remind     Remind the support assignee about discussions that are still
             waiting on the team at 5pm on or after their due date.
  export-past
             Write past discussions with an accepted answer from the team, for
             Claude to search.

Discussion text is written by anyone on GitHub and is treated as untrusted
data throughout. It is never interpolated into a shell command.
"""

import argparse
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

LOGGER = logging.getLogger('discussion_slack')

MOUNTAIN = ZoneInfo('America/Denver')

# The response day changes at 5pm Mountain Time. Adding 7 hours moves that
# cutoff to midnight, so the date of the shifted time is the posting "day".
CUTOFF_HOUR = 17
CUTOFF_SHIFT = timedelta(hours=24 - CUTOFF_HOUR)

# How far ahead to look for the next day with a support assignment.
LOOKAHEAD_DAYS = 7

# GitHub author associations that identify a member of the METplus team.
TEAM_ASSOCIATIONS = frozenset({'OWNER', 'MEMBER', 'COLLABORATOR'})

# Discussion categories that are not user support requests.
SKIP_CATEGORIES = frozenset({
    'Announcements',
    'Release Acceptance Testing',
    'Polls',
})

# Calendar events that record the daily support assignment.
SUPPORT_PREFIX = 'METplus Support:'

# Words that start the part of an event title saying whose day is covered,
# as in "<Name1> for <Name2>" or "<Name1> (covering for <Name2>)".
COVER_WORDS = re.compile(
    r'\s*(\(|\b(sub|subbing|for|covering|cover|swap|swapping|swapped)\b)'
    r'.*$', re.IGNORECASE | re.DOTALL)

# Slack message metadata event types. The opening message of each thread
# carries the discussion number so the thread can be found again later.
THREAD_EVENT = 'metplus_discussion'
REMINDER_EVENT = 'metplus_discussion_reminder'

ANSWERED_MARK = ':white_check_mark: *Answered* | '

# Window around a discussion's creation time to search for its opening
# message. The message is posted when the workflow runs, which can be some
# time after the discussion is created if the runner queue is busy.
THREAD_SEARCH_BEFORE = timedelta(minutes=5)
THREAD_SEARCH_AFTER = timedelta(hours=12)

# A discussion created before this workflow was in use gets its opening
# message when its first event arrives, so recent history is searched too.
THREAD_SEARCH_RECENT = timedelta(days=90)

# How long to wait for the opening message of a discussion created moments
# ago, before falling back to posting a new message.
THREAD_RETRY_AGE = timedelta(minutes=30)
THREAD_RETRIES = 10
THREAD_RETRY_DELAY = 60

# Only discussions created this recently are considered for reminders.
REMINDER_MAX_AGE_DAYS = 90

SLACK_TEXT_LIMIT = 39000

# Colors of the bars beside Claude's reply (the orange of the METplus logo)
# and notes.
REPLY_COLOR = '#F5831F'
NOTES_COLOR = '#9E9E9E'
EXCERPT_LENGTH = 300

GITHUB_GRAPHQL_URL = 'https://api.github.com/graphql'
SLACK_API_URL = 'https://slack.com/api/'

DRYRUN_TS = 'DRYRUN.000000'

SCRIPT_DIR = Path(__file__).resolve().parent
PROMPT_FILE = SCRIPT_DIR / 'prompt.md'

INPUT_DIR_NAME = '_input'
DISCUSSION_FILE_NAME = 'discussion.md'
LABELING_FILE_NAME = 'labeling.md'

# The blue labels that categorize discussions by component. Blue labels
# that mark a coordinated release are not component labels.
COMPONENT_LABEL_COLOR = '1d76db'
RELEASE_LABEL = re.compile(r'Coordinated Release$')
STATE_FILE_NAME = 'state.json'
DRAFT_FILE_NAME = 'draft.md'
PAST_DIR_NAME = 'past_discussions'


# --------------------------------------------------------------------------
# Time and assignment rules
# --------------------------------------------------------------------------

def parse_time(value):
    """Parse a GitHub ISO 8601 timestamp into an aware datetime."""
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def posting_day(posted):
    """Return the day a post counts as arriving on, in Mountain Time.

    Posts at or after 5pm count as arriving on the following day.
    """
    return (posted.astimezone(MOUNTAIN) + CUTOFF_SHIFT).date()


def due_date(posted, assignments):
    """Return the date a response to a post is due, or None.

    The due date is the first day after the posting day that has a support
    assignment on the calendar, looking ahead at most LOOKAHEAD_DAYS days.
    Weekends and UCAR holidays have no assignment, so they are skipped.

    @param posted aware datetime of the post
    @param assignments dictionary mapping date to list of assignee names
    """
    day = posting_day(posted)
    for offset in range(1, LOOKAHEAD_DAYS + 1):
        candidate = day + timedelta(days=offset)
        if assignments.get(candidate):
            return candidate
    return None


def is_team(association, author=None):
    """Return True if a post's author is on the METplus team.

    The author association counts members of the dtcenter organization only
    when their membership is public, or when the token reading it belongs
    to a member. Memberships in dtcenter are private and the workflow's
    token is not a member's, so team members are also recognized by login,
    from the JSON list in the TEAM_LOGINS environment variable.

    @param association GitHub author association of the post
    @param author GitHub login of the post's author
    """
    if (association or '').upper() in TEAM_ASSOCIATIONS:
        return True
    return bool(author) and author.lower() in team_logins()


def team_logins():
    """Read the logins of team members from the environment."""
    text = os.environ.get('TEAM_LOGINS', '').strip()
    if not text:
        return frozenset()
    try:
        logins = json.loads(text)
    except json.JSONDecodeError:
        LOGGER.warning('TEAM_LOGINS is not valid JSON and is ignored')
        return frozenset()
    if not isinstance(logins, list):
        LOGGER.warning('TEAM_LOGINS is not a JSON list and is ignored')
        return frozenset()
    return frozenset(str(name).lower() for name in logins)


def skip_category(category):
    """Return True if discussions in this category are not handled."""
    return category in SKIP_CATEGORIES


def format_day(day):
    """Format a date as, e.g., Tue Dec 8."""
    return '{} {} {}'.format(day.strftime('%a'), day.strftime('%b'), day.day)


def format_time(moment):
    """Format an aware datetime in Mountain Time, e.g. Tue Dec 8 4:59pm MST."""
    local = moment.astimezone(MOUNTAIN)
    hour = local.hour % 12 or 12
    return '{} {}:{:02d}{} {}'.format(
        format_day(local.date()), hour, local.minute,
        'am' if local.hour < 12 else 'pm', local.tzname())


# --------------------------------------------------------------------------
# Calendar
# --------------------------------------------------------------------------

def nth_weekday(year, month, weekday, n):
    """Return the nth weekday (Monday is 0) of a month, or the last if n < 0.
    """
    if n > 0:
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7
                                 + 7 * (n - 1))
    following = date(year + month // 12, month % 12 + 1, 1)
    last = following - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def observed(day):
    """Return the weekday a fixed-date holiday is observed on.

    A holiday on a Saturday is observed the Friday before, and one on a
    Sunday the Monday after, as for federal holidays.
    """
    if day.weekday() == 5:
        return day - timedelta(days=1)
    if day.weekday() == 6:
        return day + timedelta(days=1)
    return day


def ucar_holidays(start, end):
    """Return the set of UCAR holidays between two dates, inclusive."""
    days = set()
    for year in range(start.year, end.year + 2):
        thanksgiving = nth_weekday(year, 11, 3, 4)
        days.update({
            observed(date(year, 1, 1)),      # New Year's Day
            nth_weekday(year, 1, 0, 3),      # Martin Luther King Day
            nth_weekday(year, 2, 0, 3),      # Presidents' Day
            nth_weekday(year, 5, 0, -1),     # Memorial Day
            observed(date(year, 6, 19)),     # Juneteenth
            observed(date(year, 7, 4)),      # Independence Day
            nth_weekday(year, 9, 0, 1),      # Labor Day
            thanksgiving,                    # Thanksgiving Day
            thanksgiving + timedelta(days=1),
            observed(date(year, 12, 25)),    # Christmas Day
        })
    return {day for day in days if start <= day <= end}


def assignee_name(text, full_names):
    """Return the name of the person on support from an event title.

    The part saying whose day is covered is dropped, so "First1 for
    First2 Last2" gives "First1", and a shortened name is expanded when it
    matches exactly one full name used elsewhere on the calendar: "First1"
    or "First1 L." gives "First1 Last1", and "Shared MO" gives "Shared
    Middle Other".
    """
    name = COVER_WORDS.sub('', text).strip()
    words = name.replace('.', ' ').split()
    if not words:
        return text.strip()
    rest = ''.join(words[1:]).lower()
    matches = set()
    for full in full_names:
        full_words = full.split()
        if len(full_words) < 2 or full_words[0].lower() != words[0].lower():
            continue
        later = [word.lower() for word in full_words[1:]]
        if (''.join(word[0] for word in later).startswith(rest)
                or ''.join(later).startswith(rest)):
            matches.add(full)
    if len(matches) == 1:
        return matches.pop()
    return name


def parse_assignments(ics_text, start, end):
    """Read support assignments from an iCalendar feed.

    Recurring events are expanded and per-occurrence changes (edited or
    deleted occurrences) are applied, so a change made for travel is honored.
    UCAR holidays have no assignment, whatever the calendar says.

    @param ics_text contents of the calendar's iCal feed
    @param start first date to read, inclusive
    @param end last date to read, inclusive
    @returns dictionary mapping date to list of assignee names
    """
    import icalendar
    import recurring_ical_events

    calendar = icalendar.Calendar.from_ical(ics_text)

    # Full names written without cover wording anywhere in the calendar,
    # used to expand shortened names such as "Shared MO".
    full_names = set()
    for event in calendar.walk('VEVENT'):
        summary = str(event.get('SUMMARY', '')).strip()
        if summary.startswith(SUPPORT_PREFIX):
            text = summary[len(SUPPORT_PREFIX):].strip()
            if not COVER_WORDS.search(text) and '.' not in text:
                full_names.add(' '.join(text.split()))

    events = recurring_ical_events.of(calendar).between(
        start, end + timedelta(days=1))
    holidays = ucar_holidays(start, end)

    assignments = {}
    for event in events:
        if str(event.get('STATUS', '')).upper() == 'CANCELLED':
            continue
        summary = str(event.get('SUMMARY', '')).strip()
        if not summary.startswith(SUPPORT_PREFIX):
            continue
        text = summary[len(SUPPORT_PREFIX):].strip()
        if not text:
            continue
        name = assignee_name(text, full_names)

        first = _as_date(event.get('DTSTART').dt)
        dtend = event.get('DTEND')
        last = _as_date(dtend.dt) - timedelta(days=1) if dtend else first
        day = first
        while day <= max(first, last):
            if (start <= day <= end and day not in holidays
                    and name not in assignments.get(day, [])):
                assignments.setdefault(day, []).append(name)
            day += timedelta(days=1)
    return assignments


def _as_date(value):
    """Return the Mountain Time date of a date or datetime."""
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(MOUNTAIN)
        return value.date()
    return value


def read_assignments(start, end):
    """Read support assignments from the calendar named in the environment.

    The iCal address is read from METPLUS_SUPPORT_CALENDAR_ICS_URL, or a
    local file from METPLUS_SUPPORT_CALENDAR_ICS_FILE for testing.
    """
    path = os.environ.get('METPLUS_SUPPORT_CALENDAR_ICS_FILE')
    if path:
        text = Path(path).read_bytes()
    else:
        url = os.environ.get('METPLUS_SUPPORT_CALENDAR_ICS_URL')
        if not url:
            LOGGER.warning('No support calendar is configured, so no '
                           'assignee can be tagged')
            return {}
        with urllib.request.urlopen(url, timeout=60) as response:
            text = response.read()
    return parse_assignments(text, start, end)


# --------------------------------------------------------------------------
# GitHub
# --------------------------------------------------------------------------

DISCUSSION_FIELDS = """
  number title url body createdAt closed isAnswered
  category { name }
  author { login }
  authorAssociation
  answer { url }
"""

DISCUSSION_QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    discussion(number: $number) {
      %s
      comments(last: 100) {
        nodes {
          url body createdAt isAnswer authorAssociation
          author { login }
          replies(last: 100) {
            nodes {
              url body createdAt authorAssociation
              author { login }
            }
          }
        }
      }
    }
  }
}
""" % DISCUSSION_FIELDS

OPEN_DISCUSSIONS_QUERY = """
query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    discussions(first: 100, states: [OPEN], answered: false,
                orderBy: {field: UPDATED_AT, direction: DESC}) {
      nodes {
        %s
        comments(last: 50) {
          nodes {
            createdAt authorAssociation author { login }
            replies(last: 50) {
              nodes { createdAt authorAssociation author { login } }
            }
          }
        }
      }
    }
  }
}
""" % DISCUSSION_FIELDS

ANSWERED_DISCUSSIONS_QUERY = """
query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    discussions(first: 50, after: $cursor, answered: true,
                orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title url body createdAt
        category { name }
        answer { url body authorAssociation author { login } }
      }
    }
  }
}
"""


def github_graphql(query, variables):
    """Run a GitHub GraphQL query with the token in GITHUB_TOKEN."""
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        raise RuntimeError('GITHUB_TOKEN is not set')
    request = urllib.request.Request(
        GITHUB_GRAPHQL_URL,
        data=json.dumps({'query': query, 'variables': variables}).encode(),
        headers={'Authorization': 'bearer ' + token,
                 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.load(response)
    if result.get('errors'):
        raise RuntimeError('GraphQL error: {}'.format(result['errors']))
    return result['data']


def split_repository(repository):
    """Split owner/name into its parts."""
    owner, name = repository.split('/', 1)
    return {'owner': owner, 'name': name}


LABELING_QUERY = """
query($owner: String!, $name: String!, $number: Int!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    discussionCategories(first: 50) { nodes { name description } }
    discussion(number: $number) {
      category { name }
      labels(first: 50) { nodes { name } }
    }
    labels(first: 100, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes { name color description }
    }
  }
}
"""


def fetch_labeling(repository, number):
    """Return the categories and component labels a discussion could have.

    @returns dictionary with the discussion's category and labels, the
     discussion categories that are support requests, and the blue
     component labels, each as (name, description)
    """
    variables = split_repository(repository)
    variables.update(number=int(number), cursor=None)
    labels = []
    first = None
    while True:
        repo = github_graphql(LABELING_QUERY, variables)['repository']
        first = first or repo
        page = repo['labels']
        labels.extend(
            (label['name'], label.get('description') or '')
            for label in page['nodes']
            if (label.get('color') or '').lower() == COMPONENT_LABEL_COLOR
            and not RELEASE_LABEL.search(label['name']))
        if not page['pageInfo']['hasNextPage']:
            break
        variables['cursor'] = page['pageInfo']['endCursor']
    discussion = first.get('discussion') or {}
    return {
        'category': (discussion.get('category') or {}).get('name'),
        'labels': [label['name'] for label in
                   (discussion.get('labels') or {}).get('nodes', [])],
        'categories': [(category['name'], category.get('description') or '')
                       for category in first['discussionCategories']['nodes']
                       if not skip_category(category['name'])],
        'component_labels': sorted(labels, key=lambda item: item[0].lower()),
    }


def fetch_discussion(repository, number):
    """Return a discussion with all of its comments and replies."""
    variables = split_repository(repository)
    variables['number'] = int(number)
    return github_graphql(DISCUSSION_QUERY,
                          variables)['repository']['discussion']


def discussion_from_event(payload):
    """Convert a webhook discussion payload to the GraphQL field names."""
    discussion = payload['discussion']
    return {
        'number': discussion['number'],
        'title': discussion['title'],
        'url': discussion['html_url'],
        'body': discussion.get('body') or '',
        'createdAt': discussion['created_at'],
        'category': {'name': (discussion.get('category') or {}).get('name')},
        'author': {'login': (discussion.get('user') or {}).get('login')},
        'authorAssociation': discussion.get('author_association'),
    }


def all_posts(discussion):
    """Return every post in a discussion: the question, comments, replies.

    Each post is a dictionary with createdAt and authorAssociation, in
    chronological order.
    """
    posts = [discussion]
    for comment in (discussion.get('comments') or {}).get('nodes', []):
        posts.append(comment)
        posts.extend((comment.get('replies') or {}).get('nodes', []))
    return sorted(posts, key=lambda post: parse_time(post['createdAt']))


def latest_post(discussion):
    """Return the most recent post in a discussion."""
    return all_posts(discussion)[-1]


def waiting_on_team(discussion):
    """Return True if a discussion is waiting on a response from the team.

    It is waiting when it is open, not answered, in a handled category, and
    its most recent post is from a user outside the team.
    """
    if discussion.get('closed') or discussion.get('isAnswered'):
        return False
    if skip_category((discussion.get('category') or {}).get('name')):
        return False
    post = latest_post(discussion)
    return not is_team(post.get('authorAssociation'), login(post))


# --------------------------------------------------------------------------
# Slack
# --------------------------------------------------------------------------

class Slack:
    """Minimal Slack Web API client for the support channel.

    In dry-run mode, methods that write to Slack print their payload instead
    of sending it. Methods that only read still call Slack when a token is
    available, and otherwise behave as if nothing was found.
    """

    def __init__(self, token, channel, dry_run=False):
        self.token = token
        self.channel = channel
        self.dry_run = dry_run
        self._members = None
        if not dry_run and not (token and channel):
            raise RuntimeError('SLACK_BOT_TOKEN and SLACK_CHANNEL_ID must be '
                               'set unless running with --dry-run')

    @property
    def can_read(self):
        return bool(self.token and self.channel)

    def call(self, method, params, post=True):
        """Call a Slack Web API method and return the decoded response."""
        url = SLACK_API_URL + method
        headers = {'Authorization': 'Bearer ' + self.token}
        if post:
            data = json.dumps(params).encode()
            headers['Content-Type'] = 'application/json; charset=utf-8'
        else:
            url += '?' + urllib.parse.urlencode(params)
            data = None

        for attempt in range(3):
            request = urllib.request.Request(url, data=data, headers=headers)
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    result = json.load(response)
            except urllib.error.HTTPError as err:
                if err.code == 429 and attempt < 2:
                    delay = int(err.headers.get('Retry-After', '5'))
                    LOGGER.info('Slack rate limit on %s, retrying in %ss',
                                method, delay)
                    time.sleep(delay)
                    continue
                raise
            if not result.get('ok'):
                raise RuntimeError('Slack {} failed: {}'.format(
                    method, result.get('error')))
            return result
        raise RuntimeError('Slack {} was rate limited'.format(method))

    def post(self, text, thread_ts=None, metadata=None, mrkdwn=True,
             attachments=None):
        """Post a message, in a thread if thread_ts is set. Returns its ts.

        @param attachments list of (color, title, text) tuples, shown below
         the message as plain text beside a colored bar
        """
        params = {
            'channel': self.channel,
            'text': truncate(text, SLACK_TEXT_LIMIT),
            'mrkdwn': mrkdwn,
            'unfurl_links': False,
            'unfurl_media': False,
        }
        if thread_ts:
            params['thread_ts'] = thread_ts
        if metadata:
            params['metadata'] = metadata
        if attachments:
            params['attachments'] = [{
                'color': color,
                'title': title,
                'text': truncate(slack_escape(body), SLACK_TEXT_LIMIT),
                'fallback': title,
                'mrkdwn_in': [],
            } for color, title, body in attachments]
        if self.dry_run:
            print_dry_run('chat.postMessage', params)
            return DRYRUN_TS
        return self.call('chat.postMessage', params)['ts']

    def update(self, ts, text, metadata=None):
        """Replace the text of a message this app posted."""
        params = {'channel': self.channel, 'ts': ts, 'text': text}
        if metadata:
            params['metadata'] = metadata
        if self.dry_run:
            print_dry_run('chat.update', params)
            return
        self.call('chat.update', params)

    def find_thread(self, number, created_at):
        """Find the opening message for a discussion.

        Searches the channel near the discussion's creation time for a
        message whose metadata carries the discussion number, and then, if
        it was not found there, the channel's recent history, where the
        opening message of a discussion created before this workflow was in
        use is posted.

        @returns the message dictionary, or None if it was not found
        """
        if not self.can_read:
            LOGGER.info('No Slack token, so the thread for #%s is not '
                        'looked up', number)
            return None
        windows = [(created_at - THREAD_SEARCH_BEFORE,
                    created_at + THREAD_SEARCH_AFTER)]
        now = datetime.now(timezone.utc)
        if now > created_at + THREAD_SEARCH_AFTER:
            windows.append((max(created_at + THREAD_SEARCH_AFTER,
                                now - THREAD_SEARCH_RECENT), now))
        for oldest, latest in windows:
            message = self._search_history(number, oldest, latest)
            if message:
                return message
        return None

    def _search_history(self, number, oldest, latest):
        """Return the opening message for a discussion between two times."""
        params = {
            'channel': self.channel,
            'oldest': '{:.6f}'.format(oldest.timestamp()),
            'latest': '{:.6f}'.format(latest.timestamp()),
            'inclusive': 'true',
            'include_all_metadata': 'true',
            'limit': 200,
        }
        while True:
            result = self.call('conversations.history', params, post=False)
            for message in result.get('messages', []):
                if message_number(message, THREAD_EVENT) == number:
                    return message
            cursor = (result.get('response_metadata') or {}).get(
                'next_cursor')
            if not result.get('has_more') or not cursor:
                return None
            params['cursor'] = cursor

    def replies(self, ts):
        """Return the replies in a thread, including their metadata."""
        if not self.can_read or ts == DRYRUN_TS:
            return []
        params = {'channel': self.channel, 'ts': ts,
                  'include_all_metadata': 'true', 'limit': 200}
        messages = []
        while True:
            result = self.call('conversations.replies', params, post=False)
            messages.extend(result.get('messages', []))
            cursor = (result.get('response_metadata') or {}).get(
                'next_cursor')
            if not result.get('has_more') or not cursor:
                return messages
            params['cursor'] = cursor

    def members(self):
        """Return the workspace members, read once per run."""
        if self._members is None:
            self._members = []
            if not self.can_read:
                return self._members
            params = {'limit': 200}
            while True:
                result = self.call('users.list', params, post=False)
                self._members.extend(result.get('members', []))
                cursor = (result.get('response_metadata') or {}).get(
                    'next_cursor')
                if not cursor:
                    break
                params['cursor'] = cursor
        return self._members


def message_number(message, event_type):
    """Return the discussion number in a message's metadata, or None."""
    metadata = message.get('metadata') or {}
    if metadata.get('event_type') != event_type:
        return None
    number = (metadata.get('event_payload') or {}).get('number')
    try:
        return int(number)
    except (TypeError, ValueError):
        return None


def thread_metadata(number):
    """Return the metadata attached to a discussion's opening message."""
    return {'event_type': THREAD_EVENT, 'event_payload': {'number': number}}


def normalize_name(name):
    """Normalize a person's name for matching."""
    return re.sub(r'\s+', ' ', (name or '').strip()).casefold()


def find_member_id(name, slack, overrides):
    """Return the Slack member ID for an assignee name, or None.

    The name is looked up in the overrides first, then matched against the
    real name and display name of each active workspace member. A name that
    matches more than one member is not resolved.
    """
    for key, value in overrides.items():
        if normalize_name(key) == normalize_name(name):
            return value

    wanted = normalize_name(name)
    matches = set()
    for member in slack.members():
        if member.get('deleted') or member.get('is_bot'):
            continue
        profile = member.get('profile') or {}
        names = {normalize_name(member.get('real_name')),
                 normalize_name(profile.get('real_name')),
                 normalize_name(profile.get('display_name'))}
        if wanted in names:
            matches.add(member['id'])
    if len(matches) == 1:
        return matches.pop()
    if matches:
        LOGGER.warning('More than one Slack member is named %s', name)
    return None


def member_overrides():
    """Read the name to Slack member ID overrides from the environment."""
    text = os.environ.get('SLACK_MEMBER_IDS', '').strip()
    if not text:
        return {}
    try:
        overrides = json.loads(text)
    except json.JSONDecodeError:
        LOGGER.warning('SLACK_MEMBER_IDS is not valid JSON and is ignored')
        return {}
    if not isinstance(overrides, dict):
        LOGGER.warning('SLACK_MEMBER_IDS is not a JSON object and is ignored')
        return {}
    return overrides


def mention_assignees(names, slack, overrides):
    """Return Slack text that tags each assignee, and any problems found."""
    mentions = []
    problems = []
    for name in names:
        member_id = find_member_id(name, slack, overrides)
        if member_id:
            mentions.append('<@{}>'.format(member_id))
        else:
            mentions.append(name)
            problems.append('No Slack member was found for {}, so they were '
                            'not tagged.'.format(name))
    if len(names) > 1:
        problems.append('More than one `{}` event was found on the same day '
                        '({}). Please correct the calendar.'.format(
                            SUPPORT_PREFIX, ', '.join(names)))
    return ' and '.join(mentions), problems


# --------------------------------------------------------------------------
# Message text
# --------------------------------------------------------------------------

def truncate(text, limit):
    """Shorten text to at most limit characters."""
    text = text or ''
    if len(text) <= limit:
        return text
    return text[:limit - 1].rstrip() + '…'


def excerpt(text):
    """Return a short single-paragraph excerpt of a post for Slack."""
    return truncate(re.sub(r'\s+', ' ', text or '').strip(), EXCERPT_LENGTH)


def slack_escape(text):
    """Escape the characters Slack treats as markup."""
    return (text or '').replace('&', '&amp;').replace(
        '<', '&lt;').replace('>', '&gt;')


def quote(text):
    """Format text as a Slack block quote."""
    return '\n'.join('>' + line for line in slack_escape(text).split('\n'))


def login(post):
    """Return the GitHub login of a post's author."""
    return (post.get('author') or post.get('user') or {}).get(
        'login') or 'unknown'


def opening_text(discussion, due_line):
    """Return the text of a discussion's opening message."""
    return '*<{}|#{} {}>*\nCategory: {} | Posted by {}\n{}'.format(
        discussion['url'], discussion['number'],
        slack_escape(discussion['title']).replace('|', '/'),
        slack_escape((discussion.get('category') or {}).get('name')),
        slack_escape(login(discussion)), due_line)


def assignee_line(due, names, slack, overrides):
    """Return the opening message's assignee line and any problems found."""
    if not due or not names:
        problem = ('No `{}` assignment was found on the calendar in the {} '
                   'days after this discussion was posted, so nobody was '
                   'tagged. Please pick it up by hand.'.format(
                       SUPPORT_PREFIX, LOOKAHEAD_DAYS))
        return ('Initial response due: no support assignee was found on the '
                'calendar', [problem])
    mention, problems = mention_assignees(names, slack, overrides)
    return 'Initial response due {} from {}'.format(
        format_day(due), mention), problems


# --------------------------------------------------------------------------
# Work directory shared between the steps of a run
# --------------------------------------------------------------------------

def write_discussion_file(context_dir, discussion, follow_up=None):
    """Write the discussion for Claude to read, and return its path.

    @param follow_up URL of the comment to respond to, or None to respond to
     the original question
    """
    input_dir = Path(context_dir) / INPUT_DIR_NAME
    input_dir.mkdir(parents=True, exist_ok=True)

    lines = [
        '# {}'.format(discussion['title']),
        '',
        '- Discussion: {}'.format(discussion['url']),
        '- Category: {}'.format(
            (discussion.get('category') or {}).get('name')),
        '- Posted by: {} ({}) at {}'.format(
            login(discussion), role(discussion),
            format_time(parse_time(discussion['createdAt']))),
        '',
        '## Question',
        '',
        discussion.get('body') or '',
    ]
    for post in all_posts(discussion)[1:]:
        lines.extend([
            '',
            '## {} by {} ({}) at {}{}'.format(
                'Reply' if 'replies' not in post else 'Comment',
                login(post), role(post),
                format_time(parse_time(post['createdAt'])),
                ' [ACCEPTED ANSWER]' if post.get('isAnswer') else ''),
            '',
            '- Link: {}'.format(post.get('url')),
            '',
            post.get('body') or '',
        ])
    lines.extend(['', '## What to draft', ''])
    if follow_up:
        lines.append('Draft a response to the most recent post from the '
                     'user, at {}.'.format(follow_up))
    else:
        lines.append('Draft the initial response to the question.')

    path = input_dir / DISCUSSION_FILE_NAME
    path.write_text('\n'.join(lines) + '\n')
    return path


def write_labeling_file(context_dir, repository, number):
    """Write the categories and component labels for Claude to choose from.

    These come from the repository, not from the discussion's author. If
    they cannot be read, the file says so, and the draft goes ahead.
    """
    path = Path(context_dir) / INPUT_DIR_NAME / LABELING_FILE_NAME
    try:
        labeling = fetch_labeling(repository, number)
    except Exception as error:  # A failure here must not stop the draft
        LOGGER.warning('Could not read the categories and labels: %s', error)
        path.write_text('The discussion categories and labels could not be '
                        'read. Base the category and label lines on the '
                        'discussion alone, and say so.\n')
        return path

    lines = [
        '# Discussion category and component labels',
        '',
        '- Current category: {}'.format(labeling['category']),
        '- Current labels: {}'.format(
            ', '.join(labeling['labels']) or 'none'),
        '',
        '## Categories',
        '',
    ]
    lines.extend('- {}: {}'.format(name, description) if description
                 else '- {}'.format(name)
                 for name, description in labeling['categories'])
    lines.extend(['', '## Component labels (blue)', ''])
    lines.extend('- {}: {}'.format(name, description) if description
                 else '- {}'.format(name)
                 for name, description in labeling['component_labels'])
    path.write_text('\n'.join(lines) + '\n')
    return path


def role(post):
    """Describe whether a post's author is on the METplus team."""
    if is_team(post.get('authorAssociation'), login(post)):
        return 'METplus team member'
    return 'user'


def write_state(context_dir, state):
    """Save the state needed by the post-draft step."""
    input_dir = Path(context_dir) / INPUT_DIR_NAME
    input_dir.mkdir(parents=True, exist_ok=True)
    (input_dir / STATE_FILE_NAME).write_text(json.dumps(state, indent=2))


def read_state(context_dir):
    """Read the state saved by the prepare step."""
    return json.loads(
        (Path(context_dir) / INPUT_DIR_NAME / STATE_FILE_NAME).read_text())


def set_output(name, value):
    """Set a GitHub Actions step output, or log it when run locally."""
    output = os.environ.get('GITHUB_OUTPUT')
    if output:
        with open(output, 'a') as handle:
            handle.write('{}={}\n'.format(name, value))
    LOGGER.info('Output %s=%s', name, value)


def print_dry_run(method, params):
    """Print a Slack call that dry-run mode did not send."""
    print('--- DRY RUN: Slack {} ---'.format(method))
    print(json.dumps(params, indent=2, ensure_ascii=False))


# --------------------------------------------------------------------------
# Subcommands
# --------------------------------------------------------------------------

def find_or_fallback(slack, discussion):
    """Return the ts of a discussion's thread, posting a new one if needed.

    The fallback covers discussions created before this workflow went live.
    """
    created_at = parse_time(discussion['createdAt'])
    message = slack.find_thread(discussion['number'], created_at)
    # A comment posted moments after the discussion can arrive before the
    # run for the new discussion has posted its opening message.
    for _ in range(THREAD_RETRIES):
        if message or not slack.can_read or (
                datetime.now(timezone.utc) - created_at > THREAD_RETRY_AGE):
            break
        LOGGER.info('Waiting for the opening message for #%s',
                    discussion['number'])
        time.sleep(THREAD_RETRY_DELAY)
        message = slack.find_thread(discussion['number'], created_at)
    if message:
        return message['ts'], message
    LOGGER.info('No Slack thread found for #%s, posting a new message',
                discussion['number'])
    text = opening_text(discussion, '_This discussion was posted before it '
                                    'was tracked in this channel._')
    return slack.post(
        text, metadata=thread_metadata(discussion['number'])), None


def prepare(args, slack):
    """Handle a discussion event and decide whether to draft a response."""
    if args.event_path:
        payload = json.loads(Path(args.event_path).read_text())
    else:
        payload = {}

    if args.discussion_number:
        discussion = fetch_discussion(args.repository, args.discussion_number)
    else:
        discussion = discussion_from_event(payload)

    category = (discussion.get('category') or {}).get('name')
    if skip_category(category):
        LOGGER.info('Skipping #%s in category %s', discussion['number'],
                    category)
        set_output('draft', 'false')
        return

    handler = {
        'created': prepare_created,
        'comment': prepare_comment,
        'answered': prepare_answered,
        'unanswered': prepare_answered,
    }[args.action]
    draft = handler(args, slack, discussion, payload)
    set_output('draft', 'true' if draft else 'false')


def prepare_created(args, slack, discussion, payload):
    """Post the opening message for a new discussion."""
    created_at = parse_time(discussion['createdAt'])
    start = posting_day(created_at)
    assignments = read_assignments(
        start, start + timedelta(days=LOOKAHEAD_DAYS))
    due = due_date(created_at, assignments)
    line, problems = assignee_line(due, assignments.get(due, []), slack,
                                   member_overrides())

    ts = slack.post(opening_text(discussion, line),
                    metadata=thread_metadata(discussion['number']))
    for problem in problems:
        slack.post(':warning: ' + problem, thread_ts=ts)

    write_state(args.context_dir, {'number': discussion['number'],
                                   'thread_ts': ts, 'kind': 'initial'})
    # The initial response answers the question alone. When this is run by
    # hand on an existing discussion, leave out any comments posted since,
    # which may already contain the answer.
    write_discussion_file(args.context_dir,
                          dict(discussion, comments={'nodes': []}))
    write_labeling_file(args.context_dir, args.repository,
                        discussion['number'])
    return True


def prepare_comment(args, slack, discussion, payload):
    """Post a comment from a user outside the team in the thread."""
    comment = payload.get('comment')
    if comment is None:
        # Run by hand: respond to the most recent post.
        full = fetch_discussion(args.repository, discussion['number'])
        post = latest_post(full)
        comment = {'html_url': post.get('url'), 'body': post.get('body'),
                   'author_association': post.get('authorAssociation'),
                   'user': post.get('author')}
    if is_team(comment.get('author_association'), login(comment)):
        LOGGER.info('Skipping comment from team member %s', login(comment))
        return False

    ts, _ = find_or_fallback(slack, discussion)
    slack.post('New comment from {}: <{}|view on GitHub>\n{}'.format(
        slack_escape(login(comment)), comment['html_url'],
        quote(excerpt(comment.get('body')))), thread_ts=ts)

    full = fetch_discussion(args.repository, discussion['number'])
    write_state(args.context_dir, {'number': discussion['number'],
                                   'thread_ts': ts, 'kind': 'follow-up'})
    write_discussion_file(args.context_dir, full,
                          follow_up=comment['html_url'])
    write_labeling_file(args.context_dir, args.repository,
                        discussion['number'])
    return True


def prepare_answered(args, slack, discussion, payload):
    """Record that a discussion was marked, or unmarked, as answered."""
    ts, message = find_or_fallback(slack, discussion)
    if args.action == 'answered':
        answer = payload.get('answer') or {}
        slack.post(':white_check_mark: Marked as answered. Answer by {}: '
                   '<{}|view on GitHub>\n{}'.format(
                       slack_escape(login(answer)), answer.get('html_url'),
                       quote(excerpt(answer.get('body')))), thread_ts=ts)
    else:
        slack.post('The answer was unmarked, so this discussion is open '
                   'again.', thread_ts=ts)

    if message:
        text = message.get('text', '')
        marked = text.startswith(ANSWERED_MARK)
        if args.action == 'answered' and not marked:
            slack.update(ts, ANSWERED_MARK + text,
                         thread_metadata(discussion['number']))
        elif args.action == 'unanswered' and marked:
            slack.update(ts, text[len(ANSWERED_MARK):],
                         thread_metadata(discussion['number']))
    return False


def draft(args):
    """Run Claude Code to draft a response, and write it to a file.

    Claude runs in the context directory with only the read-only Read, Grep,
    and Glob tools. Its environment holds nothing but the Claude credential,
    so no GitHub or Slack token is within its reach.
    """
    context_dir = Path(args.context_dir).resolve()
    held = set_aside_past(context_dir, read_state(context_dir)['number'])
    prompt = PROMPT_FILE.read_text()
    # --restricted removes every tool that runs commands or code, ignores
    # settings files, and confines the file tools to the working directory,
    # so Claude cannot read anything outside the context directory.
    command = [
        args.claude, '-p', prompt,
        '--restricted',
        '--tools', 'Read,Grep,Glob',
        '--max-turns', str(args.max_turns),
        '--output-format', 'text',
        '--no-session-persistence',
        '--strict-mcp-config',
    ]
    if args.model:
        command.extend(['--model', args.model])

    env = {key: os.environ[key] for key in (
        'PATH', 'HOME', 'USER', 'LOGNAME', 'LANG', 'CLAUDE_CODE_OAUTH_TOKEN',
        'ANTHROPIC_API_KEY') if os.environ.get(key)}

    LOGGER.info('Running Claude Code in %s', context_dir)
    started = time.monotonic()
    try:
        result = subprocess.run(command, cwd=context_dir, env=env,
                                stdin=subprocess.DEVNULL,
                                capture_output=True, text=True,
                                timeout=args.timeout)
    finally:
        restore_past(context_dir, held)
    LOGGER.info('Claude Code finished in %.0fs with exit status %s',
                time.monotonic() - started, result.returncode)
    if result.stderr:
        LOGGER.info('Claude Code stderr:\n%s', result.stderr.strip())

    text = result.stdout.strip()
    if result.returncode != 0 or not text:
        LOGGER.error('Claude Code output:\n%s', text)
        raise RuntimeError('Claude Code did not produce a draft')
    path = context_dir / INPUT_DIR_NAME / DRAFT_FILE_NAME
    path.write_text(text + '\n')
    print(text)


def post_draft(args, slack):
    """Post the draft, or a note that drafting failed, in the thread."""
    state = read_state(args.context_dir)
    path = Path(args.context_dir) / INPUT_DIR_NAME / DRAFT_FILE_NAME
    which = 'follow-up' if state.get('kind') == 'follow-up' else 'initial'
    reply, notes = split_draft(path.read_text() if path.is_file() else '')
    if reply:
        # One message: the reply beside an orange bar, ready to copy, and
        # any notes for the reviewer beside a gray bar below it.
        attachments = [(REPLY_COLOR, 'Proposed reply (GitHub Markdown)',
                        reply)]
        if notes:
            attachments.append((NOTES_COLOR, "Claude's notes for the "
                                'reviewer (not part of the reply)', notes))
        slack.post(':robot_face: *AI-generated draft of the {} response, for '
                   'staff review.* It has not been posted to GitHub. Check '
                   'it, correct it, and paste the text beside the orange bar '
                   'into the discussion.'.format(which),
                   thread_ts=state['thread_ts'], attachments=attachments)
    else:
        slack.post(':warning: Claude could not draft the {} response for '
                   'this discussion. See the workflow log at {}.'.format(
                       which, run_url()), thread_ts=state['thread_ts'])


NOTES_HEADING = re.compile(r'^\W*notes for the reviewer\W*$',
                           re.IGNORECASE | re.MULTILINE)

TAGGED = re.compile(r'^[ \t]*<reply>[ \t]*\n(?P<body>.*?)'
                    r'^[ \t]*</reply>[ \t]*$', re.MULTILINE | re.DOTALL)
TAGGED_NOTES = re.compile(r'^[ \t]*<notes>[ \t]*\n(?P<body>.*?)'
                          r'(^[ \t]*</notes>[ \t]*$|\Z)',
                          re.MULTILINE | re.DOTALL)

# A short opening paragraph about the draft itself, such as "Here's my
# draft reply:", set off from the reply by a horizontal rule.
PREAMBLE = re.compile(r'\A\s*(?P<text>[^\n]{1,400})\n\s*\n?\s*'
                      r'(-{3,}|\*{3,}|_{3,})\s*\n')


def split_draft(text):
    """Split Claude's output into the reply and its notes for the reviewer.

    The prompt asks for the reply between <reply> and </reply> lines and
    the notes between <notes> and </notes> lines, so that anything Claude
    says about its own work is left out. Output without those tags is split
    at a "Notes for the reviewer:" line instead.

    @returns (reply, notes), with notes empty when there are none
    """
    text = (text or '').replace('\r\n', '\n')
    reply = TAGGED.search(text)
    if reply:
        rest = text[reply.end():]
        notes = TAGGED_NOTES.search(rest)
        if notes:
            rest = notes.group('body')
        rest = NOTES_HEADING.sub('', rest, count=1)
        return reply.group('body').strip(), rest.strip()
    preamble = PREAMBLE.match(text)
    if preamble and 'draft' in preamble.group('text').lower():
        text = text[preamble.end():]
    match = NOTES_HEADING.search(text)
    if not match:
        return text.strip(), ''
    reply = text[:match.start()].rstrip()
    # Drop a horizontal rule separating the reply from the notes.
    reply = re.sub(r'\n\s*(-{3,}|\*{3,}|_{3,})\s*$', '', reply).strip()
    return reply, text[match.end():].strip()


def run_url():
    """Return the URL of the current workflow run, if known."""
    server = os.environ.get('GITHUB_SERVER_URL', 'https://github.com')
    repository = os.environ.get('GITHUB_REPOSITORY')
    run_id = os.environ.get('GITHUB_RUN_ID')
    if repository and run_id:
        return '{}/{}/actions/runs/{}'.format(server, repository, run_id)
    return '(unknown)'


def remind(args, slack):
    """Remind assignees about discussions waiting on the team."""
    now = (parse_time(args.now) if args.now
           else datetime.now(timezone.utc)).astimezone(MOUNTAIN)
    today = now.date()
    if now.hour < CUTOFF_HOUR and not args.any_time:
        LOGGER.info('It is %s, before %d:00 Mountain Time, so no reminders '
                    'are sent', format_time(now), CUTOFF_HOUR)
        return

    assignments = read_assignments(
        today - timedelta(days=REMINDER_MAX_AGE_DAYS + LOOKAHEAD_DAYS),
        today + timedelta(days=LOOKAHEAD_DAYS))
    if not assignments.get(today) and not args.any_time:
        LOGGER.info('%s has no support assignment (a weekend or UCAR '
                    'holiday), so no reminders are sent',
                    format_day(today))
        return

    data = github_graphql(OPEN_DISCUSSIONS_QUERY,
                          split_repository(args.repository))
    discussions = data['repository']['discussions']['nodes']
    overrides = member_overrides()
    oldest = now - timedelta(days=REMINDER_MAX_AGE_DAYS)
    for discussion in discussions:
        reminder = reminder_for(discussion, assignments, today, oldest)
        if not reminder:
            continue
        due, latest = reminder
        message = slack.find_thread(discussion['number'],
                                    parse_time(discussion['createdAt']))
        if not message:
            if slack.dry_run:
                message = {'ts': DRYRUN_TS}
            else:
                LOGGER.info('#%s has no Slack thread, so no reminder is sent',
                            discussion['number'])
                continue
        if already_reminded(slack.replies(message['ts']), today):
            LOGGER.info('#%s was already reminded today',
                        discussion['number'])
            continue

        names = assignments.get(due, [])
        if names:
            mention, _ = mention_assignees(names, slack, overrides)
        else:
            mention = 'the support team'
        slack.post(
            ':alarm_clock: Reminder for {}: this discussion has been waiting '
            'on a team response since {}. The response was due {}.'.format(
                mention, format_time(parse_time(latest['createdAt'])),
                format_day(due)),
            thread_ts=message['ts'],
            metadata={'event_type': REMINDER_EVENT,
                      'event_payload': {'number': discussion['number'],
                                        'date': today.isoformat()}})


def reminder_for(discussion, assignments, today, oldest):
    """Decide whether a discussion needs a reminder today.

    @returns (due date, latest post) when a reminder is needed, else None
    """
    if parse_time(discussion['createdAt']) < oldest:
        return None
    if not waiting_on_team(discussion):
        return None
    latest = latest_post(discussion)
    due = due_date(parse_time(latest['createdAt']), assignments)
    if due is None or due > today:
        return None
    return due, latest


def already_reminded(replies, today):
    """Return True if a thread already has today's reminder."""
    for reply in replies:
        metadata = reply.get('metadata') or {}
        if (metadata.get('event_type') == REMINDER_EVENT and
                (metadata.get('event_payload') or {}).get('date') ==
                today.isoformat()):
            return True
    return False


def export_past(args):
    """Write past discussions with an accepted answer from the team."""
    out_dir = Path(args.context_dir) / PAST_DIR_NAME
    out_dir.mkdir(parents=True, exist_ok=True)
    variables = split_repository(args.repository)
    variables['cursor'] = None
    written = 0
    while True:
        page = github_graphql(ANSWERED_DISCUSSIONS_QUERY,
                              variables)['repository']['discussions']
        for discussion in page['nodes']:
            answer = discussion.get('answer') or {}
            if not is_team(answer.get('authorAssociation'), login(answer)):
                continue
            text = '\n'.join([
                '# {}'.format(discussion['title']),
                '',
                '- Discussion: {}'.format(discussion['url']),
                '- Category: {}'.format(
                    (discussion.get('category') or {}).get('name')),
                '- Posted: {}'.format(discussion['createdAt'][:10]),
                '',
                '## Question',
                '',
                discussion.get('body') or '',
                '',
                '## Accepted answer by {}'.format(login(answer)),
                '',
                '- Link: {}'.format(answer.get('url')),
                '',
                answer.get('body') or '',
            ])
            path = out_dir / 'discussion_{}.md'.format(discussion['number'])
            path.write_text(text + '\n')
            written += 1
        if not page['pageInfo']['hasNextPage']:
            break
        variables['cursor'] = page['pageInfo']['endCursor']
    LOGGER.info('Wrote %d past discussions to %s', written, out_dir)


def set_aside_past(context_dir, number):
    """Move the discussion being answered out of the past discussions.

    It is moved outside the context directory, where Claude cannot read it,
    and restore_past puts it back, so the day's cache of past discussions,
    saved when the job ends, still holds it.

    @returns the path it was moved to, or None if it was not there
    """
    path = Path(context_dir) / PAST_DIR_NAME / 'discussion_{}.md'.format(
        number)
    if not path.exists():
        return None
    held = Path(tempfile.mkdtemp()) / path.name
    shutil.move(str(path), str(held))
    return held


def restore_past(context_dir, held):
    """Put back a past discussion moved aside by set_aside_past."""
    if held:
        target = Path(context_dir) / PAST_DIR_NAME / held.name
        shutil.move(str(held), str(target))
        held.parent.rmdir()


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------

def make_parser():
    """Build the command line parser."""
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--dry-run', action='store_true',
                        help='print Slack messages instead of posting them')
    parser.add_argument('--repository',
                        default=os.environ.get('GITHUB_REPOSITORY',
                                               'dtcenter/METplus'),
                        help='owner/name of the repository')
    parser.add_argument('--context-dir', default='context',
                        help='directory Claude reads, holding the '
                             'documentation and the discussion')
    sub = parser.add_subparsers(dest='command', required=True)

    prep = sub.add_parser('prepare', help='handle a discussion event')
    prep.add_argument('action', choices=['created', 'comment', 'answered',
                                         'unanswered'])
    prep.add_argument('--event-path',
                      default=os.environ.get('GITHUB_EVENT_PATH'),
                      help='webhook payload of the triggering event')
    prep.add_argument('--discussion-number', type=int,
                      help='read this discussion from GitHub instead of the '
                           'event payload')

    drafting = sub.add_parser('draft', help='draft a response with Claude')
    drafting.add_argument('--claude', default='claude',
                          help='Claude Code executable')
    drafting.add_argument('--model', default=os.environ.get('CLAUDE_MODEL'),
                          help='Claude model to use')
    drafting.add_argument('--max-turns', type=int, default=30)
    drafting.add_argument('--timeout', type=int, default=900,
                          help='seconds to wait for Claude Code')

    sub.add_parser('post-draft', help='post the draft in Slack')

    reminders = sub.add_parser('remind', help='send reminders')
    reminders.add_argument('--now', help='ISO 8601 time to use as now')
    reminders.add_argument('--any-time', action='store_true',
                           help='send reminders even before 5pm or on a day '
                                'with no support assignment')

    sub.add_parser('export-past', help='export past discussions')
    return parser


def main(argv=None):
    logging.basicConfig(level=logging.INFO,
                        format='%(levelname)s: %(message)s')
    args = make_parser().parse_args(argv)

    if args.command == 'draft':
        draft(args)
        return
    if args.command == 'export-past':
        export_past(args)
        return

    slack = Slack(os.environ.get('SLACK_BOT_TOKEN'),
                  os.environ.get('SLACK_CHANNEL_ID'), dry_run=args.dry_run)
    if args.command == 'prepare':
        prepare(args, slack)
    elif args.command == 'post-draft':
        post_draft(args, slack)
    elif args.command == 'remind':
        remind(args, slack)


if __name__ == '__main__':
    main()
