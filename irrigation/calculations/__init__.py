
"""
Hydraulic calculation modules for drip irrigation networks.
"""

from .flow import calculate_total_flow

from .emitters import (
    calculate_total_emitters,
    calculate_tree_zone_flow,
)

from .pressure_loss import (
    calculate_hazen_williams_head_loss,
)

from .units import (
    liters_per_hour_to_cubic_meters_per_second,
    cubic_meters_per_second_to_liters_per_hour,
    bar_to_meters_of_water,
    meters_of_water_to_bar,
)

from .dripline import (
    calculate_dripline_head_loss,
    calculate_pressure_at_each_emitter,
)

from .emitter_pressure import (
    EmitterPressureRange,
    is_pressure_in_compensation_range,
    check_dripline_pressure,
    analyze_dripline_pressure,
    analyze_emitter_pressure_distribution,
    analyze_dripline_emitter_pressures,
    analyze_non_compensating_dripline,
    analyze_emitter_flow_distribution,
)

from .manifold import (
    calculate_manifold_total_flow,
    calculate_manifold_head_loss,
    calculate_manifold_segment_head_losses,
    calculate_manifold_hydraulic_profile,
    calculate_pressure_at_each_lateral_takeoff,
)

from .irrigation_sector import (
    analyze_irrigation_sector,
)

from .pump_curve import (
    validate_pump_curve,
    validate_system_curve,
    find_pump_operating_point,
)

from .npsh import (
    calculate_npsh_available,
)

from .pump_head import (
    calculate_required_pump_head,
    calculate_sector_pump_requirement,
)

from .pump_data import (
    validate_pump_data,
)

from .pump_power import (
    calculate_pump_power,
)

from .pumping_energy import (
    calculate_pumping_energy_cost,
)

from .operating_analysis import (
    analyze_pump_operation,
    analyze_pump_system,
)

from .sector_pump_compatibility import (
    analyze_sector_pump_compatibility,
)

from .network import (
    analyze_branched_pipe_network,
)

from .network_operating_analysis import (
    analyze_branched_network_pump_operation,
)

from .system_curve import (
    build_system_curve,
)

from .pipe_diameter_comparison import (
    compare_pipe_diameters,
)

from .pipe_economic_comparison import (
    compare_pipe_diameter_economics,
)

from .pipe_economic_sensitivity import (
    analyze_pipe_economic_sensitivity,
)

from .pipe_specifications import (
    calculate_pipe_internal_diameter,
    assess_pipe_pressure_rating,
    analyze_pipe_specification,
)

from .pipe_velocity import (
    calculate_pipe_velocity,
    assess_pipe_velocity,
)

from .pipe_diameter_report import (
    build_pipe_diameter_report,
)

from .pipe_diameter_decision import (
    analyze_pipe_diameter_decision,
)

from .pipe_lifecycle_cost import (
    analyze_pipe_lifecycle_cost,
)

from .pipe_diameter_payback import (
    analyze_pipe_diameter_payback,
)

from .eto import (
    calculate_fao56_et0,
)

from .crop_water import (
    calculate_crop_water_requirements,
)

from .design_workflow import (
    design_drip_irrigation_system,
    design_irrigation_sectors,
    schedule_irrigation_sectors,
    plan_daily_irrigation_from_crops,
    plan_daily_irrigation_from_weather,
    plan_daily_irrigation_from_salinity,
    analyze_salinity_sensitivity,
    plan_irrigation_from_soil_water,
    build_irrigation_calendar,
    build_irrigation_decision_summary,
    compare_soil_water_and_salinity_plans,
)


from .drip_wetted_root_zone import (
    assess_drip_wetted_root_zone,
)


from .soil_water import (
    calculate_irrigation_trigger,
    assess_soil_moisture_trigger,
    plan_irrigation_from_measured_soil_moisture,
    calculate_root_zone_average_vwc,
    calculate_volume_weighted_root_zone_vwc,
    assess_spatial_root_zone_sensor_distribution,
    plan_irrigation_from_sensor_layers,
    map_soil_moisture_assessments_to_sector_decisions,
)


from .leaching import (
    calculate_drip_leaching_requirement,
)


from .dripline_flushing import (
    calculate_dripline_flushing_requirement,
)


from .filtration import (
    calculate_filter_capacity_requirement,
    assess_filter_pressure_drop,
    calculate_filter_backwash_water_demand,
)


from .water_quality import (
    calculate_irrigation_water_quality,
)

from .water_blending import (
    calculate_irrigation_water_blend,
)


from .blend_volume import (
    calculate_irrigation_blend_volumes,
)


from .component_losses import (
    calculate_component_head_loss,
    calculate_filtration_train_head_loss,
)


from .crop_salinity import (
    calculate_crop_specific_drip_leaching_plan,
)


from .blended_water_chemistry import (
    calculate_blended_water_chemistry,
)


from .irrigation_nitrogen import (
    calculate_irrigation_nitrogen_contribution,
    convert_nitrate_ion_to_nitrate_n,
)


from .drip_clogging import (
    assess_drip_emitter_clogging_potential,
)


from .ion_concentration import (
    convert_irrigation_ion_concentration,
)


from .ec_temperature import (
    correct_irrigation_ec_temperature,
)


from .field_irrigation import (
    assess_field_irrigation_application,
)


from .effective_rainfall import (
    estimate_monthly_effective_rainfall,
    calculate_monthly_irrigation_from_rainfall,
)


from .field_uniformity import (
    assess_field_distribution_uniformity,
)


