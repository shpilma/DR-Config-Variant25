from pathlib import Path
from typing import Any, Dict, List

from lark import Lark, Tree

ZERO = 0
UNARY_ARGS = 1
BINARY_ARGS = 2


class ConfigError(ValueError):
    """Raised when configuration is semantically invalid."""


class ConfigEngine:
    """Lark-based parser and translation-stage evaluator."""

    def __init__(self, grammar_path: str) -> None:
        """Initialize Lark parser from grammar file."""
        grammar = Path(grammar_path).read_text(encoding="utf-8")
        self._parser = Lark(
            grammar, parser="lalr", start="start"
        )
        self._consts: Dict[str, Any] = {}

    def parse(self, text: str) -> Tree:
        """Parse source text and return Lark syntax tree."""
        return self._parser.parse(text)

    def evaluate(self, tree: Tree) -> Dict[str, Any]:
        """Evaluate set statements and root dictionary."""
        self._consts = {}
        statements = [
            child
            for child in tree.children
            if isinstance(child, Tree)
            and child.data == "statement"
        ]
        for stmt in statements:
            self._eval_statement(stmt)
        root_node = tree.children[-1]
        root_value = self._eval_value(root_node)
        if not isinstance(root_value, dict):
            raise ConfigError(
                "Root configuration must be a dictionary"
            )
        return root_value

    def _eval_statement(self, node: Tree) -> None:
        """Bind constant name to evaluated value."""
        name = str(node.children[0])
        value = self._eval_value(node.children[1])
        self._consts[name] = value

    def _eval_value(self, node: Tree) -> Any:
        """Evaluate one value node into Python object."""
        kind = node.data
        if kind == "number":
            return int(str(node.children[0]))
        if kind == "const_ref":
            return self._resolve(str(node.children[0]))
        if kind == "array":
            return [
                self._eval_value(item)
                for item in node.children
            ]
        if kind == "dict":
            return self._eval_dict(node)
        if kind == "eval_expr":
            return self._eval_postfix(node)
        raise ConfigError(f"Unknown node: {kind}")

    def _eval_dict(self, node: Tree) -> Dict[str, Any]:
        """Evaluate dictionary entries preserving order."""
        result: Dict[str, Any] = {}
        for entry in node.children:
            key = str(entry.children[ZERO])
            result[key] = self._eval_value(
                entry.children[UNARY_ARGS]
            )
        return result

    def _resolve(self, name: str) -> Any:
        """Look up constant by name."""
        if name not in self._consts:
            raise ConfigError(f"Undefined constant: {name}")
        return self._consts[name]

    def _eval_postfix(self, node: Tree) -> Any:
        """Evaluate postfix expression inside ?()."""
        stack: List[Any] = []
        for item in node.children:
            self._apply_postfix_item(item, stack)
        if len(stack) != UNARY_ARGS:
            raise ConfigError(
                "Invalid postfix expression stack size"
            )
        return stack[ZERO]

    def _apply_postfix_item(
        self, item: Tree, stack: List[Any]
    ) -> None:
        """Apply single postfix operand or operator to stack."""
        kind = item.data
        if kind == "p_num":
            stack.append(int(str(item.children[ZERO])))
        elif kind == "p_name":
            stack.append(
                self._resolve(str(item.children[ZERO]))
            )
        else:
            self._apply_operator(kind, stack)

    def _apply_operator(
        self, kind: str, stack: List[Any]
    ) -> None:
        """Pop arguments and push computed operator result."""
        if kind == "p_add":
            left, right = self._pop_binary(stack)
            stack.append(left + right)
        elif kind == "p_len":
            arg = self._pop_unary(stack)
            stack.append(len(arg))
        elif kind == "p_concat":
            left, right = self._pop_binary(stack)
            stack.append(self._concat_values(left, right))
        else:
            raise ConfigError(f"Unknown operator: {kind}")

    def _pop_unary(self, stack: List[Any]) -> Any:
        """Pop one operand for unary function."""
        if len(stack) < UNARY_ARGS:
            raise ConfigError(
                "Not enough operands for unary operation"
            )
        return stack.pop()

    def _pop_binary(
        self, stack: List[Any]
    ) -> tuple:
        """Pop right then left operand for binary operation."""
        if len(stack) < BINARY_ARGS:
            raise ConfigError(
                "Not enough operands for binary operation"
            )
        right = stack.pop()
        left = stack.pop()
        return left, right

    def _concat_values(
        self, left: Any, right: Any
    ) -> Any:
        """Concatenate two arrays or merge two dictionaries."""
        if isinstance(left, list) and isinstance(right, list):
            return left + right
        if isinstance(left, dict) and isinstance(right, dict):
            merged = dict(left)
            merged.update(right)
            return merged
        raise ConfigError(
            "concat() supports arrays or dictionaries"
        )