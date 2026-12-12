# Purpose: Database interaction and data retrieval
# Provides functions for accessing and managing application data stored in MySQL

from . import database

def get_items():
    cursor = database.connection.cursor()
    cursor.execute("SELECT * FROM Item")
    items = cursor.fetchall()
    cursor.close()
    return items


def get_item(item_id):
    cursor = database.connection.cursor()
    cursor.execute("SELECT * FROM Item WHERE itemID = %s", (item_id,))
    item = cursor.fetchone()
    cursor.close()
    return item

# Item labels are joined to the Item table through the ItemLabel table, so we need to join all three tables to get the labels for a given item
def get_item_labels(item_id):
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT CulturalLabel.labelId, CulturalLabel.labelName, CulturalLabel.labelDescription
    FROM CulturalLabel
    JOIN ItemLabel
    ON CulturalLabel.labelId = ItemLabel.labelId
    WHERE ItemLabel.itemId = %s
    """, (item_id,))
    labels = cursor.fetchall()
    cursor.close()
    return labels

# Users use their email to login, so we need to be able to get a user by their email address
def get_user_by_email(email):
    cursor = database.connection.cursor()
    cursor.execute("SELECT * FROM AppUser WHERE email = %s", (email,))
    user = cursor.fetchone()
    cursor.close()
    return user


# =====================================================================
# Database functions for the rest of the portal (task 8A.2 / D4)
# Written in the same style as the functions above: open a cursor,
# run the SQL, close the cursor. Functions that change more than one
# table save everything together or nothing (commit / rollback), so the
# database is never left half-updated.
# =====================================================================

# The four roles allowed by AppUser.role in database.sql
ROLES = ['Admin', 'Community Reviewer', 'Library Staff', 'Public User']

# What each decision does (task D3: Approved or Rejected only, as in the
# assignment brief): decision type -> (new Item.accessLevel, new AccessRequest.status)
DECISION_OUTCOMES = {
    'Approved': ('Public', 'Approved'),
    'Rejected': ('Restricted', 'Rejected'),
}

# Conditions saved on the item when the decision maker leaves them blank
DEFAULT_CONDITIONS = {
    'Approved': None,  # keep the item's existing conditions
    'Rejected': 'Not for public display',
}


# ------------------------------------------------------------- users

# Used after login to look up the signed-in user again
def get_user_by_id(user_id):
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT userId, fullName, email, role, community
    FROM AppUser
    WHERE userId = %s
    """, (user_id,))
    user = cursor.fetchone()
    cursor.close()
    return user


# Registration: every new account starts as a Public User.
# password_hash must already be hashed with generate_password_hash().
# Returns the new userId.
def create_user(full_name, email, password_hash):
    cursor = database.connection.cursor()
    cursor.execute("""
    INSERT INTO AppUser (fullName, email, passwordHash, role)
    VALUES (%s, %s, %s, 'Public User')
    """, (full_name.strip(), email.strip().lower(), password_hash))
    database.connection.commit()
    user_id = cursor.lastrowid
    cursor.close()
    return user_id


