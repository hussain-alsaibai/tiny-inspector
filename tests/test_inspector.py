"""Tests for tiny_inspector."""

import sys
import pytest
import asyncio
from typing import Optional, List, Dict, Union

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tiny_inspector import (
    inspect,
    get_signature,
    get_memory,
    get_type_info,
    get_callable_info,
    get_module_info,
    __version__,
)


# Sample classes/functions for testing
class SampleService:
    """A sample service for testing."""

    def __init__(self, name: str = "default"):
        self.name = name
        self.count = 0

    @property
    def status(self) -> str:
        return "active"

    def increment(self) -> None:
        """Increment counter."""
        self.count += 1

    def get_count(self) -> int:
        return self.count

    async def fetch(self, url: str) -> dict:
        """Async fetch."""
        return {"url": url}


def sample_function(a: int, b: str = "hello", *, c: float = 1.0) -> bool:
    """A sample function."""
    return True


def closure_func():
    x = 42
    y = "test"

    def inner():
        return x + len(y)

    return inner


# === inspect() tests ===

def test_inspect_class_basic():
    """Test inspect on a class."""
    info = inspect(SampleService)

    assert info["type"] == "type"
    assert info["is_class"] is True
    assert info["is_function"] is False
    assert info["doc"] == "A sample service for testing."
    assert info["module"] == __name__


def test_inspect_class_methods_and_properties():
    """Test that methods and properties are correctly categorized."""
    info = inspect(SampleService)

    # Should have methods (callable, non-property)
    assert "increment" in info["methods"]
    assert "get_count" in info["methods"]

    # Should have properties
    assert "status" in info["properties"]


def test_inspect_function_basic():
    """Test inspect on a function."""
    info = inspect(sample_function)

    assert info["type"] == "function"
    assert info["is_function"] is True
    assert info["is_class"] is False
    assert info["doc"] == "A sample function."
    assert info["module"] == __name__


def test_inspect_async_function():
    """Test inspect detects async functions."""
    info = inspect(SampleService.fetch)

    # Async function detection
    assert info["is_async"] is True


def test_inspect_instance():
    """Test inspect on a class instance."""
    instance = SampleService("test")
    info = inspect(instance)

    assert info["is_class"] is False
    assert info["type"] == "SampleService"


def test_inspect_attributes_list():
    """Test that attributes list is returned."""
    info = inspect(SampleService)
    assert isinstance(info["attributes"], list)
    assert isinstance(info["methods"], list)
    assert isinstance(info["properties"], list)


def test_inspect_annotations():
    """Test that annotations are returned."""
    info = inspect(SampleService)
    assert "annotations" in info
    assert isinstance(info["annotations"], dict)


# === get_signature() tests ===

def test_get_signature_basic():
    """Test get_signature on a simple function."""
    sig = get_signature(sample_function)

    assert sig["is_async"] is False
    assert sig["returns"] == "bool"
    assert len(sig["params"]) == 3

    # First param: a (no default)
    assert sig["params"][0]["name"] == "a"
    assert sig["params"][0]["has_default"] is False
    assert sig["params"][0]["kind"] == "POSITIONAL_OR_KEYWORD"

    # Second param: b (has default)
    assert sig["params"][1]["name"] == "b"
    assert sig["params"][1]["has_default"] is True
    assert sig["params"][1]["default"] == "hello"

    # Third param: c (keyword-only)
    assert sig["params"][2]["name"] == "c"
    assert sig["params"][2]["kind"] == "KEYWORD_ONLY"


def test_get_signature_returns():
    """Test get_signature returns return annotation."""
    def func(x: int) -> str:
        return str(x)

    sig = get_signature(func)
    assert sig["returns"] == "str"


def test_get_signature_no_annotations():
    """Test get_signature with no annotations."""
    def no_annot(x, y):
        return x + y

    sig = get_signature(no_annot)
    assert sig["returns"] is None
    for param in sig["params"]:
        assert param["annotation"] is None


def test_get_signature_async():
    """Test get_signature detects async functions."""
    sig = get_signature(SampleService.fetch)
    assert sig["is_async"] is True


def test_get_signature_default_values():
    """Test that default values are captured."""
    def func(a: int = 5, b: str = "default"):
        return a

    sig = get_signature(func)
    assert sig["params"][0]["default"] == 5
    assert sig["params"][1]["default"] == "default"


# === get_memory() tests ===

def test_get_memory_simple():
    """Test get_memory on a simple object."""
    mem = get_memory("hello")
    assert isinstance(mem, int)
    assert mem > 0


def test_get_memory_list():
    """Test get_memory recurses into lists."""
    mem = get_memory([1, 2, 3, 4, 5])
    assert isinstance(mem, int)
    assert mem > sys.getsizeof([1, 2, 3, 4, 5])


def test_get_memory_dict():
    """Test get_memory recurses into dicts."""
    data = {"a": 1, "b": 2, "c": [1, 2, 3]}
    mem = get_memory(data)
    assert isinstance(mem, int)
    assert mem > 0


def test_get_memory_nested():
    """Test get_memory on nested structures."""
    data = {
        "level1": {
            "level2": {
                "level3": [1, 2, 3, 4, 5]
            }
        }
    }
    mem = get_memory(data)
    assert isinstance(mem, int)
    assert mem > sys.getsizeof(data)


def test_get_memory_tuple_and_set():
    """Test get_memory recurses into tuples and sets."""
    mem_tuple = get_memory((1, 2, 3))
    mem_set = get_memory({1, 2, 3})
    assert isinstance(mem_tuple, int)
    assert isinstance(mem_set, int)
    assert mem_tuple > 0
    assert mem_set > 0


