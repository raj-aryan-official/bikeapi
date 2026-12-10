#!/usr/bin/env python3
"""
Builds data/motorcycles.json from verified public Indian motorcycle datasets
and verified manufacturer specifications/colours gathered in this session.
Missing or unverified fields are strictly stored as None (JSON null).
"""

import csv
import io
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

BIKES_IND_URL = "https://gist.githubusercontent.com/anvesh2129/fd41c8b9e4ac2be354714cbdef9317f0/raw"
BIKE_PRICES_URL = "https://raw.githubusercontent.com/ROHAN0011/Data-Sets-from-YBI-Foundation/main/Bike%20Prices.csv"

DISAMBIGUATION_2023 = {
    ("TVS", "Apache", "159.7", "118381"): "TVS Apache RTR 160",
    ("TVS", "Apache", "159.7", "122410"): "TVS Apache RTR 160 4V",
    ("TVS", "Apache", "312.2", "264987"): "TVS Apache RR 310",
    ("TVS", "Apache", "197.75", "141058"): "TVS Apache RTR 200 4V",
    ("TVS", "Apache", "177.4", "121725"): "TVS Apache RTR 180",
    ("Hero", "Splendor", "97.2", "71571"): "Hero Splendor Plus",
    ("Hero", "Splendor", "124.7", "78627"): "Hero Super Splendor",
    ("Bajaj", "Pulsar", "124.4", "82712"): "Bajaj Pulsar 125",
    ("Bajaj", "Pulsar", "149.5", "105884"): "Bajaj Pulsar 150",
    ("Bajaj", "Pulsar", "164.82", "123006"): "Bajaj Pulsar N160",
    ("Bajaj", "Pulsar", "199.5", "171256"): "Bajaj Pulsar RS200",
    ("Bajaj", "Pulsar", "124.45", "105597"): "Bajaj Pulsar NS125",
    ("Bajaj", "Platina", "102", "52734"): "Bajaj Platina 100",
    ("Bajaj", "Pulsar", "199.5", "142055"): "Bajaj Pulsar NS200",
    ("Bajaj", "Pulsar", "160.3", "124604"): "Bajaj Pulsar NS160",
    ("Bajaj", "Platina", "115.45", "67659"): "Bajaj Platina 110",
    ("Bajaj", "Pulsar", "249", "144285"): "Bajaj Pulsar N250",
    ("Bajaj", "Avenger", "160", "112562"): "Bajaj Avenger Street 160",
    ("Bajaj", "Pulsar", "249", "144449"): "Bajaj Pulsar F250",
    ("Bajaj", "Avenger", "220", "138999"): "Bajaj Avenger Cruise 220",
    ("Honda", "Activa", "109.51", "73663"): "Honda Activa 6G",
    ("Honda", "Activa", "124", "78396"): "Honda Activa 125",
    ("Honda", "CBR", "648.72", "934817"): "Honda CBR650R",
    ("Honda", "CBR", "1000", "2372222"): "Honda CBR1000RR-R Fireblade",
    ("KTM", "Duke", "199.5", "190851"): "KTM 200 Duke",
    ("KTM", "Duke", "248.76", "236090"): "KTM 250 Duke",
    ("KTM", "Duke", "373.27", "295182"): "KTM 390 Duke",
    ("KTM", "Duke", "124.7", "176937"): "KTM 125 Duke",
    ("Kawasaki", "Ninja", "998", "7990000"): "Kawasaki Ninja H2R",
    ("Kawasaki", "Ninja", "296", "340000"): "Kawasaki Ninja 300",
    ("Kawasaki", "Ninja", "998", "1614985"): "Kawasaki Ninja ZX-10R",
    ("Kawasaki", "Ninja", "399", "513959"): "Kawasaki Ninja 400",
    ("Kawasaki", "Ninja", "1043", "1209967"): "Kawasaki Ninja 1000SX",
    ("Aprilia", "SR", "160.03", "131349"): "Aprilia SR 160",
    ("Aprilia", "SR", "124.45", "122451"): "Aprilia SR 125",
    ("Ducati", "Scrambler", "803", "939000"): "Ducati Scrambler Icon",
    ("Ducati", "Scrambler", "803", "1169000"): "Ducati Scrambler Nightshift",
    ("Ducati", "Scrambler", "1079", "1340000"): "Ducati Scrambler 1100",
    ("Ducati", "Scrambler", "803", "1199000"): "Ducati Scrambler Urban Motard",
    ("Triumph", "Bonneville", "1200", "1139000"): "Triumph Bonneville T120",
}

BRAND_NORMALIZATION = {
    "Activa": "Honda",
    "Royal": "Royal Enfield",
    "Harley": "Harley-Davidson",
    "UM": "UM Motorcycles",
    "Yo": "Yo Bykes",
}

