# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.15.0] - 2026-12-11

### Added
- **B10 REEV (range extender) support** — the maintenance model resolver now tells a B10 REEV from a B10 BEV with the same heuristics as the C10 (allocation code, fuel-heating ability, car type), plus a new signal for both models: the cached status reporting a positive fuel/combined range. A REEV B10 resolves to the new `B10_REEV` model key (official packs keep their exact match, so a B10 BEV never pulls engine items); a B10 without any hint stays `B10` as before. The Maintenance tab shows a *BEV / REEV* switch for the B10 (persisted per VIN as `b10_variant_<vin>`), and `GET /api/vehicles/{vin}/maintenance/model` now applies the saved override and returns `base_model`. The factory schedule comes from the new `official-b10_reev` pack of the community maintenance repository.
- **Range-extender ranges** — the status API exposes `battery.expected_fuel_mileage` / `expected_combined_mileage` and `driving.max_fuel_range` / `max_combined_range` (from `leapmotor-api`, `null` on BEV cars). The dashboard shows *Fuel Range* and *Combined Range* cards (with the max range) and the Details tab the max ranges, only when the car reports them; Home Assistant gets *Fuel Range* and *Combined Range* sensors (discovered only once the car reports them) and the values in the JSON state; the Telegram `/status` adds fuel and combined range lines.
- **Registration date for maintenance** — the Maintenance *Overview* hero card has a *Registered* date field, the start point for the time-based intervals (months) of services never logged yet, so the first service of e.g. the wiper blades or the 12 V battery check shows up in *Coming up* too. It is stored per vehicle in the `registration_date_{vin}` app setting (no schema change); new endpoint `PUT /api/vehicles/{vin}/maintenance/registration-date` (rejects malformed and future dates) and `registration_date` in `/maintenance/overview`. Once a service is logged, its own date is used.

### Fixed
- **Maintenance "Coming up" always empty on a vehicle with no logged services** — an item never logged had no due point, so no alert was ever computed, however close the odometer was to the first interval. Never-logged km-based items now start from an implicit baseline of km 0 (first due at `interval_km`: due soon within 2,000 km, overdue once passed), and log or edit a service to replace it with the real one. Time-only items need the registration date above.

## [0.14.0] - 2026-11-27

