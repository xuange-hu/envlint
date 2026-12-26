import unittest
from pathlib import Path

from envlint.parser import parse_text
from envlint.rules import scan

FIXTURES = Path(__file__).parent / "fixtures"


def findings(text, **kwargs):
    return scan(parse_text(text, Path("sample.env")), **kwargs)


def rules(text, **kwargs):
    return {item.rule for item in findings(text, **kwargs)}


class SecretLiterals(unittest.TestCase):
    def test_password_with_value_is_an_error(self):
        self.assertIn("ENV001", rules("DB_PASSWORD=hunter2\n"))

    def test_empty_password_is_a_different_error(self):
        self.assertIn("ENV005", rules("DB_PASSWORD=\n"))

    def test_placeholder_is_not_a_secret(self):
        for value in ("", "changeme", "<your-token>", "${TOKEN}", "example-value", "xxxx"):
            self.assertNotIn("ENV001", rules(f"API_TOKEN={value}\n"), value)

    def test_non_secret_key_is_ignored(self):
        self.assertNotIn("ENV001", rules("SERVICE_NAME=checkout\n"))

    def test_dsn_with_password_is_reported_in_the_url(self):
        self.assertIn("ENV007", rules("DATABASE_URL=postgres://u:p@db:5432/x\n"))

    def test_url_without_credentials_is_fine(self):
        self.assertNotIn("ENV007", rules("DATABASE_URL=postgres://db:5432/x\n"))


class Structure(unittest.TestCase):
    def test_duplicate_points_at_the_second_line(self):
        hits = [item for item in findings("A=1\nA=2\n") if item.rule == "ENV002"]
        self.assertEqual([item.line for item in hits], [2])

    def test_unquoted_space(self):
        self.assertIn("ENV003", rules("GREETING=hello world\n"))

    def test_quoted_space_is_fine(self):
        self.assertNotIn("ENV003", rules('GREETING="hello world"\n'))

    def test_hash_inside_unquoted_value(self):
        self.assertIn("ENV004", rules("TOKEN=p@ss#word\n"))

    def test_trailing_comment_is_not_a_hash_in_value(self):
        self.assertNotIn("ENV004", rules("TAG=v1 # release\n"))

    def test_trailing_whitespace_is_kept_and_reported(self):
        self.assertIn("ENV009", rules("TOKEN=abc   \n"))

    def test_export_prefix(self):
        self.assertIn("ENV008", rules("export TAG=v1\n"))

    def test_lowercase_key(self):
        self.assertIn("ENV006", rules("api_port=8080\n"))

    def test_unbalanced_quote(self):
        self.assertIn("ENV011", rules('MESSAGE="open\n'))

    def test_escape_sequence_without_double_quotes(self):
        self.assertIn("ENV010", rules("MULTILINE=a\\nb\n"))

    def test_dash_in_key(self):
        self.assertIn("ENV012", rules("WEIRD-KEY=1\n"))


class Multiline(unittest.TestCase):
    def test_quoted_value_spanning_lines_is_one_entry(self):
        text = 'CERT="-----BEGIN CERTIFICATE-----\nMIIB\n-----END CERTIFICATE-----"\nTAG=v1\n'
        env = parse_text(text, Path("sample.env"))
        self.assertEqual([item.key for item in env.entries], ["CERT", "TAG"])
        self.assertEqual(env.entries[0].line, 1)
        self.assertIn("MIIB", env.entries[0].value)
        self.assertFalse(env.entries[0].unclosed_quote)
        self.assertNotIn("ENV011", {item.rule for item in scan(env)})

    def test_single_quoted_value_spanning_lines(self):
        env = parse_text("NOTE='first\nsecond'\nTAG=v1\n", Path("sample.env"))
        self.assertEqual([item.key for item in env.entries], ["NOTE", "TAG"])
        self.assertEqual(env.entries[0].value, "first\nsecond")

    def test_finding_points_at_the_line_where_the_value_starts(self):
        text = 'DB_PASSWORD="hunter2\ncontinued"\nTAG=v1\n'
        hits = [item for item in scan(parse_text(text, Path("sample.env"))) if item.rule == "ENV001"]
        self.assertEqual([item.line for item in hits], [1])

    def test_stray_unclosed_quote_does_not_swallow_the_rest_of_the_file(self):
        env = parse_text('A="open\nTAG=v1\n', Path("sample.env"))
        self.assertEqual([item.key for item in env.entries], ["A", "TAG"])
        self.assertTrue(env.entries[0].unclosed_quote)


class Fixture(unittest.TestCase):
    def test_expected_rules_fire(self):
        env = parse_text((FIXTURES / ".env").read_text(), FIXTURES / ".env")
        example = parse_text((FIXTURES / ".env.example").read_text(), FIXTURES / ".env.example")
        found = {item.rule for item in scan(env, example=example)}
        self.assertEqual(
            found,
            {"ENV001", "ENV002", "ENV003", "ENV004", "ENV005", "ENV006", "ENV007", "ENV008",
             "ENV009", "ENV010", "ENV011", "ENV012", "ENV020", "ENV021", "ENV022"},
        )

    def test_counts(self):
        env = parse_text((FIXTURES / ".env").read_text(), FIXTURES / ".env")
        example = parse_text((FIXTURES / ".env.example").read_text(), FIXTURES / ".env.example")
        hits = scan(env, example=example)
        self.assertEqual(len(hits), 17)
        self.assertEqual(sum(1 for item in hits if item.level == "error"), 5)


class Drift(unittest.TestCase):
    def test_missing_key_in_example(self):
        env = parse_text("NEW_KEY=1\n", Path(".env"))
        example = parse_text("", Path(".env.example"))
        self.assertIn("ENV020", {item.rule for item in scan(env, example=example)})

    def test_missing_key_here(self):
        env = parse_text("A=1\n", Path(".env"))
        example = parse_text("A=\nB=\n", Path(".env.example"))
        self.assertIn("ENV021", {item.rule for item in scan(env, example=example)})

    def test_example_with_real_secret(self):
        env = parse_text("A=1\n", Path(".env"))
        example = parse_text("SMTP_PASSWORD=supersecret\n", Path(".env.example"))
        self.assertIn("ENV022", {item.rule for item in scan(env, example=example)})

    def test_one_finding_for_many_undocumented_keys(self):
        env = parse_text("A=1\nB=2\nC=3\nD=4\n", Path(".env"))
        example = parse_text("", Path(".env.example"))
        hits = [item for item in scan(env, example=example) if item.rule == "ENV020"]
        self.assertEqual(len(hits), 1)
        self.assertIn("4 key(s)", hits[0].message)


if __name__ == "__main__":
    unittest.main()
