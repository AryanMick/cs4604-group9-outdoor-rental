# Outdoor Equipment Rental Management System

CS4604 — Introduction to Database Systems  
Group 9  
Aryan Bhowmick, Tanner Fitzgerald, John Hewitt II, Timothy Peace  
Contact: johnh95@vt.edu  
Schema revision: final submission

## Project

The database keeps track of outdoor rental businesses, equipment, customers, reservations, payments, staff, administrators, login accounts, and shopping carts. It uses MySQL 8.4 with InnoDB tables. The local browser interface is written in Python 3 with Flask and connects through PyMySQL. It has four roles: customers, employees, managers, and administrators.

## Changes from the original schema

- Equipment is referenced from RESERVATION, so one item can have many reservations over time. BusinessID was removed from RESERVATION because the equipment already identifies the business.
- PAYMENT no longer points at a reservation. RESERVATION has a nullable payment_id, so one payment can cover several reservations (a multi-item checkout) and a reservation can exist unpaid.
- Equipment now has a description, a rate and rate unit (HOUR or DAY), and an image path.
- Checkout and due times are DATETIME values on a 30-minute grid; payment_date records the actual payment time and has no grid constraint. Payments keep only the last four card digits.
- Reservation status is RESERVED, RETURNED, or CANCELLED.
- Email addresses and passwords moved out of CUSTOMER, MANAGER, and EMPLOYEE into one AUTH_ACCOUNT table that links to exactly one person row according to its role (CUSTOMER, EMPLOYEE, MANAGER, ADMIN).
- CART and CART_ITEM were added for the customer checkout flow. A customer has at most one cart, and an item can appear in a cart once.
- BusinessID was removed from EMPLOYEE (found through the manager) and Man_ID was removed from DEFINES_ACCESS (found through EMPLOYEE).
- ADMIN_PRIVILEGES has a composite key of admin_id and privilege.

Each employee has exactly one manager, and each manager belongs to exactly one business. A business may have multiple managers. A payment's amount is the total charged for its reservations; no per-reservation price is stored. Normal checkout assigns all reservations in a payment to one customer, but the database does not enforce payment ownership (see limitations below).

## Relational schema

PK means primary key, FK means foreign key, and UQ means unique.

```text
BUSINESS(business_id PK, business_name, address)

RENTAL_EQUIPMENT(equipment_id PK, equipment_type, description, rate, rate_unit,
  image_url, status, business_id FK -> BUSINESS)

CUSTOMER(customer_id PK, first_name, last_name)

PAYMENT(payment_id PK, amount, payment_date, card_last4)

RESERVATION(reservation_id PK, equipment_id FK -> RENTAL_EQUIPMENT,
  customer_id FK -> CUSTOMER, payment_id FK -> PAYMENT NULL,
  status, checkout_date, due_date)

MANAGER(manager_id PK, first_name, last_name, business_id FK -> BUSINESS)

EMPLOYEE(employee_id PK, first_name, last_name, manager_id FK -> MANAGER)

ADMIN(admin_id PK, first_name, last_name)

DEFINES_ACCESS(admin_id FK -> ADMIN, employee_id FK -> EMPLOYEE,
  PK(admin_id, employee_id))

ADMIN_PRIVILEGES(admin_id FK -> ADMIN, privilege, PK(admin_id, privilege))

AUTH_ACCOUNT(account_id PK, email UQ, password_hash, role,
  customer_id FK/UQ NULL, employee_id FK/UQ NULL,
  manager_id FK/UQ NULL, admin_id FK/UQ NULL)

CART(cart_id PK, customer_id FK/UQ -> CUSTOMER, created_at)

CART_ITEM(cart_item_id PK, cart_id FK -> CART, equipment_id FK -> RENTAL_EQUIPMENT,
  start_at, end_at, UQ(cart_id, equipment_id))
```

