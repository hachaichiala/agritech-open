# Hydraulic Methods and Model Scope

This document describes the equations and assumptions used by the current irrigation calculation engine. It is a description of the implemented model, not a substitute for manufacturer data, field measurements, or a site-specific engineering review.

## 1. Hazen-Williams pipe friction

The engine calculates friction head loss in a full, pressurized pipe with the SI form of the Hazen-Williams equation:

\[
h_f = 10.67\,L\,\frac{Q^{1.852}}{C^{1.852}D^{4.87}}
\]

Where:

- \(h_f\): friction head loss, metres of water.
- \(L\): pipe length, metres.
- \(Q\): flow rate, cubic metres per second.
- \(D\): actual internal pipe diameter, metres.
- \(C\): dimensionless Hazen-Williams coefficient.

The implementation uses the rounded constants and exponents 10.67, 1.852 and 4.871. The code currently uses 4.871 in the denominator. The coefficient \(C\) must reflect the pipe material, age, and design assumptions. A default value of 150 is not a universal material property and should be replaced when better pipe data is available.

Hazen-Williams is an empirical relationship for water in pressurized pipes. Do not treat it as a general-purpose equation for every fluid or flow regime. For conditions outside its intended range, assess a Darcy-Weisbach model.

## 2. Multiple-outlet drip laterals

The current lateral model divides the lateral into equal-length segments. It assumes:

- Emitters have equal spacing.
- The final emitter is located at the downstream end.
- Each emitter discharges the same nominal flow.
- The segment flow equals the sum of the nominal flows from that segment's emitter and all downstream emitters.
- Pipe internal diameter is constant.
- The detailed pressure-distribution functions accept an optional elevation for each emitter, measured relative to the lateral inlet. If no elevation profile is supplied, the lateral is treated as horizontal.

For each segment, the engine applies Hazen-Williams to the remaining downstream flow, then sums segment losses. Pressure at each emitter is calculated by accumulating the segment losses from the inlet.

This is a constant-discharge approximation. It is suitable for a first hydraulic estimate when emitter discharge is effectively constant, such as within the operating range of a pressure-compensating emitter. The current constant-discharge functions do not solve the pressure-discharge relationship. A separate `analyze_non_compensating_dripline` function provides an iterative model for non-pressure-compensating emitters using the manufacturer equation q = q_ref × (P/P_ref)^x. The caller must supply the reference discharge, reference pressure, and exponent from the selected emitter's technical data. The solver recalculates each segment flow from the current and downstream emitter discharges until the relative flow change meets the configured tolerance. It uses a reverse cumulative sum to calculate segment flows in linear time and returns the flow in every segment for mass-balance review. It reports convergence, iteration count, individual emitter flows and pressures, total lateral flow, and hydraulic low-quarter distribution uniformity (DU_lq), calculated as the mean flow of the lowest quarter of emitters divided by the overall mean flow. The low-quarter sample count is rounded up to the next whole emitter, with at least one emitter. A separate minimum-to-maximum flow ratio is also reported. These are hydraulic flow-distribution indicators only. They do not include manufacturing coefficient of variation, clogging, filtration, or field application uniformity. The legacy `flow_uniformity_percentage` result key remains as an alias for the minimum-to-maximum ratio. The original constant-discharge API remains unchanged.

### 2.1 Emitter-connection local losses

The lateral model supports an optional local-loss coefficient, `emitter_connection_k`, for the connection at each emitter. It calculates each connection loss with:

\[
h_{m,i} = K_e\frac{V_i^2}{2g}
\]

The velocity \(V_i\) is based on the lateral flow immediately upstream of that connection. Under the current segment convention, each segment ends at one emitter, so the model applies one connection loss per segment. The flow for successive segments is based on the remaining downstream nominal emitter flow.

The default coefficient is zero to preserve the earlier friction-only result. Supply a measured or manufacturer-supported K value for the specific connector geometry. Do not treat one generic K value as valid for every emitter, barb, take-off, or inline emitter design. The current interface uses one shared K value for all emitter connections along a lateral.