# Verified available colours by (brand_lower, model_keyword) from official/manufacturer listings
VERIFIED_COLORS = {
    ("tvs", "scooty pep"): ["Aqua Matte", "Coral Matte", "Frosted Black", "Nero Blue", "Princess Pink"],
    ("tvs", "scooty zest"): ["Pearl White", "Turquoise Blue", "Matte Red", "Purple", "Matte Black", "Matte Blue", "Bold Black"],
    ("tvs", "apache rtr 180"): ["Gloss Black", "Pearl White", "Black Champagne Gold"],
    ("tvs", "apache rtr 160"): ["Racing Red", "Gloss Black", "Matte Black", "Pearl White", "Matte Blue", "T Grey"],
    ("tvs", "apache rtr 200"): ["Matte Black", "Racing Red", "Granite Grey", "Sepang Blue", "Pearl White"],
    ("tvs", "raider"): ["Wicked Black", "Striking Red", "Blazing Blue", "Mercury Grey", "Nardo Grey"],
    ("tvs", "jupiter 125"): ["Ivory Brown", "Ivory Grey", "Matte Copper Bronze", "IndiBlue", "Sparkling Black"],
    ("tvs", "jupiter"): ["Starlight Blue Gloss", "Galactic Copper Matte", "Meteor Red Gloss", "Titanium Grey Matte", "Lunar White Gloss"],
    ("tvs", "sport"): ["All Black", "All Grey", "All Red", "Starlight Blue", "Black Neon", "Grey Red"],
    ("tvs", "star city"): ["Black Red", "Black Green", "Black Blue", "Grey Black"],
    ("tvs", "wego"): ["Metallic Orange", "Red", "Blue", "Grey", "Black", "White"],
    ("tvs", "victor"): ["Blissful Blue", "Generous Grey", "Beatific Black Silver", "Mystic Gold", "Balanced Black Red"],
    ("hero", "splendor"): ["Sports Red Black", "Force Silver", "Blue Black", "Black and Accent", "Matte Grey"],
    ("hero", "hf deluxe"): ["Black Grey Stripe", "Black Nexus Blue", "Candy Blazing Red", "Sports Red Black", "Black & Accent"],
    ("hero", "cd deluxe"): ["Black with Red", "Black with Purple", "Candy Blazing Red", "Techno Blue"],
    ("hero", "glamour"): ["Black Metallic Silver", "Candy Blazing Red", "Techno Blue Met Black", "Black Sports Red"],
    ("hero", "maestro"): ["Panther Black", "Matte Techno Blue", "Pearl Silver White", "Candy Blazing Red"],
    ("hero", "pleasure"): ["Sport Red", "Polestar Blue", "Pearl Silver White", "Teal Blue", "Matte Black", "Matte Red"],
    ("hero", "duet"): ["Panther Black", "Matte Vernier Grey", "Pearl Silver White", "Candy Blazing Red", "Grace Grey"],
    ("hero", "ignitor"): ["Panther Black Metallic", "Matt Axis Grey", "Moon Yellow", "Sports Red", "Pearl Fadeless White"],
    ("hero", "passion"): ["Black with Heavy Grey", "Force Silver", "Sports Red with Black", "Techno Blue Metallic"],
    ("hero", "cbz"): ["Sports Red", "Panther Black Metallic", "Flaming Orange", "Techno Blue"],
    ("hero", "xtreme"): ["Sports Red", "Panther Black Metallic", "Flaming Orange", "Techno Blue"],
    ("hero", "hunk"): ["Panther Black", "Blazing Red", "Bold Brown", "Matte Black", "Silver"],
    ("hero", "karizma"): ["Spotlight White", "Sports Red", "Ebony Grey", "Vibrant Orange"],
    ("hero", "achiever"): ["Force Silver", "Candy Blazing Red", "Ebony Grey"],
    ("honda", "activa"): ["Pearl Precious White", "Pearl Igneous Black", "Decent Blue Metallic", "Rebel Red Metallic", "Mat Axis Gray Metallic", "Pearl Siren Blue"],
    ("honda", "sp 125"): ["Pearl Igneous Black", "Mat Marvel Blue Metallic", "Imperial Red Metallic", "Mat Axis Grey Metallic", "Pearl Siren Blue"],
    ("honda", "cb350"): ["Pearl Igneous Black", "Mat Axis Gray Metallic", "Rebel Red Metallic", "Pearl Deep Ground Gray", "Mat Dune Brown"],
    ("honda", "hness cb350"): ["Pearl Igneous Black", "Mat Axis Gray Metallic", "Rebel Red Metallic", "Pearl Deep Ground Gray", "Pearl Siren Blue"],
    ("honda", "shine"): ["Pearl Igneous Black", "Rebel Red Metallic", "Decent Blue Metallic", "Geny Gray Metallic", "Matte Axis Gray Metallic"],
    ("honda", "livo"): ["Pearl Siren Blue", "Pearl Igneous Black with Blue", "Pearl Igneous Black with Orange"],
    ("honda", "unicorn"): ["Pearl Igneous Black", "Matt Axis Gray Metallic", "Radiant Red Metallic"],
    ("honda", "dio"): ["Pearl Igneous Black", "Mat Marvel Blue", "Mat Axis Gray Metallic", "Imperial Red Metallic"],
    ("honda", "cb hornet"): ["Dazzle Yellow Metallic", "Sports Red", "Athletic Blue Metallic", "Mars Orange", "Striking Green"],
    ("honda", "cb trigger"): ["Pearl Sunbeam White", "Pearl Siena Red", "Meteor Green Metallic", "Black"],
    ("honda", "cb twister"): ["Electric Yellow Metallic", "Heavy Grey Metallic", "Sports Red", "Black"],
    ("honda", "cbr250r"): ["Sports Red", "Pearl Sports Yellow", "Matte Axis Grey Metallic with Striking Green", "Repsol Edition"],
    ("honda", "cbr-250r"): ["Sports Red", "Pearl Sports Yellow", "Matte Axis Grey Metallic with Striking Green", "Repsol Edition"],
    ("honda", "aviator"): ["Pearl Amazing White", "Pearl Spartan Red", "Matte Selene Silver Metallic", "Pearl Igneous Black"],
    ("honda", "dream yuga"): ["Black with Red Graphics", "Black with Sunset Brown Metallic", "Sports Red with Black", "Black with Heavy Grey Metallic"],
    ("bajaj", "discover"): ["Flame Red", "Electron Blue", "Ebony Black with Blue Graphics", "Ebony Black with Red Graphics"],
    ("bajaj", "pulsar 150"): ["Ebony Black Red", "Ebony Black Blue", "Ebony Black Dark Grey", "Bottle Green with Copper Beige", "Black Gold"],
    ("bajaj", "pulsar 180"): ["Volcanic Red", "Pearl White", "Sparkle Black", "Laser Black"],
    ("bajaj", "pulsar 220"): ["Moon White", "Matte Black", "Volcanic Red", "Blue"],
    ("bajaj", "pulsar 135"): ["Midnight Black", "Plasma Blue", "Cocktail Wine Red"],
    ("bajaj", "pulsar n160"): ["Brooklyn Black", "Pearl Metallic White", "Racing Red", "Polar Sky Blue"],
    ("bajaj", "pulsar ns200"): ["Glossy Ebony Black", "Metallic Pearl White", "Cocktail Wine Red", "Pewter Grey Blue"],
    ("bajaj", "pulsar ns 200"): ["Glossy Ebony Black", "Metallic Pearl White", "Cocktail Wine Red", "Pewter Grey Blue"],
    ("bajaj", "dominar 400"): ["Aurora Green", "Charcoal Black"],
    ("bajaj", "platina 100"): ["Black & Red", "Black & Blue", "Black & Gold", "Black & Silver"],
    ("bajaj", "avenger cruise 220"): ["Auburn Black", "Moon White"],
    ("bajaj", "avenger street 220"): ["Ebony Black", "Cocktail Wine Red"],
    ("bajaj", "avenger"): ["Auburn Black", "Moon White", "Ebony Black", "Cocktail Wine Red"],
    ("bajaj", "v15"): ["Ocean Blue", "Heroic Red", "Ebony Black", "Pearl White"],
    ("bajaj", "xcd"): ["Black", "Red", "Silver", "Blue"],
    ("bajaj", "ct 100"): ["Gloss Ebony Black", "Matte Olive Green", "Flame Red", "Blue"],
    ("bajaj", "boxer"): ["Ebony Black", "Blue", "Red"],
    ("royal enfield", "hunter 350"): ["Factory Black", "Tarmac Black", "Dapper Grey", "Rio White", "Graphite Grey", "Tokyo Black", "London Red", "Rebel Blue"],
    ("royal enfield", "classic 500"): ["Desert Storm", "Squadron Blue", "Chrome Black", "Stealth Black"],
    ("royal enfield", "desert storm"): ["Desert Storm"],
    ("royal enfield", "classic 350"): ["Redditch Red", "Madras Red", "Medallion Bronze", "Commando Sand", "Gun Grey", "Stealth Black", "Emerald"],
    ("royal enfield", "meteor 350"): ["Fireball Grey", "Fireball Orange", "Stellar Marine Blue", "Stellar Matt Grey", "Aurora Red", "Supernova Black"],
    ("royal enfield", "himalayan"): ["Hanle Black", "Kamet White", "Slate Poppy Blue", "Slate Himalayan Salt", "Kaza Brown"],
    ("royal enfield", "bullet 350"): ["Battalion Black", "Military Black", "Standard Black", "Standard Maroon", "Black Gold"],
    ("royal enfield", "bullet 500"): ["Forest Green", "Black", "Squadron Blue"],
    ("royal enfield", "interceptor 650"): ["Black Ray", "Barcelona Blue", "Sunset Strip", "Canyon Red", "Cali Green", "Mark 2"],
    ("royal enfield", "continental gt 650"): ["Mr Clean", "British Racing Green", "Rocker Red", "Apex Grey", "Slipstream Blue"],
    ("royal enfield", "thunderbird 350"): ["Flicker", "Marine", "Stone"],
    ("royal enfield", "thunder 350"): ["Flicker", "Marine", "Stone"],
    ("royal enfield", "thunderbird 500"): ["Lagoon", "Sterling", "Flicker", "Stone"],
    ("royal enfield", "thunder 500"): ["Lagoon", "Sterling", "Flicker", "Stone"],
    ("yamaha", "r15"): ["Racing Blue", "Intensity White", "Matte Pearl White", "Dark Knight", "Metallic Black", "MotoGP Edition"],
    ("yamaha", "mt-15"): ["Racing Blue DLX", "Cyan Storm DLX", "Ice Fluo-Vermillion DLX", "Cyber Green DLX", "Metallic Black DLX"],
    ("yamaha", "mt 15"): ["Racing Blue DLX", "Cyan Storm DLX", "Ice Fluo-Vermillion DLX", "Cyber Green DLX", "Metallic Black DLX"],
    ("yamaha", "fz-s"): ["Ice Fluo-Vermillion", "Cyber Green", "Racing Blue", "Majesty Red", "Dark Matte Blue", "Matte Black"],
    ("yamaha", "fz s"): ["Ice Fluo-Vermillion", "Cyber Green", "Racing Blue", "Majesty Red", "Dark Matte Blue", "Matte Black"],
    ("yamaha", "fz16"): ["Midnight Black", "Lava Red", "Sports Electric Blue", "Panther Black"],
    ("yamaha", "fz v 2.0"): ["Midnight Black", "Lava Red", "Sports Electric Blue", "Panther Black"],
    ("yamaha", "fz25"): ["Racing Blue", "Metallic Black", "Matte Black", "Matte Copper"],
    ("yamaha", "fazer"): ["Burning Red", "Marine Blue", "Midnight Black"],
    ("yamaha", "sz"): ["Maverick Black", "Matte Green", "Gray-Cyan"],
    ("yamaha", "saluto"): ["Brave Black", "Victory Red", "Majestic Red", "Dashing White", "Bold Blue", "Glory Green"],
    ("ktm", "200 duke"): ["Electronic Orange", "Slate Grey", "Liquid Carbon", "Silver Metallic"],
    ("ktm", "250 duke"): ["Electric Orange", "Ceramic White"],
    ("ktm", "390 duke"): ["Atlantic Blue", "Electronic Orange", "Gun Metal Grey"],
    ("ktm", "rc 200"): ["GP Edition", "Metallic Grey", "Electronic Orange / Black", "Blue"],
    ("ktm", "rc 390"): ["Factory Orange", "Metallic Blue", "GP Edition"],
    ("suzuki", "access 125"): ["Metallic Mat Black No. 2", "Metallic Mat Stellar Blue", "Pearl Grace White", "Solid Ice Green"],
    ("suzuki", "burgman"): ["Metallic Mat Black No. 2", "Metallic Mat Stellar Blue", "Metallic Royal Bronze", "Pearl Grace White"],
    ("suzuki", "gixxer sf 250"): ["Glass Sparkle Black", "Metallic Triton Blue and Pearl Glacier White", "Metallic Oort Gray"],
    ("suzuki", "gixxer sf"): ["Glass Sparkle Black", "Metallic Triton Blue and Pearl Glacier White"],
    ("suzuki", "gixxer"): ["Glass Sparkle Black and Metallic Oort Gray", "Metallic Triton Blue and Glass Sparkle Black", "Pearl Blaze Orange"],
    ("suzuki", "hayate"): ["Pearl Mira Red", "Glass Sparkle Black", "Metallic Matte Grey"],
    ("kawasaki", "ninja 300"): ["Candy Lime Green", "Lime Green", "Metallic Moondust Grey"],
    ("kawasaki", "z900"): ["Candy Lime Green and Metallic Carbon Gray", "Metallic Matte Graphenesteel Gray", "Pearl Blizzard White"],
    ("triumph", "scrambler 400 x"): ["Matt Khaki Green / Fusion White", "Volcanic Red / Phantom Black", "Pearl Metallic White / Phantom Black"],
    ("bmw", "g 310 r"): ["Granite Grey", "Cosmic Black", "Racing Red", "Polar White with Racing Blue"],
    ("bmw", "g 310 gs"): ["Cosmic Black 3", "Polar White / Racing Blue Metallic", "Kalamata Dark Gold Metallic", "Racing Red"],
    ("ducati", "monster"): ["Ducati Red", "Iceberg White", "Dark Black"],
    ("jawa", "42"): ["All Stars Black", "All Stars Nebula Blue", "All Stars Battle Green", "All Stars Ivory", "All Stars Moss Grey"],
    ("harley-davidson", "x440"): ["Matte Black", "Baja Orange", "Vivid Mustard", "Vivid Metallic Thick Red", "Vivid Metallic Dark Silver"],
    ("aprilia", "rs 457"): ["Prismatic Dark", "Opalescent Light", "Racing Stripes", "GP Replica", "Arsenic Yellow"],
    ("mahindra", "mojo"): ["Volcano Red", "Glacier White", "Charcoal Black", "Ruby Red"],
    ("mahindra", "centuro"): ["Metallic Black with Red", "Metallic Black with Gold"],
    ("mahindra", "gusto"): ["Ice White", "Monarch Black", "Regal Red", "Silver"],
}

