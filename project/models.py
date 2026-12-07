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
