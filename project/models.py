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
