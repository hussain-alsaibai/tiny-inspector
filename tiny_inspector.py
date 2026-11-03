"""
tiny-inspector — zero-dependency runtime introspection for Python.

Provides structured introspection for classes, objects, functions, and modules.
No `inspect` module complexity — just the 20% that covers 80% of use cases.

Usage:
    from tiny_inspector import inspect, get_signature, get_memory, get_type_info

    info = inspect(MyClass)
    print(info['methods'])  # list of method names
    print(get_signature(func))  # dict of param names → types
    print(get_memory(obj))  # bytes
"""
import sys
import types
import typing
from typing import Any, Optional, Union, get_args, get_origin


__version__ = "0.1.0"
__all__ = [
    "inspect",
    "get_signature",
    "get_memory",
    "get_type_info",
    "get_callable_info",
    "get_module_info",
]


def _safe_getdoc(obj: Any) -> Optional[str]:
    """Safely retrieve docstring without raising."""
    try:
        doc = getattr(obj, "__doc__", None)
        if doc:
            # Strip leading whitespace from docstrings
            return doc.strip()
        return None
    except Exception:
        return None


def _get_param_kind(kind) -> str:
    """Convert inspect.Parameter.kind to its string name."""
    try:
        return getattr(kind, "name", "UNKNOWN")
    except Exception:
        return "UNKNOWN"


def _is_property(obj: Any) -> bool:
    """Check if obj is a property descriptor."""
    return isinstance(obj, property)


def _is_method_descriptor(obj: Any) -> bool:
    """Check if obj is a method descriptor (e.g., built-in methods)."""
    return hasattr(obj, "__get__") and not isinstance(obj, type)


def _get_public_names(obj: Any) -> list:
    """Get public (non-underscore-prefixed) attribute names."""
    try:
        names = dir(obj)
        return [n for n in names if not n.startswith("_")]
    except Exception:
        return []


def _get_class_dict(obj: Any) -> dict:
    """Get the class __dict__ for descriptor lookup."""
    if isinstance(obj, type):
        return obj.__dict__
    return type(obj).__dict__


def _get_module_name(obj: Any) -> Optional[str]:
    """Get module name for any object, including modules themselves."""
    if isinstance(obj, types.ModuleType):
        return obj.__name__
    return getattr(obj, "__module__", None)


def _categorize_attributes(obj: Any) -> dict:
    """Categorize attributes into attributes, methods, and properties."""
    attributes = []
    methods = []
    properties = []

    class_dict = _get_class_dict(obj)

    try:
        for name in dir(obj):
            if name.startswith("_"):
                continue
            try:
                value = getattr(obj, name)
                descriptor = class_dict.get(name)

                if _is_property(descriptor):
                    properties.append(name)
                elif callable(value):
                    methods.append(name)
                else:
                    attributes.append(name)
            except (AttributeError, TypeError):
                # Skip inaccessible attributes
                continue
    except Exception:
        pass

    return {"attributes": attributes, "methods": methods, "properties": properties}


def inspect(obj: Any, depth: int = 1) -> dict:
    """
    Inspect an object and return structured information about it.

    Args:
        obj: Any Python object (class, instance, function, module, etc.)
        depth: Recursion depth for nested introspection (reserved for future use)

    Returns:
        Dict with keys: type, module, qualname, doc, is_class, is_function,
        is_async, is_method, attributes, methods, properties, annotations
    """
    import inspect as _inspect

    is_class = isinstance(obj, type)
    is_function = callable(obj) and hasattr(obj, "__code__")
    is_async = False

    try:
        is_async = _inspect.iscoroutinefunction(obj)
    except Exception:
        pass

    # Detect method (bound method or method descriptor)
    is_method = False
    try:
        is_method = _inspect.ismethod(obj) or _inspect.ismethoddescriptor(obj)
    except Exception:
        pass

    # Get categorization
    categorized = _categorize_attributes(obj)
    attributes = categorized["attributes"]
    methods = categorized["methods"]
    properties = categorized["properties"]

    # Get annotations
    annotations = {}
    try:
        annotations = dict(getattr(obj, "__annotations__", {}) or {})
    except Exception:
        pass

    return {
        "type": type(obj).__name__,
        "module": _get_module_name(obj),
        "qualname": getattr(obj, "__qualname__", None),
        "doc": _safe_getdoc(obj),
        "is_class": is_class,
        "is_function": is_function,
        "is_async": is_async,
        "is_method": is_method,
        "attributes": attributes,
        "methods": methods,
        "properties": properties,
        "annotations": annotations,
    }


