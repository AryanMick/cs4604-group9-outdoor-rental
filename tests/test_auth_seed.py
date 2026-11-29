"""Fresh-only credential bootstrap tests; no configured MySQL server is touched."""
from __future__ import annotations

from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import secrets
import stat
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from werkzeug.security import check_password_hash

import auth_seed
import db_tools


class AuthSeedTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.config_file = self.directory / "private_config.json"
        self.database = "fresh_demo"
        self.path = auth_seed.credentials_path(self.config_file, self.database)
        self.people = {
            table: [(index, f"{table}First", f"Last{index}") for index in range(1, count + 1)]
            for table, count in (("customer", 31), ("employee", 20), ("manager", 20), ("admin", 20))
        }
        self.records = []
        self.connection = MagicMock()
        self.cursor = self.connection.cursor.return_value.__enter__.return_value
        self.cursor.execute.side_effect = self.execute
        self.connection.rollback.side_effect = self.records.clear
        self.object_count = 0
        self.fail_insert = False

    def execute(self, statement, parameters=None):
        if statement == "SELECT COUNT(*) FROM auth_account":
            self.cursor.fetchone.return_value = (len(self.records),)
        elif "information_schema.tables" in statement:
            self.cursor.fetchone.return_value = (self.object_count,)
        elif statement.startswith("SELECT "):
            table = statement.split(" FROM ", 1)[1].split()[0]
            rows = self.people[table]
            self.cursor.fetchall.return_value = rows[:1] if "LIMIT 1" in statement else rows
        elif statement.startswith("INSERT INTO auth_account"):
            if self.fail_insert:
                raise RuntimeError("injected account insert failure")
            self.records.append((statement, parameters))

    def run_setup(self):
        server = MagicMock()
        server.cursor.return_value.__enter__.return_value.fetchone.return_value = (0,)
        with patch.object(db_tools, "CONFIG_FILE", self.config_file):
            with patch.object(db_tools, "load_config", return_value={"database": self.database}):
                with patch.object(db_tools, "connect", side_effect=[server, self.connection]):
                    with patch.object(db_tools, "validate_server", return_value="8.4.8"):
                        with patch.object(db_tools, "sql_statements", return_value=[]) as files:
                            with patch.object(db_tools, "status_report"):
                                with redirect_stdout(StringIO()) as output:
                                    db_tools.setup()
        self.connection.close.assert_called_once_with()
        server.close.assert_called_once_with()
        return output.getvalue(), files

    def test_all_72_accounts_have_distinct_generated_passwords_and_valid_role_links(self):
        with auth_seed.seed_demo_accounts(self.connection, self.config_file, self.database) as path:
            self.assertEqual(path, self.path)
            self.connection.commit()
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(payload["database"], self.database)
        accounts = payload["accounts"]
        self.assertEqual(Counter(account["role"] for account in accounts), {
            "CUSTOMER": 31, "EMPLOYEE": 20, "MANAGER": 20, "ADMIN": 1,
        })
        self.assertEqual(len({account["password"] for account in accounts}), 72)
        self.assertEqual(len(self.records), 72)
        for account, (statement, parameters) in zip(accounts, self.records):
            email, password_hash, role, person_id = parameters
            person_key = f"{role.lower()}_id"
            self.assertEqual(set(account), {"email", "password", "role", person_key})
            self.assertIn(f"role, {person_key})", statement)
            self.assertEqual((email, role, person_id), (account["email"], account["role"], account[person_key]))
            self.assertEqual(email, f"{role.lower()}firstlast{person_id}@gmail.com")
            self.assertGreaterEqual(len(account["password"]), 40)
            self.assertTrue(password_hash.startswith("scrypt:"))
            self.assertNotEqual(password_hash, account["password"])
            self.assertTrue(check_password_hash(password_hash, account["password"]))
        self.assertEqual(len({parameters[1] for _, parameters in self.records}), 72)
        self.assertEqual([a["admin_id"] for a in accounts if a["role"] == "ADMIN"], [1])
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertEqual(list(self.directory.iterdir()), [self.path])
        self.connection.rollback.assert_not_called()

    def test_password_source_is_secrets_and_no_fixed_hash_remains_in_sample_sql(self):
        self.people = {table: rows[:1] for table, rows in self.people.items()}
        generated = [secrets.token_urlsafe(32) for _ in range(4)]
        with patch.object(auth_seed.secrets, "token_urlsafe", side_effect=generated) as tokens:
            with patch.object(auth_seed, "generate_password_hash", side_effect=lambda value: f"hash:{value}") as hashing:
                with auth_seed.seed_demo_accounts(self.connection, self.config_file, self.database):
                    self.connection.commit()
        accounts = json.loads(self.path.read_text())["accounts"]
        self.assertEqual([account["password"] for account in accounts], generated)
        self.assertEqual(tokens.call_count, 4)
        for call in tokens.call_args_list:
            self.assertEqual(call.args, (32,))
        self.assertEqual([call.args[0] for call in hashing.call_args_list], generated)
        sample_sql = (db_tools.PACKAGE / "database" / "02_sample_data.sql").read_text()
        self.assertNotIn("INSERT INTO auth_account", sample_sql)
        self.assertNotIn("scrypt:", sample_sql)
        self.assertNotIn("default password", sample_sql.lower())

    def test_existing_accounts_and_credentials_are_left_unchanged(self):
        self.records.append(("existing account", (secrets.token_urlsafe(),)))
        original_records = list(self.records)
        original_file = secrets.token_bytes(64)
        self.path.write_bytes(original_file)
        with patch.object(auth_seed.secrets, "token_urlsafe") as tokens:
            with patch.object(auth_seed, "generate_password_hash") as hashing:
                with auth_seed.seed_demo_accounts(self.connection, self.config_file, self.database) as path:
                    self.assertIsNone(path)
        self.assertEqual(self.records, original_records)
        self.assertEqual(self.path.read_bytes(), original_file)
        tokens.assert_not_called()
        hashing.assert_not_called()
        self.assertEqual(self.cursor.execute.call_count, 1)

    def test_existing_credentials_file_is_not_overwritten_and_setup_rolls_back(self):
        original = secrets.token_bytes(64)
        self.path.write_bytes(original)
        with self.assertRaisesRegex(RuntimeError, "transaction was rolled back"):
            self.run_setup()
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.directory.iterdir()), [self.path])
        self.assertEqual(self.records, [])
        self.connection.rollback.assert_called_once_with()
        self.connection.commit.assert_not_called()
        self.connection.close.assert_called_once_with()

    def test_credential_write_failure_rolls_back_accounts_and_leaves_no_files(self):
        with patch.object(auth_seed, "generate_password_hash", return_value="test-hash"):
            with patch.object(auth_seed.json, "dump", side_effect=OSError("injected disk error")):
                with self.assertRaisesRegex(RuntimeError, "transaction was rolled back"):
                    self.run_setup()
        self.assertEqual(self.records, [])
        self.assertEqual(list(self.directory.iterdir()), [])
        self.connection.rollback.assert_called_once_with()
        self.connection.commit.assert_not_called()
        self.connection.close.assert_called_once_with()

    def test_commit_failure_removes_published_credentials_and_rolls_back(self):
        def commit_failure():
            self.assertTrue(self.path.is_file())
            self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
            raise RuntimeError("injected commit failure")
        self.connection.commit.side_effect = commit_failure
        with patch.object(auth_seed, "generate_password_hash", return_value="test-hash"):
            with self.assertRaisesRegex(RuntimeError, "transaction was rolled back"):
                self.run_setup()
        self.assertEqual(self.records, [])
        self.assertEqual(list(self.directory.iterdir()), [])
        self.connection.rollback.assert_called_once_with()
        self.connection.close.assert_called_once_with()

    def test_insert_failure_rolls_back_without_publishing_credentials(self):
        self.fail_insert = True
        with patch.object(auth_seed, "generate_password_hash", return_value="test-hash"):
            with self.assertRaisesRegex(RuntimeError, "transaction was rolled back"):
                self.run_setup()
        self.assertEqual(list(self.directory.iterdir()), [])
        self.connection.rollback.assert_called_once_with()
        self.connection.commit.assert_not_called()

    def test_atomic_publish_never_overwrites_file_created_during_setup(self):
        original = secrets.token_bytes(64)
        def competing_file(*args):
            self.path.write_bytes(original)
            raise FileExistsError("injected competing creator")
        with patch.object(auth_seed, "generate_password_hash", return_value="test-hash"):
            with patch.object(auth_seed.os, "link", side_effect=competing_file):
                with self.assertRaisesRegex(RuntimeError, "transaction was rolled back"):
                    self.run_setup()
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.directory.iterdir()), [self.path])
        self.assertEqual(self.records, [])
        self.connection.rollback.assert_called_once_with()

    def test_fresh_setup_commits_once_after_triggers_and_reports_path_without_secrets(self):
        with patch.object(auth_seed, "generate_password_hash", return_value="test-hash"):
            output, files = self.run_setup()
        self.assertEqual(len(self.records), 72)
        self.connection.commit.assert_called_once_with()
        self.connection.rollback.assert_not_called()
        self.assertEqual([call.args[0] for call in files.call_args_list], [
            "01_schema.sql", "03_triggers.sql", "02_sample_data.sql", "04_boardshop_data.sql", "05_mountain_bike_data.sql",
        ])
        self.assertIn("384 sample rows", output)
        self.assertIn(str(self.path), output)
        payload = json.loads(self.path.read_text())
        for account in payload["accounts"]:
            self.assertNotIn(account["password"], output)
        self.assertEqual(db_tools.EXPECTED_COUNTS["auth_account"], 72)
        self.assertEqual(sum(db_tools.EXPECTED_COUNTS.values()), 384)

    def test_setup_refuses_existing_schema_without_touching_accounts(self):
        self.object_count = 15
        with patch.object(auth_seed, "seed_demo_accounts") as seeding:
            with self.assertRaisesRegex(RuntimeError, "already contains"):
                self.run_setup()
        seeding.assert_not_called()
        self.assertEqual(list(self.directory.iterdir()), [])
        self.connection.commit.assert_not_called()
        self.connection.close.assert_called_once_with()

    def test_credentials_path_is_per_database_and_stays_beside_private_config(self):
        self.assertEqual(auth_seed.credentials_path(self.config_file, "another_db"), self.directory / "demo_credentials_another_db.json")
        for invalid in ("../other", "", "bad-name"):
            with self.subTest(database=invalid):
                with self.assertRaises(ValueError):
                    auth_seed.credentials_path(self.config_file, invalid)


if __name__ == "__main__":
    unittest.main()
