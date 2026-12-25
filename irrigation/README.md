# Irrigation Module

## Purpose

The irrigation package provides engineering calculations and an integrated workflow for drip-irrigation sector and pump analysis.

## Implemented capabilities

- Flow and emitter discharge calculations.
- Hazen-Williams pipe and dripline head-loss calculations.
- Emitter pressure analysis, including pressure-compensating and non-compensating emitters.
- Manifold flow, segment losses, lateral take-off pressure, and per-segment flow/velocity/loss profiles.
- Irrigation sector hydraulic analysis, including optional manifold takeoff and lateral emitter elevation profiles, plus individual lateral lengths.
- Current network-geometry scope: one upstream supply pipe feeding an independently analyzed sector. A separate steady-state tree-network function now supports branched pipes with known node demands. Closed-loop networks, pressure-dependent emitter demand, shared-header sector coupling, and simultaneous multi-sector pump hydraulics are not yet modeled.
- Pipe internal diameter, velocity, pressure rating, and diameter comparison.
- Pipe lifecycle cost, economic sensitivity, and payback analysis.
- Pump curve validation and operating-point calculation.
- System curve, total dynamic head, pump power, pumping energy and electricity cost, NPSH availability, and sector-pump compatibility.
- Manufacturer-data-based filtration-train head losses integrated into the system curve at each flow point.
- Integrated sector-to-pump design workflow, with sequential analysis of multiple independent irrigation sectors.
- Daily FAO-56 Penman-Monteith reference evapotranspiration (ET₀) from weather observations.
- Daily crop-water requirement calculation from ET₀, crop coefficient (Kc), planted area, and application efficiency.
- Field-measured irrigation distribution uniformity using low-quarter DU, Christiansen CU, and coefficient of variation.
- Monthly effective-rainfall estimation with the USDA-SCS empirical method and monthly irrigation-volume planning.
- Daily sequential irrigation scheduling from user-supplied water volumes, with runtime and available-hours checks.
- Filter differential-pressure monitoring against manufacturer maintenance thresholds.
- Irrigation-water ECw salinity, FAO ECw-SAR infiltration, and specific-ion toxicity screening for sodium, chloride, and boron.
- JSON command-line interface.

## Run a design

From the repository root:

```bash
python -m irrigation design examples/drip_irrigation_design.json --output report.json
```

See [QUICKSTART_AR.md](../QUICKSTART_AR.md) for input structure, units, examples, and model limitations.

Daily reference evapotranspiration can be calculated with `calculate_fao56_et0` from daily minimum and maximum temperature, wind speed at 2 m, solar radiation, elevation, latitude, day of year, and either actual vapour pressure or minimum and maximum relative humidity. The function implements the daily FAO-56 Penman-Monteith method and assumes daily soil heat flux is zero.

Daily crop-water volumes can be estimated with `calculate_crop_water_requirements`. Supply ET₀ in mm/day, a crop name, Kc for its current growth stage, planted area in m², and application efficiency as a percentage. The optional `effective_rainfall_mm_day` input represents rainfall already estimated to enter the crop root zone. The function subtracts this amount from crop ET before calculating gross irrigation demand. It does not estimate effective rainfall from measured precipitation. The result reports net crop water use and gross irrigation volume in litres/day and m³/day.

Filter maintenance status can be assessed with `assess_filter_pressure_drop`, using simultaneous inlet and outlet pressure readings plus the cleaning threshold specified by the filter manufacturer. The optional maximum differential-pressure limit triggers a stop-and-inspect status. Run the calculation through `python -m irrigation filter-pressure input.json`. This assessment does not replace inspection or manufacturer instructions.

Daily operation times can be calculated with `schedule_irrigation_sectors`, using the multi-sector design result, a daily water volume for each sector in litres, and available pump runtime in hours per day. The function reports each sector runtime and whether the total fits the daily time window. Water demand must be supplied by the user. Crop evapotranspiration and application efficiency are not estimated.

Optional `filtration_components` inside `upstream_system_parameters` adds series filter and treatment-equipment losses to every system-curve flow point. Each component requires manufacturer reference flow and reference head loss, with an optional exponent. Do not include the same equipment losses again in `local_loss_coefficient` or another upstream loss input. Multiple sectors can be analyzed through `design_irrigation_sectors`. Each sector receives an independent pump/system analysis using the shared upstream and pump data. Simultaneous operation of several sectors and shared-header hydraulics are not modeled by this function. The current system curve represents one upstream pipe with a constant internal diameter and a combined local-loss coefficient. A general branched pipe network requires a separate node-and-link hydraulic model. Both design workflow functions also accept optional `suction_parameters` to include NPSHa and NPSH-margin assessment in each result. Supply absolute atmospheric and vapor pressures, static suction head, suction losses, and manufacturer NPSHr at the operating flow. Suction losses are treated as user-supplied values and are not recalculated as flow changes.

