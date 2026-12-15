# Purpose: Database interaction and data retrieval

# Provides functions for accessing and managing application data stored in MySQL.
# Where multiple tables need to be updated together, transactions are used
# to ensure that the changes are either saved together or rolled back.

from . import database


# Available user roles
ROLES = ['Admin', 'Community Reviewer', 'Library Staff', 'Public User']

# Maps each review decision to the resulting item access level and request status
DECISION_OUTCOMES = {'Approved': ('Public', 'Approved'), 'Rejected': ('Restricted', 'Rejected'),}

# Default access conditions when none are specified in the decision
DEFAULT_CONDITIONS = {'Approved': None, 'Rejected': 'Not for public display',}

# ---------------------------------------------------------------------
# User accounts and administration
# ---------------------------------------------------------------------

# Retrieve the user's account details for login
def get_user_by_email(email):
    cursor = database.connection.cursor()
    cursor.execute("SELECT * FROM AppUser WHERE email = %s", (email,))
    user = cursor.fetchone()
    cursor.close()
    return user

# Retrieve the user's current account details without returning their password hash
def get_user_by_id(user_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT userId, fullName, email, role, community, isActive, sessionVersion
        FROM AppUser WHERE userId = %s """, (user_id,))
    user = cursor.fetchone()
    cursor.close()
    return user

# Register a new account with the default Public User role
# The password must already be hashed before calling this function
def create_user(full_name, email, password_hash):
    cursor = database.connection.cursor()
    cursor.execute(""" INSERT INTO AppUser (fullName, email, passwordHash, role)
    VALUES (%s, %s, %s, 'Public User') """, (full_name.strip(), email.strip().lower(), password_hash))
    database.connection.commit()
    user_id = cursor.lastrowid
    cursor.close()
    return user_id

# Retrieve all user accounts for the administration page
def get_users():
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT userId, fullName, email, role, community, isActive FROM AppUser
        ORDER BY fullName """)
    users = cursor.fetchall()
    cursor.close()
    return users

# Update a user's role while ensuring at least one active Admin remains
def update_user_role(user_id, role, requesting_user_id):
    if role not in ROLES:
        raise ValueError('Unknown role: ' + str(role))

    connection = database.connection
    cursor = connection.cursor()

    try:
        cursor.execute("START TRANSACTION")

        # Lock user records to prevent conflicting account and role changes
        cursor.execute(""" SELECT userId, role, isActive FROM AppUser ORDER BY userId FOR UPDATE """)

        users = cursor.fetchall()
        user_records = {user['userId']: user for user in users}

        requesting_user = user_records.get(requesting_user_id)

        # Confirm the requesting user is still an active Admin
        if (not requesting_user or requesting_user['role'] != 'Admin' or not requesting_user['isActive']):
            connection.rollback()
            return 'forbidden'

        target_user = user_records.get(user_id)

        if target_user is None:
            connection.rollback()
            return 'not_found'

        admin_count = sum(1 for user in users if user['role'] == 'Admin' and user['isActive'])

        # Prevent removal of the last active Admin
        if (target_user['role'] == 'Admin' and target_user['isActive'] and role != 'Admin' and admin_count == 1):
            connection.rollback()
            return 'last_admin'

        cursor.execute("UPDATE AppUser SET role = %s WHERE userId = %s", (role, user_id))

        connection.commit()
        return 'success'

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()

# Deactivate or reactivate an account while preserving its historical records
def update_user_status(user_id, is_active, requesting_user_id):
    if not isinstance(is_active, bool):
        raise ValueError('Invalid account status')

    connection = database.connection
    cursor = connection.cursor()

    try:
        cursor.execute("START TRANSACTION")

        # Use the same locking strategy as role management
        cursor.execute(""" SELECT userId, role, isActive FROM AppUser ORDER BY userId FOR UPDATE """)

        users = cursor.fetchall()
        user_records = {user['userId']: user for user in users}

        requesting_user = user_records.get(requesting_user_id)

        # Confirm the requesting user is still an active Admin
        if (not requesting_user or requesting_user['role'] != 'Admin' or not requesting_user['isActive']):
            connection.rollback()
            return 'forbidden'

        target_user = user_records.get(user_id)

        if target_user is None:
            connection.rollback()
            return 'not_found'

        # Prevent administrators from deactivating their own accounts
        if user_id == requesting_user_id and not is_active:
            connection.rollback()
            return 'self_deactivation'

        admin_count = sum(1 for user in users if user['role'] == 'Admin' and user['isActive'])

        # Protect the last active Admin
        if (target_user['role'] == 'Admin' and target_user['isActive'] and not is_active and admin_count == 1):
            connection.rollback()
            return 'last_admin'

        # Avoid unnecessary changes when the account already has this status
        if bool(target_user['isActive']) == is_active:
            connection.rollback()
            return 'unchanged'

        # Change account status and invalidate previously issued sessions
        cursor.execute(""" UPDATE AppUser SET isActive = %s, sessionVersion = sessionVersion + 1
            WHERE userId = %s """, (is_active, user_id))

        connection.commit()
        return 'success'

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()

