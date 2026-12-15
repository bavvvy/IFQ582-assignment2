-- Purpose: Database creation and initialisation

-- Defines the database structure, relationships, constraints and sample data
-- for the Indigenous Collections Portal using MySQL 8.

-- Based on Kanij Sarker's Assignment 1 data model, refined for Assignment 2.
-- Sample data is fictional and intended for demonstration and testing.


-- ---------------------------------------------------------------------
-- Database initialisation
-- ---------------------------------------------------------------------

-- Recreate the database, removing any existing data

DROP DATABASE IF EXISTS ifq582_assignment2;
CREATE DATABASE ifq582_assignment2 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ifq582_assignment2;


-- ---------------------------------------------------------------------
-- Table definitions
-- ---------------------------------------------------------------------

-- Stores user accounts, authentication details and assigned roles
CREATE TABLE AppUser (
    userId INT AUTO_INCREMENT PRIMARY KEY,
    fullName VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    passwordHash VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'Public User',
    community VARCHAR(100),
    isActive BOOLEAN NOT NULL DEFAULT TRUE,
    sessionVersion INT UNSIGNED NOT NULL DEFAULT 0,
    CHECK (role IN ('Admin', 'Community Reviewer', 'Library Staff', 'Public User')),
    CHECK (isActive IN (0, 1))
) ENGINE=InnoDB;

-- Stores collection items, descriptive and cultural metadata,
-- access conditions and current access status
CREATE TABLE Item (
    itemId INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    description TEXT NOT NULL,
    itemType VARCHAR(40) NOT NULL,
    creator VARCHAR(100),
    creationDate VARCHAR(30),
    provenance VARCHAR(200),
    culturalGroup VARCHAR(100) NOT NULL,
    culturalNotes TEXT,
    accessConditions VARCHAR(250),
    accessLevel VARCHAR(20) NOT NULL DEFAULT 'Restricted',
    imageFile VARCHAR(120),
    CHECK (accessLevel IN ('Public', 'Restricted', 'Under Review'))
) ENGINE=InnoDB;

-- Defines the available Traditional Knowledge labels and their descriptions
CREATE TABLE CulturalLabel (
    labelId INT AUTO_INCREMENT PRIMARY KEY,
    labelName VARCHAR(60) NOT NULL UNIQUE,
    labelDescription VARCHAR(200) NOT NULL
) ENGINE=InnoDB;