# Admin page: list of all users
def get_users():
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT userId, fullName, email, role, community
    FROM AppUser
    ORDER BY fullName
    """)
    users = cursor.fetchall()
    cursor.close()
    return users


# Update a user's role while ensuring at least one admin remains
def update_user_role(user_id, role, requesting_user_id):
    if role not in ROLES:
        raise ValueError('Unknown role: ' + str(role))

    connection = database.connection
    cursor = connection.cursor()

    try:
        cursor.execute("START TRANSACTION")

        # Lock user records until the role change is completed
        cursor.execute("""
            SELECT userId, role
            FROM AppUser
            ORDER BY userId
            FOR UPDATE
        """)

        users = cursor.fetchall()

        user_roles = {user['userId']: user['role'] for user in users}

        # Confirm the requesting user still has Admin permissions
        if user_roles.get(requesting_user_id) != 'Admin':
            connection.rollback()
            return 'forbidden'

        if user_id not in user_roles:
            connection.rollback()
            return 'not_found'

        admin_count = sum(1 for user in users if user['role'] == 'Admin')

        # Prevent removal of the last Admin
        if user_roles[user_id] == 'Admin' and role != 'Admin' and admin_count == 1:
            connection.rollback()
            return 'last_admin'

        cursor.execute(
            "UPDATE AppUser SET role = %s WHERE userId = %s",
            (role, user_id)
        )

        connection.commit()
        return 'success'

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()


# ------------------------------------------------------------- items: search and filter

# Search and filter the collection. Every argument is optional; leave it
# as None or '' to skip that filter. Filters are combined with AND.
# The keyword is matched against the title, description, creator and
# cultural group.
# full_access=False is for users who see only the title, description and
# status of items that are not Public (step 20, HOME-01). For those items
# the hidden fields (creator, cultural group, item type) are not searched,
# so a search cannot reveal what the item details page hides.
def search_items(keyword=None, item_type=None, cultural_group=None, access_level=None,
                 full_access=True):
    sql = "SELECT * FROM Item WHERE 1 = 1"
    values = []
    public_only = "" if full_access else "accessLevel = 'Public' AND "

    if keyword and keyword.strip():
        like = '%' + keyword.strip() + '%'
        sql += (" AND (title LIKE %s OR description LIKE %s"
                " OR (" + public_only + "(creator LIKE %s OR culturalGroup LIKE %s)))")
        values += [like, like, like, like]
    if item_type:
        sql += " AND " + public_only + "itemType = %s"
        values.append(item_type)
    if cultural_group:
        sql += " AND " + public_only + "culturalGroup = %s"
        values.append(cultural_group)
    if access_level:
        sql += " AND accessLevel = %s"
        values.append(access_level)

    sql += " ORDER BY title"

    cursor = database.connection.cursor()
    cursor.execute(sql, values)
    items = cursor.fetchall()
    cursor.close()
    return items


# Options for the item type drop-down on the search page.
# public_only=True lists only the types of Public items (see search_items).
def get_item_types(public_only=False):
    where = " WHERE accessLevel = 'Public'" if public_only else ""
    cursor = database.connection.cursor()
    cursor.execute("SELECT DISTINCT itemType FROM Item" + where + " ORDER BY itemType")
    rows = cursor.fetchall()
    cursor.close()
    return [row['itemType'] for row in rows]


# Options for the cultural group drop-down on the search page
# public_only=True lists only the groups of Public items (see search_items).
def get_cultural_groups(public_only=False):
    where = " WHERE accessLevel = 'Public'" if public_only else ""
    cursor = database.connection.cursor()
    cursor.execute("SELECT DISTINCT culturalGroup FROM Item" + where + " ORDER BY culturalGroup")
    rows = cursor.fetchall()
    cursor.close()
    return [row['culturalGroup'] for row in rows]


# All cultural labels (for the tick boxes on the item form)
def get_labels():
    cursor = database.connection.cursor()
    cursor.execute("SELECT labelId, labelName, labelDescription FROM CulturalLabel ORDER BY labelName")
    labels = cursor.fetchall()
    cursor.close()
    return labels


# ------------------------------------------------------------- items: create, edit, delete (staff)

# Replaces the labels on an item. Called inside create_item / update_item
# with their cursor, so it is saved in the same transaction.
def set_item_labels(cursor, item_id, label_ids):
    cursor.execute("DELETE FROM ItemLabel WHERE itemId = %s", (item_id,))
    for label_id in set(label_ids or []):
        cursor.execute("INSERT INTO ItemLabel (itemId, labelId) VALUES (%s, %s)", (item_id, label_id))


# Adds a new item. item is a dictionary with the Item columns
# (title, description, itemType, creator, creationDate, provenance,
# culturalGroup, culturalNotes, accessConditions, imageFile).
# New items are saved as Restricted and, with open_review=True (step 23),
# a review is opened in the same transaction, so the item is Under Review
# until a Community Reviewer or Admin records a decision.
# Returns the new itemId.
def create_item(item, label_ids=None, open_review=True):
    cursor = database.connection.cursor()
    try:
        cursor.execute("""
        INSERT INTO Item (title, description, itemType, creator, creationDate, provenance,
                          culturalGroup, culturalNotes, accessConditions, accessLevel, imageFile)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'Restricted', %s)
        """, (item['title'], item['description'], item['itemType'], item.get('creator'),
              item.get('creationDate'), item.get('provenance'), item['culturalGroup'],
              item.get('culturalNotes'), item.get('accessConditions') or 'Not yet decided',
              item.get('imageFile')))
        item_id = cursor.lastrowid
        set_item_labels(cursor, item_id, label_ids)
        if open_review:
            open_assessment_with_cursor(cursor, item_id)
        database.connection.commit()
        return item_id
    except Exception:
        database.connection.rollback()
        raise
    finally:
        cursor.close()


# Edits the descriptive fields of an item and its labels.
# The access level is NOT changed here: only a decision changes it.
def update_item(item_id, item, label_ids=None):
    cursor = database.connection.cursor()
    try:
        cursor.execute("""
        UPDATE Item
        SET title = %s, description = %s, itemType = %s, creator = %s, creationDate = %s,
            provenance = %s, culturalGroup = %s, culturalNotes = %s, accessConditions = %s
        WHERE itemId = %s
        """, (item['title'], item['description'], item['itemType'], item.get('creator'),
              item.get('creationDate'), item.get('provenance'), item['culturalGroup'],
              item.get('culturalNotes'), item.get('accessConditions') or 'Not yet decided',
              item_id))
        if item.get('imageFile'):
            cursor.execute("UPDATE Item SET imageFile = %s WHERE itemId = %s", (item['imageFile'], item_id))
        set_item_labels(cursor, item_id, label_ids)
        database.connection.commit()
    except Exception:
        database.connection.rollback()
        raise
    finally:
        cursor.close()


# What else is removed if an item is deleted (shown on the delete page)
def get_item_delete_summary(item_id):
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT
      (SELECT COUNT(*) FROM AccessRequest
        WHERE itemId = %s AND status = 'Submitted') AS waitingRequests,
      (SELECT COUNT(*) FROM AccessRequest WHERE itemId = %s) AS requests,
      (SELECT COUNT(*) FROM Assessment WHERE itemId = %s) AS reviews,
      (SELECT COUNT(*) FROM AssessmentComment
        JOIN Assessment ON Assessment.assessmentId = AssessmentComment.assessmentId
        WHERE Assessment.itemId = %s) AS comments,
      (SELECT COUNT(*) FROM AccessDecision
        JOIN Assessment ON Assessment.assessmentId = AccessDecision.assessmentId
        WHERE Assessment.itemId = %s) AS decisions,
      (SELECT COUNT(*) FROM ItemLabel WHERE itemId = %s) AS labels
    """, (item_id,) * 6)
    summary = cursor.fetchone()
    cursor.close()
    return summary