# ---------------------------------------------------------------------
# Collection items and cultural labels
# ---------------------------------------------------------------------

# Retrieve all collection items from the database
def get_items():
    cursor = database.connection.cursor()
    cursor.execute("SELECT * FROM Item")
    items = cursor.fetchall()
    cursor.close()
    return items

# Retrieve a specific collection item using its ID
def get_item(item_id):
    cursor = database.connection.cursor()
    cursor.execute("SELECT * FROM Item WHERE itemID = %s", (item_id,))
    item = cursor.fetchone()
    cursor.close()
    return item

# Retrieve the cultural labels associated with an item through the ItemLabel table
def get_item_labels(item_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT CulturalLabel.labelId, CulturalLabel.labelName, CulturalLabel.labelDescription
    FROM CulturalLabel JOIN ItemLabel ON CulturalLabel.labelId = ItemLabel.labelId
    WHERE ItemLabel.itemId = %s """, (item_id,))
    labels = cursor.fetchall()
    cursor.close()
    return labels

# Retrieve all available cultural labels for use in application forms
def get_labels():
    cursor = database.connection.cursor()
    cursor.execute("SELECT labelId, labelName, labelDescription FROM CulturalLabel ORDER BY labelName")
    labels = cursor.fetchall()
    cursor.close()
    return labels


# ---------------------------------------------------------------------
# Catalogue search and filtering
# ---------------------------------------------------------------------

# Search the collection using optional keywords and filters
# For users with limited access, only publicly visible metadata is searched
# to prevent restricted cultural information from being revealed through searches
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

# Retrieve item types for the catalogue filter
# Limit the options to Public items where required
def get_item_types(public_only=False):
    where = " WHERE accessLevel = 'Public'" if public_only else ""
    cursor = database.connection.cursor()
    cursor.execute("SELECT DISTINCT itemType FROM Item" + where + " ORDER BY itemType")
    rows = cursor.fetchall()
    cursor.close()
    return [row['itemType'] for row in rows]

# Retrieve cultural groups for the catalogue filter
# Limit the options to Public items where required
def get_cultural_groups(public_only=False):
    where = " WHERE accessLevel = 'Public'" if public_only else ""
    cursor = database.connection.cursor()
    cursor.execute("SELECT DISTINCT culturalGroup FROM Item" + where + " ORDER BY culturalGroup")
    rows = cursor.fetchall()
    cursor.close()
    return [row['culturalGroup'] for row in rows]


# ---------------------------------------------------------------------
# Collection item management
# ---------------------------------------------------------------------

# Replace the labels associated with an item
# Use the caller's cursor so the changes are saved in the same transaction
def set_item_labels(cursor, item_id, label_ids):
    cursor.execute("DELETE FROM ItemLabel WHERE itemId = %s", (item_id,))
    for label_id in set(label_ids or []):
        cursor.execute("INSERT INTO ItemLabel (itemId, labelId) VALUES (%s, %s)", (item_id, label_id))

# Create a collection item and save its associated cultural labels
# New items are Restricted by default and become Under Review when an assessment is opened
def create_item(item, label_ids=None, open_review=True):
    cursor = database.connection.cursor()
    try:
        cursor.execute(""" INSERT INTO Item (title, description, itemType, creator, creationDate, provenance,
                          culturalGroup, culturalNotes, accessConditions, accessLevel, imageFile) 
                          VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'Restricted', %s) """, (item['title'], item['description'], item['itemType'], item.get('creator'),
              item.get('creationDate'), item.get('provenance'), item['culturalGroup'],
              item.get('culturalNotes'), item.get('accessConditions') or 'Not yet decided', item.get('imageFile')))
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

# Update an item's metadata, image and cultural labels
# Any change requires reassessment before public release
def update_item(item_id, item, label_ids=None):
    cursor = database.connection.cursor()
    try:
        cursor.execute(""" UPDATE Item SET title = %s, description = %s, itemType = %s,
            creator = %s, creationDate = %s, provenance = %s, culturalGroup = %s, culturalNotes = %s, accessConditions = %s
        WHERE itemId = %s """, (item['title'], item['description'], item['itemType'], item.get('creator'),
              item.get('creationDate'), item.get('provenance'), item['culturalGroup'],
              item.get('culturalNotes'), item.get('accessConditions') or 'Not yet decided', item_id))

        metadata_changed = cursor.rowcount > 0

        # Update the image if a replacement has been uploaded
        image_changed = bool(item.get('imageFile'))
        if image_changed:
            cursor.execute("UPDATE Item SET imageFile = %s WHERE itemId = %s",
                           (item['imageFile'], item_id))

        # Update cultural labels if the selection has changed
        cursor.execute("SELECT labelId FROM ItemLabel WHERE itemId = %s",
                       (item_id,))
        current_labels = {row['labelId'] for row in cursor.fetchall()}
        labels_changed = current_labels != set(label_ids or [])

        if labels_changed:
            set_item_labels(cursor, item_id, label_ids)

        # Open or reuse an assessment if anything has changed
        assessment_id = None
        if metadata_changed or image_changed or labels_changed:
            assessment_id = open_assessment_with_cursor(cursor, item_id)

        database.connection.commit()
        return assessment_id

    except Exception:
        database.connection.rollback()
        raise

    finally:
        cursor.close()

# Retrieve the number of related records that would be removed when deleting an item
def get_item_delete_summary(item_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT (SELECT COUNT(*) FROM AccessRequest JOIN Assessment ON Assessment.assessmentId = AccessRequest.assessmentId
        WHERE Assessment.itemId = %s AND AccessRequest.status = 'Submitted') AS waitingRequests,
      (SELECT COUNT(*) FROM AccessRequest JOIN Assessment ON Assessment.assessmentId = AccessRequest.assessmentId
        WHERE Assessment.itemId = %s) AS requests,
      (SELECT COUNT(*) FROM Assessment WHERE itemId = %s) AS reviews,
      (SELECT COUNT(*) FROM AssessmentComment JOIN Assessment ON Assessment.assessmentId = AssessmentComment.assessmentId
        WHERE Assessment.itemId = %s) AS comments,
      (SELECT COUNT(*) FROM AccessDecision JOIN Assessment ON Assessment.assessmentId = AccessDecision.assessmentId
        WHERE Assessment.itemId = %s) AS decisions,
      (SELECT COUNT(*) FROM ItemLabel WHERE itemId = %s) AS labels """, (item_id,) * 6)
    summary = cursor.fetchone()
    cursor.close()
    return summary

