import os
#!/usr/bin/env python3
"""PRT | brands.py - Brand/Model database (31 brands) + icons."""

# icon = emoji badge shown on brand strip button
BRANDS = {
    "Samsung": ["Galaxy A01", "Galaxy A02", "Galaxy A03", "Galaxy A04", "Galaxy A05",
                "Galaxy A10", "Galaxy A11", "Galaxy A12", "Galaxy A13", "Galaxy A14",
                "Galaxy A20", "Galaxy A21s", "Galaxy A22", "Galaxy A23", "Galaxy A24",
                "Galaxy A30", "Galaxy A31", "Galaxy A32", "Galaxy A33", "Galaxy A34",
                "Galaxy A50", "Galaxy A51", "Galaxy A52", "Galaxy A53", "Galaxy A54",
                "Galaxy S10", "Galaxy S20", "Galaxy S21", "Galaxy S22", "Galaxy S23",
                "Galaxy S24", "Galaxy S24 Ultra", "Galaxy Note 10", "Galaxy Note 20",
                "Galaxy M11", "Galaxy M12", "Galaxy M32", "Galaxy F13",
                "Galaxy J2 Core", "Galaxy J7 Prime", "Galaxy Z Flip 4", "Galaxy Z Fold 4"],
    "Xiaomi / Redmi": ["Redmi 9A", "Redmi 9C", "Redmi 10", "Redmi 10A", "Redmi 10C",
                       "Redmi 12", "Redmi 12C", "Redmi 13C", "Redmi Note 8", "Redmi Note 9",
                       "Redmi Note 10", "Redmi Note 11", "Redmi Note 12", "Redmi Note 13",
                       "Redmi Note 8 Pro", "Redmi Note 9 Pro", "Redmi Note 10 Pro",
                       "Redmi Note 11 Pro", "Redmi Note 12 Pro", "Mi 8", "Mi 9", "Mi 10",
                       "Mi 11", "Mi 11 Lite", "Poco X3", "Poco X5", "Poco M3", "Poco M4",
                       "Poco F1", "Poco F3", "Xiaomi 11T", "Xiaomi 12", "Xiaomi 13"],
    "Tecno": ["Spark 4", "Spark 5", "Spark 6", "Spark 7", "Spark 8", "Spark 9",
              "Spark 10", "Spark Go 2020", "Spark Go 2021", "Spark Go 2023",
              "Camon 12", "Camon 15", "Camon 16", "Camon 17", "Camon 18", "Camon 19",
              "Camon 20", "Pouvoir 3", "Pouvoir 4", "Pop 4", "Pop 5", "Pop 7",
              "Phantom 9", "Phantom X", "Tecno K7", "Tecno KB8", "Tecno KC8"],
    "Infinix": ["Hot 8", "Hot 9", "Hot 10", "Hot 11", "Hot 12", "Hot 20", "Hot 30",
                "Hot S3", "Hot S4", "Note 5", "Note 7", "Note 8", "Note 10", "Note 11",
                "Note 12", "Smart 4", "Smart 5", "Smart 6", "Smart 7", "Zero 8",
                "Zero X", "S4", "S5 Lite", "X680B", "X6511", "X6515"],
    "Itel": ["A16", "A17", "A23", "A25", "A32", "A33", "A37", "A48", "A49",
             "S16", "S17", "S18", "P33", "P36", "P38", "P40", "Vision 1", "Vision 2"],
    "Huawei": ["Y5", "Y5p", "Y6", "Y6p", "Y7", "Y7a", "Y7 Prime", "Y8p", "Y9",
               "Y9 Prime", "P20", "P20 Lite", "P30", "P30 Lite", "P40 Lite",
               "Nova 3", "Nova 5T", "Nova 7i", "Nova 8i", "Nova 9", "Mate 20",
               "Mate 30", "Mate 40", "Honor 8X", "Honor 9X", "Honor 20"],
    "Oppo": ["A1k", "A3s", "A5s", "A12", "A15", "A16", "A17", "A31", "A33", "A37",
             "A53", "A54", "A55", "A57", "A72", "A73", "A74", "A76", "A78", "A92",
             "A93", "A94", "A96", "F5", "F7", "F9", "F11", "F17", "F19", "F21",
             "Reno 3", "Reno 5", "Reno 6", "Reno 7", "Reno 8", "Reno 10"],
    "Realme": ["C1", "C2", "C3", "C11", "C12", "C15", "C21", "C25", "C25s", "C30",
               "C31", "C33", "C35", "C53", "C55", "5i", "5 Pro", "6", "6 Pro",
               "7", "7i", "8", "8i", "9", "9i", "9 Pro", "Narzo 20", "Narzo 30",
               "Narzo 50", "Narzo 50A", "GT Neo 3"],
    "Vivo": ["Y11", "Y12", "Y15", "Y17", "Y19", "Y20", "Y21", "Y22", "Y33s",
             "Y53s", "Y75", "Y100", "Y1s", "Y3s", "Y91", "V15", "V17", "V19",
             "V20", "V21", "V23", "V25", "X50", "X60", "X70", "X80", "X90"],
    "Nokia": ["1.3", "1.4", "2.3", "2.4", "3.1", "3.4", "4.2", "5.1", "5.4",
              "6.1", "6.2", "7.2", "8.3", "G10", "G11", "G21", "C01 Plus",
              "C20", "C21", "C30", "X10", "X20"],
    "Oukitel": ["C16", "C18", "C21", "C22", "C23 Pro", "K9", "W6", "WP5", "WP7",
                "WP8", "WP10", "WP12", "WP15", "WP19"],
    "LG": ["K4", "K7", "K8", "K10", "K20", "K30", "K40", "K50", "K52", "Q6",
           "Q7", "Q60", "G5", "G6", "G7", "G8", "V30", "V40", "V50", "Stylo 4",
           "Stylo 5", "Stylo 6", "Aristo 2", "Aristo 3"],
    "Sony": ["Xperia X", "Xperia XA", "Xperia XA1", "Xperia XA2", "Xperia XZ",
             "Xperia XZ1", "Xperia XZ2", "Xperia XZ3", "Xperia 1", "Xperia 1 II",
             "Xperia 5", "Xperia 10", "Xperia 10 II", "Xperia L1", "Xperia L3",
             "Xperia Z5", "Xperia E5"],
    "Motorola": ["Moto G4", "Moto G5", "Moto G6", "Moto G7", "Moto G8", "Moto G9",
                 "Moto G10", "Moto G20", "Moto G22", "Moto G23", "Moto G30",
                 "Moto G31", "Moto G32", "Moto G33", "Moto E4", "Moto E6", "Moto E7",
                 "Moto E13", "Moto One", "Moto One 5G", "Edge 20", "Edge 30",
                 "Moto Z3", "Moto Z4"],
    "HTC": ["Desire 816", "Desire 820", "Desire 825", "Desire 10", "Desire 12",
            "Desire 19+", "U11", "U12+", "U20", "One M8", "One M9", "One X10",
            "One A9", "Exodus 1"],
    "Asus": ["Zenfone 2", "Zenfone 3", "Zenfone 4", "Zenfone 5", "Zenfone 5Z",
             "Zenfone 6", "Zenfone 7", "Zenfone 8", "Zenfone 9", "Zenfone Max M1",
             "Zenfone Max M2", "Zenfone Max Pro M1", "Zenfone Max Pro M2",
             "ROG Phone 2", "ROG Phone 3", "ROG Phone 5", "ROG Phone 6"],
    "Google": ["Pixel 2", "Pixel 2 XL", "Pixel 3", "Pixel 3a", "Pixel 3 XL",
               "Pixel 4", "Pixel 4a", "Pixel 4 XL", "Pixel 5", "Pixel 5a",
               "Pixel 6", "Pixel 6a", "Pixel 6 Pro", "Pixel 7", "Pixel 7a",
               "Pixel 7 Pro", "Pixel 8", "Pixel 8 Pro", "Nexus 5X", "Nexus 6P"],
    "OnePlus": ["OnePlus 5", "OnePlus 5T", "OnePlus 6", "OnePlus 6T", "OnePlus 7",
                "OnePlus 7 Pro", "OnePlus 8", "OnePlus 8 Pro", "OnePlus 9",
                "OnePlus 9 Pro", "OnePlus 10 Pro", "OnePlus 11", "OnePlus Nord",
                "Nord 2", "Nord 3", "Nord CE", "Nord CE 2", "Nord N10", "Nord N20"],
    "ZTE": ["Blade A3", "Blade A5", "Blade A7", "Blade A31", "Blade A51",
            "Blade A72", "Blade V10", "Blade V30", "Axon 9", "Axon 10", "Axon 11",
            "Axon 20", "Axon 30", "Axon 40", "Nubia M2", "Nubia Z18"],
    "Lenovo": ["K5", "K6", "K8", "K9", "K10", "K12", "K13", "Legion Duel",
               "Legion Pro", "Tab M8", "Tab M10", "Tab P11"],
    "Honor": ["7A", "7C", "7S", "8A", "8C", "8S", "9A", "9C", "9S", "X6", "X7",
              "X8", "X9", "20", "20 Lite", "50", "70", "Magic 4", "Magic 5",
              "Play 4T", "V40"],
    "Wiko": ["Birdy", "Bloom", "Fever", "Harry", "Jerry", "Jimmy", "Lenny",
             "Ozzy", "Pulp", "Ride", "Sunny", "T50", "U30", "View", "Y60", "Y70"],
    "Alcatel": ["1", "1B", "1L", "1S", "1T", "3", "3L", "3T", "5", "7",
                "A3", "A5", "A7", "Go Flip", "Ideal", "Pixi 4", "U5", "U50"],
    "Meizu": ["M5", "M5s", "M6", "M6 Note", "M8", "Note 8", "Note 9", "X8",
              "16", "16s", "16T", "16Xs", "17", "18", "20"],
    "Umidigi": ["A3", "A5 Pro", "A7 Pro", "A9 Pro", "Bison", "F1", "F1 Play",
                "Power 3", "S3 Pro", "X10", "Z1 Pro"],
    "DOOGEE": ["X5", "X7", "X50", "X55", "X90", "Y6", "Y7", "Y8", "Y9",
               "Bl5500", "N20", "N30", "S40", "S95", "S110"],
    "Blackview": ["A10", "A20", "A30", "A50", "A55", "A70", "A80", "A90",
                  "BV4900", "BV5100", "BV6600", "BV7100", "BV8800", "BV9900"],
    "Ulefone": ["Armor 5", "Armor 6", "Armor 7", "Armor 8", "Armor 9", "Armor 10",
                "Armor 11", "Armor X7", "Note 6", "Note 8", "Note 10", "Power 3",
                "Power 5", "Power 6"],
    "Symphony": ["G10", "G20", "H250", "H400", "i50", "i65", "i97", "R30",
                 "S20", "S24", "V45", "Z10", "Z12", "Z50"],
    "Walton": ["Olvio", "Primo D5", "Primo E9", "Primo F7", "Primo GH7",
               "Primo H8", "Primo N5", "Primo R5", "Primo S6", "Primo X4"],
    "QMobile": ["A1", "A2 Lite", "A3", "A5", "A6", "A7", "A9", "E1", "E2",
                "i6i", "i7i", "i8i", "i9i", "J7", "J9", "LT550", "S1", "S2"],
    "SHARP": ['AQUOS R', 'AQUOS R2', 'AQUOS R3', 'AQUOS R5G', 'AQUOS R6', 'AQUOS R7', 'AQUOS R8', 'AQUOS R8 pro', 'AQUOS R9', 'AQUOS R9 pro', 'AQUOS R10', 'AQUOS sense3', 'AQUOS sense4', 'AQUOS sense5G', 'AQUOS sense6', 'AQUOS sense7', 'AQUOS sense8', 'AQUOS sense9', 'AQUOS sense10', 'AQUOS wish', 'AQUOS wish2', 'AQUOS wish3', 'AQUOS wish4', 'AQUOS wish5', 'AQUOS zero2', 'AQUOS zero6', 'AQUOS R Compact', 'AQUOS R2 Compact', 'AQUOS R6 SH-M22', 'AQUOS R7s', 'AQUOS R8s', 'AQUOS R8s Pro', 'AQUOS R11', 'AQUOS sense', 'AQUOS sense Basic', 'AQUOS sense Lite', 'AQUOS sense Plus', 'AQUOS sense2', 'AQUOS sense3 Basic', 'AQUOS sense3 Lite', 'AQUOS sense3 Plus', 'AQUOS sense4 Basic', 'AQUOS sense4 Lite', 'AQUOS sense4 Plus', 'AQUOS sense6s', 'AQUOS sense7 Plus', 'AQUOS sense11', 'AQUOS wish5s', 'AQUOS wish6', 'AQUOS zero', 'AQUOS zero5G Basic', 'AQUOS S2', 'AQUOS S2 Plus', 'AQUOS S3', 'AQUOS S3 High Edition', 'AQUOS S3 Mini', 'AQUOS V', 'AQUOS V6', 'AQUOS Simple Sumaho 4 (704SH)'],
    "APPLE (iPhone)": ['iPhone 5', 'iPhone 5c', 'iPhone 5s', 'iPhone 6', 'iPhone 6 Plus', 'iPhone 6s', 'iPhone 6s Plus', 'iPhone SE (1st generation)', 'iPhone 7', 'iPhone 7 Plus', 'iPhone 8', 'iPhone 8 Plus', 'iPhone X', 'iPhone XR', 'iPhone XS', 'iPhone XS Max', 'iPhone 11', 'iPhone 11 Pro', 'iPhone 11 Pro Max', 'iPhone SE (2nd generation)', 'iPhone 12', 'iPhone 12 mini', 'iPhone 12 Pro', 'iPhone 12 Pro Max', 'iPhone 13', 'iPhone 13 mini', 'iPhone 13 Pro', 'iPhone 13 Pro Max', 'iPhone SE (3rd generation)', 'iPhone 14', 'iPhone 14 Plus', 'iPhone 14 Pro', 'iPhone 14 Pro Max', 'iPhone 15', 'iPhone 15 Plus', 'iPhone 15 Pro', 'iPhone 15 Pro Max', 'iPhone 16', 'iPhone 16 Plus', 'iPhone 16 Pro', 'iPhone 16 Pro Max', 'iPhone 16e', 'iPhone 17', 'iPhone 17 Pro', 'iPhone 17 Pro Max', 'iPhone Air'],
    "BLU": ['BOLD K22', 'BOLD K12', 'N4', 'G96', 'G45', 'G75', 'G65L', 'G35', 'C8', 'View Pro 5G', 'View Speed Ultra 5G', 'View 5 Pro', 'View 5', 'BLU Flex', 'TANK MEGA 4G', 'ZOEY FLEX 4G', 'JOY 4G', 'Tank Flip', 'TANK MINI II', 'TANK MINI'],
    "BQ": ['Aquaris X2', 'Aquaris X2 Pro', 'Aquaris VS', 'Aquaris VS Plus', 'Aquaris U2', 'Aquaris U2 Lite', 'Aquaris V', 'Aquaris V Plus', 'Aquaris X', 'Aquaris X Pro', 'Aquaris U Lite', 'Aquaris U', 'Aquaris U Plus', 'Aquaris X5 Plus', 'Aquaris E5s', 'Aquaris M10', 'Aquaris M4.5', 'Aquaris M5', 'Aquaris M5.5', 'Aquaris X5'],
    "M-HORSE": ['17 Pro Max', 'S10 Kids', 'M16 Pro Max', 'S25', 'A9', 'S9'],
    "MOBICEL": ['Epic', 'IX', 'IX Plus', 'IX Pro', 'Legend Max', 'Legend Pro', 'Mercury', 'MX2', 'MX2 Plus', 'MX3', 'MX3 Plus', 'P11', 'P11 Plus', 'P12', 'PX10', 'PX9', 'R9 Pro', 'RX17', 'X9'],
    "VODACOM": [
        "Smart Kicka", "Smart Kicka 2", "Smart Ultra 6",
        "Smart Grand", "Smart Speed", "Power Tab 10",
        "Smart Prime 7", "Smart Mini 7", "Smart Platinum 7",
        "Smart Tab 2 3G", "Kicka 5 Plus 4G", "Kicka 6",
        "Smart Tab 8 4G", "A06s"
    ],
    "NOTHING": ['Phone (1)', 'Phone (2)', 'Phone (2a)', 'Phone (2a) Plus', 'Phone (3)', 'Phone (3a)', 'Phone (3a) Pro', 'Phone (3a) Lite', 'Phone (4a)', 'Phone (4a) Pro', 'Phone (4b)'],
    "DCODE": ['Cygnal Ultra', 'Cygnal Prime', 'Cygnal Evo', 'Cygnal X', 'Bold 4', 'Cygnal 4 Pro', 'Cygnal 4', 'Cygnal 4 Lite', 'Bold 3', 'Bold 3 Pro', 'Cygnal 3 Pro', 'Cygnal 3', 'Cygnal 3 Lite', 'Cypher'],
}

