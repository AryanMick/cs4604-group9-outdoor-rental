"""Named admin operations: route authorization, bounded edits and confirmed deletes."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
import unittest
from unittest.mock import MagicMock, patch

import admin_views
import rental_interface
from rental_interface import app


class AdminOperationTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.sign_in("admin")
        self.records = {
            "business": {"business_id": 11, "business_name": "Summit Rentals", "address": "1 Main St"},
            "customer": {"customer_id": 11, "first_name": "Ada", "last_name": "Lovelace"},
            "manager": {"manager_id": 11, "first_name": "Grace", "last_name": "Hopper", "business_id": 23},
            "employee": {"employee_id": 11, "first_name": "Alan", "last_name": "Turing", "manager_id": 29},
            "equipment": {"equipment_id": 11, "equipment_type": "Kayak", "description": "A stable kayak", "rate": Decimal("12.50"),
                          "rate_unit": "HOUR", "status": "AVAILABLE", "business_id": 23, "image_url": "img/existing.jpg"},
            "reservation": {"reservation_id": 11, "equipment_id": 31, "customer_id": 37, "payment_id": 41,
                            "status": "RESERVED", "checkout_date": datetime(2030, 1, 1, 10), "due_date": datetime(2030, 1, 1, 12)},
        }
        self.staff_has_login = False
        self.manager_employee_has_login = False
        self.choices = {
            "business_id": [{"value": 23, "label": "Summit Rentals"}],
            "manager_id": [{"value": 29, "label": "Grace Hopper — Summit Rentals"}],
            "customer_id": [{"value": 37, "label": "Ada Lovelace — ada@example.com"}],
            "equipment_id": [{"value": 31, "label": "Kayak — Summit Rentals (AVAILABLE)"}],
        }
        query = patch.object(admin_views.reports, "_query", side_effect=self.query)
        self.query_mock = query.start()
        self.addCleanup(query.stop)
        update = patch.object(rental_interface.table_actions, "update_record")
        self.update = update.start()
        self.addCleanup(update.stop)
        delete = patch.object(rental_interface.table_actions, "delete_record")
        self.delete = delete.start()
        self.addCleanup(delete.stop)

    def sign_in(self, role):
        with self.client.session_transaction() as session:
            session.clear()
            session.update(role=role, account_id=7, csrf_token="admin-token")

    def query(self, sql, params=()):
        for entity, spec in admin_views.OPERATIONS.items():
            if sql.startswith(f"SELECT * FROM `{spec['table']}`"):
                self.assertEqual(params, (11,))
                return [self.records[entity]]
        for name, query in admin_views.OPTION_QUERIES.items():
            if sql == query:
                return self.choices[name]
        if sql.startswith("SELECT account_id FROM auth_account"):
            self.assertEqual(params, (11, 11) if "OR employee_id IN" in sql else (11,))
            has_login = self.staff_has_login or ("OR employee_id IN" in sql and self.manager_employee_has_login)
            return [{"account_id": 57}] if has_login else []
        if sql.startswith("SELECT amount, payment_date"):
            self.assertEqual(params, (41,))
            return [{"amount": Decimal("25.00"), "payment_date": datetime(2030, 1, 1, 9), "card_last4": "1234"}]
        raise AssertionError(sql)

    def form(self, entity):
        record = self.records[entity]
        return {"action": "update", "csrf_token": "admin-token", **{
            name: (record[name].isoformat(timespec="minutes") if isinstance(record[name], datetime) else str(record[name]))
            for name, *_ in admin_views.OPERATIONS[entity]["fields"]}}

    def post(self, entity, **changes):
        return self.client.post(f"/admin/manage/{entity}/11", data={**self.form(entity), **changes})

    def test_every_operation_denies_non_admins_before_reading_or_writing(self):
        for role, status in ((None, 401), ("customer", 403), ("employee", 403), ("manager", 403)):
            self.sign_in(role)
            for entity in admin_views.OPERATIONS:
                for method in ("get", "post"):
                    with self.subTest(role=role, entity=entity, method=method):
                        self.assertEqual(getattr(self.client, method)(f"/admin/manage/{entity}/11").status_code, status)
        self.query_mock.assert_not_called()
        self.update.assert_not_called()
        self.delete.assert_not_called()

    def test_post_csrf_precedes_record_or_option_queries(self):
        for entity in admin_views.OPERATIONS:
            for token in ("", "wrong"):
                self.assertEqual(self.post(entity, csrf_token=token).status_code, 400)
        self.query_mock.assert_not_called()
        self.update.assert_not_called()
        self.delete.assert_not_called()

    def test_unknown_entities_and_missing_records_are_not_editable(self):
        for entity in ("auth_account", "payment", "admin", "anything"):
            self.assertEqual(self.client.get(f"/admin/manage/{entity}/11").status_code, 404)
        self.query_mock.assert_not_called()
        self.query_mock.side_effect = None
        self.query_mock.return_value = []
        self.assertEqual(self.client.get("/admin/manage/business/11").status_code, 404)

    def test_relationships_render_as_named_selects_and_existing_values(self):
        for entity, field in (("manager", "business_id"), ("employee", "manager_id"), ("equipment", "business_id"),
                              ("reservation", "customer_id"), ("reservation", "equipment_id")):
            with self.subTest(entity=entity, field=field):
                response = self.client.get(f"/admin/manage/{entity}/11")
                self.assertEqual(response.status_code, 200)
                self.assertIn(f'<select id="{field}" name="{field}" required>'.encode(), response.data)
                self.assertIn(self.choices[field][0]["label"].encode(), response.data)
                self.assertNotIn(f'type="text" name="{field}"'.encode(), response.data)
        response = self.client.get("/admin/manage/reservation/11")
        self.assertIn(b"Payment assignment is preserved", response.data)
        self.assertIn(b"card ending 1234", response.data)
        self.assertNotIn(b'name="payment_id"', response.data)

    def test_complete_updates_target_only_url_record_and_allowlisted_fields(self):
        for entity, spec in admin_views.OPERATIONS.items():
            self.update.reset_mock()
            response = self.post(entity)
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.location, f"/admin/view/{spec['screen']}")
            table, keys, values = self.update.call_args.args
            self.assertEqual((table, keys), (spec["table"], {spec["pk"]: 11}))
            self.assertEqual(set(values), {name for name, *_ in spec["fields"]})
            self.assertNotIn("image_url", values)
            self.assertNotIn("payment_id", values)
        self.assertEqual(self.update.call_args.args[2]["checkout_date"], datetime(2030, 1, 1, 10))

    def test_text_is_trimmed_and_empty_long_or_unexpected_fields_rejected(self):
        self.assertEqual(self.post("business", business_name="  New Shop  ").status_code, 302)
        self.assertEqual(self.update.call_args.args[2]["business_name"], "New Shop")
        self.update.reset_mock()
        for fields in ({"business_name": "  "}, {"business_name": "x" * 121}, {"address": "x" * 256},
                       {"business_id": "999"}, {"password_hash": "bad"}, {"key_business_id": "99"}):
            self.assertEqual(self.post("business", **fields).status_code, 400)
        self.assertEqual(self.post("customer", first_name="x" * 81).status_code, 400)
        self.update.assert_not_called()

    def test_foreign_keys_must_match_server_loaded_choices(self):
        for entity, field in (("manager", "business_id"), ("employee", "manager_id"), ("equipment", "business_id"),
                              ("reservation", "customer_id"), ("reservation", "equipment_id")):
            self.assertEqual(self.post(entity, **{field: "999999"}).status_code, 400)
        self.update.assert_not_called()

    def test_equipment_rate_status_and_photo_are_bounded(self):
        for changes in ({"rate": "0"}, {"rate": "-1"}, {"rate": "NaN"}, {"rate": "Infinity"}, {"rate": "1.001"},
                        {"rate": "100000000"}, {"status": "RESERVED"}, {"rate_unit": "WEEK"}, {"image_url": "bad.jpg"}):
            self.assertEqual(self.post("equipment", **changes).status_code, 400)
        self.update.assert_not_called()
        self.assertEqual(self.post("equipment", status="RETIRED").status_code, 302)
        self.assertEqual(self.update.call_args.args[2]["rate"], Decimal("12.50"))

    def test_reservation_dates_status_and_payment_assignment_are_bounded(self):
        for changes in ({"due_date": "2030-01-01T10:00"}, {"checkout_date": "2030-01-01T10:01"},
                        {"checkout_date": "not a date"}, {"checkout_date": "2030-01-01T10:00+01:00"},
                        {"status": "AVAILABLE"}, {"payment_id": "5"}):
            self.assertEqual(self.post("reservation", **changes).status_code, 400)
        self.update.assert_not_called()

    def test_paid_reservation_keeps_original_customer_before_any_write(self):
        self.choices["customer_id"].append({"value": 97, "label": "Other Customer"})
        response = self.post("reservation", customer_id="97")
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Paid reservations keep the original customer; cancel and create a new checkout.", response.data)
        self.update.assert_not_called()
        response = self.client.get("/admin/manage/reservation/11")
        self.assertNotIn(b'<option value="97"', response.data)
        self.records["reservation"]["payment_id"] = None
        self.assertEqual(self.post("reservation", customer_id="97").status_code, 302)
        self.assertEqual(self.update.call_args.args[2]["customer_id"], 97)

    def test_login_linked_staff_assignments_are_locked_but_historical_people_can_move(self):
        for entity, field in (("manager", "business_id"), ("employee", "manager_id")):
            self.choices[field].append({"value": 97, "label": "New assignment"})
            self.staff_has_login = True
            response = self.client.get(f"/admin/manage/{entity}/11")
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Keep the current assignment", response.data)
            self.assertNotIn(b'<option value="97"', response.data)
            self.update.reset_mock()
            response = self.post(entity, **{field: "97"})
            self.assertEqual(response.status_code, 400)
            self.assertIn(b"create an appropriate staff account", response.data)
            self.update.assert_not_called()
            self.staff_has_login = False
            self.assertEqual(self.post(entity, **{field: "97"}).status_code, 302)
            self.assertEqual(self.update.call_args.args[2][field], 97)

    def test_manager_with_login_linked_employee_cannot_move_business(self):
        self.manager_employee_has_login = True
        self.choices["business_id"].append({"value": 97, "label": "New business"})
        response = self.post("manager", business_id="97")
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"their employees have login accounts", response.data)
        self.update.assert_not_called()

    def test_delete_preview_never_writes_and_requires_named_confirmation(self):
        response = self.client.get("/admin/manage/business/11?confirm=delete")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"I confirm deletion of Summit Rentals", response.data)
        self.delete.assert_not_called()
        response = self.client.post("/admin/manage/business/11", data={"csrf_token": "admin-token", "action": "delete"})
        self.assertEqual(response.status_code, 400)
        self.delete.assert_not_called()
        response = self.client.post("/admin/manage/business/11", data={"csrf_token": "admin-token", "action": "delete", "confirm_delete": "yes"})
        self.assertEqual(response.status_code, 302)
        self.delete.assert_called_once_with("business", {"business_id": 11})

    def test_referenced_delete_has_readable_app_message_and_reservations_cannot_be_deleted(self):
        self.delete.side_effect = ValueError("FK constraint auth_account")
        response = self.client.post("/admin/manage/customer/11", data={"csrf_token": "admin-token", "action": "delete", "confirm_delete": "yes"})
        self.assertEqual(response.status_code, 409)
        self.assertIn(b"still linked to other records", response.data)
        self.assertNotIn(b"auth_account", response.data)
        self.delete.reset_mock()
        self.assertEqual(self.client.get("/admin/manage/reservation/11?confirm=delete").status_code, 404)
        response = self.client.post("/admin/manage/reservation/11", data={"csrf_token": "admin-token", "action": "delete", "confirm_delete": "yes"})
        self.assertEqual(response.status_code, 400)
        self.delete.assert_not_called()

    def test_database_update_conflicts_are_rendered_without_success(self):
        self.update.side_effect = ValueError("Overlap constraint")
        response = self.post("reservation")
        self.assertEqual(response.status_code, 409)
        self.assertIn(b"conflict with an existing reservation", response.data)
        self.assertNotIn(b"Saved changes", response.data)

    def test_staff_union_links_correct_entity_and_hides_record_keys(self):
        self.query_mock.side_effect = None
        self.query_mock.return_value = [
            {"_record_id": 17, "_entity": "manager", "person": "Grace Hopper", "role": "Manager", "business": "Summit"},
            {"_record_id": 19, "_entity": "employee", "person": "Alan Turing", "role": "Employee", "business": "Summit"},
        ]
        response = self.client.get("/admin/view/staff")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/admin/manage/manager/17"', response.data)
        self.assertIn(b'href="/admin/manage/employee/19"', response.data)
        self.assertNotIn(b"_record_id", response.data)
        self.assertNotIn(b"_entity", response.data)
        self.assertNotIn(b"table-picker", response.data)

    def test_administrator_list_includes_only_real_login_accounts(self):
        self.query_mock.side_effect = None
        self.query_mock.return_value = [{"administrator": "Admin User", "email": "admin@example.com"}]
        response = self.client.get("/admin/view/admins")
        self.assertEqual(response.status_code, 200)
        sql = self.query_mock.call_args.args[0]
        self.assertIn("JOIN auth_account a ON a.admin_id = ad.admin_id AND a.role = 'ADMIN'", sql)
        self.assertNotIn("LEFT JOIN auth_account", sql)
        self.assertIn(b"Admin User", response.data)

    def test_home_advertises_operations_without_raw_table_ui(self):
        data = {"connection": {"version": "8", "database": "db", "user": "app", "connection_id": 1, "checked": "now"},
                "counts": {}, "total_rows": 2}
        with patch.object(rental_interface, "read_database", return_value=data), patch.object(rental_interface.reports, "admin_report", return_value={}):
            response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Find and manage records", response.data)
        self.assertNotIn(b"Edit data", response.data)
        self.assertNotIn(b"Select a table", response.data)
        self.assertNotIn(b'href="/table/', response.data)


class PasswordChangeTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session.update(role="customer", account_id=73, csrf_token="password-token")
        self.form = {"csrf_token": "password-token", "current_password": "old-secret", "new_password": "new-secret", "confirm_password": "new-secret"}

    def test_blank_new_or_current_and_overlong_passwords_rejected_before_database(self):
        for changes in ({"new_password": "", "confirm_password": ""}, {"new_password": "   ", "confirm_password": "   "},
                        {"new_password": "x" * 1025, "confirm_password": "x" * 1025}, {"current_password": "  "}):
            with patch.object(rental_interface.db_tools, "connect") as connect:
                response = self.client.post("/profile/change_password", data={**self.form, **changes})
            self.assertEqual(response.status_code, 400)
            connect.assert_not_called()

    def test_profile_renders_queued_password_success_for_current_customer(self):
        with self.client.session_transaction() as session:
            session["_flashes"] = [("success", "Successfully changed password")]
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = ("ada@example.com", "Ada", "Lovelace")
        with patch.object(rental_interface.db_tools, "connect", return_value=connection):
            response = self.client.get("/profile")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'class="auth-message success" role="alert">Successfully changed password</div>', response.data)
        self.assertIn(b"Ada Lovelace", response.data)
        self.assertIn(b"Customer", response.data)
        self.assertIn("aa.account_id = %s", cursor.execute.call_args.args[0])
        self.assertEqual(cursor.execute.call_args.args[1], 73)
        connection.close.assert_called_once()

    def test_success_hashes_password_and_updates_only_current_account(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = ("old-hash",)
        with patch.object(rental_interface.db_tools, "connect", return_value=connection), \
             patch.object(rental_interface, "check_password_hash", return_value=True) as check, \
             patch.object(rental_interface, "generate_password_hash", return_value="new-hash") as hash_password:
            response = self.client.post("/profile/change_password", data=self.form)
        self.assertEqual(response.status_code, 302)
        check.assert_called_once_with("old-hash", "old-secret")
        hash_password.assert_called_once_with("new-secret")
        self.assertEqual(len(cursor.execute.call_args_list), 2)
        self.assertIn("WHERE account_id = %s", cursor.execute.call_args_list[1].args[0])
        self.assertEqual(cursor.execute.call_args_list[1].args[1], ("new-hash", 73))
        connection.commit.assert_called_once()
        connection.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
