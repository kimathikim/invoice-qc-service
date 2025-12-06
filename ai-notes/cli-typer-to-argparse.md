# CLI Framework Decision: Typer → argparse

## Context
Initial implementation used `typer` for the CLI, which seemed modern and type-safe.

## AI Suggestion
Use `typer` for CLI implementation:
- Modern Python CLI framework
- Type-safe with automatic help generation
- Clean decorator-based API

## Problems Encountered

### 1. Linting Error (B008)
```
B008 Do not perform function call File in argument defaults
```
Typer's parameter defaults caused linting issues with file path handling.

### 2. Runtime Error
```
TypeError: Parameter.make_metavar() missing 1 required positional argument: 'ctx'
```
Compatibility issue between typer and click versions.

### 3. Complexity
- Additional dependency
- More complex than needed for straightforward CLI
- Overkill for simple extract/validate/full-run commands

## Solution
Reverted to `argparse`:
- Standard library (no dependencies)
- Battle-tested and stable
- Simpler for our use case
- Better error messages
- No compatibility issues

## Code Comparison

### Typer (Initial)
```python
import typer

app = typer.Typer()

@app.command()
def extract(
    pdf_dir: Path = typer.Argument(..., help="Directory with PDFs"),
    output: Path = typer.Option(..., "-o", "--output", help="Output file")
):
    # ...
```

### argparse (Final)
```python
import argparse

parser = argparse.ArgumentParser()
subparsers = parser.add_subparsers(dest="command")

extract_parser = subparsers.add_parser("extract")
extract_parser.add_argument("--pdf-dir", required=True, type=Path)
extract_parser.add_argument("--output", required=True, type=Path)
```

## Lesson Learned
Modern frameworks aren't always better. Standard library solutions are often the right choice for straightforward needs.