### Measured soil-moisture trigger

Use `assess_soil_moisture_trigger` or the `soil-moisture` CLI command to compare a measured root-zone average VWC with the FAO-56 readily available water (RAW) threshold. The function reports measured depletion in millimetres, the remaining depletion before the trigger, and whether the trigger has been reached. Supply VWC as a fraction in m³/m³, not as a percentage.

A point sensor reading does not represent the full root zone by default. Calibrate readings for the soil and sensor, and sample representative positions and depths in the wetted root zone. The function reports a trigger decision only. It does not calculate refill volume, runtime, rainfall credit, or salinity leaching.

### Irrigation-calendar phase staggering

The `build_irrigation_calendar` function accepts an optional `first_irrigation_day_by_sector` mapping. Use this setting to advance a sector's first event and shift its recurring calendar phase, reducing overlap between sectors. Each selected first day must be an integer from day 1 through the sector's default first due day. The setting never delays irrigation beyond the original soil-water trigger schedule. The calendar still flags any day whose combined runtime exceeds the available daily hours. This is a user-directed schedule adjustment, not an automatic optimizer or a substitute for field soil-moisture checks.

### FAO-56 soil-water trigger with optional salinity leaching

Use `calculate_irrigation_trigger` to estimate the refill interval from total available water (TAW), readily available water (RAW), crop ET, and effective root depth. The optional `leaching_fraction` adds intentional drainage water to the refill volume using `root_zone_infiltration = RAW / (1 - leaching_fraction)`. The irrigation interval remains based on RAW depletion and crop ET. Supply a separately assessed fraction between 0 inclusive and 1 exclusive. The function does not infer leaching from irrigation-water EC or crop tolerance.

Application efficiency must describe delivery efficiency before intentional leaching losses. Do not include the leaching fraction in application efficiency, or the leaching volume will be counted twice. The calculation assumes adequate drainage and does not model the wetted fraction of drip irrigation, rainfall, groundwater contribution, or salt redistribution.

## Engineering limitations

Results depend on accurate site dimensions, internal pipe diameters, emitter specifications, and manufacturer pump curves. The current integrated sector model uses documented geometric assumptions. Include filters, valves, meters, suction losses, elevation changes, and other components where relevant. Review all model assumptions before field implementation.

## Development status

The package is under active development. Existing functions and their assumptions are documented in the calculation modules and [HYDRAULIC_METHODS.md](../HYDRAULIC_METHODS.md).

NPSH availability is estimated with `calculate_npsh_available`. Provide local atmospheric absolute pressure, water vapor absolute pressure at operating temperature, static suction head, and suction-side losses. Compare the result with the manufacturer's NPSHr at the operating flow. See the calculation documentation for assumptions and input conventions.

### Branched network pipe pressure profile

Each pipe result reports pressure at its upstream and downstream nodes, the pressure change across the pipe, elevation change, individual friction and local losses, and cumulative friction, local, and total head losses from the network root. This supports pipe-by-pipe pressure diagnostics without reconstructing the path from node results.

### Hydraulic and energy grade lines in branched networks

The branched-network result reports the hydraulic grade line at each node as elevation plus pressure head. Each pipe reports hydraulic grade at both ends, velocity head, and energy grade at both ends. Energy grade equals hydraulic grade plus the pipe velocity head, using the same pipe velocity at both endpoints. These values support pressure and energy-profile diagnostics across branches. They describe steady-state conditions and do not model transient flow or add pump energy beyond the supplied root pressure.

### Salinity-aware daily crop irrigation

`plan_daily_irrigation_from_salinity` links daily crop demand, irrigation-water EC, crop salinity tolerance, drip leaching, application efficiency, and sequential sector runtime. Each sector receives one maximum tolerated soil salinity threshold (`crop_max_soil_ec_ds_m_by_sector`). For mixed crops, use the lowest crop threshold as a conservative screening input. The FAO high-frequency drip equation assumes adequate drainage. The workflow does not model soil texture, wetted fraction, groundwater contribution, or spatial salt distribution. Run it with `python -m irrigation salinity-plan input.json`.

