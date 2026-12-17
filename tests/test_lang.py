import unittest
from pathlib import Path

from lark.exceptions import LarkError

from src.parser_engine import ConfigEngine, ConfigError
from src.toml_writer import dumps

BASE_DIR = Path(__file__).resolve().parent.parent
GRAMMAR = str(BASE_DIR / "src" / "grammar.lark")
EXAMPLES = BASE_DIR / "tests" / "examples"


class ConfigLanguageTests(unittest.TestCase):
    """Tests for comments, values, constants and expressions."""

    def setUp(self) -> None:
        """Create fresh engine for each test."""
        self.engine = ConfigEngine(GRAMMAR)

    def translate(self, text: str) -> str:
        """Parse, evaluate and serialize to TOML."""
        tree = self.engine.parse(text)
        data = self.engine.evaluate(tree)
        return dumps(data)

    def test_comments_and_numbers(self) -> None:
        """Single-line and multi-line comments are ignored."""
        text = (
            '" comment\n'
            "=begin\nmulti\nline\n=cut\n"
            "{ zero -> 0. pos -> +15. neg -> -3. }\n"
        )
        result = self.translate(text)
        self.assertIn("zero = 0", result)
        self.assertIn("pos = 15", result)
        self.assertIn("neg = -3", result)

    def test_arrays_and_nesting(self) -> None:
        """Nested arrays are translated to TOML arrays."""
        text = "{ matrix -> << << 1, 2 >>, << 3 >> >>. }"
        result = self.translate(text)
        self.assertIn("matrix = [[1, 2], [3]]", result)

    def test_constants_and_add(self) -> None:
        """set and postfix addition work together."""
        text = "set a = 5\nset b = ?(a 7 +)\n{ val -> b. }"
        result = self.translate(text)
        self.assertIn("val = 12", result)

    def test_len_and_concat(self) -> None:
        """len() and concat() evaluate arrays correctly."""
        text = (
            "set arr = << 1, 2 >>\n"
            "{ size -> ?(arr len()). "
            "both -> ?(arr arr concat()). }"
        )
        result = self.translate(text)
        self.assertIn("size = 2", result)
        self.assertIn("both = [1, 2, 1, 2]", result)

    def test_nested_dicts_to_toml_sections(self) -> None:
        """Nested dictionaries become TOML sections."""
        text = "{ outer -> { inner -> 42. }. }"
        result = self.translate(text)
        self.assertIn("[outer]", result)
        self.assertIn("inner = 42", result)

    def test_examples_files(self) -> None:
        """Both example configs translate without errors."""
        for name in ("example1.conf", "example2.conf"):
            path = EXAMPLES / name
            text = path.read_text(encoding="utf-8")
            result = self.translate(text)
            self.assertTrue(bool(result))

    def test_undefined_constant(self) -> None:
        """Referencing unknown constant raises ConfigError."""
        with self.assertRaises(ConfigError):
            self.translate("{ x -> missing. }")

    def test_leading_zero_rejected(self) -> None:
        """Number with leading zero violates grammar."""
        with self.assertRaises(LarkError):
            self.translate("{ x -> 01. }")


if __name__ == "__main__":
    unittest.main()