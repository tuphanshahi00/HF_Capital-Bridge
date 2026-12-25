from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class Stage2DatabaseFoundationTests(unittest.TestCase):
    def read(self, relative_path: str) -> str:
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_env_example_does_not_contain_a_fake_neon_host_or_password(self):
        env = self.read(".env.example")
        self.assertRegex(env, r"(?m)^DATABASE_URL=\s*$")
        self.assertRegex(env, r"(?m)^DATABASE_MIGRATION_URL=\s*$")
        self.assertNotIn("ep-patient-truth", env)
        self.assertNotIn("REPLACE_WITH_NEW_URL_ENCODED_PASSWORD", env)

    def test_env_example_declares_migration_safety_metadata(self):
        env = self.read(".env.example")
        self.assertRegex(env, r"(?m)^NEON_TARGET_ENV=development$")
        self.assertRegex(env, r"(?m)^NEON_TARGET_BRANCH=$")
        self.assertRegex(env, r"(?m)^NEON_BACKUP_CONFIRMED=false$")

    def test_setup_uses_isolated_test_settings_for_migration_generation(self):
        script = self.read("scripts/setup-windows.ps1")
        self.assertIn("config.settings.test", script)
        self.assertIn("makemigrations accounts campaigns finance payments community fulfilment adminops cms --noinput", script)
        self.assertIn("manage.py test --settings=config.settings.test", script)

    def test_migration_preparation_script_never_calls_neon_migration_apply(self):
        script = self.read("scripts/prepare-database-foundation-windows.ps1")
        self.assertIn("config.settings.test", script)
        self.assertIn("makemigrations accounts campaigns finance payments community fulfilment adminops cms --dry-run", script)
        self.assertIn("if ($GenerateMigrations)", script)
        self.assertIn("manage.py test --settings=config.settings.test", script)
        self.assertNotIn("DATABASE_MIGRATION_URL", script)
        self.assertNotIn("migrate --database migrations", script)

    def test_neon_apply_script_has_explicit_safety_gates(self):
        script = self.read("scripts/check-neon-windows.ps1")
        for required in (
            "NEON_TARGET_ENV",
            "NEON_TARGET_BRANCH",
            "NEON_BACKUP_CONFIRMED",
            "APPLY DEVELOPMENT MIGRATIONS",
            "-pooler",
            "migrate --plan --database migrations",
        ):
            self.assertIn(required, script)

    def test_neon_doc_explains_the_migration_url(self):
        doc = self.read("docs/NEON_SETUP.md")
        self.assertIn("DATABASE_MIGRATION_URL", doc)

    def test_existing_migration_packages_are_preserved(self):
        for app in ("accounts", "organizations", "campaigns", "finance"):
            init_file = ROOT / "backend" / "apps" / app / "migrations" / "__init__.py"
            self.assertTrue(init_file.exists(), f"Missing migration package for {app}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
