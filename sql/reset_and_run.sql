-- Re-runnable full rebuild: reset (drop + recreate) then load everything.
-- Run from the repository root.
-- WARNING: destroys existing TrafficManagementSystem data.

SOURCE sql/reset.sql;
SOURCE sql/load_all.sql;
