import importlib.machinery
import importlib.util
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
math_dir = root / "math"
init_file = math_dir / "__init__.py"

# 1. Загружаем стандартный модуль math до подмены
stdlib_math = sys.modules.get("math")
if stdlib_math is None or not hasattr(stdlib_math, "log"):
    for p in sys.path:
        candidate = Path(p) / "math.cp312-win_amd64.pyd"
        if candidate.exists():
            spec = importlib.util.spec_from_file_location("_stdlib_math", candidate)
            stdlib_math = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(stdlib_math)
            break

# 2. Загружаем локальный пакет math как math
if init_file.exists():
    spec = importlib.util.spec_from_file_location(
        "math",
        init_file,
        submodule_search_locations=[str(math_dir)],
    )
    local_math = importlib.util.module_from_spec(spec)
    local_math.__path__ = [str(math_dir)]
    if stdlib_math is not None:
        for attr in dir(stdlib_math):
            if not attr.startswith("__") and not hasattr(local_math, attr):
                setattr(local_math, attr, getattr(stdlib_math, attr))
    sys.modules["math"] = local_math
    spec.loader.exec_module(local_math)