# Delete an item and its related records using cascading foreign keys
# Prevent deletion while access requests are still awaiting a decision
# Check for outstanding requests and delete the item within the same transaction
def delete_item(item_id):
    cursor = database.connection.cursor()
    try:
        # Lock the matching request records while checking for outstanding requests
        cursor.execute(""" SELECT COUNT(*) AS waiting FROM AccessRequest
        JOIN Assessment ON Assessment.assessmentId = AccessRequest.assessmentId
        WHERE Assessment.itemId = %s AND AccessRequest.status = 'Submitted' FOR UPDATE """, (item_id,))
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


# ---------------------------------------------------------------------
# Access requests
# ---------------------------------------------------------------------

# Check whether the user already has an outstanding request for the item
def has_open_request(user_id, item_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT AccessRequest.requestId FROM AccessRequest
    JOIN Assessment ON Assessment.assessmentId = AccessRequest.assessmentId
    WHERE AccessRequest.userId = %s AND Assessment.itemId = %s
    AND AccessRequest.status = 'Submitted' """, (user_id, item_id))
    row = cursor.fetchone()
    cursor.close()
    return row is not None


# Check whether the user has approved access to the item
def has_approved_request(user_id, item_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT AccessRequest.requestId FROM AccessRequest
    JOIN Assessment ON Assessment.assessmentId = AccessRequest.assessmentId
    WHERE AccessRequest.userId = %s AND Assessment.itemId = %s
    AND AccessRequest.status = 'Approved' """, (user_id, item_id))
    row = cursor.fetchone()
    cursor.close()
    return row is not None