The pressure-distribution function accepts an optional `emitter_elevations_m` sequence with one elevation per emitter, measured in metres relative to the lateral inlet. Positive values represent uphill locations and reduce local pressure. Negative values represent downhill locations and increase local pressure. When omitted, all elevations default to zero, preserving the horizontal-lateral result. Elevation changes affect pressure distribution, not friction head loss. The detailed pressure-analysis function reports friction and connection head loss separately from the resulting emitter pressures.

## 3. Local losses in upstream pipes

For upstream fittings and components represented by a combined loss coefficient, the engine uses:

\[
h_m = K\frac{V^2}{2g}
\]

Where:

- \(h_m\): local head loss, metres.
- \(K\): combined dimensionless local-loss coefficient.
- \(V\): mean velocity in the pipe, metres per second.
- \(g\): gravitational acceleration, 9.80665 metres per second squared.

The velocity is calculated from the pipe's actual internal cross-sectional area:

\[
V = \frac{Q}{A}, \qquad A = \frac{\pi D^2}{4}
\]

The system-curve implementation applies this K-factor loss to the single upstream pipe described by its inputs. The coefficient must represent the fittings and components included in that upstream section. Do not use this term to imply that emitter-connection losses inside the laterals are already included.

## 4. Pressure and pump head

The conversion between pressure and water head uses:

\[
H_p = 10.197162\,P
\]

Where \(P\) is pressure in bar and \(H_p\) is the equivalent water head in metres.

The current required pump head model sums:

\[
H_{TDH} = \Delta z + H_p + h_f + h_m
\]

Where:

- \(\Delta z\): elevation difference between the source water level and the sector inlet. A positive value means the sector inlet is higher.
- \(H_p\): required pressure head at the sector manifold inlet.
- \(h_f\): friction loss in upstream pipes.
- \(h_m\): local losses in upstream fittings and components.

The upstream losses must stop at the sector inlet. Do not add lateral or manifold losses again if their effect is already represented in the required sector inlet pressure.

This simplified pump-head calculation does not explicitly include a difference in velocity head between the source and delivery points, nor does it independently model suction-side losses or all pump-station components. Include these terms when they are material to the installation.

## 5. Pressure-compensating emitter checks

The emitter pressure analysis compares calculated pressure values with the configured minimum and maximum operating pressures. The current default range of 1 to 4 bar is provisional. Replace it with the exact operating range from the selected emitter manufacturer's technical sheet.

The endpoint check compares inlet and outlet pressures. The detailed distribution function checks the calculated pressure at each emitter. These checks indicate pressure-range compliance. They are not, by themselves, a complete calculation of application uniformity, manufacturing variation, clogging, or actual emitter discharge.

## 6. High-frequency drip leaching estimate

For high-frequency drip irrigation, the package estimates the leaching fraction with:

\[
LR = \frac{EC_w}{2 EC_{e,max}}
\]

Where:

- \\(LR\\): estimated leaching fraction.
- \\(EC_w\\): electrical conductivity of irrigation water, dS/m.
- \\(EC_{e,max}\\): maximum tolerated soil saturation-extract electrical conductivity for the selected crop and yield target, dS/m.

The net irrigation depth including leaching is calculated as:

\[
I_n = \frac{I_c}{1-LR}
\]

The gross applied depth then divides this value by application efficiency. The function reports the additional leaching depth, volume, and estimated sector runtime.

This is a screening estimate for high-frequency drip irrigation. It assumes adequate drainage and a long-term salt balance. It does not model wetted fraction, soil texture, rainfall salt balance, shallow groundwater, or spatial salt distribution. Do not apply extra leaching water without confirming that drainage can remove the displaced salts. Use crop-specific salinity tolerance and laboratory water and soil analyses. The surface-irrigation equation is different and must not be substituted here.

## 7. Validation still required for detailed design

Before using results for construction or field operation, confirm:

