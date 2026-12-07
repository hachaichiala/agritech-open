"""Crop-specific salinity targets and drip leaching screening.

Crop ECe thresholds are transcribed from FAO Irrigation and Drainage Paper 29,
Rev. 1, Table 4. The FAO high-frequency drip screening equation is
LR = ECw / (2 * target ECe). This is a planning estimate, not a field model.
"""

import math
import unicodedata


# ECe (dS/m) targets at 100%, 90%, 75%, and 50% yield potential.
# Source: FAO Irrigation and Drainage Paper 29, Rev. 1, Table 4.
_CROP_ECE_TARGETS = {
    "date_palm": (4.0, 6.8, 11.0, 18.0),
    "grapefruit": (1.8, 2.4, 3.4, 4.9),
    "orange": (1.7, 2.3, 3.3, 4.8),
    "peach": (1.7, 2.2, 2.9, 4.1),
    "apricot": (1.6, 2.0, 2.6, 3.7),
    "grape": (1.5, 2.5, 4.1, 6.7),
    "almond": (1.5, 2.0, 2.8, 4.1),
    "plum": (1.5, 2.1, 2.9, 4.3),
    "strawberry": (1.0, 1.3, 1.8, 2.5),
    "tomato": (2.5, 3.5, 5.0, 7.6),
    "cucumber": (2.5, 3.3, 4.4, 6.3),
    "pepper": (1.5, 2.2, 3.3, 5.1),
    "onion": (1.2, 1.8, 2.8, 4.3),
    "lettuce": (1.3, 2.1, 3.2, 5.1),
    "potato": (1.7, 2.5, 3.8, 5.9),
    "carrot": (1.0, 1.7, 2.8, 4.6),
    "spinach": (2.0, 3.3, 5.3, 8.6),
    "broccoli": (2.8, 3.9, 5.5, 8.2),
    "zucchini": (4.7, 5.8, 7.4, 10.0),
    "date": (4.0, 6.8, 11.0, 18.0),
}

_YIELD_TARGET_INDEX = {100: 0, 90: 1, 75: 2, 50: 3}

# Exact common-name translations only. Mandarin, lemon, mango, banana,
# guava, and apple are intentionally not mapped to another citrus/fruit crop.
_CROP_ALIASES = {
    "date": "date_palm",
    "date palm": "date_palm",
    "palmier dattier": "date_palm",
    "نخيل التمر": "date_palm",
    "النخيل": "date_palm",
    "نخلة": "date_palm",
    "برتقال": "orange",
    "البرتقال": "orange",
    "orange tree": "orange",
    "oranger": "orange",
    "شجرة البرتقال": "orange",
    "جريب فروت": "grapefruit",
    "pamplemousse": "grapefruit",
    "خوخ": "peach",
    "دراق": "peach",
    "pêcher": "peach",
    "pêche": "peach",
    "مشمش": "apricot",
    "abricotier": "apricot",
    "abricot": "apricot",
    "عنب": "grape",
    "كرمة العنب": "grape",
    "vigne": "grape",
    "raisin": "grape",
    "لوز": "almond",
    "amandier": "almond",
    "amande": "almond",
    "برقوق": "plum",
    "prunier": "plum",
    "فراولة": "strawberry",
    "توت أرضي": "strawberry",
    "fraise": "strawberry",
    "fraisier": "strawberry",
    "طماطم": "tomato",
    "بندورة": "tomato",
    "مطيشة": "tomato",
    "tomate": "tomato",
    "خيار": "cucumber",
    "concombre": "cucumber",
    "فلفل": "pepper",
    "فلفل حلو": "pepper",
    "فلفل رومي": "pepper",
    "poivron": "pepper",
    "بصل": "onion",
    "oignon": "onion",
    "خس": "lettuce",
    "laitue": "lettuce",
    "بطاطا": "potato",
    "بطاطس": "potato",
    "pomme de terre": "potato",
    "جزر": "carrot",
    "carotte": "carrot",
    "سبانخ": "spinach",
    "épinard": "spinach",
    "بروكلي": "broccoli",
    "brocoli": "broccoli",
    "كوسة": "zucchini",
    "قرع أخضر": "zucchini",
    "courgette": "zucchini",
}


def _finite_non_negative(value, label):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a finite non-negative number.")
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        raise ValueError(f"{label} must be a finite non-negative number.") from None
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{label} must be a finite non-negative number.")
    return number


