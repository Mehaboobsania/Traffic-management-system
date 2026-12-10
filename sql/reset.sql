-- Re-runnable destructive reset.
-- WARNING: drops the entire TrafficManagementSystem database, including data.
DROP DATABASE IF EXISTS TrafficManagementSystem;

CREATE DATABASE TrafficManagementSystem
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE TrafficManagementSystem;
