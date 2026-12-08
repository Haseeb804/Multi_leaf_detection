from __future__ import annotations

from app.ml.inference import display_name


_RAW: dict[str, dict[str, tuple[str, tuple[str, ...]]]] = {
    "sugarcane": {
        "Banded Chlorosis": ("sugarcane banded chlorosis leaf management", ("banded chlorosis",)),
        "Brown Spot": ("sugarcane brown spot leaf disease management", ("brown spot",)),
        "BrownRust": ("sugarcane brown rust Puccinia melanocephala", ("brown rust", "puccinia")),
        "Dried": ("sugarcane leaf drying causes crop care", ("dried", "drying")),
        "Grassy shoot": ("sugarcane grassy shoot phytoplasma management", ("grassy shoot", "phytoplasma")),
        "Healthy": ("sugarcane healthy crop care prevention monitoring", ("crop care", "disease prevention")),
        "Pokkah Boeng": ("sugarcane Pokkah boeng Fusarium sacchari management", ("pokkah boeng", "fusarium")),
        "Sett Rot": ("sugarcane sett rot Ceratocystis paradoxa management", ("sett rot", "ceratocystis")),
        "Smut": ("sugarcane smut Sporisorium scitamineum management", ("smut", "sporisorium")),
        "Viral Disease": ("sugarcane viral disease symptoms prevention", ("viral disease", "virus")),
        "Yellow Leaf": ("sugarcane yellow leaf virus SCYLV management", ("yellow leaf", "scylv")),
    },
    "onion": {
        "Iris yellow virus": ("onion Iris yellow spot virus management", ("iris yellow", "iris yellow spot virus")),
        "Stemphylium leaf blight and collectrichum leaf blight": (
            "onion Stemphylium vesicarium Colletotrichum leaf blight management",
            ("stemphylium", "colletotrichum"),
        ),
        "healthy": ("onion healthy crop care prevention monitoring", ("crop care", "disease prevention")),
        "purple blotch": ("onion purple blotch Alternaria porri management", ("purple blotch", "alternaria")),
    },
    "mango": {
        "Anthracnose": ("mango anthracnose Colletotrichum gloeosporioides management", ("anthracnose", "colletotrichum")),
        "Bacterial_Canker": ("mango bacterial canker Xanthomonas management", ("bacterial canker", "xanthomonas")),
        "Cutting_Weevil": ("mango cutting weevil pest management", ("cutting weevil",)),
        "Die_Back": ("mango die back Lasiodiplodia theobromae management", ("die back", "lasiodiplodia")),
        "Gall_Midge": ("mango gall midge Procontarinia matteiana management", ("gall midge", "procontarinia")),
        "Healthy": ("mango healthy crop care prevention monitoring", ("crop care", "disease prevention")),
        "Powdery_Mildew": ("mango powdery mildew Oidium mangiferae management", ("powdery mildew", "oidium")),
        "Sooty_Mold": ("mango sooty mold Capnodium management", ("sooty mold", "capnodium")),
    },
}


DISEASES = {
    crop: {
        label: {"display": display_name(label), "search": search, "match": match}
        for label, (search, match) in classes.items()
    }
    for crop, classes in _RAW.items()
}


def get_disease_info(crop: str, disease: str) -> dict[str, object]:
    return DISEASES[crop.lower()][disease]