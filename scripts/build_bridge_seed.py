#!/usr/bin/env python3
"""Build Top-200 FDC bridge seed and canonical concept registry."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import polars as pl
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = REPO_ROOT / "evidence_store"
SNAPSHOT_DIR = REPO_ROOT / "data" / "snapshots"


@dataclass(frozen=True)
class ConceptSpec:
    concept_id: str
    query: str
    phrases: tuple[str, ...]
    must_include: tuple[str, ...] = ()
    must_exclude: tuple[str, ...] = ()


def _concept_specs() -> list[ConceptSpec]:
    raw: list[tuple[str, str, tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = [
        ("water", "water", ("water", "eau"), ("water",), ("tuna", "coffee", "sausage", "broth")),
        (
            "sodium_chloride",
            "salt table",
            ("salt", "sea salt", "sodium chloride"),
            ("salt",),
            ("butter", "egg", "peanut"),
        ),
        (
            "sucrose",
            "sugars granulated",
            ("sugar", "sucrose", "cane sugar"),
            ("sugar",),
            ("broccoli", "beverage"),
        ),
        (
            "wheat_flour",
            "wheat flour whole-grain",
            ("wheat flour", "whole wheat flour"),
            ("wheat flour",),
            ("self-rising", "pan dulce"),
        ),
        (
            "oats",
            "oats whole grain rolled",
            ("oats", "oat", "rolled oats"),
            ("oats",),
            ("milk", "beverage"),
        ),
        ("canola_oil", "canola oil", ("canola oil", "rapeseed oil"), ("canola",), ()),
        (
            "fluid_milk",
            "milk whole",
            ("milk", "whole milk", "2% milk"),
            ("milk",),
            ("powder", "coconut", "soy"),
        ),
        (
            "bakers_yeast",
            "yeast bakers",
            ("yeast", "baker's yeast"),
            ("yeast",),
            ("extract", "bread"),
        ),
        ("honey", "honey", ("honey",), ("honey",), ("sausage", "turkey", "breakfast")),
        ("butter", "butter salted", ("butter",), ("butter",), ("peanut", "margarine")),
        (
            "egg_whole",
            "whole eggs",
            ("egg", "whole egg", "liquid whole egg"),
            ("egg",),
            ("nog", "substitute"),
        ),
        ("rice", "rice white raw", ("rice",), ("rice",), ("flour", "cake", "milk", "parmesan")),
        ("corn_syrup", "corn syrup", ("corn syrup",), ("corn syrup",), ("beverage",)),
        (
            "cocoa_powder",
            "cocoa dry powder unsweetened",
            ("cocoa", "cacao"),
            ("cocoa",),
            ("butter", "mix"),
        ),
        ("peanut", "peanuts raw", ("peanut", "peanuts"), ("peanut",), ("butter", "oil")),
        ("soy_sauce", "soy sauce", ("soy sauce",), ("soy sauce",), ()),
        ("olive_oil", "olive oil", ("olive oil",), ("olive",), ()),
        ("sunflower_oil", "sunflower oil", ("sunflower oil",), ("sunflower",), ()),
        ("palm_oil", "palm oil", ("palm oil",), ("palm oil",), ("kernel spread")),
        ("coconut_oil", "coconut oil", ("coconut oil",), ("coconut oil",), ()),
        ("vegetable_oil", "vegetable oil", ("vegetable oil",), ("vegetable oil",), ()),
        (
            "sodium_bicarbonate",
            "sodium bicarbonate",
            ("baking soda", "sodium bicarbonate"),
            ("bicarbonate",),
            (),
        ),
        (
            "calcium_carbonate",
            "calcium carbonate",
            ("calcium carbonate",),
            ("calcium carbonate",),
            (),
        ),
        ("vitamin_d", "vitamin d", ("vitamin d",), ("vitamin d",), ()),
        (
            "vitamin_c",
            "ascorbic acid",
            ("vitamin c", "ascorbic acid"),
            ("ascorbic", "vitamin c"),
            (),
        ),
        ("iron", "iron", ("iron", "ferrous", "reduced iron"), ("iron",), ("broccoli region")),
        ("niacin", "niacin", ("niacin",), ("niacin",), ()),
        ("thiamin", "thiamin", ("thiamin", "thiamine"), ("thiamin",), ()),
        ("riboflavin", "riboflavin", ("riboflavin",), ("riboflavin",), ()),
        ("folic_acid", "folic acid", ("folic acid", "folate"), ("folic", "folate"), ()),
        (
            "potassium_chloride",
            "potassium chloride",
            ("potassium chloride",),
            ("potassium chloride",),
            (),
        ),
        ("magnesium", "magnesium", ("magnesium",), ("magnesium",), ()),
        ("zinc", "zinc", ("zinc",), ("zinc",), ()),
        ("tomato_paste", "tomato paste", ("tomato paste",), ("tomato paste",), ()),
        ("onion", "onions raw", ("onion", "onions"), ("onion",), ("powder",)),
        ("garlic", "garlic raw", ("garlic",), ("garlic",), ("powder",)),
        ("carrot", "carrots raw", ("carrot", "carrots"), ("carrot",), ()),
        ("celery", "celery raw", ("celery",), ("celery",), ()),
        ("chicken", "chicken raw", ("chicken",), ("chicken",), ("broth", "nugget")),
        ("beef", "beef raw", ("beef",), ("beef",), ("jerky", "broth")),
        ("pork", "pork raw", ("pork",), ("pork",), ("bacon", "sausage")),
        ("turkey", "turkey raw", ("turkey",), ("turkey",), ("sausage", "breakfast")),
        ("salmon", "salmon raw", ("salmon",), ("salmon",), ("smoked",)),
        ("tuna", "tuna raw", ("tuna",), ("tuna",), ("canned",)),
        ("shrimp", "shrimp raw", ("shrimp",), ("shrimp",), ()),
        ("tofu", "tofu firm", ("tofu",), ("tofu",), ()),
        (
            "soy_protein_isolate",
            "soy protein isolate",
            ("soy protein isolate",),
            ("soy protein",),
            (),
        ),
        ("whey_protein", "whey protein", ("whey protein",), ("whey",), ()),
        ("casein", "casein", ("casein",), ("casein",), ()),
        ("lactose", "lactose", ("lactose",), ("lactose",), ()),
        ("cream", "cream fluid", ("cream", "heavy cream"), ("cream",), ("cheese", "powder")),
        (
            "cheese_cheddar",
            "cheddar cheese",
            ("cheddar", "cheese"),
            ("cheddar", "cheese"),
            ("sauce", "spray"),
        ),
        ("yogurt", "yogurt plain", ("yogurt", "yoghurt"), ("yogurt",), ()),
        (
            "nonfat_dry_milk",
            "nonfat dry milk",
            ("nonfat dry milk", "milk powder"),
            ("dry milk", "milk powder"),
            (),
        ),
        ("apple", "apple raw", ("apple",), ("apple",), ("juice", "cider vinegar")),
        ("banana", "banana raw", ("banana",), ("banana",), ()),
        ("orange", "orange raw", ("orange",), ("orange",), ("juice",)),
        ("lemon", "lemon raw", ("lemon",), ("lemon",), ("juice",)),
        ("lime", "lime raw", ("lime",), ("lime",), ()),
        ("grape", "grapes raw", ("grape",), ("grape",), ("juice",)),
        ("strawberry", "strawberries raw", ("strawberry",), ("strawber",), ()),
        ("blueberry", "blueberries raw", ("blueberry",), ("blueber",), ()),
        ("raisin", "raisins", ("raisin",), ("raisin",), ()),
        ("date", "dates", ("date", "dates"), ("date",), ()),
        ("potato", "potatoes raw", ("potato",), ("potato",), ("chips", "flour")),
        ("sweet_potato", "sweet potato raw", ("sweet potato",), ("sweet potato",), ()),
        ("spinach", "spinach raw", ("spinach",), ("spinach",), ()),
        ("broccoli", "broccoli raw", ("broccoli",), ("broccoli",), ("region", "pass")),
        ("kale", "kale raw", ("kale",), ("kale",), ()),
        ("lettuce", "lettuce raw", ("lettuce",), ("lettuce",), ()),
        ("tomato", "tomatoes raw", ("tomato",), ("tomato",), ("paste", "sauce")),
        ("cucumber", "cucumber raw", ("cucumber",), ("cucumber",), ()),
        (
            "pepper_bell",
            "peppers sweet raw",
            ("bell pepper", "sweet pepper"),
            ("pepper",),
            ("black pepper",),
        ),
        ("corn", "corn sweet raw", ("corn", "maize"), ("corn",), ("syrup", "meal mix")),
        ("green_beans", "green beans raw", ("green bean",), ("green bean",), ()),
        ("peas", "peas green raw", ("peas", "green peas"), ("peas",), ()),
        ("lentils", "lentils raw", ("lentils", "lentil"), ("lentil",), ()),
        ("chickpeas", "chickpeas raw", ("chickpea", "garbanzo"), ("chickpea", "garbanzo"), ()),
        ("black_beans", "black beans raw", ("black bean",), ("black bean",), ()),
        ("kidney_beans", "kidney beans raw", ("kidney bean",), ("kidney bean",), ()),
        ("almond", "almonds raw", ("almond", "almonds"), ("almond",), ("milk", "extract")),
        ("walnut", "walnuts raw", ("walnut",), ("walnut",), ()),
        ("pecan", "pecans raw", ("pecan",), ("pecan",), ()),
        ("cashew", "cashews raw", ("cashew",), ("cashew",), ()),
        ("hazelnut", "hazelnuts raw", ("hazelnut",), ("hazelnut",), ()),
        ("sunflower_seed", "sunflower seeds", ("sunflower seed",), ("sunflower seed",), ("oil",)),
        ("sesame_seed", "sesame seeds", ("sesame",), ("sesame",), ("oil",)),
        ("flax_seed", "flaxseed", ("flax", "linseed"), ("flax", "linseed"), ()),
        ("chia_seed", "chia seeds", ("chia",), ("chia",), ()),
        ("barley", "barley pearled raw", ("barley",), ("barley",), ("malt extract",)),
        ("rye", "rye grain", ("rye",), ("rye",), ("flour",)),
        ("quinoa", "quinoa raw", ("quinoa",), ("quinoa",), ()),
        ("millet", "millet raw", ("millet",), ("millet",), ()),
        ("sorghum", "sorghum grain", ("sorghum",), ("sorghum",), ()),
        ("amaranth", "amaranth grain", ("amaranth",), ("amaranth",), ()),
        ("buckwheat", "buckwheat", ("buckwheat",), ("buckwheat",), ()),
        ("cornmeal", "cornmeal yellow", ("cornmeal", "corn meal"), ("cornmeal", "corn meal"), ()),
        ("rice_flour", "rice flour", ("rice flour",), ("rice flour",), ()),
        ("corn_flour", "corn flour", ("corn flour",), ("corn flour",), ()),
        ("oat_flour", "oat flour", ("oat flour",), ("oat flour",), ()),
        ("potato_starch", "potato starch", ("potato starch",), ("potato starch",), ()),
        ("tapioca_starch", "tapioca starch", ("tapioca",), ("tapioca",), ()),
        (
            "modified_food_starch",
            "modified food starch",
            ("modified food starch", "modified starch"),
            ("modified", "starch"),
            (),
        ),
        ("wheat_starch", "wheat starch", ("wheat starch",), ("wheat starch",), ()),
        ("brown_rice", "rice brown raw", ("brown rice",), ("brown rice",), ()),
        (
            "white_rice",
            "rice white long-grain raw",
            ("white rice", "long grain rice"),
            ("rice",),
            ("flour", "mix"),
        ),
        (
            "pasta",
            "pasta cooked",
            ("pasta", "spaghetti", "macaroni"),
            ("pasta", "spaghetti", "macaroni"),
            (),
        ),
        ("bread", "bread white", ("bread", "wheat bread"), ("bread",), ("crumb", "stuffing")),
        ("vinegar", "vinegar distilled", ("vinegar",), ("vinegar",), ()),
        ("mustard", "mustard prepared", ("mustard",), ("mustard",), ()),
        ("ketchup", "ketchup", ("ketchup", "catsup"), ("ketchup", "catsup"), ()),
        ("mayonnaise", "mayonnaise", ("mayonnaise", "mayo"), ("mayonnaise", "mayo"), ()),
        (
            "soybean",
            "soybeans raw",
            ("soybean", "soy bean"),
            ("soybean", "soy bean"),
            ("oil", "sauce"),
        ),
        ("soy_milk", "soy milk", ("soy milk",), ("soy milk",), ()),
        ("almond_milk", "almond milk", ("almond milk",), ("almond milk",), ()),
        ("oat_milk", "oat milk", ("oat milk", "oat beverage"), ("oat milk", "oat beverage"), ()),
        ("coconut_milk", "coconut milk", ("coconut milk",), ("coconut milk",), ()),
        ("maple_syrup", "maple syrup", ("maple syrup",), ("maple syrup",), ()),
        ("molasses", "molasses", ("molasses",), ("molasses",), ()),
        ("agave", "agave syrup", ("agave",), ("agave",), ()),
        ("stevia", "stevia", ("stevia",), ("stevia",), ()),
        ("aspartame", "aspartame", ("aspartame",), ("aspartame",), ()),
        ("sucralose", "sucralose", ("sucralose",), ("sucralose",), ()),
        (
            "high_fructose_corn_syrup",
            "high fructose corn syrup",
            ("high fructose corn syrup",),
            ("high fructose",),
            (),
        ),
        ("invert_sugar", "invert sugar", ("invert sugar",), ("invert sugar",), ()),
        ("dextrose", "dextrose", ("dextrose", "glucose"), ("dextrose", "glucose"), ()),
        ("fructose", "fructose", ("fructose",), ("fructose",), ()),
        ("lactitol", "lactitol", ("lactitol",), ("lactitol",), ()),
        ("xylitol", "xylitol", ("xylitol",), ("xylitol",), ()),
        ("erythritol", "erythritol", ("erythritol",), ("erythritol",), ()),
        ("cocoa_butter", "cocoa butter", ("cocoa butter",), ("cocoa butter",), ()),
        (
            "chocolate_liquor",
            "chocolate liquor",
            ("chocolate liquor", "cocoa mass"),
            ("liquor", "cocoa mass"),
            (),
        ),
        (
            "vanilla_extract",
            "vanilla extract",
            ("vanilla extract", "vanilla"),
            ("vanilla",),
            ("ice cream",),
        ),
        ("cinnamon", "spices cinnamon", ("cinnamon",), ("cinnamon",), ()),
        ("black_pepper", "spices pepper black", ("black pepper", "pepper"), ("pepper",), ("bell",)),
        ("paprika", "spices paprika", ("paprika",), ("paprika",), ()),
        ("cumin", "spices cumin", ("cumin",), ("cumin",), ()),
        ("oregano", "spices oregano", ("oregano",), ("oregano",), ()),
        ("basil", "basil fresh", ("basil",), ("basil",), ()),
        ("thyme", "spices thyme", ("thyme",), ("thyme",), ()),
        ("ginger", "ginger root raw", ("ginger",), ("ginger",), ("ale",)),
        ("turmeric", "spices turmeric", ("turmeric",), ("turmeric",), ()),
        ("nutmeg", "spices nutmeg", ("nutmeg",), ("nutmeg",), ()),
        ("clove", "spices cloves", ("clove", "cloves"), ("clove",), ()),
        ("cayenne", "spices cayenne", ("cayenne",), ("cayenne",), ()),
        ("chili_powder", "chili powder", ("chili powder",), ("chili powder",), ()),
        ("garlic_powder", "garlic powder", ("garlic powder",), ("garlic powder",), ()),
        ("onion_powder", "onion powder", ("onion powder",), ("onion powder",), ()),
        ("xanthan_gum", "xanthan gum", ("xanthan gum",), ("xanthan",), ()),
        ("guar_gum", "guar gum", ("guar gum",), ("guar gum",), ()),
        ("carrageenan", "carrageenan", ("carrageenan",), ("carrageenan",), ()),
        ("pectin", "pectin", ("pectin",), ("pectin",), ()),
        ("lecithin", "lecithin", ("lecithin",), ("lecithin",), ()),
        (
            "monoglyceride",
            "monoglycerides",
            ("monoglyceride", "monoglycerides"),
            ("monoglycer",),
            (),
        ),
        ("citric_acid", "citric acid", ("citric acid",), ("citric acid",), ()),
        ("lactic_acid", "lactic acid", ("lactic acid",), ("lactic acid",), ()),
        ("malic_acid", "malic acid", ("malic acid",), ("malic acid",), ()),
        ("sodium_benzoate", "sodium benzoate", ("sodium benzoate",), ("benzoate",), ()),
        ("potassium_sorbate", "potassium sorbate", ("potassium sorbate",), ("sorbate",), ()),
        (
            "bha",
            "butylated hydroxyanisole",
            ("bha", "butylated hydroxyanisole"),
            ("hydroxyanisole", "bha"),
            (),
        ),
        (
            "bht",
            "butylated hydroxytoluene",
            ("bht", "butylated hydroxytoluene"),
            ("hydroxytoluene", "bht"),
            (),
        ),
        ("tbhq", "tertiary butylhydroquinone", ("tbhq",), ("butylhydroquinone", "tbhq"), ()),
        ("gelatin", "gelatin", ("gelatin", "gelatine"), ("gelatin", "gelatine"), ()),
        ("agar", "agar", ("agar",), ("agar",), ()),
        ("baking_powder", "baking powder", ("baking powder",), ("baking powder",), ()),
        ("cream_of_tartar", "cream of tartar", ("cream of tartar",), ("cream of tartar",), ()),
        (
            "corn_starch",
            "cornstarch",
            ("corn starch", "cornstarch"),
            ("corn starch", "cornstarch"),
            (),
        ),
        ("arrowroot", "arrowroot starch", ("arrowroot",), ("arrowroot",), ()),
        ("coffee", "coffee brewed", ("coffee",), ("coffee",), ("creamer", "cake")),
        ("tea", "tea brewed", ("tea", "black tea", "green tea"), ("tea",), ("extract",)),
        ("caffeine", "caffeine", ("caffeine",), ("caffeine",), ()),
        ("caramel_color", "caramel color", ("caramel color", "caramel colour"), ("caramel",), ()),
        ("annatto", "annatto extract", ("annatto",), ("annatto",), ()),
        ("turmeric_color", "turmeric extract color", ("turmeric extract",), ("turmeric",), ()),
        ("beet_juice_color", "beet juice color", ("beet juice", "beetroot juice"), ("beet",), ()),
        ("beta_carotene", "beta carotene", ("beta carotene", "beta-carotene"), ("carotene",), ()),
        ("vitamin_a", "vitamin a", ("vitamin a", "retinol"), ("vitamin a", "retinol"), ()),
        ("vitamin_e", "vitamin e", ("vitamin e", "tocopherol"), ("vitamin e", "tocopherol"), ()),
        ("vitamin_b1", "thiamin", ("vitamin b1", "thiamin"), ("thiamin", "vitamin b1"), ()),
        (
            "vitamin_b2",
            "riboflavin",
            ("vitamin b2", "riboflavin"),
            ("riboflavin", "vitamin b2"),
            (),
        ),
        (
            "vitamin_b6",
            "vitamin b6",
            ("vitamin b6", "pyridoxine"),
            ("vitamin b6", "pyridoxine"),
            (),
        ),
        (
            "vitamin_b12",
            "vitamin b12",
            ("vitamin b12", "cobalamin"),
            ("vitamin b12", "cobalamin"),
            (),
        ),
        ("biotin", "biotin", ("biotin",), ("biotin",), ()),
        ("pantothenic_acid", "pantothenic acid", ("pantothenic acid",), ("pantothenic",), ()),
        ("choline", "choline", ("choline",), ("choline",), ()),
        ("selenium", "selenium", ("selenium",), ("selenium",), ()),
        ("copper", "copper", ("copper",), ("copper",), ()),
        ("manganese", "manganese", ("manganese",), ("manganese",), ()),
        ("iodine", "iodine", ("iodine",), ("iodine",), ()),
        ("phosphorus", "phosphorus", ("phosphorus",), ("phosphorus",), ()),
        ("chloride", "chloride", ("chloride",), ("chloride",), ()),
        (
            "apple_juice_concentrate",
            "apple juice concentrate",
            ("apple juice concentrate",),
            ("apple juice concentrate",),
            (),
        ),
        (
            "orange_juice_concentrate",
            "orange juice concentrate",
            ("orange juice concentrate",),
            ("orange juice concentrate",),
            (),
        ),
        ("grape_juice", "grape juice", ("grape juice",), ("grape juice",), ()),
        ("apple_juice", "apple juice", ("apple juice",), ("apple juice",), ("concentrate",)),
        ("orange_juice", "orange juice", ("orange juice",), ("orange juice",), ("concentrate",)),
        ("coconut_extract", "coconut extract", ("coconut extract",), ("coconut extract",), ()),
        ("vanilla", "vanilla", ("vanilla",), ("vanilla",), ("extract",)),
        ("coconut", "coconut raw", ("coconut",), ("coconut",), ("oil", "milk", "extract")),
        ("avocado", "avocado raw", ("avocado",), ("avocado",), ()),
        ("mushroom", "mushrooms raw", ("mushroom",), ("mushroom",), ()),
        ("seaweed", "seaweed", ("seaweed", "nori", "kelp"), ("seaweed", "nori", "kelp"), ()),
        ("pumpkin", "pumpkin raw", ("pumpkin",), ("pumpkin",), ("seed butter",)),
        ("pumpkin_seed", "pumpkin seeds", ("pumpkin seed",), ("pumpkin seed",), ()),
        ("cabbage", "cabbage raw", ("cabbage",), ("cabbage",), ()),
        ("cauliflower", "cauliflower raw", ("cauliflower",), ("cauliflower",), ()),
        ("zucchini", "zucchini raw", ("zucchini",), ("zucchini",), ()),
        ("eggplant", "eggplant raw", ("eggplant",), ("eggplant",), ()),
        ("asparagus", "asparagus raw", ("asparagus",), ("asparagus",), ()),
        ("artichoke", "artichoke raw", ("artichoke",), ("artichoke",), ()),
        ("beet", "beets raw", ("beet", "beets"), ("beet",), ()),
        ("radish", "radishes raw", ("radish",), ("radish",), ()),
        ("turnip", "turnips raw", ("turnip",), ("turnip",), ()),
        ("parsnip", "parsnips raw", ("parsnip",), ("parsnip",), ()),
        ("leek", "leeks raw", ("leek",), ("leek",), ()),
        ("scallion", "scallions raw", ("scallion", "green onion"), ("scallion", "green onion"), ()),
        ("cilantro", "coriander leaves", ("cilantro", "coriander"), ("cilantro", "coriander"), ()),
        ("parsley", "parsley fresh", ("parsley",), ("parsley",), ()),
        ("dill", "dill fresh", ("dill",), ("dill",), ()),
        ("mint", "peppermint fresh", ("mint", "peppermint"), ("mint", "peppermint"), ()),
        ("rosemary", "rosemary fresh", ("rosemary",), ("rosemary",), ()),
        ("sage", "sage fresh", ("sage",), ("sage",), ()),
        ("bay_leaf", "bay leaf", ("bay leaf",), ("bay leaf",), ()),
        ("mustard_seed", "mustard seed", ("mustard seed",), ("mustard seed",), ()),
        ("coriander_seed", "coriander seed", ("coriander seed",), ("coriander seed",), ()),
        ("fennel_seed", "fennel seed", ("fennel seed",), ("fennel seed",), ()),
        ("caraway_seed", "caraway seed", ("caraway seed",), ("caraway seed",), ()),
        ("poppy_seed", "poppy seed", ("poppy seed",), ("poppy seed",), ()),
        (
            "barley_malt",
            "barley malt flour",
            ("barley malt", "malt"),
            ("malt",),
            ("extract syrup",),
        ),
        ("maltodextrin", "maltodextrin", ("maltodextrin",), ("maltodextrin",), ()),
        ("dextrin", "dextrin", ("dextrin",), ("dextrin",), ()),
        ("inulin", "inulin", ("inulin",), ("inulin",), ()),
        ("polydextrose", "polydextrose", ("polydextrose",), ("polydextrose",), ()),
        ("cellulose", "cellulose", ("cellulose", "microcrystalline cellulose"), ("cellulose",), ()),
        ("silicon_dioxide", "silicon dioxide", ("silicon dioxide",), ("silicon dioxide",), ()),
        ("calcium_stearate", "calcium stearate", ("calcium stearate",), ("calcium stearate",), ()),
        (
            "tricalcium_phosphate",
            "tricalcium phosphate",
            ("tricalcium phosphate",),
            ("tricalcium phosphate",),
            (),
        ),
        (
            "monocalcium_phosphate",
            "monocalcium phosphate",
            ("monocalcium phosphate",),
            ("monocalcium phosphate",),
            (),
        ),
        (
            "disodium_phosphate",
            "disodium phosphate",
            ("disodium phosphate",),
            ("disodium phosphate",),
            (),
        ),
        ("sodium_citrate", "sodium citrate", ("sodium citrate",), ("sodium citrate",), ()),
        (
            "potassium_citrate",
            "potassium citrate",
            ("potassium citrate",),
            ("potassium citrate",),
            (),
        ),
        ("calcium_lactate", "calcium lactate", ("calcium lactate",), ("calcium lactate",), ()),
        ("sodium_lactate", "sodium lactate", ("sodium lactate",), ("sodium lactate",), ()),
        (
            "potassium_lactate",
            "potassium lactate",
            ("potassium lactate",),
            ("potassium lactate",),
            (),
        ),
        ("sodium_alginate", "sodium alginate", ("sodium alginate", "alginate"), ("alginate",), ()),
        (
            "locust_bean_gum",
            "locust bean gum",
            ("locust bean gum", "carob bean gum"),
            ("locust bean", "carob bean"),
            (),
        ),
        ("gellan_gum", "gellan gum", ("gellan gum",), ("gellan",), ()),
        ("konjac", "konjac flour", ("konjac",), ("konjac",), ()),
        ("psyllium", "psyllium husk", ("psyllium",), ("psyllium",), ()),
        ("oat_bran", "oat bran", ("oat bran",), ("oat bran",), ()),
        ("wheat_bran", "wheat bran", ("wheat bran",), ("wheat bran",), ()),
        ("wheat_germ", "wheat germ", ("wheat germ",), ("wheat germ",), ()),
        ("semolina", "semolina", ("semolina",), ("semolina",), ()),
        ("couscous", "couscous cooked", ("couscous",), ("couscous",), ()),
        ("bulgur", "bulgur cooked", ("bulgur",), ("bulgur",), ()),
        ("polenta", "cornmeal polenta", ("polenta",), ("polenta",), ()),
        ("tortilla", "tortilla corn", ("tortilla",), ("tortilla",), ()),
        ("cracker", "crackers saltine", ("cracker", "crackers"), ("cracker",), ()),
        ("cookie", "cookies", ("cookie", "cookies"), ("cookie",), ()),
        ("cake", "cake", ("cake",), ("cake",), ()),
        ("pie", "pie", ("pie",), ("pie",), ()),
        ("ice_cream", "ice cream", ("ice cream",), ("ice cream",), ()),
        ("yogurt_drink", "yogurt drink", ("yogurt drink",), ("yogurt drink",), ()),
        ("kefir", "kefir", ("kefir",), ("kefir",), ()),
        ("buttermilk", "buttermilk", ("buttermilk",), ("buttermilk",), ()),
        ("ghee", "ghee", ("ghee", "clarified butter"), ("ghee", "clarified butter"), ()),
        ("margarine", "margarine", ("margarine",), ("margarine",), ()),
        ("shortening", "shortening", ("shortening",), ("shortening",), ()),
        ("lard", "lard", ("lard",), ("lard",), ()),
        ("duck_fat", "duck fat", ("duck fat",), ("duck fat",), ()),
        ("sesame_oil", "sesame oil", ("sesame oil",), ("sesame oil",), ()),
        (
            "grapeseed_oil",
            "grape seed oil",
            ("grapeseed oil", "grape seed oil"),
            ("grape seed oil", "grapeseed"),
            (),
        ),
        (
            "flaxseed_oil",
            "flaxseed oil",
            ("flaxseed oil", "linseed oil"),
            ("flaxseed oil", "linseed oil"),
            (),
        ),
        ("fish_oil", "fish oil", ("fish oil",), ("fish oil",), ()),
        ("cod", "cod raw", ("cod",), ("cod",), ()),
        ("haddock", "haddock raw", ("haddock",), ("haddock",), ()),
        ("sardine", "sardines", ("sardine",), ("sardine",), ()),
        ("anchovy", "anchovies", ("anchovy",), ("anchovy",), ()),
        ("mackerel", "mackerel raw", ("mackerel",), ("mackerel",), ()),
        ("crab", "crab raw", ("crab",), ("crab",), ()),
        ("lobster", "lobster raw", ("lobster",), ("lobster",), ()),
        ("clam", "clams raw", ("clam",), ("clam",), ()),
        ("oyster", "oysters raw", ("oyster",), ("oyster",), ()),
        ("mussel", "mussels raw", ("mussel",), ("mussel",), ()),
        ("squid", "squid raw", ("squid", "calamari"), ("squid", "calamari"), ()),
        ("venison", "venison raw", ("venison",), ("venison",), ()),
        ("lamb", "lamb raw", ("lamb",), ("lamb",), ()),
        ("veal", "veal raw", ("veal",), ("veal",), ()),
        ("bison", "bison raw", ("bison",), ("bison",), ()),
        ("duck", "duck raw", ("duck",), ("duck",), ("fat",)),
        ("goose", "goose raw", ("goose",), ("goose",), ()),
        ("rabbit", "rabbit raw", ("rabbit",), ("rabbit",), ()),
        ("tempeh", "tempeh", ("tempeh",), ("tempeh",), ()),
        ("miso", "miso", ("miso",), ("miso",), ()),
        ("natto", "natto", ("natto",), ("natto",), ()),
        ("kimchi", "kimchi", ("kimchi",), ("kimchi",), ()),
        ("sauerkraut", "sauerkraut", ("sauerkraut",), ("sauerkraut",), ()),
        ("pickle", "pickles cucumber", ("pickle", "pickles"), ("pickle",), ()),
        ("olive", "olives ripe", ("olive", "olives"), ("olive",), ("oil",)),
        ("capers", "capers", ("capers", "caper"), ("caper",), ()),
        ("sun_dried_tomato", "sun dried tomatoes", ("sun dried tomato",), ("sun dried",), ()),
        (
            "roasted_red_pepper",
            "roasted red peppers",
            ("roasted red pepper",),
            ("roasted red pepper",),
            (),
        ),
        ("artichoke_hearts", "artichoke hearts", ("artichoke hearts",), ("artichoke hearts",), ()),
        ("water_chestnut", "water chestnuts", ("water chestnut",), ("water chestnut",), ()),
        ("bamboo_shoot", "bamboo shoots", ("bamboo shoot",), ("bamboo",), ()),
        ("bean_sprout", "bean sprouts", ("bean sprout",), ("bean sprout",), ()),
        ("edamame", "edamame", ("edamame",), ("edamame",), ()),
        ("hummus", "hummus", ("hummus",), ("hummus",), ()),
        ("tahini", "tahini", ("tahini", "sesame paste"), ("tahini", "sesame paste"), ()),
        ("pesto", "pesto", ("pesto",), ("pesto",), ()),
        ("salsa", "salsa", ("salsa",), ("salsa",), ()),
        ("bbq_sauce", "barbecue sauce", ("bbq sauce", "barbecue sauce"), ("barbecue", "bbq"), ()),
        ("worcestershire", "worcestershire sauce", ("worcestershire",), ("worcestershire",), ()),
        ("fish_sauce", "fish sauce", ("fish sauce",), ("fish sauce",), ()),
        ("oyster_sauce", "oyster sauce", ("oyster sauce",), ("oyster sauce",), ()),
        ("hoisin_sauce", "hoisin sauce", ("hoisin sauce",), ("hoisin",), ()),
        ("teriyaki_sauce", "teriyaki sauce", ("teriyaki",), ("teriyaki",), ()),
        ("sriracha", "sriracha sauce", ("sriracha",), ("sriracha",), ()),
        ("hot_sauce", "hot sauce", ("hot sauce",), ("hot sauce",), ()),
        ("soy_lecithin", "soy lecithin", ("soy lecithin",), ("soy lecithin",), ()),
        (
            "sunflower_lecithin",
            "sunflower lecithin",
            ("sunflower lecithin",),
            ("sunflower lecithin",),
            (),
        ),
    ]
    return [
        ConceptSpec(
            concept_id=item[0],
            query=item[1],
            phrases=item[2],
            must_include=item[3],
            must_exclude=item[4],
        )
        for item in raw
    ]


def _score_row(description: str, spec: ConceptSpec, *, strict: bool = True) -> float:
    lower = description.lower()
    if strict:
        if spec.must_include and not all(token in lower for token in spec.must_include):
            return -1.0
        if spec.must_exclude and any(token in lower for token in spec.must_exclude):
            return -1.0
    else:
        if spec.must_exclude and any(token in lower for token in spec.must_exclude):
            return -1.0
    query_tokens = spec.query.lower().split()
    overlap = sum(1 for token in query_tokens if token in lower)
    if overlap == 0 and strict:
        primary = spec.concept_id.replace("_", " ")
        if primary not in lower and query_tokens[0] not in lower:
            return -1.0
    if overlap == 0:
        overlap = 1 if query_tokens[0] in lower else 0
    if overlap == 0:
        return -1.0
    score = overlap / max(len(query_tokens), 1)
    score -= min(len(description) / 140.0, 1.0) * 0.2
    if re.search(r"[A-Z]{5,}", description):
        score -= 0.15 if strict else 0.05
    if spec.concept_id in lower.replace(" ", "_") or query_tokens[0] in lower:
        score += 0.05
    return score


def _pick_best(spec: ConceptSpec, foods: pl.DataFrame) -> dict | None:
    filtered = foods
    if spec.must_include:
        for token in spec.must_include[:1]:
            filtered = filtered.filter(pl.col("description").str.to_lowercase().str.contains(token))
    elif spec.query:
        token = spec.query.split()[0].lower()
        filtered = filtered.filter(pl.col("description").str.to_lowercase().str.contains(token))
    if spec.must_exclude:
        for token in spec.must_exclude:
            filtered = filtered.filter(
                ~pl.col("description").str.to_lowercase().str.contains(token)
            )

    best_row = None
    best_score = -1.0
    for row in filtered.head(500).iter_rows(named=True):
        score = _score_row(row["description"], spec, strict=True)
        if score > best_score:
            best_score = score
            best_row = row
    if best_row is not None:
        return best_row

    token = spec.query.split()[0].lower()
    fallback = foods.filter(pl.col("description").str.to_lowercase().str.contains(token)).head(200)
    for row in fallback.iter_rows(named=True):
        score = _score_row(row["description"], spec, strict=False)
        if score > best_score:
            best_score = score
            best_row = row
    return best_row


def _load_foods() -> pl.DataFrame:
    foundation = pl.read_parquet(SNAPSHOT_DIR / "fdc_foundation.parquet").with_columns(
        pl.lit("FDC_Foundation_2024-10-31").alias("release"),
    )
    legacy = pl.read_parquet(SNAPSHOT_DIR / "fdc_sr_legacy.parquet").with_columns(
        pl.lit("FDC_SR_Legacy_2018-04").alias("release"),
    )
    return pl.concat([foundation, legacy], how="diagonal_relaxed")


def build() -> dict:
    foods = _load_foods()
    specs = _concept_specs()
    if len(specs) < 200:
        raise RuntimeError(f"Expected at least 200 concept specs, found {len(specs)}")

    bridges: dict[str, dict] = {}
    concepts: dict[str, dict] = {}
    unresolved: list[str] = []

    resolved: list[tuple[ConceptSpec, dict]] = []
    for spec in specs:
        best = _pick_best(spec, foods)
        if best is None:
            unresolved.append(spec.concept_id)
            continue
        resolved.append((spec, best))
        if len(resolved) >= 200:
            break

    if len(resolved) < 200:
        raise RuntimeError(
            f"Only resolved {len(resolved)} bridge entries; need 200. "
            f"Latest unresolved: {unresolved[-10:]}"
        )

    for spec, best in resolved:
        bridges[spec.concept_id] = {
            "concept_id": spec.concept_id,
            "database": "fdc",
            "record_id": best["fdc_id"],
            "description": best["description"],
            "data_type": best["data_type"],
            "snapshot_hash": best["record_snapshot_hash"],
            "release": best.get("release", "FDC_Foundation_2024-10-31"),
            "source_tier": 1,
            "evidence_grade": "manual_prior",
            "relation_type": "exact_synonym",
        }
        concepts[spec.concept_id] = {
            "phrases": list(spec.phrases),
            "lexical_variants": [],
        }

    payload = {
        "version": "0.6.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "bridge_count": len(bridges),
        "unresolved_concepts": unresolved,
        "bridges": bridges,
        "synonyms": {
            concept_id: [
                {
                    "phrase": phrase,
                    "relation_type": "lexical_variant",
                    "evidence_grade": "manual_prior",
                }
                for phrase in spec.phrases
            ]
            for spec, _best in resolved
            for concept_id in [spec.concept_id]
        },
    }
    return payload, concepts


def main() -> None:
    payload, concepts = build()
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    (EVIDENCE_DIR / "bridge_seed.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (EVIDENCE_DIR / "canonical_concepts.yaml").write_text(
        yaml.safe_dump({"version": "0.6.0", "concepts": concepts}, sort_keys=False),
        encoding="utf-8",
    )
    print(f"Wrote {payload['bridge_count']} bridge entries")
    if payload["unresolved_concepts"]:
        print("Unresolved:", ", ".join(payload["unresolved_concepts"]))


if __name__ == "__main__":
    main()
