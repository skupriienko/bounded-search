# Usage and Examples

## CLI Commands

```bash
searchkit exists -q "TARGET_SYMBOL" -p src/
searchkit count -q "TARGET_SYMBOL" -p src/
searchkit locate -q "TARGET_SYMBOL" -p src/ -g "*.py"
searchkit window -p src/bounded_search/search.py -s 1 -l 40
searchkit funnel -q "TARGET_SYMBOL" -p src/ --json
```

## Python API

```python
from bounded_search import BoundedSearchFunnel, locate_files, read_window

files, overflow = locate_files("TARGET_SYMBOL", ".", glob="*.py")
if files:
    snippet = read_window(files[0], start=1, lines=25)

funnel = BoundedSearchFunnel(".")
summary = funnel.execute_funnel("TARGET_SYMBOL", glob="*.py")
```
