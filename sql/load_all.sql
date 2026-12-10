-- Ordered loader for an empty TrafficManagementSystem database.
-- Run from the repository root, or pass this file to the mysql CLI from that directory.
-- For a re-runnable rebuild, use reset_and_run.sql instead.

SOURCE sql/create_database.sql;
SOURCE sql/create_tables.sql;
SOURCE sql/triggers.sql;

SOURCE sql/insert_driver_data.sql;
SOURCE sql/insert_officers_data.sql;
SOURCE sql/insert_violation_data.sql;
SOURCE sql/insert_traffic_signal.sql;
SOURCE sql/insert_vehicle_data.sql;
SOURCE sql/insert_challan_data.sql;
SOURCE sql/insert_payment_data.sql;
SOURCE sql/insert_accident_data.sql;

SOURCE sql/view.sql;
SOURCE sql/procedures.sql;