# Create an individual access request and its own assessment
# The item's general access status remains unchanged
def create_access_request(item_id, user_id, purpose, contact_phone=None, preferred_date=None):
    cursor = database.connection.cursor()
    try:
        # Confirm that the item is Restricted and lock it during submission
        cursor.execute(""" SELECT accessLevel FROM Item
        WHERE itemId = %s FOR UPDATE """, (item_id,))
        item = cursor.fetchone()

        if item is None or item['accessLevel'] != 'Restricted':
            raise ValueError('This item is not available for access requests.')

        # Prevent duplicate pending or approved requests
        cursor.execute(""" SELECT AccessRequest.requestId FROM AccessRequest
        JOIN Assessment ON Assessment.assessmentId = AccessRequest.assessmentId
        WHERE AccessRequest.userId = %s AND Assessment.itemId = %s
        AND AccessRequest.status IN ('Submitted', 'Approved') """,
        (user_id, item_id))

        if cursor.fetchone() is not None:
            raise ValueError('You already have a pending or approved request for this item.')

        # Create a separate assessment for this request
        cursor.execute(""" INSERT INTO Assessment (itemId, openedDate, status) VALUES (%s, NOW(), 'In review') """, (item_id,))
        assessment_id = cursor.lastrowid

        # Create the access request
        cursor.execute(""" INSERT INTO AccessRequest (userId, assessmentId, contactPhone, purpose,
         preferredDate, submittedDate, status) VALUES (%s, %s, %s, %s, %s, NOW(), 'Submitted') """,
        (user_id, assessment_id, contact_phone or None,
         purpose.strip(), preferred_date or None))

        request_id = cursor.lastrowid

        database.connection.commit()
        return request_id

    except Exception:
        database.connection.rollback()
        raise

    finally:
        cursor.close()


# Retrieve a user's access requests and associated decisions
def get_requests_by_user(user_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT AccessRequest.*, Assessment.itemId, Item.title, AccessDecision.decisionType,
           AccessDecision.decisionDate FROM AccessRequest
    JOIN Assessment ON Assessment.assessmentId = AccessRequest.assessmentId
    JOIN Item ON Item.itemId = Assessment.itemId LEFT JOIN AccessDecision
        ON AccessDecision.assessmentId = Assessment.assessmentId
    WHERE AccessRequest.userId = %s ORDER BY AccessRequest.submittedDate DESC,
             AccessRequest.requestId DESC """, (user_id,))
    requests = cursor.fetchall()
    cursor.close()
    return requests


# Retrieve all individual access requests
def get_all_requests():
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT AccessRequest.*, Assessment.itemId, Item.title, Item.accessLevel,
           AppUser.fullName, AppUser.email, Assessment.status AS assessmentStatus,
           AccessDecision.decisionType, AccessDecision.decisionDate
    FROM AccessRequest JOIN Assessment ON Assessment.assessmentId = AccessRequest.assessmentId
    JOIN Item ON Item.itemId = Assessment.itemId
    JOIN AppUser ON AppUser.userId = AccessRequest.userId
    LEFT JOIN AccessDecision ON AccessDecision.assessmentId = Assessment.assessmentId
    ORDER BY AccessRequest.submittedDate DESC, AccessRequest.requestId DESC """)
    requests = cursor.fetchall()
    cursor.close()
    return requests