# icon per brand (badge shown on the strip button)
ICONS = {
    "Samsung": "🌌", "Xiaomi / Redmi": "🍊", "Tecno": "💠", "Infinix": "🚀",
    "Itel": "🔷", "Huawei": "🌸", "Oppo": "🟢", "Realme": "🟡", "Vivo": "🔵",
    "Nokia": "📶", "Oukitel": "🛡️", "LG": "🔴", "Sony": "🎮", "Motorola": "🦇",
    "HTC": "🔇", "Asus": "🐉", "Google": "🌐", "OnePlus": "⚡", "ZTE": "📡",
    "Lenovo": "📕", "Honor": "🏆", "Wiko": "🌟", "Alcatel": "📞", "Meizu": "🛰️",
    "Umidigi": "🔷", "DOOGEE": "🏜️", "Blackview": "🖤", "Ulefone": "🔨",
    "Symphony": "🎼", "Walton": "🎲", "QMobile": "📱",
    "SHARP": "S", "APPLE (iPhone)": "A", "BLU": "B",
    "BQ": "B", "M-HORSE": "M", "MOBICEL": "M",
    "VODACOM": "V", "NOTHING": "N", "DCODE": "D",
}


def get_brands():
    return list(BRANDS.keys())


def get_models(brand):
    return BRANDS.get(brand, [])


