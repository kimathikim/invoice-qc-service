# Error Formatting: From Generic to Granular

## Context
Pydantic validation errors needed to be formatted according to specification:
- `missing_field: <field_name>`
- `format_invalid: <field_name> - <message>`
- `business_rule_failed: <rule_name>`

## AI Initial Suggestion
Collapse all Pydantic errors into a single generic message:
```python
except ValidationError as e:
    errors = [f"parse_error: {str(e)}"]
```

## Problems

1. **Lost Granularity**: Couldn't tell which specific fields were missing
2. **Poor Debugging**: Hard to identify what needed to be fixed
3. **Didn't Match Spec**: Required format was field-level, not generic
4. **User Experience**: Users couldn't see all issues at once

## Iteration Process

### Attempt 1: Generic Error
```python
errors = [f"parse_error: {str(e)}"]
# Output: "parse_error: 5 validation errors for Invoice..."
```

### Attempt 2: Count Only
```python
errors = [f"parse_error: {len(e.errors())} validation errors"]
# Still not helpful
```

### Final Solution: Field-Level Parsing
```python
except ValidationError as e:
    field_errors: list[str] = []
    for error in e.errors():
        field_path = ".".join(str(loc) for loc in error.get("loc", []))
        error_type = error.get("type", "validation_error")
        error_msg = error.get("msg", "Validation failed")

        if error_type == "missing":
            field_errors.append(f"missing_field: {field_path}")
        elif field_path:
            field_errors.append(f"format_invalid: {field_path} - {error_msg}")
        else:
            field_errors.append(f"parse_error: {error_msg}")
```

## Result
Now each field error is listed individually:
```
missing_field: invoice_number
missing_field: invoice_date
format_invalid: due_date - invalid date format
```

## Lesson Learned
Always validate AI suggestions against actual requirements. Generic solutions often miss the mark when specific formats are needed.