def get_signature(func) -> dict:
    """
    Get the signature of a callable as a structured dict.

    Args:
        func: A callable (function, method, or class)

    Returns:
        Dict with keys: params (list of param info), returns (annotation), is_async
    """
    import inspect as _inspect

    result = {
        "params": [],
        "returns": None,
        "is_async": False,
    }

    try:
        sig = _inspect.signature(func)
    except (ValueError, TypeError):
        return result

    # Check if async
    try:
        result["is_async"] = _inspect.iscoroutinefunction(func)
    except Exception:
        pass

    # Extract parameters
    for name, param in sig.parameters.items():
        param_info = {
            "name": name,
            "has_default": param.default is not _inspect.Parameter.empty,
            "default": param.default if param.default is not _inspect.Parameter.empty else None,
            "kind": _get_param_kind(param.kind),
        }

        # Try to get annotation as string
        if param.annotation is not _inspect.Parameter.empty:
            try:
                ann = param.annotation
                if hasattr(ann, "__name__"):
                    param_info["annotation"] = ann.__name__
                else:
                    param_info["annotation"] = str(ann)
            except Exception:
                param_info["annotation"] = None
        else:
            param_info["annotation"] = None

        result["params"].append(param_info)

    # Extract return annotation
    if sig.return_annotation is not _inspect.Signature.empty:
        try:
            ann = sig.return_annotation
            # Use __name__ if available for clean string representation
            if hasattr(ann, "__name__"):
                result["returns"] = ann.__name__
            else:
                result["returns"] = str(ann)
        except Exception:
            result["returns"] = None

    return result


def _recursive_sizeof(obj: Any, _seen: Optional[set] = None) -> int:
    """Recursively calculate memory size of an object."""
    if _seen is None:
        _seen = set()

    obj_id = id(obj)
    if obj_id in _seen:
        return 0
    _seen.add(obj_id)

    size = sys.getsizeof(obj)

    if isinstance(obj, dict):
        for key, value in obj.items():
            size += _recursive_sizeof(key, _seen)
            size += _recursive_sizeof(value, _seen)
    elif isinstance(obj, (list, tuple, set, frozenset)):
        for item in obj:
            size += _recursive_sizeof(item, _seen)

    return size


def get_memory(obj: Any) -> int:
    """
    Estimate memory usage of an object in bytes.

    Recursively traverses dict/list/tuple/set to provide a more accurate estimate.

    Args:
        obj: Any Python object

    Returns:
        Total estimated bytes
    """
    return _recursive_sizeof(obj)


def get_type_info(obj: Any) -> dict:
    """
    Get runtime type information about an object's type or annotation.

    Args:
        obj: Either a runtime object (uses type(obj)) or a type annotation

    Returns:
        Dict with keys: is_optional, is_list, is_dict, is_union, is_literal,
        origin (the origin type if generic), args (type args if generic), base_type
    """
    # If obj is a type annotation (class), use it; otherwise use type of obj
    if isinstance(obj, type) or (hasattr(obj, "__origin__") or hasattr(obj, "__args__")):
        annotation = obj
    else:
        annotation = type(obj)

    origin = get_origin(annotation)
    args = get_args(annotation)

    # Detect Optional (Union with None)
    is_optional = False
    is_union = origin is Union or origin is typing.Union
    if is_union and type(None) in args:
        is_optional = True

    # Detect List, Dict, etc.
    is_list = False
    is_dict = False
    if origin is list or origin is typing.List:
        is_list = True
    if origin is dict or origin is typing.Dict:
        is_dict = True

    # Detect Literal
    is_literal = getattr(annotation, "__class__", None).__name__ == "Literal"

    return {
        "is_optional": is_optional,
        "is_list": is_list,
        "is_dict": is_dict,
        "is_union": is_union,
        "is_literal": is_literal,
        "origin": origin,
        "args": args,
        "base_type": annotation if not args else None,
    }