def get_icon(brand):
    return ICONS.get(brand, "📱")


def brand_count():
    return len(BRANDS)


def model_count():
    return sum(len(v) for v in BRANDS.values())


ASSETS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "assets", "brands"))

SLUGS = {
    "Samsung": "samsung", "Xiaomi / Redmi": "xiaomi", "Tecno": "tecno",
    "Infinix": "infinix", "Itel": "itel", "Huawei": "huawei", "Oppo": "oppo",
    "Realme": "realme", "Vivo": "vivo", "Nokia": "nokia", "Oukitel": "oukitel",
    "LG": "lg", "Sony": "sony", "Motorola": "motorola", "HTC": "htc",
    "Asus": "asus", "Google": "google", "OnePlus": "oneplus", "ZTE": "zte",
    "Lenovo": "lenovo", "Honor": "honor", "Wiko": "wiko", "Alcatel": "alcatel",
    "Meizu": "meizu", "Umidigi": "umidigi", "DOOGEE": "doogee", "Blackview": "blackview",
    "Ulefone": None, "Symphony": "symphony", "Walton": None, "QMobile": "qmobile",
    "SHARP": "sharp", "APPLE (iPhone)": "apple", "BLU": "blu",
    "BQ": "bq", "M-HORSE": "mhorse", "MOBICEL": "mobicel",
    "VODACOM": "vodacom", "NOTHING": "nothing", "DCODE": "dcode",
}


def get_logo_path(brand):
    import os
    slug = SLUGS.get(brand)
    if not slug:
        return None
    path = os.path.join(ASSETS_DIR, f"{slug}.svg")
    return path if os.path.exists(path) else None