Crop-specific mode is available with `"crop_specific_thresholds": true`. The planner applies the FAO ECe target and leaching fraction to each crop separately, then sums the crop water volumes and calculates one sector runtime. Each crop uses its built-in FAO profile at the selected `target_yield_percent` (default 90%). For unsupported crops, add a documented positive `target_ece_ds_m` to the crop entry. The legacy sector-wide threshold input remains unchanged when crop-specific mode is off.

Example salinity-plan input:

```json
{
  "sector_design": {},
  "crops_by_sector": {
    "orchard": [
      {"name": "orange", "kc": 0.8, "area_m2": 500},
      {"name": "tomato", "kc": 1.0, "area_m2": 200}
    ]
  },
  "et0_mm_day": 5.0,
  "irrigation_water_ec_ds_m": 1.2,
  "crop_specific_thresholds": true,
  "target_yield_percent": 90,
  "available_runtime_hours_per_day": 4
}
```

### Irrigation-water salinity sensitivity

Use `analyze_salinity_sensitivity` to compare independent daily drip-irrigation plans across a list of measured or hypothetical irrigation-water EC values. The first EC value is the reference. Each scenario reports daily water volume, pump runtime, runtime-capacity fit, and the change from the reference. The summary identifies scenarios exceeding the available daily runtime. This is a sensitivity screen, not a seasonal salt-balance or salinity forecast. The underlying high-frequency drip leaching estimate assumes adequate drainage and does not resolve soil texture, wetted fraction, groundwater, or spatial salt distribution.

### Irrigation-water quality: ECw and SAR

Use `calculate_irrigation_water_quality` to screen irrigation-water salinity and soil-infiltration restriction with the FAO Ayers and Westcot (1985) matrix. Supply `ecw_ds_m` in dS/m at 25°C. To calculate SAR, supply sodium, calcium, and magnesium together in meq/L (equivalent to mmolc/L):

`SAR = Na / sqrt((Ca + Mg) / 2)`

The function evaluates infiltration restriction from ECw and SAR together. If all three ion concentrations are omitted, SAR and infiltration restriction are reported as unassessed. Partial ion data are rejected. SAR values above 40 are rejected because they exceed the published matrix range.

The report separates salinity restriction from infiltration restriction. The function does not assess specific-ion toxicity from Na, Cl, or B, estimate ESP, or derive a leaching recommendation from SAR. The FAO matrix is a screening guideline, not a field-specific infiltration prediction. Interpret results locally, especially under frequent localized drip irrigation.

Reference: Ayers, R.S. and Westcot, D.W. (1985). *Water Quality for Agriculture*. FAO Irrigation and Drainage Paper 29, Rev. 1, Table 1. https://www.fao.org/4/T0234e/T0234E01.htm


### Irrigation-water quality CLI

Run the FAO ECw-SAR screening directly from a JSON file:

```bash
python -m irrigation water-quality examples/irrigation_water_quality.json --output water_quality_report.json
```

The input requires `ecw_ds_m` in dS/m at 25°C. Add all three ion concentrations together, `sodium_meq_l`, `calcium_meq_l`, and `magnesium_meq_l`, in meq/L to calculate SAR and the ECw-SAR infiltration assessment. Omit all three to report infiltration risk as not assessed. The output keeps salinity restriction and infiltration restriction separate.


### Specific-ion toxicity screening

The water-quality assessment also reports FAO screening categories for sodium, chloride, and boron. Select `irrigation_method` as `surface` or `sprinkler`. For surface irrigation, sodium toxicity uses SAR and chloride uses meq/L. For sprinkler irrigation, sodium and chloride use their concentrations in meq/L because foliar absorption is a separate exposure route. Boron uses mg/L for either method.

These general categories are intended for sensitive crops and do not replace crop-specific tolerance data. Perennial fruit trees are often more sensitive than annual crops. Sprinkler foliar injury also depends on humidity, leaf wetting, crop sensitivity, and exposure. The FAO table assumes conventional surface or sprinkler irrigation. Do not apply its thresholds as a validated prediction for frequent localized drip irrigation. Supply measured laboratory concentrations; omitted ions remain unassessed.


### Localized drip irrigation interpretation

