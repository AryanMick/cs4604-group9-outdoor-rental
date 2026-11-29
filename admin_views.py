"""Name-based, operation-oriented admin screens (no raw IDs shown)."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation

import reports

SCREENS = {
    "businesses": (
        "Rental businesses",
        "Every business with its manager, staff and equipment totals.",
        "SELECT b.business_id AS _record_id, 'business' AS _entity, b.business_name AS business, b.address, "
        "(SELECT GROUP_CONCAT(CONCAT(m.first_name, ' ', m.last_name) SEPARATOR ', ') "
        " FROM manager m WHERE m.business_id = b.business_id) AS managers, "
        "(SELECT COUNT(*) FROM employee em JOIN manager m ON m.manager_id = em.manager_id "
        " WHERE m.business_id = b.business_id) AS employees, "
        "(SELECT COUNT(*) FROM rental_equipment e WHERE e.business_id = b.business_id) AS equipment "
        "FROM business b ORDER BY b.business_name",
    ),
    "customers": (
        "Customers",
        "Customer accounts with their rental counts.",
        "SELECT c.customer_id AS _record_id, 'customer' AS _entity, CONCAT(c.first_name, ' ', c.last_name) AS customer, a.email, "
        "COUNT(r.reservation_id) AS reservations "
        "FROM customer c LEFT JOIN auth_account a ON a.customer_id = c.customer_id "
        "LEFT JOIN reservation r ON r.customer_id = c.customer_id "
        "GROUP BY c.customer_id, c.first_name, c.last_name, a.email ORDER BY c.last_name, c.first_name",
    ),
    "staff": (
        "Managers and employees",
        "Who works where.",
        "SELECT m.manager_id AS _record_id, 'manager' AS _entity, CONCAT(m.first_name, ' ', m.last_name) AS person, 'Manager' AS role, "
        "b.business_name AS business FROM manager m JOIN business b ON b.business_id = m.business_id "
        "UNION ALL SELECT em.employee_id, 'employee', CONCAT(em.first_name, ' ', em.last_name), 'Employee', b.business_name "
        "FROM employee em JOIN manager m ON m.manager_id = em.manager_id "
        "JOIN business b ON b.business_id = m.business_id ORDER BY business, role, person",
    ),
    "admins": (
        "Administrators",
        "Admin users and their email addresses.",
        "SELECT CONCAT(ad.first_name, ' ', ad.last_name) AS administrator, a.email "
        "FROM admin ad JOIN auth_account a ON a.admin_id = ad.admin_id AND a.role = 'ADMIN' "
        "ORDER BY ad.last_name, ad.first_name",
    ),
    "equipment": (
        "Equipment",
        "All equipment with its business and current rate.",
        "SELECT e.equipment_id AS _record_id, 'equipment' AS _entity, e.equipment_type AS equipment, b.business_name AS business, e.rate, "
        "e.rate_unit AS per, e.status FROM rental_equipment e "
        "JOIN business b ON b.business_id = e.business_id ORDER BY b.business_name, e.equipment_type",
    ),
    "reservations": (
        "Reservations",
        "All reservations by customer, business and equipment (latest first).",
        "SELECT r.reservation_id AS _record_id, 'reservation' AS _entity, CONCAT(c.first_name, ' ', c.last_name) AS customer, b.business_name AS business, "
        "e.equipment_type AS equipment, r.checkout_date AS start, r.due_date AS end, r.status "
        "FROM reservation r JOIN customer c ON c.customer_id = r.customer_id "
        "JOIN rental_equipment e ON e.equipment_id = r.equipment_id "
        "JOIN business b ON b.business_id = e.business_id ORDER BY r.checkout_date DESC LIMIT 300",
    ),
    "payments": (
        "Payments",
        "Payments with the customer who paid (latest first).",
        "SELECT CONCAT(c.first_name, ' ', c.last_name) AS customer, p.amount, "
        "p.payment_date AS paid_on, CONCAT('**** ', p.card_last4) AS card "
        "FROM payment p JOIN reservation r ON r.payment_id = p.payment_id "
        "JOIN customer c ON c.customer_id = r.customer_id "
        "GROUP BY p.payment_id, c.customer_id, c.first_name, c.last_name, p.amount, p.payment_date, p.card_last4 "
        "ORDER BY p.payment_date DESC LIMIT 300",
    ),
}


def run_screen(key: str) -> dict:
    title, description, sql = SCREENS[key]
    rows = reports._query(sql)
    columns = [name for name in rows[0] if not name.startswith("_")] if rows else []
    return {
        "key": key,
        "records": [{"entity": row.get("_entity"), "record_id": row.get("_record_id")} for row in rows],
        "manageable": key in {"businesses", "customers", "staff", "equipment", "reservations"},
        "title": title,
        "description": description,
        "headers": [name.replace("_", " ").capitalize() for name in columns],
        "rows": [[reports._cell(name, row[name]) if name in reports.MONEY_COLUMNS or name == "amount"
                  or name == "rate" else ("—" if row[name] is None else str(row[name]))
                  for name in columns] for row in rows],
    }


# These forms expose only business operations, never arbitrary table/column names.
PERSON_FIELDS = (("first_name", "First name", "text", 80), ("last_name", "Last name", "text", 80))
OPERATIONS = {
    "business": {"table": "business", "pk": "business_id", "screen": "businesses", "title": "business",
                 "fields": (("business_name", "Business name", "text", 120), ("address", "Address", "text", 255))},
    "customer": {"table": "customer", "pk": "customer_id", "screen": "customers", "title": "customer",
                 "fields": PERSON_FIELDS},
    "manager": {"table": "manager", "pk": "manager_id", "screen": "staff", "title": "manager",
                "fields": (*PERSON_FIELDS, ("business_id", "Business", "select", None))},
    "employee": {"table": "employee", "pk": "employee_id", "screen": "staff", "title": "employee",
                 "fields": (*PERSON_FIELDS, ("manager_id", "Manager and business", "select", None))},
    "equipment": {"table": "rental_equipment", "pk": "equipment_id", "screen": "equipment", "title": "equipment",
                  "fields": (("equipment_type", "Equipment name", "text", 60), ("description", "Description", "text", 255),
                             ("rate", "Rental rate", "number", None), ("rate_unit", "Rate per", "select", None),
                             ("status", "Status", "select", None), ("business_id", "Business", "select", None))},
    "reservation": {"table": "reservation", "pk": "reservation_id", "screen": "reservations", "title": "reservation",
                    "fields": (("customer_id", "Customer", "select", None), ("equipment_id", "Equipment and business", "select", None),
                               ("checkout_date", "Start", "datetime-local", None), ("due_date", "End", "datetime-local", None),
                               ("status", "Status", "select", None))},
}

OPTION_QUERIES = {
    "business_id": "SELECT business_id AS value, business_name AS label FROM business ORDER BY business_name, business_id",
    "manager_id": "SELECT m.manager_id AS value, CONCAT(m.first_name, ' ', m.last_name, ' — ', b.business_name) AS label "
                  "FROM manager m JOIN business b ON b.business_id = m.business_id ORDER BY b.business_name, m.last_name, m.first_name, m.manager_id",
    "customer_id": "SELECT c.customer_id AS value, CONCAT(c.first_name, ' ', c.last_name, "
                   "CASE WHEN a.email IS NULL THEN '' ELSE CONCAT(' — ', a.email) END) AS label "
                   "FROM customer c LEFT JOIN auth_account a ON a.customer_id = c.customer_id ORDER BY c.last_name, c.first_name, c.customer_id",
    "equipment_id": "SELECT e.equipment_id AS value, CONCAT(e.equipment_type, ' — ', b.business_name, ' (', e.status, ')') AS label "
                    "FROM rental_equipment e JOIN business b ON b.business_id = e.business_id ORDER BY b.business_name, e.equipment_type, e.equipment_id",
}


def load_operation(entity: str, record_id: int) -> dict | None:
    """Load one allowlisted record and the named choices relevant to its form."""
    spec = OPERATIONS[entity]
    records = reports._query(f"SELECT * FROM `{spec['table']}` WHERE `{spec['pk']}` = %s", (record_id,))
    if not records:
        return None
    record = records[0]
    options = {}
    for name, _label, kind, _limit in spec["fields"]:
        if name in OPTION_QUERIES:
            options[name] = reports._query(OPTION_QUERIES[name])
        elif kind == "select":
            choices = (("HOUR", "Hour"), ("DAY", "Day")) if name == "rate_unit" else (
                (("AVAILABLE", "Available"), ("MAINTENANCE", "Maintenance"), ("RETIRED", "Retired"))
                if entity == "equipment" else (("RESERVED", "Reserved"), ("RETURNED", "Returned"), ("CANCELLED", "Cancelled")))
            options[name] = [{"value": value, "label": label} for value, label in choices]
    label = record.get("business_name") or record.get("equipment_type") or " ".join(
        str(record.get(name, "")) for name in ("first_name", "last_name")).strip()
    if entity == "reservation":
        customer = next((str(o["label"]) for o in options["customer_id"] if o["value"] == record["customer_id"]), "Customer")
        equipment = next((str(o["label"]) for o in options["equipment_id"] if o["value"] == record["equipment_id"]), "Equipment")
        label = f"{customer} · {equipment} · {record['checkout_date']}"
    locked_fields = {}
    if entity in {"manager", "employee"}:
        # Sessions cache staff business scope, so keep login-linked staff assignments stable.
        if entity == "manager":
            accounts = reports._query(
                "SELECT account_id FROM auth_account WHERE manager_id = %s OR employee_id IN "
                "(SELECT employee_id FROM employee WHERE manager_id = %s) LIMIT 1", (record_id, record_id))
        else:
            accounts = reports._query("SELECT account_id FROM auth_account WHERE employee_id = %s LIMIT 1", (record_id,))
        if accounts:
            field = "business_id" if entity == "manager" else "manager_id"
            locked_fields[field] = "This staff member or their employees have login accounts. Keep the current assignment; create an appropriate staff account instead."
    if entity == "reservation" and record.get("payment_id") is not None:
        locked_fields["customer_id"] = "Paid reservations keep the original customer; cancel and create a new checkout."
    payment = None
    if entity == "reservation" and record.get("payment_id") is not None:
        payments = reports._query("SELECT amount, payment_date, card_last4 FROM payment WHERE payment_id = %s", (record["payment_id"],))
        payment = payments[0] if payments else None
    values = {name: (record[name].strftime("%Y-%m-%dT%H:%M") if isinstance(record[name], datetime) else str(record[name]))
              for name, *_rest in spec["fields"]}
    return {"spec": spec, "record": record, "values": values, "options": options, "record_label": label, "payment": payment,
            "assignment_locked": bool(locked_fields), "locked_fields": locked_fields}


def validate_operation(entity: str, submitted, options: dict, record: dict, locked_fields: dict) -> dict:
    """Validate a complete bounded update, including choices loaded from the database."""
    spec = OPERATIONS[entity]
    allowed = {name for name, *_ in spec["fields"]} | {"action", "csrf_token"}
    if set(submitted) - allowed:
        raise ValueError("Unexpected form fields. Reload the page and try again.")
    if hasattr(submitted, "getlist") and any(len(submitted.getlist(name)) != 1 for name in submitted):
        raise ValueError("Each field must have exactly one value.")
    values = {}
    for name, label, kind, limit in spec["fields"]:
        value = submitted.get(name, "").strip()
        if not value:
            raise ValueError(f"{label} is required.")
        if limit and len(value) > limit:
            raise ValueError(f"{label} must be at most {limit} characters.")
        if kind == "select":
            if value not in {str(option["value"]) for option in options[name]}:
                raise ValueError(f"Choose a valid {label.lower()} from the list.")
            if name.endswith("_id"):
                value = int(value)
        elif kind == "number":
            try:
                value = Decimal(value)
            except InvalidOperation:
                raise ValueError("Rental rate must be a positive amount with at most two decimal places.") from None
            if not value.is_finite() or value <= 0 or value > Decimal("99999999.99") or value.as_tuple().exponent < -2:
                raise ValueError("Rental rate must be a positive amount with at most two decimal places.")
        elif kind == "datetime-local":
            try:
                value = datetime.fromisoformat(value)
            except ValueError:
                raise ValueError(f"{label} must be a valid date and time.") from None
            if value.tzinfo is not None or value.minute not in (0, 30) or value.second or value.microsecond:
                raise ValueError(f"{label} must be on a half-hour boundary.")
        values[name] = value
    for name, message in locked_fields.items():
        if values[name] != record[name]:
            raise ValueError(message)
    if entity == "reservation" and values["due_date"] <= values["checkout_date"]:
        raise ValueError("End must be later than start.")
    return values
