// Ensure strict uniqueness bounds across node identifiers
CREATE CONSTRAINT unique_user_id IF NOT EXISTS
FOR (u:User) REQUIRE u.id IS UNIQUE;

CREATE CONSTRAINT unique_milestone_id IF NOT EXISTS
FOR (m:Milestone) REQUIRE m.id IS UNIQUE;

// Accelerate query traversals during lookup validations
CREATE INDEX user_namespace_idx IF NOT EXISTS
FOR (u:User) REQUIRE u.username;

CREATE INDEX milestone_status_idx IF NOT EXISTS
FOR (m:Milestone) REQUIRE m.status;