def _get_closure_vars(func) -> dict:
    """Get closure variables of a function."""
    closure_vars = {}
    try:
        if hasattr(func, "__closure__") and func.__closure__:
            cell_names = func.__code__.co_freevars
            for name, cell in zip(cell_names, func.__closure__):
                try:
                    closure_vars[name] = cell.cell_contents
                except (ValueError, NameError):
                    closure_vars[name] = "<unavailable>"
    except Exception:
        pass
    return closure_vars


def get_callable_info(func) -> dict:
    """
    Get information about a callable.

    Args:
        func: A callable (function, bound method, or class)

    Returns:
        Dict with: signature, kind, closure_vars, self_type, class_methods
    """
    import inspect as _inspect

    result = {
        "signature": None,
        "kind": "unknown",
        "closure_vars": {},
        "self_type": None,
        "class_methods": [],
    }

    if isinstance(func, type):
        # Class - get constructor signature + class methods
        result["kind"] = "class"
        try:
            sig = get_signature(func)
            result["signature"] = sig
        except Exception:
            pass

        # Get class methods
        try:
            for name in dir(func):
                if name.startswith("_"):
                    continue
                attr = getattr(func, name, None)
                if callable(attr):
                    result["class_methods"].append(name)
        except Exception:
            pass
    elif _inspect.ismethod(func):
        # Bound method
        result["kind"] = "bound_method"
        try:
            sig = get_signature(func)
            result["signature"] = sig
        except Exception:
            pass
        # Get self type
        try:
            if hasattr(func, "__self__"):
                result["self_type"] = type(func.__self__).__name__
        except Exception:
            pass
    elif callable(func):
        # Function or other callable
        result["kind"] = "function"
        try:
            sig = get_signature(func)
            result["signature"] = sig
        except Exception:
            pass
        result["closure_vars"] = _get_closure_vars(func)

    return result


def get_module_info(module_name: str) -> dict:
    """
    Import and inspect a module.

    Args:
        module_name: Name of the module to import

    Returns:
        Dict with: file_path, doc, public_names, submodules, version
    """
    result = {
        "file_path": None,
        "doc": None,
        "public_names": [],
        "submodules": [],
        "version": None,
        "name": module_name,
    }

    try:
        import importlib
        module = importlib.import_module(module_name)

        # Get file path
        try:
            result["file_path"] = getattr(module, "__file__", None)
        except Exception:
            pass

        # Get doc
        try:
            doc = getattr(module, "__doc__", None)
            if doc:
                result["doc"] = doc.strip()
        except Exception:
            pass

        # Get version if available
        try:
            result["version"] = getattr(module, "__version__", None)
        except Exception:
            pass

        # Get public names
        try:
            result["public_names"] = _get_public_names(module)
        except Exception:
            pass

        # Get submodules (best effort)
        try:
            import pkgutil
            if hasattr(module, "__path__"):
                for importer, modname, ispkg in pkgutil.iter_modules(module.__path__, module.__name__ + "."):
                    if not modname.split(".")[-1].startswith("_"):
                        result["submodules"].append(modname)
        except Exception:
            pass

    except ImportError as e:
        result["doc"] = f"ImportError: {e}"
    except Exception as e:
        result["doc"] = f"Error: {e}"

    return result