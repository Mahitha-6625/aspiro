-- Non-destructive migration: add approval_status to existing users table
-- Existing users default to 'approved' so they continue working unchanged.
ALTER TABLE users
  ADD COLUMN approval_status VARCHAR(20) NOT NULL DEFAULT 'approved' AFTER role,
  ADD INDEX ix_users_approval_status (approval_status);
