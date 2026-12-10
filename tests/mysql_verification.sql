-- Real-database verification for TrafficManagementSystem.
-- Run AFTER sql/reset_and_run.sql (or sql/run.sql) against MySQL 8.0+/MariaDB:
--   mysql -u root -p TrafficManagementSystem < tests/mysql_verification.sql
--
-- The script is read-only with respect to project tables. It creates and drops
-- a temporary verification_failures table and a temporary verification procedure.
-- It prints any failures, prints verification_failure_count, and SIGNALs an
-- error if failure_count > 0. It intentionally verifies a loaded sample database,
-- not an empty schema.

USE TrafficManagementSystem;

DROP PROCEDURE IF EXISTS VerifyTrafficManagementSystem;

DELIMITER //

CREATE PROCEDURE VerifyTrafficManagementSystem()
BEGIN
    DECLARE failure_count INT DEFAULT 0;

    DROP TEMPORARY TABLE IF EXISTS verification_failures;
    CREATE TEMPORARY TABLE verification_failures (
        check_name VARCHAR(100) NOT NULL,
        detail VARCHAR(500) NOT NULL
    );

    -- Required base tables.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'required_table_missing', required.table_name
    FROM (
        SELECT 'Driver' AS table_name UNION ALL
        SELECT 'Officer' UNION ALL
        SELECT 'Violation' UNION ALL
        SELECT 'TrafficSignal' UNION ALL
        SELECT 'Vehicle' UNION ALL
        SELECT 'Challan' UNION ALL
        SELECT 'Payment' UNION ALL
        SELECT 'Accident'
    ) AS required
    WHERE NOT EXISTS (
        SELECT 1
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = DATABASE()
          AND TABLE_NAME = required.table_name
          AND TABLE_TYPE = 'BASE TABLE'
    );

    -- Required views.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'required_view_missing', required.view_name
    FROM (
        SELECT 'DriverVehicleView' AS view_name UNION ALL
        SELECT 'ChallanReport' UNION ALL
        SELECT 'PaymentDetails' UNION ALL
        SELECT 'AccidentReport' UNION ALL
        SELECT 'PendingChallans'
    ) AS required
    WHERE NOT EXISTS (
        SELECT 1
        FROM information_schema.VIEWS
        WHERE TABLE_SCHEMA = DATABASE()
          AND TABLE_NAME = required.view_name
    );

    -- Required stored procedures.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'required_procedure_missing', required.procedure_name
    FROM (
        SELECT 'GetAllDrivers' AS procedure_name UNION ALL
        SELECT 'GetDriverChallans' UNION ALL
        SELECT 'GetDriverVehicles' UNION ALL
        SELECT 'GetPaidChallans' UNION ALL
        SELECT 'GetTotalRevenue'
    ) AS required
    WHERE NOT EXISTS (
        SELECT 1
        FROM information_schema.ROUTINES
        WHERE ROUTINE_SCHEMA = DATABASE()
          AND ROUTINE_TYPE = 'PROCEDURE'
          AND ROUTINE_NAME = required.procedure_name
    );

    -- Required triggers.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'required_trigger_missing', required.trigger_name
    FROM (
        SELECT 'CheckFineAmount' AS trigger_name UNION ALL
        SELECT 'CheckDOB' UNION ALL
        SELECT 'DefaultChallanStatus' UNION ALL
        SELECT 'CheckPaymentAmount' UNION ALL
        SELECT 'CheckAccidentDate'
    ) AS required
    WHERE NOT EXISTS (
        SELECT 1
        FROM information_schema.TRIGGERS
        WHERE TRIGGER_SCHEMA = DATABASE()
          AND TRIGGER_NAME = required.trigger_name
    );

    -- Trigger timing/table checks.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'trigger_definition_mismatch', trigger_name
    FROM (
        SELECT 'CheckFineAmount' AS trigger_name, 'Violation' AS event_object_table UNION ALL
        SELECT 'CheckDOB', 'Driver' UNION ALL
        SELECT 'DefaultChallanStatus', 'Challan' UNION ALL
        SELECT 'CheckPaymentAmount', 'Payment' UNION ALL
        SELECT 'CheckAccidentDate', 'Accident'
    ) AS required
    JOIN information_schema.TRIGGERS t
      ON t.TRIGGER_SCHEMA = DATABASE()
     AND t.TRIGGER_NAME = required.trigger_name
    WHERE t.ACTION_TIMING <> 'BEFORE'
       OR t.EVENT_MANIPULATION <> 'INSERT'
       OR t.EVENT_OBJECT_TABLE <> required.event_object_table;

    -- GetTotalRevenue definition checks.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'GetTotalRevenue_filter_missing', 'PaymentStatus + Paid + SUM(Amount) + TotalRevenue'
    FROM information_schema.ROUTINES
    WHERE ROUTINE_SCHEMA = DATABASE()
      AND ROUTINE_TYPE = 'PROCEDURE'
      AND ROUTINE_NAME = 'GetTotalRevenue'
      AND (
           ROUTINE_DEFINITION NOT LIKE '%SUM(Amount)%'
        OR ROUTINE_DEFINITION NOT LIKE '%TotalRevenue%'
        OR ROUTINE_DEFINITION NOT LIKE '%PaymentStatus%'
        OR ROUTINE_DEFINITION NOT LIKE '%Paid%'
      );

    -- Vehicle references.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Vehicle_DriverID_reference', CAST(v.VehicleID AS CHAR)
    FROM Vehicle v
    LEFT JOIN Driver d ON d.DriverID = v.DriverID
    WHERE v.DriverID IS NULL OR d.DriverID IS NULL;

    -- Challan references.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Challan_DriverID_reference', CAST(c.ChallanID AS CHAR)
    FROM Challan c LEFT JOIN Driver d ON d.DriverID = c.DriverID
    WHERE c.DriverID IS NULL OR d.DriverID IS NULL;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Challan_VehicleID_reference', CAST(c.ChallanID AS CHAR)
    FROM Challan c LEFT JOIN Vehicle v ON v.VehicleID = c.VehicleID
    WHERE c.VehicleID IS NULL OR v.VehicleID IS NULL;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Challan_OfficerID_reference', CAST(c.ChallanID AS CHAR)
    FROM Challan c LEFT JOIN Officer o ON o.OfficerID = c.OfficerID
    WHERE c.OfficerID IS NULL OR o.OfficerID IS NULL;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Challan_ViolationID_reference', CAST(c.ChallanID AS CHAR)
    FROM Challan c LEFT JOIN Violation vi ON vi.ViolationID = c.ViolationID
    WHERE c.ViolationID IS NULL OR vi.ViolationID IS NULL;

    -- Payment references.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Payment_ChallanID_reference', CAST(p.PaymentID AS CHAR)
    FROM Payment p LEFT JOIN Challan c ON c.ChallanID = p.ChallanID
    WHERE p.ChallanID IS NULL OR c.ChallanID IS NULL;

    -- Accident references.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Accident_VehicleID_reference', CAST(a.AccidentID AS CHAR)
    FROM Accident a LEFT JOIN Vehicle v ON v.VehicleID = a.VehicleID
    WHERE a.VehicleID IS NULL OR v.VehicleID IS NULL;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Accident_DriverID_reference', CAST(a.AccidentID AS CHAR)
    FROM Accident a LEFT JOIN Driver d ON d.DriverID = a.DriverID
    WHERE a.DriverID IS NULL OR d.DriverID IS NULL;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Accident_OfficerID_reference', CAST(a.AccidentID AS CHAR)
    FROM Accident a LEFT JOIN Officer o ON o.OfficerID = a.OfficerID
    WHERE a.OfficerID IS NULL OR o.OfficerID IS NULL;

    -- Challan validity + ownership checks.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Challan_required_values', CAST(c.ChallanID AS CHAR)
    FROM Challan c
    WHERE c.DriverID IS NULL
       OR c.VehicleID IS NULL
       OR c.OfficerID IS NULL
       OR c.ViolationID IS NULL
       OR c.ChallanDate IS NULL
       OR c.ChallanTime IS NULL
       OR c.Location IS NULL
       OR c.Location = ''
       OR c.Status IS NULL;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Challan_status_invalid', CONCAT(c.ChallanID, ':', COALESCE(c.Status, 'NULL'))
    FROM Challan c
    WHERE c.Status IS NULL
       OR c.Status NOT IN ('Pending', 'Paid', 'Cancelled');

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Challan_vehicle_ownership', CONCAT(c.ChallanID, ' driver ', c.DriverID, ' vehicle-driver ', v.DriverID)
    FROM Challan c
    JOIN Vehicle v ON v.VehicleID = c.VehicleID
    WHERE v.DriverID <> c.DriverID;

    -- Payment checks + amounts.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'CheckPaymentAmount', CONCAT(p.PaymentID, ' amount ', p.Amount)
    FROM Payment p
    WHERE p.Amount IS NULL OR p.Amount <= 0;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Payment_amount_mismatch', CONCAT(
        p.PaymentID,
        ' paid ', p.Amount,
        ' FineAmount ', vi.FineAmount,
        ' ChallanID ', p.ChallanID
    )
    FROM Payment p
    JOIN Challan c ON c.ChallanID = p.ChallanID
    JOIN Violation vi ON vi.ViolationID = c.ViolationID
    WHERE p.Amount <> vi.FineAmount;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Payment_status_invalid', CONCAT(p.PaymentID, ':', COALESCE(p.PaymentStatus, 'NULL'))
    FROM Payment p
    WHERE p.PaymentStatus IS NULL
       OR p.PaymentStatus NOT IN ('Paid', 'Pending', 'Failed');

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Payment_method_invalid', CONCAT(p.PaymentID, ':', COALESCE(p.PaymentMethod, 'NULL'))
    FROM Payment p
    WHERE p.PaymentMethod IS NULL
       OR p.PaymentMethod NOT IN ('Cash', 'UPI', 'Credit Card', 'Debit Card', 'Net Banking');

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Payment_required_values', CAST(p.PaymentID AS CHAR)
    FROM Payment p
    WHERE p.PaymentDate IS NULL
       OR p.PaymentMethod IS NULL
       OR p.ChallanID IS NULL;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Payment_ChallanID_duplicate', CAST(p.ChallanID AS CHAR)
    FROM Payment p
    GROUP BY p.ChallanID
    HAVING COUNT(*) > 1;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'TransactionID_duplicate', p.TransactionID
    FROM Payment p
    WHERE p.TransactionID IS NOT NULL
    GROUP BY p.TransactionID
    HAVING COUNT(*) > 1;

    -- Paid challan <-> Paid payment coverage.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Paid_challan_without_Paid_payment', CAST(c.ChallanID AS CHAR)
    FROM Challan c
    LEFT JOIN Payment p
      ON p.ChallanID = c.ChallanID
     AND p.PaymentStatus = 'Paid'
    WHERE c.Status = 'Paid'
      AND p.PaymentID IS NULL;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Paid_payment_without_Paid_challan', CAST(p.PaymentID AS CHAR)
    FROM Payment p
    JOIN Challan c ON c.ChallanID = p.ChallanID
    WHERE p.PaymentStatus = 'Paid'
      AND c.Status <> 'Paid';

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Paid_challan_without_any_payment', CAST(c.ChallanID AS CHAR)
    FROM Challan c
    LEFT JOIN Payment p ON p.ChallanID = c.ChallanID
    WHERE c.Status = 'Paid'
      AND p.PaymentID IS NULL;

    -- Original CheckFineAmount invariant on seeded data.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'CheckFineAmount', CONCAT(vi.ViolationID, ' FineAmount ', vi.FineAmount)
    FROM Violation vi
    WHERE vi.FineAmount IS NULL OR vi.FineAmount < 0;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Violation_required_values', CAST(vi.ViolationID AS CHAR)
    FROM Violation vi
    WHERE vi.ViolationName IS NULL OR vi.ViolationName = '' OR vi.FineAmount IS NULL;

    -- Original CheckDOB invariant on seeded data.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'CheckDOB', CONCAT(d.DriverID, ' DateOfBirth ', d.DateOfBirth)
    FROM Driver d
    WHERE d.DateOfBirth IS NULL OR d.DateOfBirth > CURDATE();

    -- Accident checks.
    INSERT INTO verification_failures (check_name, detail)
    SELECT 'CheckAccidentDate', CONCAT(a.AccidentID, ' AccidentDate ', a.AccidentDate)
    FROM Accident a
    WHERE a.AccidentDate IS NULL OR a.AccidentDate > CURDATE();

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Accident_required_values', CAST(a.AccidentID AS CHAR)
    FROM Accident a
    WHERE a.VehicleID IS NULL
       OR a.DriverID IS NULL
       OR a.OfficerID IS NULL
       OR a.AccidentDate IS NULL
       OR a.AccidentTime IS NULL
       OR a.Location IS NULL
       OR a.Location = ''
       OR a.Severity IS NULL;

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Accident_severity_invalid', CONCAT(a.AccidentID, ':', COALESCE(a.Severity, 'NULL'))
    FROM Accident a
    WHERE a.Severity IS NULL
       OR a.Severity NOT IN ('Minor', 'Major', 'Fatal');

    INSERT INTO verification_failures (check_name, detail)
    SELECT 'Accident_vehicle_ownership', CONCAT(a.AccidentID, ' driver ', a.DriverID, ' vehicle-driver ', v.DriverID)
    FROM Accident a
    JOIN Vehicle v ON v.VehicleID = a.VehicleID
    WHERE v.DriverID <> a.DriverID;

    -- Useful loaded-data sanity counts (informational result set).
    SELECT
        (SELECT COUNT(*) FROM Driver) AS drivers,
        (SELECT COUNT(*) FROM Officer) AS officers,
        (SELECT COUNT(*) FROM Violation) AS violations,
        (SELECT COUNT(*) FROM TrafficSignal) AS traffic_signals,
        (SELECT COUNT(*) FROM Vehicle) AS vehicles,
        (SELECT COUNT(*) FROM Challan) AS challans,
        (SELECT COUNT(*) FROM Payment) AS payments,
        (SELECT COUNT(*) FROM Accident) AS accidents;

    SELECT COUNT(*) INTO failure_count FROM verification_failures;
    SELECT * FROM verification_failures ORDER BY check_name, detail;
    SELECT failure_count AS verification_failure_count;

    DROP TEMPORARY TABLE verification_failures;

    IF failure_count > 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT='Traffic Management verification failed; inspect output';
    END IF;
END //

DELIMITER ;

CALL VerifyTrafficManagementSystem();

DROP PROCEDURE IF EXISTS VerifyTrafficManagementSystem;
