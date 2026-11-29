"""Account creation authorization, CSRF, validation, and retry behavior."""
from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

import pymysql

import rental_interface
from rental_interface import app


class AccountCreationTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.sign_in("admin")
        self.form = {
            "csrf_token": "account-token", "email": "new@example.com", "password": "secret",
            "first_name": "Ada", "last_name": "Lovelace", "business_name": "Summit Rentals",
            "business_address": "1 Main St", "manager_id": "29", "business_id": "31",
        }
        self.options = {
            "businesses": [{"business_id": 31, "business_name": "Other Business"}],
            "managers": [{"manager_id": 29, "label": "Other Manager - Other Business"}],
        }
        options = patch.object(rental_interface, "_staff_form_options", return_value=self.options)
        self.option_loader = options.start()
        self.addCleanup(options.stop)
        hashing = patch.object(rental_interface, "generate_password_hash", return_value="test-hash")
        hashing.start()
        self.addCleanup(hashing.stop)

    def sign_in(self, role):
        with self.client.session_transaction() as session:
            session.clear()
            session.update(role=role, role_id=7, business_id=3, csrf_token="account-token")

    def connection(self):
        connection = MagicMock()
        connection.cursor.return_value.__enter__.return_value.lastrowid = 42
        return connection

    def test_staff_creation_denies_employees_customers_and_visitors_before_database_access(self):
        for role, status in (("employee", 403), ("customer", 403), (None, 401)):
            self.sign_in(role)
            for path in ("/new_employee", "/new_manager"):
                for method in ("get", "post"):
                    with self.subTest(role=role, path=path, method=method):
                        with patch.object(rental_interface.db_tools, "connect") as connect:
                            response = getattr(self.client, method)(path, data=self.form)
                        self.assertEqual(response.status_code, status)
                        connect.assert_not_called()
        self.option_loader.assert_not_called()

    def test_business_and_admin_creation_remain_admin_only(self):
        for role, status in (("employee", 403), ("manager", 403), ("customer", 403), (None, 401)):
            self.sign_in(role)
            for path in ("/new_business", "/new_admin"):
                for method in ("get", "post"):
                    with self.subTest(role=role, path=path, method=method):
                        with patch.object(rental_interface.db_tools, "connect") as connect:
                            response = getattr(self.client, method)(path, data=self.form)
                        self.assertEqual(response.status_code, status)
                        connect.assert_not_called()

    def test_every_privileged_account_post_checks_csrf_before_any_database_access(self):
        for role in ("admin", "manager"):
            self.sign_in(role)
            paths = ("/new_business", "/new_admin", "/new_employee", "/new_manager") if role == "admin" else ("/new_employee", "/new_manager")
            for path in paths:
                for token in (None, "wrong-token"):
                    with self.subTest(role=role, path=path, token=token):
                        form = {**self.form}
                        form.pop("csrf_token")
                        if token is not None:
                            form["csrf_token"] = token
                        with patch.object(rental_interface.db_tools, "connect") as connect:
                            response = self.client.post(path, data=form)
                        self.assertEqual(response.status_code, 400)
                        connect.assert_not_called()
        self.option_loader.assert_not_called()

    def test_missing_session_csrf_token_rejects_post(self):
        with self.client.session_transaction() as session:
            session.pop("csrf_token")
        with patch.object(rental_interface.db_tools, "connect") as connect:
            response = self.client.post("/new_admin", data=self.form)
        self.assertEqual(response.status_code, 400)
        connect.assert_not_called()

    def test_managers_create_staff_only_in_their_session_scope(self):
        self.sign_in("manager")
        for path, expected_id in (("/new_employee", 7), ("/new_manager", 3)):
            with self.subTest(path=path):
                connection = self.connection()
                with patch.object(rental_interface.db_tools, "connect", return_value=connection):
                    response = self.client.post(path, data=self.form)
                self.assertEqual(response.status_code, 302)
                cursor = connection.cursor.return_value.__enter__.return_value
                self.assertEqual(cursor.execute.call_args_list[0].args[1], ("Ada", "Lovelace", expected_id))
                self.assertEqual(cursor.execute.call_args_list[1].args[1], ("new@example.com", "test-hash", 42))
                connection.commit.assert_called_once_with()
                connection.rollback.assert_not_called()
                connection.close.assert_called_once_with()

    def test_admin_can_choose_other_manager_and_business(self):
        for path, expected_id in (("/new_employee", 29), ("/new_manager", 31)):
            with self.subTest(path=path):
                connection = self.connection()
                with patch.object(rental_interface.db_tools, "connect", return_value=connection):
                    response = self.client.post(path, data=self.form)
                self.assertEqual(response.status_code, 302)
                cursor = connection.cursor.return_value.__enter__.return_value
                self.assertEqual(cursor.execute.call_args_list[0].args[1], ("Ada", "Lovelace", expected_id))
                connection.commit.assert_called_once_with()

    def test_admin_can_create_business_and_admin(self):
        for path, insert_count in (("/new_business", 3), ("/new_admin", 2)):
            with self.subTest(path=path):
                connection = self.connection()
                with patch.object(rental_interface.db_tools, "connect", return_value=connection):
                    response = self.client.post(path, data=self.form)
                self.assertEqual(response.status_code, 302)
                cursor = connection.cursor.return_value.__enter__.return_value
                self.assertEqual(cursor.execute.call_count, insert_count)
                connection.commit.assert_called_once_with()

    def test_invalid_admin_selectors_render_original_form_with_choices(self):
        for path, field, title, label in (
            ("/new_employee", "manager_id", b"New Employee", b"Other Manager - Other Business"),
            ("/new_manager", "business_id", b"New Manager", b"Other Business"),
        ):
            for value in ("", "no-id", "0", "-1"):
                with self.subTest(path=path, value=value):
                    with patch.object(rental_interface.db_tools, "connect") as connect:
                        response = self.client.post(path, data={**self.form, field: value})
                    self.assertEqual(response.status_code, 400)
                    self.assertIn(title, response.data)
                    self.assertIn(label, response.data)
                    connect.assert_not_called()

    def test_required_fields_and_schema_lengths_are_validated_before_writes(self):
        invalid_values = {
            "email": ("", "invalid", "@example.com", "a@", "a b@example.com", "a" * 243 + "@example.com"),
            "first_name": ("", "  ", "a" * 81),
            "last_name": ("", "  ", "a" * 81),
            "password": ("", "  ", "a" * 1025),
        }
        for path in ("/register", "/new_business", "/new_admin", "/new_employee", "/new_manager"):
            for field, values in invalid_values.items():
                for value in values:
                    with self.subTest(path=path, field=field, length=len(value)):
                        with patch.object(rental_interface.db_tools, "connect") as connect:
                            response = self.client.post(path, data={**self.form, field: value})
                        self.assertEqual(response.status_code, 400)
                        connect.assert_not_called()
            if path in ("/new_employee", "/new_manager"):
                self.assertIn(b"Other Business", response.data)

    def test_business_fields_are_required_and_fit_schema(self):
        for field, maximum in (("business_name", 120), ("business_address", 255)):
            for value in ("", "  ", "a" * (maximum + 1)):
                with self.subTest(field=field, length=len(value)):
                    with patch.object(rental_interface.db_tools, "connect") as connect:
                        response = self.client.post("/new_business", data={**self.form, field: value})
                    self.assertEqual(response.status_code, 400)
                    self.assertIn(b"New Business and Manager", response.data)
                    connect.assert_not_called()

    def test_staff_database_errors_keep_correct_form_and_selector_choices(self):
        for path, title, label in (
            ("/new_employee", b"New Employee", b"Other Manager - Other Business"),
            ("/new_manager", b"New Manager", b"Other Business"),
        ):
            for error, status in (
                (pymysql.err.IntegrityError(1062, "duplicate"), 409),
                (pymysql.err.IntegrityError(1452, "invalid reference"), 400),
                (pymysql.err.OperationalError(2006, "connection lost"), 503),
            ):
                with self.subTest(path=path, status=status):
                    connection = self.connection()
                    cursor = connection.cursor.return_value.__enter__.return_value
                    cursor.execute.side_effect = [None, error]
                    with patch.object(rental_interface.db_tools, "connect", return_value=connection):
                        response = self.client.post(path, data=self.form)
                    self.assertEqual(response.status_code, status)
                    self.assertIn(title, response.data)
                    self.assertIn(label, response.data)
                    self.assertIn(f'action="{path}"'.encode(), response.data)
                    self.assertNotIn(b'action="/register"', response.data)
                    connection.rollback.assert_called_once_with()
                    connection.commit.assert_not_called()
                    connection.close.assert_called_once_with()

    def test_staff_connection_errors_keep_selector_choices(self):
        for path, label in (("/new_employee", b"Other Manager - Other Business"), ("/new_manager", b"Other Business")):
            with self.subTest(path=path):
                with patch.object(rental_interface.db_tools, "connect", side_effect=RuntimeError("offline")):
                    response = self.client.post(path, data=self.form)
                self.assertEqual(response.status_code, 503)
                self.assertIn(label, response.data)


class RawTableAccessTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def sign_in(self, role):
        with self.client.session_transaction() as session:
            session.clear()
            if role is not None:
                session.update(role=role, role_id=7, business_id=3)

    def test_raw_table_routes_deny_every_non_admin_before_database_access(self):
        for role, status in (("employee", 403), ("manager", 403), ("customer", 403), (None, 401)):
            self.sign_in(role)
            paths = ["/go", "/go?table=business", "/go?table=reservation"]
            paths.extend(f"/table/{table}" for table in rental_interface.CHOICES)
            for path in paths:
                with self.subTest(role=role, path=path):
                    with patch.object(rental_interface, "read_database") as read_database:
                        with patch.object(rental_interface.db_tools, "connect") as connect:
                            response = self.client.get(path)
                    self.assertEqual(response.status_code, status)
                    read_database.assert_not_called()
                    connect.assert_not_called()

    def test_admin_can_choose_each_raw_table(self):
        self.sign_in("admin")
        for table in rental_interface.CHOICES:
            with self.subTest(table=table):
                response = self.client.get("/go", query_string={"table": table})
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.location.endswith(f"/table/{table}"))

    def test_admin_can_render_raw_table_with_database_results(self):
        self.sign_in("admin")
        data = {
            "connection": None, "counts": {"business": 1}, "total_rows": 1,
            "table": "business", "columns": ["business_id", "business_name"],
            "rows": [(31, "Other Business")], "row_count": 1, "page": 2, "total_pages": 3,
        }
        with patch.object(rental_interface, "read_database", return_value=data) as read_database:
            with patch.object(rental_interface.table_actions, "required_columns", return_value=set()):
                response = self.client.get("/table/business?page=2")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Other Business", response.data)
        self.assertIn(b"1 rows", response.data)
        read_database.assert_called_once_with("business", 2)


if __name__ == "__main__":
    unittest.main()