1. Actual internal pipe diameters, not nominal outside diameters.
2. Pipe material and justified Hazen-Williams C values.
3. Emitter model, nominal discharge, pressure-discharge curve, and compensation range.
4. Emitter spacing and actual position of the first and last emitters.
5. Local-loss data for emitter connectors and upstream fittings.
6. Ground elevations at the source, pump, manifold, and along laterals.
7. Filter, valve, meter, backflow, and other equipment losses.
8. Pump curve and operating point at the calculated flow and head.

## References

1. U.S. Army Corps of Engineers, *Liquid Process Piping*, EM 1110-1-4008. Discusses Hazen-Williams use and its empirical limits. https://www.publications.usace.army.mil/portals/76/publications/engineermanuals/em_1110-1-4008.pdf
2. University of Florida IFAS Extension, *Hydraulic Considerations for Citrus Microirrigation Systems*, CH156. Describes the multiple-outlet reduction factor for laterals with regularly spaced outlets. https://ask.ifas.ufl.edu/publication/CH156
3. Provenzano, G., Pumo, D., and Di Dio, P. (2005). “Simplified Procedure to Evaluate Head Losses in Drip Irrigation Laterals.” *Journal of Irrigation and Drainage Engineering*, 131(6), 525-532. https://doi.org/10.1061/(ASCE)0733-9437(2005)131:6(525)
4. Provenzano, G. and Pumo, D. (2006). “Experimental Analysis of Local Pressure Losses for Microirrigation Laterals.” *Journal of Irrigation and Drainage Engineering*. https://ascelibrary.org/doi/full/10.1061/(ASCE)0733-9437(2006)132:2(193)
5. Stern, F., University of Iowa, *Mechanics of Fluids and Transport Processes*, Chapter 8. Defines minor head loss as K times velocity head. https://stern.lab.uiowa.edu/sites/stern.lab.uiowa.edu/files/2025-02/Chapter8.pdf
6. USDA Natural Resources Conservation Service, *National Engineering Handbook*, Part 623, Chapter 7, Microirrigation. Covers emitter pressure-discharge relationships and microirrigation hydraulic design. https://directives.nrcs.usda.gov/sites/default/files2/1712930539/25340.pdf


## 8. Parallel filtration-unit capacity estimate

The filter-capacity helper estimates the count of identical filters installed in parallel:

`N = ceil(Qd × Sf / Qr)`

Where Qd is the design flow, Sf is a user-supplied safety factor of at least 1, and Qr is the manufacturer's rated flow per filter. The function reports the recommended count, flow per unit, aggregate rated capacity, spare rated capacity, and capacity utilization.

The rated flow must correspond to the selected filtration grade and actual source-water quality. The safety factor is an explicit design input, not a universal standard. This estimate does not calculate clean or dirty filter head loss, backwash flow, media depth, or screen/disc mesh. Obtain those values from the selected manufacturer's technical data and include filter losses in the system curve.

## 9. Component and filtration-train head loss

For a component with a manufacturer reference point, the helper estimates:

`h = h_ref × (Q / Q_ref)^n`

Here h_ref is the reference head loss at reference flow Q_ref, Q is the operating flow, and n is the manufacturer's exponent. The default exponent of 2 is an approximation only. Prefer the manufacturer's pressure-loss curve or stated equation over this approximation.

For components installed in series, the filtration-train helper calculates each component loss at the common flow and sums the losses. The result is reported in metres of water and bar.

Use manufacturer data for the selected filter type, filtration grade, water quality, and operating condition. Clean and dirty filter losses differ. Include the appropriate operating loss in the system curve, and avoid counting the same equipment loss twice. The helper does not model backwash, clogging progression, valve settings, or transient effects.



## 10. Net positive suction head available

The suction-side helper calculates:

`NPSHa = (Patm - Pv) × 10.197162 + hs - hfs`

Where Patm is local atmospheric absolute pressure in bar, Pv is water vapor absolute pressure at the operating temperature in bar, hs is static suction head in metres, and hfs is the total suction-side friction and local head loss in metres. Static suction head is positive when the source free surface is above the pump datum and negative for suction lift. The conversion assumes water head at the standard reference density represented by the package pressure conversion.

