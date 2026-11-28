#
#     ▗ ▐▖  ▂▏  ▃▅ ▄▇▛▀▔
#    ▕█▁█▏▟▘▓▌▗▓▀▁ █▙▅▏
#    ▟█▜▓▕█▕█▘▓▘▝▒▏█▒▃▄▖ ▂           ▁  ▂▂▃▅▆▇▛
#    ▟▌▟▌▕█▓▀ ▜▅▆▛ ▀▀▔▔ ▟▓▏  ▅▅   ▄▇█▓▀▐██▛▀▀▔
#    ▔▏▓▘▕▃   ▁▂▂▄▄ ▃  ▗█▛  ▟█▓ ▕██▀▔  ▓█▂▃▖
#   ▗▆▖  ▓█▏▗▇█▒▛▀▔▐█▙ ▟▓▏ ▟█▜█▂▟█▏    ██▀▀▔
#   ███▏▟██▏▟█▒▂▂  ▓██▌█▛▗▆███▒▛▜█▄▂▂▃▃█▙▄▄▄▄▏
#  ▗██▒▓███▏██▓▛▘ ▕█████▌▐█▀▔▐█▙ ▀▜▓▛▀▔▀▀▀▀▔▔
#  ▟█▘██▛▓█▏█▙▂▂▃▃▕██░██▏▝▘  ▕██
#  █▌ ▝▘ ██▏▜▛▛▀▀▔ ▔▔ ▐█▏
#  ▝▏    ▜█▖
#        ▝█▏
#
# Relay: Non-destructive hard-surface and game asset modeling toolkit
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


import ast
import inspect

from tests.native_module import CRATE, native


def _stub_block() -> list[ast.stmt]:
    tree = ast.parse((CRATE / "__init__.py").read_text(encoding="utf-8"))

    for statement in tree.body:
        if isinstance(statement, ast.If) and isinstance(statement.test, ast.Name):
            if statement.test.id == "TYPE_CHECKING":
                return statement.body

    raise AssertionError("The native group has no `if TYPE_CHECKING:` block")


def _declared_names(body: list[ast.stmt]) -> set[str]:
    names: set[str] = set()

    for statement in body:
        if isinstance(statement, ast.FunctionDef):
            names.add(statement.name)
        elif isinstance(statement, ast.ImportFrom):
            names.update(alias.name for alias in statement.names if alias.asname == alias.name)

    return names


def _stubbed_parameters(function: ast.FunctionDef) -> list[str]:
    arguments = function.args.posonlyargs + function.args.args + function.args.kwonlyargs

    return [argument.arg for argument in arguments]


# The analysers' stubs are imported from `common`, which checks each one's members and parameters against its own build.
def test_the_stubs_declare_every_export_and_nothing_else() -> None:
    exported = {name for name in dir(native) if not name.startswith("_")}

    assert _declared_names(_stub_block()) == exported


def test_the_stubs_give_each_function_its_parameters_in_order() -> None:
    for statement in _stub_block():
        if isinstance(statement, ast.FunctionDef):
            parameters = list(inspect.signature(getattr(native, statement.name)).parameters)

            assert _stubbed_parameters(statement) == parameters, statement.name
