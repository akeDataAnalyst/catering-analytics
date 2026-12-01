from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd


def get_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _build_dimensions(start_date: str = "2025-01-01", days: int = 90) -> dict[str, pd.DataFrame]:
    base_dt = datetime.fromisoformat(start_date)
    dates = [base_dt + timedelta(days=i) for i in range(days)]

    dim_date = pd.DataFrame(
        [
            {
                "date_id": int(d.strftime("%Y%m%d")),
                "full_date": d.strftime("%Y-%m-%d"),
                "year": d.year,
                "quarter": (d.month - 1) // 3 + 1,
                "month": d.month,
                "month_name": d.strftime("%B"),
                "day_of_month": d.day,
                "day_of_week": d.isoweekday(),
                "day_name": d.strftime("%A"),
                "is_weekend": d.isoweekday() in (5, 6),
                "peak_travel_flag": d.isoweekday() in (4, 5, 6, 7) or d.month in (7, 8, 12),
            }
            for d in dates
        ]
    )

    dim_airline = pd.DataFrame(
        [
            {"airline_id": "AL01", "airline_code": "EK", "airline_name": "Emirates", "alliance": "None", "service_tier": "Full-Service Global"},
            {"airline_id": "AL02", "airline_code": "FZ", "airline_name": "flydubai", "alliance": "None", "service_tier": "Hybrid / Regional"},
            {"airline_id": "AL03", "airline_code": "LH", "airline_name": "Lufthansa", "alliance": "Star Alliance", "service_tier": "Full-Service International"},
            {"airline_id": "AL04", "airline_code": "AF", "airline_name": "Air France", "alliance": "SkyTeam", "service_tier": "Full-Service International"},
        ]
    )

    dim_airport = pd.DataFrame(
        [
            {"airport_id": "AP01", "iata_code": "DXB", "airport_name": "Dubai International", "city": "Dubai", "country": "UAE", "region": "Middle East"},
            {"airport_id": "AP02", "iata_code": "LHR", "airport_name": "London Heathrow", "city": "London", "country": "United Kingdom", "region": "Europe"},
            {"airport_id": "AP03", "iata_code": "FRA", "airport_name": "Frankfurt Airport", "city": "Frankfurt", "country": "Germany", "region": "Europe"},
            {"airport_id": "AP04", "iata_code": "BAH", "airport_name": "Bahrain International", "city": "Manama", "country": "Bahrain", "region": "GCC"},
            {"airport_id": "AP05", "iata_code": "BOM", "airport_name": "Chhatrapati Shivaji Maharaj Intl", "city": "Mumbai", "country": "India", "region": "South Asia"},
            {"airport_id": "AP06", "iata_code": "SIN", "airport_name": "Singapore Changi", "city": "Singapore", "country": "Singapore", "region": "Asia Pacific"},
        ]
    )

    dim_route = pd.DataFrame(
        [
            {"route_id": "RT01", "origin_iata": "DXB", "destination_iata": "LHR", "route_code": "DXB-LHR", "haul_type": "Long-Haul", "flight_band": "Day", "distance_km": 5476},
            {"route_id": "RT02", "origin_iata": "DXB", "destination_iata": "LHR", "route_code": "DXB-LHR-N", "haul_type": "Long-Haul", "flight_band": "Late-Night", "distance_km": 5476},
            {"route_id": "RT03", "origin_iata": "DXB", "destination_iata": "FRA", "route_code": "DXB-FRA", "haul_type": "Medium-Haul", "flight_band": "Day", "distance_km": 4842},
            {"route_id": "RT04", "origin_iata": "DXB", "destination_iata": "BAH", "route_code": "DXB-BAH", "haul_type": "Short-Haul", "flight_band": "Evening", "distance_km": 484},
            {"route_id": "RT05", "origin_iata": "DXB", "destination_iata": "BOM", "route_code": "DXB-BOM", "haul_type": "Short-Haul", "flight_band": "Late-Night", "distance_km": 1931},
            {"route_id": "RT06", "origin_iata": "DXB", "destination_iata": "SIN", "route_code": "DXB-SIN", "haul_type": "Long-Haul", "flight_band": "Late-Night", "distance_km": 5844},
        ]
    )

    dim_aircraft = pd.DataFrame(
        [
            {"aircraft_id": "AC01", "aircraft_type": "A380-800", "body_type": "Wide-Body", "seat_capacity": 489, "galley_zone_count": 6},
            {"aircraft_id": "AC02", "aircraft_type": "B777-300ER", "body_type": "Wide-Body", "seat_capacity": 354, "galley_zone_count": 5},
            {"aircraft_id": "AC03", "aircraft_type": "B737-MAX8", "body_type": "Narrow-Body", "seat_capacity": 166, "galley_zone_count": 2},
            {"aircraft_id": "AC04", "aircraft_type": "A350-900", "body_type": "Wide-Body", "seat_capacity": 312, "galley_zone_count": 4},
        ]
    )

    dim_cabin_class = pd.DataFrame(
        [
            {"cabin_id": "CB01", "cabin_code": "F", "cabin_name": "First", "service_standard": "A la Carte Fine Dining"},
            {"cabin_id": "CB02", "cabin_code": "J", "cabin_name": "Business", "service_standard": "Multi-Course Premium"},
            {"cabin_id": "CB03", "cabin_code": "Y", "cabin_name": "Economy", "service_standard": "Trayed Main & Snack"},
        ]
    )

    dim_meal_type = pd.DataFrame(
        [
            {"meal_type_id": "MT01", "meal_code": "REG", "meal_name": "Regular Cabin Meal", "is_special_meal": False, "dietary_category": "Standard"},
            {"meal_type_id": "MT02", "meal_code": "VGML", "meal_name": "Vegetarian Vegan Meal", "is_special_meal": True, "dietary_category": "Plant-Based"},
            {"meal_type_id": "MT03", "meal_code": "GFML", "meal_name": "Gluten-Free Meal", "is_special_meal": True, "dietary_category": "Medical / Allergen"},
            {"meal_type_id": "MT04", "meal_code": "HNML", "meal_name": "Hindu Non-Vegetarian Meal", "is_special_meal": True, "dietary_category": "Religious"},
            {"meal_type_id": "MT05", "meal_code": "CHML", "meal_name": "Child Meal", "is_special_meal": True, "dietary_category": "Child"},
        ]
    )

    dim_menu_item = pd.DataFrame(
        [
            {"menu_item_id": "MN01", "menu_code": "J-INTL-01", "menu_name": "Herb Roasted Lamb & Saffron Rice", "cabin_code": "J", "meal_code": "REG", "standard_cost_aed": 48.0, "shelf_life_hours": 36},
            {"menu_item_id": "MN02", "menu_code": "Y-REG-01", "menu_name": "Spiced Chicken & Basmati Tray", "cabin_code": "Y", "meal_code": "REG", "standard_cost_aed": 18.5, "shelf_life_hours": 36},
            {"menu_item_id": "MN03", "menu_code": "F-LUX-01", "menu_name": "Wagyu Tenderloin & Truffle Jus", "cabin_code": "F", "meal_code": "REG", "standard_cost_aed": 95.0, "shelf_life_hours": 24},
            {"menu_item_id": "MN04", "menu_code": "SP-VGML-01", "menu_name": "Mediterranean Quinoa & Chickpea Bowl", "cabin_code": "Y", "meal_code": "VGML", "standard_cost_aed": 22.0, "shelf_life_hours": 30},
            {"menu_item_id": "MN05", "menu_code": "SP-GFML-01", "menu_name": "Grilled Salmon & Steamed Greens", "cabin_code": "J", "meal_code": "GFML", "standard_cost_aed": 52.0, "shelf_life_hours": 24},
            {"menu_item_id": "MN06", "menu_code": "SP-HNML-01", "menu_name": "Masala Chicken & Jeera Pilaf", "cabin_code": "Y", "meal_code": "HNML", "standard_cost_aed": 20.5, "shelf_life_hours": 30},
            {"menu_item_id": "MN07", "menu_code": "SP-CHML-01", "menu_name": "Mini Pasta & Fruit Cup Box", "cabin_code": "Y", "meal_code": "CHML", "standard_cost_aed": 19.0, "shelf_life_hours": 30},
        ]
    )

    dim_supplier = pd.DataFrame(
        [
            {"supplier_id": "SP01", "supplier_name": "Al Rawabi Poultry & Proteins", "supply_category": "Proteins", "origin_country": "UAE", "lead_time_days": 2, "contract_tier": "Tier-1"},
            {"supplier_id": "SP02", "supplier_name": "Gulf Fresh Produce Co.", "supply_category": "Fresh Produce", "origin_country": "UAE", "lead_time_days": 1, "contract_tier": "Tier-1"},
            {"supplier_id": "SP03", "supplier_name": "Emirates Specialty Bakery", "supply_category": "Bakery & Dry Goods", "origin_country": "UAE", "lead_time_days": 2, "contract_tier": "Tier-2"},
            {"supplier_id": "SP04", "supplier_name": "Nordic Cold-Chain Provisions", "supply_category": "Specialty & Seafood", "origin_country": "Norway", "lead_time_days": 5, "contract_tier": "Tier-2"},
        ]
    )

    dim_cost_centre = pd.DataFrame(
        [
            {"cost_centre_id": "CC01", "cost_centre_code": "CC-HOT-01", "cost_centre_name": "Hot Kitchen & Galley Prep", "department": "Food Production", "location_hub": "DXB Hub"},
            {"cost_centre_id": "CC02", "cost_centre_code": "CC-SPML-02", "cost_centre_name": "Special Meals Unit", "department": "Dietary & Special Ops", "location_hub": "DXB Hub"},
            {"cost_centre_id": "CC03", "cost_centre_code": "CC-ASSY-03", "cost_centre_name": "Tray Assembly & Chilling", "department": "Assembly & Cold Chain", "location_hub": "DXB Hub"},
            {"cost_centre_id": "CC04", "cost_centre_code": "CC-RAMP-04", "cost_centre_name": "High-Loader & Ramp Dispatch", "department": "Ramp Logistics", "location_hub": "DXB Hub"},
        ]
    )

    return {
        "dim_date": dim_date,
        "dim_airline": dim_airline,
        "dim_airport": dim_airport,
        "dim_route": dim_route,
        "dim_aircraft": dim_aircraft,
        "dim_cabin_class": dim_cabin_class,
        "dim_meal_type": dim_meal_type,
        "dim_menu_item": dim_menu_item,
        "dim_supplier": dim_supplier,
        "dim_cost_centre": dim_cost_centre,
    }


