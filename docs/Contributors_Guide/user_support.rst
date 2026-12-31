************
User Support
************

Support for the METplus components is provided through the
`METplus GitHub Discussions Forum <https://github.com/dtcenter/METplus/discussions>`_.
Discussions is a collaborative communication forum, where the METplus
community can ask and answer questions, gather feedback, and share tips and
tricks. Discussions are categorized to help community members find related
discussions and begin conversations in the right place. 


Support Responsibilities
========================

Staff members take turns monitoring Discussions throughout the week. Each
workday's assignee is recorded on the shared METplus team Google Calendar as
an all-day event titled **METplus Support: <Name>**.

All support members should follow up on existing Discussions in
which they are assigned (i.e., tagged).

The responsibilities for each assignee are described below.

.. _user_support_slack:

Slack Notifications and Draft Responses
---------------------------------------

The :ref:`cg-ci-discussion-slack` workflow posts each new discussion to the
**#metplus-user-support** channel of the DTCenter Slack workspace
(dtcenter-projects.slack.com). Everything
about a discussion stays in one Slack thread:

* The opening message links to the discussion, tags the support assignee, and
  gives the date the initial response is due. A discussion posted before 5pm
  Mountain Time is due the next workday, and one posted at or after 5pm the
  workday after that, so Monday's assignee covers Thursday 5pm to Sunday 5pm.

* Below it, a message labeled **AI-generated draft** holds a draft response
  written by Claude from the METplus documentation and past discussions:

  * It is **never** posted to GitHub. Check it, correct anything that is
    wrong or unsupported, and post the reply on the discussion yourself.

  * Copy only the text beside the **orange** bar. It is GitHub Markdown,
    ready to paste into the discussion.

  * Read the notes beside the **gray** bar, but never paste them into the
    discussion. They begin with a recommended category and the blue
    component labels to add (see :ref:`actions_new_discussions`), followed
    by any claims to double check.

* New comments from users outside the team are added to the thread, each
  with a draft of a follow-up response.

* When the discussion is marked as answered, a note is added to the thread
  and the opening message is marked **Answered**.

* At 5pm Mountain Time on each workday, a reminder is posted in the thread of
  any discussion that has reached its due date and is still waiting on the
  team, tagging the assignee for that date. Replying on GitHub, or marking an
  answer, stops the reminders.

The calendar determines who is tagged, so keep it current:

* When someone covers another person's day, change that day's event to name
  the person covering, e.g. **METplus Support: <Name1> for <Name2>**. Wording
  after *for*, *sub*, *covering*, *swap*, or an opening parenthesis is
  ignored, and a first name, or a first name and initials, is enough when it
  identifies one person on the calendar.

* The ten UCAR holidays are skipped automatically, even though the weekly
  events remain on the calendar, so a discussion due on a holiday is due the
  next workday instead.


Review the Tips/Tricks Page
---------------------------

Review the `Tips/Tricks <https://github.com/dtcenter/METplus/discussions/categories/tips-tricks>`_
page.

The Tips/Tricks page is for discussion only and does not have the ability to
have an *answer* assigned to it. Check for any new discussions that have been
added by users that are actually questions. If there are, move the discussion
to a more appropriate category so that it can be found when filtering for
unanswered discussions.  Please note that if the discussions have been
filtered by "Unanswered" and the Tips/Tricks category is selected, no results
will be found because these discussions are not answerable.

If a new tip or trick has been added, please review the addition.  Consider
adding any comments to add detail or clarify, and thank the user for their
contribution.

Review the Unanswered Discussions
---------------------------------

Review the `unanswered discussions <https://github.com/dtcenter/METplus/discussions?discussions_q=is%3Aunanswered>`_.

* For new discussions that have been posted on the current day (i.e., since last midnight):

  * If the issue is time sensitive (i.e., related to an upcoming training series
    session) or from a user with priority support, take action.  See :ref:`actions_new_discussions`.

  * Otherwise, leave the discussion unanswered until the next day to allow the
    user community time to respond.

* For new discussions that have 0 responses and were posted the previous day:

  * Take action. See :ref:`actions_new_discussions`.

* Remaining unanswered discussions:

  * Review the latest on discussion history to see if any additional action is
    required.

    * If an obvious answer exists, consider marking it as the answer and
      locking the discussion to prevent future posts, and then close it. See
      :ref:`lock_discussions`.

    * If the user has not responded in 7 or more days, consider following up to
      see if the user's issue is resolved or if they need more assistance. If
      the user has not responded in two weeks, close the discussion with a comment
      indicating that it is our policy to close discussions after two weeks of
      inactivity.

    * If unsure how to proceed, post in the User Support Slack channel of
      dtcenter-projects.slack.com tagging the person who has been assisting the user.

Review Answered Discussions that are Unlocked
---------------------------------------------

Review `answered discussions that are unlocked <https://github.com/dtcenter/METplus/discussions?discussions_q=is%3Aanswered+is%3Aunlocked>`_.