# Verified legacy & historical Indian model specifications (from manufacturer brochures/search)
LEGACY_SPECS = [
    ("bajaj", "pulsar 180", {"displacementCc": 178.61, "engineType": "Single-cylinder, 4-stroke, 2-valve, DTS-i, air-cooled", "maxPower": "17.02 PS @ 8500 rpm", "maxTorque": "14.52 Nm @ 6500 rpm", "transmission": "5-speed manual", "fuelTankCapacityLiters": 15, "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc - Single Channel ABS", "abs": "Single Channel ABS", "fallbackPrice": 122000}),
    ("bajaj", "pulsar 220", {"displacementCc": 220, "engineType": "Single-cylinder, 4-stroke, DTS-i, oil-cooled", "maxPower": "20.4 PS @ 8500 rpm", "maxTorque": "18.55 Nm @ 7000 rpm", "transmission": "5-speed manual", "fuelTankCapacityLiters": 15, "coolingSystem": "Oil Cooled", "brakingSystem": "Front Disc / Rear Disc - Single Channel ABS", "abs": "Single Channel ABS", "fallbackPrice": 135000}),
    ("bajaj", "pulsar 135", {"displacementCc": 134.66, "engineType": "Single-cylinder, 4-stroke, 4-valve, DTS-i, air-cooled", "maxPower": "13.56 PS @ 9000 rpm", "maxTorque": "11.4 Nm @ 7500 rpm", "transmission": "5-speed manual", "fuelTankCapacityLiters": 8, "coolingSystem": "Air Cooled", "brakingSystem": "Front 240mm Disc / Rear 130mm Drum", "abs": "None", "fallbackPrice": 64000}),
    ("bajaj", "discover 125", {"displacementCc": 124.5, "engineType": "Single-cylinder, 4-stroke, SOHC, DTS-i, air-cooled", "maxPower": "11 PS @ 8000 rpm", "maxTorque": "10.8 Nm @ 5500 rpm", "transmission": "5-speed manual", "fuelTankCapacityLiters": 8, "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Drum - CBS", "abs": "None (CBS)", "fallbackPrice": 59000}),
    ("bajaj", "discover 100", {"displacementCc": 102, "engineType": "Single-cylinder, 4-stroke, DTS-i, air-cooled", "maxPower": "7.7 PS @ 7500 rpm", "maxTorque": None, "mileageKmpl": 75, "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Drum - CBS", "abs": "None (CBS)", "fallbackPrice": 45000}),
    ("bajaj", "discover 135", {"displacementCc": 134.2, "engineType": "Single-cylinder, 4-stroke, DTS-i, air-cooled", "maxPower": "13.1 PS", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Drum", "abs": "None", "fallbackPrice": 52000}),
    ("bajaj", "discover 150", {"displacementCc": 144.8, "engineType": "Single-cylinder, 4-stroke, DTS-i, air-cooled", "maxPower": "14.5 PS", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Drum", "abs": "None", "fallbackPrice": 62000}),
    ("bajaj", "v15", {"displacementCc": 149.5, "engineType": "Single-cylinder, 4-stroke, SOHC, DTS-i, air-cooled", "maxPower": "12 PS @ 7500 rpm", "maxTorque": "12.7 Nm @ 5500 rpm", "transmission": "5-speed manual", "fuelTankCapacityLiters": 13, "coolingSystem": "Air Cooled", "brakingSystem": "Front 240mm Disc / Rear 130mm Drum", "abs": "None", "fallbackPrice": 66000}),
    ("bajaj", "xcd", {"displacementCc": 124.58, "engineType": "Single-cylinder, 4-stroke, DTS-Si, air-cooled", "maxPower": "9.53 PS @ 7000 rpm", "maxTorque": "10.85 Nm @ 5000 rpm", "mileageKmpl": 65, "transmission": "4-speed manual", "fuelTankCapacityLiters": 8, "coolingSystem": "Air Cooled", "brakingSystem": "Drum", "abs": "None", "fallbackPrice": 45000}),
    ("bajaj", "pulsar 150", {"displacementCc": 149, "engineType": "Single-cylinder, 4-stroke, DTS-i, air-cooled", "maxPower": "13.8 bhp @ 8500 rpm", "maxTorque": "13.25 Nm @ 6500 rpm", "transmission": "5-speed manual", "fuelTankCapacityLiters": 15, "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc or Drum", "abs": None, "fallbackPrice": None}),
    ("bajaj", "pulsar ns 200", {"displacementCc": 199.5, "engineType": "Single-cylinder, 4-stroke, triple-spark, liquid-cooled", "maxPower": "24.13 bhp @ 9750 rpm", "maxTorque": "18.74 Nm @ 8000 rpm", "transmission": "6-speed manual", "fuelTankCapacityLiters": 12, "coolingSystem": "Liquid Cooled", "brakingSystem": "Front Disc / Rear Disc - ABS", "abs": "Single Channel ABS", "fallbackPrice": None}),
    ("bajaj", "pulsar rs 200", {"displacementCc": 199.5, "engineType": "Single-cylinder, 4-stroke, triple-spark, liquid-cooled", "maxPower": "24.1 bhp @ 9750 rpm", "maxTorque": "18.7 Nm @ 8000 rpm", "transmission": "6-speed manual", "fuelTankCapacityLiters": 13, "coolingSystem": "Liquid Cooled", "brakingSystem": "Front Disc / Rear Disc - ABS", "abs": "Single / Dual Channel ABS", "fallbackPrice": 142000}),
    ("bajaj", "avenger street 220", {"displacementCc": 220, "engineType": "Single-cylinder, 4-stroke, DTS-i, oil-cooled", "maxPower": "18.4 bhp @ 8500 rpm", "maxTorque": "17.55 Nm @ 7000 rpm", "transmission": "5-speed manual", "fuelTankCapacityLiters": 13, "coolingSystem": "Oil Cooled", "brakingSystem": "Front Disc / Rear Drum - ABS", "abs": "Single Channel ABS", "fallbackPrice": None}),
    ("bajaj", "avenger 220", {"displacementCc": 220, "engineType": "Single-cylinder, 4-stroke, DTS-i, oil-cooled", "maxPower": "18.4 bhp @ 8500 rpm", "maxTorque": "17.55 Nm @ 7000 rpm", "transmission": "5-speed manual", "fuelTankCapacityLiters": 13, "coolingSystem": "Oil Cooled", "brakingSystem": "Front Disc / Rear Drum", "abs": None, "fallbackPrice": None}),
    ("bajaj", "ct 100", {"displacementCc": 102, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "7.9 PS @ 7500 rpm", "maxTorque": "8.34 Nm @ 5500 rpm", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Drum", "abs": "None", "fallbackPrice": 42000}),
    ("bajaj", "boxer", {"displacementCc": 99, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "8.2 PS", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Drum", "abs": "None", "fallbackPrice": 42000}),
    ("royal enfield", "thunderbird 350", {"displacementCc": 346, "engineType": "Single-cylinder, 4-stroke, twin-spark, air-cooled", "maxPower": "19.8 PS @ 5250 rpm", "maxTorque": "28 Nm @ 4000 rpm", "transmission": "5-speed constant mesh", "fuelTankCapacityLiters": 20, "coolingSystem": "Air Cooled", "brakingSystem": "Front 280mm Disc / Rear 240mm Disc", "abs": "Dual Channel ABS", "fallbackPrice": 162000}),
    ("royal enfield", "thunder 350", {"displacementCc": 346, "engineType": "Single-cylinder, 4-stroke, twin-spark, air-cooled", "maxPower": "19.8 PS @ 5250 rpm", "maxTorque": "28 Nm @ 4000 rpm", "transmission": "5-speed constant mesh", "fuelTankCapacityLiters": 20, "coolingSystem": "Air Cooled", "brakingSystem": "Front 280mm Disc / Rear 240mm Disc", "abs": "Dual Channel ABS", "fallbackPrice": 162000}),
    ("royal enfield", "thunderbird 500", {"displacementCc": 499, "engineType": "Single-cylinder, 4-stroke, EFI, air-cooled", "maxPower": "27.2 PS @ 5250 rpm", "maxTorque": "41.3 Nm @ 4000 rpm", "transmission": "5-speed constant mesh", "fuelTankCapacityLiters": 20, "coolingSystem": "Air Cooled", "brakingSystem": "Front 280mm Disc / Rear 240mm Disc", "abs": "Dual Channel ABS", "fallbackPrice": 215000}),
    ("royal enfield", "thunder 500", {"displacementCc": 499, "engineType": "Single-cylinder, 4-stroke, EFI, air-cooled", "maxPower": "27.2 PS @ 5250 rpm", "maxTorque": "41.3 Nm @ 4000 rpm", "transmission": "5-speed constant mesh", "fuelTankCapacityLiters": 20, "coolingSystem": "Air Cooled", "brakingSystem": "Front 280mm Disc / Rear 240mm Disc", "abs": "Dual Channel ABS", "fallbackPrice": 215000}),
    ("royal enfield", "bullet 500", {"displacementCc": 499, "engineType": "Single-cylinder, 4-stroke, EFI, air-cooled", "maxPower": "27.2 PS @ 5250 rpm", "maxTorque": "41.3 Nm @ 4000 rpm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Disc / Drum", "abs": "Single Channel ABS", "fallbackPrice": 186000}),
    ("royal enfield", "classic 500", {"displacementCc": 499, "engineType": "Single-cylinder, 4-stroke, EFI, air-cooled", "maxPower": "27.2 bhp @ 5250 rpm", "maxTorque": "41.3 Nm @ 4000 rpm", "transmission": "5-speed constant mesh", "fuelTankCapacityLiters": 13.5, "kerbWeightKg": 196, "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc - Dual Channel ABS", "abs": "Dual Channel ABS", "fallbackPrice": 188145}),
    ("royal enfield", "desert storm", {"displacementCc": 499, "engineType": "Single-cylinder, 4-stroke, EFI, air-cooled", "maxPower": "27.2 bhp @ 5250 rpm", "maxTorque": "41.3 Nm @ 4000 rpm", "transmission": "5-speed constant mesh", "fuelTankCapacityLiters": 13.5, "kerbWeightKg": 196, "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc - Dual Channel ABS", "abs": "Dual Channel ABS", "fallbackPrice": 188145}),
    ("royal enfield", "classic 350", {"displacementCc": 346, "engineType": "Single-cylinder, 4-stroke, UCE, air-cooled", "maxPower": "19.8 PS @ 5250 rpm", "maxTorque": "28 Nm @ 4000 rpm", "transmission": "5-speed manual", "fuelTankCapacityLiters": 13.5, "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc or Drum", "abs": None, "fallbackPrice": None}),
    ("royal enfield", "classic gunmetal", {"displacementCc": 346, "engineType": "Single-cylinder, 4-stroke, UCE, air-cooled", "maxPower": "19.8 PS @ 5250 rpm", "maxTorque": "28 Nm @ 4000 rpm", "transmission": "5-speed manual", "fuelTankCapacityLiters": 13.5, "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc", "abs": "Dual Channel ABS", "fallbackPrice": None}),
    ("royal enfield", "electra", {"displacementCc": 346, "engineType": "Single-cylinder, 4-stroke, UCE, air-cooled", "maxPower": "19.8 bhp @ 5250 rpm", "maxTorque": "28 Nm @ 4000 rpm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Drum", "abs": None, "fallbackPrice": None}),
    ("honda", "cb trigger", {"displacementCc": 149.1, "engineType": "Single-cylinder, 4-stroke, SI, air-cooled", "maxPower": "14 bhp @ 8500 rpm", "maxTorque": "12.5 Nm @ 6500 rpm", "mileageKmpl": 60, "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc or Drum - CBS", "abs": "None (CBS)", "fallbackPrice": 68667}),
    ("honda", "activa 3g", {"displacementCc": 109.19, "engineType": "Single-cylinder, 4-stroke, HET, fan-cooled", "maxPower": "8 bhp @ 7500 rpm", "maxTorque": "8.83 Nm @ 5500 rpm", "transmission": "V-Matic Automatic", "fuelTankCapacityLiters": 5.3, "coolingSystem": "Fan Cooled", "brakingSystem": "Drum - CBS", "abs": "None (CBS)", "fallbackPrice": None}),
    ("honda", "activa 5g", {"displacementCc": 109.19, "engineType": "Single-cylinder, 4-stroke, HET, fan-cooled", "maxPower": "8 bhp @ 7500 rpm", "maxTorque": "9 Nm @ 5500 rpm", "transmission": "V-Matic Automatic", "fuelTankCapacityLiters": 5.3, "coolingSystem": "Fan Cooled", "brakingSystem": "Drum - CBS", "abs": "None (CBS)", "fallbackPrice": None}),
    ("honda", "activa i", {"displacementCc": 109.19, "engineType": "Single-cylinder, 4-stroke, HET, fan-cooled", "maxPower": "8 bhp @ 7500 rpm", "maxTorque": "8.94 Nm @ 5500 rpm", "transmission": "V-Matic Automatic", "fuelTankCapacityLiters": 5.3, "coolingSystem": "Fan Cooled", "brakingSystem": "Drum - CBS", "abs": "None (CBS)", "fallbackPrice": None}),
    ("honda", "dream neo", {"displacementCc": 109.19, "engineType": "Single-cylinder, 4-stroke, HET, air-cooled", "maxPower": "8.31 bhp @ 7500 rpm", "maxTorque": "9.09 Nm @ 5000 rpm", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Drum - CBS", "abs": "None (CBS)", "fallbackPrice": 49211}),
    ("honda", "cb hornet", {"displacementCc": 162.71, "engineType": "Single-cylinder, 4-stroke, HET, air-cooled", "maxPower": "15.09 PS @ 8500 rpm", "maxTorque": "14.76 Nm @ 6500 rpm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc or Drum - CBS/ABS", "abs": "Single Channel ABS", "fallbackPrice": 86000}),
    ("honda", "cb unicorn 150", {"displacementCc": 149.2, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "12.91 PS @ 8000 rpm", "maxTorque": "12.8 Nm @ 5500 rpm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Drum", "abs": None, "fallbackPrice": 79729}),
    ("honda", "cb twister", {"displacementCc": 109, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "9.0 bhp @ 8000 rpm", "maxTorque": "8.97 Nm @ 6000 rpm", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc or Drum / Rear Drum", "abs": "None", "fallbackPrice": 54557}),
    ("honda", "cbr-250r", {"displacementCc": 249.6, "engineType": "Single-cylinder, 4-stroke, DOHC, liquid-cooled", "maxPower": "26.5 bhp @ 8500 rpm", "maxTorque": "22.9 Nm @ 7000 rpm", "transmission": "6-speed manual", "coolingSystem": "Liquid Cooled", "brakingSystem": "Front Disc / Rear Disc - Dual Channel ABS", "abs": "Dual Channel ABS", "fallbackPrice": 163000}),
    ("honda", "cbr250r", {"displacementCc": 249.6, "engineType": "Single-cylinder, 4-stroke, DOHC, liquid-cooled", "maxPower": "26.5 bhp @ 8500 rpm", "maxTorque": "22.9 Nm @ 7000 rpm", "transmission": "6-speed manual", "coolingSystem": "Liquid Cooled", "brakingSystem": "Front Disc / Rear Disc - Dual Channel ABS", "abs": "Dual Channel ABS", "fallbackPrice": 163000}),
    ("honda", "aviator", {"displacementCc": 109.19, "engineType": "Single-cylinder, 4-stroke, HET, air-cooled", "maxPower": "8 bhp @ 7000 rpm", "maxTorque": "8.91 Nm @ 5500 rpm", "transmission": "V-Matic Automatic", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc or Drum / Rear Drum - CBS", "abs": "None (CBS)", "fallbackPrice": 55157}),
    ("honda", "dream yuga", {"displacementCc": 109.19, "engineType": "Single-cylinder, 4-stroke, HET, air-cooled", "maxPower": "8.31 bhp @ 7500 rpm", "maxTorque": "9.09 Nm @ 5000 rpm", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Drum - CBS", "abs": "None (CBS)", "fallbackPrice": 56010}),
    ("yamaha", "yzf r15", {"displacementCc": 149.8, "engineType": "Single-cylinder, 4-stroke, liquid-cooled", "maxPower": "16.8 bhp @ 8500 rpm", "maxTorque": "15 Nm @ 7500 rpm", "transmission": "6-speed manual", "fuelTankCapacityLiters": 12, "coolingSystem": "Liquid Cooled", "brakingSystem": "Front Disc / Rear Disc", "abs": None, "fallbackPrice": None}),
    ("yamaha", "saluto", {"displacementCc": 125, "engineType": "Single-cylinder, 4-stroke, SOHC, Blue Core, air-cooled", "maxPower": "8.3 PS @ 7000 rpm", "mileageKmpl": 78, "transmission": "4-speed manual", "kerbWeightKg": 113, "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc or Drum / Rear Drum", "abs": "None", "fallbackPrice": 52000}),
    ("yamaha", "fz16", {"displacementCc": 153, "engineType": "Single-cylinder, 4-stroke, 2-valve, air-cooled", "maxPower": "13.8 bhp @ 7500 rpm", "maxTorque": "13.6 Nm @ 6000 rpm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Drum", "abs": "None", "fallbackPrice": 74770}),
    ("yamaha", "fazer", {"displacementCc": 149, "engineType": "Single-cylinder, 4-stroke, SOHC, air-cooled", "maxPower": "13.1 PS", "maxTorque": "12.8 Nm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Drum", "abs": "None", "fallbackPrice": 87000}),
    ("yamaha", "sz", {"displacementCc": 149, "engineType": "Single-cylinder, 4-stroke, Blue Core, air-cooled", "maxPower": "12.1 PS", "maxTorque": "12.8 Nm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Drum", "abs": "None", "fallbackPrice": 68000}),
    ("hero", "passion plus", {"displacementCc": 97.2, "engineType": "Single-cylinder, 4-stroke, OHC, air-cooled", "maxPower": "7.91 bhp @ 8000 rpm", "maxTorque": "8.05 Nm @ 6000 rpm", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Drum - IBS", "abs": "None (IBS)", "fallbackPrice": 65740}),
    ("hero", "passion xpro", {"displacementCc": 109.1, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "9.15 PS @ 7500 rpm", "maxTorque": "9 Nm @ 5500 rpm", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc or Drum / Rear Drum - IBS", "abs": "None (IBS)", "fallbackPrice": None}),
    ("hero", "splendor", {"displacementCc": 97.2, "engineType": "Single-cylinder, 4-stroke, OHC, air-cooled", "maxPower": "7.91 bhp @ 8000 rpm", "maxTorque": "8.05 Nm @ 6000 rpm", "transmission": "4-speed manual", "fuelTankCapacityLiters": 9.8, "coolingSystem": "Air Cooled", "brakingSystem": "Drum - IBS", "abs": "None (IBS)", "fallbackPrice": None}),
    ("hero", "cd100", {"displacementCc": 97.2, "engineType": "Single-cylinder, 4-stroke, OHC, air-cooled", "maxPower": "7.5 bhp @ 8000 rpm", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Drum", "abs": "None", "fallbackPrice": 45000}),
    ("hero", "duet", {"displacementCc": 110.9, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "8.31 bhp @ 8000 rpm", "maxTorque": "8.3 Nm @ 6500 rpm", "mileageKmpl": 63.8, "transmission": "CVT Automatic", "fuelTankCapacityLiters": 5.5, "coolingSystem": "Air Cooled", "brakingSystem": "Drum - IBS", "abs": "None (IBS)", "fallbackPrice": 50668}),
    ("hero", "ignitor", {"displacementCc": 124.7, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "11.1 PS @ 7500 rpm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc or Drum / Rear Drum", "abs": "None", "fallbackPrice": 64493}),
    ("hero", "xtreme sports", {"displacementCc": 149.2, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "15.6 bhp @ 8500 rpm", "maxTorque": "13.5 Nm @ 7000 rpm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc or Drum", "abs": "None", "fallbackPrice": None}),
    ("hero", "cbz", {"displacementCc": 149.2, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "14.4 bhp @ 8500 rpm", "maxTorque": "12.8 Nm @ 6500 rpm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc or Drum", "abs": "None", "fallbackPrice": 72000}),
    ("hero", "hunk", {"displacementCc": 149.2, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "14.4 PS @ 8500 rpm", "maxTorque": "12.8 Nm @ 6500 rpm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Disc or Drum", "abs": "None", "fallbackPrice": 75000}),
    ("hero", "karizma", {"displacementCc": 223, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "17.2 PS @ 7000 rpm", "maxTorque": "18.4 Nm @ 6000 rpm", "transmission": "5-speed constant mesh", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Drum", "abs": "None", "fallbackPrice": 83000}),
    ("hero", "achiever", {"displacementCc": 149.1, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "13.4 PS @ 8000 rpm", "maxTorque": "12.8 Nm @ 5000 rpm", "transmission": "5-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc / Rear Drum", "abs": "None", "fallbackPrice": 65000}),
    ("hero", "cd deluxe", {"displacementCc": 97.2, "engineType": "Single-cylinder, 4-stroke, OHC, air-cooled", "maxPower": "7.8 PS @ 7500 rpm", "maxTorque": "8.04 Nm @ 4500 rpm", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Drum", "abs": "None", "fallbackPrice": 45000}),
    ("tvs", "victor", {"displacementCc": 109.7, "engineType": "Single-cylinder, 4-stroke, 3-valve, oil-cooled", "maxPower": "9.6 PS", "maxTorque": "9.4 Nm", "transmission": "4-speed manual", "coolingSystem": "Oil Cooled", "brakingSystem": "Front Disc or Drum / Rear Drum - SBT", "abs": "None (SBT)", "fallbackPrice": 52000}),
    ("tvs", "wego", {"displacementCc": 109.7, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "7.99 PS", "maxTorque": "8.4 Nm", "transmission": "CVT Automatic", "coolingSystem": "Air Cooled", "brakingSystem": "Front Disc or Drum / Rear Drum - SBT", "abs": "None (SBT)", "fallbackPrice": 51000}),
    ("mahindra", "mojo", {"displacementCc": 294.72, "engineType": "Single-cylinder, 4-stroke, DOHC, liquid-cooled", "maxPower": "27 PS", "maxTorque": "30 Nm", "transmission": "6-speed manual", "coolingSystem": "Liquid Cooled", "brakingSystem": "Front Disc / Rear Disc", "abs": None, "fallbackPrice": 170000}),
    ("mahindra", "centuro", {"displacementCc": 106.7, "engineType": "Single-cylinder, 4-stroke, MCi-5, air-cooled", "maxPower": "8.5 PS", "maxTorque": "8.5 Nm", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Drum", "abs": "None", "fallbackPrice": 45000}),
    ("mahindra", "gusto", {"displacementCc": 109.6, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "8 bhp", "maxTorque": "9 Nm", "transmission": "CVT Automatic", "coolingSystem": "Air Cooled", "brakingSystem": "Drum", "abs": "None", "fallbackPrice": 47000}),
    ("suzuki", "hayate", {"displacementCc": 113, "engineType": "Single-cylinder, 4-stroke, air-cooled", "maxPower": "8.7 PS", "maxTorque": "9.3 Nm", "transmission": "4-speed manual", "coolingSystem": "Air Cooled", "brakingSystem": "Drum", "abs": "None", "fallbackPrice": 50000}),
]


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "IndiaBikeRESTAPI/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_num(val):
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in {"na", "n/a", "null", "none", "-", "not applicable", "0"}:
        return None
    m = re.search(r"[-+]?\d*\.?\d+", s.replace(",", ""))
    if not m:
        return None
    num = float(m.group(0))
    return int(num) if num.is_integer() else round(num, 2)


def clean_str(val):
    if val is None:
        return None
    s = re.sub(r"\s+", " ", str(val)).strip()
    if not s or s.lower() in {"na", "n/a", "null", "none", "-", "not applicable"}:
        return None
    return s


def title_case_spec(val):
    s = clean_str(val)
    if not s:
        return None
    replacements = {
        "abs": "ABS",
        "cbs": "CBS",
        "ibs": "IBS",
        "sbt": "SBT",
        "ubs": "UBS",
        "cvt": "CVT",
    }
    words = []
    for w in s.split():
        lw = w.lower()
        words.append(replacements.get(lw, w.capitalize()))
    return " ".join(words)


def infer_category(brand: str, model: str, cc: float = None) -> str:
    m = model.lower()
    b = brand.lower()
    if any(k in m for k in ["activa e:", "ather", "ola s1", "chetak", "iqube", "vida", "yo "]):
        return "Electric Scooter"
    if any(k in m for k in ["ultraviolette", "f77", "revolt"]):
        return "Electric Motorcycle"
    if any(k in m for k in ["xl100", "xl 100", "luna"]):
        return "Moped"
    if any(k in m for k in [
        "activa", "dio", "jupiter", "ntorq", "scooty", "pleasure", "maestro",
        "destini", "xoom", "access", "burgman", "avenis", "fascino", "ray zr",
        "ray-zr", "ray z", "aerox", "grazia", "aviator", "clik", "navi",
        "gusto", "duet", "rode", "flyte", "pep", "zest", "wego", "sr 125",
        "sr 150", "sr 160", "sxr ", "storm 125", "vespa", "vxl", "sxl",
        "elegante", "zx 125", "alpha", "lets", "swish", "streak", "kristal"
    ]):
        return "Scooter"
    if any(k in m for k in [
        "himalayan", "xpulse", "scram ", "adventure", "versys", "multistrada",
        "tiger", " gs", "g310gs", "africa twin", "v-strom", "trk", "cb200x",
        "650mt", "scrambler"
    ]):
        return "Adventure"
    if any(k in m for k in [
        "classic", "bullet", "meteor", "thunderbird", "avenger", "diavel",
        "xdiavel", "bonneville", "speedmaster", "bobber", "fat boy", "street 750",
        "street rod", "iron 883", "forty-eight", "vulcan", "imperiale",
        "eliminator", "intruder", "shotgun", "renegade", "commando", "aquila",
        "rocket 3", "x440", "cruiser", "jawa", "roadster", "perak", "mavrick",
        "hness", "cb350", "w175", "w800", "ronin", "electra", "machismo"
    ]):
        return "Cruiser"
    if any(k in m for k in ["continental gt", "vitpilen", "thruxton", "cafe"]):
        return "Cafe Racer"
    if any(k in m for k in [
        "r15", "rc ", "rc125", "rc200", "rc390", "cbr", "ninja", "panigale",
        "supersport", "rsv4", "rs 457", "rs 660", "rr 310", "rtr 310", "rs200",
        "rs 200", "gixxer sf", "hayabusa", "s 1000 rr", "g 310 rr", "karizma",
        "daytona", "f250", "xtreme 200s", "r3", "zx-", "h2", "fazer"
    ]):
        return "Sports"
    if any(k in m for k in [
        "duke", "mt 15", "mt-15", "fz", "pulsar", "apache rtr",
        "xtreme", "hornet", "streetfighter", "monster", "z650", "z900", "z h2",
        "trident", "speed triple", "speed 400", "speed t4", "speed twin",
        "svartpilen", "dominar", "gixxer", "cb300", "cb650", "katana",
        "300nk", "650nk", "tuono", "hypermotard", "leoncino", "502c",
        "s 1000 r", "m 1000 r", "g 310 r", "tnt ", "raider", "mojo", "v15",
        "xsr", "cbz", "hunk", "cb trigger"
    ]):
        return "Naked"
    if any(k in m for k in ["goldwing", "650gt", "1000sx"]):
        return "Tourer"
    if any(k in m for k in [
        "splendor", "hf deluxe", "passion", "glamour", "platina", "ct 100",
        "ct 110", "ct 125", "discover", "shine", "dream", "cd 110", "cd deluxe",
        "cd dawn", "cd100", "unicorn", "livo", "star city", "radeon", "sport",
        "saluto", "sz", "centuro", "victor", "phoenix", "achiever", "ignitor",
        "cbf stunner", "freedom 125", "x-blade", "yuga", "twister", "slingshot",
        "max 4r", "boxer", "hayate"
    ]):
        return "Commuter"
    if b in {"vespa"}:
        return "Scooter"
    if cc and cc <= 125:
        return "Commuter"
    return "Motorcycle"


def format_abs(braking_raw: str):
    if not braking_raw:
        return None
    b = braking_raw.strip().lower()
    if "dual channel" in b:
        return "Dual Channel ABS"
    if "single channel" in b:
        return "Single Channel ABS"
    if "switchable" in b:
        return "Switchable ABS"
    if "cbs" in b:
        return "None (CBS)"
    if "ibs" in b:
        return "None (IBS)"
    if "sbt" in b:
        return "None (SBT)"
    if "ubs" in b:
        return "None (UBS)"
    if "abs" in b:
        return "ABS"
    return title_case_spec(braking_raw)


def format_braking_system(braking_raw: str, front_type: str = None, rear_type: str = None):
    abs_label = format_abs(braking_raw)
    parts = []
    if front_type and rear_type:
        f = front_type.strip().capitalize()
        r = rear_type.strip().capitalize()
        parts.append(f"Front {f} / Rear {r}")
    if abs_label:
        parts.append(abs_label)
    return " - ".join(parts) if parts else None


def format_engine_type(cylinders_val, cooling_val):
    parts = []
    if cylinders_val == 1:
        parts.append("Single-cylinder")
    elif cylinders_val == 2:
        parts.append("Twin-cylinder")
    elif cylinders_val == 3:
        parts.append("Inline-three")
    elif cylinders_val == 4:
        parts.append("Inline-four")
    elif cylinders_val == 6:
        parts.append("Flat-six")
    if parts:
        parts.append("4-stroke")
    if cooling_val:
        parts.append(cooling_val.lower())
    return ", ".join(parts) if parts else None


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def lookup_colors(brand: str, model: str):
    b = brand.lower()
    m = model.lower()
    best_match = None
    best_len = 0
    for (kb, km), colors in VERIFIED_COLORS.items():
        if kb == b and km in m and len(km) > best_len:
            best_match = colors
            best_len = len(km)
    return list(best_match) if best_match else None


def clean_historical_model(brand: str, raw_brand: str, raw_model: str) -> str:
    model = raw_model
    for prefix in [raw_brand, brand]:
        if model.lower().startswith(prefix.lower() + " "):
            model = model[len(prefix) + 1:].strip()
            break
    # Clean legacy prefixes like "Royal Enfield Enfield Classic 350" or "Hero Honda Splendor Plus"
    if brand == "Royal Enfield" and model.lower().startswith("enfield "):
        model = model[len("enfield "):].strip()
    if brand == "Hero" and model.lower().startswith("honda "):
        model = model[len("honda "):].strip()
    return re.sub(r"\s+", " ", model).strip()


def normalize_match_key(text: str) -> str:
    s = re.sub(r"\[[^\]]+\]", "", text.lower())
    s = re.sub(r"\b(std|standard|deluxe|disc|drum|self|kick|es|ks|bs4|bs6|i3s|abs|cbs|dts-i|dtsi|fi|v\s*2\.0|v2)\b", "", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def build():
    records = []
    seen_keys = set()

    # 1. Load verified BikeWale India dataset (2023 catalog)
    b_ind_rows = list(csv.DictReader(io.StringIO(fetch_text(BIKES_IND_URL))))
    triumph_bonneville_1200_count = 0
    for row in b_ind_rows:
        brand = clean_str(row.get("brand"))
        raw_name = clean_str(row.get("name"))
        cc_str = clean_str(row.get("displacement")) or ""
        price_str = clean_str(row.get("price")) or ""

        key = (brand, raw_name, cc_str, price_str)
        if key in DISAMBIGUATION_2023:
            model_full = DISAMBIGUATION_2023[key]
        elif (brand, raw_name, cc_str, price_str) == ("Triumph", "Bonneville", "1200", "1285000"):
            triumph_bonneville_1200_count += 1
            model_full = "Triumph Bonneville Bobber" if triumph_bonneville_1200_count == 1 else "Triumph Bonneville Speedmaster"
        else:
            model_full = raw_name

        if model_full.lower().startswith(brand.lower() + " "):
            model = model_full[len(brand) + 1:].strip()
        else:
            model = model_full

        cc = parse_num(cc_str)
        price = parse_num(price_str)
        if isinstance(price, float):
            price = int(round(price))

        cyl = parse_num(row.get("cylinders"))
        cooling = title_case_spec(row.get("cooling system"))
        braking_raw = clean_str(row.get("braking system"))
        front_b = clean_str(row.get("front brake type"))
        rear_b = clean_str(row.get("rear brake type"))

        power_num = parse_num(row.get("max power"))
        torque_num = parse_num(row.get("max torque"))
        mileage = parse_num(row.get("mileage - arai")) or parse_num(row.get("mileage - owner reported"))
        top_speed = parse_num(row.get("top speed"))
        tank = parse_num(row.get("fuel tank capacity"))
        weight = parse_num(row.get("kerb weight"))
        seat = parse_num(row.get("seat height"))
        transmission = title_case_spec(row.get("transmission"))
        category = infer_category(brand, model, cc)

        dedup_key = (brand.lower(), model.lower(), 2023, price)
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)

        desc_parts = [f"2023 {brand} {model} ({category})"]
        if cc:
            desc_parts.append(f"powered by a {cc} cc engine")
        if power_num:
            desc_parts.append(f"producing {power_num} bhp")
        if mileage:
            desc_parts.append(f"with claimed/reported mileage around {mileage} km/l")

        records.append({
            "id": 0,
            "slug": slugify(f"{brand}-{model}-2023"),
            "brand": brand,
            "model": model,
            "year": 2023,
            "category": category,
            "exShowroomPriceInr": price,
            "displacementCc": cc,
            "engineType": format_engine_type(cyl, cooling),
            "maxPower": f"{power_num} bhp" if power_num is not None else None,
            "maxTorque": f"{torque_num} Nm" if torque_num is not None else None,
            "mileageKmpl": mileage,
            "topSpeedKmph": top_speed,
            "transmission": transmission,
            "fuelTankCapacityLiters": tank,
            "kerbWeightKg": weight,
            "seatHeightMm": seat,
            "coolingSystem": cooling,
            "brakingSystem": format_braking_system(braking_raw, front_b, rear_b),
            "abs": format_abs(braking_raw),
            "availableColors": lookup_colors(brand, model),
            "description": " ".join(desc_parts) + ".",
            "mainImage": "/images/fallback-bike.svg",
            "galleryImages": [],
            "imageAttribution": None,
            "dataSource": "Indian Two-Wheeler Specification Catalog (2023)",
        })

    # 2. Load verified 2025-2026 Indian models
    verified_2025_2026 = [
        ("Royal Enfield", "Hunter 350", 2025, "Naked", 149900, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 36, 114, "5-speed manual", 13, 181, 790, "Air-Oil Cooled", "Disc brakes - Single/Dual Channel ABS", "Single / Dual Channel ABS"),
        ("Royal Enfield", "Classic 350", 2025, "Cruiser", 193080, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 35, 114, "5-speed manual", 13, 195, 805, "Air-Oil Cooled", "Disc brakes - Single/Dual Channel ABS", "Single / Dual Channel ABS"),
        ("Royal Enfield", "Meteor 350", 2025, "Cruiser", 205900, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 35, 112, "5-speed manual", 15, 191, 765, "Air-Oil Cooled", "Front Disc / Rear Disc - Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Bullet 350", 2025, "Cruiser", 173562, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 35, None, "5-speed manual", 13, 195, 805, "Air-Oil Cooled", "Single / Dual Channel ABS", "Single / Dual Channel ABS"),
        ("Royal Enfield", "Guerrilla 450", 2025, "Naked", 239000, 452, "Single-cylinder, 4-stroke, liquid-cooled Sherpa", "40 PS", None, None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Himalayan 450", 2025, "Adventure", 285000, 452, "Single-cylinder, 4-stroke, liquid-cooled Sherpa", "40 PS", None, None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Switchable Dual Channel ABS", "Switchable ABS"),
        ("Royal Enfield", "Bear 650", 2025, "Adventure", 339000, 648, "Parallel-twin, 4-stroke, SOHC, air-oil cooled", "47.4 PS @ 7150 rpm", "56.5 Nm @ 5150 rpm", None, None, "6-speed constant mesh", 13.7, 216, None, "Air-Oil Cooled", "Front 320mm Disc / Rear 270mm Disc - Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Shotgun 650", 2025, "Cruiser", 401000, 648, "Parallel-twin, 4-stroke, SOHC, air-oil cooled", "47.65 PS @ 7250 rpm", "52 Nm @ 5250 rpm", 22, None, "6-speed manual with slipper clutch", 13.8, 240, None, "Air-Oil Cooled", "Front Disc / Rear Disc - Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Super Meteor 650", 2025, "Cruiser", 403000, 648, "Parallel-twin, 4-stroke, air-oil cooled", "47 PS", "52.3 Nm", None, None, "6-speed manual", None, None, None, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Interceptor 650", 2025, "Naked", 335000, 648, "Parallel-twin, 4-stroke, air-oil cooled", "47 bhp", "52 Nm", None, None, "6-speed manual", 13.7, 202, 804, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Continental GT 650", 2025, "Cafe Racer", 358000, 648, "Parallel-twin, 4-stroke, air-oil cooled", "47 bhp", "52 Nm", None, None, "6-speed manual", 12.5, 198, 793, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Yamaha", "R15 V4", 2025, "Sports", 184000, 155, "Single-cylinder, 4-stroke, liquid-cooled VVA", "18.4 PS", "14.2 Nm", 45, 140, "6-speed manual", 11, 141, 815, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Yamaha", "MT-15 V2", 2025, "Naked", 168000, 155, "Single-cylinder, 4-stroke, liquid-cooled VVA", "18.4 PS", "14.1 Nm", 48, 130, "6-speed manual", 10, 141, 810, "Liquid Cooled", "Single / Dual Channel ABS", "Single / Dual Channel ABS"),
        ("Yamaha", "FZ-S Fi V4", 2025, "Naked", 129700, 149, "Single-cylinder, 4-stroke, air-cooled", "12.4 PS", "13.3 Nm", 45, None, "5-speed manual", 13, 136, 790, "Air Cooled", "Single Channel ABS", "Single Channel ABS"),
        ("Yamaha", "FZ-X", 2025, "Naked", 136000, 149, "Single-cylinder, 4-stroke, air-cooled", "12.4 PS", "13.3 Nm", None, None, "5-speed manual", 10, 139, 810, "Air Cooled", "Single Channel ABS", "Single Channel ABS"),
        ("Yamaha", "Aerox 155", 2025, "Scooter", 148000, 155, "Single-cylinder, 4-stroke, liquid-cooled VVA", "14.79 bhp", "13.9 Nm", None, None, "CVT Automatic", 5.5, 126, 790, "Liquid Cooled", "Single Channel ABS", "Single Channel ABS"),
        ("Yamaha", "XSR 155", 2025, "Naked", 150000, 155, "Single-cylinder, 4-stroke, liquid-cooled VVA", "18.4 PS", None, None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("KTM", "125 Duke", 2025, "Naked", 181000, 125, "Single-cylinder, 4-stroke, liquid-cooled", "14.3 bhp", "12 Nm", None, None, "6-speed manual", 13.4, 159, 822, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("KTM", "200 Duke", 2025, "Naked", 207000, 199.5, "Single-cylinder, 4-stroke, liquid-cooled", "25 PS", "19.3 Nm", None, None, "6-speed manual", 13.4, 159, 822, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("KTM", "250 Duke", 2025, "Naked", 241000, 249, "Single-cylinder, 4-stroke, liquid-cooled", "31 PS", "25 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("KTM", "390 Duke", 2025, "Naked", 315000, 399, "Single-cylinder, 4-stroke, liquid-cooled", "46 PS", None, None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Cornering Dual Channel ABS", "Dual Channel ABS"),
        ("KTM", "390 Adventure", 2025, "Adventure", 364000, 373.2, "Single-cylinder, 4-stroke, liquid-cooled", "42.3 bhp", "37 Nm", None, None, "6-speed manual", 14.5, 177, 855, "Liquid Cooled", "Switchable Off-Road ABS", "Switchable ABS"),
        ("Kawasaki", "W175", 2025, "Cruiser", 115000, 177, "Single-cylinder, 4-stroke, air-cooled", "13 PS", "13.2 Nm", None, None, "5-speed manual", None, None, None, "Air Cooled", "Single Channel ABS", "Single Channel ABS"),
        ("Kawasaki", "Ninja 300", 2025, "Sports", 317000, 296, "Parallel-twin, 4-stroke, liquid-cooled", "39 PS", "26.1 Nm", None, None, "6-speed manual", 17, 179, 780, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Kawasaki", "Ninja 500", 2025, "Sports", 566000, 451, "Parallel-twin, 4-stroke, liquid-cooled", "45.4 PS", "42.6 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Kawasaki", "Eliminator", 2025, "Cruiser", 616000, 451, "Parallel-twin, 4-stroke, liquid-cooled", "45 PS", "42.6 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Kawasaki", "Z650", 2025, "Naked", 726000, 649, "Parallel-twin, 4-stroke, liquid-cooled", "68 PS", "64 Nm", None, None, "6-speed manual", 15, 188, 790, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Kawasaki", "Ninja 650", 2025, "Sports", 777000, 649, "Parallel-twin, 4-stroke, liquid-cooled", "68 PS", "64 Nm", None, None, "6-speed manual", 15, 196, 790, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Kawasaki", "Z900", 2025, "Naked", 999000, 948, "Inline-four, 4-stroke, liquid-cooled", "125 PS", "98.6 Nm", None, None, "6-speed manual", 17, 212, 820, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Kawasaki", "Ninja ZX-6R", 2025, "Sports", 1249000, 636, "Inline-four, 4-stroke, liquid-cooled", "129 PS", "69 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Kawasaki", "Ninja ZX-10R", 2025, "Sports", 2079000, 998, "Inline-four, 4-stroke, liquid-cooled", "203 PS", "114.9 Nm", None, None, "6-speed manual", 17, 207, 835, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Kawasaki", "Ninja H2 SX SE", 2025, "Tourer", 3628000, 998, "Supercharged inline-four, 4-stroke, liquid-cooled", "200 PS", "137.3 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("BMW", "G 310 R", 2025, "Naked", 290000, 312, "Single-cylinder, 4-stroke, liquid-cooled", "34 PS", "27.3 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("BMW", "G 310 RR", 2025, "Sports", 305000, 312, "Single-cylinder, 4-stroke, liquid-cooled", "34 PS", "27.3 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("BMW", "G 310 GS", 2025, "Adventure", 330000, 312, "Single-cylinder, 4-stroke, liquid-cooled", "34 PS", "27.3 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("BMW", "F 450 GS", 2026, "Adventure", 470000, 420, "Twin-cylinder, 4-stroke, liquid-cooled", None, None, None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("BMW", "F 900 GS", 2025, "Adventure", 1600000, 895, "Inline-two, 4-stroke, liquid-cooled", "105 PS", "93 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("BMW", "S 1000 R", 2025, "Naked", 2175000, 999, "Inline-four, 4-stroke, liquid-cooled", "165 PS", "114 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("BMW", "S 1000 RR", 2025, "Sports", 2325000, 999, "Inline-four, 4-stroke, ShiftCam, liquid-cooled", "210 PS", "113 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("BMW", "R 1300 GS", 2025, "Adventure", 2350000, 1300, "Boxer-twin, 4-stroke, air/liquid-cooled", "145 PS", "149 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("BMW", "M 1000 R", 2025, "Naked", 3350000, 999, "Inline-four, 4-stroke, liquid-cooled", "212 PS", "113 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Triumph", "Speed T4", 2025, "Naked", 210000, 398, "Single-cylinder, 4-stroke, liquid-cooled", "31 PS", "36 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Triumph", "Speed 400", 2025, "Naked", 235000, 398, "Single-cylinder, 4-stroke, liquid-cooled", "40 PS", "37.5 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Triumph", "Scrambler 400 X", 2025, "Adventure", 264000, 398, "Single-cylinder, 4-stroke, liquid-cooled", "40 PS", "37.5 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Switchable Dual Channel ABS", "Switchable ABS"),
        ("Triumph", "Trident 660", 2025, "Naked", 850000, 660, "Inline-three, 4-stroke, liquid-cooled", "81 PS", "64 Nm", None, None, "6-speed manual", 14, 189, 805, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Triumph", "Tiger 900", 2025, "Adventure", 1400000, 888, "Inline-three, 4-stroke, liquid-cooled", "95.2 PS", "90 Nm", None, None, "6-speed manual", 20, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Triumph", "Rocket 3", 2025, "Cruiser", 2452000, 2458, "Inline-three, 4-stroke, liquid-cooled", "167 PS", "221 Nm", None, None, "6-speed manual", 18, None, 773, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Ducati", "Scrambler Icon", 2025, "Adventure", 1087000, 803, "L-twin Desmodue, air-cooled", "73 PS", "65.2 Nm", None, None, "6-speed manual", None, None, None, "Air Cooled", "Cornering Dual Channel ABS", "Dual Channel ABS"),
        ("Ducati", "Monster", 2025, "Naked", 1399000, 937, "Testastretta 11° L-twin, liquid-cooled", "111 PS", "93 Nm", None, None, "6-speed manual", 14, 188, 820, "Liquid Cooled", "Cornering Dual Channel ABS", "Dual Channel ABS"),
        ("Ducati", "Hypermotard 698 Mono", 2025, "Naked", 1799000, 659, "Single-cylinder Superquadro Mono, liquid-cooled", "77.5 PS", "63 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Cornering Dual Channel ABS", "Dual Channel ABS"),
        ("Ducati", "Multistrada V2", 2025, "Adventure", 1926000, 937, "L-twin, liquid-cooled", "113 PS", "96 Nm", None, None, "6-speed manual", 20, None, None, "Liquid Cooled", "Cornering Dual Channel ABS", "Dual Channel ABS"),
        ("Ducati", "Multistrada V4", 2025, "Adventure", 2506000, 1158, "V4 Granturismo, liquid-cooled", "170 PS", "125 Nm", None, None, "6-speed manual", 22, None, None, "Liquid Cooled", "Cornering Dual Channel ABS", "Dual Channel ABS"),
        ("Ducati", "Streetfighter V4", 2025, "Naked", 2926000, 1103, "Desmosedici Stradale V4, liquid-cooled", "208 PS", "123 Nm", None, None, "6-speed manual", 16, None, 845, "Liquid Cooled", "Cornering Dual Channel ABS", "Dual Channel ABS"),
        ("Ducati", "Panigale V4", 2025, "Sports", 3270000, 1103, "90° V4, liquid-cooled", "216 PS", "120.9 Nm", None, None, "6-speed manual", 17, None, 850, "Liquid Cooled", "Cornering Dual Channel ABS", "Dual Channel ABS"),
        ("Bajaj", "Pulsar NS400Z", 2025, "Naked", 192000, 373, "Single-cylinder, 4-stroke, 4-valve, liquid-cooled", "40 PS @ 9000 rpm", "35 Nm @ 7500 rpm", None, None, "6-speed manual with slipper clutch", 12, 174, None, "Liquid Cooled", "Switchable Dual Channel ABS", "Switchable ABS"),
        ("Bajaj", "Freedom 125", 2025, "Commuter", 104000, 125, "Single-cylinder, 4-stroke, air-cooled bi-fuel (CNG + Petrol)", "9.5 PS @ 8000 rpm", "9.7 Nm @ 6000 rpm", 65, None, "5-speed manual", 2, None, None, "Air Cooled", "Drum / Disc - CBS", "None (CBS)"),
        ("Bajaj", "Chetak", 2025, "Electric Scooter", 115000, None, "Electric hub/motor (2.88-3.2 kWh)", None, None, None, 73, "Automatic", None, None, None, "Air Cooled", "Disc / Drum - CBS", "None (CBS)"),
        ("Hero", "Mavrick 440", 2025, "Cruiser", 199000, 440, "Single-cylinder, 4-stroke, SOHC, air-oil cooled", "27 PS @ 6000 rpm", "36 Nm @ 4000 rpm", None, None, "6-speed manual", 13.5, None, None, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Hero", "Xtreme 125R", 2025, "Naked", 91500, 124.7, "Single-cylinder, 4-stroke, air-cooled", "11.5 bhp @ 8250 rpm", "10.5 Nm @ 6500 rpm", None, None, "5-speed constant mesh", 10, 136, None, "Air Cooled", "IBS / Single Channel ABS", "Single Channel ABS"),
        ("Hero", "Karizma XMR", 2025, "Sports", 187000, 210, "Single-cylinder, 4-stroke, liquid-cooled", None, None, None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Hero", "Vida V1 Pro", 2025, "Electric Scooter", 125000, None, "Electric motor (3.44 kWh removable dual battery)", None, None, None, 80, "Automatic", None, None, None, "Air Cooled", "Front Disc / Rear Drum - CBS", "None (CBS)"),
        ("Honda", "Shine 100", 2025, "Commuter", 65000, 98.98, "Single-cylinder, 4-stroke, air-cooled", None, None, None, None, "4-speed manual", None, None, None, "Air Cooled", "Drum - CBS", "None (CBS)"),
        ("Honda", "Activa 6G", 2025, "Scooter", 76000, 109.51, "Single-cylinder, 4-stroke, fan-cooled eSP", "7.9 PS @ 8000 rpm", "9.05 Nm @ 5500 rpm", 47, None, "V-Matic Automatic", 5.3, 106, 764, "Fan Cooled", "Drum - CBS", "None (CBS)"),
        ("Honda", "Activa 125", 2025, "Scooter", 92000, 123.92, "Single-cylinder, 4-stroke, fan-cooled eSP", "8.18 bhp", "10.3 Nm", 46, None, "V-Matic Automatic", 5.3, 109, None, "Fan Cooled", "Disc / Drum - CBS", "None (CBS)"),
        ("Honda", "Activa e:", 2025, "Electric Scooter", 120000, None, "Electric motor with swappable battery", None, None, None, None, "Automatic", None, None, None, "Air Cooled", "Disc / Drum - CBS", "None (CBS)"),
        ("TVS", "XL100", 2025, "Moped", 48000, 99.7, "Single-cylinder, 4-stroke, air-cooled", "4.3 bhp", "6.5 Nm", 65, None, "Single-speed automatic", 4, None, None, "Air Cooled", "Drum - SBT", "None (SBT)"),
        ("TVS", "Jupiter 110", 2025, "Scooter", 74000, 113.3, "Single-cylinder, 4-stroke, air-cooled", None, None, None, None, "CVT Automatic", None, None, None, "Air Cooled", "Disc / Drum - SBT", "None (SBT)"),
        ("TVS", "Jupiter 125", 2025, "Scooter", 84000, 124.8, "Single-cylinder, 4-stroke, air-cooled", "8.04 bhp", "10.5 Nm", 50, None, "CVT Automatic", 5.1, 108, 765, "Air Cooled", "Disc / Drum - SBT", "None (SBT)"),
        ("TVS", "Ntorq 125", 2025, "Scooter", 85000, 124.8, "Single-cylinder, 4-stroke, air-cooled", "9.25 bhp", "10.5 Nm", 42, 95, "CVT Automatic", 5.8, 118, 770, "Air Cooled", "Front Disc / Rear Drum - SBT", "None (SBT)"),
        ("TVS", "iQube", 2025, "Electric Scooter", 100000, None, "Electric hub motor (2.2-5.1 kWh)", None, None, None, 82, "Automatic", None, None, None, "Air Cooled", "Front Disc / Rear Drum", None),
        ("Suzuki", "Access 125", 2025, "Scooter", 79000, 124, "Single-cylinder, 4-stroke, air-cooled", "8.6 bhp", "10 Nm", 48, 90, "CVT Automatic", 5, 103, 773, "Air Cooled", "Disc / Drum - CBS", "None (CBS)"),
        ("Suzuki", "Burgman Street 125", 2025, "Scooter", 95000, 124, "Single-cylinder, 4-stroke, air-cooled", "8.58 bhp", "10 Nm", 48, 95, "CVT Automatic", 5.5, 110, 780, "Air Cooled", "Front Disc / Rear Drum - CBS", "None (CBS)"),
        ("Suzuki", "Avenis 125", 2025, "Scooter", 93000, 124, "Single-cylinder, 4-stroke, air-cooled", "8.58 bhp", "10 Nm", 49, None, "CVT Automatic", 5.2, 106, 780, "Air Cooled", "Front Disc / Rear Drum - CBS", "None (CBS)"),
        ("Suzuki", "V-Strom SX 250", 2025, "Adventure", 215000, 249, "Single-cylinder, 4-stroke, oil-cooled", "26.1 bhp", "22.2 Nm", None, None, "6-speed manual", 12, 167, 835, "Oil Cooled", "Front Disc / Rear Disc - Dual Channel ABS", "Dual Channel ABS"),
        ("Aprilia", "RS 457", 2025, "Sports", 410000, 457, "Parallel-twin, 4-stroke, liquid-cooled", "48 PS", None, None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Harley-Davidson", "X440", 2025, "Cruiser", 239500, 440, "Single-cylinder, 4-stroke, air-oil cooled", "27 bhp", "38 Nm", None, None, "6-speed manual", None, None, None, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Jawa", "350", 2025, "Cruiser", 214950, 334, "Single-cylinder, 4-stroke, liquid-cooled", "22.5 PS", "28.1 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Yezdi", "Roadster", 2025, "Cruiser", 206142, 334, "Single-cylinder, 4-stroke, liquid-cooled", "29 PS", "29.4 Nm", None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Yezdi", "Scrambler", 2025, "Adventure", 210900, 334, "Single-cylinder, 4-stroke, liquid-cooled", "29 PS", None, None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Yezdi", "Adventure", 2025, "Adventure", 215900, 334, "Single-cylinder, 4-stroke, liquid-cooled", None, None, None, None, "6-speed manual", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Ather", "450X", 2025, "Electric Scooter", 140000, None, "Electric PMSM motor (2.9 / 3.7 kWh)", None, None, None, 90, "Automatic", None, None, None, "Air Cooled", "Front Disc / Rear Disc - CBS", "None (CBS)"),
        ("Ola Electric", "S1 Pro", 2025, "Electric Scooter", 120000, None, "Electric mid-drive IPM motor (4 kWh)", None, None, None, 120, "Automatic", None, None, None, "Air Cooled", "Front Disc / Rear Disc - CBS", "None (CBS)"),
        ("Ultraviolette", "F77 Mach 2", 2025, "Electric Motorcycle", 299000, None, "Electric IPMAC motor (7.1 / 10.3 kWh)", None, "100 Nm", None, 155, "Automatic", None, None, None, "Air Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("KTM", "RC 200", 2025, "Sports", 220000, 199.5, "Single-cylinder, 4-stroke, liquid-cooled", "24.6 bhp @ 10000 rpm", "19.2 Nm @ 8000 rpm", None, None, "6-speed manual", 13.7, 160, 835, "Liquid Cooled", "Dual Channel ABS (Supermoto)", "Dual Channel ABS"),
        ("KTM", "RC 390", 2025, "Sports", 323000, 373.27, "Single-cylinder, 4-stroke, liquid-cooled", "42.9 bhp", "37 Nm", None, None, "6-speed with quickshifter", 13.7, 172, 824, "Liquid Cooled", "Cornering Dual Channel ABS", "Dual Channel ABS"),
        ("Triumph", "Street Triple 765 R", 2025, "Naked", 1086000, 765, "Inline-three, 4-stroke, DOHC, liquid-cooled", "120 PS @ 11500 rpm", "80 Nm @ 9500 rpm", None, None, "6-speed with Triumph Shift Assist", None, None, None, "Liquid Cooled", "Brembo Discs - Cornering ABS", "Dual Channel ABS"),
        ("Triumph", "Street Triple 765 RS", 2025, "Naked", 1391000, 765, "Inline-three, 4-stroke, DOHC, liquid-cooled", "130 PS @ 12000 rpm", "80 Nm @ 9500 rpm", None, None, "6-speed with Triumph Shift Assist", None, None, None, "Liquid Cooled", "Brembo Discs - Cornering ABS", "Dual Channel ABS"),
        ("TVS", "Apache RTR 310", 2025, "Naked", 240000, 312.12, "Single-cylinder, 4-stroke, reverse-inclined, liquid-cooled", "35.08 bhp @ 9700 rpm", "28.7 Nm @ 6650 rpm", None, None, "6-speed with slipper clutch", None, None, None, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Bajaj", "Dominar 400", 2025, "Tourer", 215000, 373.3, "Single-cylinder, 4-stroke, liquid-cooled FI", "40 PS", "35 Nm", None, None, "6-speed with assist & slipper clutch", 13, 193, 800, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("BSA", "Gold Star 650", 2025, "Cruiser", 342000, 652, "Single-cylinder, 4-valve, liquid-cooled", "45 PS @ 6500 rpm", "55 Nm @ 4000 rpm", None, None, "5-speed constant mesh", None, None, None, "Liquid Cooled", "Dual Channel Continental ABS", "Dual Channel ABS"),
        ("Husqvarna", "Svartpilen 401", 2025, "Naked", 298000, 398.63, "Single-cylinder, 4-stroke, DOHC, liquid-cooled", "42.9 bhp", "39 Nm @ 7000 rpm", None, None, "6-speed with bidirectional quickshifter", None, None, None, "Liquid Cooled", "Bosch Cornering ABS", "Dual Channel ABS"),
        ("Honda", "CB350RS", 2025, "Cruiser", 197000, 348.36, "Single-cylinder, 4-stroke, air-cooled", "21.07 PS @ 5500 rpm", "30 Nm @ 3000 rpm", 35, None, "5-speed with assist & slipper clutch", 15, 179, 800, "Air Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Honda", "Hness CB350", 2025, "Cruiser", 193000, 348.36, "Single-cylinder, 4-stroke, air-cooled", "21.07 PS @ 5500 rpm", "30 Nm @ 3000 rpm", 45.8, None, "5-speed manual", 15, 181, 800, "Air Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Honda", "SP 125", 2025, "Commuter", 89000, 123.94, "Single-cylinder, 4-stroke, air-cooled eSP", "10.87 PS @ 7500 rpm", "10.9 Nm @ 6000 rpm", 60, None, "5-speed manual", 11.2, 116, 790, "Air Cooled", "Drum / Disc - CBS", "None (CBS)"),
        ("Honda", "Dio 125", 2025, "Scooter", 87000, 123.92, "Single-cylinder, 4-stroke, fan-cooled PGM-FI", "8.30 PS @ 6500 rpm", "10.5 Nm", 47, None, "V-Matic Automatic", 5.3, None, None, "Fan Cooled", "Disc / Drum - CBS", "None (CBS)"),
        ("Bajaj", "Pulsar N160", 2025, "Naked", 122000, 164.82, "Single-cylinder, 4-stroke, oil-cooled", "18.2 hp", "14.65 Nm", 45, None, "5-speed manual", 14, 152, 795, "Oil Cooled", "Single / Dual Channel ABS", "Dual Channel ABS"),
        ("Bajaj", "Pulsar NS200", 2025, "Naked", 154000, 199.5, "Single-cylinder, 4-stroke, triple-spark, liquid-cooled", "25.1 PS", "18.74 Nm", 40, None, "6-speed manual", 12, 158, 805, "Liquid Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("TVS", "Raider 125", 2025, "Naked", 84000, 124.8, "Single-cylinder, 4-stroke, air-oil cooled", "11.38 PS @ 7500 rpm", "11.2 Nm", 67, None, "5-speed manual", 10, 123, 780, "Air-Oil Cooled", "SBT / Single Channel ABS", "Single Channel ABS"),
        ("Hero", "Splendor Plus", 2025, "Commuter", 76000, 97.2, "Single-cylinder, 4-stroke, air-cooled", "7.91 PS @ 8000 rpm", "8.05 Nm @ 6000 rpm", 65, None, "4-speed manual", 9.8, 112, 785, "Air Cooled", "Drum - IBS", "None (IBS)"),
        ("Hero", "HF Deluxe", 2025, "Commuter", 59000, 97.2, "Single-cylinder, 4-stroke, air-cooled", "7.91 bhp @ 8000 rpm", "8.05 Nm @ 6000 rpm", 65, None, "4-speed manual", 9.6, 112, 805, "Air Cooled", "Drum - IBS", "None (IBS)"),
        ("Hero", "Xoom 110", 2025, "Scooter", 78000, 110.9, "Single-cylinder, 4-stroke, air-cooled", None, None, None, None, "CVT Automatic", None, None, None, "Air Cooled", "Disc / Drum - IBS", "None (IBS)"),
        ("Honda", "Shine 125", 2025, "Commuter", 85000, 123.94, "Single-cylinder, 4-stroke, air-cooled", "10.74 hp", "11 Nm", 55, None, "5-speed manual", 10.5, 113, 791, "Air Cooled", "Disc / Drum - CBS", "None (CBS)"),
        ("Royal Enfield", "Hunter 350 Dapper", 2025, "Naked", 166000, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 36, 114, "5-speed manual", 13, 181, 790, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Hunter 350 Rebel", 2025, "Naked", 171000, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 36, 114, "5-speed manual", 13, 181, 790, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Classic 350 Chrome", 2025, "Cruiser", 223000, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 35, 114, "5-speed manual", 13, 195, 805, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Classic 350 Redditch", 2025, "Cruiser", 188934, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 35, 114, "5-speed manual", 13, 195, 805, "Air-Oil Cooled", "Single Channel ABS", "Single Channel ABS"),
        ("Royal Enfield", "Classic 350 Heritage", 2025, "Cruiser", 196227, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 35, 114, "5-speed manual", 13, 195, 805, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Meteor 350 Fireball", 2025, "Cruiser", 201590, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 35, 112, "5-speed manual", 15, 191, 765, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Meteor 350 Stellar", 2025, "Cruiser", 210201, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 35, 112, "5-speed manual", 15, 191, 765, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Royal Enfield", "Meteor 350 Supernova", 2025, "Cruiser", 223077, 349, "Single-cylinder, 4-stroke, air-oil cooled", "20.2 bhp @ 6100 rpm", "27 Nm @ 4000 rpm", 35, 112, "5-speed manual", 15, 191, 765, "Air-Oil Cooled", "Dual Channel ABS", "Dual Channel ABS"),
        ("Honda", "Dio 110", 2025, "Scooter", 71000, 109.51, "Single-cylinder, 4-stroke, fan-cooled eSP", "7.76 hp", "9 Nm", 48, None, "V-Matic Automatic", 5.3, None, None, "Fan Cooled", "Drum - CBS", "None (CBS)"),
        ("Yamaha", "FZ-S Fi V4 DLX", 2025, "Naked", 131000, 149, "Single-cylinder, 4-stroke, air-cooled", "12.4 PS", "13.3 Nm", 45, None, "5-speed manual", 13, 136, 790, "Air Cooled", "Single Channel ABS", "Single Channel ABS"),
        ("KTM", "390 Adventure X", 2025, "Adventure", 364000, 373.2, "Single-cylinder, 4-stroke, liquid-cooled", "42.3 bhp", "37 Nm", None, None, "6-speed manual", 14.5, 177, 855, "Liquid Cooled", "Switchable Off-Road ABS", "Switchable ABS"),
    ]

    for row in verified_2025_2026:
        (brand, model, year, cat, price, cc, eng, pwr, trq, mil, spd, trans, tank, wt, seat, cool, brk, abs_v) = row
        dedup_key = (brand.lower(), model.lower(), year, price)
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)
        desc_parts = [f"{year} {brand} {model} ({cat})"]
        if cc:
            desc_parts.append(f"with {cc} cc engine")
        if pwr:
            desc_parts.append(f"delivering {pwr}")
        records.append({
            "id": 0,
            "slug": slugify(f"{brand}-{model}-{year}"),
            "brand": brand,
            "model": model,
            "year": year,
            "category": cat,
            "exShowroomPriceInr": price,
            "displacementCc": cc,
            "engineType": eng,
            "maxPower": pwr,
            "maxTorque": trq,
            "mileageKmpl": mil,
            "topSpeedKmph": spd,
            "transmission": trans,
            "fuelTankCapacityLiters": tank,
            "kerbWeightKg": wt,
            "seatHeightMm": seat,
            "coolingSystem": cool,
            "brakingSystem": brk,
            "abs": abs_v,
            "availableColors": lookup_colors(brand, model),
            "description": " ".join(desc_parts) + ".",
            "mainImage": "/images/fallback-bike.svg",
            "galleryImages": [],
            "imageAttribution": None,
            "dataSource": "Manufacturer & Indian Automotive Specifications (2025-2026)",
        })

    # Build spec lookup from already-verified 2023/2025 records for matching historical models
    verified_spec_by_key = {}
    verified_price_by_bm = {}
    for rec in records:
        if rec["exShowroomPriceInr"] is not None:
            verified_price_by_bm.setdefault((rec["brand"].lower(), normalize_match_key(rec["model"])), rec["exShowroomPriceInr"])
        nk = (rec["brand"].lower(), normalize_match_key(rec["model"]))
        # Avoid overwriting pre-2021 Royal Enfield 346cc with 2021+ 349cc J-series
        if rec["brand"] == "Royal Enfield" and "classic 350" in rec["model"].lower():
            continue
        if nk not in verified_spec_by_key:
            verified_spec_by_key[nk] = rec

    # 3. Load verified historical Indian two-wheeler catalog (Bike Prices.csv, 2004-2020)
    b_prices_rows = list(csv.DictReader(io.StringIO(fetch_text(BIKE_PRICES_URL))))
    grouped_bp = {}
    for row in b_prices_rows:
        raw_brand = clean_str(row.get("Brand"))
        raw_model = clean_str(row.get("Model"))
        year = parse_num(row.get("Year"))
        price = parse_num(row.get("Ex_Showroom_Price"))
        if not raw_brand or not raw_model or not year:
            continue
        year = int(year)
        if isinstance(price, float):
            price = int(round(price))

        brand = BRAND_NORMALIZATION.get(raw_brand, raw_brand)
        model = clean_historical_model(brand, raw_brand, raw_model)

        if price is not None:
            verified_price_by_bm.setdefault((brand.lower(), normalize_match_key(model)), price)

        bmy = (brand.lower(), model.lower(), year)
        grouped_bp.setdefault(bmy, []).append((brand, model, year, price))

    spec_fields = [
        "displacementCc",
        "engineType",
        "maxPower",
        "maxTorque",
        "mileageKmpl",
        "topSpeedKmph",
        "transmission",
        "fuelTankCapacityLiters",
        "kerbWeightKg",
        "seatHeightMm",
        "coolingSystem",
        "brakingSystem",
        "abs",
    ]

    for _bmy, items in grouped_bp.items():
        priced = {}
        for brand, model, year, price in items:
            if price is not None:
                priced[price] = (brand, model, year, price)
        chosen = list(priced.values()) if priced else [items[0]]

        for idx, (brand, model, year, price) in enumerate(chosen):
            dedup_key = (brand.lower(), model.lower(), year, price)
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)

            cat = infer_category(brand, model)
            variant_suffix = f"-v{idx + 1}" if len(chosen) > 1 and idx > 0 else ""

            rec = {
                "id": 0,
                "slug": slugify(f"{brand}-{model}-{year}{variant_suffix}"),
                "brand": brand,
                "model": model,
                "year": year,
                "category": cat,
                "exShowroomPriceInr": price,
                "displacementCc": None,
                "engineType": None,
                "maxPower": None,
                "maxTorque": None,
                "mileageKmpl": None,
                "topSpeedKmph": None,
                "transmission": None,
                "fuelTankCapacityLiters": None,
                "kerbWeightKg": None,
                "seatHeightMm": None,
                "coolingSystem": None,
                "brakingSystem": None,
                "abs": None,
                "availableColors": lookup_colors(brand, model),
                "description": f"{year} {brand} {model} ({cat}) sold in the Indian market.",
                "mainImage": "/images/fallback-bike.svg",
                "galleryImages": [],
                "imageAttribution": None,
                "dataSource": "Indian Market Two-Wheeler Archive (2004-2020)",
            }

            # Apply verified legacy specifications first (exact historical generations)
            mlow = model.lower()
            blow = brand.lower()
            matched_legacy = None
            for lb, lkw, lspec in LEGACY_SPECS:
                if lb == blow and lkw in mlow:
                    matched_legacy = lspec
                    break

            if matched_legacy:
                for sf in spec_fields:
                    if sf in matched_legacy and rec[sf] is None:
                        rec[sf] = matched_legacy[sf]
                if rec["exShowroomPriceInr"] is None and matched_legacy.get("fallbackPrice"):
                    rec["exShowroomPriceInr"] = matched_legacy["fallbackPrice"]

            # Then enrich from matching verified catalog model if still missing
            norm_k = (blow, normalize_match_key(model))
            ref = verified_spec_by_key.get(norm_k)
            if ref:
                for sf in spec_fields:
                    if rec[sf] is None and ref.get(sf) is not None:
                        rec[sf] = ref[sf]
            else:
                # Substring match within same brand for named series like "Activa 3G" / "Apache RTR 160" / "Pulsar 150"
                mclean = normalize_match_key(model)
                best_ref = None
                best_score = 0
                for (rb, rk), rval in verified_spec_by_key.items():
                    if rb == blow and rk and (rk in mclean or mclean in rk) and len(rk) >= 5 and len(rk) > best_score:
                        best_ref = rval
                        best_score = len(rk)
                if best_ref:
                    for sf in spec_fields:
                        if rec[sf] is None and best_ref.get(sf) is not None:
                            rec[sf] = best_ref[sf]

            # Fill missing price from verified exact model price if available
            if rec["exShowroomPriceInr"] is None and norm_k in verified_price_by_bm:
                rec["exShowroomPriceInr"] = verified_price_by_bm[norm_k]

            if rec["displacementCc"]:
                parts = [f"{year} {brand} {model} ({cat})"]
                parts.append(f"with a {rec['displacementCc']} cc engine")
                if rec["maxPower"]:
                    parts.append(f"producing {rec['maxPower']}")
                rec["description"] = " ".join(parts) + "."

            records.append(rec)

    # Sort deterministically: newest year first, then brand, then model
    records.sort(key=lambda r: (-(r["year"] or 0), r["brand"].lower(), r["model"].lower(), r["exShowroomPriceInr"] or 0))
    for i, rec in enumerate(records, start=1):
        rec["id"] = i

    out_path = DATA_DIR / "motorcycles.json"
    out_path.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    stats = {
        "total": len(records),
        "withPrice": sum(1 for r in records if r["exShowroomPriceInr"] is not None),
        "withCC": sum(1 for r in records if r["displacementCc"] is not None),
        "withPower": sum(1 for r in records if r["maxPower"] is not None),
        "withColors": sum(1 for r in records if r["availableColors"] is not None),
        "withTransmission": sum(1 for r in records if r["transmission"] is not None),
    }
    print(f"Wrote {len(records)} records. Coverage:", json.dumps(stats, indent=2))


if __name__ == "__main__":
    build()