# Deletes an item. Its labels, assessments, comments, decisions and
# requests are removed too (ON DELETE CASCADE in database.sql).
# Deletion guard (step 23): an item with waiting access requests is not
# deleted (ValueError), so no requester is left without an answer.
# The check and the delete run in one transaction; FOR UPDATE stops a new
# request being saved in between. Returns True if the item was deleted,
# False if it did not exist.
def delete_item(item_id):
    cursor = database.connection.cursor()
    try:
        cursor.execute("""
        SELECT COUNT(*) AS waiting FROM AccessRequest
        WHERE itemId = %s AND status = 'Submitted'
        FOR UPDATE
        """, (item_id,))
        waiting = cursor.fetchone()['waiting']
        if waiting:
            raise ValueError('This item has %d waiting access request%s. Record a decision on its '
                             'review first, so the requesters get an answer, then delete it.'
                             % (waiting, '' if waiting == 1 else 's'))
        cursor.execute("DELETE FROM Item WHERE itemId = %s", (item_id,))
        deleted = cursor.rowcount == 1
        database.connection.commit()
        return deleted
    except Exception:
        database.connection.rollback()
        raise
    finally:
        cursor.close()


# ------------------------------------------------------------- access requests

# True if the user already has a waiting request for this item
def has_open_request(user_id, item_id):
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT requestId FROM AccessRequest
    WHERE userId = %s AND itemId = %s AND status = 'Submitted'
    """, (user_id, item_id))
    row = cursor.fetchone()
    cursor.close()
    return row is not None


# Opens an assessment for the item if none is open, and returns the id
# of the item's open assessment. Uses the caller's cursor so it can be
# part of a bigger transaction.
def open_assessment_with_cursor(cursor, item_id, reviewer_id=None):
    cursor.execute("""
    SELECT assessmentId FROM Assessment
    WHERE itemId = %s AND status = 'In review'
    ORDER BY assessmentId DESC LIMIT 1
    """, (item_id,))
    row = cursor.fetchone()
    if row is not None:
        return row['assessmentId']

    cursor.execute("""
    INSERT INTO Assessment (itemId, reviewerId, openedDate, status)
    VALUES (%s, %s, NOW(), 'In review')
    """, (item_id, reviewer_id))
    assessment_id = cursor.lastrowid
    cursor.execute("UPDATE Item SET accessLevel = 'Under Review' WHERE itemId = %s", (item_id,))
    return assessment_id


# A user asks to view an item. If nobody is reviewing the item yet, a
# review (Assessment) is opened and the item becomes Under Review.
# DM-01: the request is linked to that review (AccessRequest.assessmentId),
# so every request can be traced to the decision that answers it.
# DM-08: preferred_date is optional (a date, or None); the form validates it.
# Returns the new requestId.
def create_access_request(item_id, user_id, purpose, contact_phone=None, preferred_date=None):
    cursor = database.connection.cursor()
    try:
        assessment_id = open_assessment_with_cursor(cursor, item_id)
        cursor.execute("""
        INSERT INTO AccessRequest (itemId, userId, assessmentId, contactPhone, purpose, preferredDate, submittedDate, status)
        VALUES (%s, %s, %s, %s, %s, %s, NOW(), 'Submitted')
        """, (item_id, user_id, assessment_id, contact_phone or None, purpose.strip(), preferred_date or None))
        request_id = cursor.lastrowid
        database.connection.commit()
        return request_id
    except Exception:
        database.connection.rollback()
        raise
    finally:
        cursor.close()


# "My requests" page: a user's requests with the decision that answered
# each one (decision columns are empty while the request is waiting)
def get_requests_by_user(user_id):
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT AccessRequest.*, Item.title, AccessDecision.decisionType, AccessDecision.decisionDate
    FROM AccessRequest
    JOIN Item ON Item.itemId = AccessRequest.itemId
    LEFT JOIN AccessDecision ON AccessDecision.assessmentId = AccessRequest.assessmentId
    WHERE AccessRequest.userId = %s
    ORDER BY AccessRequest.submittedDate DESC
    """, (user_id,))
    requests = cursor.fetchall()
    cursor.close()
    return requests


