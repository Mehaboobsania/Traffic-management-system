# Traffic Management System (MySQL SQL Project)

A complete, re-runnable MySQL version of the original **Traffic Management System** SQL project. It keeps the original eight tables, full seed data, five views, five stored procedures, five triggers, query collection, screenshots, ER diagram, and MIT license, while correcting confirmed SQL issues and documenting an ordered, verified build path.

No external application, web server, ORM, or generated data file is required. The only runtime needed for a real database build is **MySQL 8.0+** (MariaDB may work for the shown SQL, but only MySQL syntax checks are claimed here) and the `mysql` command-line client. `sqlfluff` and Python are used only by the verification scripts; they are not needed to run the SQL itself.

> **Verification status:** Real MySQL/MariaDB runtime verification is **not verified** in this environment. No MySQL/MariaDB server or client was available. What was checked is listed under [Verification](#verification) and [Verification Status](#verification-status); nothing here claims a real database run.

---

## Project Structure

```text
Traffic-management-system/
├── .gitignore
├── LICENSE                         MIT license preserved from original
├── README.md                       This document
├── er_diagram.png                  Original ER diagram
├── screenshots/                    Original screenshots, preserved byte-for-byte
│   ├── challan_data.jpeg
│   ├── driver_data.jpeg
│   ├── join_query.jpeg
│   ├── procedure_output.jpeg
│   ├── tables.jpeg
│   ├── trigger_output.jpeg
│   └── view_output.jpeg
├── sql/
│   ├── create_database.sql
│   ├── create_tables.sql
│   ├── insert_driver_data.sql
│   ├── insert_officers_data.sql
│   ├── insert_violation_data.sql
│   ├── insert_traffic_signal.sql
│   ├── insert_vehicle_data.sql
│   ├── insert_challan_data.sql
│   ├── insert_payment_data.sql
│   ├── insert_accident_data.sql
│   ├── triggers.sql
│   ├── view.sql
│   ├── procedures.sql
│   ├── queries.sql
│   ├── reset.sql                   Destructive reset only
│   ├── load_all.sql                Ordered loader for an empty database
│   ├── reset_and_run.sql           Re-runnable reset + load
│   └── run.sql                     Re-runnable full ordered run
└── tests/
    ├── verify_sql.py               Static + seeded + optional real-DB checks
    └── mysql_verification.sql      Real-MySQL verification script
```

No original `.docx` files were present. No generated artifacts or secrets are included.

---

## Schema

Database: `TrafficManagementSystem`  
Character set/collation for newly created databases: `utf8mb4` / `utf8mb4_unicode_ci`  
All original tables, columns, enums, defaults, keys, triggers, views, procedures, and inserted values are preserved; corrections are listed in [Corrections](#corrections).

### Base Tables

#### `Driver`
| Column | Type / constraints |
|---|---|
| `DriverID` | `INT AUTO_INCREMENT PRIMARY KEY` |
| `FullName` | `VARCHAR(100) NOT NULL` |
| `Gender` | `ENUM('Male','Female','Other') NOT NULL` |
| `DateOfBirth` | `DATE NOT NULL`; trigger `CheckDOB` rejects future dates on insert |
| `Phone` | `VARCHAR(15) UNIQUE NOT NULL` |
| `Address` | `VARCHAR(255)` nullable |
| `LicenseNumber` | `VARCHAR(20) UNIQUE NOT NULL` |
| `LicenseIssueDate` | `DATE NOT NULL` |
| `LicenseExpiryDate` | `DATE NOT NULL` |

#### `Officer`
| Column | Type / constraints |
|---|---|
| `OfficerID` | `INT AUTO_INCREMENT PRIMARY KEY` |
| `OfficerName` | `VARCHAR(100) NOT NULL` |
| `` `Rank` `` | `VARCHAR(50) NOT NULL`; `Rank` is a MySQL reserved word, so it is backticked. It is not renamed. |
| `Station` | `VARCHAR(100) NOT NULL` |
| `Phone` | `VARCHAR(15) UNIQUE NOT NULL` |
| `Email` | `VARCHAR(100) UNIQUE` nullable |
| `JoiningDate` | `DATE NOT NULL` |

#### `Violation`
| Column | Type / constraints |
|---|---|
| `ViolationID` | `INT AUTO_INCREMENT PRIMARY KEY` |
| `ViolationName` | `VARCHAR(100) NOT NULL` |
| `FineAmount` | `DECIMAL(10,2) NOT NULL`; trigger `CheckFineAmount` rejects negative values on insert |
| `Description` | `VARCHAR(255)` nullable |
| `VehicleType` | `ENUM('Two Wheeler','Three Wheeler','Four Wheeler','Heavy Vehicle','All') DEFAULT 'All'` |

#### `TrafficSignal`
| Column | Type / constraints |
|---|---|
| `SignalID` | `INT AUTO_INCREMENT PRIMARY KEY` |
| `SignalName` | `VARCHAR(100)` nullable |
| `Location` | `VARCHAR(150) NOT NULL` |
| `Status` | `ENUM('Working','Under Maintenance','Not Working') DEFAULT 'Working'` |
| `InstallationDate` | `DATE` nullable |
| `LastMaintenance` | `DATE` nullable |

#### `Vehicle`
| Column | Type / constraints |
|---|---|
| `VehicleID` | `INT AUTO_INCREMENT PRIMARY KEY` |
| `RegistrationNumber` | `VARCHAR(20) UNIQUE NOT NULL` |
| `DriverID` | `INT NOT NULL`; FK → `Driver.DriverID` |
| `VehicleType` | `ENUM('Two Wheeler','Three Wheeler','Four Wheeler','Heavy Vehicle') NOT NULL` |
| `Brand` | `VARCHAR(50) NOT NULL` |
| `Model` | `VARCHAR(50) NOT NULL` |
| `Color` | `VARCHAR(30)` nullable |
| `ManufacturingYear` | `YEAR NOT NULL` |
| `EngineNumber` | `VARCHAR(30) UNIQUE NOT NULL` |
| `ChassisNumber` | `VARCHAR(30) UNIQUE NOT NULL` |

#### `Challan`
| Column | Type / constraints |
|---|---|
| `ChallanID` | `INT AUTO_INCREMENT PRIMARY KEY` |
| `DriverID` | `INT NOT NULL`; FK → `Driver.DriverID` |
| `VehicleID` | `INT NOT NULL`; FK → `Vehicle.VehicleID` |
| `OfficerID` | `INT NOT NULL`; FK → `Officer.OfficerID` |
| `ViolationID` | `INT NOT NULL`; FK → `Violation.ViolationID` |
| `ChallanDate` | `DATE NOT NULL` |
| `ChallanTime` | `TIME NOT NULL` |
| `Location` | `VARCHAR(150) NOT NULL` |
| `Status` | `ENUM('Pending','Paid','Cancelled') DEFAULT 'Pending'`; trigger `DefaultChallanStatus` sets `Pending` when inserted `Status IS NULL` |

Seeded invariant checked by `tests/verify_sql.py` and `tests/mysql_verification.sql`: for each challan, `Vehicle.DriverID = Challan.DriverID`. This is verification of shipped/loaded data, not a newly invented runtime trigger.

#### `Payment`
| Column | Type / constraints |
|---|---|
| `PaymentID` | `INT AUTO_INCREMENT PRIMARY KEY` |
| `ChallanID` | `INT NOT NULL UNIQUE`; FK → `Challan.ChallanID` |
| `Amount` | `DECIMAL(10,2) NOT NULL`; trigger `CheckPaymentAmount` rejects `Amount <= 0` on insert |
| `PaymentMethod` | `ENUM('Cash','UPI','Credit Card','Debit Card','Net Banking') NOT NULL` |
| `PaymentDate` | `DATE NOT NULL` |
| `PaymentStatus` | `ENUM('Paid','Pending','Failed') DEFAULT 'Pending'` |
| `TransactionID` | `VARCHAR(50) UNIQUE` nullable |

Payment checks verified for shipped data + provided DB verification: `Amount > 0`, `Amount = Violation.FineAmount`, `PaymentStatus` validity, `ChallanID` reference, one payment per challan, and **Paid/Payment coverage**. The original trigger checks positivity; it does not enforce equality with `FineAmount`, so no new runtime trigger was added.

#### `Accident`
| Column | Type / constraints |
|---|---|
| `AccidentID` | `INT AUTO_INCREMENT PRIMARY KEY` |
| `VehicleID` | `INT NOT NULL`; FK → `Vehicle.VehicleID` |
| `DriverID` | `INT NOT NULL`; FK → `Driver.DriverID` |
| `OfficerID` | `INT NOT NULL`; FK → `Officer.OfficerID` |
| `AccidentDate` | `DATE NOT NULL`; trigger `CheckAccidentDate` rejects future dates on insert |
| `AccidentTime` | `TIME NOT NULL` |
| `Location` | `VARCHAR(150) NOT NULL` |
| `Severity` | `ENUM('Minor','Major','Fatal') NOT NULL` |
| `Description` | `TEXT` nullable |

Seeded invariant checked: `Vehicle.DriverID = Accident.DriverID`, all references exist, no future accident date, valid severity, required values, and vehicle ownership.

### Relationships

- One `Driver` can own multiple `Vehicle` rows.
- One `Vehicle` can appear in multiple `Challan` and `Accident` rows; each `Vehicle` has one owning `Driver`.
- One `Officer` can issue multiple `Challan` rows and attend multiple `Accident` rows.
- Each `Challan` has one `Driver`, one `Vehicle`, one `Officer`, one `Violation`, and at most one `Payment`; payment, when shipped or checked as Paid, must match challan/payment state.
- Each `Payment` belongs to exactly one `Challan`.
- `TrafficSignal` is independent in the original schema; it has no foreign key to another table.
- Foreign keys use normal MySQL restrictive delete/update behavior; no cascade deletion was added.

### Views

| View | Purpose / columns |
|---|---|
| `DriverVehicleView` | `DriverID`, `FullName`, `Phone`, `RegistrationNumber`, `Brand`, `Model`, `VehicleType`, joined `Driver` + `Vehicle`. |
| `ChallanReport` | `ChallanID`, `FullName`, `RegistrationNumber`, `OfficerName`, `ViolationName`, `FineAmount`, `ChallanDate`, `Location`, `Status`, joined challan/driver/vehicle/officer/violation. |
| `PaymentDetails` | `PaymentID`, `ChallanID`, `FullName`, `Amount`, `PaymentMethod`, `PaymentDate`, `PaymentStatus`, joined payment/challan/driver. |
| `AccidentReport` | `AccidentID`, `FullName`, `RegistrationNumber`, `OfficerName`, `Location`, `AccidentDate`, `Severity`, joined accident/driver/vehicle/officer. |
| `PendingChallans` | `ChallanID`, `FullName`, `RegistrationNumber`, `ViolationName`, `FineAmount` for `Challan.Status='Pending'`. |

### Stored Procedures

| Procedure | Behavior |
|---|---|
| `GetAllDrivers()` | Returns all `Driver` rows. |
| `GetDriverChallans(IN p_DriverID INT)` | Returns challans whose `DriverID` equals `p_DriverID`. |
| `GetDriverVehicles(IN p_DriverID INT)` | Returns vehicles whose `DriverID` equals `p_DriverID`. |
| `GetPaidChallans()` | Returns challans whose `Status='Paid'`. |
| `GetTotalRevenue()` | `SELECT SUM(Amount) AS TotalRevenue FROM Payment WHERE PaymentStatus = 'Paid';` — **only `PaymentStatus='Paid'` contributes.** `Pending`, `Failed`, or other payments are excluded. `SUM` returns `NULL` if no Paid payment exists; no `COALESCE` was added. |

### Triggers

| Trigger | Original check preserved |
|---|---|
| `CheckFineAmount` | `BEFORE INSERT ON Violation`; reject `NEW.FineAmount < 0` with `SQLSTATE '45000'`, message `Fine amount cannot be negative`. |
| `CheckDOB` | `BEFORE INSERT ON Driver`; reject `NEW.DateOfBirth > CURDATE()` with `Invalid Date of Birth`. |
| `DefaultChallanStatus` | `BEFORE INSERT ON Challan`; if `NEW.Status IS NULL`, set `NEW.Status='Pending'`. |
| `CheckPaymentAmount` | `BEFORE INSERT ON Payment`; reject `NEW.Amount <= 0` with `Invalid Payment Amount`. |
| `CheckAccidentDate` | `BEFORE INSERT ON Accident`; reject `NEW.AccidentDate > CURDATE()` with `Future accident date not allowed`. |

Triggers check **inserts**, not updates or deletes; that limitation is preserved from the original scope.

### Original Query Collection

`sql/queries.sql` retains the original queries: base-table selects; Paid/Pending challans; accident/payment/vehicle/driver filters; ordering; counts; revenue; averages; maxima; group-by reports; inner joins; `NOT IN`; correlated scalar subqueries; max-year/max-fine selection. The revenue query is corrected to:

```sql
SELECT SUM(Amount) AS TotalRevenue
FROM Payment
WHERE PaymentStatus='Paid';
```

---

## Sample Data

The shipped inserts preserve all original rows in original order:

| Table | Rows | Original domain |
|---|---:|---|
| `Driver` | 20 | Drivers, contact/license details; seeded `DriverID` 1–20 after reset. |
| `Officer` | 10 | Traffic officers; seeded `OfficerID` 1–10 after reset. |
| `Violation` | 10 | No Helmet, Signal Jump, Over Speed, Seat Belt Not Worn, Drunk Driving, Mobile Phone Usage, Wrong Parking, Triple Riding, No Driving License, Expired Insurance. |
| `TrafficSignal` | 5 | Panjagutta, Ameerpet, Madhapur, Gachibowli, Kukatpally signals. |
| `Vehicle` | 20 | Original vehicles; seeded `VehicleID` 1–20 after reset; drivers/owners preserved. |
| `Challan` | 20 | Original challans; seeded `ChallanID` 1–20 after reset. |
| `Payment` | 12 | Original payments; all original `PaymentStatus='Paid'`; amounts match `Violation.FineAmount`. |
| `Accident` | 10 | Original accidents; references, ownership, dates, severity preserved. |

Seeded `Challan.Status` counts from original data: 12 `Paid`, 8 `Pending`, 0 `Cancelled`. The 12 Paid challans are exactly the challans with a Paid `Payment`. Original payment coverage is internally consistent. Total original paid revenue for these shipped seeds is `17500.00`; no original Paid/Pending/Failed payment would change that filtered result except by changing `PaymentStatus`. Original seeds contain only Paid payment rows, so filtering `PaymentStatus='Paid'` does not reduce revenue for the original shipped data.

---

## Setup

1. Install MySQL 8.0+ and the `mysql` CLI client. No other application is needed.
2. Start your local MySQL server using your normal environment. Do not put passwords in this repository.
3. Change directory to the repository root.
4. Run one of the ordered run scripts. Use `-p` and let `mysql` prompt; do not hard-code a password.

```sh
mysql -u root -p < sql/reset_and_run.sql
```

Windows PowerShell / CMD, run from repository root:

```powershell
mysql -u root -p -e "SOURCE sql/reset_and_run.sql"
```

If shell input redirection is preferred on Windows:

```powershell
mysql -u root -p < sql\reset_and_run.sql
```

Because `sql/reset_and_run.sql` contains `SOURCE sql/...`, **run it from the repository root** so the `sql/` source paths resolve. Source paths inside MySQL use forward slashes on Unix and are also accepted by MySQL's `SOURCE` command on Windows.

---

## Ordered Run

### Re-runnable one-command run

```sh
mysql -u root -p < sql/run.sql        # alias for reset_and_run.sql
mysql -u root -p < sql/reset_and_run.sql
```

Both commands are re-runnable. **They destroy and recreate `TrafficManagementSystem`.**

### Re-runnable `reset_and_run.sql`

```sql
SOURCE sql/reset.sql;
SOURCE sql/load_all.sql;
```

### `reset.sql` + `load_all.sql`

```sh
mysql -u root -p < sql/reset.sql
mysql -u root -p < sql/load_all.sql   # run from repo root; load_all.sql uses USE + SOURCE
```

Note: `mysql < sql/reset.sql` and `mysql < sql/load_all.sql` are separate client sessions; `reset.sql` has already created the database and `load_all.sql` begins with `USE TrafficManagementSystem`. Run `load_all.sql` only on an empty reset database, or use `reset_and_run.sql` for rebuilding.

### `load_all.sql` ordered sources

1. `sql/create_database.sql`
2. `sql/create_tables.sql`
3. `sql/triggers.sql`
4. `sql/insert_driver_data.sql`
5. `sql/insert_officers_data.sql`
6. `sql/insert_violation_data.sql`
7. `sql/insert_traffic_signal.sql`
8. `sql/insert_vehicle_data.sql`
9. `sql/insert_challan_data.sql`
10. `sql/insert_payment_data.sql`
11. `sql/insert_accident_data.sql`
12. `sql/view.sql`
13. `sql/procedures.sql`

### Proper insertion order for `Challan`

`Challan` can only be inserted after `Driver`, `Vehicle`, `Officer`, and `Violation`. Because `Vehicle.DriverID` references `Driver`, `Vehicle` inserts come after `Driver`. `Payment` comes after `Challan`. `Accident` comes after `Driver`, `Vehicle`, and `Officer`. `TrafficSignal` has no foreign keys and can load anywhere, but this repo loads it with the other base data before challans. Views/procedures/triggers: triggers are created before seed inserts; views/procedures are created after seeds (they do not need seeds to be created, but ordered afterward keeps verification simple).

### `create_database.sql` + `create_tables.sql` on an empty existing database

```sh
mysql -u root -p < sql/create_database.sql
mysql -u root -p TrafficManagementSystem < sql/create_tables.sql
```

Then run steps 3–13 above against `TrafficManagementSystem`, or simply use `load_all.sql`.

### Explore

```sh
mysql -u root -p TrafficManagementSystem < sql/queries.sql
mysql -u root -p TrafficManagementSystem -e "CALL GetAllDrivers(); CALL GetTotalRevenue();"
```

---

## Reset

**Destructive reset:** `sql/reset.sql` runs `DROP DATABASE IF EXISTS TrafficManagementSystem;`, recreates an empty `TrafficManagementSystem`, and selects it. It removes all original/user data in that database. Back up first if needed.

```sh
mysql -u root -p < sql/reset.sql          # reset only; empty database
mysql -u root -p < sql/reset_and_run.sql  # reset + reload shipped seeds + views + procedures + triggers
```

Re-running `reset_and_run.sql`, `run.sql`, or `reset.sql` is safe in the sense that it does not fail because objects already exist; `reset_and_run.sql`/`run.sql` intentionally discard prior database contents. Individual `create_database.sql`, `create_tables.sql`, `triggers.sql`, `view.sql`, and `procedures.sql` are also re-runnable, but inserts require an empty/reset database to avoid duplicate keys or rows.

---

## Verification

### Local verification that does not require MySQL

```sh
python tests/verify_sql.py
python tests/verify_sql.py --require-sqlfluff
python tests/verify_sql.py --original /path/to/original/Traffic-management-system
```

`tests/verify_sql.py` checks, without claiming database execution:

- required root files, SQL files, views, procedures, triggers, tables, screenshots, ER diagram, LICENSE, `.gitignore`, tests;
- original schema tables + columns; original inserts + full data when `--original` is supplied; original screenshots + ER + LICENSE byte-for-byte when `--original` is supplied;
- primary keys + all original foreign keys + FK targets;
- backticked MySQL reserved word `` `Rank` ``; no bare `Rank` in shipped SQL;
- `CREATE TABLE IF NOT EXISTS`, reset/runnable scripts, ordered `SOURCE` list;
- seeded references: `Vehicle.DriverID`, all challan FKs + challan ownership, payment FK + amounts + uniqueness + status, Paid challan ↔ Paid payment coverage, accident FKs + ownership + dates + severity, violation/driver/officer/vehicle checks;
- original `CheckFineAmount`, `CheckDOB`, `DefaultChallanStatus`, `CheckPaymentAmount`, `CheckAccidentDate` trigger definitions;
- `GetAllDrivers`, `GetDriverChallans`, `GetDriverVehicles`, `GetPaidChallans`, `GetTotalRevenue` presence + key bodies;
- `GetTotalRevenue` + revenue query `PaymentStatus='Paid'` filter;
- no generated artifacts, `.docx`, secrets, or `.env` files.

### `sqlfluff` MySQL syntax checks

```sh
sqlfluff parse sql --dialect mysql
sqlfluff lint sql --dialect mysql       # style findings are separate from PRS syntax errors
python tests/verify_sql.py --require-sqlfluff
```

If `sqlfluff` is installed, `tests/verify_sql.py` runs `sqlfluff lint ... --dialect mysql --format json` and **fails only on `PRS` parsing errors** in its own verification result. It does not pretend sqlfluff validates server-side semantics. If `sqlfluff` is absent, verification skips it unless `--require-sqlfluff` is used.

### Real MySQL/MariaDB verification (when a server is already running)

```sh
mysql -u root -p < sql/reset_and_run.sql
mysql -u root -p TrafficManagementSystem < tests/mysql_verification.sql
python tests/verify_sql.py --mysql --mysql-user root
```

`tests/mysql_verification.sql` uses `information_schema` to verify required base tables, views, procedures, triggers, trigger timing/table, `GetTotalRevenue` definition hints, all references, challan checks + ownership, payment checks + `Amount = FineAmount`, Paid/Payment coverage, accident checks + ownership, valid enums, seeded `CheckFineAmount`, `CheckDOB`, `CheckAccidentDate`, loaded-data counts, and `verification_failure_count`. It prints failures and `SIGNAL`s `SQLSTATE '45000'` when `failure_count > 0`. It also prints a read-only loaded-data sanity result. No password is stored; use `mysql` configuration or `MYSQL_PWD` only outside this repository if your environment requires it. No secrets are printed by this repo's checks.

---

## Sample Outputs

Short excerpts below come from the original screenshots in `screenshots/`, cross-checked against original inserts. They are not represented as newly captured MySQL output. MySQL `mysql>` prompts and original screenshot spacing/case are normalized only for readability; values shown are verified against shipped data. Original screenshots remain linked unchanged.

### Tables (`screenshots/tables.jpeg`; `SHOW TABLES;`)

```text
+----------------------------+
| Tables_in_TrafficManagementSystem |
+----------------------------+
| accident                   |
| accidentreport             |
| challan                    |
| challanreport              |
| driver                     |
| drivervehicleview          |
| officer                    |
| payment                    |
| paymentdetails             |
| pendingchallans            |
| trafficsignal              |
| vehicle                    |
| violation                  |
+----------------------------+
```

Original screenshot header is `Tables_in_trafficmanagementsystem`; actual casing can differ by server/platform. The eight base tables + five views are present. `Rank`, not `RankName`, is the original officer-rank column; SQL uses `` `Rank` `` when referencing it.

### Driver Data (`screenshots/driver_data.jpeg`; `SELECT * FROM Driver;`)

```text
DriverID FullName      Gender DateOfBirth Phone      Address                  LicenseNumber LicenseIssueDate LicenseExpiryDate
1        Rahul Sharma  Male   1995-04-15  9876543210 Hyderabad, Telangana     TS0120230001  2023-01-10       2043-01-09
2        Priya Reddy   Female 1998-08-22  9876543211 Secunderabad, Telangana  TS0120230002  2023-02-11       2043-02-10
3        Arjun Kumar   Male   1992-05-18  9876543212 Warangal, Telangana      TS0120230003  2022-05-15       2042-05-14
4        Sneha Patel   Female 1997-12-05  9876543213 Karimnagar, Telangana    TS0120230004  2021-07-20       2041-07-19
...      ...           ...    ...         ...        ...                      ...           ...              ...
20 rows in set
```

### Challan Data (`screenshots/challan_data.jpeg`; `SELECT * FROM Challan;`)

```text
ChallanID DriverID VehicleID OfficerID ViolationID ChallanDate ChallanTime Location     Status
1         1        1         1         2           2025-01-10  10:15:00    Panjagutta   Paid
2         2        2         2         1           2025-01-12  09:30:00    Ameerpet     Paid
3         3        3         3         3           2025-01-15  18:45:00    Madhapur     Pending
4         4        4         4         4           2025-01-18  11:20:00    Gachibowli   Paid
5         5        5         5         5           2025-01-20  22:10:00    Kukatpally   Pending
...       ...      ...       ...       ...         ...         ...         ...          ...
20 rows in set
```

### JOIN Query (`screenshots/join_query.jpeg`)

```sql
SELECT
    c.ChallanID,
    d.FullName,
    v.RegistrationNumber,
    o.OfficerName,
    vi.ViolationName,
    vi.FineAmount,
    c.Status
FROM Challan c
JOIN Driver d ON c.DriverID = d.DriverID
JOIN Vehicle v ON c.VehicleID = v.VehicleID
JOIN Officer o ON c.OfficerID = o.OfficerID
JOIN Violation vi ON c.ViolationID = vi.ViolationID
WHERE c.ChallanID = 1;
```

Original screenshot runs the join without the final `WHERE`; `WHERE` above makes this excerpt deterministic. Output for challan 1:

```text
ChallanID FullName     RegistrationNumber OfficerName   ViolationName FineAmount Status
1         Rahul Sharma TS09AB1234         Ramesh Kumar  Signal Jump   1000.00    Paid
```

### View Output (`screenshots/view_output.jpeg`; `SELECT * FROM DriverVehicleView;`)

```text
DriverID FullName     Phone      RegistrationNumber Brand   Model   VehicleType
1        Rahul Sharma 9876543210 TS09AB1234         Hyundai Creta   Four Wheeler
2        Priya Reddy  9876543211 TS08CD2345         Honda   Activa 6G Two Wheeler
3        Arjun Kumar  9876543212 TS10EF3456         Tata    Nexon   Four Wheeler
4        Sneha Patel  9876543213 TS07GH4567         TVS     Jupiter Two Wheeler
...      ...          ...        ...                ...     ...     ...
```

### Stored Procedure Output (`screenshots/procedure_output.jpeg`; `CALL GetAllDrivers();`)

```text
DriverID FullName      Gender DateOfBirth Phone      Address                 LicenseNumber LicenseIssueDate LicenseExpiryDate
1        Rahul Sharma  Male   1995-04-15  9876543210 Hyderabad, Telangana    TS0120230001  2023-01-10       2043-01-09
2        Priya Reddy   Female 1998-08-22  9876543211 Secunderabad, Telangana TS0120230002  2023-02-11       2043-02-10
3        Arjun Kumar   Male   1992-05-18  9876543212 Warangal, Telangana     TS0120230003  2022-05-15       2042-05-14
...
20 rows in set
```

### Trigger Output (`screenshots/trigger_output.jpeg`; `CheckFineAmount`)

Original screenshot shows `CheckFineAmount` rejecting a negative `FineAmount`. Syntactically complete reproduction:

```sql
INSERT INTO Violation (ViolationName, FineAmount)
VALUES ('Test', -500);
```

```text
ERROR 1644 (45000): Fine amount cannot be negative
```

The original console text remains in `screenshots/trigger_output.jpeg`. This output was read from the original screenshot; it was not re-run against MySQL here.

### `GetTotalRevenue` output for shipped original seeds

```sql
CALL GetTotalRevenue();
```

```text
TotalRevenue
17500.00
```

This arithmetic result is checked against original inserts. It is **not** represented as output captured from a real MySQL screenshot. Because all original `Payment` rows have `PaymentStatus='Paid'`, adding `WHERE PaymentStatus='Paid'` does not change this particular original sample total.

---

## Screenshots

Original screenshots, preserved unchanged:

- [Tables](screenshots/tables.jpeg)
- [Driver Data](screenshots/driver_data.jpeg)
- [Challan Data](screenshots/challan_data.jpeg)
- [JOIN Query](screenshots/join_query.jpeg)
- [View Output](screenshots/view_output.jpeg)
- [Stored Procedure Output](screenshots/procedure_output.jpeg)
- [Trigger Output](screenshots/trigger_output.jpeg)

Screenshots document original output; SQL files in `sql/` and this README are the corrected runnable version. Sample outputs above are excerpts, not generated artifacts.

---

## ER Diagram

![Traffic Management System ER Diagram](er_diagram.png)

Original `er_diagram.png` preserved byte-for-byte. It was not regenerated. The detailed column/key listing above reflects `sql/create_tables.sql`; if any original diagram shorthand conflicts, the corrected SQL + schema table above is authoritative. The only confirmed reserved-word fix does **not** rename `Rank`, so no ER relabeling is required for that issue.

---

## Verification Status

### Checked in this reconstruction

- Original repo inspected read-only; original SQL, README, screenshots, ER diagram, LICENSE checked; no original `.docx`.
- Confirmed original failure: `CREATE TABLE Officer (... Rank ...)` fails MySQL parsing because `RANK` is reserved; corrected by backticking `` `Rank` `` in schema + `INSERT` column list. Original seed data unchanged.
- `sqlfluff` 4.6.0 MySQL **parsing checks run** on shipped SQL (when available in current environment); parsing errors fail `tests/verify_sql.py`. Style-only `sqlfluff` findings are not represented as SQL correctness failures.
- Static verifier checks tables, columns, keys, views, procedures, triggers, required ordered run scripts, original query markers, original screenshot/ER/LICENSE preservation, no generated artifacts/secrets.
- Seeded verifier checks **all original inserts preserved** when `--original` is used; row counts; uniqueness; valid enums; FK references; challan ownership; payment amount vs `FineAmount`; positive amounts; Paid/Payment coverage; accident references/ownership/date/severity; driver/vehicle/officer/violation/challan checks.
- Original Payment coverage verified: 12 Paid challans ↔ 12 Paid payments; 12 paid payment rows; amounts match `FineAmount`; total paid `Amount` = `17500.00`.
- Original Accident + Challan checks verified against original inserts; accident ownership + challan vehicle-driver ownership verified; accident/challan references verified; no future accident date in shipped data.
- `GetTotalRevenue` + revenue query corrected to count only `PaymentStatus='Paid'`.
- Original `CheckFineAmount`, `CheckDOB`, `DefaultChallanStatus`, `CheckPaymentAmount`, `CheckAccidentDate`, views, procedures, triggers, queries, inserts, screenshots + ER + LICENSE retained.

### Real runtime verification status

**Not verified against real MySQL/MariaDB.** This environment has no `mysql`, `mariadb`, `mysqld`, `mariadbd`, `mysqld_safe`, or `mariadbd-safe` binaries, no `mysql`/`mariadb` CLI, no running server on port 3306, and runtime execution was intentionally not attempted. `sqlfluff` checks syntax parsing only. `tests/mysql_verification.sql` + `tests/verify_sql.py --mysql` are provided for a real already-running MySQL/MariaDB server but were not run.

---

## Corrections

Confirmed corrections / clarifications relative to original:

1. **Reserved word `Rank`.** Original `CREATE TABLE Officer` used `Rank`, which conflicts with MySQL `RANK`; `INSERT INTO Officer` also named `Rank`. Shipped SQL uses backticked `` `Rank` ``; column name and data are not renamed. No bare `Rank` remains in shipped SQL.
2. **Re-runnable schema.** `CREATE DATABASE IF NOT EXISTS`, `CREATE TABLE IF NOT EXISTS`, `DROP TRIGGER IF EXISTS`, `DROP PROCEDURE IF EXISTS`, `DROP VIEW IF EXISTS`; safe rebuild wrappers. `CREATE DATABASE` + `USE` in `create_database.sql` corrected; original `USE TrafficManagementSystem`.
3. **Re-runnable ordered runs.** Added `sql/reset.sql`, `sql/run.sql`, `sql/reset_and_run.sql`, `sql/load_all.sql`. Original separate `create_database.sql`, `create_tables.sql`, `insert_*.sql`, `triggers.sql`, `view.sql`, `procedures.sql`, `queries.sql` remain. `reset.sql` is explicitly destructive.
4. **Proper insertion order.** Driver → Officer → Violation → TrafficSignal → Vehicle → Challan → Payment → Accident. Triggers created before inserts; views/procedures after inserts. Original relied on undocumented ordering; original shipped inserts do not include explicit IDs, but a reset rebuild starts `AUTO_INCREMENT` at 1 and original implicit IDs/foreign keys line up.
5. **Trigger creation order correction.** Original README said run inserts before triggers; ordered run creates triggers first so checks apply to shipped inserts. Original trigger logic itself is unchanged. Original shipped data passes `CheckFineAmount`, `CheckDOB`, `CheckPaymentAmount`, `CheckAccidentDate`.
6. **`DefaultChallanStatus`.** Preserved. `Challan.Status` has a schema default `Pending`, but trigger still handles inserted `NULL` as original.
7. **`GetTotalRevenue`.** Original `SELECT SUM(Amount) AS TotalRevenue FROM Payment;` replaced with `SELECT SUM(Amount) AS TotalRevenue FROM Payment WHERE PaymentStatus = 'Paid';`. Only Paid payments count. `Pending` / `Failed` are excluded.
8. **Revenue query correction.** Original `queries.sql` `SUM(Amount) AS TotalRevenue FROM Payment` revenue query replaced with `SUM(Amount) AS TotalRevenue FROM Payment WHERE PaymentStatus='Paid'`. Original revenue total for original seeds remains `17500.00` because original payment rows are all Paid.
9. **Verification added.** `tests/verify_sql.py`, `tests/mysql_verification.sql`, checks for references, payment amounts, Paid/Payment coverage, accident/challan invariants, reserved word, trigger/procedure/view presence, sqlfluff MySQL parsing, original preservation.
10. **Documentation rewritten.** Accurate project tree (original README tree was corrupted; listed wrong `insert_traffic_signal_data.sql`; order was incomplete; views/procedures/triggers order was wrong; LICENSE was present but not listed in tree; repository name/casing normalized in docs). Sample outputs are original-screenshot excerpts checked against seeds; no generated outputs added. Original LICENSE retained.
11. **Safe SQL hygiene.** Correct referential keys already in original are preserved; no `INSERT IGNORE`, no disabled foreign key checks, no silent truncation, no external apps. `Rank` is quoted with backticks rather than renamed.
12. **No scope invention.** No new tables/columns/triggers/procedures; no role permissions, user management, backups, web UI, ETL, scheduling, encryption, or feature additions. `CREATE OR REPLACE`/extra checks were not added beyond re-runnable `DROP IF EXISTS` wrappers; payment equality + ownership + paid/payment checks are verification-only for original invariants.

---

## Limitations

- **No real MySQL runtime verification.** No server/client was available; sqlfluff + static + seeded checks are not a full execution. Actual runtime behavior depends on MySQL version/sql mode, `lower_case_table_names`, server `CURDATE()`, `sql_mode`, privileges, existing database contents, and client `DELIMITER` handling.
- `SOURCE` runnable scripts require the `mysql` command-line client (or an equivalent client honoring MySQL `DELIMITER` / `SOURCE`); you cannot paste `DELIMITER` trigger/procedure bodies into an arbitrary SQL GUI if it does not support them. Individual `CREATE` statements can be extracted for GUI use.
- `SOURCE sql/...` paths assume the **repository root** is the current working directory. Adjust paths if invoking `mysql` from elsewhere.
- `reset_and_run.sql` / `run.sql` **drop and recreate `TrafficManagementSystem`**; never run against production or data you need. Running individual insert files twice on a loaded database causes duplicate-key/row conflicts.
- `reset.sql` does not back up data. `.gitignore` only avoids committing local artifacts; it cannot protect database data.
- Original triggers run only `BEFORE INSERT`, not `BEFORE UPDATE` / `BEFORE DELETE`. `CheckFineAmount`, `CheckDOB`, `CheckPaymentAmount`, `CheckAccidentDate` check inserts only; `DefaultChallanStatus` only adjusts inserts. No additional triggers were invented.
- Original `CheckFineAmount` checks negativity only; `CheckPaymentAmount` checks `Amount <= 0`. Payment equality with `FineAmount`, Paid/Payment coverage, challan vehicle ownership, accident vehicle ownership, license-date sanity, accident timestamp consistency, and challan/payment date consistency are verified for shipped data / provided checks, not added as new runtime triggers.
- `GetTotalRevenue` sums `Paid` `Amount`; it does not restrict paid payments to challans whose `Challan.Status='Paid'`, does not apply a date range, and does not `COALESCE(SUM(Amount), 0)`. No paid rows yields `NULL`, not `0.00`. Paid/Payment consistency for shipped data is checked separately.
- `GetPaidChallans` checks `Challan.Status='Paid'`, not `Payment.PaymentStatus`; `PaymentDetails` reports payment status separately. `PendingChallans` checks only `Challan.Status='Pending'`; `Cancelled` challans are not listed there.
- `SUM`, `AVG`, `MAX`, `COUNT`, ordering, enums, `YEAR`, `DATE`, `TIME`, `DECIMAL`, `AUTO_INCREMENT`, `ENUM`, `UNIQUE`, FKs are ordinary MySQL schema features; no DBMS-specific extensions beyond original MySQL + `SIGNAL`.
- Original screenshots + ER diagram are preserved unchanged, not regenerated after corrections. They are evidence of original output; sample excerpts in README are verified transcriptions, not newly rendered images. This model could not visually read images; OCR + original inserts + repository artifacts were used, and any ambiguous pixels in original screenshots remain in original screenshot files. Original `.docx`: none.
- Original `Rank` reserved-word issue is fixed with backticks, not a column rename; if your SQL mode or client transforms quoting, use backticks exactly. `Rank` itself remains a MySQL reserved word.
- Schema + queries use canonical CamelCase identifiers; actual table-name case sensitivity on disk depends on server `lower_case_table_names`.
- No secrets, credentials, environment files, generated logs, package caches, or generated artifacts are included. Users must supply DB privileges/credentials externally.

---

## License

MIT License. See [LICENSE](LICENSE). Original copyright (c) 2026 Mizbanausheen retained. This reconstruction preserves original content + corrections; no new license restriction is added.

Repository: `Mizbanausheen/Traffic-management-system`. No pushing or GitHub changes are performed.
