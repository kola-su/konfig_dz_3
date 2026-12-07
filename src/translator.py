"""Parse variant 9 configurations and evaluate constant expressions."""

from pathlib import Path

from lark import Lark, Transformer, UnexpectedInput, v_args
from lark.exceptions import VisitError

GRAMMAR = Path(__file__).with_name("language.lark")
PARSER = Lark.open(str(GRAMMAR), parser="lalr", maybe_placeholders=False,
                   propagate_positions=True)
BINARY_ARITY = 2
UNARY_ARITY = 1


class ConfigError(ValueError):
    """Report a syntax or evaluation error to the caller."""


@v_args(inline=True)
class Evaluator(Transformer):
    """Evaluate the parsed declarations in source order."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def octal(self, token):
        """Decode an octal configuration number."""
        return int(token, 8)

    def decimal(self, token):
        """Decode a decimal expression operand."""
        return int(token)

    def string(self, token):
        """Remove the surrounding single quotes."""
        return token[1:-1]

    def pair(self, name, value):
        """Keep the key position for duplicate diagnostics."""
        return name, value

    def table(self, _keyword, *pairs):
        """Build a dictionary with unique keys."""
        result = {}
        for name, value in pairs:
            self.define(result, name, value)
        return result

    @staticmethod
    def define(mapping, name, value):
        """Insert a name once in the current scope."""
        if name in mapping:
            raise ConfigError(f"{name.line}:{name.column}: повтор имени {name}")
        mapping[str(name)] = value

    def declaration(self, name, value):
        """Bind the evaluated value for subsequent expressions."""
        self.define(self.constants, name, value)

    def reference(self, name):
        """Resolve a previously declared constant."""
        if name not in self.constants:
            raise ConfigError(
                f"{name.line}:{name.column}: неизвестная константа {name}"
            )
        return self.constants[name]

    def add(self):
        """Identify prefix addition."""
        return "+"

    def absolute(self):
        """Identify the absolute-value operation."""
        return "abs"

    def maximum(self):
        """Identify the maximum operation."""
        return "max"

    @v_args(meta=True, inline=True)
    def expression(self, meta, operator, *values):
        """Check arity and types before computing a numeric result."""
        location = f"{meta.line}:{meta.column}"
        if any(type(value) is not int for value in values):
            raise ConfigError(f"{location}: {operator} требует чисел")
        if operator == "max":
            return max(values)
        arity = UNARY_ARITY if operator == "abs" else BINARY_ARITY
        if len(values) != arity:
            message = f"{operator} ожидает аргументов {arity}"
            raise ConfigError(f"{location}: {message}")
        return abs(values[0]) if operator == "abs" else sum(values)

    def start(self, *items):
        """Return the document's final value."""
        return items[-1]


def translate(source):
    """Translate a complete document into a JSON-compatible value."""
    try:
        tree = PARSER.parse(source)
        return Evaluator().transform(tree)
    except UnexpectedInput as error:
        context = error.get_context(source).rstrip()
        raise ConfigError(
            f"{error.line}:{error.column}: ошибка синтаксиса\n{context}"
        ) from error
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from error
        raise