# Staff page: every request with the item, the requester and the decision
def get_all_requests():
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT AccessRequest.*, Item.title, AppUser.fullName, AppUser.email,
           AccessDecision.decisionType, AccessDecision.decisionDate
    FROM AccessRequest
    JOIN Item ON Item.itemId = AccessRequest.itemId
    JOIN AppUser ON AppUser.userId = AccessRequest.userId
    LEFT JOIN AccessDecision ON AccessDecision.assessmentId = AccessRequest.assessmentId
    ORDER BY AccessRequest.submittedDate DESC
    """)
    requests = cursor.fetchall()
    cursor.close()
    return requests


# A user withdraws one of their own requests while it is still waiting.
# Returns True if a request was removed.
def delete_access_request(request_id, user_id):
    cursor = database.connection.cursor()
    cursor.execute("""
    DELETE FROM AccessRequest
    WHERE requestId = %s AND userId = %s AND status = 'Submitted'
    """, (request_id, user_id))
    removed = cursor.rowcount == 1
    database.connection.commit()
    cursor.close()
    return removed


# ------------------------------------------------------------- assessments and decisions

# Review queue: items with an open assessment, oldest first
def get_open_assessments():
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT Assessment.assessmentId, Assessment.openedDate, Assessment.reviewerId,
           Item.itemId, Item.title, Item.culturalGroup, Item.accessLevel,
           AppUser.fullName AS reviewerName,
           (SELECT COUNT(*) FROM AccessRequest
            WHERE AccessRequest.assessmentId = Assessment.assessmentId
              AND AccessRequest.status = 'Submitted') AS waitingRequests
    FROM Assessment
    JOIN Item ON Item.itemId = Assessment.itemId
    LEFT JOIN AppUser ON AppUser.userId = Assessment.reviewerId
    WHERE Assessment.status = 'In review'
    ORDER BY Assessment.openedDate
    """)
    assessments = cursor.fetchall()
    cursor.close()
    return assessments