If there is any recent activity on an **answered** question that indicates the
questioner is satisfied with the response, click on the button to **lock** the
discussion to prevent future activity. See :ref:`lock_discussions`.
      
.. _actions_new_discussions:

Actions for Handling New Discussions
------------------------------------

* Check to see if the discussion should be reassigned from its current category
  to some other category.

* Review the labels and pick at least one of the blue ones ("component:" and/or
  repository-specific - e.g., "MET:", "METplus:", etc.) to further categorize it.

* If the organization or institution with which the user is affiliated is known,
  select the appropriate "requestor:" label to further categorize it. If the
  organization or institution is unknown, ask the user something like:
  *Can you please let us know the organization or institution with which you're
  affiliated, so we can add a "requestor" label to this discussion to help us
  keep track of the support we provide?*

* If the user needs to provide the support team with data, refer them to the
  `How to Send Us Data post <https://github.com/dtcenter/METplus/discussions/954>`_.
  If the user sends data through the Google form link, that data is stored in
  the METplus Team Drive
  `here <https://accounts.google.com/v3/signin/identifier?continue=https%3A%2F%2Fdrive.google.com%2Fdrive%2Ffolders%2F1OvYqQwKWV5rB6JHBM-Ljyb4es93vFx_U&dsh=S-1338392620%3A1784849539105088&followup=https%3A%2F%2Fdrive.google.com%2Fdrive%2Ffolders%2F1OvYqQwKWV5rB6JHBM-Ljyb4es93vFx_U&osid=1&passive=1209600&service=wise&flowName=GlifWebSignIn&flowEntry=ServiceLogin&ifkv=Ac50bxvfjB133pohqSswysa-gB26xKTVs5DVazsNYnmi9MLviyCNonTYBIQyMZbghfh3Gd8-cyNY>`_.
  Move the data to a shared location on the project machine **seneca** by creating
  a directory on **seneca** at **/d1/projects/METplus/discussions/** with the
  METplus Discussion number (e.g., 2978) and copying the data to that location. Once
  the data is copied to **seneca**, delete the data from the team drive.
  
* Ensure the discussion is answered:

  * If you can answer it yourself, do so.

  * If the question is due to unclear or insufficient documentation, please fix
    the documentation and point the user to the updated version.

  * If you can answer it with help from someone, post to the User Support Slack
    channel of dtcenter-projects.slack.com, asking for advice.

  * If it would be better to have someone else answer, coordinate in the User
    Support Slack channel of dtcenter-projects.slack.com or comment on the discussion
    with something like:
      
    *@<fill in username> would be the best person to address your question
    and should respond within a couple of days.*

    If it is obvious that test data will be needed, please ask the user to
    send that data, pointing them to the
    `How to Send Us Data <https://github.com/dtcenter/METplus/discussions/954>`_
    discussions post and asking them to let you know once they have uploaded it.

.. _lock_discussions:


How to Lock a Discussion
------------------------

If an obvious answer exists and it is apparent the questioner is satisfied
with the response, consider posting something like the following before locking
the discussion:

*I'm going to lock and close this conversation to prevent future posts. Our
team has decided that once discussions have been answered, we'll lock them to
encourage users to ask new questions in new discussions rather than posting
to old ones. Hopefully that'll make the questions/answers easier for other
users to follow. So if/when more issues/questions arise, please feel free
to start a new discussion.*

If there is no answer selected and no indication that the questioner is
satisfied with the response, follow up, requesting that the user mark
the best answer so we can lock and close the discussion. The following
text may need to be modified to match a specific situation, but this is
a good starting point as an example:

*I'd like to mark this discussion as being answered, and lock and close it,
to prevent future posts. That's how we encourage users to create new
discussions for new questions. But I wanted to give you an opportunity to
comment on it before doing so. Please feel free to select one of the
responses as being the best answer to your original question. That'll help
future users with similar questions find answers.*

or

*I wanted to check in with you about the initial discussion you submitted.
We were able to provide some guidance for you on <MONTH DAY>, but haven't
heard back if the suggested actions helped. If it did, or if you found a
different way of accomplishing your goal, we'd appreciate hearing from you.
If you have additional questions on this, we can try to find a solution;
otherwise we'll choose an answer, and lock and close this discussion due
to inactivity.*

If following up on discussions where the user hasn't responded back in two
weeks, consider posting something like the following before locking and closing
the discussion, filling in the MONTH and DAY below:

*We were able to provide some guidance for you on <MONTH DAY>, regarding the
initial discussion you submitted, but we haven't heard back if the suggested
actions helped. It is our
`policy <https://github.com/dtcenter/METplus/discussions/939>`_ to lock and
close discussions after two weeks of inactivity.*

GitHub users with sufficient permissions in the METplus repository should see a
"Lock conversation" link on the right side navigation of each Discussions page
and a "Close discussion" button at the bottom of the page under the comment
box.
  
  
