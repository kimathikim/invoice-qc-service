# Frontend State Management: React Hooks vs Redux

## Context
Building a React frontend for invoice validation console. Need to manage:
- Invoice list
- Filter state
- Search query
- Pagination
- Loading states

## AI Initial Suggestion
Use Redux or Zustand for state management:
- Centralized state
- Predictable updates
- Time-travel debugging
- Industry standard

## Problems

1. **Over-Engineering**: Too complex for this simple app
2. **Bundle Size**: Adds significant JavaScript bundle size
3. **Learning Curve**: More concepts to understand
4. **Boilerplate**: More code to write and maintain

## Requirements Analysis

- Single page application
- No complex state interactions
- No need for time-travel debugging
- No shared state across multiple components
- Simple CRUD operations

## Solution: React Hooks

```typescript
// Simple state management with hooks
const [invoices, setInvoices] = useState<InvoiceRecord[]>([]);
const [filterStatus, setFilterStatus] = useState<ValidationStatus | 'ALL'>('ALL');
const [searchQuery, setSearchQuery] = useState('');
const [currentPage, setCurrentPage] = useState(1);

// Computed values with useMemo
const filteredInvoices = useMemo(() => {
    let filtered = invoices;
    if (filterStatus !== 'ALL') {
        filtered = filtered.filter(i => i.status === filterStatus);
    }
    if (searchQuery.trim()) {
        const query = searchQuery.toLowerCase().trim();
        filtered = filtered.filter(i =>
            (i.invoiceId?.toLowerCase().includes(query)) ||
            (i.vendorName?.toLowerCase().includes(query)) ||
            (i.fileName?.toLowerCase().includes(query))
        );
    }
    return filtered;
}, [invoices, filterStatus, searchQuery]);
```

## Benefits

1. **No Dependencies**: Uses built-in React features
2. **Smaller Bundle**: No additional libraries
3. **Simpler Code**: Easier to understand
4. **Sufficient**: Meets all requirements
5. **Maintainable**: Less code to maintain

## When Would Redux Make Sense?

- Multiple pages/routes
- Complex state interactions
- Shared state across many components
- Need for middleware (logging, persistence)
- Team already familiar with Redux

## Lesson Learned
Don't add complexity until you have a clear need for it. Built-in solutions are often sufficient.

