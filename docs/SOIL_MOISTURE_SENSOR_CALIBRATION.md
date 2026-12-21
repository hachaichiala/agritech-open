# Soil-moisture sensor calibration in Complete Plan

Run the per-sensor calibration example:

```bash
agritech-irrigation complete-plan examples/complete_plan_sensor_calibration.json --output /tmp/calibrated-plan.json
agritech-irrigation complete-plan-report /tmp/calibrated-plan.json --language en --output /tmp/calibrated-report.json
```

## Input structure

Each calibrated depth or spatial reading carries:
- `sensor_id`: stable identifier for the physical sensor.
- `raw_sensor_reading`: unconverted instrument output.
- Its normal layer or represented-volume fields.

The sector's `sensor_calibrations_by_id` object maps each sensor ID to at least three paired calibration measurements. The same sensor curve is applied to its depth and spatial readings. Every sensor ID used by the readings must have exactly one calibration entry. Unused calibration entries are rejected.

Use separate IDs and calibration pairs when sensors differ by model, installation, soil, salinity, bulk density, or temperature conditions. The legacy sector-wide `sensor_calibration` field remains supported for homogeneous sensor groups.

## Validation safeguards

- Calibration predictions outside physical VWC 0..1 are rejected, never clipped.
- Operational raw readings outside the calibration sample range are rejected. Linear extrapolation is not accepted.
- Calibration fit metrics (R², RMSE, and sample count) are included in the technical report for each sensor.
- R² and RMSE are reported for each sensor. Undefined, zero, or negative R² requires sensor-calibration review and prevents an irrigation recommendation based on the calibrated readings. Positive R² is not, by itself, proof of acceptable field accuracy. Review RMSE against the measurement method and the crop/soil decision range. No universal positive-R² or RMSE pass threshold is imposed.
- The calibration does not prove sensor representativeness. Keep the depth-layer and spatial control-volume checks and verify sensor placement in the field.

Volumetric water content values use m³/m³ fractions, not percentages.

## Spatial variation diagnostics

The spatial root-zone assessment reports the minimum and maximum sensor VWC, their absolute spread, and the spread in each control volume's fraction of plant-available water remaining. These metrics help compare positions such as near-emitter and between-tree locations even when all readings fall within the same FC-to-WP condition band. They are descriptive diagnostics, not a universal pass/fail threshold and do not independently change the irrigation decision. Set any operational threshold from crop response, soil variability, sensor uncertainty, and field validation. The represented control volumes must still be non-overlapping and cover the effective wetted root-zone volume.


### Local RAW-threshold disagreement

A sector-wide root-zone average can hide sensor locations or depth layers on opposite sides of the FAO-56 readily available water (RAW) trigger. The sensor-layer planning function therefore evaluates each represented layer and each supplied spatial control volume against the local VWC trigger:

`VWC_trigger = FC - p × (FC - WP)`

where FC is field capacity, WP is wilting point, and p is the entered depletion fraction.

If readings disagree on whether the local RAW threshold has been reached, the plan defers sector irrigation and requests sensor-distribution verification. The report retains the root-zone-average candidate for review, but does not issue a sector runtime. This is a conflict check, not a replacement for field calibration or representative control-volume design. It does not impose a universal VWC spread threshold.

The aggregation also exposes `raw_trigger_review_required`. When a local trigger disagreement exists, `spatial_review_required` is true even if every reading remains between field capacity and wilting point. This keeps the review flag aligned with the sector decision gate.


## Complete Plan decision and dashboard propagation

The Complete Plan calendar receives the final sensor decision. A `verify_sensor` state takes precedence over a normal moisture hold when the calibration or sensor distribution needs review. Both states withhold the sector from the irrigation calendar, while `verify_sensor` preserves the reason for the review.

The report and dashboard read the aggregate `spatial_review_required` and `raw_trigger_review_required` flags, rather than relying only on the nested spatial diagnostic. The dashboard also displays the calibration assessment status. This keeps the technical report, dashboard, and calendar aligned with the planning engine.


## Salinity screening and operational sensor gates

The Complete Plan calculates crop-water and salinity-adjusted daily demand as a
separate screening estimate. This estimate does not replace the soil-water
calendar and does not authorize irrigation or salt leaching.

The salinity schedule carries the same sector sensor decision used by the
operational calendar:

- `verify_sensor` marks the salinity estimate as
  `withheld_sensor_verification`.
- `hold` marks the estimate as `withheld_drainage_review`.
- `monitor` marks the estimate as `monitoring_required`.
- `irrigate` marks the estimate as `no_sensor_block`, but the salinity
  schedule remains a screening estimate rather than an operating calendar.

The original calculated salinity volumes remain visible for comparison. They
must not be treated as an instruction to irrigate while sensor verification,
drainage review, or monitoring remains unresolved. The operational irrigation
calendar remains the schedule governed by the soil-water and sensor decisions.