### Added
- **Charging providers: import the cost of public charges** — connect the accounts of the e-mobility service providers (eMSP, *charging providers* in the UI) you pay public charges with, in *Settings → Charging Providers*: [EVDC](https://evdc.network) for now, several accounts at once (also of the same provider), each with e-mail and password plus the two-factor code when enabled. LeapConnect imports the public charges they billed: kWh measured by the charger, cost in euro (also for sessions paid with EVDC tokens) and fees (time, parking, overstay surcharge) as extra costs. *Import from charging providers* in the Charging tab asks which account to use when more than one is connected (or all of them), previews the month's billed sessions matched with the session list — what would change, and what's kept because it was entered by hand — and imports the chosen ones; billed sessions the vehicle history doesn't show (e.g. car offline) can be created from the billed data. A billed session is linked to a charge of the car only when it overlaps it in time **and** fits it: a charger more than 500 m from where the car charged, or a billed energy that doesn't fit the one the car measured, makes the match *uncertain* (the account may have paid for another vehicle's charge), and one billed session is linked to one session only, across vehicles and accounts. An automatic import per account (on by default, can be turned off) runs once a day and for a few hours after each public charge ends, linking the plausible matches only; uncertain ones are left for the import dialog, unticked and with the reason. The session dialog's *Charging provider* section finds the billed session of the charge on every connected account and links it on confirmation (any other one around it can be picked instead), and *Unlink* takes the session back to the measured energy and tier price, without the automatic import linking it again. A linked session shows its provider and account, the PDF receipt and the **charging point used** — name, operator, address, power, plugs, live status and current price — with its pin (and details) on the session map next to where the car charged. Imported sessions get the *Public DC* or *Public AC* tier of the charge (as the car saw it, else from the charger's power type), a provider badge, and keep their billed energy and cost on the automatic recalculations (*Recalculate* is disabled: import again to refresh them); the billed fees are read-only extras, and values entered by hand still win. Read-only access through [`evdc-network-api`](https://github.com/markoceri/evdc-network-api): the password is never stored — a device key is added to the account (the phone's keeps working) and revoked on disconnect; key and tokens are encrypted at rest. New `charging_provider_accounts` and `charging_stations` tables; new `external_source` / `external_id` / `provider_account_id` / `evse_id` / `auto_link_disabled` / `latitude` / `longitude` on session records and `source` on extras (migration `0017`, with the self-healing fallback); new endpoints `/api/charging/providers` (`/{id}`, `/pending/{id}/verify`), `/api/vehicles/{vin}/charging-costs/import/{preview,apply}`, `/api/vehicles/{vin}/charging-costs/link` (`/candidates`), `/api/vehicles/{vin}/charging-costs/{id}/link` (unlink) and `/api/vehicles/{vin}/charging-costs/{id}/receipt`.
- **Public charge in progress** — while the car charges on a session of a connected charging provider, the dashboard's charging widget and the open session's dialog show the charging point (name, power, address), the applied tariff, the cost so far (tariff × the energy the car took) and the amount held as pre-authorisation; a provider session that doesn't fit the car's charge (charger far from the car) is flagged as maybe another vehicle's. The billed session is linked when the provider bills it, as before. Where the station sends it (every few minutes), the charger's **live reading** is shown too — energy delivered (what gets billed, compared with what the battery took), power and current — and the cost so far is estimated on it; the live connection (socket.io, new dependency `python-socketio` through `evdc-network-api[live]`) is opened only while a session in progress is being followed. New endpoint `/api/vehicles/{vin}/charging-costs/ongoing`.
- **Charging provider wallet and payments** — each connected account in *Settings → Charging Providers* shows its wallet balances (tokens also in euro, at the rate of the latest session paid with tokens) and can raise a **low balance alert** under an amount of your choice (new `charging_provider_low_balance` event, checked with the daily provider run, sent once per drop). The dialog of an imported session shows **what was actually paid** for it — the wallet movements of that session, refunds included, in euro — and whether it matches the bill, the bill without its fees, or neither. New `low_balance_threshold` / `low_balance_alerted` on provider accounts (self-healing columns); new endpoints `/api/charging/providers/{id}/wallets` and `/api/vehicles/{vin}/charging-costs/{id}/payments`; `PUT /api/charging/providers/{id}` takes `low_balance_threshold`.
- **Charging points and charge sites on the Zones map** — the *EV chargers* layer has its sources: OpenStreetMap and each connected charging provider (several accounts of one provider count once), whose charging points within a chosen range of the map centre (1, 2, 5 or 10 km, drawn on the map) are shown with their live status (marker colour), power, plugs and price, and refreshed as the map moves. A new *Where I charged* layer marks every place the selected vehicle charged (sessions within 100 m grouped), with the number of charges, the last one, energy and money spent there, and the charging points billed there. The position of each charge is now stored with its session (from the car's GPS, else from the charger), filled in for past sessions the first time the layer is shown. New endpoints `/api/charging/stations` (search), `/api/charging/stations/{provider}/{evse_id}` (details, live) and `/api/vehicles/{vin}/charge-sites`.
- **Charging cost as a price per kWh** — the session dialog's energy cost can be entered as a total or as a price per kWh (*€ total / €/kWh* selector), with the result shown live (e.g. *= €6.02 (14.0 kWh × €0.430)*, or the price per kWh of a total). A price per kWh is stored as such (`manual_price_kwh`), so the cost follows any later change of the energy, including the re-measure at the charge end and *Recalculate*.
- **Extra costs of a charging session** — on top of the energy, a session can get extra costs: session fee, idle fee after the charge, parking, per-minute charging fee, roaming surcharge, payment fee, discount, or a custom one. Each is a fixed amount (negative for a discount), a rate per minute or hour, per kWh, or a percentage of the energy cost. Time-based ones run from the charge start or end (plus an offset, e.g. a grace period) to the charge end, the unplug, the departure, or for a set duration, billed by the minute or per started unit, with an optional cap; unplug and departure come from the snapshots after the charge (as precise as the polling interval), and an extra still waiting for them is priced once they show up. Each extra can be left out of the charging cost (*Counts in the charging cost*, on by default). The dialog shows each amount live and the session total (energy + extras); the session list shows the total with a *+N* badge and a breakdown tooltip, the price per kWh becomes the effective one, and the KPI cards, monthly, per-location, daily and History tab totals include the extras (time-of-use bands keep the energy cost only), with an *Of which extras* card. Merging sessions keeps the extras of every part; deleting a merged session drops them, like its cost and notes. New `charging_session_extras` table (migration `0016`); the session cost endpoints take `manual_price_kwh` and `extras` and return them with `extras_total` and `total_cost`, and the session list adds `unplug_ts` / `departure_ts`.

### Changed
- **Multi-architecture Docker image** ([#43](https://github.com/markoceri/leapconnect/pull/43), thanks @ngehrsitz) — the published image now also targets `linux/arm64` (built with QEMU), so it runs natively on arm64 hosts such as a Raspberry Pi; the frontend build stage runs on the build platform to keep the build fast.

### Fixed
- **DC charges classified as Public AC / billed at the AC tier** — the DC fast charge was detected from `charge_state == 2`, but that value means *charge finished*: during a charge the car always reports `1`, so a 40 kW charge at a CCS charger was tier *Public AC*, and the charger's own power type was overruled by the "vehicle wins" rule. A charge is now DC when the fast-charge gun signal (`dcInputFastCharge`) is on or, for older snapshots and cars that don't report it, the power exceeds 12 kW (AC can't deliver it); it is AC-confirmed only when the slow gun is seen, otherwise the charger's power type decides. The snapshots now store `dc_input_fast_charge` / `ac_input_slow_charge` (migration `0018`, with the self-healing fallback). Existing wrong sessions have to be set to *Public DC* by hand (the billed cost doesn't change).
- **Charging cost and energy entered by hand are saved and kept** ([#36](https://github.com/markoceri/leapconnect/pull/36), thanks @nofkclue) — the *Cost override* of the session dialog was never saved: the session was always priced with its tier, even when the real bill (e.g. a public charger with a session fee) was different. Cost and energy entered by hand are now saved and marked *manual* in the session list, and the automatic recalculations (charge end, *Calculate missing costs*) leave them alone; an empty field goes back to the automatic value, and a tier or energy change still re-prices a session whose cost is automatic. *Recalculate* still re-measures everything, after a confirmation when manual values would be replaced; merging sessions starts from measured values. Stored in the new `cost_manual` / `energy_manual` columns of `charging_session_costs` (migration `0015`); the API rejects negative costs and energy.
- **Trip summary energy shown in the right unit** ([#35](https://github.com/markoceri/leapconnect/pull/35), thanks @nofkclue) — the *Total energy* and *Regen energy* cards of the Trips tab got values in kWh but labelled them as Wh (e.g. 14 kWh shown as *14 Wh*); they now show kWh with one decimal.

## [0.13.0] - 2026-10-13

### Added
- **Software version and pending OTA update** — the *Details* tab gains a **Software** card with the installed version and its install date and, when Leapmotor offers one, the update waiting to be installed: version, download size and number of packages, with a dialog showing the release notes and the per-ECU packages (component, version, build date, size). A *Software update … available* pill on the *Dashboard* opens the card and can be hidden for that version; the *Firmware* dialog shows the pending version too. The cloud answers only the account that **owns** the car: for a shared account the card explains that the information isn't available. A version the cloud reports as `0.00.00` (seen on a T03) is shown as *Unknown*. The answer is cached for 6 hours per vehicle (the card's refresh button asks again); download links, hashes and signatures never leave the backend. New endpoint `GET /api/vehicles/{vin}/software` (`application/software_updates`), backed by leapmotor-api 0.6.0.
- **Download the pending OTA update** — the *Software* card gains a *Packages* button. In the update dialog's *Packages* tab, each package can be downloaded on its own, and *Download all* fetches the whole update as one ZIP (`Leapmotor-<model>-<version>.zip`, after a confirmation showing the size) with a `manifest.json` describing each package and the release notes. LeapConnect streams the files from Leapmotor's CDN without storing them, and single packages forward `Range`, so browsers can resume. Leapmotor serves the packages encrypted (`.encrypt`), so they are an archive copy and can't be installed; the cloud's md5/sha256 don't match the encrypted files and are left out. Links about to expire are fetched again first, and the signed links stay out of the responses and the logs: the query string httpx logs is redacted. Only the account that owns the car can download. New endpoints `GET /api/vehicles/{vin}/software/packages/{seq}/download` and `GET /api/vehicles/{vin}/software/download` (`infrastructure/ota_cdn`); the service worker lets both through to the backend.
- **"Software update available" notification** — new `software_update_available` event (Maintenance category, opt-in like every notification), sent once per version after a history poll, with the version, size and release notes; the last notified version is kept in the `software_update_notified:{vin}` setting.
- **Home Assistant software entity** — a read-only MQTT `update` entity (*Software*, diagnostic) with installed and latest version and a release summary. It is announced only for the account that owns the car, and there is no install command.
- **Release notes language** — new `language` preference (*Settings → Preferences*), set automatically from the browser on first load, choosing the language of the release notes in the app, on Telegram and in Home Assistant; English when Leapmotor doesn't provide it.

### Changed
- Requires leapmotor-api 0.6.0.

## [0.12.0] - 2026-10-10

### Added
- **Calculate missing charging costs in one click** — the Charging tab's session list gains a *Calculate missing costs (N)* button that costs every session of the displayed month that has no cost yet, instead of opening and saving each one. Stored sessions are re-measured and re-costed; sessions detected only from snapshots (charge start never seen, shown as "No tier") get their tier inferred from the charge location — DC fast charge → `public_dc`, else the tier of the zone they happened in. When the tier can't be inferred (outside every zone, no GPS fix) the dialog lets you pick a fallback tier or skip them (the default) for manual assignment; the zone is still recorded as the session's location, independently of the tier. An opt-in option also closes "orphan" sessions whose charge stop was missed (e.g. backend offline), taking the end time from the vehicle history. The dialog reports how many sessions were costed and why any were skipped. Backed by `POST /api/vehicles/{vin}/charging-costs/calculate-missing` (`application/charging_costs`).
- **Automatic month-end charging cost calculation** — from the 2nd of each month (one day of grace so a charge running across midnight can finish) the scheduler costs the previous month's sessions that have no cost, for every vehicle, without opening the Charging tab. Sessions are taken from the same server-side list the Charging tab shows (see *Changed*), in the user's time zone; tiers are inferred from the charge location as in the manual action, orphan sessions are closed from the vehicle history, and sessions whose tier can't be inferred are skipped. Runs once per month (tracked in the `charging_costs_last_auto_month` setting) and catches up on the first poll after downtime; the month is only marked done when every vehicle succeeded. Can be turned off in *Settings → Energy & Charging Costs* (`auto_calculate_monthly_costs` preference, on by default).
- **"Monthly charging costs incomplete" notification** — new `charging_costs_incomplete` event (Charging category, opt-in like every notification) sent when the month-end run leaves sessions without a cost, listing each one with the reason (tier not inferable, energy not measurable, still open); it is also recorded in the event history. Scheduled events go through a new `NotificationDispatcher.dispatch_custom` method, usable for any event that isn't raised by a vehicle status transition.
- **Low disk space alert** — a new **System** card in *Settings → General* (below *Database*) shows the free space of the disk(s) holding the database (`DB_PATH`) and the data directory (`DATA_DIR`) and sets two global thresholds: minimum free GB (default 1) and minimum free percentage (default 10); `0` disables one, both `0` turn the alert off. A `DiskSpaceMonitor` (`application/system_health`, rules in `domain/system`, probe in `infrastructure/system`) checks every 15 minutes and raises the `disk_space_low` event when either threshold is crossed — on the first low reading, then every 24 h while space stays low, re-armed once it recovers; saving the thresholds re-checks immediately. The event belongs to a new **System** notification category (Settings and Telegram bot), kept apart from vehicle events: each channel only chooses whether to receive it (opt-in, subject to mute like every notification). When DB and data dir sit on different disks, the fullest one is reported. New endpoints `GET`/`PUT /api/system/disk-space`; app-level events are sent via a new `NotificationDispatcher.dispatch_system`.
- **Choose the map provider** — a new **Map** card in *Settings → General* picks the tile provider used by every map (location, destination, zones, trips, history): **OpenStreetMap** (default, no key), **CARTO**, **MapTiler** and **Stadia Maps** with your own API key, **Esri satellite** imagery, or a **custom** XYZ URL (e.g. a self-hosted tile server, with an optional dark-style URL). Keys are stored per provider so switching back and forth keeps them, and a live preview shows the saved choice. Providers without a dark style are shown inverted in the dark theme. Map tiles are now handled in one place (`frontend/src/utils/mapTiles.js`), with the provider attribution shown on the maps as the tile licences require. New endpoints `GET`/`PUT /api/map-tiles` (`domain/styling/map_tiles`).
- **Delete a charging session** — the *Edit session cost* dialog gains a **Delete** action for stored sessions, to remove duplicate or wrong records from the interface (`DELETE /api/vehicles/{vin}/charging-costs/{id}`). A session still visible in the vehicle history stays listed, back without a cost.
- **Time zone preference** — calendar months of the Charging tab and of the month-end cost calculation now follow a `timezone` preference (IANA name, e.g. `Europe/Rome`), set automatically from the browser on first load and editable in *Settings → Energy & Charging Costs*; the month-end notification lists session times in it too. Unset means UTC. The `tzdata` package is now a dependency, so time zones work in slim containers without system zone data.
- **Merge charging sessions** — a charge interrupted and resumed in place (plug out/in at a faulty charger, or a T03 unlocked mid-charge, which stops charging until it's locked again) used to show up as several sessions. The Charging tab's new *Merge sessions* mode picks a range — click the first and the last session; every session in between is included and marked *Included*; to merge across months, pick one session, change month and pick the other — and a review dialog shows the sessions involved, their charging runs on a timeline and, for every pause, its duration and the checks: no longer than the chosen maximum pause (120 min by default, settable in the dialog), same odometer and same place. The merge is refused when a session is in progress, the vehicle moved or changed zone, or a pause is too long; the tier is proposed when the sessions share one and chosen in the dialog when they differ. A session that can't take part (in progress, no charging data in the history, or a possible duplicate) is highlighted in the dialog with the reason, and a duplicate can be deleted from there. The merged session keeps the earliest record (note included), its energy is the sum of the runs and its cost is computed run by run, so the pauses aren't billed at the time-of-use band they fall in. Merged sessions show a *layers ×N* badge; deleting one splits it back into its runs. New endpoints `POST /api/vehicles/{vin}/charging-costs/merge/preview` and `…/merge`.
- **Possible duplicate charging sessions flagged** — a record with no charging data of its own that starts inside another session's window (the ones created at a UTC month start for a charge already running, issue #31) shows a *Possible duplicate* badge; the edit dialog explains which session already counts the charge and suggests deleting it. Such records are skipped by *Calculate missing costs* and by the month-end calculation, so they are never priced. The sessions list exposes it as `duplicate_of_id`/`duplicate_of_start_ts`/`duplicate_of_end_ts`.
- **Estimated battery health (SOH)** ([#30](https://github.com/markoceri/leapconnect/issues/30)) — no Leapmotor cloud API exposes the pack State of Health, so it is now estimated from the remaining energy the BMS reports at a **full charge** (SOC 100%), which follows the pack's real capacity (only full-charge readings are comparable, since the energy/SOC ratio drifts by ~3% across the SOC range). Each day contributes its highest reading at 100%, smoothed with a rolling median over the last 7 full-charge days to filter out cold-pack readings; the SOH is that capacity against a reference: the peak smoothed capacity observed (i.e. relative to when LeapConnect started recording, not to the factory capacity) or a value you enter per vehicle (10–200 kWh). At least 3 days with a charge to 100% are needed. The *Dashboard* gains a **Battery Health** KPI card next to the battery percentage (SOH colour-coded, full-charge capacity as subtitle, refreshed when a charge ends) that opens the *Details* tab's new **Battery Health (estimated)** card, with the percentage, the full-charge capacity, a trend chart and the reference field; Home Assistant gets two new MQTT sensors, *Battery Health (estimated)* (%) and *Battery Capacity (estimated)* (kWh). New endpoints `GET /api/vehicles/{vin}/battery/health` and `PUT …/battery/health/reference` (`null` reverts to the observed reference); rules in `domain/telemetry/battery_health`, use case in `application/battery_health`.
- **Charging session details** — the Charging tab's session list gains a **Battery** column with the state of charge at the start and end of each session (e.g. `23% → 80%`). The row's edit button now opens a **Charging Detail** dialog in the style of the trip detail: KPI cards (time, duration, energy, SOC, SOC added, peak and average power, cost, price per kWh, AC/DC), a map pinning where the car charged with an *Open in Google Maps* link, and the session's edit form and actions below. The sessions list (`GET /api/vehicles/{vin}/charging-sessions`) now also returns `latitude`/`longitude` (the session's last GPS fix) and `is_dc`.
- **Energy distribution for any period** — the *Energy distribution* donut in *History → Cloud* (driving / A/C / other, from the Leapmotor cloud) gains a period selector: *Last week* (the previous behaviour), *Last 30 days*, *This month*, *Last month*, *This year* or a *Custom* range of days. Days are taken in the `timezone` preference; windows are limited to 366 days. New endpoint `GET /api/vehicles/{vin}/consumption/breakdown?from_date=&to_date=` (window rules in `domain/telemetry/cloud_stats`).
- **Daily distance and energy from the cloud** — *History → Cloud* gains a **Daily distance / energy** card: a bar chart of the kilometres driven or the energy used each day (toggle *Distance* / *Energy*) over the last 7 or 30 days, this month or last month, with tiles for the period's distance and energy and the car's lifetime distance, lifetime energy (standby included) and days since delivery. The cloud's daily energy is approximate (often rounded to whole kWh), which the card states; the lifetime energy is the precise figure. New endpoint `GET /api/vehicles/{vin}/mileage/daily?from_date=&to_date=`, days in the `timezone` preference.
- **Accept shared cars from LeapConnect** — when an owner shares a car with your Leapmotor account from the official app, the car stays out of the vehicle list until the invitation is accepted, and so far that could only be done in the official app. *Settings → Account* gains a **Shared Cars** card listing the pending invitations (car, owner, share date and expiry) with *Accept* and *Reject* (rejection asks for confirmation); an accepted car joins the vehicle list, the scheduler and ABRP right away. New endpoints `GET /api/share-invitations` and `POST /api/share-invitations/{vin}/accept` / `…/reject` (`application/car_sharing`).
- **GPS hemisphere memory kept across restarts** — the coordinate sign the Leapmotor library remembers per vehicle (so West/South cars on B10/C10 don't jump to the wrong hemisphere) is now saved in the `hemisphere_guard_state` setting after every history poll and on shutdown, and restored on connect. Before, the first polls after a backend restart could place the car in the wrong hemisphere again (`application/hemisphere_memory`).

### Changed
- **Edit session dialog merged into the session details** — tier, zone, energy (with *Recalculate*), cost override, note and *Delete* now live in the *Charging Detail* dialog instead of a separate *Edit session cost* dialog. *Recalculate* keeps the dialog open and refreshes its values instead of closing it.
- **One session list for the Charging tab and the month-end calculation** — the tab no longer detects sessions in the browser: the new `GET /api/vehicles/{vin}/charging-sessions?year=&month=` returns the month's sessions, detected from the full (not downsampled) vehicle history and paired with the cost records, and the month-end job builds its selection from the same function (`list_month_sessions` in `application/charging_costs`, rules in `domain/charging/sessions`). The two can no longer disagree on which sessions a month has.
- **Charge-location resolution shared between live and bulk costing** — the zone/tier precedence used at charge start is extracted into a pure `resolve_charge_location` (`domain/charging/location`), now used by both the scheduler and the bulk calculation so they can't diverge. Live sessions keep the `home_grid` default when no tier can be inferred.

### Fixed
- **leapmotor-api upgraded to 0.4.0** (from 0.3.2), bringing these fixes:
  - **A/C off works on T03 and B10/C10** — *AC off* (app, Telegram `/ac_off`, Home Assistant switch) now really turns the climate off; before, the cloud accepted the command but the B10 only switched the HVAC to AUTO and the T03 ignored it.
  - **No more hemisphere jumps** — on signal-based vehicles (B10/C10), cars West of Greenwich or South of the Equator no longer jump to the wrong hemisphere between polls: the library remembers the last trusted sign per vehicle for as long as the backend runs.
  - **B05 vehicle status** — the status is now read correctly on the B05, which shares the C10 endpoint.
  - **Consumption breakdown DTO** — uses the library's new `ConsumptionBreakdown` name; the old `ConsumptionLastWeekBreakdown` is still accepted as an alias.
- **One overnight charge recorded as two sessions** ([#31](https://github.com/markoceri/leapconnect/issues/31)) — the Charging tab detected sessions from the snapshots of the displayed month, fetched by UTC date: a charge already running at midnight UTC on the 1st (e.g. a charge started at 00:46 Italian time, 22:46 UTC of the previous day) looked like a new session starting at the first snapshot of the month, got its own cost record and the same energy was counted twice. Sessions are now computed once, server-side, from a history window one day wider than the month on each side, so a charge across midnight is seen whole and belongs to the month it started in (in the user's time zone). Duplicate records already created are flagged as *Possible duplicate* (see *Added*) and can be removed with the new *Delete* action.
- **Charge start reported again after an unknown reading** — when a poll returned a partial status with no charging state, the transition detector stored "unknown" as the previous value, so the next normal reading fired a new `charge_start` (opening a duplicate charging session and sending a duplicate notification). Unknown readings now keep the last known value for every watched field, so a real change across them is still reported.
- **Time-of-use bands matched against UTC instead of local time** — session times are stored in UTC but band schedules are local wall-clock hours, so in Italy every session was priced one or two hours off (e.g. a charge at 23:30 fell in the 21:30 band) and DST changes were ignored. Bands are now matched in the `timezone` preference, following DST. Costs already computed are not changed automatically: use *Recalculate* on a session to re-price it.
- **History tab days were UTC days** — the selected day/range and "today" were read by the backend as UTC days (in Italy a day ran from 02:00 to 01:59 of the next day) and the daily summaries were grouped by UTC date. The history API now reads `from_date`/`to_date` and `days=1` as calendar days in the `timezone` preference, and `/history/daily` groups by local day.
- **History tab charging sessions and cost** — the tab ran its own session detection on downsampled snapshots, and its *Cost* card summed the cost of **every** session ever recorded rather than those of the displayed period. Sessions, their count and cost now come from the same backend list as the Charging tab (`/charging-sessions` now also takes `from_date`/`to_date`), limited to the displayed days.
- **Charging run paired with the wrong record** — when two records started within 2 minutes of a detected charge (e.g. quick plug out/in), the run went to the first one found instead of the closest, leaving the other record without data. Runs now go to the record starting closest to them.
- **Trips with thousands of km and 0 kWh** ([#33](https://github.com/markoceri/leapconnect/issues/33)) — the vehicle occasionally reports a partial status where odometer, SOC, energy and GPS come back as 0/empty; when such a reading fell at the start or end of a trip, the trip distance became the whole odometer (e.g. 3105 km in 17 minutes) and inflated every total. Trip boundaries now use the first/last *valid* odometer, energy, SOC and GPS readings of the trip, the trip GPS trace skips 0,0 points, and the daily summary ignores zeroed odometer readings. Existing trips are corrected automatically, since they are recomputed from the history.
- **Zeroed readings from partial status payloads treated as real values** — the same partial payloads (odometer 0, often with SOC, energy and GPS also 0) were stored in the history, published to Home Assistant (an odometer dropping to 0 breaks its long-term statistics), sent to ABRP as `odometer: 0` and could trigger false "battery low" notifications. Every status fetched from the API now goes through `sanitize_vehicle_status` (`application/status_sanitizer`), which turns these zeros into "unknown": the odometer when ≤ 0; SOC only when the odometer is also 0, since 0% alone may be a genuinely empty battery; available energy when 0; GPS when exactly 0,0.
- **Maps show "API KEY REQUIRED" instead of the map** ([#34](https://github.com/markoceri/leapconnect/issues/34)) — CARTO basemaps now require an API key and serve a watermark tile to key-less requests, which blanked every map (zones included). Maps now default to OpenStreetMap; CARTO is still available with your own key from *Settings → General → Map*.
- **Telegram notifications silently dropped when a value contained `<` or `&`** — messages are sent with `parse_mode=HTML`, but the values filled into the templates (vehicle name, zone name, thresholds…) were not escaped, so e.g. a zone called `A&B` made Telegram reject the message with *can't parse entities* and nothing was delivered (the *test* button included). Template values are now HTML-escaped; templates keep their intentional markup (e.g. the map link).
- **Decimal values in notification event settings** — numeric event options (e.g. tire pressure) now accept decimals without the browser flagging them invalid.

## [0.11.1] - 2026-06-26

### Added
- **Recalculate a charging session's energy & cost** — the *Edit session cost* dialog in the Charging tab gains a *Recalculate* action that re-measures the total energy from the recorded snapshots and recomputes the cost at the tier's current price (TOU-aware). This fixes sessions whose cost was first computed mid-charge, before the full energy and final pricing were known. Backed by a shared `recalculate_session` helper (`application/settings_store`) now used by both the manual action — `POST /api/vehicles/{vin}/charging-costs/{id}/recalculate` — and the auto-finalize on charge stop, so both paths produce identical results.
- **Assign or reassign a charging session's zone** — the *Edit session cost* dialog now has a **Zone** selector to set or clear the zone a session is attributed to (used by the "Charging by location" analytics), choosing from the vehicle's zones. The zone is stored as a name snapshot, so deleting a zone leaves past sessions attributed to it untouched.
- **"Car colour" theme — a third theme alongside Dark and Light** — the whole interface can be rebuilt around one of the vehicle's factory exterior colours, selectable in *Settings*. Per-model palettes (T03, B10, C10) are stored **per VIN**, so the theme follows the active vehicle; brightness, saturation and the accent colour are derived from the paint at runtime. Colour can also be **detected automatically** (from the cloud-reported colour, or sampled from the car image) via a new `domain/styling`/`theme_detection` backend and an `/api/vehicles/{vin}/palette|color|color/detect` router — opt in during initial setup or in *Settings*.

### Fixed
- **Home Assistant MQTT bridge stopped publishing after hours and never recovered** — once the broker connection dropped (broker restart, network blip, NAT idle timeout) the bridge could go silent permanently, so Home Assistant entities stopped updating and went stale/unavailable. The root cause was a shared stop flag that, once set by a settings change, stayed set and made the very next reconnect attempt exit the connection loop for good; publish failures were also swallowed at `DEBUG`, hiding the problem. The reconnection logic now uses task cancellation instead of the shared flag (with a cancellable back-off between attempts), publish errors are logged and flag the connection as dropped to trigger a prompt reconnect, and discovery configs are re-published on every reconnect so entities are recreated even after a broker/HA restart. Added a bridge availability topic with an MQTT Last Will (`<topic_prefix>/bridge/state` → `online`/`offline`), wired into every discovery config, so Home Assistant now correctly shows the entities as unavailable while the bridge is offline and live again on reconnect.
- **Charging price tiers not appearing for fresh installs** (#27) — when `Base.metadata.create_all` pre-creates the `charging_price_tiers` and `charging_time_bands` tables, Alembic is stamped to head without running migration 0007's `upgrade()` function, leaving both tables empty and the Settings UI with no tier input fields. Added a self-healing fallback in the startup migration that idempotently seeds the four default tiers (`home_grid`, `home_solar`, `public_ac`, `public_dc`) and the three default Italian ARERA time-of-use bands when the tables are empty.

## [0.11.0] - 2026-06-22

### Added
- **Zones — a first-class bounded context with its own top-level tab** — geofences are promoted out of *Settings → Notifications* into a dedicated **Zones** tab built around a full-bleed map:
  - Draw **circular or polygonal** zones; reshape an existing zone's geometry directly on the map (geoman.io vertex editing, shown on demand rather than via a persistent toolbar).
  - Toggle **OpenStreetMap POI overlays** (EV chargers, parking, shopping, fuel/service areas) for the current viewport to help place zones.
  - **All registered vehicles are shown on the map** as photo markers (real car image, name and model in the popup), with map controls to fit all vehicles or locate the browser's device. Each zone in the list reports **which vehicles are currently inside it**.
  - New layers: `domain/zones` (pure `Zone` model + geometry + `detect_transitions`), `application/zones` (`ZoneTracker`, consumed by the notification dispatcher), an `infrastructure` repository, and an `/api/zones` CRUD router (OpenAPI tag `zones`).
- **Charging-tier auto-selection by zone** — a zone can declare a charging tier; when an **AC** charge starts inside it, the session is billed at that tier. Precedence: DC fast charge → `public_dc`; else a matching zone's tier; else `home_grid`.
- **Zone dwell & absence alerts** — each zone can set a per-zone "alert if inside longer than" and "alert if away longer than" threshold (minutes; 0 = off). New `zone_dwell` / `zone_absence` notification events fire once per stay and are recorded in history. Backed by entry/exit timers in `ZoneTracker.due_alerts` and migration `0013` (with a self-healing fallback).
- **Zone presence surfacing + Home Assistant** — `GET /api/zones/presence` exposes which zones each vehicle is currently inside; the vehicle selector shows an "at <zone>" badge. The MQTT/Home Assistant bridge publishes a per-vehicle **Current Zone** sensor (zone name, or "Away") with discovery.
- **Charging-by-zone analytics** — each charging session is tagged with the zone it started in (`zone_name`, via migration `0014` + self-healing); the Charging tab shows the zone per session and a **"Charging by location"** energy/cost summary.

### Changed
- **BREAKING: the geofence API moved to the zones context** — `/api/notifications/geofences*` is replaced by `/api/zones*` (the bundled Vue frontend is migrated in the same release). The `geofences` DB table is kept (no data migration) and gains a `charging_tier_id` column via migration `0012` with a self-healing fallback; the `geofence_enter`/`geofence_exit` event types are unchanged — only their UI labels are reworded to "Zone entered"/"Zone left".
- **Updated leapmotor-api to v0.3.2**: fixes the GPS hemisphere sign loss on B10/C10 (#21) and the charge-limit/schedule reset bug (#18)

### Fixed
- **Home Assistant `Location` device tracker was stuck on "home"** (#16) — the MQTT discovery config forced the state via a `value_template` (`'home' if value_json.latitude`), so the tracker reported *home* whenever GPS coordinates were present, regardless of the actual position. The `state_topic`/`value_template` are dropped; with only the GPS attributes (`json_attributes_topic` + `source_type=gps`) Home Assistant now resolves the home/not_home/zone state from the published latitude/longitude. The discovery config is retained, so existing installs pick up the corrected entity on the next publish.
- **History → Cloud consumption ranking gauge always showed 0%** (#22) — the *"Energy consumption per 100 km — last 6 weeks"* gauge read `rankResult.result`, which is only an API status code (0 = OK), instead of the actual percentile in the `rankResult.rank` string (e.g. `"85%"`). The gauge, badge and label now derive from the parsed `rank` value.
- **History day navigation fetched the wrong day in positive-UTC timezones** (#23) — the day-stepper built the `from_date`/`to_date` query from `Date.toISOString()`, which is UTC, while the visible label used the local date; at UTC+ offsets (e.g. Italy) the request asked for the previous day, so the loaded data lagged the label by one day until a refresh. Date ranges are now serialized from the local calendar date, and range requests carry a sequence guard so a slow response for a previous day can no longer overwrite a newer navigation.
- **Send-destination address is now optional** (#14) — non-ASCII street names (e.g. Polish addresses) could crash the T03 head-unit's navigator, while sending the full address otherwise did nothing. The address field is now optional in the UI (send is enabled with just latitude/longitude), and when it is omitted the backend sends a plain-ASCII `"<lat>, <lon>"` coordinate label as both `address` and `addressname` so the head unit always receives a parseable, special-character-free target.
- **Vehicles in the Western hemisphere (e.g. Portugal, UK) were shown in Italy on the map** (#21) — on B10/C10 vehicles, the cloud's primary GPS signals carry longitude/latitude as absolute values, dropping the West/South sign; LeapConnect rendered this unsigned value as-is. Upgraded `leapmotor-api` to 0.3.2, which now prefers the signed GPS signals and falls back to the absolute-value ones only when the signed pair is absent.
- **Setting a charge limit also reset the scheduled charging start time to 00:00** (#18) — for a charge plan that only sets a start time (no end time/recharge cycles), the cloud omits those fields from its response; `leapmotor-api`'s previous read-modify-write logic treated their absence as "no schedule configured" and overwrote `starttime`/`chargeEnable` with defaults when only the charge limit was meant to change. Upgraded `leapmotor-api` to 0.3.2, which now preserves every field already present in the response and only changes the requested charge limit.

## [0.10.0] - 2026-06-13

### Changed
- **BREAKING: API endpoints renamed in place**:
  - Local auth is session-style: `POST /api/auth/login` → `POST /api/auth/session`, `POST /api/auth/logout` → `DELETE /api/auth/session`
  - Cloud connection: `POST /api/login` → `POST /api/cloud/session`, `POST /api/reconnect` → `PUT /api/cloud/session`, `POST /api/disconnect` → `DELETE /api/cloud/session`, `GET /api/status` → `GET /api/cloud/status`
  - Vehicle PIN: `POST /api/set-pin` and `GET/PUT /api/vehicle-pin` merged into `GET/PUT /api/cloud/pin`; the unused `POST /api/logout` was deleted
  - Charging: `/api/charging-tiers` → `/api/charging/tiers`, `/api/charging-tiers/time-bands` → `/api/charging/time-bands`; the misleading `/api/vehicles/{vin}/charge-stats/cloud` (it serves *local* history) → `/api/vehicles/{vin}/charging/stats/daily`, `/charge-stats/year` → `/charging/stats/yearly`
  - Telegram administration: `/api/notifications/channels/telegram/users*` → `/api/telegram/users*`, `.../telegram/link-token` → `/api/telegram/link-token`
  - Location tracking is a REST resource: `POST /api/tracking/{vin}/start` → `POST /api/vehicles/{vin}/tracking`, `POST /api/tracking/{vin}/stop` → `DELETE /api/vehicles/{vin}/tracking`, `GET /api/tracking/{vin}` → `GET /api/vehicles/{vin}/tracking`
- **OpenAPI tags per router** — `/docs` is now grouped by bounded context (identity, cloud-connection, vehicles, history, commands, trips, charging, maintenance, notifications, system).
- **BREAKING: one generic vehicle-command endpoint** — the ~50 per-command routes (three different naming styles: `/ac` + `/ac-off`, `/sentry-mode/on|off`, `/battery-preheat` + `/battery-preheat-off`, …) are replaced by `POST /api/vehicles/{vin}/commands/{command}` with kebab-case command names and an optional JSON body validated per command (e.g. `charge-limit` enforces 20–100). A single command registry in the application layer is now shared by REST, Telegram bot and MQTT bridge (previously three drifting maps). Vehicle rights are not yet enforced on REST (pass-through, as before).
  - New `GET /api/vehicles/{vin}/commands` lists every command with an `available` flag based on the vehicle's rights/abilities, so the UI can also surface unsupported commands on request.
  - Cloud schedules are proper REST resources now: `PUT` (was `POST`) on `/api/vehicles/{vin}/charge-schedule`, `/ac-schedule` and `/fota/schedule`.
- **BREAKING: trip payload typos fixed** — the misspelled cloud-compat field names in `/api/vehicles/{vin}/trips` and `/trips/totals` are gone: `eneryConsume` → `energyConsumed`, `recoveryEnery` → `energyRecovered`, `accumulated_enery_consume` → `accumulated_energy_consumed`, `total_enery`/`totalenery` → `total_energy`, `total_milage`/`totalmileage` → `total_mileage`, `totalrecoveryenery` → `total_energy_recovered`, `maxspeed` → `max_speed`, `ustime` → `total_hours`.
- **Backend restructured into a hexagonal architecture** — the code moved from a monolithic `main.py` into the `leapconnect/` package, split into `domain` (pure business logic), `application` (use cases and ports), `infrastructure` (SQLite, MQTT, Telegram, ABRP adapters) and `api` (FastAPI routers per bounded context) layers, wired together by the `leapconnect/container.py` composition root. This is a passive refactoring: URL paths and behavior are unchanged, and the layering rules are enforced by a dedicated architecture test suite. See `docs/ARCHITECTURE.md` for the overview.
- **New entry points** — the ASGI app is now `leapconnect.api.app:app` (uvicorn target, Docker CMD) and the password-reset CLI is `python -m leapconnect --reset-password <pw>`.

- **SQLite adapter split per bounded context** — the monolithic 1.9k-line `sqlite_adapter.py` is now a thin facade composing one repository class per context (telemetry, settings, account, notifications, charging, maintenance), with ORM tables and the startup migration logic in dedicated modules. No behavior change.
- **Notification dispatcher split into policy modules** — the monolithic dispatcher is now an orchestrator plus dedicated modules: detection policies (movement alert, unlocked timeout, SOC thresholds with 0%-glitch filter, charge interrupted, range low, tire pressure, geofence watcher), location tracking, and Telegram user-administration messages. Each policy is now covered by unit tests. No behavior change.
- **API routers use FastAPI dependency injection** — endpoints receive the repository, cloud client, vehicle and composition root via `Depends` providers in `api/deps.py` instead of importing the `container` singleton, making them overridable in tests. URL paths, status codes and behavior unchanged (route parity re-verified).

### Fixed
- **Background tasks can no longer be garbage-collected mid-flight** — fire-and-forget jobs (snapshot saves, MQTT publishes, notification sends, MQTT command handlers) now go through a `spawn()` helper that keeps a strong reference until completion.
- **Deprecated `datetime.utcnow()`/`utcfromtimestamp()` removed** — replaced with timezone-aware equivalents (stored values remain naive UTC for database compatibility).
- Removed 12 redundant per-endpoint `LeapmotorApiError → 502` handlers (the global exception handler returns the same response and also logs the failure), and the composition root now uses a public setter for the MQTT polling interval instead of poking a private attribute.

- **Environment configuration via pydantic-settings** — `DATA_DIR`, `DB_PATH`, `HOST`, `PORT` and the new `CORS_ORIGINS` (comma-separated or JSON list; previously hardcoded to the Vue dev server) are parsed by a typed `AppSettings` class in `leapconnect/config.py`.
- **BREAKING: the database-path env var was renamed `HISTORY_DB_PATH` → `DB_PATH`** (the old name predates the `history.db` → `leapconnect.db` rename and the DB now holds far more than history). There is no fallback: deployments setting `HISTORY_DB_PATH` must update it to `DB_PATH`, otherwise the app starts on the default database path.

### Removed
- **Old top-level modules** — `main.py`, `models.py`, `schemas.py`, `services/*` and `persistence/*` have been deleted; all imports go through `leapconnect.*`.

### Security
- **Secrets are encrypted at rest** — the Leapmotor account password (and p12 password), MQTT broker password, ABRP token, vehicle operation PIN and Telegram bot token are now stored encrypted (Fernet/AES) instead of plaintext in SQLite. The key is auto-generated with `0600` permissions next to the database (the `DATA_DIR` volume in Docker). Existing plaintext values keep working and are transparently re-encrypted the next time they are saved — no migration step. The local dashboard login password remains a one-way PBKDF2 hash (it is only ever verified, never recovered).
- **Dashboard sessions survive restarts** — session tokens are persisted in SQLite (SHA-256 hashes only, never the raw token) and restored at startup, so updating or restarting the container no longer logs every client out. Logout still revokes the session server-side; expired rows are purged automatically.
- **WebSocket auth is cookie-only** — the unused `?token=` query-string fallback on `/ws/vehicle/{vin}` and `/ws/logs` was removed (query strings end up in access logs).
- **Login attempts are now rate-limited** — after 5 failed local-login attempts the client IP is locked out for 30 seconds, doubling with each further failure up to 15 minutes (`429` with a `Retry-After` header). A successful login clears the counter.
- **Vehicle PIN is now write-only** — `GET`/`PUT /api/vehicle-pin` no longer return the saved PIN, only a `has_pin` flag; the Settings UI shows a masked placeholder for a saved PIN instead of pre-filling the input with the plaintext value.

## [0.9.1] - 2026-06-11

### Added
- **Automatic certificate download** — one-click fetch of Leapmotor API mTLS certificates from GitHub:
  - New `POST /api/setup/certificates/fetch` endpoint downloads the latest `app_cert.pem` and `app_key.pem` directly from the [leapmotor-certs](https://github.com/markoceri/leapmotor-certs) GitHub release
  - **Certificate Setup screen**: new "Download from GitHub" banner with link to the certs repository, available when no certs are on disk
  - **Settings → Account → Certificates**: new "Download from GitHub" button next to "Update Certificates", with repo link always visible
  - Uses GitHub Releases API to automatically resolve the latest release tag and asset download URLs
- **Test Connection for Leapmotor credentials** — verify credentials before saving:
  - New `POST /api/setup/account/test` endpoint attempts a temporary connection without persisting credentials
  - **Account Setup screen**: "Test Connection" button next to "Save & Connect" with live feedback (success with vehicle count or error detail)
  - **Settings → Leapmotor Credentials modal**: "Test Connection" button alongside "Save & Reconnect"
- **Account security hint** in the setup wizard — amber info banner recommending a shared/secondary Leapmotor account to avoid session conflicts with the official app
- **Telegram Bot card in Services Setup** — dedicated card to configure Telegram notifications and bot commands during first-time setup:
  - Bot Token and Chat ID fields with Test Connection button
  - Bot commands toggle (enable/disable `/status`, `/lock`, `/climate`, etc.)
  - Notifications toggle to enable/disable alerts through the channel (enabled by default)
  - Channel is automatically created on save
- **Theme toggle in setup wizard** — dark/light theme switcher available on all setup screens
- **Database size display** — view the current SQLite database size from the Settings page:
  - New `GET /api/system/database-size` endpoint returning size in bytes and human-readable format (KB/MB/GB)
  - Dedicated **Database** card in **Settings → General** showing current size with a Refresh button
- **Polygon geofences** — geofence zones can now be either a circle or a free-form polygon:
  - New **Shape** selector (Circle / Polygon) in the geofence editor; polygons are drawn directly on the map (click to add vertices, double-click to finish, drag vertices to adjust) via leaflet-geoman
  - Geofence model/API extended with `shape_type` and `points` (`[[lat, lon], ...]`); polygon center is derived from the vertices
  - Containment detection uses a ray-casting point-in-polygon test for polygon zones, haversine radius for circles
  - DB migration `0011` adds `shape_type` and `points_json` columns to the `geofences` table, with a startup self-healing fallback that adds the columns idempotently if the create_all + stamp-to-head path skipped the ALTER (which otherwise left the DB marked up-to-date but missing the columns, crashing geofence reads)
- **Installable as a PWA** — the web app can now be installed as a standalone app (desktop "Install app" / mobile "Add to Home Screen"):
  - Web App Manifest (`manifest.webmanifest`) with app name, theme/background colors and dedicated icons (192px, 512px, plus a maskable 512px and an Apple touch icon), generated via `vite-plugin-pwa`
  - Service worker (`autoUpdate`) that precaches the built app shell for faster loads and offline availability of the UI; API requests and WebSocket traffic always go to the network
  - `start_url` and `scope` are **relative**, so installation/loading also works when the app is served under a dynamic prefix such as a **Home Assistant ingress** path

### Changed
- **Geofences moved to Settings → General** (above Energy & Charging Costs) into a dedicated section; **Notifications** now only covers channels, events and location tracking
- **Services Setup defaults**: Data Recording interval changed from 15 min to 1 min; Home Assistant MQTT polling interval changed from 60 sec to 10 sec
- **Database renamed** from `history.db` to `leapconnect.db` — all references updated across the codebase (default path, Docker, Alembic). Existing `history.db` files are automatically migrated on startup via `os.rename`.

## [0.9.0] - 2026-06-07

### Added
- **New dedicated Charging tab** — full-page view with:
  - Session detection from vehicle snapshots (battery_is_charging transitions)
  - KPI cards: total energy, cost, home grid/solar/public breakdown
  - Energy per session bar chart (chronological)
  - Daily cost line chart
  - Energy by tier pie chart
  - Time-of-use bands energy distribution visualization
  - Monthly summary table
  - Editable session list with tier assignment (create/update cost records)
- **Multi-tier charging cost system** — configurable price tiers for home grid, home solar, public AC, and public DC charging:
  - New Settings card "Energy & Charging Costs" in General section
  - Solar panels toggle (enables/disables home solar tier)
  - Home pricing mode: flat rate or time-of-use bands (e.g. Italian ARERA bands F1/F2/F3)
  - Configurable time-of-use bands with day/time schedule and per-band pricing
- **Automatic tier detection on charge events** — the scheduler detects AC/DC charging and assigns the appropriate cost tier when a session starts/stops
- **Dashboard active tier indicator** — shows the current charging tier badge in the charging widget during active sessions
- **Dashboard charge-start toast** — notification when charging begins with tier info
- **Database migration 0007**: added `charging_price_tiers`, `charging_time_bands`, `charging_session_costs` tables with default Italian ARERA time-of-use schedule
- **New API endpoints**:
  - `GET /api/charging-tiers` — full tier and band configuration
  - `PUT /api/charging-tiers/{tier_id}` — update a tier's price/label/enabled state
  - `GET/POST/PUT/DELETE /api/charging-tiers/time-bands[/{band_id}]` — CRUD for time-of-use bands
  - `GET/POST/PUT/DELETE /api/vehicles/{vin}/charging-costs[/{cost_id}]` — CRUD for session cost records
- **Trip management** — new dedicated Trips tab with driving records and statistics:
  - Chronological trip list grouped by day with distance, energy use, regen energy, and consumption summary
  - Trip detail modal with GPS trace map, speed chart, and per-trip stats such as duration, max speed, SOC, and outside temperature
  - Monthly totals and navigation for reviewing trips by period
- **Trip comparison** — compare driving records side-by-side to analyze efficiency, performance, and conditions:
  - **Manual compare**: select any two trips from the trip list (even across different months) and compare them in a split-panel view with metric-by-metric deltas and insight cards
  - **Similar trips suggestions**: from any trip detail, find trips with similar route (start/end proximity), time-of-day, and distance; grouped by month with a composite similarity score and breakdown (route 40%, time 35%, distance 25%)
  - **Scoped search**: suggestions first search within the trip's own month, then offer to extend across all available data on demand
  - **Comparison insights**: efficiency analysis (kWh/100km, regen), performance metrics (distance, duration, avg speed), conditions (outside temperature), and a combined ranking with score explanation
  - **Backend similarity engine**: haversine-based route matching, circular 24h time-of-day scoring, distance tolerance gating (±40%), and fuzzy gpskey fallback for downsampled trip boundaries
  - **New API endpoint**: `GET /api/vehicles/{vin}/trips/similar` with configurable date range and result limit
- **Vehicle Maintenance & Health** — full-service tracker with model-aware schedules, community intervention library, service logging, and proactive reminders:
  - **Maintenance tab** in the main navigation (Wrench icon) with a segmented control: **Overview** | **Interventions**
  - **Overview**: static base vehicle image, hero status, KPI dashboard (overdue/upcoming counters, next action card, model badge), "Coming up" shortlist of overdue + due-soon interventions (≤ 2,000 km or ≤ 60 days), recent service records, and quick service logging
  - **Interventions library**: full plan table (edit / log / remove, with source badges), plus:
    - **Local** custom interventions — add your own, export as a shareable pack JSON, import from a file or raw URL
    - **Remote** community repositories: add a GitHub repo, browse its maintenance packs, and explicitly import items into your plan with collision handling (update / keep both / skip)
    - Official community repository ([leapconnect-maintenance-packs](https://github.com/markoceri/leapconnect-maintenance-packs)) pre-configured by default with factory schedules as versioned JSON packs, auto-registered on first use and hidden from the user repo list
  - **Model-aware maintenance rules** — schedules automatically loaded per vehicle model:
    - T03: 21 factory-specified service items extracted from the user manual (brakes, tires, drivetrain, climate, battery, body, electrical)
    - B10: 13 items (medium-confidence, inferred from manual text)
    - C10 BEV: 13 items
    - C10 REEV (hybrid): 17 items including engine-specific services (oil, air filter, spark plugs, fuel filter)
    - **C10 variant auto-detection**: heuristic based on allocation_code, fuel-heating ability, car_type string; manual fallback with persisted per-VIN override
  - **Service logging** — record completed interventions with date, mileage, cost, provider, and notes:
    - Auto-updates the plan item's `last_done` fields on log
    - Deleting a record recalculates `last_done` from the latest remaining record (or clears it)
  - **Overdue/upcoming computation** — per-item status based on km thresholds and time elapsed; configurable trigger mode (km-only, time-only, either, or both); server-computed alerts honouring each item's `trigger_mode`
  - Plan items track their `source` (`catalog` / `repo` / `local`)
  - Inline editing: interval, trigger mode, priority, last-done km, enabled/disabled toggle; Log Service modal with date picker, mileage field, cost, provider, notes; "Use current" button to fetch live odometer; delete confirmation modal
  - **Notification events** extended:
    - `maintenance_upcoming` — service due soon (configurable warning days)
    - `maintenance_overdue` — service past due date/mileage
    - `maintenance_critical` — urgent overdue items
    - Message templates with service label, remaining/overdue days, vehicle name
  - **Database migrations**:
    - **0009**: added `maintenance_plan_items` and `maintenance_records` tables with indexes and unique constraint
    - **0010**: added `maintenance_repos` and `maintenance_packs` tables; added `source` / `source_ref` columns to `maintenance_plan_items`
  - **API endpoints**:
    - `GET /api/vehicles/{vin}/maintenance/model` — resolve vehicle model and variant
    - `POST /api/vehicles/{vin}/maintenance/model` — override C10 variant (bev/reev)
    - `GET /api/vehicles/{vin}/maintenance/rules` — get maintenance rules for resolved model
    - `GET /api/vehicles/{vin}/maintenance/plan` — get (auto-generated on first access) service plan
    - `PUT /api/vehicles/{vin}/maintenance/plan/{service_type}` — edit a plan item
    - `POST /api/vehicles/{vin}/maintenance/plan` — create a custom local intervention
    - `DELETE /api/vehicles/{vin}/maintenance/plan/{service_type}` — remove an item from the plan
    - `POST /api/vehicles/{vin}/maintenance/plan/import` — explicit import with conflict strategy
    - `GET /api/vehicles/{vin}/maintenance/export` — download local items as a shareable pack
    - `GET /api/vehicles/{vin}/maintenance/library` — aggregated catalog + local + community packs with `in_plan` flags
    - `GET /api/vehicles/{vin}/maintenance/records` — list service records
    - `POST /api/vehicles/{vin}/maintenance/records` — log a completed service
    - `DELETE /api/vehicles/{vin}/maintenance/records/{record_id}` — delete a record (with plan recalculation)
    - `GET /api/vehicles/{vin}/maintenance/overview` — full dashboard with counts, plan, records, next action, current km, and `due_soon` shortlist
    - `GET /api/vehicles/{vin}/maintenance/current-mileage` — fetch live odometer from vehicle API
    - `GET/POST/DELETE /api/maintenance/repos`, `POST /api/maintenance/repos/{id}/refresh`, `GET /api/maintenance/repos/{id}/packs`
    - `POST /api/maintenance/packs/import` (repo+slug / raw URL / inline) and `POST /api/maintenance/upload` (file)

### Changed
- **Navigation menu refactor**:
  - **Desktop**: the icon-only sidebar can now be expanded/collapsed via an always-visible toggle. Collapsed by default (icons only), expands to show page titles; the state is remembered across sessions
  - **Mobile**: the bottom bar no longer crams in every tab — it now shows the 4 primary sections (Dashboard, Charging, Trips, Maintenance) plus a **"More"** button that opens a bottom sheet with the remaining sections (Details, History, Messages, Settings). New sections added in the future fall under "More" automatically. Unread badge now surfaces on "More" and on the Messages row inside the sheet
  - Tabs reordered by usage hierarchy (Dashboard, Charging, Trips, Maintenance first)
- **Settings layout**: energy/charging preferences moved from "Preferences" card to dedicated "Energy & Charging Costs" card
- **Preferences API**: extended with `has_solar_panels` and `home_pricing_mode` fields
- **History tab**: removed tier-specific KPIs (moved to dedicated Charging tab)
- **Dynamic car image in notifications — selective defaults**: the dynamic vehicle image is now disabled by default for most notification events. It remains enabled by default only for the four key charging plug events: `charge_start`, `charge_stop`, `plugged_in`, `unplugged`. A per-event "Dynamic image" toggle in Settings → Notifications lets the user override each event individually.
- **Telegram bot `/status` command now sends dynamic car image**: the `/status` command attaches the current vehicle state image as a photo with the text status as caption. Falls back gracefully to text-only if image composition fails.
- **Telegram bot `/status` command now shows doors, trunk, and windows**: the status overview always reports door state ("All closed" or which are open), trunk state ("Open"/"Closed"), and window state ("All closed" or open percentages like "Driver 50%").

### Fixed
- **False "SOC below threshold" notification on transient 0% glitches**: the notification dispatcher now ignores brief SOC=0 spikes (e.g. when unlocking after a long park). A 0% value must persist for at least 120 seconds or 6 consecutive samples before it is treated as a genuine low-battery condition and allowed to trigger `soc_threshold_low` alerts.
- **Regen energy always showing 0 in trips/details** — `battery_charging_power_kw`, `battery_discharge_power_kw`, and `vehicle_is_regening` were missing from the scheduler's history and transition poll snapshots, leaving `charging_power_kw` column always NULL in the database. The retrieval fallback in `sqlite_adapter` only computed charging power when `is_charging` was True (vehicle-level, always False during regen). Fixed by storing the battery power fields from `BatteryStatus.charging_power_kw` / `discharging_power_kw` in both poll methods, adding `vehicle_is_regening` to the history poll snapshot, and extending the retrieval fallback to also compute charging power when `is_regening` is True
- **False "Charging interrupted" notifications during regenerative braking**: `charge_interrupted` was being detected on every poll cycle when `is_charging=False` and SOC was below target, causing spam during driving. Fixed by (a) applying the same gun-sensor + `is_regening` guard already used for `charge_start`/`charge_stop`, and (b) only triggering on an actual charging→not-charging transition (stateful tracking), not on every cycle where the vehicle simply isn't charging.

## [0.8.2] - 2026-06-02

### Added
- **Login: show/hide password toggle** — the login page now includes an eye icon to reveal the password, helping users verify input of complex passwords with special characters
- **CLI: password reset command** — locked-out users can reset their LeapConnect password from CLI command (see [README.md](README.md#password-reset) for details)
- **Telegram Bot: multi-user access management** — the bot now supports multiple users with an approval workflow:
  - **Dashboard Web Approval**: users send `/start` to the bot and appear as "pending" in the Settings > Services > Telegram section; the admin approves or rejects from the web UI
  - **Deep Linking via Token**: the web UI generates a one-time `t.me/Bot?start=TOKEN` link (valid 10 minutes); the user clicks it and is auto-approved without manual intervention
  - **Admin inline notifications**: when a new user sends `/start`, all approved users receive an inline keyboard notification with ✅ Approve / ❌ Reject buttons directly in Telegram
  - **Status change notifications**: approved/rejected users receive a Telegram message; all admins are also notified of the outcome (with user name and username)
- **Telegram Users management UI** — new "Linked Users" section in the Telegram Bot card:
  - User list with status badges (pending/approved/rejected), username, and action buttons
  - Generate deep-link token with copy-to-clipboard functionality
  - Approve / Reject / Remove buttons per user
  - Auto-polling every 5 seconds for real-time updates
- **Database migration 0006**: added `telegram_users` and `telegram_link_tokens` tables for multi-user state persistence
- **New API endpoints**:
  - `GET /api/notifications/channels/telegram/users` — list Telegram users (optional `?status=` filter)
  - `PUT /api/notifications/channels/telegram/users/{chat_id}/approve` — approve a pending user
  - `PUT /api/notifications/channels/telegram/users/{chat_id}/reject` — reject a pending user
  - `DELETE /api/notifications/channels/telegram/users/{chat_id}` — remove a user
  - `POST /api/notifications/channels/telegram/link-token` — generate a deep-link token

### Changed
- **Telegram notifier: multi-user dispatch** — notifications are now sent to all approved users instead of a single configured `chat_id`
- **Bot silence for unapproved users** — the bot no longer responds to messages from users who haven't been approved, preventing information leakage
- **User profile auto-update** — approved users' username, first name, and last name are kept in sync from their Telegram messages

### Removed
- **Auto-seed of configured chat_id** — the first user is no longer auto-approved; all users must go through the approval flow (deep link or web approval)

## [0.8.1] - 2026-06-01

### Added
- **Telegram Bot: mute/unmute commands** — `/mute` (permanent), `/mute N` (for N minutes), `/unmute` to control notification delivery directly from the chat
- **Telegram Bot: notification settings menu** — `/notifications` command opens an interactive inline keyboard with:
  - Mute/unmute quick actions (permanent, 30 min, 1h, 8h)
  - Category submenus (Charging, Driving, Security, Maintenance)
  - Per-event toggle buttons (✅/❌) that persist to the database in real-time
- **History Events: notification event types** — the Events view in Data History now shows geofence enter/exit, security alerts (movement alert, unlocked timeout), maintenance alerts (tire pressure, low range), and tracking start/stop events
- **Backend: persist notification events** — custom-detected events from the notification dispatcher (geofence, movement, tire pressure, range low, unlocked timeout) and tracking start/stop are now saved to the `vehicle_events` table for historical analysis
- **New event dot colors** in History timeline: orange for geofence, cyan for tracking, red for maintenance

### Fixed
- **Charging notifications during regenerative braking** — `charge_start`/`charge_stop` notifications are now suppressed when the vehicle is not plugged in, preventing false alerts during regen braking
- **Geofence enter/exit notifications not firing** — added missing `status.location` fallback for GPS coordinate extraction in `_detect_custom_events`; vehicles that expose GPS via the `location` sub-object now correctly trigger geofence events

## [0.8.0] - 2026-05-30

### Added
- **Telegram Bot service** (`services/telegram_bot.py`): full interactive bot for controlling and querying the vehicle via Telegram commands. Features:
  - **20+ bot commands**: `/status`, `/location`, `/lock`, `/unlock`, `/trunk_open`, `/trunk_close`, `/find`, `/ac_on`, `/ac_off`, `/defrost`, `/windows_open`, `/windows_close`, `/charging_start`, `/charging_stop`, `/unlock_charger`, `/sunroof_open`, `/sunroof_close`, `/track`, `/track_stop`, `/commands`
  - **Permission enforcement**: commands respect the same rights + abilities model used by the frontend and MQTT HA — vehicles without specific hardware capabilities won't allow those commands
  - **Per-command PIN authentication**: every vehicle action command prompts for the operation PIN via Telegram; the PIN message is immediately deleted for security and the PIN is used only for that single command (never persisted from Telegram)
  - **Dynamic command menu**: `/commands` shows only the commands available for the current vehicle based on its permissions
  - **Location tracking**: `/track [N]` sends periodic GPS locations with a stop button; `/track_stop` cancels
  - **Rich status messages**: `/status` shows battery SOC, range, charging state, lock, climate, parking, odometer, tire pressures
- **Shared Telegram configuration** (`services/telegram_config.py`): `TelegramConfig` dataclass shared between the notifier and the bot service, holding `bot_token`, `chat_id`, and `bot_enabled`
- **Bot enable/disable toggle**: the Telegram bot commands can be independently enabled or disabled from the UI without affecting notifications; takes effect immediately (no restart required)
- **Frontend: Telegram Bot card in Services section**: dedicated configuration card with connection settings (Bot Token, Chat ID, Save, Test) and a Bot Commands subsection with enable/disable toggle and status indicator
- **Frontend: simplified Notifications channel view**: the Telegram channel in Notifications now shows only status, enable/disable toggle, and test button — configuration is managed from the Services section
- **Vehicle command permission checks** (`main.py`): centralized `_COMMAND_RIGHTS` mapping and `_vehicle_has_right()` function enforce rights + abilities before executing any vehicle command (used by both Telegram bot and future command sources). Commands without the required permission raise `PermissionError`.
- **Notification system with Telegram**: event-driven notifications dispatched via configurable channels. First implementation: Telegram Bot API with rich HTML messages and dynamic vehicle images.
  - **Abstract notifier architecture**: `BaseNotifier` interface (`services/notifiers/`) allows future extension to email, webhooks, push notifications, etc.
  - **Telegram notifier**: sends formatted messages via `sendMessage` (text) and `sendPhoto` (with composed vehicle image) using the existing `CarImagePackage` pipeline
  - **19 notification event types** across 4 categories:
    - *Charging*: charge start/stop, charge interrupted (SOC < target), SOC above/below threshold, plug/unplug
    - *Driving*: driving start, parked, ignition on/off
    - *Security*: locked/unlocked, movement alert (anti-theft with haversine distance), geofence enter/exit, unlocked timeout
    - *Maintenance*: tire pressure out of range, range below threshold
  - **Notification dispatcher** (`services/notification_dispatcher.py`): orchestrates the full pipeline — receives events from transition detection, checks user preferences, applies custom stateful logic (geofencing, SOC thresholds, unlock timeout, movement detection), composes messages from templates, and dispatches to notifiers with per-event cooldowns (5 min)
  - **Geofencing**: configurable geographic zones with haversine distance calculation; fires notifications on enter/exit based on user preference per zone
  - **Movement alert (anti-theft)**: detects vehicle displacement (>50m default) while parked with ignition off
  - **Configurable thresholds**: SOC high/low, tire pressure min/max, range threshold, unlock timeout — all per-event parameters adjustable from the UI
  - **Rich message templates**: each event type has an emoji-prefixed title + contextual body (SOC%, range, zone name, distance, etc.)
  - **Dynamic vehicle image in notifications**: photo-bearing events automatically compose and attach the current vehicle state image
- **Database migration 0005**: added `notification_channels`, `notification_preferences`, and `geofences` tables
- **Notification API endpoints**:
  - `GET/POST/PUT/DELETE /api/notifications/channels` — CRUD for notification channels
  - `POST /api/notifications/channels/{id}/test` — send test message
  - `GET/PUT /api/notifications/events` — list available events with status, bulk update preferences
  - `GET/POST/PUT/DELETE /api/notifications/geofences` — CRUD for geofences
- **Frontend: Notifications settings section** in Settings tab — new navigation pill with:
  - Telegram configuration card (bot token + chat ID, enable/disable, test button)
  - Events card with per-category toggle list and inline threshold configuration for configurable events
  - Geofences card with list of zones (enter/exit toggles) and form to add new zones (name, lat/lng, radius)
- **Scheduler integration**: notification dispatcher is called after each transition detection cycle, processing events in real-time alongside the existing event persistence
- **Transition detection & event tracking**: new fast-polling loop (default 10s, configurable 5–300s) that detects state transitions in real-time and persists them to a lightweight `vehicle_events` table. Captures:
  - Boolean transitions: regenerative braking start/stop, charging start/stop, plug/unplug, park/drive, lock/unlock, ignition on/off
  - Threshold transitions: speed crosses zero (moving start/stop), battery SOC changes ≥5%, charge state changes
  - On each transition: saves both a compact event row (for analytics/duration tracking) and a full vehicle snapshot (for complete telemetry at the moment of change)
  - Deduplication window (default 10s, configurable) prevents DB flooding during rapid oscillations
  - Runs independently of the WebSocket live refresh — captures events even when no UI is open
- **Database migration 0004**: added `vehicle_events` table (`id`, `vin`, `timestamp`, `event_type`, `field_name`, `old_value`, `new_value`) with indexes on vin, timestamp, and event_type
- **Events API endpoint**: `GET /api/vehicles/{vin}/events?days=30&event_type=regen_start` for querying recorded events
- **Scheduler settings extended**: new configuration fields `transition_detection_enabled`, `transition_poll_interval_seconds`, `transition_min_event_interval_seconds` — exposed via `PUT /api/scheduler` and persisted to DB
- **Frontend: Transition Detection settings card** in Services section — toggle, poll interval, and dedup interval controls
- **Frontend: Events timeline view** in History tab — new "Events" source toggle with filterable timeline showing color-coded events (regen=green, charge=blue, drive=orange, security=purple, SOC=pink), timestamps, and old→new value transitions
- **MQTT: expanded Home Assistant controls** — the MQTT integration now exposes nearly all vehicle commands available in the web UI, up from the previous 4 buttons (lock, unlock, trunk open, find). New entities include:
  - **20 button entities**: lock, unlock, trunk open/close, find, windows open/close, charging start/stop, battery preheat on/off, unlock charger, sunroof open/close, ON3 on/off, BLE key restart, hotspot, autopark, windshield defrost
  - **6 switch entities** (with state feedback): Air Conditioning, Sentry Mode, Steering Wheel Heat, Fuel Heating, Rearview Mirror Heat, Healthy Charging
  - **AC Temperature number entity**: slider control (16–32°C)
  - **Permission gating**: all MQTT entities are only registered if the vehicle has the corresponding right + hardware ability, matching the same permission logic used by the web UI. Vehicles with limited capabilities won't show unsupported controls in HA.
- **MQTT: cloud statistics sensors** — Leapmotor cloud consumption data is now published to Home Assistant via MQTT Discovery. New sensor entities: Consumption Rank (%), Consumption kWh/100km, Weekly Energy Total, Weekly Energy Driving, Weekly Energy A/C, Weekly Energy Other
- **New KPI: "Total charged"** — shows the combined energy from grid charging + regenerative braking
- **New KPI: "Charged (grid)"** — shows only the energy drawn from the electrical grid (used for cost calculation)
- **New KPI: "Regen energy"** — dedicated card showing energy recovered from regenerative braking (kWh), computed from valid positive energy deltas during non-charging segments (with zero-energy gap filtering)
- **History API: `from_date`/`to_date` parameters** — the `/api/vehicles/{vin}/history` endpoint now accepts optional `from_date` and `to_date` (YYYY-MM-DD) query params for fetching only a specific date range of snapshots, enabling much faster on-demand loading
- **History API: server-side downsampling (`max_points`)** — when a date range contains more snapshots than `max_points`, the server returns a downsampled subset that preserves state-transition boundaries (charge start/stop) for accurate KPIs while reducing payload size by 10–20×
- **Downsampling settings** — new configurable setting in Data Collection (Services tab): enable/disable downsampling and choose the max points limit (500–10,000). Saved in local DB and used automatically by the History tab

### Fixed
- **History page extremely slow to load**: the frontend was downloading **all** 35k+ snapshots on every page open (with `days=3650`). Now only today's snapshots + lightweight daily summaries are fetched on initial load; detailed snapshots for other date ranges are fetched on-demand when the user selects a period. This reduces the initial payload from ~15 MB to ~200 KB.
- **No feedback when selecting a date range**: pressing "Select" in the date picker modal gave no visual indication while data was loading. Added a loading spinner and "Loading..." text on the Select button, with the modal staying open until data is ready.
- **Charge limit error reporting**: setting the charge limit from the web UI or Home Assistant returned a plain-text "Internal Server Error" (not JSON), causing the frontend to show a confusing JSON parse error. The `/api/vehicles/{vin}/charge-limit` endpoint now catches `LeapmotorApiError` and returns a proper JSON 502 response with the actual error message. Also hardened the frontend `useApi` helper to gracefully handle non-JSON error responses.
- **Charge limit fails on vehicles without charge plan in status**: on some models (e.g. T03), `status.battery.charge_plan` is empty even when a schedule exists on the cloud. The library's `set_charge_limit()` relied on that field, failing with "Current charging plan is incomplete". Fixed in `leapmotor-api` v0.3.1: the method now retrieves the plan via the dedicated `get_charge_schedule()` API call and falls back to sensible defaults if no schedule exists.
- **Energy KPI calculation completely reworked**: the previous delta-by-delta algorithm was amplifying measurement noise from rapid transition polling (10s intervals), inflating "Energy used" by 5–10× (e.g. showing 47.6 kWh instead of the real 9.3 kWh). Replaced with a segment-based approach that splits snapshots into contiguous charging/non-charging periods and uses net energy change per segment, eliminating oscillation noise.
- **Cost calculation no longer includes regen energy**: charging cost now uses only grid-charged energy, not the total energy entering the battery (which previously included regenerative braking).

### Changed
- **Updated leapmotor-api to v0.3.1**: fixes `set_charge_limit()` for vehicles where the charge plan is not included in the vehicle status response
- The former single `Energy charged` KPI card in history tab is now split into `Total charged` and `Charged (grid)` for better clarity and accurate cost calculation
- `Regen efficiency` now uses the segment-based regen value for accuracy
- **Vehicle usage pie chart now shows percentages**: the "Parked vs In use" doughnut chart previously displayed raw snapshot counts; it now shows percentage values with labels like "Parked (85%)" and "In use (15%)"

## [0.7.3] - 2026-05-26

### Fixed
- Update proxy target from localhost to 127.0.0.1 to fix Docker Compose connectivity issues on some platforms (e.g. Windows 8.1) (fixes #4)
- **Geolocation no longer requested automatically**: the browser geolocation prompt was triggered immediately when opening the Details page or Destination Modal, causing an error on non-HTTPS connections. Now geolocation is only requested when the user clicks the "Locate" button (fixes #5)
- **Destination Modal: added Locate button**: new button on the map (top-left) to manually request the user's position, with loading animation and error toasts
- **MQTT state publishing fixed**: state payloads were never published to Home Assistant because some vehicle status fields (gear, climate mode, charge state, etc.) are returned as plain `int` by the API instead of enum objects. Accessing `.value` on them caused an `AttributeError` that was silently swallowed, preventing all sensor updates. Now uses a safe `_enum_val` helper. Also improved error isolation so discovery, state JSON, and individual sensors are published independently — a failure in one no longer blocks the others. Scheduler MQTT errors now log at WARNING level for visibility. (fixes #7)
- **MQTT dynamic car image auto-load**: the vehicle image package is now automatically downloaded on the first MQTT poll if not already cached, so the HA image entity works without requiring the frontend to be opened first.
- **History data recording fixed for some models (e.g. B10)**: the scheduler snapshot builder crashed on vehicles where `charge_state` is returned as a plain `int` instead of an enum (same `.value` bug as MQTT). Also added null-safety for `battery`, `driving`, `location`, and `climate` sub-objects which may be `None` on some models — previously any missing sub-object would crash the entire snapshot and no history was ever recorded. (fixes #8)

## [0.7.2] - 2026-05-19

### Fixed

- **Missing production dependency**: moved `httpx` from dev dependencies to main dependencies — required at runtime by the ABRP service

## [0.7.1] - 2026-05-16

### Fixed

- **Transient "Information verification failed" error handling**: after a token refresh or re-login, the Leapmotor API can return error code 39 for a few seconds. The vehicle cache now catches this transient error, performs a full re-login (clear auth + login, aligned with leapmotor-ha strategy), and retries once — instead of surfacing the error to the user.
- **Scheduler error logging reduced**: `LeapmotorApiError` in the history scheduler now logs at WARNING (one line) instead of ERROR with full traceback. Unexpected non-API exceptions still log at ERROR with traceback.

## [0.7.0] - 2026-05-16

### Added

- **ABRP integration**: new service to send live vehicle telemetry to [A Better Route Planner](https://abetterrouteplanner.com) for real-time route planning and car model calibration. Sends 20+ data fields (SOC, speed, location, power, temperatures, tire pressures, etc.) with adaptive frequency — every 10s while driving, 30s while charging, 5min while parked
- **ABRP settings UI**: new "ABRP" card in Settings → Services with enable/disable toggle, user token input (with show/hide), and send/error counters
- **ABRP in Services Setup wizard**: ABRP can now be configured during the initial setup flow alongside Data Recording and Home Assistant
- **ABRP status in user menu**: the top-right user menu now shows ABRP service status (Running/Stopped/Disabled) alongside Live Refresh and Home Assistant
- **33 new remote command endpoints**: battery preheat off, sentry mode on/off, start/stop charging, steering wheel heat on/off, fuel heating on/off, rearview mirror heat on/off, healthy charging on/off, ON3 on/off, BLE key restart, sunroof open/close, unlock charger, hotspot, autopark, seat heat, seat ventilation, speed limit, music control, video control, FOTA download/install/schedule, rear seats, prepare car, seat adjust, piloted parking
- **3 new data endpoints**: `GET /api/vehicles/{vin}/charging-history` (paginated charging session history), `GET /api/vehicles/{vin}/consumption/weekly-rank`, `GET /api/vehicles/{vin}/consumption/last-week`
- **Seat Control Modal**: new modal in Dashboard for controlling seat heating and ventilation — supports driver, passenger, rear-left, and rear-right positions with 4 levels (Off/Low/Med/High). Extended with Adjust tab (seat position forward/backward/up/down/recline) and Rear tab (fold/unfold/heat on/off for C16 rear seats)
- **Speed Limit Modal**: new modal to set vehicle speed limit (30–200 km/h slider)
- **Media Control Modal**: new modal for music and video playback (play/pause/next/previous) with music/video tab toggle
- **FOTA Modal**: new modal for firmware-over-the-air operations — download, install, and schedule with task ID input and datetime picker. Includes a safety warning banner
- **Close Trunk command**: added trunk/close button alongside existing trunk/open in Remote Controls
- **Autopark, Piloted Parking, Prepare Car commands**: added as simple action buttons in Vehicle Controls section
- **Full command coverage**: Dashboard now exposes all 51 vehicle command endpoints from the backend API
- **Charge Schedule Modal**: new modal in the Charging section to program the full battery charging schedule — enable/disable, SOC limit slider, start/end time pickers, day-of-week selector (Mon–Sun), repeat weekly toggle, and auto-recharge toggle. Pre-fills from the current charge plan on open. New backend endpoint `POST /api/vehicles/{vin}/charge-schedule` using `leapmotor-api`'s `set_charge_schedule()` method
- **Permission gating for new commands**: all new commands have proper `right` codes assigned — Speed Limit (510), Autopark (150), Piloted Parking (350), Prepare Car (360), Media (270), Firmware (390), Charge Schedule (340) — and are hidden/greyed out when the user lacks the corresponding right or the vehicle lacks the hardware ability
- **Battery preheat moved to Charging section**: battery-preheat and preheat-off buttons relocated from Remote/Vehicle Controls to the Charging section for better organization
- **Grouped Dashboard controls**: remote controls are now organized into 5 sections — Main, Charging, Comfort, Security, and Vehicle — instead of a single flat grid
- **Permission-based control visibility**: Dashboard controls are now filtered by vehicle abilities (hardware support) and user rights (account permissions). Each section shows only the commands the vehicle supports and the user is authorized to use; a per-section toggle button reveals hidden commands (displayed greyed out) with a count badge. The Charge Limit card is also hidden when the user lacks the corresponding right/ability.
- **Details: Charge Plan section**: displays charge limit, scheduled charge status, start/end times, cycles, and recharge flag
- **Details: Seat Comfort section**: shows driver/passenger seat heating and ventilation levels, steering wheel heat status and remaining minutes
- **Details: Security section**: shows security active status, sentry mode, left/right mirror heating, and roof opening
- **Details: expanded Climate info**: interior temperature, right-side temperature, recirculation mode, windshield defrost, rear window heating, climate mode, and AC operate mode
- **Details: expanded Battery info**: precise SoC, minimum battery temperature, healthy charge status, and charge completed flag
- **Details: expanded Driving info**: speed limit with active indicator, parking brake state, live remaining range
- **Details: Ignition ON2** added to Connectivity section
- **New MQTT fields**: seat comfort (6 fields), security (5 fields), additional battery/driving/climate/ignition fields published to Home Assistant
- **Database migration 0003**: added `is_regening` column to `vehicle_snapshots` table for tracking regenerative braking state in history
- **Vehicle Bar toggle**: the vehicle tabs bar below the navbar is now hidden by default when there is only one vehicle and shown when there are multiple vehicles. A toggle in the user menu (top-right) allows manually showing/hiding it. The preference is persisted in localStorage.

### Changed

- **Updated leapmotor-api to v0.3.0**: major library update with 30+ new remote commands, typed enums for permissions/gear/HVAC, new sub-objects (ChargePlan, SeatComfortStatus, SecurityStatus), and expanded vehicle status fields
- **schemas.py rewritten**: all enum fields (`rights`, `abilities`, `module_rights`, `gear_status`, `ac_cooling_and_heating`) now properly serialize enum values; charge plan fields relocated to `battery.charge_plan` sub-object; added `ChargePlanSchema`, `SeatComfortSchema`, and `SecuritySchema`
- **MQTT/HA integration updated**: fixed enum serialization for gear status and HVAC direction; charge plan fields read from new sub-object path; `is_charging` now uses the library's native property instead of a power-based workaround
- **Slow charging detection fixed**: `isSlowCharging` on the Dashboard now checks `charge_state_label === 'CHARGING' && !battery.dc_input_fast_charge` instead of the removed `AC_CONNECTED` label
- **ClimateRequest.windlevel** type changed from `str` to `int` to match the updated library

### Fixed

- **PIN "Remember for this session" now works**: checking the remember checkbox in the PIN dialog persists the PIN flag in `sessionStorage`, so it survives page refreshes. The flag is cleared on logout or new login.
- **PIN dialog hidden behind command modals**: the PIN dialog now renders above command modals (Windows, Sunshade, Climate, Seats) by using a higher z-index.

## [0.6.1] - 2026-05-07

### Changed

- **Updated leapmotor-api to v0.1.7**: adds support for retrieving vehicle status on the B10 model using the same method as the C10

## [0.6.0] - 2026-05-06

### Added

- **Log level control**: you can now change the logging verbosity for the app and the leapmotor-api library separately from Settings → Advanced, without restarting the application
- **Live log viewer**: a new real-time console output panel in Settings → Advanced lets you see application logs directly in the browser for easier troubleshooting. Disabled by default — enable it with a toggle when needed. Includes level filtering, text search, auto-scroll, and a live connection indicator

### Changed

- **Updated leapmotor-api to v0.1.6**

## [0.5.2] - 2026-05-05

### Added

- **Live Refresh**: new background task that automatically refreshes vehicle data at a configurable interval and pushes updates to all connected WebSocket clients — no manual refresh needed. Configurable in Settings → Services with start/stop toggle and interval selector (10–3600 seconds)
- Live Refresh is **active by default** at 30-second intervals for new installations
- Live Refresh status shown in the user menu dropdown (green dot + interval when running, grey dot + "Disabled" when off)
- `GET /api/live-refresh` and `PUT /api/live-refresh` endpoints to query and configure live refresh
- Live Refresh respects the API rate limit — uses the shared vehicle cache to avoid redundant requests

### Fixed

- **Docker build failure**: replaced `COPY --from=ghcr.io/astral-sh/uv:latest` (which required authentication) with a curl-based uv installation that works without registry access

## [0.5.1] - 2026-05-04

### Fixed

- **Messages and car image no longer crash the app**: previously, if your Leapmotor session expired or you skipped the certificate setup, opening the app would show repeated server errors (500). Now the app handles these situations gracefully and shows a clear error instead of breaking

## [0.5.0] - 2026-05-04

### Changed

- **History time filter redesigned**: replaced the period buttons (Today/7d/30d/90d) with a compact toolbar inspired by calendar apps — includes a calendar icon to open a date range picker, a label showing the selected date(s), a "Today" quick-jump pill, left/right arrows to navigate day-by-day, and a three-dot menu with CSV export
- **Date range picker**: the calendar popup now includes a "Last 12 months" preset alongside the existing quick filters (Today, Yesterday, This week/month/quarter/year, Last 7/30/90 days)
- **Removed table view toggle**: the History page now always shows charts (the chart/table switch has been removed)
- **Mobile layout**: title and description are left-aligned on mobile while the date toolbar stays centered
- **Navbar refactored**: the connection badge now shows a cloud icon with "CLOUD" / "OFFLINE" label always visible (including mobile). The refresh button and data freshness indicator are merged into a single color-coded pill. Notifications bell icon is standalone in the navbar. User avatar menu contains cloud disconnect/reconnect, Home Assistant status, and logout
- **User menu redesigned**: cleaner dropdown with improved spacing, backdrop blur, and visual hierarchy. Shows Home Assistant connection status (dot + Online/Offline/Disabled). Cloud disconnect/reconnect button explicitly labeled "Leapmotor Cloud" with confirmation dialog. Removed redundant cloud status (already in topbar badge)

### Added

- **Alembic database migrations**: added a proper migration system using Alembic. Migrations run automatically at startup (async-safe) and can also be managed via CLI (`alembic upgrade head`, `alembic history`). Existing databases are stamped at baseline and upgraded seamlessly
- **Faster History page**: the History tab now shows placeholder shapes while loading, displays summary cards first, and remembers previous data so revisiting the page feels instant
- **Smart API rate limiting**: all data requests to Leapmotor servers now go through a shared cache — no matter how many features need vehicle data (Home Assistant, history recording, dashboard), only one request is made within the configured time window. Configurable in Settings → Account with a dedicated "API Rate Limit" card (default: 10 seconds)
- **Data freshness indicator**: the top navigation bar now shows how old the displayed data is (e.g. "32s ago", "5m ago"), with color coding — green for fresh (< 2 min), yellow for stale (< 10 min), red for old data. Updates every 10 seconds
- **Real-time updates via WebSocket**: when the backend fetches fresh data from Leapmotor (via scheduler, MQTT polling, or any API call), it pushes the new vehicle status to the frontend instantly over a WebSocket connection — no manual refresh needed. The data age badge resets automatically on each push. Auto-reconnects if the connection drops
- **Cloud disconnect/reconnect**: new `POST /api/disconnect` endpoint allows disconnecting from Leapmotor Cloud without logging out — accessible from the user avatar menu with a confirmation prompt
- **Light theme**: full light mode with mint-green tinted palette inspired by the official Leapmotor app. Toggle in user menu and Settings → Preferences. Preference saved to database (default: dark)

### Fixed

- **Dynamic car image broken under HA Ingress**: the static image URL in `DynamicCarImage.vue` used an absolute path (`/api/vehicles/...`) which resolved against the Home Assistant host instead of going through the ingress proxy. Changed to a relative path (`./api/vehicles/...`) consistent with the charge frame fetch URLs
- **Power chart not displaying**: the Charging/Discharging power chart on the History page was always empty because power values were never persisted to the database. Added `charging_power_kw` and `discharge_power_kw` columns (via Alembic migration) so power data from the Leapmotor API is now saved. For historical data collected before this fix, power is derived from stored current × voltage values
- **Vampire drain chart**: added an explanatory message when no drain events are detected, instead of showing an empty chart. Explains that the battery SOC remained stable during parked sessions and describes the conditions needed to trigger the chart
- **Trip map replaced with Leaflet**: the lat/lon scatter chart is now a real interactive map (OpenStreetMap via Leaflet). Shows the route as a polyline color-coded by speed (green ≤40, orange 40–80, red >80 km/h), with Start/End markers and speed tooltips on each point. Supports dark/light tile layers based on theme, and a maximize button to expand the map to full width at 70vh height

## [0.4.1] - 2026-05-04

### Fixed

- **Reverse proxy / subpath support**: the app now works correctly behind Home Assistant Ingress or any reverse proxy that adds a path prefix — all asset and API paths are relative instead of absolute
- History page: period selector and chart/table toggle are now centered on mobile screens

## [0.4.0] - 2026-05-03

### Added

- **HTTPS support**: Docker Compose now serves the app over HTTPS (port 443) with automatic HTTP→HTTPS redirect
- Auto-generated self-signed TLS certificates: a one-shot init container creates certificates on first startup with all local IPs in the SAN, so the app is accessible via `https://<server-ip>` from any device on the network
- `generate-traefik-certs.sh` standalone script for manual certificate regeneration with support for extra IPs/hostnames as arguments
- Traefik dynamic TLS configuration (`traefik/dynamic.yml`)
- **Services setup wizard step**: after entering Leapmotor credentials, the initial setup now offers an optional step to configure Home Assistant (MQTT) and local data recording (history) before entering the app
- Users can enable/disable data recording and set the collection interval directly during first-time setup
- Users can enable Home Assistant, configure MQTT broker settings, and test the connection during first-time setup
- Both services can be skipped and configured later from Settings → Services
- **Home Assistant integration**: your vehicle data (battery, doors, climate, tires, location, and more) is now automatically shared with Home Assistant via MQTT, so you can see everything in your smart home dashboard
- In Settings → Services, you can enable Home Assistant, enter your MQTT broker details, and test the connection before saving
- All vehicle sensors appear in Home Assistant as ready-to-use entities: battery level, mileage, temperatures, tire pressures, door/window status, GPS position, live car image, and remote control buttons
- Vehicle data is sent to Home Assistant automatically every time the app collects new data
- **Separate polling timers**: history collection and Home Assistant updates now run on independent schedules — you can collect history every 15 minutes while pushing updates to HA every 30 seconds, for example
- The Home Assistant polling interval supports sub-minute values (10 sec, 30 sec, etc.) for near-real-time updates in your smart home dashboard
- **HA polling interval exposed as a Home Assistant entity**: you can adjust the polling interval directly from your HA dashboard using a slider (10 s – 3600 s), without opening the webapp
- **Charge limit controllable from Home Assistant**: a new slider entity (50%–100%) lets you set the charge limit directly from HA — the command is sent to the vehicle via the Leapmotor API
- Both ignition states are now exposed in Home Assistant: "Ignition" (key on) and "Ignition Ready" (vehicle ready to drive)
- **About page**: new dedicated "About" section in Settings with app version, GitHub links (source code, star, report issue), and a disclaimer clarifying this is an unofficial project with no affiliation to Leapmotor

### Changed

- **Settings page redesigned**: instead of a long list of cards, settings are now organized in four tabs — Account, General, Services, and Advanced — making it much easier to find what you need
- Credentials, Certificates, MQTT configuration, and Debug data now open in clean popup dialogs instead of expanding inline
- On wider screens, the Credentials and Certificates cards sit side by side in a compact grid
- Settings now use the full available width instead of being limited to a narrow column
- The app version shown in Settings is now read automatically from the project configuration, so it always stays up to date
- The Home Assistant section in Services now includes a polling interval control with +/− stepper (10 sec steps below 1 min, 1 min steps above)

### Fixed

- "Battery Charging" entity in Home Assistant no longer shows true when the car is idle — the check now uses actual charging power instead of a flag that was incorrectly set by the API library

## [0.3.0] - 2026-05-03

### Added

- User preferences system with dedicated `UserPreferences` model and `PreferencesResponse` Pydantic schema
- `GET /api/preferences` and `PUT /api/preferences` endpoints for reading/updating user preferences
- Configurable electricity price (€/kWh) in Settings → Preferences section, stored in DB (default: 0.25)
- History tab "Cost (€)" KPI now uses the user-configured electricity price instead of a hardcoded value
- The app now shows whether the vehicle is plugged in for charging, visible on the dashboard, details page, and vehicle selector
- The battery card on the dashboard now indicates the charging type: "Slow charging (AC)" or "Fast charging (DC)" based on the connection type, with a matching icon
- During setup, if certificate files are already present on the server (e.g. from a previous installation), the app detects them and offers a one-click option to reuse them instead of uploading again
- History tab: new "Today" filter shows individual snapshots (per-collection) instead of daily aggregates
- History tab: "All" filter to display the entire available history
- History tab: table view alongside charts, with toggle
- History tab: hover tooltip on charts now snaps to the nearest point with a visible indicator
- History tab: period buttons (7/30/90 days) are disabled when fewer than 2 days of data are available
- VehicleSnapshot model expanded with full telemetry: battery current/voltage, tire pressures, ignition state, locked/parked status

### Changed

- The data collection scheduler in Settings now has explicit Start/Stop buttons instead of a toggle switch
- Changing the collection interval no longer applies immediately; you pick the desired time first, then confirm with a "Set" button
- The scheduler status now shows the current interval alongside the running state (e.g. "Running · every 15 min")
- `/api/login` endpoint now reads certificate paths from the database instead of environment variables, consistent with the setup flow and auto-connect logic
- History tab defaults to "Today" period on load
- History tab labels translated to English
- SnapshotSchema API response now uses namespaced field names (e.g. `battery_expected_mileage`, `climate_outdoor_temp`) matching the internal model

### Removed

- Removed `.env` / `.env.example` and all `python-dotenv` usage; certificates are now managed entirely via the web UI (`/api/setup/certificates`); `DATA_DIR` and `HISTORY_DB_PATH` can still be set as standard environment variables (e.g. in `docker-compose.yml`)

## [0.2.0] - 2026-05-02

### Added

- **Session-based authentication**: the app now requires login with the LeapConnect password before accessing any data; other devices can no longer auto-enter without authenticating
- `POST /api/auth/login` endpoint: authenticates with LeapConnect user password and sets an HttpOnly session cookie (7-day expiry)
- `POST /api/auth/logout` endpoint: invalidates the session and clears the cookie
- HTTP middleware that blocks all `/api/` routes (except `/api/setup/status`, `/api/setup/user`, `/api/auth/login`) without a valid session cookie
- `LoginView.vue`: password-only login screen shown to returning users who don't have a valid session
- `authenticated` field in `SetupStatusResponse` schema
- `AuthLoginResponse` schema for the login endpoint
- Auto-login on first-time user creation (session cookie set by `POST /api/setup/user`)
- 401 response handler in the frontend API composable — expired sessions redirect to login automatically
- `auth_client` test fixture and session-aware tests (`test_status_requires_session`, `test_vehicles_requires_session`, `test_auth_login_wrong_password`)
- Tests now use a temporary DB (`tmp_path`) to avoid stale state between runs
- Separate LeapConnect user account from Leapmotor API credentials: first-time setup flow is now User → Certificates → Leapmotor credentials
- `UserSetupView.vue`: new first-time setup screen to create a LeapConnect account (display name + password)
- `leapconnect_users` DB table with hashed passwords (PBKDF2-SHA256 + salt) for local account management
- Backend endpoints: `POST /api/setup/user` (create), `GET /api/setup/user` (info), `PUT /api/setup/user` (update with password verification)
- Settings now has 3 separate editable sections: LeapConnect Account, Leapmotor Credentials, Certificates
- Certificate status indicators (installed/missing) in Settings
- `ClimateControlModal` component: consolidated A/C Toggle, Quick Cool, Quick Heat, and Defrost into a single "Climate" modal with quick-action buttons and full parameter controls (temperature 16–32°C, fan level 1–7, mode cool/heat/fan, operate auto/manual, air circulation recirculate/fresh, windshield normal/defrost)
- Backend `ClimateRequest` model with optional climate parameters (`circle`, `mode`, `operate`, `position`, `temperature`, `windlevel`, `wshld`)
- Message notification dropdown in the top navbar with unread badge, inline message preview, infinite scroll, and periodic polling (60s)
- Unread indicator dot on the Messages tab icon in both the sidebar and bottom tab bar
- `unreadMessages` reactive state and `loadUnreadCount()` action in the app store
- `WindowControlModal` component: merged open/close windows into a single control with quick-action buttons and a horizontal slider (0–100%) for precise window positioning; displays per-window state indicators (4 colored dots) with legend
- `SunshadeControlModal` component: merged open/close sunshade into a single control with quick-action buttons and a horizontal slider (0–10) for precise sunshade positioning; shows current sunshade state indicator on the track
- Backend `POST /api/vehicles/{vin}/windows` endpoint accepting a `value` parameter (0–100) for arbitrary window position
- Backend `POST /api/vehicles/{vin}/sunshade` endpoint accepting a `value` parameter (0–10) for arbitrary sunshade position
- `execControl()` in the store now supports an optional request body for parameterized commands
- Active state dot indicator on remote control buttons (pulsing colored dot) for trunk open, lock/unlock, and A/C status
- Raw data viewer in Settings tab with tabbed UI (Vehicle / Status) showing the unprocessed API responses for both `Vehicle.raw` and `VehicleStatus.raw`
- `vehicle_raw` and `status_raw` fields in `FullVehicleDataResponse` API schema
- `raw` field in `VehicleSchema` and `VehicleStatusSchema`

### Changed

- Logout now clears the LeapConnect session only, without disconnecting the Leapmotor API (the background scheduler continues collecting data); user is redirected to the login screen
- All frontend API requests now include `credentials: 'include'` for cookie-based session handling
- Setup flow now requires creating a LeapConnect user first, then uploading certificates, then adding Leapmotor credentials (previously certificates → credentials only)
- Settings "Account" section split into three: LeapConnect Account (display name, password), Leapmotor Credentials (email, password), Certificates (cert/key upload)
- `SetupStatusResponse` and `ConnectionStatusResponse` now include `has_user` and `display_name` fields
- Climate remote controls consolidated from four separate buttons (A/C Toggle, Quick Cool, Quick Heat, Defrost) into a single "Climate" button that opens a dedicated modal; quick actions remain available inside the modal
- Backend climate endpoints (`ac`, `quick-cool`, `quick-heat`, `defrost`) now accept an optional `ClimateRequest` body to forward parameters to the leapmotor-api client
- Window and sunshade remote controls consolidated from two separate buttons each into a single button that opens a dedicated modal
- Removed "Close Trunk" button (not supported); trunk control is now a single "Open Trunk" button with `PackageOpen` icon
- Existing `windows/open`, `windows/close`, `sunshade/open`, `sunshade/close` endpoints now accept an optional `value` body parameter to override defaults
- All FastAPI endpoints now declare `response_model` with typed Pydantic schemas where applicable, enabling automatic validation and OpenAPI documentation
- Added concise docstrings to every API endpoint
- Added return type annotations to all endpoint functions
- New response wrapper schemas: `FullVehicleDataResponse`, `VehicleHistoryResponse`, `DailySummaryResponse`, `SchedulerStatusResponse`, `MessageListResponse`, `UnreadCountResponse`, and others
- Certificate setup page now supports drag & drop for certificate and key file uploads
- New `schemas.py` file with Pydantic models for all API responses (vehicle, status, messages), each with a `from_model` method for easy conversion
- Migrated from pip/venv to uv (Astral) for dependency and environment management
- Replaced `requirements.txt` with `uv.lock` for deterministic builds
- Updated Dockerfile to use uv for dependency installation
- Updated `requires-python` from `>=3.11` to `>=3.12` (required by leapmotor-api)
- Updated leapmotor-api dependency to v0.1.2
- `bump-my-version` for automated versioning across `pyproject.toml` and `frontend/package.json`
- Pre-commit hooks: trailing whitespace, end-of-file fixer, YAML/TOML/JSON validation, ruff lint + format
- Pre-push hook: pytest suite must pass before pushing
- Test suite with pytest + pytest-asyncio
- `.python-version` file (3.13)
- Added menu to read messages from leapmotor account

### Fixed

- Charging status in the frontend now uses the vehicle-level `is_charging` property instead of the battery-level one, which was incorrectly showing charging during regenerative braking
- Swap icons for window controls to match action labels

### Changed

- Endpoints now return Pydantic model instances directly instead of manually calling `.model_dump()`; FastAPI handles serialization via `response_model`
- Vehicle data now uses structured response schemas, making the API output consistent and complete with the underlying vehicle model
- All vehicle properties (doors, windows, tires, connectivity, ignition, etc.) now use their original field names instead of shortened aliases
- The vehicle nickname field is now returned as `vehicle_nickname` to match the data source
- Tire pressure data now includes both raw kPa values and converted bar values, plus a status indicator for each wheel
- Battery information now exposes all available fields, including raw energy in Wh and converted kWh
- Climate, door, window, and connectivity sections now include all available data points instead of a subset
- Updated the entire frontend to work with the new field names
- Moved data models (snapshot, scheduler settings) to a dedicated file for better organization
- Moved the background data collection scheduler to a separate `services` folder, keeping storage-related code separate from application logic

### Removed

- Removed manual data conversion helpers in favor of Pydantic response schemas

## [0.1.0] - 2026-05-01

### Added

- Live vehicle status: battery, range, speed, odometer, temperature, lock status
- Remote controls: lock/unlock, trunk, windows, sunshade, climate (A/C, quick cool/heat, defrost), battery preheat, find car
- Adjustable charge limit slider
- Vehicle details: doors, windows, tire pressure, climate, connectivity, ignition
- Location: OpenStreetMap embedded view with coordinates
- Mileage & energy delivery history
- Car picture view link
- Raw data viewer for debugging
- Multi-vehicle tab switching
- Docker Compose deployment with Traefik reverse proxy
- SQLite-based vehicle history persistence
- Certificate-based authentication setup flow