Set `irrigation_method` to `drip` for localized drip systems. The report still calculates ECw salinity screening and SAR when the required cations are supplied, but it does not apply the conventional FAO ECw-SAR infiltration matrix or surface/sprinkler sodium and chloride toxicity bands as validated drip predictions. Those classifications remain unassessed. Boron retains a general screening category, which still requires crop-specific interpretation.

For drip systems, assess root-zone soil salinity, emitter wetting geometry, drainage, leaching fraction, and crop-specific ion tolerance through soil and water measurements. Do not interpret the ECw category alone as a drip-system operating decision.


### Crop-specific salinity planning

The `crop-salinity-plan` command estimates a crop-specific leaching fraction for high-frequency drip irrigation from ECw and an FAO root-zone ECe target. Supported built-in crop profiles include date palm, orange, peach, apricot, grape, almond, plum, tomato, cucumber, pepper, onion, lettuce, potato, carrot, spinach, broccoli, zucchini, and strawberry. Choose a target yield potential of 100%, 90%, 75%, or 50%.

Example input:

```json
{
  "ecw_ds_m": 1.2,
  "target_yield_percent": 90,
  "crops": [
    {"name": "date_palm"},
    {"name": "orange"},
    {"name": "peach"}
  ]
}
```

For crops absent from the FAO subset, provide a documented `target_ece_ds_m` for each crop. The tool does not invent thresholds for mango, banana, or other crops without a supported profile. The result is a planning screen, not a field prescription. Confirm drainage and monitor root-zone ECe. Fruit-tree tolerance values in FAO Table 4 are based on tree growth, not fruit yield.


Crop names also accept a limited set of exact Arabic and French common names, including النخيل, نخيل التمر, برتقال, خوخ, عنب, طماطم, and their documented French equivalents. Names such as mandarin, lemon, mango, banana, guava, and apple remain unsupported unless a documented crop-specific ECe threshold is supplied. The planner never substitutes a related crop profile.


Run the multilingual example from the repository root:

```bash
python -m irrigation crop-salinity-plan examples/crop_salinity_plan.json --output crop-salinity-report.json
```

The example uses Arabic and French common names: النخيل, oranger, خوخ, vigne, and طماطم.


### Pumping energy and electricity cost

Use `calculate_pumping_energy_cost` with electrical input power in kW, operating time in hours, and the electricity tariff per kWh. Optionally supply pumped volume in m³ to calculate kWh/m³ and electricity cost per m³. For example, a 0.75 kW electrical input over 4 hours consumes 3 kWh. At 0.2 currency units/kWh, the energy cost is 0.6 currency units. If the pump delivers 12 m³ during the same period, specific energy is 0.25 kWh/m³ and electricity cost is 0.05 currency units/m³.

Use electrical input power measured at the supply or estimated from a documented motor and pump efficiency. Do not enter hydraulic power or shaft power as electrical input. The calculation excludes fixed charges, tariff tiers, demand charges, and time-of-use pricing.


### Nitrogen supplied by irrigation water

Use `calculate_irrigation_nitrogen_contribution` to estimate nitrogen delivered with irrigation water from a laboratory nitrate-N result, cumulative irrigation depth, and irrigated area. Supply nitrate concentration as mg/L of nitrogen (NO3-N), irrigation depth in mm, and area in m².

```python
from irrigation.calculations import calculate_irrigation_nitrogen_contribution

result = calculate_irrigation_nitrogen_contribution(
    nitrate_n_mg_l=10.0,
    irrigation_depth_mm=100.0,
    irrigated_area_m2=1000.0,
)
```

The example represents 100 m³ of irrigation water and 1 kg of nitrogen applied over 1,000 m², equivalent to 10 kg N/ha. If a laboratory reports nitrate ion (NO3-) rather than nitrate-N, convert the result to nitrogen before supplying the input. The calculator does not estimate plant availability or replace a crop nitrogen budget. Consider leaching, soil transformations, crop uptake, and other fertilizer sources separately.


When the laboratory reports nitrate ion (NO3-) in mg/L, convert it to nitrate-N before calculating the nitrogen contribution. Use `convert_nitrate_ion_to_nitrate_n`. The conversion is `NO3-N = NO3- × 14/62`. For example, 62 mg/L of nitrate ion equals 14 mg/L as nitrogen.

### Drip emitter clogging potential

Use `assess_drip_emitter_clogging_potential` to screen measured suspended solids, pH, dissolved solids, manganese, iron, hydrogen sulfide, and bacterial population for physical, chemical, and biological clogging factors. Supply only parameters supported by laboratory or field measurements.