# Retrieve a specific individual access request for assessment
def get_access_request(request_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT AccessRequest.*, Assessment.itemId, Assessment.openedDate, Assessment.reviewerId,
           Assessment.status AS assessmentStatus, Item.title, Item.accessLevel, AppUser.fullName, AppUser.email,
           AccessDecision.decisionType, AccessDecision.conditions, AccessDecision.rationale, AccessDecision.decisionDate,
           DecisionMaker.fullName AS decidedByName
    FROM AccessRequest JOIN Assessment ON Assessment.assessmentId = AccessRequest.assessmentId
    JOIN Item ON Item.itemId = Assessment.itemId JOIN AppUser ON AppUser.userId = AccessRequest.userId
    LEFT JOIN AccessDecision ON AccessDecision.assessmentId = Assessment.assessmentId
    LEFT JOIN AppUser AS DecisionMaker ON DecisionMaker.userId = AccessDecision.decidedBy
    WHERE AccessRequest.requestId = %s """, (request_id,))
    request = cursor.fetchone()
    cursor.close()
    return request


# ---------------------------------------------------------------------
# Assessments and review decisions
# ---------------------------------------------------------------------

# Retrieve an existing assessment or open a new one if required
# Use the caller's cursor so this can form part of a larger transaction
def open_assessment_with_cursor(cursor, item_id, reviewer_id=None):
    # Lock the item to prevent simultaneous general assessment creation
    cursor.execute("SELECT itemId FROM Item WHERE itemId = %s FOR UPDATE", (item_id,))

    if cursor.fetchone() is None:
        raise ValueError('Item not found.')

    cursor.execute(""" SELECT assessmentId FROM Assessment WHERE itemId = %s AND status = 'In review'
    AND NOT EXISTS (SELECT 1 FROM AccessRequest WHERE AccessRequest.assessmentId = Assessment.assessmentId)
    ORDER BY assessmentId DESC LIMIT 1 FOR UPDATE """, (item_id,))
    row = cursor.fetchone()
    if row is not None:
        return row['assessmentId']

    cursor.execute(""" INSERT INTO Assessment (itemId, reviewerId, openedDate, status)
    VALUES (%s, %s, NOW(), 'In review') """, (item_id, reviewer_id))
    assessment_id = cursor.lastrowid
    cursor.execute("UPDATE Item SET accessLevel = 'Under Review' WHERE itemId = %s", (item_id,))
    return assessment_id

# Retrieve all open assessments for the review queue, ordered by opening date
def get_open_assessments():
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT Assessment.assessmentId, Assessment.openedDate, Assessment.reviewerId,
           Item.itemId, Item.title, Item.culturalGroup, Item.accessLevel, AppUser.fullName AS reviewerName,
           (SELECT COUNT(*) FROM AccessRequest WHERE AccessRequest.assessmentId = Assessment.assessmentId
              AND AccessRequest.status = 'Submitted') AS waitingRequests
    FROM Assessment JOIN Item ON Item.itemId = Assessment.itemId LEFT JOIN AppUser ON AppUser.userId = Assessment.reviewerId
    WHERE Assessment.status = 'In review'
    AND NOT EXISTS (SELECT 1 FROM AccessRequest WHERE AccessRequest.assessmentId = Assessment.assessmentId)
    ORDER BY Assessment.openedDate """)
    assessments = cursor.fetchall()
    cursor.close()
    return assessments

# Retrieve completed assessments for the assessment history table,
# including the final decision and number of associated access requests
def get_completed_assessments():
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT Assessment.assessmentId, Assessment.openedDate,
           Item.itemId, Item.title, Item.accessLevel, AccessDecision.decisionType, AccessDecision.decisionDate,
           AppUser.fullName AS decidedByName, (SELECT COUNT(*) FROM AccessRequest
            WHERE AccessRequest.assessmentId = Assessment.assessmentId) AS requestCount
    FROM Assessment JOIN Item ON Item.itemId = Assessment.itemId JOIN AccessDecision ON AccessDecision.assessmentId = Assessment.assessmentId
    JOIN AppUser ON AppUser.userId = AccessDecision.decidedBy
    WHERE Assessment.status = 'Decided'
    AND NOT EXISTS (SELECT 1 FROM AccessRequest WHERE AccessRequest.assessmentId = Assessment.assessmentId)
    ORDER BY AccessDecision.decisionDate DESC, Assessment.assessmentId DESC """)
    assessments = cursor.fetchall()
    cursor.close()
    return assessments

# Retrieve a specific completed assessment and its final decision
def get_completed_assessment(assessment_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT Assessment.*, Item.title, Reviewer.fullName AS reviewerName,
           AccessDecision.decisionType, AccessDecision.decisionDate, AccessDecision.conditions,
           AccessDecision.rationale, AccessDecision.validUntil, DecisionMaker.fullName AS decidedByName
    FROM Assessment JOIN Item ON Item.itemId = Assessment.itemId
    JOIN AccessDecision ON AccessDecision.assessmentId = Assessment.assessmentId
    JOIN AppUser AS DecisionMaker ON DecisionMaker.userId = AccessDecision.decidedBy
    LEFT JOIN AppUser AS Reviewer ON Reviewer.userId = Assessment.reviewerId
    WHERE Assessment.assessmentId = %s AND Assessment.status = 'Decided'
    AND NOT EXISTS (SELECT 1 FROM AccessRequest WHERE AccessRequest.assessmentId = Assessment.assessmentId) """, (assessment_id,))
    assessment = cursor.fetchone()
    cursor.close()
    return assessment

