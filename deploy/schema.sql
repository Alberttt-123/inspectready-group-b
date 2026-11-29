-- Execute in each service-specific database; never share cross-service tables.
CREATE TABLE IF NOT EXISTS records (
 id VARCHAR(64) PRIMARY KEY,
 body LONGTEXT NOT NULL
) CHARACTER SET utf8mb4;
-- Databases/users are initialized by Helm with private credentials.
-- Profile JSON: name, organization, role.
-- Dataset JSON: metadata, validation, immutable uploaded rows.
-- Analysis JSON: dataset ID, timestamp, executed metrics/charts/report.