## Soil-water and salinity reconciliation status

The sector reconciliation compares the average daily soil-water refill estimate
with the independent salinity-adjusted daily demand. The comparison does not
add the two volumes and does not modify the operational calendar.

Each comparison row also exposes an independent `operational_status`:

- `withheld_sensor_verification`: sensor or calibration verification blocks field execution.
- `withheld_drainage_review`: drainage review blocks field execution.
- `monitoring_required`: continue field monitoring before execution.
- `sensor_data_not_supplied`: no sensor decision was supplied, so the reconciliation cannot imply sensor clearance.
- `screening_only_not_execution_authorization`: no blocking sensor state was found, but the salinity estimate still does not authorize execution.

The reconciliation summary counts each status. The technical report presents
these counts and states that the comparison is diagnostic only. A positive
salinity volume remains a theoretical estimate when a sector is blocked or
sensor data are absent.

## Complete Plan measured salt accounting

Complete Plan accepts two optional, independent measurement sections:

- `salt_load_parameters` requires measured `total_dissolved_solids_mg_l` and the corresponding measured `irrigation_volume_m3`. `irrigated_area_m2` is optional.
- `salt_balance_parameters` requires measured irrigation TDS and volume plus measured drainage TDS and volume for the same accounting period and field boundary. Area and balance tolerance are optional.

If required measurements are missing, the result is `not_assessed_missing_required_measurements` and lists the missing fields. The workflow does not infer TDS from ECw, reuse a theoretical leaching fraction as measured drainage, or create a salt balance from irrigation data alone.

The salt-load estimate reports dissolved-solids mass delivered with irrigation. The salt balance reports measured irrigation input minus measured drainage export. Neither result directly measures salt stored in the root zone. The FAO leaching requirement and salinity schedule remain separate screening calculations and are not added again to the soil-water runtime.



## Salt-balance measurement context

For a measured irrigation-versus-drainage salt balance, the optional
`salt_balance_parameters.irrigation_measurement_context` and
`drainage_measurement_context` objects document the measurement scope.
When either context is supplied, provide both. Each object must contain
`accounting_period_start` and `accounting_period_end` as ISO dates
(`YYYY-MM-DD`), plus a non-empty `field_boundary_id`. Complete Plan rejects
different periods or field-boundary identifiers.

For backward compatibility, calculations without these context objects still
run, but the result explicitly reports
`measurement_context_status: not_provided_user_attestation_required`.
A matched pair reports
`verified_matching_period_and_field_boundary`. This verifies matching
metadata only. It does not independently verify meter logs, laboratory
samples, drainage collection completeness, or the physical field boundary.

The salt balance remains a field-system dissolved-solids input/export
comparison. A positive balance is not a direct measurement of salt stored
in the root zone. Keep the FAO leaching requirement estimate separate from
measured drainage volumes. Do not add theoretical leaching volume to measured
irrigation or drainage totals a second time.



## Complete Plan theoretical drip leaching estimate

Complete Plan accepts an optional `leaching_parameters` object with measured
irrigation-water ECw, crop-specific maximum tolerated soil ECe, net crop
irrigation depth before leaching, irrigated area, application efficiency, and
sector flow. It applies the FAO high-frequency drip screening equation
`LR = ECw / (2 × ECe_max)`.

The result is exposed as `leaching_requirement_assessment` in the calculation
result, technical report, and dashboard. This is a theoretical screening
estimate. It is deliberately excluded from the operational irrigation
calendar and is not added to measured irrigation or drainage totals. When
water-quality or salinity inputs are also supplied, their ECw values must
match the leaching input.

The estimate assumes adequate drainage and a suitable crop ECe threshold.
It does not replace soil and water laboratory analyses, field drainage
assessment, or sensor-based irrigation authorization. Compare the estimate
with measured drainage only after collecting paired irrigation and drainage
data over matching periods and field boundaries.


## Complete Plan crop-specific leaching screening

The optional `crop_salinity_parameters` object links the crop-specific FAO 29 Rev. 1 ECe profiles to Complete Plan. Supply `ecw_ds_m`, a non-empty `crops` list, and optionally `target_yield_percent` (100, 90, 75, or 50). Each crop entry uses a supported exact crop name or a documented crop-specific `target_ece_ds_m` override.

The result reports the selected yield target, crop name, ECe threshold, profile source, leaching fraction, and whether the high-frequency drip equation is within its screening range. Unsupported crop profiles require an explicit documented threshold. The workflow does not infer a mango, banana, guava, apple, or mandarin tolerance from another crop.

This assessment is crop-specific screening only. It does not calculate sector application volume or runtime. Do not combine crop fractions into one sector value unless each crop's area, net irrigation depth, application efficiency, and allocated sector flow are separately established. The assessment remains separate from the irrigation calendar, theoretical single-crop leaching volume, and measured irrigation/drainage salt balance. ECw must match the shared salinity or water-quality input when either is supplied.
