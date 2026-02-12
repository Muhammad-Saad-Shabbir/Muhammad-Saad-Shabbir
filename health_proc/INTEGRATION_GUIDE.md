# Phlebotomy Advanced Filters — Integration Guide

## Overview

This implementation adds five filter fields to the Phlebotomy screen in
GNU Health 4.2.0 / Tryton 6.0:

| Filter Field          | Context Key      | Match Type           |
|-----------------------|------------------|----------------------|
| Visit / Order No      | `visit_number`   | Partial (ilike)      |
| Sample ID / Lab ID    | `sample_id`      | Partial (ilike)      |
| Patient Name          | `patient_name`   | Partial (ilike)      |
| Test Name             | `test_name`      | Partial (ilike)      |
| Date Range            | `from_date`/`to_date` | Exact range     |
| Location              | `health_center`  | Exact (already existed) |

All filters work independently and in combination.

---

## Files Created

```
health_proc/
├── __init__.py                          # Pool registration (merge into existing)
├── phlebotomy_context.py                # PhlebotomyRequestContext model
├── phlebotomy_search_domain.py          # search_domain extension for filters
├── phlebotomy_actions.xml               # Action & view registration XML
└── view/
    └── phlebotomy_request_context_form.xml  # Context form layout
```

---

## Step-by-Step Integration

### 1. Register the New Model

In your **existing** `health_proc/__init__.py`, add the imports and
register calls:

```python
from . import phlebotomy_context
from . import phlebotomy_search_domain

# Inside register():
Pool.register(
    # ... your existing models ...
    phlebotomy_context.PhlebotomyRequestContext,
    phlebotomy_search_domain.GnuHealthPatientLabTestPhlebotomy,
    module='health_proc', type_='model')
```

### 2. Add XML to tryton.cfg

In `health_proc/tryton.cfg`, add the new XML file under `[xml]`:

```cfg
[xml]
    ... existing xml files ...
    phlebotomy_actions.xml
```

### 3. Copy the View File

Ensure `view/phlebotomy_request_context_form.xml` is placed inside
`health_proc/view/`.

### 4. Merge or Replace the search_domain

If your existing `GnuHealthPatientLabTest` already has a `search_domain`
method (as shown in the reference code), you have two options:

**Option A — Use the mixin (recommended)**

The `phlebotomy_search_domain.py` file extends `GnuHealthPatientLabTest`
via `PoolMeta`.  Its `search_domain` calls `super()`, so it chains
correctly with the base class.  Just register it and it works.

**Option B — Inline into existing class**

Copy the filter blocks from `phlebotomy_search_domain.py` directly into
your existing `search_domain` method on `GnuHealthPatientLabTest`,
*before* the `super()` call.

### 5. Wire the Action

If you already have an `act_window` for the Phlebotomy screen, add the
`context_model` field to it:

```xml
<field name="context_model">gnuhealth.phlebotomy.request.context</field>
```

Otherwise, use the full `phlebotomy_actions.xml` provided.  Update the
`ref=` attributes for tree/form views to match your existing view IDs.

### 6. Update the Database

```bash
trytond-admin -d <your_database> -u health_proc
```

---

## How It Works

### Architecture

```
┌─────────────────────────────────────────────────────┐
│                 Phlebotomy Screen                    │
│                                                     │
│  ┌───────────────────────────────────────────────┐  │
│  │  PhlebotomyRequestContext (context_model)      │  │
│  │  ┌──────────┐ ┌──────────┐ ┌───────────────┐ │  │
│  │  │From Date │ │ To Date  │ │  Location     │ │  │
│  │  └──────────┘ └──────────┘ └───────────────┘ │  │
│  │  ┌──────────┐ ┌──────────┐ ┌───────────────┐ │  │
│  │  │Visit No  │ │Sample ID │ │ Patient Name  │ │  │
│  │  └──────────┘ └──────────┘ └───────────────┘ │  │
│  │  ┌──────────────────────────────────────────┐ │  │
│  │  │ Test Name                                │ │  │
│  │  └──────────────────────────────────────────┘ │  │
│  └───────────────────────────────────────────────┘  │
│                                                     │
│  ┌───────────────────────────────────────────────┐  │
│  │  Lab Test Request List (tree view)            │  │
│  │  Filtered by context values via search_domain │  │
│  └───────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

1. **Tryton's `context_model`** mechanism renders the context form at the
   top of the list view.  Field values are injected into
   `Transaction().context`.

2. **`search_domain`** on `GnuHealthPatientLabTest` reads those context
   values and appends domain clauses.  The list view updates without a
   full page reload — Tryton re-queries whenever the context changes.

3. **Partial matching** uses `ilike` (case-insensitive LIKE), so typing
   `"ahm"` matches `"Ahmad"`, `"Mohammed Ahmad"`, etc.

4. **Default behavior**: `from_date` and `to_date` default to today;
   `health_center` defaults to the user's primary facility.  Text fields
   default to empty (no filter).

### Filter Combination Logic

All filters are **ANDed** together.  Within a single filter that searches
multiple columns (e.g., patient name searches `name`, `lastname`,
`person_names.given`, `person_names.family`), the sub-clauses are **ORed**.

Example: Entering `patient_name="Khan"` and `test_name="CBC"` produces:

```
AND(
    OR(name ilike '%Khan%', lastname ilike '%Khan%', ...),
    OR(test.name ilike '%CBC%', test.code ilike '%CBC%'),
)
```

---

## Acceptance Criteria Mapping

| Criterion | Implementation |
|-----------|---------------|
| Filters for Visit/Order No, Sample ID, Patient Name, Test Name, Date Range | All fields present in `PhlebotomyRequestContext` |
| One or multiple fields simultaneously | AND combination in `search_domain` |
| Results update without screen refresh | Tryton `context_model` auto-refreshes |
| Partial search terms match | `ilike '%...%'` on all text filters |
| Default view shows pending entries | `domain=[('state','=','draft')]` on action |
| Works across user roles | `health_center` restricted by user permissions |
| Applies to single tests, panels, all sample types | Filters on `gnuhealth.patient.lab.test` which covers all |
| Does not impact sample status or workflow | Read-only context; no writes |