The diagram is in [Corrected_Relational_Schema.svg](Corrected_Relational_Schema.svg); [Corrected_Relational_Schema.mmd](Corrected_Relational_Schema.mmd) is the equivalent Mermaid schema. The SVG uses a Graphviz layout. A reservation may have no payment. Each AUTH_ACCOUNT has exactly one person link matching its role; the other three links are NULL. Each person can have at most one account. Nullable unique person links are conditional identifiers, not four universal candidate keys.

## Constraints and rules

The database has 13 base tables, 13 primary keys, 16 foreign keys, 7 unique constraints, and 26 enforced CHECK constraints. The CHECKs forbid blank text, non-positive rates and payments, invalid statuses, rate units and roles, due times not after checkout times, times off the 30-minute grid, non-numeric card digits, and an AUTH_ACCOUNT row linked to anything other than the one person row its role requires. Foreign keys reject missing parents and deletion of referenced rows.

Two triggers on RESERVATION (`database/03_triggers.sql`) enforce rules CHECK constraints cannot express: a RESERVED row may not overlap another RESERVED row for the same equipment, equipment must be AVAILABLE, and day-rate items must be rented in whole 24-hour days. The interface re-checks these rules before booking so users get readable errors.

## Normalization

**1NF:** Every column holds one atomic value. Privileges are one row each, and cart contents are rows in CART_ITEM rather than lists. The address is a single display value because it is never searched by part.

**2NF:** Entity tables have single-column keys. DEFINES_ACCESS and ADMIN_PRIVILEGES have composite keys with no non-key attributes (privilege is part of the key), so no partial dependencies exist. CART_ITEM uses a surrogate key with a unique (cart_id, equipment_id) candidate key; its dates depend on the whole item.

**3NF:** For the listed functional dependencies, each determinant is a candidate key. Under these model assumptions, no non-key attribute depends on part of a candidate key or transitively through another non-key attribute. Business is derived from equipment (RESERVATION) or manager (EMPLOYEE), and the manager of an access grant is derived from EMPLOYEE, so none of them are duplicated. Credentials live in AUTH_ACCOUNT rather than being repeated across person tables. Report aggregates are computed by queries (`reports.py`); PAYMENT.amount is the stored amount of an individual payment.

Functional dependencies (the arrow means “determines”; each entity ID determines all other attributes of its table):

| Relation | Key functional dependencies |
|---|---|
| BUSINESS | business_id → business_name, address |
| RENTAL_EQUIPMENT | equipment_id → equipment_type, description, rate, rate_unit, image_url, status, business_id |
| CUSTOMER / ADMIN | respective person ID → first_name, last_name |
| MANAGER | manager_id → first_name, last_name, business_id |
| EMPLOYEE | employee_id → first_name, last_name, manager_id |
| PAYMENT | payment_id → amount, payment_date, card_last4 |
| RESERVATION | reservation_id → equipment_id, customer_id, payment_id, status, checkout_date, due_date |
| AUTH_ACCOUNT | account_id → email, password_hash, role, customer_id, employee_id, manager_id, admin_id; email → account_id and all remaining account attributes |
| CART | cart_id → customer_id, created_at; customer_id → cart_id, created_at |
| CART_ITEM | cart_item_id → cart_id, equipment_id, start_at, end_at; (cart_id, equipment_id) → cart_item_id, start_at, end_at |
| DEFINES_ACCESS | Key (admin_id, employee_id); no non-key attributes |
| ADMIN_PRIVILEGES | Key (admin_id, privilege); no non-key attributes |

The decomposition removes the transitive paths reservation_id → equipment_id → business_id and employee_id → manager_id → business_id from their respective base tables. Removing manager_id from DEFINES_ACCESS also removes its dependency on employee_id alone, a proper subset of that table's composite key. The nullable AUTH_ACCOUNT links are governed by the role/XOR CHECK, rather than treated as ordinary non-null candidate keys.

**Trade-off:** Because no price is stored per reservation, revenue in the aggregate reports is estimated from the equipment's current rate and the reserved duration; the exact amount charged is available per payment. Storing a price per reservation would be the extension if historical accuracy under rate changes mattered.

Views `reservation_details` and `employee_details` expose the joined data without duplicating it.

## Integrity and application limits