Thresholds follow FAO Water Quality for Agriculture, Table 24, adapted from Nakayama (1982). These values provide preliminary screening, not firm criteria. Factors interact, and the highest individual class is not a combined-risk probability. Confirm the assessment with water analysis and emitter-manufacturer guidance.


### Irrigation-water ion concentration units

Use `convert_irrigation_ion_concentration` to convert laboratory ion concentrations between mg/L and meq/L. Supported ions are sodium (Na), potassium (K), calcium (Ca), magnesium (Mg), chloride (Cl), bicarbonate (HCO3), carbonate (CO3), sulfate (SO4), and nitrate (NO3). Set `to_unit="meq_l"` for mg/L to meq/L, or `to_unit="mg_l"` for the reverse conversion.

The conversion uses the ion molar mass divided by its absolute charge. Enter concentration on the named ion basis. For example, a result reported as nitrate-nitrogen (NO3-N) is not the same as mg/L nitrate ion (NO3). Convert the reporting basis before using this function. The utility performs unit conversion only. It does not assess water quality or crop suitability.


### Irrigation-water EC temperature correction

Use `correct_irrigation_ec_temperature` to convert an electrical-conductivity reading measured at the sample temperature to a reference temperature, normally 25 °C. The function applies the linear relation:

`EC_ref = EC_measured / (1 + alpha × (T_measured - T_ref))`

The default temperature coefficient is 0.02 per °C, an approximate 2% change per degree. Supply the coefficient documented by the conductivity meter or determined for the sample when available. The output includes the correction factor and the original measurement details.

Do not apply this correction twice when the meter already reports temperature-compensated EC. The linear approximation becomes less reliable as the sample temperature moves farther from the reference temperature. EC values used in irrigation-water salinity screening should be reported at 25 °C.

References:
- FAO, Wastewater characteristics and effluent quality parameters, electrical conductivity section: https://www.fao.org/4/T0551E/t0551e03.htm
- ISO 7888:1985, Water quality, determination of electrical conductivity.

### Field-measured irrigation application efficiency

Use `assess_field_irrigation_application` to compare irrigation volume delivered to a field with the measured increase in root-zone soil-water storage for one irrigation event. Supply applied volume in m³, irrigated area in m², and soil layers with thickness and volumetric water content before and after irrigation.

Applied depth is volume divided by area. Layer storage gain is the change in volumetric water content multiplied by layer thickness. Apparent application efficiency is measured root-zone storage gain divided by applied irrigation depth.

The unaccounted water amount is not a direct deep-percolation measurement. It includes runoff, evaporation, and water not captured by soil sampling. Values above 100% are retained and flagged for review. This event-scale estimate does not measure conveyance efficiency, emitter distribution uniformity, or seasonal performance.


### Monthly irrigation planning with effective rainfall

Use `estimate_monthly_effective_rainfall` to estimate effective rainfall from a monthly rainfall total, or `calculate_monthly_irrigation_from_rainfall` to subtract estimated effective rainfall from monthly crop ETc and calculate net and gross irrigation volumes. Supply rainfall and crop ETc in mm for the same month, area in m², and application efficiency as a percentage. The USDA-SCS equation is an empirical monthly estimate. It does not model storm timing, runoff, soil-water storage, or drip-wetted area, so retain field soil-moisture checks for operational scheduling.


### Depth-resolved drip wetted root-zone diagnostics

Use `assess_depth_resolved_wetted_root_zone` to classify measured soil moisture across explicit depth bands and positions such as near the emitter and at the outer edge of the wetted zone. Each reading must provide `position`, `depth_top_m`, `depth_bottom_m`, `measured_vwc`, and an independently assessed `represented_volume_m3`. Every position must use the same non-overlapping depth bands, and represented volumes must sum to the supplied effective wetted root-zone volume. The output reports volume-weighted VWC and local conditions for each band. This is a diagnostic only. It does not estimate wetting-front depth, infer geometry from sensor spacing, weight root uptake, or issue an irrigation decision.



### Complete-plan depth-resolved wetted root-zone diagnostic

The `complete-plan` input optionally accepts `depth_resolved_wetted_root_zone_parameters` with explicit sensor positions, depth bands, measured VWC, represented volumes, effective wetted root-zone volume, field capacity, and wilting point. Each position must use the same non-overlapping depth bands. Represented volumes must sum to the effective root-zone volume. The output is diagnostic only and does not modify irrigation scheduling or issue an irrigation decision.

