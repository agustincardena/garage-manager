# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
versions follow [Semantic Versioning](https://semver.org/).

## [1.0.0] - Unreleased

First public release.

### Features

- **Workshop:** work orders from intake to completion or cancellation, walk-in
  orders without an appointment, history, and corrections of completed orders.
- **Agenda:** monthly calendar, a configurable number of cars per time slot,
  sending appointments to the workshop and marking the ones not attended.
- **Clients and vehicles:** editing from the agenda, unique plates, and search
  that ignores accents and case.
- **Reports:** income, expenses and profit by month, quarter and year, with a
  chart and the entries behind each total.
- **English and Spanish**, including dates, amounts, calendars and dialog buttons.
- **Data safety:** automatic daily backup, versioned database upgrades and a log
  file for unexpected errors.

### Upgrading from a development version

- The database is upgraded to version 5 on the first start. Older versions of the
  app cannot open it afterwards.
- Orders created from an appointment no longer repeat its date and time in the
  notes. They are shown as the scheduled date instead.