- Payment ownership is not enforced by a database constraint: direct SQL or admin edits can attach one payment to reservations of different customers. Normal customer and staff checkout assigns one customer per payment. Customer spending reports assume this normal flow and count the full payment amount; inconsistent manual assignments can therefore attribute the same full payment to multiple customers. PAYMENT has no customer_id, and payment_id does not determine customer_id across RESERVATION under the current constraints.
- DEFINES_ACCESS and ADMIN_PRIVILEGES store access/privilege assignments. The Flask interface authorizes actions by the account's role and business scope; it does not evaluate these assignment rows as permission rules.
- A customer's cart is reset at login and deleted on explicit logout. Closing a browser or stopping the server does not itself delete database cart rows; the next login resets them.
- Exact historical revenue by equipment or business is unavailable after rate changes because per-reservation charged prices are not stored. This reporting limitation does not violate 3NF.
- Named administrator forms preserve the customer on a paid reservation and prevent reassignment of staff whose login scope would become stale (including a manager with login-linked employees). These are application safeguards, not new database functional dependencies. Reservations retain payment assignments and are changed by status rather than deleted through the normal management form.

## Interface and aggregates

- **Customers:** self-register, sign in, browse equipment, build a cart, check out with a card (last four digits stored), and view their rentals with a personal summary (rental count, estimated spend, status counts).
- **Employees and managers:** see rentals for their own business, business-wide aggregates (rentals by status, estimated revenue, top equipment), and check out a customer for in-store rentals. Managers also manage their equipment and create staff accounts within their business.
- **Administrators:** use named business/account creation tasks, record-management forms, and system-wide reports. Management supports businesses, customers, staff, equipment, and reservations; related records are selected by name rather than typed IDs. Administrators create subsequent administrator accounts through the application. The normal home has no raw-table picker or Edit data menu; administrator-only diagnostic routes remain for developer compatibility.

The report catalog contains five customer reports, five employee reports, seven manager reports, and eight administrator reports, collectively using COUNT, SUM, AVG, MIN, and MAX.

All write actions are role-checked and protected by a CSRF token. Every signed-in role can view its profile, change its own password, and log out. Routine user database access occurs through the application; direct SQL is reserved for developer setup, migration, export, and verification maintenance.

Fresh setup generates a unique random initial password for every seeded login, stores its salted password hash in AUTH_ACCOUNT, and writes initial sign-in details to `demo_credentials_<database>.json` beside the private database configuration. This file has mode `0600`, is ignored by Git, and is neither overwritten nor refreshed after in-app password changes. The database has no hardcoded shared login password. Only the first administrator receives a bootstrap login; later administrators must be created through the protected application form. Existing databases and accounts are not reseeded or reset.

## Fresh sample data

| Table | Records |
|---|---:|
| business | 21 |
| rental_equipment | 50 |
| customer | 31 |
| reservation | 40 |
| payment | 30 |
| manager | 20 |
| employee | 20 |
| admin | 20 |
| defines_access | 40 |
| admin_privileges | 40 |
| cart | 0 |
| cart_item | 0 |
| auth_account | 72 |
| Total | 384 |

The 72 fresh login accounts comprise 31 customers, 20 employees, 20 managers, and one initial administrator. The other 19 ADMIN person rows support historical access/privilege examples and have no login accounts; they are not administrator users. The separately preserved legacy database retains its 91 accounts after its role migration, so its earlier 403-row baseline must not be confused with this fresh-install baseline.

Names, addresses, and gmail.com addresses are synthetic. `verify_database.py` checks exact fresh row counts, authentication role counts, keys and constraints, all 16 foreign-key relationships for orphan rows, triggers, and accepted/rejected data trials. Every trial row change is rolled back, and results are written to `submission/verification_results.json`.

## Screenshots

The [submission screenshots](../submission/screenshots/) document browser features. Earlier raw-table screenshots are historical pre-final GUI diagnostic captures from the earlier fixture; they are not the final normal administrator workflow. Updated named management and account-flow captures document the final operation-oriented interface.
