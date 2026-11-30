## RTDS extract date ranges

CSV1 Attendance represents the reporting month.

CSV2 Prescription is extracted using a two-month window comprising the reporting month and preceding month, in accordance with the local RTDS work instruction. This supports capture of prescription and plan information associated with treatment extending into the reporting month.

Minimum and maximum activity dates are displayed as diagnostic evidence, including the weekday, but are not treated as definitive proof of the report parameters entered in ARIA.

### Loader behaviour

The input loader:

- discovers CSV1 Attendance and CSV2 Prescription using distinctive schema columns rather than filenames;
- requires exactly one CSV1 and one CSV2 extract;
- preserves source fields as strings unless explicit type conversion is required;
- explicitly parses RTDS activity timestamps using `YYYY-MM-DD HH:MM:SS`;
- rejects populated activity timestamps that cannot be parsed;
- reports row counts and minimum/maximum activity timestamps for operator review;
- treats date coverage as diagnostic information rather than a hard validation of ARIA report parameters.