-- Links collection items to cultural labels through a many-to-many relationship
CREATE TABLE ItemLabel (
    itemId INT NOT NULL,
    labelId INT NOT NULL,
    PRIMARY KEY (itemId, labelId),
    FOREIGN KEY (itemId) REFERENCES Item (itemId) ON DELETE CASCADE,
    FOREIGN KEY (labelId) REFERENCES CulturalLabel (labelId) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Stores collection item assessments, assigned reviewers and review status
CREATE TABLE Assessment (
    assessmentId INT AUTO_INCREMENT PRIMARY KEY,
    itemId INT NOT NULL,
    reviewerId INT,
    openedDate DATETIME NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'In review',
    FOREIGN KEY (itemId) REFERENCES Item (itemId) ON DELETE CASCADE,
    FOREIGN KEY (reviewerId) REFERENCES AppUser (userId),
    CHECK (status IN ('In review', 'Decided'))
) ENGINE=InnoDB;

-- Records assessment discussions, proposed metadata changes and recommendations
CREATE TABLE AssessmentComment (
    commentId INT AUTO_INCREMENT PRIMARY KEY,
    assessmentId INT NOT NULL,
    authorId INT NOT NULL,
    commentText TEXT NOT NULL,
    proposedChange VARCHAR(250),
    changeStatus VARCHAR(20) NOT NULL DEFAULT 'None',
    recommendation VARCHAR(30),
    createdDate DATETIME NOT NULL,
    FOREIGN KEY (assessmentId) REFERENCES Assessment (assessmentId) ON DELETE CASCADE,
    FOREIGN KEY (authorId) REFERENCES AppUser (userId),
    CHECK (changeStatus IN ('None', 'Proposed', 'Approved')),
    CHECK (recommendation IS NULL OR recommendation IN ('Approved', 'Rejected'))
) ENGINE=InnoDB;

-- Stores the final decision, rationale and access conditions for each completed assessment
CREATE TABLE AccessDecision (
    decisionId INT AUTO_INCREMENT PRIMARY KEY,
    assessmentId INT NOT NULL UNIQUE,
    decidedBy INT NOT NULL,
    decisionType VARCHAR(30) NOT NULL,
    conditions VARCHAR(250),
    rationale TEXT NOT NULL,
    decisionDate DATETIME NOT NULL,
    validUntil DATE,
    FOREIGN KEY (assessmentId) REFERENCES Assessment (assessmentId) ON DELETE CASCADE,
    FOREIGN KEY (decidedBy) REFERENCES AppUser (userId),
    CHECK (decisionType IN ('Approved', 'Rejected'))
) ENGINE=InnoDB;

-- Stores individual user access requests and their associated assessments
CREATE TABLE AccessRequest (
    requestId INT AUTO_INCREMENT PRIMARY KEY,
    userId INT NOT NULL,
    assessmentId INT NOT NULL UNIQUE,
    contactPhone VARCHAR(20),
    purpose TEXT NOT NULL,
    preferredDate DATE,
    submittedDate DATETIME NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Submitted',
    FOREIGN KEY (userId) REFERENCES AppUser (userId),
    FOREIGN KEY (assessmentId) REFERENCES Assessment (assessmentId)
        ON DELETE CASCADE,
    CHECK (status IN ('Submitted', 'Approved', 'Rejected'))
) ENGINE=InnoDB;


-- ---------------------------------------------------------------------
-- Sample data
-- ---------------------------------------------------------------------

-- Sample user accounts covering all four application roles
-- Every demo account uses the password: Portal2026!
INSERT INTO AppUser (userId, fullName, email, passwordHash, role, community) VALUES
    (1, 'Grace Holloway', 'g.holloway@meridian.example.edu.au', 'pbkdf2:sha256:1000000$DgnARzluZKkN42ow$25a19f9d2f5cff6aa4b85b463845cc7b159a5740c419081d1ca4da878f606074', 'Admin', NULL),
    (2, 'Margaret Ellis', 'm.ellis@meridian.example.edu.au', 'pbkdf2:sha256:1000000$DgnARzluZKkN42ow$25a19f9d2f5cff6aa4b85b463845cc7b159a5740c419081d1ca4da878f606074', 'Library Staff', NULL),
    (3, 'Tom Nguyen', 't.nguyen@meridian.example.edu.au', 'pbkdf2:sha256:1000000$DgnARzluZKkN42ow$25a19f9d2f5cff6aa4b85b463845cc7b159a5740c419081d1ca4da878f606074', 'Library Staff', NULL),
    (4, 'Rose Marlow', 'rose.marlow@example.org', 'pbkdf2:sha256:1000000$DgnARzluZKkN42ow$25a19f9d2f5cff6aa4b85b463845cc7b159a5740c419081d1ca4da878f606074', 'Community Reviewer', 'Lakeside Elders Council'),
    (5, 'Ken Dalton', 'ken.dalton@example.org', 'pbkdf2:sha256:1000000$DgnARzluZKkN42ow$25a19f9d2f5cff6aa4b85b463845cc7b159a5740c419081d1ca4da878f606074', 'Community Reviewer', 'River Plains Cultural Committee'),
    (6, 'Sandra Yates', 's.yates@example.org', 'pbkdf2:sha256:1000000$DgnARzluZKkN42ow$25a19f9d2f5cff6aa4b85b463845cc7b159a5740c419081d1ca4da878f606074', 'Community Reviewer', 'Coastal Community Council'),
    (7, 'Priya Nair', 'priya.nair@example.com', 'pbkdf2:sha256:1000000$DgnARzluZKkN42ow$25a19f9d2f5cff6aa4b85b463845cc7b159a5740c419081d1ca4da878f606074', 'Public User', NULL),
    (8, 'Sam Walker', 'sam.walker@example.com', 'pbkdf2:sha256:1000000$DgnARzluZKkN42ow$25a19f9d2f5cff6aa4b85b463845cc7b159a5740c419081d1ca4da878f606074', 'Public User', NULL),
    (9, 'Jordan Lee', 'jordan.lee@example.com', 'pbkdf2:sha256:1000000$DgnARzluZKkN42ow$25a19f9d2f5cff6aa4b85b463845cc7b159a5740c419081d1ca4da878f606074', 'Public User', NULL);

-- Sample collection items covering different categories, cultural groups and access levels
INSERT INTO Item (itemId, title, description, itemType, creator, creationDate, provenance, culturalGroup, culturalNotes, accessConditions, accessLevel, imageFile) VALUES
    (1, 'Lakeside Community Gathering Photograph', 'Black-and-white photograph of a community gathering beside the lake.', 'Photograph', NULL, 'c.1958', 'Donated by a local family in 1974', 'Lakeside Elders Council', 'Please use the attribution provided.', 'Credit the Lakeside Elders Council', 'Public', 'record-01.svg'),
    (2, 'Field Notebook: Seasonal Plant Use Notes', 'Handwritten notebook recording seasonal plant use shared by community members.', 'Manuscript', 'R. Whitfield', '1967', 'Donated to the library in 1981', 'River Plains Cultural Committee', 'Contains seasonal knowledge shared in trust.', 'View at the library by approved request', 'Restricted', 'record-02.svg'),
    (3, 'Oral History Interview, Tape 14', 'Audio interview recorded in 1978 with a community member.', 'Oral history', 'Library oral history project', '1978', 'Recorded by the library oral history project', 'Lakeside Elders Council', 'Contains the voice of a person who has passed away.', 'Not for public display', 'Restricted', 'record-03.svg'),
    (4, 'River Plains Mission Station Correspondence Ledger', 'Bound ledger of letters and station records, 1894-1902.', 'Manuscript', 'Mission station staff', '1894-1902', 'Transferred from the mission station archive in 1971', 'River Plains Cultural Committee', 'Records may name people who have passed away.', 'Not yet decided', 'Under Review', 'record-04.svg'),
    (5, 'Coastal Weaving Demonstration Film', '16mm film of a weaving demonstration.', 'Film', 'University film unit', '1962', 'Library film archive', 'Coastal Community Council', 'Please credit the Coastal Community Council.', 'Credit the community. Non-commercial use only', 'Public', 'record-05.svg'),
    (6, 'Weaving Patterns Sketchbook', 'Sketchbook of weaving pattern drawings.', 'Artwork', NULL, 'c.1975', 'Donated by a community member in 2025', 'Coastal Community Council', 'No cultural notes recorded yet.', 'Not yet decided', 'Restricted', 'record-06.svg'),
    (7, 'Fish Trap Survey Photographs', 'Set of photographs of stone fish traps taken for a coastal survey.', 'Photograph', 'Survey team', '1971', 'Library photograph collection', 'Coastal Community Council', 'Site locations are not shown. Credit the Council.', 'Credit the Coastal Community Council', 'Public', 'record-07.svg'),
    (8, 'Coastal Plants Word List', 'Typed word list of coastal plant names with notes from language speakers.', 'Language material', 'Community language group', '1996', 'Shared with the library in 1999', 'Coastal Community Council', 'Spelling follows the community language group.', 'Please do not change the words', 'Public', 'record-08.svg'),
    (9, 'Dreaming Story Recording, Tape 7', 'Audio tape of a story told by an Elder about a journey across the plains.', 'Oral history', 'Library oral history project', '1985', 'Recorded by the library oral history project', 'River Plains Cultural Committee', 'Parts of the story are for initiated people only.', 'Not yet decided', 'Under Review', 'record-09.svg'),
    (10, 'Painted Shield Collection Record', 'Catalogue record for a painted wooden shield held in the museum store.', 'Cultural artefact', 'Unknown', 'c.1900', 'Purchased by the museum in 1932', 'River Plains Cultural Committee', 'The painted design has a restricted meaning.', 'Not for public display', 'Restricted', 'record-10.svg'),
    (11, 'Annual Gathering Programme, 1971', 'Printed programme for the annual community gathering.', 'Manuscript', 'Gathering committee', '1971', 'Lakeside community collection', 'Lakeside Elders Council', 'Names are shown with the committee''s permission.', 'Credit the Lakeside Elders Council', 'Public', 'record-11.svg'),
    (12, 'River Crossing Landscape Painting', 'Oil painting of the river crossing by a community artist.', 'Artwork', 'A. Merrick', '1983', 'Gift of the artist''s family in 2001', 'River Plains Cultural Committee', 'The artist''s family asked for the title to be used in full.', 'Credit the artist and the community', 'Public', 'record-12.svg'),
    (13, 'Ceremonial Site Photograph Series', 'Six photographs taken at a community ceremony site.', 'Photograph', 'Visiting photographer', '1974', 'Library photograph collection', 'Lakeside Elders Council', 'Shows a place and ceremony that are not for public viewing.', 'Not yet decided', 'Restricted', 'record-13.svg'),
    (14, 'Children''s Language Songs Tape', 'Audio tape of children''s songs used in a language class.', 'Language material', 'Community language group', '2003', 'Shared with the library in 2004', 'Coastal Community Council', 'Shared for learning. Please credit the group.', 'Credit the community language group', 'Public', 'record-14.svg'),
    (15, 'Stone Tool Collection Record', 'Catalogue record for a set of stone tools donated by a landholder.', 'Cultural artefact', 'Donated by a landholder', 'c.1900', 'Donated to the museum in 1958', 'Lakeside Elders Council', 'Where the tools were found has not been recorded.', 'Not yet decided', 'Restricted', 'record-15.svg'),
    (16, 'Coastal Fishing Season Chart', 'Illustrated chart of fishing and gathering seasons on the coast.', 'Artwork', 'L. Armstrong', '1991', 'Library poster collection', 'Coastal Community Council', 'Painted by a community artist.', 'View at the library by approved request', 'Restricted', 'record-16.svg');

-- Traditional Knowledge labels available for assignment to collection items
INSERT INTO CulturalLabel (labelId, labelName, labelDescription) VALUES
    (1, 'TK Attribution', 'Name and credit the community correctly'),
    (2, 'TK Seasonal', 'Only appropriate to share or use at certain times of year'),
    (3, 'TK Culturally Sensitive', 'Needs careful handling'),
    (4, 'TK Secret/Sacred', 'Must not be widely shared'),
    (5, 'TK Non-Commercial', 'Must not be used for commercial purposes');

-- Assign cultural labels to the sample collection items
INSERT INTO ItemLabel (itemId, labelId) VALUES
    (1, 1),
    (2, 2),
    (2, 5),
    (3, 3),
    (4, 3),
    (5, 1),
    (5, 5),
    (7, 1),
    (8, 1),
    (9, 3),
    (9, 4),
    (10, 3),
    (10, 4),
    (11, 1),
    (12, 1),
    (13, 3),
    (13, 4),
    (14, 1),
    (16, 1);

-- Sample open and completed assessments for collection items
INSERT INTO Assessment (assessmentId, itemId, reviewerId, openedDate, status) VALUES
    (1, 1, 4, '2026-03-02 09:00:00', 'Decided'),
    (2, 2, 5, '2026-03-02 09:10:00', 'Decided'),
    (3, 3, 4, '2026-03-02 09:20:00', 'Decided'),
    (4, 5, 6, '2026-03-09 10:00:00', 'Decided'),
    (5, 4, 5, '2026-10-20 10:00:00', 'In review'),
    (6, 7, 4, '2026-04-06 11:00:00', 'Decided'),
    (7, 8, 6, '2026-04-06 11:10:00', 'Decided'),
    (8, 9, 6, '2026-11-10 13:00:00', 'In review'),
    (9, 10, 5, '2026-05-11 09:30:00', 'Decided'),
    (10, 11, 4, '2026-05-18 10:30:00', 'Decided'),
    (11, 12, 5, '2026-05-18 10:45:00', 'Decided'),
    (12, 14, 6, '2026-06-01 11:00:00', 'Decided'),
    (13, 16, 6, '2026-06-08 09:15:00', 'Decided'),
    (14, 2, 5, '2026-03-20 17:10:00', 'Decided'),
    (15, 2, NULL, '2026-10-28 18:45:00', 'In review'),
    (16, 3, 4, '2026-03-25 08:30:00', 'Decided'),
    (17, 3, NULL, '2026-11-12 20:15:00', 'In review'),
    (18, 16, NULL, '2026-11-01 09:05:00', 'In review'),
    (19, 2, 5, '2026-04-08 10:00:00', 'Decided'),
    (20, 4, NULL, '2026-12-01 10:00:00', 'In review'),
    (21, 4, NULL, '2026-12-05 14:30:00', 'In review');

-- Sample assessment discussions, proposed changes and recommendations
INSERT INTO AssessmentComment (commentId, assessmentId, authorId, commentText, proposedChange, changeStatus, recommendation, createdDate) VALUES
    (1, 5, 2, 'Provenance: transferred from the mission station archive in 1971. Pages 14-38 name individuals.', NULL, 'None', NULL, '2026-10-21 09:15:00'),
    (2, 5, 5, 'Many names belong to people who have passed away. Consult the community before release.', 'Add label TK Culturally Sensitive', 'Proposed', NULL, '2026-10-23 14:40:00'),
    (3, 5, 4, 'Agree the names need care. Could it be restricted so families can view it at the library?', 'Set access conditions: view at the library with family support', 'Proposed', 'Rejected', '2026-10-26 11:05:00'),
    (4, 2, 5, 'Seasonal notes should be shared with explanation. Restricted viewing seems right.', 'Add label TK Seasonal', 'Approved', 'Rejected', '2026-03-10 10:20:00'),
    (5, 8, 3, 'Recording came from the oral history project. The tape is in good condition.', NULL, 'None', NULL, '2026-11-11 08:50:00'),
    (6, 8, 6, 'Parts of this story are for initiated people only. Please do not decide yet.', NULL, 'None', 'Rejected', '2026-11-12 16:05:00'),
    (7, 1, 4, 'Matches the community''s records. Happy for it to be public with credit.', NULL, 'None', 'Approved', '2026-03-12 10:00:00');

-- Sample approved and rejected decisions with rationale and access conditions
INSERT INTO AccessDecision (decisionId, assessmentId, decidedBy, decisionType, conditions, rationale, decisionDate, validUntil) VALUES
    (1, 1, 4, 'Approved', 'Credit the Lakeside Elders Council', 'Community agreed the photograph can be shared online.', '2026-03-16 14:00:00', '2031-03-16'),
    (2, 2, 5, 'Rejected', 'View at the library by approved request', 'Seasonal knowledge: record can be public, file stays restricted.', '2026-03-16 14:20:00', NULL),
    (3, 3, 4, 'Rejected', 'Not for public display', 'Personal recording: community asked that it stays private.', '2026-03-23 11:30:00', NULL),
    (4, 4, 6, 'Approved', 'Credit the community. Non-commercial use only', 'Shared with the permission of the council.', '2026-03-30 15:00:00', '2028-03-30'),
    (5, 6, 4, 'Approved', 'Credit the Coastal Community Council', 'Council agreed the photographs can be shared. Site locations stay hidden.', '2026-04-20 10:10:00', '2031-04-20'),
    (6, 7, 6, 'Approved', 'Please do not change the words', 'Language group confirmed the word list can be public.', '2026-04-20 10:30:00', NULL),
    (7, 9, 5, 'Rejected', 'Not for public display', 'The design has a restricted meaning. Keep it out of public view.', '2026-05-25 16:00:00', NULL),
    (8, 10, 4, 'Approved', 'Credit the Lakeside Elders Council', 'Committee agreed the programme can be shared.', '2026-06-01 09:40:00', '2030-06-01'),
    (9, 11, 5, 'Approved', 'Credit the artist and the community', 'The artist''s family gave permission.', '2026-06-01 09:55:00', NULL),
    (10, 12, 6, 'Approved', 'Credit the community language group', 'Shared for learning by the language group.', '2026-06-15 13:20:00', NULL),
    (11, 13, 6, 'Rejected', 'Access by approved request', 'The chart must remain restricted.', '2026-06-22 10:00:00', NULL),
    (12, 14, 5, 'Rejected', NULL, 'The proposed research requires further community consultation.', '2026-03-24 14:00:00', NULL),
    (13, 16, 4, 'Rejected', NULL, 'The proposed use is not appropriate for this recording.', '2026-03-30 11:00:00', NULL),
    (14, 19, 5, 'Approved', 'Non-commercial educational use only', 'The proposed educational use is appropriate.', '2026-04-10 14:00:00', NULL);

-- Sample individual access requests
INSERT INTO AccessRequest (requestId, userId, assessmentId, contactPhone, purpose, preferredDate, submittedDate, status) VALUES
    (1, 7, 14, '0400 000 001', 'Research for a thesis chapter on seasonal land management', NULL, '2026-03-20 17:10:00', 'Rejected'),
    (2, 9, 15, NULL, 'Research on traditional seasonal plant use', NULL, '2026-10-28 18:45:00', 'Submitted'),
    (3, 9, 16, '0400 000 003', 'Compare the audio with a published article', NULL, '2026-03-25 08:30:00', 'Rejected'),
    (4, 7, 17, '0400 000 001','Research on oral storytelling for a thesis chapter', '2027-01-20', '2026-11-12 20:15:00', 'Submitted'),
    (5, 8, 18, NULL, 'Research on traditional fishing seasons', NULL, '2026-11-01 09:05:00', 'Submitted'),
    (6, 8, 19, NULL, 'Teaching resource about seasonal plant use', NULL, '2026-04-08 10:00:00', 'Approved'),
    (7, 7, 20, '0400 000 001', 'Research on mission station correspondence', NULL, '2026-12-01 10:00:00', 'Submitted'),
    (8, 9, 21, NULL, 'Family history research using the ledger', NULL, '2026-12-05 14:30:00', 'Submitted');