# The open assessment for one item (None if the item is not being reviewed)
def get_open_assessment(item_id):
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT Assessment.*, AppUser.fullName AS reviewerName
    FROM Assessment
    LEFT JOIN AppUser ON AppUser.userId = Assessment.reviewerId
    WHERE Assessment.itemId = %s AND Assessment.status = 'In review'
    ORDER BY Assessment.assessmentId DESC LIMIT 1
    """, (item_id,))
    assessment = cursor.fetchone()
    cursor.close()
    return assessment


# Staff start a review of an item without a request.
# Returns the assessmentId (the existing one if a review is already open).
def open_assessment(item_id, reviewer_id=None):
    cursor = database.connection.cursor()
    try:
        assessment_id = open_assessment_with_cursor(cursor, item_id, reviewer_id)
        database.connection.commit()
        return assessment_id
    except Exception:
        database.connection.rollback()
        raise
    finally:
        cursor.close()


# Discussion for one assessment, oldest first, with the author's name and role
def get_assessment_comments(assessment_id):
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT AssessmentComment.*, AppUser.fullName, AppUser.role
    FROM AssessmentComment
    JOIN AppUser ON AppUser.userId = AssessmentComment.authorId
    WHERE AssessmentComment.assessmentId = %s
    ORDER BY AssessmentComment.createdDate, AssessmentComment.commentId
    """, (assessment_id,))
    comments = cursor.fetchall()
    cursor.close()
    return comments


# Adds a comment to an assessment. proposed_change and recommendation
# ('Approved' or 'Rejected') are optional.
# A Community Reviewer who comments on an unassigned review becomes its reviewer.
# Returns the new commentId.
def add_assessment_comment(assessment_id, author_id, author_role, comment_text,
                           proposed_change=None, recommendation=None):
    cursor = database.connection.cursor()
    try:
        cursor.execute("""
        INSERT INTO AssessmentComment (assessmentId, authorId, commentText, proposedChange,
                                       changeStatus, recommendation, createdDate)
        VALUES (%s, %s, %s, %s, %s, %s, NOW())
        """, (assessment_id, author_id, comment_text.strip(), proposed_change or None,
              'Proposed' if proposed_change else 'None', recommendation or None))
        comment_id = cursor.lastrowid
        if author_role == 'Community Reviewer':
            cursor.execute("""
            UPDATE Assessment SET reviewerId = %s
            WHERE assessmentId = %s AND reviewerId IS NULL
            """, (author_id, assessment_id))
        database.connection.commit()
        return comment_id
    except Exception:
        database.connection.rollback()
        raise
    finally:
        cursor.close()


# Past decisions for one item, newest first
def get_decision_history(item_id):
    cursor = database.connection.cursor()
    cursor.execute("""
    SELECT AccessDecision.*, AppUser.fullName AS decidedByName, Assessment.openedDate
    FROM AccessDecision
    JOIN Assessment ON Assessment.assessmentId = AccessDecision.assessmentId
    JOIN AppUser ON AppUser.userId = AccessDecision.decidedBy
    WHERE Assessment.itemId = %s
    ORDER BY AccessDecision.decisionDate DESC
    """, (item_id,))
    history = cursor.fetchall()
    cursor.close()
    return history