def _normalize_crop_name(name):
    """Normalize Arabic and French spelling variants without guessing crops."""
    normalized = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", name).casefold())
    normalized = "".join(
        character
        for character in normalized
        if unicodedata.category(character) not in ("Mn", "Me") and character != "ـ"
    )
    normalized = normalized.translate(str.maketrans({
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
    }))
    return " ".join(normalized.replace("-", " ").split())


_NORMALIZED_CROP_ALIASES = {
    _normalize_crop_name(alias): crop_key
    for alias, crop_key in _CROP_ALIASES.items()
}


def _crop_key(name):
    normalized = _normalize_crop_name(name)
    return _NORMALIZED_CROP_ALIASES.get(normalized, normalized.replace(" ", "_"))


def calculate_crop_specific_drip_leaching_plan(
    ecw_ds_m,
    crops,
    target_yield_percent=90,
):
    """Estimate crop-specific high-frequency drip leaching fractions.

    Each crop is {"name": "..."} or supplies a measured/literature-backed
    "target_ece_ds_m" override for crops absent from the built-in FAO subset.
    Supported yield targets are 100, 90, 75, and 50 percent.
    """
    ecw = _finite_non_negative(ecw_ds_m, "ECw")
    if (
        not isinstance(target_yield_percent, int)
        or isinstance(target_yield_percent, bool)
        or target_yield_percent not in _YIELD_TARGET_INDEX
    ):
        raise ValueError("Target yield must be one of 100, 90, 75, or 50 percent.")
    if not isinstance(crops, (list, tuple)) or not crops:
        raise ValueError("Crops must be a non-empty list or tuple.")

    results = []
    seen = set()
    for index, crop in enumerate(crops, start=1):
        if not isinstance(crop, dict):
            raise ValueError(f"Crop {index} must be a dictionary.")
        unknown_fields = set(crop) - {"name", "target_ece_ds_m"}
        if unknown_fields:
            raise ValueError(
                f"Unknown fields for crop {index}: "
                + ", ".join(sorted(unknown_fields))
            )
        name = crop.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Crop {index} must have a non-empty name.")
        key = _crop_key(name)
        if key in seen:
            raise ValueError(f"Duplicate crop name: {name}.")
        seen.add(key)

        override = crop.get("target_ece_ds_m")
        if override is None:
            targets = _CROP_ECE_TARGETS.get(key)
            if targets is None:
                raise ValueError(
                    f"No built-in FAO ECe profile for '{name}'. "
                    "Supply a crop-specific target_ece_ds_m from a documented source."
                )
            target_ece = targets[_YIELD_TARGET_INDEX[target_yield_percent]]
            source = "FAO_29_Rev1_Table_4"
        else:
            target_ece = _finite_non_negative(
                override, f"Target ECe for crop '{name}'"
            )
            if target_ece <= 0:
                raise ValueError(f"Target ECe for crop '{name}' must be greater than zero.")
            source = "user_supplied_crop_specific_target"

        # Compare against the equation's valid range before division.
        # This avoids overflow in 2 * target_ece and in an out-of-range LR.
        feasible = ecw < 2.0 * target_ece
        lr = (ecw / target_ece) / 2.0 if feasible else None
        results.append({
            "name": name,
            "normalized_crop_key": key,
            "target_yield_potential_percent": target_yield_percent,
            "target_root_zone_ece_ds_m": target_ece,
            "required_leaching_fraction": lr,
            "required_leaching_percent": lr * 100.0 if feasible else None,
            "screening_status": (
                "within_equation_range" if feasible
                else "outside_equation_range_requires_alternative_assessment"
            ),
            "profile_source": source,
        })

    return {
        "method": "FAO_high_frequency_drip_crop_specific_leaching_screen",
        "irrigation_method": "drip",
        "ecw_ds_m_at_25_c": ecw,
        "target_yield_potential_percent": target_yield_percent,
        "crops": results,
        "limitations": [
            "Crop ECe targets are general FAO guidance; actual tolerance varies with climate, soil, cultivar, rootstock, crop stage, and management.",
            "The FAO crop table notes that fruit-tree tolerance values are based on tree growth, not fruit yield.",
            "The high-frequency drip equation assumes adequate drainage and does not model wetted fraction, emitter geometry, rainfall, groundwater, or salt redistribution.",
            "Localized irrigation moves salts toward the edge of the wetted zone; root-zone and wetted-fringe soil sampling are needed.",
            "This assessment covers salinity only. It does not infer crop-specific sodium, chloride, or boron tolerance.",
            "For crops absent from the built-in table, provide a documented crop-specific target_ece_ds_m. Do not substitute a value from a different crop.",
        ],
    }
