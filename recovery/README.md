# Recovery records for removed catalogue rows

One JSON per row that was removed from `public.books` and is not (yet) restored. Each
record holds every column the row had, labelled:

- **ORIGINAL** - captured before the removal, or derived from evidence that predates it.
- **VERIFIED** - measured now from the object itself (file size, HTTP 200).
- **DERIVED** - recomputed from a constant or a rule the importer uses, confirmed against
  sibling rows from the same batch.

Why here: this repository is private, and the shelf exclusion in `scripts/drop_list.txt`
is the only mechanism that keeps a row off the site. A record in the database would be
readable through the public REST API, whose key ships in the site's own JavaScript - so a
row that must stay unseen should not exist in that table at all.

Restoring a row from one of these records is a deliberate, coordinated action: it is an
INSERT into `public.books` and it is visible to anyone who can read that table.
