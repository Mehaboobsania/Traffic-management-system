-- Traffic Management System - stored procedures
-- Original procedure names and results are preserved.
-- GetTotalRevenue counts only payments whose PaymentStatus is 'Paid'.
-- DROP ... IF EXISTS makes this script safe to re-run.

DROP PROCEDURE IF EXISTS GetAllDrivers;
DROP PROCEDURE IF EXISTS GetDriverChallans;
DROP PROCEDURE IF EXISTS GetDriverVehicles;
DROP PROCEDURE IF EXISTS GetPaidChallans;
DROP PROCEDURE IF EXISTS GetTotalRevenue;

DELIMITER //

CREATE PROCEDURE GetAllDrivers()
BEGIN
    SELECT * FROM Driver;
END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE GetDriverChallans(IN p_DriverID INT)
BEGIN
    SELECT *
    FROM Challan
    WHERE DriverID = p_DriverID;
END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE GetDriverVehicles(IN p_DriverID INT)
BEGIN
    SELECT *
    FROM Vehicle
    WHERE DriverID = p_DriverID;
END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE GetPaidChallans()
BEGIN
    SELECT *
    FROM Challan
    WHERE Status='Paid';
END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE GetTotalRevenue()
BEGIN
    SELECT SUM(Amount) AS TotalRevenue
    FROM Payment
    WHERE PaymentStatus = 'Paid';
END //

DELIMITER ;