# Retrieve all access requests associated with a specific assessment
def get_assessment_requests(assessment_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT AccessRequest.*, AppUser.fullName, AppUser.email
    FROM AccessRequest JOIN AppUser ON AppUser.userId = AccessRequest.userId
    WHERE AccessRequest.assessmentId = %s
    ORDER BY AccessRequest.submittedDate, AccessRequest.requestId """, (assessment_id,))
    requests = cursor.fetchall()
    cursor.close()
    return requests

# Retrieve the open assessment for a specific item, if one exists
def get_open_assessment(item_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT Assessment.*, AppUser.fullName AS reviewerName
    FROM Assessment LEFT JOIN AppUser ON AppUser.userId = Assessment.reviewerId
    WHERE Assessment.itemId = %s AND Assessment.status = 'In review'
    AND NOT EXISTS (SELECT 1 FROM AccessRequest WHERE AccessRequest.assessmentId = Assessment.assessmentId)
    ORDER BY Assessment.assessmentId DESC LIMIT 1 """, (item_id,))
    assessment = cursor.fetchone()
    cursor.close()
    return assessment

# Allow authorised users to start an assessment without an access request
# Return the existing assessment ID if a review is already open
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

# Retrieve the assessment discussion in chronological order,
# including the name and role of each contributor
def get_assessment_comments(assessment_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT AssessmentComment.*, AppUser.fullName, AppUser.role
    FROM AssessmentComment JOIN AppUser ON AppUser.userId = AssessmentComment.authorId
    WHERE AssessmentComment.assessmentId = %s ORDER BY AssessmentComment.createdDate, AssessmentComment.commentId """, (assessment_id,))
    comments = cursor.fetchall()
    cursor.close()
    return comments

# Add a comment to an assessment, with an optional proposed change or recommendation
def add_assessment_comment(assessment_id, author_id, author_role, comment_text,
                           proposed_change=None, recommendation=None):
    cursor = database.connection.cursor()
    try:
        cursor.execute(""" INSERT INTO AssessmentComment (assessmentId, authorId, commentText, proposedChange,
                                       changeStatus, recommendation, createdDate)
        VALUES (%s, %s, %s, %s, %s, %s, NOW()) """, (assessment_id, author_id, comment_text.strip(), proposed_change or None,
              'Proposed' if proposed_change else 'None', recommendation or None))
        comment_id = cursor.lastrowid
        # Assign the Community Reviewer to the assessment if no reviewer is assigned
        if author_role == 'Community Reviewer':
            cursor.execute(""" UPDATE Assessment SET reviewerId = %s
            WHERE assessmentId = %s AND reviewerId IS NULL """, (author_id, assessment_id))
        database.connection.commit()
        return comment_id
    except Exception:
        database.connection.rollback()
        raise
    finally:
        cursor.close()

# Retrieve previous review decisions for an item, starting with the most recent
def get_decision_history(item_id):
    cursor = database.connection.cursor()
    cursor.execute(""" SELECT AccessDecision.*, AppUser.fullName AS decidedByName, Assessment.openedDate
    FROM AccessDecision JOIN Assessment ON Assessment.assessmentId = AccessDecision.assessmentId
    JOIN AppUser ON AppUser.userId = AccessDecision.decidedBy
    WHERE Assessment.itemId = %s
    AND NOT EXISTS (SELECT 1 FROM AccessRequest WHERE AccessRequest.assessmentId = Assessment.assessmentId)
    ORDER BY AccessDecision.decisionDate DESC """, (item_id,))
    history = cursor.fetchall()
    cursor.close()
    return history

# Record a review decision and apply the resulting changes to the assessment,
# collection item and outstanding access requests in a single transaction
def record_decision(item_id, assessment_id, decided_by, decision_type, rationale, conditions=None, valid_until=None, request_id=None):
    if decision_type not in DECISION_OUTCOMES:
        raise ValueError('Unknown decision type: ' + str(decision_type))
    access_level, request_status = DECISION_OUTCOMES[decision_type]
    final_conditions = (conditions or '').strip() or None

    if request_id is None:
        if decision_type == 'Approved' and final_conditions is None:
            raise ValueError('Access conditions are required when making an item Public.')

    final_conditions = final_conditions or DEFAULT_CONDITIONS[decision_type]

    cursor = database.connection.cursor()
    try:
        # Confirm the item and assessment type
        cursor.execute("SELECT accessLevel FROM Item WHERE itemId = %s FOR UPDATE", (item_id,))
        item = cursor.fetchone()

        if item is None:
            raise ValueError('Item not found.')

        cursor.execute(""" SELECT requestId FROM AccessRequest
        WHERE assessmentId = %s FOR UPDATE """, (assessment_id,))
        linked_request = cursor.fetchone()

        if request_id is None:
            if linked_request is not None:
                raise ValueError('This is an individual access assessment.')
        else:
            if linked_request is None or linked_request['requestId'] != request_id:
                raise ValueError('This assessment does not belong to the access request.')
            if item['accessLevel'] != 'Restricted':
                raise ValueError('This item is not currently available for individual access assessment.')

        # Close the assessment and prevent a second decision from being recorded
        cursor.execute(""" UPDATE Assessment SET status = 'Decided'
        WHERE assessmentId = %s AND itemId = %s AND status = 'In review' """, (assessment_id, item_id))
        if cursor.rowcount != 1:
            raise ValueError('That review is already closed or does not belong to this item.')

        # Save the decision, rationale and any access conditions
        cursor.execute(""" INSERT INTO AccessDecision (assessmentId, decidedBy, decisionType, conditions,
                                    rationale, decisionDate, validUntil)
        VALUES (%s, %s, %s, %s, %s, NOW(), %s) """, (assessment_id, decided_by, decision_type, final_conditions,
              rationale.strip(), valid_until or None))
        decision_id = cursor.lastrowid

        # Apply the decision to either the item or the individual request
        if request_id is None:
            cursor.execute(""" UPDATE Item SET accessLevel = %s, accessConditions = COALESCE(%s, accessConditions)
            WHERE itemId = %s """, (access_level, final_conditions, item_id))
        else:
            cursor.execute(""" UPDATE AccessRequest SET status = %s
            WHERE requestId = %s AND assessmentId = %s AND status = 'Submitted' """, (request_status, request_id, assessment_id))

            if cursor.rowcount != 1:
                raise ValueError('This access request has already been assessed.')

        database.connection.commit()
        return decision_id
    except Exception:
        database.connection.rollback()
        raise
    finally:
        cursor.close()

# Update cultural metadata and Traditional Knowledge labels
# Any change requires reassessment before public release
def update_cultural_metadata(item_id, cultural_group, cultural_notes, access_conditions, label_ids=None, author_id=None):
    cursor = database.connection.cursor()
    try:
        cursor.execute(""" UPDATE Item SET culturalGroup = %s, culturalNotes = %s, accessConditions = %s
        WHERE itemId = %s """, (cultural_group.strip(), (cultural_notes or '').strip() or None, (access_conditions or '').strip() or 'Not yet decided', item_id))

        metadata_changed = cursor.rowcount > 0

        if not metadata_changed:
            cursor.execute("SELECT itemId FROM Item WHERE itemId = %s", (item_id,))
            if cursor.fetchone() is None:
                raise ValueError('Item not found.')

        # Update cultural labels if the selection has changed
        cursor.execute("SELECT labelId FROM ItemLabel WHERE itemId = %s", (item_id,))
        current_labels = {row['labelId'] for row in cursor.fetchall()}
        labels_changed = current_labels != set(label_ids or [])

        if labels_changed:
            set_item_labels(cursor, item_id, label_ids)

        # Open or reuse an assessment if anything has changed
        assessment_id = None
        if metadata_changed or labels_changed:
            assessment_id = open_assessment_with_cursor(cursor, item_id)

            # Record the metadata changes in the assessment discussion
            if author_id:
                cursor.execute(""" INSERT INTO AssessmentComment (assessmentId, authorId, commentText, proposedChange,
                 changeStatus, recommendation, createdDate) VALUES (%s, %s, %s, NULL, 'None', NULL, NOW()) """,
                (assessment_id, author_id, 'Updated the cultural metadata.'))

        database.connection.commit()
        return assessment_id

    except Exception:
        database.connection.rollback()
        raise

    finally:
        cursor.close()
