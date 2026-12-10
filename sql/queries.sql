-- Traffic Management System - original query collection
-- Run after reset_and_run.sql / run.sql has loaded the sample data.
-- Revenue counts only payments whose PaymentStatus is 'Paid'.

SELECT * FROM Driver;

SELECT * FROM Officer;

SELECT * FROM Vehicle;

SELECT * FROM Violation;

SELECT * FROM Challan;

SELECT * FROM Challan
WHERE Status='Paid';

SELECT * FROM Challan
WHERE Status='Pending';

SELECT * FROM Accident;

SELECT * FROM Payment;

SELECT * FROM Vehicle
WHERE VehicleType='Two Wheeler';

SELECT * FROM Driver
WHERE Gender='Female';

SELECT * FROM Vehicle
WHERE Brand='Hyundai';

SELECT * FROM Violation
WHERE FineAmount>1000;

SELECT * FROM Accident
WHERE Severity='Major';

SELECT * FROM Driver
ORDER BY FullName;

SELECT * FROM Vehicle
ORDER BY ManufacturingYear DESC;

SELECT * FROM Officer
ORDER BY JoiningDate;

SELECT * FROM Challan
ORDER BY ChallanDate DESC;

SELECT COUNT(*) AS TotalDrivers
FROM Driver;

SELECT COUNT(*) AS TotalVehicles
FROM Vehicle;

SELECT SUM(Amount) AS TotalRevenue
FROM Payment
WHERE PaymentStatus='Paid';

SELECT AVG(FineAmount)
FROM Violation;

SELECT MAX(FineAmount)
FROM Violation;

SELECT VehicleType,COUNT(*)
FROM Vehicle
GROUP BY VehicleType;

SELECT Gender,COUNT(*)
FROM Driver
GROUP BY Gender;

SELECT Status,COUNT(*)
FROM Challan
GROUP BY Status;

SELECT d.FullName,v.RegistrationNumber
FROM Driver d
JOIN Vehicle v
ON d.DriverID=v.DriverID;

SELECT c.ChallanID,o.OfficerName
FROM Challan c
JOIN Officer o
ON c.OfficerID=o.OfficerID;

SELECT *
FROM Driver
WHERE DriverID NOT IN
(
SELECT DriverID
FROM Accident
);

SELECT *
FROM Officer
WHERE OfficerID NOT IN
(
SELECT OfficerID
FROM Challan
);

SELECT *
FROM Violation
WHERE FineAmount=
(
SELECT MAX(FineAmount)
FROM Violation
);

SELECT *
FROM Vehicle
WHERE ManufacturingYear=
(
SELECT MAX(ManufacturingYear)
FROM Vehicle
);
