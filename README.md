# Outdoor Equipment Rental Management System

CS4604 Group 9 — MySQL and Python with Flask

This local web application manages outdoor equipment rentals across multiple businesses. Customers can browse and reserve equipment, while staff and administrators manage business operations and view reports.

## Features

- Customer registration, equipment search and rate sorting, cart checkout, and rental history
- Role-based dashboards for customers, employees, managers, and administrators
- Business-scoped staff rental summaries and walk-in customer checkout
- Named administration forms and statistical reports using SQL joins and aggregates
- MySQL schema constraints and triggers that help prevent invalid or overlapping reservations

## Run it

1. Install [Python 3.10 or newer](https://www.python.org/downloads/) and [MySQL 8.4](https://dev.mysql.com/downloads/mysql/8.4.html), then start MySQL
2. Download and extract the [latest project](https://github.com/AryanMick/cs4604-group9-outdoor-rental/archive/refs/heads/main.zip), or run `git pull` in your existing clone
3. Open a terminal in the folder containing `start.py` and run:

```sh
python start.py
```

On Windows, try `py start.py` if Python is not found
On macOS or Linux, try `python3 start.py`

The first run installs the packages and asks for your MySQL login
Use the username and password from your own MySQL installation
It saves the MySQL connection settings privately in `db_config.json` and loads sample data into a new or empty database
Existing data stays saved; setup does not reset existing login accounts or passwords

The browser opens automatically at [http://127.0.0.1:5001](http://127.0.0.1:5001)
Stop with **Ctrl+C** and run the same command next time

## Use it

- **Login** uses the email and password in `auth_account`; customers can create an account with **Register**. Roles are customer, employee, manager, and admin
- Fresh setup generates unique random initial passwords and saves the sign-in details in `demo_credentials_<database>.json` beside `db_config.json`. Open this private local file to find the account email and initial password for the role you want to demonstrate; there is no shared default password. The file is created with mode `0600` on systems that support POSIX permissions, is ignored by Git, and is never overwritten. On Windows, check the file's access permissions separately. Password changes in the application do not update this initial-credentials file.
- Fresh sample databases have 72 login accounts: 31 customers, 20 employees, 20 managers, and one initial administrator. The other 19 `admin` person rows are historical sample records without login accounts. Only the first administrator is bootstrapped during setup; sign in as that administrator to create later administrator accounts with **Add an administrator**.
- Each user signs in with a unique email and a password. The database stores salted password hashes. Customers can self-register; every signed-in role can use **My account / Profile** to change their own password and **Log out** to end the session.
- Customers choose a business, add equipment to their own cart, and complete the practice checkout
- On a business page, choose **Sort by** and click **Apply** to order equipment by name or listed rate
- On the business selection page, search by equipment type, description, or business name. Equipment matches link to the matching items at that business; availability is checked when choosing rental dates.
- **Employees and managers** get a dashboard with tabs: **Rentals** (reservations for their own business), **Business data** (aggregates: rentals by status, estimated revenue, top equipment) and **Customer checkout** (book a rental for a walk-in customer; a demonstration card payment, last 4 digits saved). Managers also manage equipment and staff.
- **Admins** use **Add a business**, **Add a manager**, **Add an employee**, **Add an administrator**, **Find and manage records**, and **Reports & statistics**. Management screens show names and named selection lists for related businesses, people, and equipment. Credential accounts use the dedicated registration and account-creation forms
- **Customers** see a personal rental summary at the top of **My Rentals**
- To create a business or account, use the matching **Add** task and select the named business or manager where required
- To change a business, customer, staff member, equipment item, or reservation, open its named list under **Find and manage records**, choose **Manage**, and save the operation form. Select related records by name; memorizing database IDs is unnecessary. Paid reservations retain their original customer, and staff assignments linked to login accounts stay fixed in these forms to preserve account scope.
- For a permitted deletion, choose the named record, open **Delete this ...**, and confirm the named item. Linked rental history or other dependent records prevent deletion; use equipment retirement and reservation status changes to preserve history.
- Checkout is a demonstration payment; only the last 4 card digits are saved
- **My Rentals** shows only the session customer's saved reservations, grouped by payment/order. Future `RESERVED` items appear in **Pending Pickup**; started `RESERVED` items, including overdue ones, appear in **Active Rentals**. **Rental History** contains `RETURNED` and `CANCELLED` items. Pickup is not tracked separately.
- The saved payment total is for the whole order. Per-item costs are estimates calculated using current rates because the schema does not store the original item price.
- The customer's cart is deleted when they log out
- Routine user tasks are completed through the application. Direct database tools are reserved for developer setup, migration, export, and verification maintenance.

## Developer setup and older database copies

The new login needs the `auth_account` table
If your database was created before that change, set a new database name in `db_config.json` and run `python start.py`
Setup fills the new database and keeps the old one

If your existing `auth_account` table uses the legacy `STAFF` role for employees and managers, **back up the database first**. Inspect its checks with `SHOW CREATE TABLE auth_account;`. Run `database/06_migrate_legacy_staff_auth_roles.sql` in MySQL Workbench only when the legacy `auth_role_valid` and `auth_role_link_valid` checks are present and permit `STAFF`. The script drops those checks, converts STAFF accounts using their employee/manager link, and restores the four-role checks. It preserves account rows and IDs. Do not run it on a fresh or already migrated schema; it is a one-time legacy migration, not a reset or general repair script. Confirm the account count and test employee and manager logins after migrating.

The MySQL account needs permission to create the database, triggers, and routines. These SQL setup/migration steps are developer maintenance, not instructions for routine end users. Existing databases and their accounts are not reseeded or reset; the preserved 91-account legacy fixture is separate from the new 72-account sample baseline.

Equipment images for customer browsing and cart review live in `static/img/`; `image_url` stores a path relative to `static/` (for example, `img/mountainBike.jpg`). If an image file is missing, those pages use the bundled `img/placeholder.svg` fallback. My Rentals keeps its existing local-image check and placeholder fallback.

For an existing database, run `python update_equipment_images.py` from the project folder after pulling the image update. The script uses the connection settings in `db_config.json`, changes only equipment still using the default `img/placeholder.jpg` path, and preserves all other data and custom image paths. It is safe to run more than once; database reinitialization is not needed.

John's Boardshop is included in new sample databases. For an existing database, run `python add_boardshop.py` once to add it and its mountain bike, rental and demo skis and snowboards, and snow helmet. The script uses `db_config.json`, adds only missing equipment types, and does not replace existing rows; it can be run again safely. Rates and the address are illustrative.

New sample databases also have mountain bikes at Blue Ridge Outfitters, Trailhead Equipment, Summit Outdoor Gear, and Roanoke Trail Supply. For an existing sample database, run `python add_mountain_bikes.py` to add missing bikes at those four shops. It verifies the sample businesses before making changes and can be run again safely without replacing existing inventory.

The boardshop equipment photos are from Pexels: [mountain bike](https://www.pexels.com/photo/blue-mountain-bike-with-dual-suspension-outdoors-36450314/), [skis](https://www.pexels.com/photo/pair-of-skis-on-snowy-surface-in-winter-setting-30417375/), [snowboard](https://www.pexels.com/photo/a-snowboard-on-a-snow-10933679/), and [snow helmet](https://www.pexels.com/photo/profile-of-a-ski-enthusiast-in-winter-gear-29767332/), used under the [Pexels license](https://www.pexels.com/license/). Images are illustrative and do not identify the actual rental equipment.

### Test customer rentals

1. Run `python start.py`, click **Login**, and use a customer email and its generated initial password from your private `demo_credentials_<database>.json` file (or register a new customer).
2. Open **My Rentals** to see that customer's reservations.
3. Add two available items with future, non-overlapping booking times (day-rate items need whole 24-hour days) and complete the simulated checkout.
4. Click **My Rentals** on the confirmation screen. Both items should appear under one payment in **Pending Pickup**, with business, dates, status, cost, and image fallback.
5. Log out and back in: reservations persist although the cart is reset.
6. To exercise Active Rentals and History, an administrator can open **Find and manage records → Reservations**, select the named customer/equipment booking, and change its status in the management form. A `RESERVED` booking whose start has passed is active; a passed due date shows an overdue warning. Set a demo booking to `RETURNED` or `CANCELLED` to move it to history.
7. Other customers' reservations must not appear. Automated tests also cover session scoping, mixed-status multi-item orders, missing data, image fallback, and database errors.

Run the automated tests with the project's virtual-environment Python interpreter:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

On macOS or Linux, use `.venv/bin/python -m unittest discover -s tests`.
On Windows, the credential-file test that checks POSIX mode `0600` can fail because Windows reports file permissions differently.

## If it fails

- **Access denied:** check the username and password in `db_config.json` — the account needs permission to create and use the project database
- **Connection refused:** start your MySQL server
- **Port 5001 in use:** stop the other running copy with Ctrl+C

Each teammate uses their own MySQL server and login
Keep `db_config.json`, `demo_credentials_<database>.json`, and `.venv` on your computer only. Never commit or distribute the private initial-credentials file

## Files

- `start.py` — starts the project
- `db_tools.py` — connects to MySQL and loads the SQL files
- `auth_seed.py` — generates fresh-only individual demo credentials and password hashes
- `add_boardshop.py` — adds the demo boardshop to an existing database
- `add_mountain_bikes.py` — adds demo mountain bikes to selected existing sample shops
- `database/` — table definitions, sample data, and reservation triggers
- `rental_interface.py` and `table_actions.py` — admin pages and database actions
- `customer_routes.py` and `customer_service.py` — customer pages and their database logic
- `templates/` and `static/` — HTML, CSS, and JavaScript (`static/vendor/flatpickr` is the calendar library)
- `tests/` — automated tests
- `requirements.txt` — Python packages

## Reports and admin screens

The application provides five customer reports (My statistics on My Rentals), five employee reports and seven manager reports (Business data tab), and eight administrator reports (Reports & statistics). Together they use COUNT, SUM, AVG, MIN and MAX. The admin home groups account/business creation, named record management, and reports by task. It does not expose a raw-table picker or an Edit data menu. Administrator-only diagnostic routes remain for developer compatibility; they are not required for ordinary user workflows.

## Schema and reporting limits

The [normalized schema report](docs/Normalized_Schema_Report.md) explains the 13 base tables, keys, functional dependencies, and constraints; the [schema diagram](docs/Corrected_Relational_Schema.svg) shows the relationships. Each login account references exactly one customer, employee, manager, or administrator according to its role. A business can have several managers.

Customer and staff checkout create one payment for one customer's reservations. The database does not prevent manual assignments of one payment to several customers; spending reports assume the normal checkout flow and count the full payment for each associated customer. Per-item historical prices are not stored, so item/business revenue uses current-rate estimates. DEFINES_ACCESS and ADMIN_PRIVILEGES store assignments; application permissions are enforced through login roles and business scope, not these rows.