Both pressure inputs must be absolute. Do not enter gauge pressure. Use local atmospheric pressure at the site elevation and vapor pressure at the actual water temperature. If manufacturer NPSHr is supplied at the operating flow, the function reports NPSHa minus NPSHr and whether the available value meets the stated requirement. The function does not impose a universal safety margin. An optional project-specific `minimum_npsh_margin_m` input checks NPSHa minus NPSHr against the design margin selected from the pump manufacturer's guidance and project conditions. If NPSHr is unavailable at the operating flow, the margin check remains unassessed. This does not account for transient conditions or replace the manufacturer's installation limits. Evaluate the lowest source-water level and highest operating temperature.



## Branched network root-node demand

A local demand at the root node is permitted and contributes to total network demand and pump flow. This demand is located at the root boundary, so it does not pass through any downstream pipe. Each pipe carries only the sum of demands at its downstream node and all nodes below it. Use a root-node demand only when consumers are physically connected at the supply boundary; otherwise assign their demand to the appropriate downstream node.


## Branched-network pressure and velocity bounds

The steady-state tree-network model reports the minimum and maximum calculated node pressure and the minimum and maximum calculated pipe velocity. Optional project-specific limits are available through `minimum_node_pressure_bar`, `maximum_node_pressure_bar`, `minimum_pipe_velocity_m_s`, and `maximum_pipe_velocity_m_s`. The integrated pump operating-point analysis passes these limits through to the network recalculation at the interpolated operating flow.

No universal upper pressure or velocity threshold, nor a universal minimum velocity, is imposed. Select limits from pipe pressure ratings, emitter and component requirements, water quality, flushing strategy, and project design criteria. A supplied limit is checked and reported as passed or failed. An omitted limit is reported as not assessed. Minimum pipe velocity is evaluated over all modeled pipes, including zero-flow branches, so include only pipes intended to carry flow during the assessed operating configuration.


## Per-pipe working-pressure rating

Each branched-network pipe optionally accepts `maximum_working_pressure_bar`, representing the maximum allowable working pressure supplied for the selected pipe product and applicable operating temperature. The model compares the greater of the calculated pressures at the pipe's upstream and downstream nodes with this rating. It reports the operating maximum, remaining pressure margin, and compliance per pipe. Any pipe exceeding its supplied rating fails the network hydraulic criteria and the integrated pump operating-point assessment.

This is a steady-state pressure check. It does not calculate water hammer, surge, cyclic fatigue, temperature derating, or installation-specific allowable pressure. Apply the manufacturer's pressure-temperature rating and relevant local design requirements before entering the value. Assess surge separately where fast valve closure, pump trips, check-valve action, or long pipelines create transient risk. Do not treat nominal PN as a complete surge assessment.


## Upstream series losses: filters, valves, and treatment equipment

The pump operating analysis accepts `upstream_series_components` for components installed in series between the pump reference point and the network root. Each component uses manufacturer reference data: `name`, `rated_flow_lph`, `reference_head_loss_m`, and optional `exponent`. The same existing component-loss calculation is used for filters, control valves, and treatment equipment. Each listed component carries the same flow, and its loss is added once to the system curve at every flow point and recalculated at the pump operating point.

The older `filtration_components` argument remains supported for backward compatibility. Supply one argument or the other, never both. Use `upstream_local_loss_coefficient` for fittings and valves represented by a K coefficient. Do not represent the same valve in both inputs. For filters, enter the design differential pressure at the selected dirty-filter condition when sizing the pump, using manufacturer data for the relevant flow. Clean-filter-only data do not represent the dirty design condition.

These component losses apply only to the upstream path to the network root. Losses already represented by network pipe data or sector pressure requirements must not be entered again. The power-law reference model is limited to the manufacturer's stated operating range and does not simulate backwash transients or changing clogging state.