def generate_ekfc_raw_data(
    output_dir: Path | None = None,
    seed: int = 42,
    start_date: str = "2025-01-01",
    days: int = 90,
) -> dict[str, pd.DataFrame]:
    """Generate simulated EKFC catering dimension and fact CSVs with realistic anomalies."""
    rng = np.random.default_rng(seed)
    raw_dir = output_dir or (get_project_root() / "data" / "raw")
    raw_dir.mkdir(parents=True, exist_ok=True)

    dims = _build_dimensions(start_date=start_date, days=days)
    dates_df = dims["dim_date"]
    routes_df = dims["dim_route"]
    aircraft_df = dims["dim_aircraft"]
    cabins_df = dims["dim_cabin_class"]
    meals_df = dims["dim_meal_type"]
    menus_df = dims["dim_menu_item"]
    suppliers_df = dims["dim_supplier"]
    cost_centres_df = dims["dim_cost_centre"]

    flight_rows = []
    flight_fact_rows = []
    order_rows = []
    uplift_rows = []
    consumption_rows = []
    cost_rows = []
    waste_rows = []

    flight_counter = 1
    order_counter = 1
    uplift_counter = 1
    cons_counter = 1
    cost_counter = 1
    waste_counter = 1

    for _, drow in dates_df.iterrows():
        f_date = datetime.fromisoformat(drow["full_date"])
        date_id = int(drow["date_id"])

        # 6 daily flights across routes/aircraft/airlines
        for idx in range(6):
            route = routes_df.iloc[idx % len(routes_df)]
            ac = aircraft_df.iloc[idx % len(aircraft_df)]
            airline_id = "AL01" if idx < 3 else ("AL02" if idx == 3 else ("AL03" if idx == 4 else "AL04"))

            flight_id = f"FL{flight_counter:05d}"
            flight_counter += 1

            dep_hour = 22 if route["flight_band"] == "Late-Night" else (18 if route["flight_band"] == "Evening" else 9)
            sched_dep = f_date.replace(hour=dep_hour, minute=int(rng.integers(0, 55)))
            delay_min = int(max(0, rng.normal(12 if route["flight_band"] == "Late-Night" else 6, 14)))
            act_dep = sched_dep + timedelta(minutes=delay_min)
            turnaround_mins = int(rng.integers(55, 110) if route["flight_band"] == "Late-Night" else rng.integers(85, 160))

            flight_rows.append(
                {
                    "flight_id": flight_id,
                    "flight_number": f"EK{100 + idx * 17}",
                    "flight_date": drow["full_date"],
                    "airline_id": airline_id,
                    "route_id": route["route_id"],
                    "aircraft_id": ac["aircraft_id"],
                    "sched_departure": sched_dep.strftime("%Y-%m-%d %H:%M:%S"),
                    "actual_departure": act_dep.strftime("%Y-%m-%d %H:%M:%S"),
                    "turnaround_mins": turnaround_mins,
                    "flight_status": "Delayed" if delay_min > 25 else "On-Time",
                }
            )

            cap = int(ac["seat_capacity"])
            load_factor = float(np.clip(rng.normal(0.84 if drow["peak_travel_flag"] else 0.78, 0.06), 0.55, 0.98))
            pax_total = int(round(cap * load_factor))

            if ac["body_type"] == "Wide-Body":
                first_pax = int(round(pax_total * 0.04)) if ac["aircraft_type"] == "A380-800" else 0
                bus_pax = int(round(pax_total * 0.18))
                econ_pax = max(0, pax_total - first_pax - bus_pax)
            else:
                first_pax = 0
                bus_pax = int(round(pax_total * 0.10))
                econ_pax = max(0, pax_total - bus_pax)

            flight_fact_rows.append(
                {
                    "flight_fact_id": f"FF{flight_counter:06d}",
                    "flight_id": flight_id,
                    "date_id": date_id,
                    "airline_id": airline_id,
                    "route_id": route["route_id"],
                    "aircraft_id": ac["aircraft_id"],
                    "passenger_count": pax_total,
                    "first_pax": first_pax,
                    "business_pax": bus_pax,
                    "economy_pax": econ_pax,
                    "load_factor_pct": round(load_factor * 100.0, 2),
                    "departure_delay_m": delay_min,
                }
            )

            cabin_pax_map = {"CB01": first_pax, "CB02": bus_pax, "CB03": econ_pax}

            for _, crow in cabins_df.iterrows():
                c_id = crow["cabin_id"]
                c_code = crow["cabin_code"]
                c_pax = cabin_pax_map[c_id]
                if c_pax <= 0:
                    continue

                # Regular meal order + 1-2 special meals
                reg_meal = meals_df[meals_df["meal_code"] == "REG"].iloc[0]
                sp_meals = meals_df[meals_df["is_special_meal"]].sample(n=2, random_state=int(rng.integers(1, 100000)))

                selected_meals = [(reg_meal, max(1, int(round(c_pax * 0.88))))]
                for _, sp in sp_meals.iterrows():
                    sp_qty = max(1, int(round(c_pax * float(rng.uniform(0.03, 0.08)))))
                    selected_meals.append((sp, sp_qty))

                for mrow, base_demand in selected_meals:
                    is_sp = bool(mrow["is_special_meal"])
                    # Special meals on certain routes have higher forecast error & last-minute changes
                    err_sigma = 0.18 if (is_sp and route["route_code"] in ("DXB-LHR", "DXB-BOM", "DXB-SIN")) else 0.06
                    forecast_m = max(1, int(round(base_demand * float(rng.normal(1.0, err_sigma)))))
                    ordered_m = max(1, int(round(base_demand * float(rng.normal(1.02, 0.04)))))
                    fulfilled_m = max(0, ordered_m - int(rng.choice([0, 0, 0, 1, 2]) if is_sp else rng.choice([0, 0, 0, 0, 1])))
                    last_min_m = int(rng.integers(15, 240) if is_sp else rng.integers(0, 60))

                    order_id = f"MO{order_counter:07d}"
                    order_counter += 1
                    menu_match = menus_df[menus_df["cabin_code"] == c_code]
                    menu_id = menu_match.iloc[0]["menu_item_id"] if not menu_match.empty else "MN02"
                    std_unit_cost = float(menu_match.iloc[0]["standard_cost_aed"]) if not menu_match.empty else 20.0

                    order_rows.append(
                        {
                            "meal_order_id": order_id,
                            "flight_id": flight_id,
                            "date_id": date_id,
                            "airline_id": airline_id,
                            "route_id": route["route_id"],
                            "cabin_id": c_id,
                            "meal_type_id": mrow["meal_type_id"],
                            "menu_item_id": menu_id,
                            "special_meal_flag": is_sp,
                            "forecast_meals": forecast_m,
                            "ordered_meals": ordered_m,
                            "fulfilled_meals": fulfilled_m,
                            "last_min_change_m": last_min_m,
                        }
                    )

                    # Uplift: Business class on DXB-LHR has deliberate over-catering (~12% buffer)
                    over_buffer = 1.12 if (c_code == "J" and "DXB-LHR" in route["route_code"]) else float(rng.uniform(0.99, 1.05))
                    planned_m = max(1, fulfilled_m)
                    loaded_m = max(1, int(round(planned_m * over_buffer)))
                    cutoff_mins = int(rng.integers(25, 95))
                    on_time_load = bool(cutoff_mins >= 35 and delay_min <= 35)
                    uplift_ts = sched_dep - timedelta(minutes=cutoff_mins)

                    uplift_rows.append(
                        {
                            "uplift_id": f"UP{uplift_counter:07d}",
                            "flight_id": flight_id,
                            "date_id": date_id,
                            "cabin_id": c_id,
                            "meal_type_id": mrow["meal_type_id"],
                            "cost_centre_id": "CC02" if is_sp else "CC04",
                            "planned_meals": planned_m,
                            "loaded_meals": loaded_m,
                            "uplift_timestamp": uplift_ts.strftime("%Y-%m-%d %H:%M:%S"),
                            "cutoff_minutes": cutoff_mins,
                            "on_time_flag": on_time_load,
                        }
                    )
                    uplift_counter += 1

                    # Consumption & waste: Late-night flights have higher waste
                    base_cons_rate = 0.72 if route["flight_band"] == "Late-Night" else (0.84 if c_code == "J" else 0.86)
                    cons_rate = float(np.clip(rng.normal(base_cons_rate, 0.05), 0.50, 0.96))
                    consumed_m = min(loaded_m, int(round(loaded_m * cons_rate)))
                    remaining_m = max(0, loaded_m - consumed_m)

                    waste_share = 0.68 if route["flight_band"] == "Late-Night" else 0.45
                    discarded_m = int(round(remaining_m * float(np.clip(rng.normal(waste_share, 0.10), 0.15, 0.90))))
                    returned_m = max(0, remaining_m - discarded_m)
                    recovered_m = int(round(returned_m * 0.25))

                    consumption_rows.append(
                        {
                            "consumption_id": f"MC{cons_counter:07d}",
                            "flight_id": flight_id,
                            "date_id": date_id,
                            "cabin_id": c_id,
                            "meal_type_id": mrow["meal_type_id"],
                            "loaded_meals": loaded_m,
                            "consumed_meals": consumed_m,
                            "returned_meals": returned_m,
                            "discarded_meals": discarded_m,
                            "recovered_meals": recovered_m,
                        }
                    )
                    cons_counter += 1

                    if discarded_m > 0:
                        w_reason = (
                            "Late-Night Low Consumption"
                            if route["flight_band"] == "Late-Night"
                            else ("Cabin Over-Catering" if c_code == "J" else "Tray Return Discard")
                        )
                        w_weight_kg = round(discarded_m * float(rng.uniform(0.32, 0.48)), 2)
                        w_cost_aed = round(discarded_m * std_unit_cost * 0.85, 2)
                        waste_rows.append(
                            {
                                "waste_id": f"WS{waste_counter:07d}",
                                "flight_id": flight_id,
                                "date_id": date_id,
                                "cost_centre_id": "CC03",
                                "route_id": route["route_id"],
                                "cabin_id": c_id,
                                "meal_type_id": mrow["meal_type_id"],
                                "menu_item_id": menu_id,
                                "waste_stage": "Cabin Return",
                                "waste_reason": w_reason,
                                "waste_meals": discarded_m,
                                "waste_weight_kg": w_weight_kg,
                                "waste_cost_aed": w_cost_aed,
                            }
                        )
                        waste_counter += 1

                    std_total_aed = round(loaded_m * std_unit_cost, 2)
                    act_factor = float(rng.normal(1.06 if c_code == "J" and "DXB-LHR" in route["route_code"] else 1.01, 0.05))
                    act_total_aed = round(std_total_aed * act_factor, 2)
                    cost_rows.append(
                        {
                            "cost_id": f"CT{cost_counter:07d}",
                            "flight_id": flight_id,
                            "production_order": f"PO-{date_id}-{idx + 1:02d}",
                            "date_id": date_id,
                            "cost_centre_id": "CC01",
                            "airline_id": airline_id,
                            "route_id": route["route_id"],
                            "cabin_id": c_id,
                            "cost_category": "Food & Ingredients",
                            "standard_cost_aed": std_total_aed,
                            "actual_cost_aed": act_total_aed,
                            "currency": "AED",
                        }
                    )
                    cost_counter += 1

    # Labour table (daily shifts across cost centres)
    labour_rows = []
    labour_counter = 1
    shifts = [("Morning", 8.0), ("Afternoon", 8.0), ("Night", 8.0)]
    for _, drow in dates_df.iterrows():
        date_id = int(drow["date_id"])
        for s_name, base_hrs in shifts:
            for _, cc in cost_centres_df.iterrows():
                headcount = int(rng.integers(10, 22))
                planned_h = round(headcount * base_hrs, 2)
                ot_h = round(max(0.0, float(rng.normal(24.0 if s_name == "Night" else 11.0, 8.0))), 2)
                actual_h = round(planned_h + ot_h, 2)
                prod_rate = float(rng.normal(23.5 if s_name == "Night" else 27.5, 2.2))
                meals_prod = max(100, int(round(actual_h * prod_rate)))
                lab_cost = round(planned_h * 32.0 + ot_h * 48.0, 2)
                labour_rows.append(
                    {
                        "labour_id": f"LB{labour_counter:07d}",
                        "date_id": date_id,
                        "work_date": drow["full_date"],
                        "cost_centre_id": cc["cost_centre_id"],
                        "shift_name": s_name,
                        "production_area": cc["cost_centre_name"],
                        "team_code": f"TM-{cc['cost_centre_id']}-{s_name[:3].upper()}",
                        "planned_hours": planned_h,
                        "actual_hours": actual_h,
                        "overtime_hours": ot_h,
                        "meals_produced": meals_prod,
                        "labour_cost_aed": lab_cost,
                    }
                )
                labour_counter += 1

    # Supplier PO table
    supplier_rows = []
    po_counter = 1
    ingredients = [
        ("Chicken Breast Fillet", "SP01", "MN02", 16.5),
        ("Lamb Rack & Shoulder", "SP01", "MN01", 38.0),
        ("Baby Greens & Herbs", "SP02", "MN04", 11.0),
        ("Artisan Rolls & Wraps", "SP03", "MN02", 7.5),
        ("Atlantic Salmon Fillet", "SP04", "MN05", 44.0),
    ]
    for _, drow in dates_df.iloc[::2].iterrows():
        date_id = int(drow["date_id"])
        deliv_dt = datetime.fromisoformat(drow["full_date"])
        for ing_name, sp_id, menu_id, u_cost in ingredients:
            ord_kg = round(float(rng.uniform(180.0, 650.0)), 2)
            rej_kg = round(ord_kg * float(rng.uniform(0.005, 0.035)), 2)
            rec_kg = round(max(0.0, ord_kg - rej_kg), 2)
            tot_cost = round(rec_kg * u_cost, 2)
            supplier_rows.append(
                {
                    "supplier_fact_id": f"SF{po_counter:07d}",
                    "purchase_order_id": f"PO-{date_id}-{po_counter:04d}",
                    "supplier_id": sp_id,
                    "menu_item_id": menu_id,
                    "date_id": date_id,
                    "delivery_date": deliv_dt.strftime("%Y-%m-%d"),
                    "ingredient_name": ing_name,
                    "ordered_qty_kg": ord_kg,
                    "received_qty_kg": rec_kg,
                    "rejected_qty_kg": rej_kg,
                    "unit_cost_aed": u_cost,
                    "total_cost_aed": tot_cost,
                    "on_time_delivery": bool(rng.random() > 0.08),
                }
            )
            po_counter += 1

    tables: dict[str, pd.DataFrame] = {
        **dims,
        "dim_flight": pd.DataFrame(flight_rows),
        "fact_flight": pd.DataFrame(flight_fact_rows),
        "fact_meal_order": pd.DataFrame(order_rows),
        "fact_meal_uplift": pd.DataFrame(uplift_rows),
        "fact_meal_consumption": pd.DataFrame(consumption_rows),
        "fact_labour": pd.DataFrame(labour_rows),
        "fact_cost": pd.DataFrame(cost_rows),
        "fact_waste": pd.DataFrame(waste_rows),
        "fact_supplier": pd.DataFrame(supplier_rows),
    }

    # --- Inject realistic data quality issues for validation & reconciliation ---
    # 1. Duplicate flight records
    dup_flights = tables["dim_flight"].iloc[:5].copy()
    tables["dim_flight"] = pd.concat([tables["dim_flight"], dup_flights], ignore_index=True)

    # 2. Duplicate meal orders
    dup_orders = tables["fact_meal_order"].iloc[:8].copy()
    tables["fact_meal_order"] = pd.concat([tables["fact_meal_order"], dup_orders], ignore_index=True)

    # 3. Missing passenger counts
    tables["fact_flight"].loc[tables["fact_flight"].index[:6], "passenger_count"] = np.nan

    # 4. Invalid / negative meal quantities
    tables["fact_meal_uplift"].loc[tables["fact_meal_uplift"].index[:4], "loaded_meals"] = -5

    # 5. Orphaned flight_id in uplift & consumption
    tables["fact_meal_uplift"].loc[tables["fact_meal_uplift"].index[4:7], "flight_id"] = "FL99999"
    tables["fact_meal_consumption"].loc[tables["fact_meal_consumption"].index[:3], "flight_id"] = "FL99999"

    # 6. Inconsistent currencies (USD / EUR rows in fact_cost)
    tables["fact_cost"].loc[tables["fact_cost"].index[:5], "currency"] = "USD"
    tables["fact_cost"].loc[tables["fact_cost"].index[5:9], "currency"] = "EUR"

    # 7. Late-arriving uplift / consumption timestamps (post-departure)
    tables["fact_meal_uplift"].loc[tables["fact_meal_uplift"].index[7:10], "cutoff_minutes"] = -15
    tables["fact_meal_uplift"].loc[tables["fact_meal_uplift"].index[7:10], "on_time_flag"] = False

    for name, df in tables.items():
        df.to_csv(raw_dir / f"{name}.csv", index=False)

    return tables


if __name__ == "__main__":
    generated = generate_ekfc_raw_data()
    for table_name, df in generated.items():
        print(f"Generated {table_name}: {len(df):,} rows")