# Records a decision and applies it, all in one transaction:
#   1. closes the assessment (status 'Decided')
#   2. saves the AccessDecision row
#   3. updates the item's access level and conditions (see DECISION_OUTCOMES)
#   4. answers the waiting requests linked to this review (DM-01); older
#      unlinked waiting requests for the same item are linked and answered too
# Raises ValueError if the review is already closed (e.g. decided twice).
def record_decision(item_id, assessment_id, decided_by, decision_type, rationale,
                    conditions=None, valid_until=None):
    if decision_type not in DECISION_OUTCOMES:
        raise ValueError('Unknown decision type: ' + str(decision_type))
    access_level, request_status = DECISION_OUTCOMES[decision_type]
    final_conditions = (conditions or '').strip() or DEFAULT_CONDITIONS[decision_type]

    cursor = database.connection.cursor()
    try:
        cursor.execute("""
        UPDATE Assessment SET status = 'Decided'
        WHERE assessmentId = %s AND itemId = %s AND status = 'In review'
        """, (assessment_id, item_id))
        if cursor.rowcount != 1:
            raise ValueError('That review is already closed or does not belong to this item.')

        cursor.execute("""
        INSERT INTO AccessDecision (assessmentId, decidedBy, decisionType, conditions,
                                    rationale, decisionDate, validUntil)
        VALUES (%s, %s, %s, %s, %s, NOW(), %s)
        """, (assessment_id, decided_by, decision_type, final_conditions,
              rationale.strip(), valid_until or None))
        decision_id = cursor.lastrowid

        cursor.execute("""
        UPDATE Item SET accessLevel = %s, accessConditions = COALESCE(%s, accessConditions)
        WHERE itemId = %s
        """, (access_level, final_conditions, item_id))

        cursor.execute("""
        UPDATE AccessRequest SET status = %s, assessmentId = %s
        WHERE status = 'Submitted'
          AND (assessmentId = %s OR (assessmentId IS NULL AND itemId = %s))
        """, (request_status, assessment_id, assessment_id, item_id))

        database.connection.commit()
        return decision_id
    except Exception:
        database.connection.rollback()
        raise
    finally:
        cursor.close()


# Community Reviewers may change only the cultural metadata of an item
# (User Permissions: "Create and edit items" = cultural metadata only, ACCESS-07):
# cultural group, cultural notes, access conditions and Traditional Knowledge labels.
# Other descriptive fields and the access level are not touched.
# If assessment_id is given, the change is logged in that review's discussion
# (changeStatus 'Approved') so it appears in the item's history (ASSESS-04).
def update_cultural_metadata(item_id, cultural_group, cultural_notes, access_conditions,
                             label_ids=None, author_id=None, assessment_id=None):
    cursor = database.connection.cursor()
    try:
        cursor.execute("""
        UPDATE Item
        SET culturalGroup = %s, culturalNotes = %s, accessConditions = %s
        WHERE itemId = %s
        """, (cultural_group.strip(), (cultural_notes or '').strip() or None,
              (access_conditions or '').strip() or 'Not yet decided', item_id))
        if cursor.rowcount == 0:
            cursor.execute("SELECT itemId FROM Item WHERE itemId = %s", (item_id,))
            if cursor.fetchone() is None:
                raise ValueError('Item not found.')
        set_item_labels(cursor, item_id, label_ids)
        if assessment_id and author_id:
            cursor.execute("""
            INSERT INTO AssessmentComment (assessmentId, authorId, commentText, proposedChange,
                                           changeStatus, recommendation, createdDate)
            VALUES (%s, %s, %s, %s, 'Approved', NULL, NOW())
            """, (assessment_id, author_id, 'Updated the cultural metadata.',
                  'Cultural group, cultural notes, access conditions and labels updated'))
        database.connection.commit()
    except Exception:
        database.connection.rollback()
        raise
    finally:
        cursor.close()
