# tiny-inspector

> Zero-dependency runtime introspection for Python. The 20% of `inspect` that covers 80% of use cases — in one file.

[![PyPI version](https://img.shields.io/badge/pypi-v0.1.0-blue.svg)](https://pypi.org/project/tiny-inspector/)
[![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)](#)
[![Code size](https://img.shields.io/badge/size-~250%20lines-orange.svg)](#)

## ✨ Features

| Function | What it does |
|----------|--------------|
| `inspect(obj)` | Structured view of any object — type, methods, properties, annotations |
| `get_signature(func)` | Parameter list with defaults, kinds, annotations, return type |
| `get_memory(obj)` | Recursive byte-size estimate for `dict`/`list`/`tuple`/`set` |
| `get_type_info(obj)` | Detect `Optional`, `Union`, `List`, `Dict`, `Literal`, generic `origin`/`args` |
| `get_callable_info(func)` | Differentiation between class / bound method / function + closure vars |
| `get_module_info(name)` | File path, docstring, public names, submodules for any importable module |

## 📦 Install

```bash
# From GitHub (recommended -- not yet on PyPI)
pip install git+https://github.com/hussain-alsaibai/tiny-inspector.git
```

Or just copy `tiny_inspector.py` into your project — it has **zero dependencies**.

## 🚀 Quick Start

### `inspect()` — class/object view

```python
from tiny_inspector import inspect

class Calculator:
    """A simple calculator."""

    def __init__(self, precision: int = 2):
        self.precision = precision

    @property
    def pi(self) -> float:
        return 3.14159

    def add(self, a: float, b: float) -> float:
        return a + b

    def multiply(self, a: float, b: float) -> float:
        return a * b

info = inspect(Calculator)
print(info["type"])          # "type"
print(info["methods"])       # ["add", "multiply"]
print(info["properties"])    # ["pi"]
print(info["annotations"])   # {}
```

### `get_signature()` — function parameter introspection

```python
from tiny_inspector import get_signature

def fetch_user(user_id: int, include_posts: bool = False, *, timeout: int = 30) -> dict:
    """Fetch a user by ID."""
    return {"id": user_id}

sig = get_signature(fetch_user)
print(sig["params"])
# [
#   {"name": "user_id", "has_default": False, "default": None, "kind": "POSITIONAL_OR_KEYWORD", "annotation": "int"},
#   {"name": "include_posts", "has_default": True, "default": False, ...},
#   {"name": "timeout", "has_default": True, "default": 30, "kind": "KEYWORD_ONLY", ...}
# ]
print(sig["returns"])        # "dict"
```

### `get_memory()` — memory estimation

```python
from tiny_inspector import get_memory

data = {
    "users": [{"name": "Alice"}, {"name": "Bob"}],
    "metadata": {"count": 2, "page": 1},
}

print(get_memory(data))  # ~700 bytes (recursive total)
```

### `get_type_info()` — runtime type analysis

```python
from typing import Optional, List, Dict, Union
from tiny_inspector import get_type_info

# Detect Optional[int]
print(get_type_info(Optional[int]))
# {"is_optional": True, "is_union": True, "is_list": False, "origin": typing.Union, "args": (int, NoneType), ...}

# Detect List[str]
print(get_type_info(List[str]))
# {"is_list": True, "is_union": False, "origin": list, "args": (str,), ...}
```

### `get_callable_info()` — class vs function vs bound method

```python
from tiny_inspector import get_callable_info

class Service:
    def process(self, data: str) -> bool:
        return True

info = get_callable_info(Service)          # {"kind": "class", "signature": {...}, "class_methods": [...]}
info = get_callable_info(Service.process)  # {"kind": "function", "signature": {...}}
info = get_callable_info(Service().process) # {"kind": "bound_method", "self_type": "Service", ...}
```

### `get_module_info()` — module metadata

```python
from tiny_inspector import get_module_info

info = get_module_info("json")
print(info["file_path"])      # ".../json/__init__.py"
print(info["public_names"])   # ["dump", "dumps", "load", "loads", ...]
print(info["submodules"])     # ["json.encoder", "json.decoder", ...]
```

## 🤖 Agent Use Case

**AI agents often need to understand tool parameter types without executing them.** `tiny-inspector` makes this trivial:

```python
# An agent discovers a tool function it hasn't seen before
def send_email(to: str, subject: str, body: Optional[str] = None, priority: int = 1) -> bool:
    """Send an email. Priority: 1=low, 2=high."""
    return True

# Agent introspects it without calling it
from tiny_inspector import get_signature, get_type_info

sig = get_signature(send_email)
for param in sig["params"]:
    annotation = param["annotation"]
    if annotation:
        type_info = get_type_info(eval(annotation))  # safe in trusted context
        is_optional = type_info["is_optional"]
    print(f"{param['name']}: {annotation or 'untyped'} {'(optional)' if param['has_default'] else '(required)'}")

# Output:
# to: str (required)
# subject: str (required)
# body: Optional[str] (optional)
# priority: int (optional)
```

This pattern is useful for:
- **Tool-use LLMs** that need to fill in function arguments correctly
- **Code-review agents** that verify type coverage
- **Refactoring bots** that detect API changes
- **Documentation generators** that auto-extract parameter docs

## 🎯 Design Principles

1. **Zero dependencies** — drop the file anywhere, it just works
2. **Structured output** — returns dicts/lists, not mystery tuples
3. **Safe by default** — never raises on weird objects, returns what it can
4. **One file** — copy-paste friendly, easy to vendor
5. **Python 3.8+** — broad compatibility, no walrus-only tricks

## 📋 API Reference

### `inspect(obj, depth=1) -> dict`

Returns:
```python
{
    "type": str,            # type(obj).__name__
    "module": str | None,
    "qualname": str | None,
    "doc": str | None,
    "is_class": bool,
    "is_function": bool,
    "is_async": bool,
    "is_method": bool,
    "attributes": list[str],  # public, non-callable, non-property names
    "methods": list[str],     # public callable names
    "properties": list[str],  # property descriptors
    "annotations": dict,      # __annotations__
}
```

### `get_signature(func) -> dict`

Returns:
```python
{
    "params": [{"name", "has_default", "default", "kind", "annotation"}],
    "returns": str | None,
    "is_async": bool,
}
```

### `get_memory(obj) -> int`

Returns recursive byte estimate via `sys.getsizeof`.

### `get_type_info(obj) -> dict`

Returns:
```python
{
    "is_optional": bool,
    "is_list": bool,
    "is_dict": bool,
    "is_union": bool,
    "is_literal": bool,
    "origin": type | None,
    "args": tuple,
    "base_type": type | None,
}
```

### `get_callable_info(func) -> dict`

Returns:
```python
{
    "signature": dict,
    "kind": "class" | "bound_method" | "function" | "unknown",
    "closure_vars": dict,
    "self_type": str | None,
    "class_methods": list[str],
}
```

### `get_module_info(module_name: str) -> dict`

Returns:
```python
{
    "name": str,
    "file_path": str | None,
    "doc": str | None,
    "version": str | None,
    "public_names": list[str],
    "submodules": list[str],
}
```

## 🧪 Testing

```bash
python -m pytest tests/
```

## 📄 License

MIT — see [LICENSE](LICENSE).

---

Built by [Hussain Al-Saibai](https://github.com/hussain-alsaibai) as part of the [`dev-masterkit`](https://github.com/hussain-alsaibai/dev-masterkit) ecosystem.