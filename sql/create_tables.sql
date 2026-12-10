-- Traffic Management System - schema
-- MySQL 8.0+. Tables are created in foreign-key-safe order.

CREATE TABLE IF NOT EXISTS Driver (
    DriverID INT AUTO_INCREMENT PRIMARY KEY,
    FullName VARCHAR(100) NOT NULL,
    Gender ENUM('Male', 'Female', 'Other') NOT NULL,
    DateOfBirth DATE NOT NULL,
    Phone VARCHAR(15) UNIQUE NOT NULL,
    Address VARCHAR(255),
    LicenseNumber VARCHAR(20) UNIQUE NOT NULL,
    LicenseIssueDate DATE NOT NULL,
    LicenseExpiryDate DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS Officer (
    OfficerID INT AUTO_INCREMENT PRIMARY KEY,
    OfficerName VARCHAR(100) NOT NULL,
    `Rank` VARCHAR(50) NOT NULL,
    Station VARCHAR(100) NOT NULL,
    Phone VARCHAR(15) UNIQUE NOT NULL,
    Email VARCHAR(100) UNIQUE,
    JoiningDate DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS Violation (
    ViolationID INT AUTO_INCREMENT PRIMARY KEY,
    ViolationName VARCHAR(100) NOT NULL,
    FineAmount DECIMAL(10,2) NOT NULL,
    Description VARCHAR(255),
    VehicleType ENUM('Two Wheeler','Three Wheeler','Four Wheeler','Heavy Vehicle','All') DEFAULT 'All'
);

CREATE TABLE IF NOT EXISTS TrafficSignal (
    SignalID INT AUTO_INCREMENT PRIMARY KEY,
    SignalName VARCHAR(100),
    Location VARCHAR(150) NOT NULL,
    Status ENUM('Working','Under Maintenance','Not Working') DEFAULT 'Working',
    InstallationDate DATE,
    LastMaintenance DATE
);

CREATE TABLE IF NOT EXISTS Vehicle (
    VehicleID INT AUTO_INCREMENT PRIMARY KEY,
    RegistrationNumber VARCHAR(20) UNIQUE NOT NULL,
    DriverID INT NOT NULL,
    VehicleType ENUM('Two Wheeler', 'Three Wheeler', 'Four Wheeler', 'Heavy Vehicle') NOT NULL,
    Brand VARCHAR(50) NOT NULL,
    Model VARCHAR(50) NOT NULL,
    Color VARCHAR(30),
    ManufacturingYear YEAR NOT NULL,
    EngineNumber VARCHAR(30) UNIQUE NOT NULL,
    ChassisNumber VARCHAR(30) UNIQUE NOT NULL,

    FOREIGN KEY (DriverID)
        REFERENCES Driver(DriverID)
);

CREATE TABLE IF NOT EXISTS Challan (
    ChallanID INT AUTO_INCREMENT PRIMARY KEY,
    DriverID INT NOT NULL,
    VehicleID INT NOT NULL,
    OfficerID INT NOT NULL,
    ViolationID INT NOT NULL,
    ChallanDate DATE NOT NULL,
    ChallanTime TIME NOT NULL,
    Location VARCHAR(150) NOT NULL,
    Status ENUM('Pending', 'Paid', 'Cancelled') DEFAULT 'Pending',

    FOREIGN KEY (DriverID)
        REFERENCES Driver(DriverID),

    FOREIGN KEY (VehicleID)
        REFERENCES Vehicle(VehicleID),

    FOREIGN KEY (OfficerID)
        REFERENCES Officer(OfficerID),

    FOREIGN KEY (ViolationID)
        REFERENCES Violation(ViolationID)
);

CREATE TABLE IF NOT EXISTS Payment (
    PaymentID INT AUTO_INCREMENT PRIMARY KEY,
    ChallanID INT NOT NULL UNIQUE,
    Amount DECIMAL(10,2) NOT NULL,
    PaymentMethod ENUM('Cash', 'UPI', 'Credit Card', 'Debit Card', 'Net Banking') NOT NULL,
    PaymentDate DATE NOT NULL,
    PaymentStatus ENUM('Paid', 'Pending', 'Failed') DEFAULT 'Pending',
    TransactionID VARCHAR(50) UNIQUE,

    FOREIGN KEY (ChallanID)
        REFERENCES Challan(ChallanID)
);

CREATE TABLE IF NOT EXISTS Accident (
    AccidentID INT AUTO_INCREMENT PRIMARY KEY,
    VehicleID INT NOT NULL,
    DriverID INT NOT NULL,
    OfficerID INT NOT NULL,
    AccidentDate DATE NOT NULL,
    AccidentTime TIME NOT NULL,
    Location VARCHAR(150) NOT NULL,
    Severity ENUM('Minor', 'Major', 'Fatal') NOT NULL,
    Description TEXT,

    FOREIGN KEY (VehicleID)
        REFERENCES Vehicle(VehicleID),

    FOREIGN KEY (DriverID)
        REFERENCES Driver(DriverID),

    FOREIGN KEY (OfficerID)
        REFERENCES Officer(OfficerID)
);