from .fertigation import (
    calculate_fertigation_injection_rate,
)


from .daily_water_balance import (
    calculate_daily_root_zone_water_balance,
)


from .network_flushing import (
    calculate_network_flushing_plan,
)


from .irrigation_event import (
    assess_metered_irrigation_event,
)


from .limited_water_allocation import (
    allocate_limited_irrigation_water,
)


from .reservoir_balance import (
    simulate_irrigation_reservoir_balance,
)


from .water_meter import (
    assess_water_meter_accuracy,
)


from .reservoir_evaporation import (
    calculate_reservoir_evaporation_loss,
)


from .reservoir_level import (
    calculate_reservoir_volume_from_level,
)

from .rainwater_harvesting import (
    estimate_rainwater_harvesting_yield,
)

from .borehole_test import (
    assess_borehole_pumping_test,
)

from .runoff_calibration import (
    estimate_catchment_runoff_coefficient,
)

from .step_drawdown import (
    analyze_step_drawdown_test,
)


from .reservoir_sizing import (
    calculate_irrigation_reservoir_capacity,
)

from .measured_pump_efficiency import (
    assess_measured_pump_efficiency,
)

from .runoff_events import (
    analyze_catchment_runoff_events,
)

from .well_specific_capacity import (
    assess_well_specific_capacity_trend,
)


from .salt_load import (
    calculate_irrigation_salt_load,
)

from .salt_balance import (
    calculate_irrigation_salt_balance,
)

from .infiltration_test import (
    analyze_soil_infiltration_test,
)

from .application_rate import (
    calculate_irrigation_application_rate,
)


from .metered_depth import (
    assess_metered_irrigation_depth,
)

from .sensor_calibration import (
    calibrate_soil_moisture_sensor,
    apply_soil_moisture_sensor_calibration,
)

from .gravimetric_water import (
    convert_gravimetric_to_volumetric_water_content,
)

from .bulk_density import (
    calculate_soil_bulk_density,
)

from .gravimetric_soil_water import (
    calculate_available_soil_water_from_gravimetric,
)


from .gravimetric_content import (
    calculate_gravimetric_water_content,
)

from .particle_density import (
    calculate_soil_particle_density_from_pycnometer,
)

from .kostiakov import (
    fit_kostiakov_infiltration_model,
)

from .runtime_from_depth import (
    calculate_irrigation_runtime_from_target_depth,
)

from .tds_estimation import (
    estimate_tds_from_electrical_conductivity,
)


from .water_ec_trend import (
    analyze_irrigation_water_ec_trend,
)

from .crop_coefficient import (
    interpolate_crop_coefficient,
)

from .water_stress import (
    calculate_fao56_water_stress_coefficient,
)

from .dual_kc import (
    calculate_fao56_dual_kc_crop_et,
)

from .drip_wetted_fraction import (
    calculate_drip_wetted_fraction,
)

from .point_emitter_wetted_fraction import (
    calculate_isolated_emitter_bulb_wetted_fraction,
)


from .drip_wetted_depth import (
    calculate_drip_wetted_zone_application_depth,
)

from .emitter_uniformity import (
    assess_emitter_flow_uniformity,
)

from .emitter_nominal import (
    assess_emitter_discharge_against_nominal,
)

from .emitter_pressure_fit import (
    fit_emitter_pressure_exponent,
)

from .field_pressure import (
    assess_field_pressure_uniformity,
)


from .filter_cleaning import (
    assess_filter_cleaning_effectiveness,
)

from .filter_pressure_trend import (
    analyze_filter_pressure_drop_trend,
)

from .yield_response import (
    estimate_crop_yield_response_to_water_deficit,
)

from .water_productivity import (
    calculate_crop_water_productivity,
)

from .emitter_flow_measurement import (
    calculate_emitter_flow_from_collected_volume,
)


from .emitter_flow_prediction import (
    predict_emitter_flow_at_pressure,
)

from .fertigation_stock import (
    calculate_fertigation_stock_solution,
)

from .fertigation_injector import (
    assess_fertigation_injector_flow,
)

from .actual_fertigation import (
    calculate_actual_fertigation_concentration,
)

from .reservoir_operation import (
    simulate_reservoir_daily_operation,
)


from .reservoir_evaporation import (
    estimate_reservoir_evaporation,
)

from .rainwater_harvesting import (
    calculate_rainwater_harvesting_inflow,
)

from .reservoir_geometry import (
    calculate_reservoir_volume_from_geometry,
)

from .reservoir_seepage import (
    estimate_reservoir_seepage_loss,
)

from .spillway import (
    calculate_rectangular_spillway_flow,
)

from .spillway_sizing import (
    calculate_required_rectangular_spillway_width,
)

from .spillway_capacity import (
    assess_spillway_capacity,
)

from .reservoir_sediment import (
    estimate_reservoir_sediment_capacity_loss,
)

from .reservoir_usable_storage import (
    calculate_reservoir_usable_storage,
)

from .rainwater_reservoir import (
    simulate_rainwater_reservoir_supply,
)

from .reservoir_sediment_trend import (
    analyze_reservoir_sediment_accumulation,
)

from .reservoir_dredging import (
    estimate_reservoir_dredging_cost,
)

from .reservoir_sediment_deposition import (
    estimate_reservoir_sediment_deposition,
)


from .drip_wetted_depth_profile import (
    assess_depth_resolved_wetted_root_zone,
)


from .complete_plan_report import (
    build_complete_plan_report,
)


from .complete_plan_input import CompletePlanInput
