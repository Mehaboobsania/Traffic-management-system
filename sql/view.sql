-- Traffic Management System - views
-- Original view names and columns are preserved.
-- DROP ... IF EXISTS makes this script safe to re-run.

DROP VIEW IF EXISTS DriverVehicleView;
DROP VIEW IF EXISTS ChallanReport;
DROP VIEW IF EXISTS PaymentDetails;
DROP VIEW IF EXISTS AccidentReport;
DROP VIEW IF EXISTS PendingChallans;

CREATE VIEW DriverVehicleView AS
SELECT
    d.DriverID,
    d.FullName,
    d.Phone,
    v.RegistrationNumber,
    v.Brand,
    v.Model,
    v.VehicleType
FROM Driver d
JOIN Vehicle v
ON d.DriverID = v.DriverID;

CREATE VIEW ChallanReport AS
SELECT
    c.ChallanID,
    d.FullName,
    v.RegistrationNumber,
    o.OfficerName,
    vi.ViolationName,
    vi.FineAmount,
    c.ChallanDate,
    c.Location,
    c.Status
FROM Challan c
JOIN Driver d
ON c.DriverID = d.DriverID
JOIN Vehicle v
ON c.VehicleID = v.VehicleID
JOIN Officer o
ON c.OfficerID = o.OfficerID
JOIN Violation vi
ON c.ViolationID = vi.ViolationID;

CREATE VIEW PaymentDetails AS
SELECT
    p.PaymentID,
    c.ChallanID,
    d.FullName,
    p.Amount,
    p.PaymentMethod,
    p.PaymentDate,
    p.PaymentStatus
FROM Payment p
JOIN Challan c
ON p.ChallanID = c.ChallanID
JOIN Driver d
ON c.DriverID = d.DriverID;

CREATE VIEW AccidentReport AS
SELECT
    a.AccidentID,
    d.FullName,
    v.RegistrationNumber,
    o.OfficerName,
    a.Location,
    a.AccidentDate,
    a.Severity
FROM Accident a
JOIN Driver d
ON a.DriverID = d.DriverID
JOIN Vehicle v
ON a.VehicleID = v.VehicleID
JOIN Officer o
ON a.OfficerID = o.OfficerID;

CREATE VIEW PendingChallans AS
SELECT
    c.ChallanID,
    d.FullName,
    v.RegistrationNumber,
    vi.ViolationName,
    vi.FineAmount
FROM Challan c
JOIN Driver d
ON c.DriverID = d.DriverID
JOIN Vehicle v
ON c.VehicleID = v.VehicleID
JOIN Violation vi
ON c.ViolationID = vi.ViolationID
WHERE c.Status = 'Pending';