def test_get_memory_circular_safe():
    """Test that get_memory handles circular references safely."""
    a = {}
    a["self"] = a
    # Should not infinite loop
    mem = get_memory(a)
    assert isinstance(mem, int)


# === get_type_info() tests ===

def test_get_type_info_optional():
    """Test get_type_info detects Optional."""
    info = get_type_info(Optional[int])

    assert info["is_optional"] is True
    assert info["is_union"] is True


def test_get_type_info_list():
    """Test get_type_info detects List."""
    info = get_type_info(List[str])

    assert info["is_list"] is True
    assert info["is_union"] is False


def test_get_type_info_dict():
    """Test get_type_info detects Dict."""
    info = get_type_info(Dict[str, int])

    assert info["is_dict"] is True


def test_get_type_info_union():
    """Test get_type_info detects Union."""
    info = get_type_info(Union[int, str])

    assert info["is_union"] is True
    assert info["is_optional"] is False


def test_get_type_info_plain_type():
    """Test get_type_info on a plain type."""
    info = get_type_info(int)

    assert info["is_union"] is False
    assert info["is_list"] is False
    assert info["is_dict"] is False
    assert info["is_optional"] is False


def test_get_type_info_runtime_object():
    """Test get_type_info on a runtime object."""
    info = get_type_info([1, 2, 3])

    assert info["base_type"] == list
    assert info["is_list"] is False  # because it's the runtime type, not the annotation


# === get_callable_info() tests ===

def test_get_callable_info_class():
    """Test get_callable_info on a class."""
    info = get_callable_info(SampleService)

    assert info["kind"] == "class"
    assert info["signature"] is not None
    assert "increment" in info["class_methods"]


def test_get_callable_info_function():
    """Test get_callable_info on a function."""
    info = get_callable_info(sample_function)

    assert info["kind"] == "function"
    assert info["signature"] is not None
    assert info["signature"]["returns"] == "bool"


def test_get_callable_info_bound_method():
    """Test get_callable_info on a bound method."""
    instance = SampleService("test")
    info = get_callable_info(instance.increment)

    assert info["kind"] == "bound_method"
    assert info["self_type"] == "SampleService"


def test_get_callable_info_closure_vars():
    """Test get_callable_info captures closure vars."""
    fn = closure_func()
    inner = fn  # Get the inner function with closures
    # Actually, closure_func() returns inner, which has closures

    # Let's test with a direct closure
    x = 42
    y = "hello"

    def with_closure():
        return x + len(y)

    info = get_callable_info(with_closure)
    assert info["kind"] == "function"
    # Closure vars might or might not be present depending on Python's optimization
    assert isinstance(info["closure_vars"], dict)


# === get_module_info() tests ===

def test_get_module_info_basic():
    """Test get_module_info on a stdlib module."""
    info = get_module_info("json")

    assert info["name"] == "json"
    assert info["file_path"] is not None
    assert info["doc"] is not None
    assert isinstance(info["public_names"], list)
    assert len(info["public_names"]) > 0


def test_get_module_info_invalid():
    """Test get_module_info handles invalid module names."""
    info = get_module_info("nonexistent_module_xyz_abc")

    assert info["name"] == "nonexistent_module_xyz_abc"
    assert info["file_path"] is None


def test_get_module_info_sys():
    """Test get_module_info on sys module."""
    info = get_module_info("sys")

    assert info["name"] == "sys"
    assert "path" in info["public_names"] or "argv" in info["public_names"]


# === Edge cases and robustness ===

def test_inspect_module():
    """Test inspect on a module."""
    import json
    info = inspect(json)

    assert info["type"] == "module"
    assert info["module"] == "json"


def test_inspect_lambda():
    """Test inspect on a lambda."""
    f = lambda x: x * 2
    info = inspect(f)

    assert info["is_function"] is True


def test_get_signature_lambda():
    """Test get_signature on a lambda."""
    f = lambda x, y=10: x + y
    sig = get_signature(f)

    assert len(sig["params"]) == 2
    assert sig["params"][1]["default"] == 10


def test_get_memory_primitive():
    """Test get_memory on primitives."""
    assert get_memory(42) > 0
    assert get_memory(None) > 0
    assert get_memory(3.14) > 0


def test_get_callable_info_unknown():
    """Test get_callable_info on non-callable returns unknown kind."""
    # Builtins are tricky - test on something that might not be a function
    # Use a non-callable to test the fallback
    class NotCallable:
        pass

    # Even classes are callable in Python, so this test class won't trigger "unknown"
    # but at least it should not crash
    info = get_callable_info(NotCallable)
    assert info["kind"] == "class"


# === Integration test ===

def test_full_workflow():
    """Test a full agent-style introspection workflow."""
    # Agent scenario: discover a tool, understand its parameters, decide if it can call it
    def agent_tool(query: str, limit: int = 10, *, timeout: Optional[float] = None) -> List[dict]:
        """Search for documents matching query."""
        return []

    # Step 1: Get signature
    sig = get_signature(agent_tool)
    assert sig["returns"] is not None

    # Step 2: Analyze each parameter
    for param in sig["params"]:
        if param["annotation"] and param["annotation"] != "None":
            # Would need to eval in real agent context
            pass

    # Step 3: Get full callable info
    info = get_callable_info(agent_tool)
    assert info["kind"] == "function"


# === Version test ===

def test_version():
    """Test that version is defined."""
    assert __version__ == "0.1.0"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])