### Complete-plan root-zone sensor scheduling

The `complete-plan` input optionally accepts `soil_moisture_sensor_plans_by_sector`. Each sector entry supplies a list of `sensor_readings` with `measured_vwc` and `layer_thickness_m`, plus field capacity, wilting point, effective root depth, FAO-56 depletion fraction, irrigated area, application efficiency, and the actual sector flow in L/h. The represented layer thicknesses must cover the supplied root depth within 1 mm. The sector flow must represent the operating flow used to estimate runtime, not a pump nameplate rating.

The engine calculates a thickness-weighted root-zone VWC, compares depletion with RAW, estimates refill volume and runtime, and passes the sensor decision into the irrigation calendar. If the layer readings disagree on moisture condition, the engine changes the decision to `verify_sensor`, withholds all calendar events for that sector, and sets approved irrigation volume and runtime to zero. Any calculated volume and runtime are retained only as a deferred candidate for review. Each sector entry can also include both `spatial_sensor_readings` and `effective_root_zone_volume_m3`. Each spatial reading requires `position`, `measured_vwc`, and `represented_volume_m3`. The represented volumes must be distinct, non-overlapping control volumes and sum to the effective wetted root-zone volume. The engine uses the existing volume-weighted spatial assessment. Conflicting moisture conditions between positions, such as a wet bulb near an emitter and a dry zone between trees, also change the decision to `verify_sensor` and suppress sector events. Sensor positions do not determine represented volumes. Establish the volumes from field geometry and measurements.

Use one sensor decision input mode per Complete Plan: `soil_moisture_sensor_plans_by_sector`, `soil_moisture_assessments_by_sector`, or `sensor_based_sector_decisions`. Do not combine them. A depth-weighted profile represents one calibrated root-zone profile. Add spatial readings when measurements near emitters and between trees represent separate soil control volumes. Do not assume equal represented volumes or infer volumes from sensor spacing.

Example:

```json
{
  "soil_moisture_sensor_plans_by_sector": {
    "trees": {
      "sensor_readings": [
        {"measured_vwc": 0.21, "layer_thickness_m": 0.20},
        {"measured_vwc": 0.24, "layer_thickness_m": 0.30}
      ],
      "field_capacity_vwc": 0.30,
      "wilting_point_vwc": 0.15,
      "root_depth_m": 0.50,
      "depletion_fraction": 0.50,
      "irrigated_area_m2": 1000,
      "application_efficiency_percent": 90,
      "sector_flow_lph": 1800
    }
  }
}
```

### دمج التشخيص العمقي في complete-plan

يقبل `complete-plan` مدخلات اختيارية للتشخيص العمقي، تشمل مواضع الحساسات وطبقات العمق وقراءات VWC والأحجام الترابية الممثلة والسعة الحقلية ونقطة الذبول. يجب أن تتطابق الطبقات بين المواضع وألا تتداخل، وأن يساوي مجموع الأحجام الحجم الفعال لمنطقة الجذور. النتيجة تشخيصية فقط ولا تعدّل جدولة الري ولا تصدر قراراً بالري.


### Field-measured emitter discharge uniformity in Complete Plan

Supply actual collection measurements under stable operating pressure through `emitter_flow_measurements_by_sector`. Each sample contains `collected_volume_ml`, `collection_duration_minutes`, and `position` (`head`, `middle`, or `tail`). At least four samples are required per sector, and the combined sample set must cover all three positions. If `lateral_id` is supplied, supply it for every sample. Lateral identifiers distinguish the sampled lines; the three positions are checked across the sector sample set, not forced on every individual lateral.

The measured emitter flow is converted as:

`flow_lph = collected_volume_ml * 0.06 / collection_duration_minutes`

The field assessment reports low-quarter discharge uniformity (mean of the lowest `ceil(0.25 * sample_count)` flows divided by the overall mean, multiplied by 100) and population flow coefficient of variation. These measured results remain separate from hydraulic-model estimates.

The report marks field validation as `completed` only when the sample count matches the recorded measurements, at least four valid positive finite flows exist, head/middle/tail positions are represented, and both DU and CV are finite and within valid ranges. Supplied but insufficient or invalid evidence is marked `incomplete`. Incomplete samples remain available in report JSON, but the report and dashboard withhold their field DU and CV. No field DU is inferred from hydraulic-model values.
