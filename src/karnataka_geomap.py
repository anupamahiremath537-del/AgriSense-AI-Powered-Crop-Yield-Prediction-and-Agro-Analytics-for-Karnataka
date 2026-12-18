"""
🗺️ Interactive Karnataka Agro-Climatic Geo-Map & Unified District Micro-Dashboard
Highest Visual Polish · 30 Agro-Climatic Districts · Dynamic Heat Layers · Presentation Ready
"""

import json
import math
from pathlib import Path
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from src.translations import t, crop_label, district_label, zone_label, soil_label, season_label, get_months
from src.export_service import render_dashboard_export_bar
from src.chatbot import ask
from src.config import MODEL_PATH
import joblib

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

# Mapping between GeoJSON district names and CSV district names
GEOJSON_TO_CSV = {
    'Bagalkot': 'Bagalkot',
    'Bangalore': 'Bengaluru Urban',
    'Bangalore Rural': 'Bengaluru Rural',
    'Belgaum': 'Belagavi',
    'Bellary': 'Ballari',
    'Bidar': 'Bidar',
    'Bijapur': 'Vijayapura',
    'Chamrajnagar': 'Chamarajanagar',
    'Chikkaballapura': 'Chikkaballapur',
    'Chikmagalur': 'Chikkamagaluru',
    'Chitradurga': 'Chitradurga',
    'Dakshina Kannada': 'Dakshina Kannada',
    'Davanagere': 'Davanagere',
    'Dharwad': 'Dharwad',
    'Gadag': 'Gadag',
    'Gulbarga': 'Kalaburagi',
    'Hassan': 'Hassan',
    'Haveri': 'Haveri',
    'Kodagu': 'Kodagu',
    'Kolar': 'Kolar',
    'Koppal': 'Koppal',
    'Mandya': 'Mandya',
    'Mysore': 'Mysuru',
    'Raichur': 'Raichur',
    'Ramanagara': 'Ramanagara',
    'Shimoga': 'Shivamogga',
    'Tumkur': 'Tumakuru',
    'Udupi': 'Udupi',
    'Uttara Kannada': 'Uttara Kannada',
    'Yadgir': 'Yadgir'
}

CSV_TO_GEOJSON = {v: k for k, v in GEOJSON_TO_CSV.items()}

# Rich District Agro-Specializations & Signatures (Prompt Highlights & Authentic Regional Geography)
DISTRICT_SPECIALIZATIONS = {
    "Belgaum": {
        "primary": "Sugarcane",
        "category": "sugarcane",
        "badge_en": "🌾 Sugarcane Capital of Karnataka",
        "badge_kn": "🌾 ಕರ್ನಾಟಕದ ಸಕ್ಕರೆ ರಾಜಧಾನಿ",
        "desc_en": "Belgaum produces over 47.4 million tonnes of high-sucrose sugarcane. Home to the state's largest network of cooperative and private sugar mills, ethanol distilleries, and co-generation power plants along the Malaprabha and Ghataprabha river basins.",
        "desc_kn": "ಬೆಳಗಾವಿ ಜಿಲ್ಲೆಯು 47.4 ಮಿಲಿಯನ್ ಟನ್‌ಗಳಿಗೂ ಹೆಚ್ಚು ಕಬ್ಬನ್ನು ಉತ್ಪಾದಿಸುತ್ತದೆ. ಮಲಪ್ರಭಾ ಮತ್ತು ಘಟಪ್ರಭಾ ಜಲಾನಯನ ಪ್ರದೇಶಗಳಲ್ಲಿ ಬೃಹತ್ ಸಹಕಾರಿ ಸಕ್ಕರೆ ಕಾರ್ಖಾನೆಗಳು ಮತ್ತು ಎಥೆನಾಲ್ ಘಟಕಗಳನ್ನು ಹೊಂದಿದೆ.",
        "secondary_crops": ["Maize", "Jowar", "Bengalgram", "Soybean"],
        "color": "#10B981"
    },
    "Shimoga": {
        "primary": "Arecanut / Paddy",
        "category": "plantation",
        "badge_en": "🌴 Arecanut & Paddy Cradle (Malnad)",
        "badge_kn": "🌴 ಅಡಿಕೆ ಮತ್ತು ಭತ್ತದ ತೊಟ್ಟಿಲು (ಮಲೆನಾಡು)",
        "desc_en": "Shimoga is Karnataka's premier plantation and paddy heartland, fed by the Tunga and Bhadra rivers. Renowned for premium red and white Supari (Areca nut), fragrant scented paddy, and lush river-valley spice plantations.",
        "desc_kn": "ಶಿವಮೊಗ್ಗವು ತುಂಗಾ ಮತ್ತು ಭದ್ರಾ ನದಿಗಳಿಂದ ಸಮೃದ್ಧವಾಗಿರುವ ಮಲೆನಾಡಿನ ಪ್ರಮುಖ ತೋಟಗಾರಿಕೆ ಮತ್ತು ಭತ್ತದ ಕಣಜ. ಪ್ರಸಿದ್ಧ ಅಡಿಕೆ ತೋಟಗಳು, ಪರಿಮಳಯುಕ್ತ ಭತ್ತ ಮತ್ತು ಸಾಂಬಾರ ಬೆಳೆಗಳಿಗೆ ಖ್ಯಾತವಾಗಿದೆ.",
        "secondary_crops": ["Maize", "Ginger", "Pepper", "Rubber"],
        "color": "#059669"
    },
    "Bijapur": {
        "primary": "Sugarcane / Jowar",
        "category": "sugarcane",
        "badge_en": "🌾 Dryland Jowar & Sugarcane Belt",
        "badge_kn": "🌾 ಒಣಭೂಮಿ ಜೋಳ ಮತ್ತು ಕಬ್ಬಿನ ಬೆಲ್ಟ್",
        "desc_en": "Bijapur (Vijayapura) blends extensive Upper Krishna irrigated sugarcane with world-renowned drought-resilient Maldandi white Jowar and premium export-grade Thompson seedless table grapes.",
        "desc_kn": "ವಿಜಯಪುರವು ಕೃಷ್ಣಾ ನದಿ ಅಚ್ಚುಕಟ್ಟು ಪ್ರದೇಶದ ಕಬ್ಬು, ವಿಶ್ವವಿಖ್ಯಾತ ಮಾಲ್ದಂಡಿ ಬಿಳಿ ಜೋಳ ಮತ್ತು ರಫ್ತು ಗುಣಮಟ್ಟದ ದ್ರಾಕ್ಷಿ ಬೆಳೆಗಳಿಗೆ ಪ್ರಸಿದ್ಧವಾಗಿದೆ.",
        "secondary_crops": ["Jowar", "Maize", "Grapes", "Pomegranate"],
        "color": "#10B981"
    },
    "Gulbarga": {
        "primary": "Tur Dal (Pigeon Pea)",
        "category": "pulses",
        "badge_en": "🍲 Dal Bowl of Karnataka (GI Tur)",
        "badge_kn": "🍲 ಕರ್ನಾಟಕದ ತೊಗರಿ ಕಣಜ (ಜಿಐ ತೊಗರಿ)",
        "desc_en": "Gulbarga (Kalaburagi) is the Dal Bowl of Karnataka, boasting the coveted GI (Geographical Indication) tag for Gulbarga Tur. Fertile deep black cotton soils produce rich, protein-dense redgram and dryland millets.",
        "desc_kn": "ಕಲಬುರಗಿಯು ಕರ್ನಾಟಕದ ತೊಗರಿ ಬಟ್ಟಲು. ಜಿಐ ಟ್ಯಾಗ್ ಪಡೆದ ಕಲಬುರಗಿ ಕೆಂಪು ತೊಗರಿ, ಆಳವಾದ ಕಪ್ಪು ಮಣ್ಣಿನಲ್ಲಿ ಸಮೃದ್ಧವಾಗಿ ಬೆಳೆಯುವ ಪ್ರೋಟೀನ್ ಯುಕ್ತ ದ್ವಿದಳ ಧಾನ್ಯಗಳಿಗೆ ಹೆಸರುವಾಸಿಯಾಗಿದೆ.",
        "secondary_crops": ["Maize", "Jowar", "Bengalgram", "Cotton"],
        "color": "#DC2626"
    },
    "Udupi": {
        "primary": "Paddy & Arecanut",
        "category": "paddy",
        "badge_en": "🌊 Coastal Heavy Monsoon & Paddy Belt",
        "badge_kn": "🌊 ಕರಾವಳಿ ಭಾರಿ ಮಳೆ ಮತ್ತು ಭತ್ತ-ಅಡಿಕೆ ವಲಯ",
        "desc_en": "Udupi receives over 3,200 mm of monsoonal precipitation. Characterized by coastal alluvial floodplains cultivating traditional salt-tolerant and high-yielding paddy varieties, Mattu Gulla brinjals, and coastal areca palms.",
        "desc_kn": "ಉಡುಪಿ ಜಿಲ್ಲೆಯು ವಾರ್ಷಿಕ 3,200 ಮಿ.ಮೀ ಗೂ ಹೆಚ್ಚು ಭಾರೀ ಮಳೆಯನ್ನು ಪಡೆಯುತ್ತದೆ. ಕರಾವಳಿ ಮೆಕ್ಕಲು ಮಣ್ಣಿನ ಗದ್ದೆಗಳಲ್ಲಿ ಸಾಂಪ್ರದಾಯಿಕ ಭತ್ತ, ಮಟ್ಟಗುಳ್ಳ ಮತ್ತು ಅಡಿಕೆ ತೋಟಗಳು ಪ್ರಮುಖವಾಗಿವೆ.",
        "secondary_crops": ["Arecanut", "Cashew", "Coconut", "Black Pepper"],
        "color": "#0284C7"
    },
    "Dakshina Kannada": {
        "primary": "Arecanut, Paddy & Cashew",
        "category": "plantation",
        "badge_en": "🌴 High-Precipitation Coastal Corridor",
        "badge_kn": "🌴 ಅಧಿಕ ಮಳೆಯ ಕರಾವಳಿ ತೋಟಗಾರಿಕೆ ಕಾರಿಡಾರ್",
        "desc_en": "Dakshina Kannada is an agro-ecological powerhouse receiving over 3,230 mm annual rainfall. Specialized in high-grade export cashew nuts, commercial Areca plantations, cocoa, coconut, and monsoonal wetland paddy.",
        "desc_kn": "ದಕ್ಷಿಣ ಕನ್ನಡವು ವಾರ್ಷಿಕ 3,230 ಮಿ.ಮೀ ಗೂ ಹೆಚ್ಚು ಮಳೆ ಪಡೆಯುವ ಕರಾವಳಿ ತೋಟಗಾರಿಕಾ ತಾಣ. ರಫ್ತು ಗುಣಮಟ್ಟದ ಗೋಡಂಬಿ, ಅಡಿಕೆ, ಕೋಕೋ, ತೆಂಗು ಮತ್ತು ತಗ್ಗು ಪ್ರದೇಶದ ಭತ್ತಕ್ಕೆ ಪ್ರಸಿದ್ಧವಾಗಿದೆ.",
        "secondary_crops": ["Arecanut", "Paddy", "Cashew", "Cocoa"],
        "color": "#059669"
    },
    "Mandya": {
        "primary": "Sugarcane & Paddy",
        "category": "sugarcane",
        "badge_en": "🎋 Sugar Bowl of Karnataka",
        "badge_kn": "🎋 ಕರ್ನಾಟಕದ ಸಕ್ಕರೆ ಕಣಿವೆ ಮತ್ತು ಭತ್ತದ ನಾಡು",
        "desc_en": "Mandya is the historic Sugar Bowl of Karnataka, nourished by the Visvesvaraya Canal network of the KRS Dam. Renowned for intensive high-density sugarcane yields, artisanal jaggery (Bella), and Cauvery paddy.",
        "desc_kn": "ಮಂಡ್ಯವು ಕೆಆರ್‌ಎಸ್ ಅಣೆಕಟ್ಟಿನ ವಿಶ್ವೇಶ್ವರಯ್ಯ ನಾಲೆಗಳಿಂದ ನೀರುಣಿಸಲ್ಪಟ್ಟ ಕರ್ನಾಟಕದ ಸಕ್ಕರೆ ಕಣಿವೆ. ಅಧಿಕ ಇಳುವರಿಯ ಕಬ್ಬು, ಸಾಂಪ್ರದಾಯಿಕ ಸಾವಯವ ಬೆಲ್ಲ ಮತ್ತು ಭತ್ತಕ್ಕೆ ಪ್ರಸಿದ್ಧ.",
        "secondary_crops": ["Paddy", "Maize", "Ragi", "Coconut"],
        "color": "#10B981"
    },
    "Bagalkot": {
        "primary": "Sugarcane & Pomegranate",
        "category": "sugarcane",
        "badge_en": "🎋 Ghataprabha Irrigated Cane Belt",
        "badge_kn": "🎋 ಘಟಪ್ರಭಾ ನೀರಾವರಿ ಕಬ್ಬು ಮತ್ತು ದಾಳಿಂಬೆ",
        "desc_en": "Bagalkot benefits from the Almatti and Ghataprabha irrigation network, driving high-tonnage sugarcane production and export-quality Bhagwa pomegranate and horticulture.",
        "desc_kn": "ಬಾಗಲಕೋಟೆಯು ಆಲಮಟ್ಟಿ ಮತ್ತು ಘಟಪ್ರಭಾ ನೀರಾವರಿಯಿಂದ ಸಮೃದ್ಧ ಕಬ್ಬು ಹಾಗೂ ಭಗ್ವಾ ತಳಿಯ ದಾಳಿಂಬೆ ರಫ್ತು ಹಾರ್ಟಿಕಲ್ಚರ್‌ಗೆ ಹೆಸರುವಾಸಿಯಾಗಿದೆ.",
        "secondary_crops": ["Maize", "Jowar", "Pomegranate", "Bengalgram"],
        "color": "#10B981"
    },
    "Kodagu": {
        "primary": "Coffee & Spices",
        "category": "plantation",
        "badge_en": "☕ Coffee Capital of India",
        "badge_kn": "☕ ಭಾರತದ ಕಾಫಿ ರಾಜಧಾನಿ (ಕೊಡಗು)",
        "desc_en": "Kodagu (Coorg) produces over 35% of India's shade-grown Arabica and Robusta coffee under native evergreen forest canopies, intercropped with Tellicherry black pepper, cardamom, and Coorg Mandarin oranges.",
        "desc_kn": "ಕೊಡಗು ಭಾರತದ 35% ಕ್ಕೂ ಹೆಚ್ಚು ಕಾಫಿ ಉತ್ಪಾದಿಸುತ್ತದೆ. ನಿತ್ಯಹರಿದ್ವರ್ಣ ಕಾಡುಗಳ ನೆರಳಿನಲ್ಲಿ ಅರೇಬಿಕಾ ಮತ್ತು ರೋಬಸ್ಟಾ ಕಾಫಿ, ಕರಿಮೆಣಸು ಮತ್ತು ಏಲಕ್ಕಿ ಸಮೃದ್ಧವಾಗಿ ಬೆಳೆಯುತ್ತವೆ.",
        "secondary_crops": ["Paddy", "Black Pepper", "Cardamom", "Orange"],
        "color": "#047857"
    },
    "Chikkamagaluru": {
        "primary": "Coffee & Arecanut",
        "category": "plantation",
        "badge_en": "☕ Birthplace of Indian Coffee",
        "badge_kn": "☕ ಭಾರತದ ಕಾಫಿಯ ಉಗಮಸ್ಥಾನ (ಬಾಬಾಬುಡನ್‌ಗಿರಿ)",
        "desc_en": "The historic origin of coffee in India atop Bababudangiri. High-altitude micro-climates nurture award-winning specialty highland coffees, cardamom valleys, and terraced arecanut groves.",
        "desc_kn": "ಬಾಬಾಬುಡನ್‌ಗಿರಿಯಲ್ಲಿ ಕಾಫಿ ಮೊದಲು ಬಿತ್ತಲ್ಪಟ್ಟ ಐತಿಹಾಸಿಕ ತಾಣ. ಎತ್ತರದ ಮಲೆನಾಡು ಹವಾಮಾನದಲ್ಲಿ ಪ್ರೀಮಿಯಂ ಕಾಫಿ, ಏಲಕ್ಕಿ ಮತ್ತು ಅಡಿಕೆ ತೋಟಗಳು ಇಲ್ಲಿನ ಹೆಗ್ಗುರುತು.",
        "secondary_crops": ["Arecanut", "Tea", "Black Pepper", "Cardamom"],
        "color": "#047857"
    },
    "Davanagere": {
        "primary": "Maize & Paddy",
        "category": "maize",
        "badge_en": "🌽 Maize Capital of Karnataka",
        "badge_kn": "🌽 ಕರ್ನಾಟಕದ ಮೆಕ್ಕೆಜೋಳದ ಕಣಜ",
        "desc_en": "Davanagere is the vibrant commercial maize granary of Central Karnataka, driven by the Bhadra reservoir command canals and extensive seed breeding clusters.",
        "desc_kn": "ದಾವಣಗೆರೆಯು ಭದ್ರಾ ಅಚ್ಚುಕಟ್ಟು ಪ್ರದೇಶದ ನೀರಾವರಿಯೊಂದಿಗೆ ಮಧ್ಯ ಕರ್ನಾಟಕದ ಅತಿ ದೊಡ್ಡ ಮೆಕ್ಕೆಜೋಳ ಮತ್ತು ಭತ್ತದ ವಾಣಿಜ್ಯ ಕೇಂದ್ರವಾಗಿದೆ.",
        "secondary_crops": ["Paddy", "Cotton", "Sugarcane", "Arecanut"],
        "color": "#F59E0B"
    },
    "Haveri": {
        "primary": "Byadgi Chilli & Maize",
        "category": "spices",
        "badge_en": "🌶️ World-Renowned Byadgi Chilli Hub",
        "badge_kn": "🌶️ ವಿಶ್ವವಿಖ್ಯಾತ ಬ್ಯಾಡಗಿ ಮೆಣಸಿನಕಾಯಿ ಮಾರುಕಟ್ಟೆ",
        "desc_en": "Haveri houses the Byadgi spice market, famed across global spice and oleoresin industries for deep red color and low pungency Byadgi chillies, alongside high-yield hybrid maize.",
        "desc_kn": "ಹಾವೇರಿಯು ಆಕರ್ಷಕ ಕೆಂಪು ಬಣ್ಣ ಮತ್ತು ಕಡಿಮೆ ಖಾರಕ್ಕೆ ವಿಶ್ವಪ್ರಸಿದ್ಧವಾದ ಬ್ಯಾಡಗಿ ಮೆಣಸಿನಕಾಯಿ ಹಾಗೂ ಹೈಬ್ರಿಡ್ ಮೆಕ್ಕೆಜೋಳದ ಪ್ರಮುಖ ಮಾರುಕಟ್ಟೆಯಾಗಿದೆ.",
        "secondary_crops": ["Maize", "Cotton", "Groundnut", "Jowar"],
        "color": "#EA580C"
    },
    "Dharwad": {
        "primary": "Cotton & Bengalgram",
        "category": "cotton",
        "badge_en": "🌿 Agricultural Science & Cotton Hub",
        "badge_kn": "🌿 ಕೃಷಿ ವಿಜ್ಞಾನ ಮತ್ತು ಹತ್ತಿ-ಕಡಲೆ ಕೇಂದ್ರ",
        "desc_en": "Home to the University of Agricultural Sciences (UAS), Dharwad is a center of excellence for drought-tolerant Bengalgram, hybrid BT cotton, and trans-Malnad pulses.",
        "desc_kn": "ಧಾರವಾಡ ಕೃಷಿ ವಿಶ್ವವಿದ್ಯಾಲಯದ ನೆಲೆಯಾಗಿದ್ದು, ಹತ್ತಿ, ಉತ್ತಮ ತಳಿಯ ಕಡಲೆ, ಸೋಯಾಬೀನ್ ಮತ್ತು ಕೃಷಿ ಸಂಶೋಧನೆಯ ಮಹತ್ವದ ಕೇಂದ್ರವಾಗಿದೆ.",
        "secondary_crops": ["Maize", "Soybean", "Jowar", "Bengalgram"],
        "color": "#2563EB"
    },
    "Ballari": {
        "primary": "Maize, Cotton & Jowar",
        "category": "maize",
        "badge_en": "🌽 Tungabhadra Agro-Industrial Plains",
        "badge_kn": "🌽 ತುಂಗಭದ್ರಾ ಕೃಷಿ-ಕೈಗಾರಿಕಾ ಬಯಲು",
        "desc_en": "Fed by the Tungabhadra Right Bank Low Level and High Level canals, Ballari combines vast dryland jowar with mechanized maize and high-staple cotton tracts.",
        "desc_kn": "ತುಂಗಭದ್ರಾ ಕಾಲುವೆಗಳ ಆಸರೆಯಲ್ಲಿ ಬಳ್ಳಾರಿಯು ವ್ಯಾಪಕ ಮೆಕ್ಕೆಜೋಳ, ವಾಣಿಜ್ಯ ಹತ್ತಿ ಮತ್ತು ಒಣಭೂಮಿ ಜೋಳದ ಉತ್ಪಾದನಾ ವಲಯವಾಗಿದೆ.",
        "secondary_crops": ["Cotton", "Paddy", "Jowar", "Chilli"],
        "color": "#F59E0B"
    },
    "Raichur": {
        "primary": "Paddy (Sona Masoori)",
        "category": "paddy",
        "badge_en": "🍚 Rice City of Karnataka (Doab Basin)",
        "badge_kn": "🍚 ಕರ್ನಾಟಕದ ಭತ್ತದ ನಗರ (ದೋಆಬ್ ಕಣಿವೆ)",
        "desc_en": "Nestled between the Krishna and Tungabhadra rivers, Raichur's fertile doab basin is famous throughout India for aromatic Sona Masoori and BPT-5204 rice.",
        "desc_kn": "ಕೃಷ್ಣಾ ಮತ್ತು ತುಂಗಭದ್ರಾ ನದಿಗಳ ನಡುವಿನ ರಾಯಚೂರು ದೋಆಬ್ ಪ್ರದೇಶವು ಭಾರತದಾದ್ಯಂತ ಪ್ರಸಿದ್ಧವಾಗಿರುವ ಸೋನಾ ಮಸೂರಿ ಭತ್ತದ ಪ್ರಮುಖ ತಾಣ.",
        "secondary_crops": ["Cotton", "Bengalgram", "Groundnut", "Jowar"],
        "color": "#D97706"
    },
    "Koppal": {
        "primary": "Paddy & Pomegranate",
        "category": "paddy",
        "badge_en": "🍚 Gangavathi Rice Granary",
        "badge_kn": "🍚 ಗಂಗಾವತಿ ಭತ್ತದ ಕಣಜ ಮತ್ತು ದಾಳಿಂಬೆ",
        "desc_en": "Koppal's Gangavathi belt is one of Southern India's largest mechanized rice milling complexes, complemented by drip-irrigated export pomegranate and guava orchards.",
        "desc_kn": "ಕೊಪ್ಪಳದ ಗಂಗಾವತಿ ಪ್ರದೇಶವು ದಕ್ಷಿಣ ಭಾರತದ ಅತಿ ದೊಡ್ಡ ಭತ್ತ ಸಂಸ್ಕರಣಾ ಕೇಂದ್ರವಾಗಿದ್ದು, ಜತೆಗೆ ದಾಳಿಂಬೆ ಹಾರ್ಟಿಕಲ್ಚರ್ ತೋಟಗಳಿಗೂ ಹೆಸರಾಗಿದೆ.",
        "secondary_crops": ["Maize", "Pomegranate", "Cotton", "Pearl Millet"],
        "color": "#D97706"
    },
    "Gadag": {
        "primary": "Groundnut & Cotton",
        "category": "oilseeds",
        "badge_en": "🥜 Agro-Cooperative Groundnut Heartland",
        "badge_kn": "🥜 ಕೃಷಿ ಸಹಕಾರ ಮತ್ತು ಶೇಂಗಾ-ಹತ್ತಿ ತಾಣ",
        "desc_en": "Known as the cradle of India's cooperative movement, Gadag's rich black and red soils produce drought-tolerant groundnuts, medium-staple cotton, and winter onions.",
        "desc_kn": "ಸಹಕಾರ ಚಳವಳಿಯ ತವರೂರಾದ ಗದಗ, ಕಪ್ಪು ಮಣ್ಣಿನಲ್ಲಿ ಉತ್ತಮ ಗುಣಮಟ್ಟದ ಕಡಲೆಕಾಯಿ (ಶೇಂಗಾ), ಹತ್ತಿ ಮತ್ತು ಈರುಳ್ಳಿ ಬೆಳೆಯುವಲ್ಲಿ ಪ್ರಸಿದ್ಧ.",
        "secondary_crops": ["Bengalgram", "Maize", "Onion", "Sunflower"],
        "color": "#B45309"
    },
    "Chitradurga": {
        "primary": "Groundnut & Onion",
        "category": "oilseeds",
        "badge_en": "🥜 Fort City Oilseed & Onion Belt",
        "badge_kn": "🥜 ಚಿತ್ರದುರ್ಗದ ಎಣ್ಣೆಕಾಳು ಮತ್ತು ಈರುಳ್ಳಿ ನಾಡು",
        "desc_en": "Chitradurga is Karnataka's prime dryland oilseed belt, harvesting rainfed groundnut, finger millet (Ragi), and high-demand commercial bell-shaped onions.",
        "desc_kn": "ಚಿತ್ರದುರ್ಗವು ಒಣಭೂಮಿ ಎಣ್ಣೆಕಾಳುಗಳ ತಾಣವಾಗಿದ್ದು, ಕಡಲೆಕಾಯಿ, ಪೌಷ್ಟಿಕ ರಾಗಿ ಮತ್ತು ರಾಜ್ಯದ ಅತಿ ದೊಡ್ಡ ಮಾರುಕಟ್ಟೆ ಹೊಂದಿರುವ ಈರುಳ್ಳಿಗೆ ಹೆಸರಾಗಿದೆ.",
        "secondary_crops": ["Ragi", "Maize", "Onion", "Pomegranate"],
        "color": "#B45309"
    },
    "Tumakuru": {
        "primary": "Coconut & Ragi",
        "category": "plantation",
        "badge_en": "🥥 Kalpataru Land of Coconuts",
        "badge_kn": "🥥 ಕಲ್ಪತರು ನಾಡು (ತೆಂಗು ಮತ್ತು ರಾಗಿ)",
        "desc_en": "With the largest coconut acreage in Karnataka, Tumakuru is honored as 'Kalpataru Nadu'. Major producer of copra, tender coconuts, nutritious Ragi, and arecanut.",
        "desc_kn": "ಕರ್ನಾಟಕದಲ್ಲೇ ಅತಿ ಹೆಚ್ಚು ತೆಂಗಿನ ಮರಗಳನ್ನು ಹೊಂದಿರುವ ತುಮಕೂರು 'ಕಲ್ಪತರು ನಾಡು'. ಕೊಬ್ಬರಿ, ಎಳನೀರು, ಪೌಷ್ಟಿಕ ರಾಗಿ ಮತ್ತು ಅಡಿಕೆಗೆ ಪ್ರಸಿದ್ಧ.",
        "secondary_crops": ["Ragi", "Arecanut", "Groundnut", "Paddy"],
        "color": "#059669"
    },
    "Hassan": {
        "primary": "Potato & Coffee",
        "category": "plantation",
        "badge_en": "🥔 Malnad Potato & Coffee Transition",
        "badge_kn": "🥔 ಆಲೂಗಡ್ಡೆ ಮತ್ತು ಕಾಫಿಯ ಪರಿವರ್ತನಾ ವಲಯ",
        "desc_en": "Hassan spans the transition from lush Western Ghats coffee estates in Sakleshpur to rich commercial potato, maize, and ginger farming in the plains.",
        "desc_kn": "ಹಾಸನವು ಸಕಲೇಶಪುರದ ಮಲೆನಾಡು ಕಾಫಿ ಎಸ್ಟೇಟ್‌ಗಳಿಂದ ಹಿಡಿದು ಬಯಲು ಪ್ರದೇಶದ ಆಲೂಗಡ್ಡೆ, ಶುಂಠಿ ಮತ್ತು ಮೆಕ್ಕೆಜೋಳದ ಸಮೃದ್ಧ ಬೆಳೆಗಳಿಗೆ ಪ್ರಸಿದ್ಧ.",
        "secondary_crops": ["Coffee", "Maize", "Paddy", "Ginger"],
        "color": "#047857"
    },
    "Mysore": {
        "primary": "Paddy & Sugarcane",
        "category": "paddy",
        "badge_en": "🌾 Cauvery Valley Heritage Agriculture",
        "badge_kn": "🌾 ಕಾವೇರಿ ಕಣಿವೆಯ ಭತ್ತ ಮತ್ತು ಕಬ್ಬಿನ ತವರು",
        "desc_en": "Mysuru's fertile alluvial plains along the Cauvery and Kabini rivers nurture GI-tagged Nanjangud Rasabale bananas, high-grade silk cocoon mulberry, and fragrant paddy.",
        "desc_kn": "ಮೈಸೂರು ಕಾವೇರಿ ಮತ್ತು ಕಬಿನಿ ನದಿ ತೀರದ ನಂಜನಗೂಡು ರಸಬಾಳೆ, ರೇಷ್ಮೆ ಹಿಪ್ಪುನೇರಳೆ, ಉತ್ತಮ ತಳಿಯ ಭತ್ತ ಮತ್ತು ಕಬ್ಬಿನ ಸಮೃದ್ಧ ಕೃಷಿ ಪರಂಪರೆ ಹೊಂದಿದೆ.",
        "secondary_crops": ["Sugarcane", "Ragi", "Cotton", "Tobacco"],
        "color": "#D97706"
    },
    "Chamrajnagar": {
        "primary": "Turmeric & Banana",
        "category": "spices",
        "badge_en": "🍌 Southern Agro-Forestry & Turmeric Belt",
        "badge_kn": "🍌 ಅರಿಶಿನ, ಬಾಳೆ ಮತ್ತು ಕಬ್ಬಿನ ತಾಣ",
        "desc_en": "Bordering the Western and Eastern Ghats junction, Chamarajanagar is famous for high-curcumin yellow turmeric, Cavendish bananas, sugarcane, and mulberry.",
        "desc_kn": "ಪಶ್ಚಿಮ ಮತ್ತು ಪೂರ್ವ ಘಟ್ಟಗಳ ಸಂಗಮದಲ್ಲಿರುವ ಚಾಮರಾಜನಗರವು ಉತ್ತಮ ಅರಿಶಿನ, ಬಾಳೆ, ಕಬ್ಬು ಮತ್ತು ರೇಷ್ಮೆ ಕೃಷಿಗೆ ಹೆಸರುವಾಸಿಯಾಗಿದೆ.",
        "secondary_crops": ["Sugarcane", "Ragi", "Maize", "Groundnut"],
        "color": "#EA580C"
    },
    "Kolar": {
        "primary": "Tomato & Dairy",
        "category": "horticulture",
        "badge_en": "🍅 Tomato & Milk Heartland of Asia",
        "badge_kn": "🍅 ಟೊಮೆಟೊ ಮತ್ತು ಹಾಲಿನ ರಾಜಧಾನಿ",
        "desc_en": "Kolar operates Asia's second-largest tomato market at Vadahalli. Despite semi-arid conditions, progressive farmers lead in high-tech drip horticulture and dairy cooperatives.",
        "desc_kn": "ಕೋಲಾರವು ಏಷ್ಯಾದ ಎರಡನೇ ಅತಿ ದೊಡ್ಡ ಟೊಮೆಟೊ ಮಾರುಕಟ್ಟೆ ಮತ್ತು ಹಾಲು ಉತ್ಪಾದನೆಯಲ್ಲಿ ಮುಂಚೂಣಿಯಲ್ಲಿದೆ. ಹನಿ ನೀರಾವರಿ ಮೂಲಕ ಹಾರ್ಟಿಕಲ್ಚರ್‌ನಲ್ಲಿ ಮಾದರಿ.",
        "secondary_crops": ["Ragi", "Mango", "Mulberry (Silk)", "Vegetables"],
        "color": "#8B5CF6"
    },
    "Chikkaballapura": {
        "primary": "Grapes & Floriculture",
        "category": "horticulture",
        "badge_en": "🍇 Bangalore Blue Grapes & Floriculture",
        "badge_kn": "🍇 ದ್ರಾಕ್ಷಿ ಮತ್ತು ಹೂವಿನ ಕೃಷಿ ರಾಜಧಾನಿ",
        "desc_en": "Chikkaballapur is celebrated for GI-certified Bangalore Blue and Dilkush table grapes, greenhouse cut roses, marigolds, and polyhouse exotic vegetables.",
        "desc_kn": "ಚಿಕ್ಕಬಳ್ಳಾಪುರವು ಪ್ರಸಿದ್ಧ ಬೆಂಗಳೂರು ಬ್ಲೂ ದ್ರಾಕ್ಷಿ, ರಫ್ತು ಗುಣಮಟ್ಟದ ಗುಲಾಬಿ ಹೂವುಗಳು ಮತ್ತು ಪಾಲಿಹೌಸ್ ತರಕಾರಿ ಕೃಷಿಗೆ ಹೆಸರಾಗಿದೆ.",
        "secondary_crops": ["Tomato", "Ragi", "Mulberry", "Vegetables"],
        "color": "#8B5CF6"
    },
    "Ramanagara": {
        "primary": "Sericulture (Silk) & Ragi",
        "category": "horticulture",
        "badge_en": "🐛 Silk City of India & Ragi",
        "badge_kn": "🐛 ರೇಷ್ಮೆ ನಗರಿ ಮತ್ತು ರಾಗಿ ಬೆಲ್ಟ್",
        "desc_en": "Ramanagara hosts Asia's largest silk cocoon market, trading over 50 tonnes of cocoons daily. Complementary rainfed farming yields drought-hardy nutritious finger millet (Ragi).",
        "desc_kn": "ರಾಮನಗರವು ಏಷ್ಯಾದ ಅತಿ ದೊಡ್ಡ ರೇಷ್ಮೆ ಗೂಡಿನ ಮಾರುಕಟ್ಟೆಯನ್ನು ಹೊಂದಿದೆ. ಇದರೊಂದಿಗೆ ಪೌಷ್ಟಿಕ ರಾಗಿ ಮತ್ತು ಮಾವು ಕೃಷಿಯಲ್ಲಿ ರಾಜ್ಯದ ಮುಂಚೂಣಿಯಲ್ಲಿದೆ.",
        "secondary_crops": ["Ragi", "Mango", "Mulberry", "Coconut"],
        "color": "#8B5CF6"
    },
    "Bengaluru Rural": {
        "primary": "High-Value Peri-Urban Horticulture",
        "category": "horticulture",
        "badge_en": "🍇 Peri-Urban Precision Horticulture",
        "badge_kn": "🍇 ನಗರ ಸಮೀಪದ ನಿಖರ ಹಾರ್ಟಿಕಲ್ಚರ್",
        "desc_en": "Supplying metropolitan Bengaluru with greenhouse capsicum, English cucumbers, Bangalore Blue grapes, dairy, and certified organic salad greens.",
        "desc_kn": "ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರವು ನಗರ ಮಾರುಕಟ್ಟೆಗೆ ದ್ರಾಕ್ಷಿ, ಕ್ಯಾಪ್ಸಿಕಂ, ಪಾಲಿಹೌಸ್ ತರಕಾರಿಗಳು, ರೇಷ್ಮೆ ಮತ್ತು ಡೈರಿ ಉತ್ಪನ್ನಗಳನ್ನು ಪೂರೈಸುತ್ತದೆ.",
        "secondary_crops": ["Ragi", "Grapes", "Mulberry", "Vegetables"],
        "color": "#8B5CF6"
    },
    "Bengaluru Urban": {
        "primary": "Urban Hydroponics & Floriculture",
        "category": "horticulture",
        "badge_en": "🥗 High-Tech Urban Agriculture & Dairy",
        "badge_kn": "🥗 ಹೈಟೆಕ್ ನಗರ ಕೃಷಿ ಮತ್ತು ಡೈರಿ",
        "desc_en": "Characterized by commercial nurseries, hydroponic vertical farms, greenhouse floriculture, and intensive high-yield urban dairy farming.",
        "desc_kn": "ವಾಣಿಜ್ಯ ನರ್ಸರಿಗಳು, ಹೈಡ್ರೋಪೋನಿಕ್ಸ್ ತರಕಾರಿ ಕೃಷಿ ಮತ್ತು ಪಾಲಿಹೌಸ್ ಹೂವಿನ ತೋಟಗಳಿಗೆ ಬೆಂಗಳೂರು ನಗರ ಜಿಲ್ಲೆ ಮಾದರಿಯಾಗಿದೆ.",
        "secondary_crops": ["Vegetables", "Flowers", "Ragi", "Fodder"],
        "color": "#8B5CF6"
    },
    "Bidar": {
        "primary": "Blackgram, Soybean & Pulses",
        "category": "pulses",
        "badge_en": "🌾 Crown of Karnataka (Pulse Frontier)",
        "badge_kn": "🌾 ಕರ್ನಾಟಕದ ಕಿರೀಟ (ದ್ವಿದಳ ಧಾನ್ಯಗಳ ತವರು)",
        "desc_en": "The northernmost tip of Karnataka, Bidar's laterite plateau is a vital hub for blackgram (Urad), soybean, green gram, Bengalgram, and jowar.",
        "desc_kn": "ಕರ್ನಾಟಕದ ಉತ್ತರದ ತುತ್ತತುದಿಯಲ್ಲಿರುವ ಬೀದರ್, ಉದ್ದು, ಸೋಯಾಬೀನ್, ಕಡಲೆ ಮತ್ತು ಜೋಳ ಉತ್ಪಾದನೆಯ ಪ್ರಮುಖ ಗಡಿ ಜಿಲ್ಲೆ.",
        "secondary_crops": ["Soybean", "Bengalgram", "Jowar", "Redgram"],
        "color": "#DC2626"
    },
    "Yadgir": {
        "primary": "Redgram & Cotton",
        "category": "pulses",
        "badge_en": "🍲 Bhima River Basin Pulses & Cotton",
        "badge_kn": "🍲 ಭೀಮಾ ಕಣಿವೆಯ ತೊಗರಿ ಮತ್ತು ಹತ್ತಿ",
        "desc_en": "Bordered by the Bhima and Krishna rivers, Yadgir thrives in organic pigeon pea (Tur dal), cotton, groundnut, and canal-irrigated paddy.",
        "desc_kn": "ಭೀಮಾ ಮತ್ತು ಕೃಷ್ಣಾ ನದಿಗಳ ಕಣಿವೆಯ ಯಾದಗಿರಿ ಜಿಲ್ಲೆಯು ಉತ್ಕೃಷ್ಟ ತೊಗರಿ, ಹತ್ತಿ ಮತ್ತು ಕಾಲುವೆ ನೀರಾವರಿಯ ಭತ್ತದ ಬೆಳೆಗೆ ಹೆಸರಾಗಿದೆ.",
        "secondary_crops": ["Cotton", "Paddy", "Jowar", "Bengalgram"],
        "color": "#DC2626"
    },
    "Uttara Kannada": {
        "primary": "Spices (Pepper, Cardamom) & Coastal Paddy",
        "category": "spices",
        "badge_en": "🌿 Western Ghats Evergreen Spice Corridor",
        "badge_kn": "🌿 ಪಶ್ಚಿಮ ಘಟ್ಟಗಳ ನಿತ್ಯಹರಿದ್ವರ್ಣ ಸಾಂಬಾರ ಕಾರಿಡಾರ್",
        "desc_en": "Receiving over 3,360 mm rain, Uttara Kannada's Western Ghats rainforest valleys cultivate Malabar black pepper, wild cinnamon, vanilla, arecanut, and coastal kagga paddy.",
        "desc_kn": "ವಾರ್ಷಿಕ 3,360 ಮಿ.ಮೀ ಗೂ ಹೆಚ್ಚು ಮಳೆ ಪಡೆಯುವ ಉತ್ತರ ಕನ್ನಡವು ಕರಿಮೆಣಸು, ಏಲಕ್ಕಿ, ಜಾಯಿಕಾಯಿ, ಅಡಿಕೆ ಮತ್ತು ಕರಾವಳಿಯ ಕಗ್ಗ ಭತ್ತಕ್ಕೆ ಹೆಸರುವಾಸಿ.",
        "secondary_crops": ["Arecanut", "Paddy", "Cardamom", "Cashew"],
        "color": "#0D9488"
    }
}


def load_svg_paths():
    """Loads Karnataka 30-district SVG boundary paths and centroids."""
    paths_file = DATA_DIR / "karnataka_svg_paths.json"
    if paths_file.exists():
        with open(paths_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def build_district_agro_data(df, dist, rain, temp, soil, price, yr, lang="en"):
    """
    Builds structured agro-climatic analytics for all 30 districts for year yr.
    Computes Yield Hotspots, Rainfall Vulnerability Index, and Crop Specialization metrics.
    """
    svg_paths = load_svg_paths()
    f_yr = df[df.start_year == yr]
    
    # Baseline fallback if specific year has limited rows
    if f_yr.empty:
        f_yr = df[df.start_year == df.start_year.max()]

    # State-level aggregates for comparisons
    state_prod = float(f_yr.production_t.sum())
    state_area = float(f_yr.area_ha.sum())
    state_avg_yield = (state_prod / state_area) if state_area > 0 else 3.5

    districts_data = {}

    for gj_name, csv_name in GEOJSON_TO_CSV.items():
        spec = DISTRICT_SPECIALIZATIONS.get(gj_name, {
            "primary": "Paddy / Jowar",
            "category": "paddy",
            "badge_en": f"🌾 {gj_name} Agro-Zone",
            "badge_kn": f"🌾 {district_label(csv_name, 'kn')} ಕೃಷಿ ವಲಯ",
            "desc_en": f"Agricultural district of Karnataka with mixed cereal, pulse, and cash crops.",
            "desc_kn": f"ಕರ್ನಾಟಕದ ಪ್ರಮುಖ ಕೃಷಿ ಜಿಲ್ಲೆಯಾಗಿದ್ದು ವಿವಿಧ ಬೆಳೆಗಳನ್ನು ಬೆಳೆಯಲಾಗುತ್ತದೆ.",
            "secondary_crops": ["Paddy", "Maize"],
            "color": "#10B981"
        })

        # Geo & Zone
        geo_rows = dist[dist.district == csv_name]
        zone = "north"
        lat, lon = 15.0, 76.0
        if not geo_rows.empty:
            gr = geo_rows.iloc[0]
            zone = gr.get("zone", "north")
            lat = float(gr.get("lat", 15.0))
            lon = float(gr.get("lon", 76.0))

        # Production & Yield
        d_crops = f_yr[f_yr.district == csv_name]
        if d_crops.empty:
            d_crops = df[df.district == csv_name]  # fallback to all years

        d_prod = float(d_crops.production_t.sum())
        d_area = float(d_crops.area_ha.sum())
        d_yield = (d_prod / d_area) if d_area > 0 else 0.0

        # Top crops ranking
        c_agg = d_crops.groupby("crop").agg({"production_t": "sum", "area_ha": "sum"}).reset_index()
        c_agg["yield"] = c_agg["production_t"] / c_agg["area_ha"].replace(0, float("nan"))
        c_agg = c_agg.sort_values("production_t", ascending=False)
        top_crops_list = []
        for _, cr in c_agg.head(5).iterrows():
            top_crops_list.append({
                "crop": cr["crop"],
                "crop_display": crop_label(cr["crop"], lang),
                "production": round(float(cr["production_t"]), 0),
                "area": round(float(cr["area_ha"]), 0),
                "yield": round(float(cr["yield"]), 2) if not math.isnan(cr["yield"]) else 0.0,
                "share_pct": round((float(cr["production_t"]) / d_prod * 100), 1) if d_prod > 0 else 0.0
            })

        # Rainfall for this district
        r_dist = rain[(rain.district == csv_name) & (rain.start_year == yr)]
        if r_dist.empty:
            r_dist = rain[rain.district == csv_name]
        ann_rain = float(r_dist.groupby("start_year")["rainfall_mm"].sum().mean()) if not r_dist.empty else 850.0

        # Monthly rainfall distribution (Jan - Dec)
        monthly_rain = []
        r_monthly = r_dist.groupby("month")["rainfall_mm"].mean()
        for m in range(1, 13):
            monthly_rain.append(round(float(r_monthly.get(m, 0.0)), 1))

        # Temperature
        t_dist = temp[(temp.district == csv_name) & (temp.start_year == yr)]
        if t_dist.empty:
            t_dist = temp[temp.district == csv_name]
        avg_temp = float(t_dist["avg_temp_c"].mean()) if not t_dist.empty else 26.0

        monthly_temp = []
        t_monthly = t_dist.groupby("month")["avg_temp_c"].mean()
        for m in range(1, 13):
            monthly_temp.append(round(float(t_monthly.get(m, 26.0)), 1))

        # Soil Profile
        s_dist = soil[soil.district == csv_name]
        soil_dict = {
            "soil_type": "Red loamy",
            "ph": 7.0,
            "nitrogen": 320.0,
            "phosphorus": 16.0,
            "potassium": 210.0,
            "organic_carbon": 0.60
        }
        if not s_dist.empty:
            sr = s_dist.iloc[0]
            soil_dict = {
                "soil_type": str(sr.get("soil_type", "Red loamy")),
                "ph": float(sr.get("ph", 7.0)),
                "nitrogen": float(sr.get("nitrogen_kg_ha", 320.0)),
                "phosphorus": float(sr.get("phosphorus_kg_ha", 16.0)),
                "potassium": float(sr.get("potassium_kg_ha", 210.0)),
                "organic_carbon": float(sr.get("organic_carbon_pct", 0.60))
            }

        # -------------------------------------------------------------
        # 1. YIELD HOTSPOT SCORING & TIER
        # -------------------------------------------------------------
        # Sugarcane and high-intensity irrigated zones range up to 75+ t/ha
        # Dryland pulses range 1.0 - 3.5 t/ha
        if d_yield >= 8.0:
            yield_tier = "High Yield Hotspot" if lang == "en" else "ಉನ್ನತ ಇಳುವರಿ ಹಾಟ್‌ಸ್ಪಾಟ್"
            yield_color = "#00F0FF" if d_yield > 20.0 else "#10B981"
        elif d_yield >= 4.0:
            yield_tier = "Moderate Productivity" if lang == "en" else "ಮಧ್ಯಮ ಉತ್ಪಾದಕತೆ"
            yield_color = "#A3E635"
        else:
            yield_tier = "Dryland / Low Yield" if lang == "en" else "ಒಣಭೂಮಿ / ಕಡಿಮೆ ಇಳುವರಿ"
            yield_color = "#EF4444"

        # -------------------------------------------------------------
        # 2. RAINFALL VULNERABILITY INDEX SCORING
        # Specifically highlights Northern drought (Bijapur, Gulbarga) vs Coastal heavy rainfall (Udupi, Dakshina Kannada)
        # -------------------------------------------------------------
        if ann_rain < 680.0:
            rain_cat = "Drought-Prone Northern Zone" if lang == "en" else "ಬರ ಪೀಡಿತ ಉತ್ತರ ವಲಯ"
            rain_status = "High Vulnerability (Arid / Rain-Deficit)" if lang == "en" else "ಅಧಿಕ ಬರ ದುರ್ಬಲತೆ (ಮಳೆ ಕೊರತೆ)"
            rain_color = "#EF4444"  # Alert Crimson
            rain_vuln_score = 88
        elif ann_rain < 950.0:
            rain_cat = "Semi-Arid Transition" if lang == "en" else "ಅರೆ-ಶುಷ್ಕ ಪರಿವರ್ತನಾ ವಲಯ"
            rain_status = "Moderate Moisture Stress" if lang == "en" else "ಮಧ್ಯಮ ತೇವಾಂಶ ಕೊರತೆ"
            rain_color = "#F59E0B"  # Amber
            rain_vuln_score = 58
        elif ann_rain < 1800.0:
            rain_cat = "Sub-Humid Plains / Malnad" if lang == "en" else "ಉತ್ತಮ ಮಳೆ ವಲಯ / ಮಲೆನಾಡು"
            rain_status = "Favorable Agronomic Rainfall" if lang == "en" else "ಅನುಕೂಲಕರ ಕೃಷಿ ಮಳೆ"
            rain_color = "#10B981"  # Emerald
            rain_vuln_score = 25
        else:
            rain_cat = "Coastal Heavy Rainfall & Western Ghats" if lang == "en" else "ಕರಾವಳಿ ಭಾರಿ ಮಳೆ ಮತ್ತು ಪಶ್ಚಿಮ ಘಟ್ಟಗಳು"
            rain_status = "Heavy Monsoon (>3000 mm) / Flood Risk" if lang == "en" else "ಭಾರಿ ಮಾನ್ಸೂನ್ ಮಳೆ (>3000 ಮಿ.ಮೀ) / ಪ್ರವಾಹ ಅಪಾಯ"
            rain_color = "#2563EB"  # Deep Royal Cobalt
            rain_vuln_score = 82

        # -------------------------------------------------------------
        # 3. CROP SPECIALIZATION COLOR & BANNER
        # -------------------------------------------------------------
        crop_color = spec["color"]

        # SVG path info
        svg_info = svg_paths.get(gj_name, {"path": "", "centroid": [300, 450]})

        districts_data[gj_name] = {
            "name": gj_name,
            "csv_name": csv_name,
            "display_name": district_label(csv_name, lang),
            "zone": zone,
            "zone_display": zone_label(zone, lang),
            "lat": lat,
            "lon": lon,
            "svg_path": svg_info.get("path", ""),
            "centroid": svg_info.get("centroid", [300, 450]),
            # Yield metrics
            "production_t": d_prod,
            "area_ha": d_area,
            "yield_t_ha": round(d_yield, 2),
            "state_yield_comparison": round(((d_yield - state_avg_yield) / state_avg_yield * 100), 1) if state_avg_yield > 0 else 0.0,
            "yield_tier": yield_tier,
            "yield_color": yield_color,
            # Rainfall metrics
            "annual_rain_mm": round(ann_rain, 1),
            "monthly_rain": monthly_rain,
            "avg_temp_c": round(avg_temp, 1),
            "monthly_temp": monthly_temp,
            "rain_category": rain_cat,
            "rain_status": rain_status,
            "rain_color": rain_color,
            "rain_vuln_score": rain_vuln_score,
            # Specialization
            "specialization_primary": spec["primary"],
            "specialization_badge": spec[f"badge_{lang}"],
            "specialization_desc": spec[f"desc_{lang}"],
            "secondary_crops": spec["secondary_crops"],
            "crop_color": crop_color,
            # Top crops & soil
            "top_crops": top_crops_list,
            "soil": soil_dict,
            "soil_display": soil_label(soil_dict["soil_type"], lang)
        }

    return {
        "districts": districts_data,
        "year": yr,
        "lang": lang,
        "state_total_prod": state_prod,
        "state_total_area": state_area,
        "state_avg_yield": round(state_avg_yield, 2)
    }


def generate_geomap_html(data, initial_district=None):
    """
    Generates a high-fidelity, presentation-grade interactive SVG map and
    unified District Micro-Dashboard with dynamic heat layers, hover spotlights,
    zoom/pan controls, and glassmorphic HUD.
    """
    data_json = json.dumps(data)
    init_dist_json = json.dumps(initial_district if initial_district else "")
    lang = data["lang"]

    # Month names in active language
    months_list = get_months(lang)
    months_json = json.dumps(months_list)

    html_code = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Noto+Sans+Kannada:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
  :root {{
    --bg-dark: #070D1E;
    --card-bg: rgba(15, 23, 42, 0.85);
    --border-glow: rgba(56, 189, 248, 0.22);
    --cyan-accent: #00F0FF;
    --emerald-accent: #10B981;
    --amber-accent: #F59E0B;
    --rose-accent: #EF4444;
    --blue-accent: #3B82F6;
    --text-primary: #F8FAFC;
    --text-muted: #94A3B8;
  }}

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    user-select: none;
  }}

  body {{
    background: transparent;
    font-family: 'Plus Jakarta Sans', 'Noto Sans Kannada', sans-serif;
    color: var(--text-primary);
    overflow-x: hidden;
    padding: 2px;
  }}

  /* Top Control Toolbar */
  .geomap-container {{
    background: linear-gradient(135deg, #090F22 0%, #0F172A 40%, #0A1128 100%);
    border-radius: 24px;
    border: 1px solid var(--border-glow);
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.45), 0 0 30px rgba(56, 189, 248, 0.08);
    padding: 20px;
    position: relative;
    overflow: hidden;
  }}

  .top-toolbar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 14px;
    margin-bottom: 16px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    padding-bottom: 16px;
  }}

  .layer-pills {{
    display: inline-flex;
    background: rgba(10, 17, 40, 0.9);
    padding: 5px;
    border-radius: 36px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    box-shadow: inset 0 2px 8px rgba(0,0,0,0.4);
    gap: 6px;
  }}

  .layer-btn {{
    background: transparent;
    border: none;
    color: #94A3B8;
    padding: 9px 18px;
    border-radius: 28px;
    font-size: 0.92rem;
    font-weight: 700;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 8px;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  }}

  .layer-btn:hover {{
    color: #FFFFFF;
    background: rgba(255, 255, 255, 0.06);
  }}

  .layer-btn.active {{
    color: #FFFFFF;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
  }}

  .layer-btn[data-layer="yield"].active {{
    background: linear-gradient(135deg, #059669 0%, #10B981 100%);
    box-shadow: 0 4px 20px rgba(16, 185, 129, 0.45);
  }}

  .layer-btn[data-layer="rainfall"].active {{
    background: linear-gradient(135deg, #1E40AF 0%, #2563EB 50%, #0284C7 100%);
    box-shadow: 0 4px 20px rgba(37, 99, 235, 0.45);
  }}

  .layer-btn[data-layer="crop"].active {{
    background: linear-gradient(135deg, #7C3AED 0%, #9333EA 50%, #C026D3 100%);
    box-shadow: 0 4px 20px rgba(147, 51, 234, 0.45);
  }}

  .action-controls {{
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }}

  .search-select {{
    background: rgba(15, 23, 42, 0.9);
    color: #F8FAFC;
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 12px;
    padding: 8px 14px;
    font-size: 0.88rem;
    font-weight: 600;
    outline: none;
    cursor: pointer;
    transition: 0.2s;
    min-width: 210px;
  }}

  .search-select:focus {{
    border-color: var(--cyan-accent);
    box-shadow: 0 0 12px rgba(0, 240, 255, 0.3);
  }}

  .tool-btn {{
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #E2E8F0;
    padding: 8px 14px;
    border-radius: 12px;
    font-size: 0.85rem;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: all 0.2s;
  }}

  .tool-btn:hover {{
    background: rgba(255, 255, 255, 0.15);
    color: #FFFFFF;
    transform: translateY(-1px);
  }}

  .tool-btn.active {{
    background: rgba(56, 189, 248, 0.25);
    border-color: var(--cyan-accent);
    color: var(--cyan-accent);
  }}

  /* Dynamic Layer Highlight Banner (Shows Belgaum / Shimoga / Bijapur / Gulbarga highlights) */
  .spotlight-banner {{
    background: rgba(15, 23, 42, 0.7);
    border: 1px solid rgba(56, 189, 248, 0.2);
    border-radius: 14px;
    padding: 10px 18px;
    margin-bottom: 16px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.92rem;
    color: #CBD5E1;
    min-height: 48px;
    transition: all 0.3s ease;
  }}

  .spotlight-banner .badge {{
    background: rgba(56, 189, 248, 0.15);
    color: var(--cyan-accent);
    padding: 4px 10px;
    border-radius: 20px;
    font-weight: 700;
    font-size: 0.8rem;
    margin-right: 8px;
    border: 1px solid rgba(56, 189, 248, 0.3);
  }}

  /* Main Workspace Split Layout */
  .workspace-layout {{
    display: grid;
    grid-template-columns: 1.1fr 1fr;
    gap: 18px;
    align-items: stretch;
    height: 680px;
    min-height: 680px;
  }}

  @media (max-width: 1024px) {{
    .workspace-layout {{
      grid-template-columns: 1fr;
      height: auto;
      min-height: auto;
    }}
    .map-viewport {{
      min-height: 400px;
      height: 430px;
    }}
  }}
  @media (max-width: 640px) {{
    .geomap-container {{
      padding: 12px;
      border-radius: 16px;
    }}
    .layer-pills {{
      display: flex;
      flex-wrap: wrap;
      width: 100%;
      border-radius: 16px;
    }}
    .layer-btn {{
      flex: 1 1 auto;
      justify-content: center;
      padding: 7px 10px;
      font-size: 0.82rem;
    }}
    .action-controls {{
      width: 100%;
    }}
    .search-select {{
      min-width: 0;
      width: 100%;
      flex: 1 1 100%;
    }}
    .spotlight-banner {{
      flex-wrap: wrap;
      gap: 6px;
      padding: 10px 12px;
      font-size: 0.84rem;
    }}
    .map-viewport {{
      min-height: 360px;
      height: 380px;
    }}
    .soil-grid {{
      grid-template-columns: 1fr;
    }}
  }}

  /* Left: Map Viewport */
  .map-viewport {{
    background: radial-gradient(circle at 45% 35%, #0B1530 0%, #060B18 100%);
    border-radius: 20px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    position: relative;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
    padding: 12px 14px 12px 14px;
    height: 100%;
    box-shadow: inset 0 2px 20px rgba(0, 0, 0, 0.7);
  }}

  /* Dedicated Centered Map Stage */
  .map-stage {{
    flex: 1;
    width: 100%;
    min-height: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    overflow: visible;
  }}

  /* Compass Rose */
  .compass-container {{
    position: absolute;
    top: 18px;
    right: 18px;
    z-index: 10;
    pointer-events: none;
    text-align: center;
  }}

  .compass-svg {{
    width: 44px;
    height: 44px;
    filter: drop-shadow(0 2px 6px rgba(0,0,0,0.6));
  }}

  /* Scale bar */
  .scale-container {{
    position: absolute;
    bottom: 18px;
    left: 18px;
    z-index: 10;
    pointer-events: none;
    background: rgba(10, 17, 40, 0.75);
    padding: 5px 10px;
    border-radius: 6px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    font-size: 0.75rem;
    color: #94A3B8;
  }}

  .scale-bar-line {{
    width: 60px;
    height: 3px;
    background: #CBD5E1;
    margin-top: 3px;
    position: relative;
  }}

  .scale-bar-line::before, .scale-bar-line::after {{
    content: '';
    position: absolute;
    top: -3px;
    width: 2px;
    height: 9px;
    background: #CBD5E1;
  }}
  .scale-bar-line::before {{ left: 0; }}
  .scale-bar-line::after {{ right: 0; }}

  /* Zoom controls */
  .zoom-toolbar {{
    position: absolute;
    top: 18px;
    left: 18px;
    z-index: 10;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}

  .zoom-btn {{
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #FFFFFF;
    font-size: 1.1rem;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: 0.2s;
  }}

  .zoom-btn:hover {{
    background: var(--blue-accent);
    border-color: var(--blue-accent);
  }}

  /* The SVG Map */
  #karnatakaMap {{
    height: 100%;
    max-height: 530px;
    width: auto;
    max-width: 96%;
    filter: drop-shadow(0 8px 24px rgba(0, 0, 0, 0.6));
    transition: transform 0.35s cubic-bezier(0.2, 0.8, 0.2, 1);
    transform-origin: center center;
    display: block;
    margin: auto;
  }}

  .district-path {{
    stroke: #1E293B;
    stroke-width: 1.3px;
    stroke-linejoin: round;
    cursor: pointer;
    transition: all 0.28s cubic-bezier(0.4, 0, 0.2, 1);
  }}

  .district-path:hover {{
    stroke: var(--cyan-accent) !important;
    stroke-width: 3.2px !important;
    filter: url(#hover-glow);
    opacity: 0.95;
  }}

  .district-path.selected {{
    stroke: #FFFFFF !important;
    stroke-width: 3.8px !important;
    filter: url(#selected-glow) !important;
    animation: districtPulse 2s infinite ease-in-out;
  }}

  @keyframes districtPulse {{
    0% {{ stroke: #FFFFFF; stroke-width: 3.2px; }}
    50% {{ stroke: var(--cyan-accent); stroke-width: 4.5px; filter: drop-shadow(0 0 10px rgba(0, 240, 255, 0.8)); }}
    100% {{ stroke: #FFFFFF; stroke-width: 3.2px; }}
  }}

  .district-label-text {{
    font-size: 11px;
    font-weight: 700;
    fill: #F1F5F9;
    text-anchor: middle;
    pointer-events: none;
    text-shadow: 0 1px 4px rgba(0,0,0,0.9), 0 0 8px rgba(0,0,0,0.8);
    transition: all 0.25s;
  }}

  .district-centroid-dot {{
    fill: #FFFFFF;
    stroke: #0A1128;
    stroke-width: 1.5px;
    pointer-events: none;
    transition: all 0.25s;
  }}

  /* Dynamic Legend Bar */
  .map-legend-bar {{
    margin-top: 6px;
    width: 100%;
    max-width: 480px;
    background: rgba(10, 17, 40, 0.9);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 8px 14px;
    display: flex;
    flex-direction: column;
    gap: 4px;
    flex-shrink: 0;
  }}

  .legend-header {{
    display: flex;
    justify-content: space-between;
    font-size: 0.82rem;
    font-weight: 700;
    color: #CBD5E1;
  }}

  .legend-gradient-bar {{
    height: 10px;
    border-radius: 6px;
    width: 100%;
    position: relative;
    box-shadow: inset 0 1px 3px rgba(0,0,0,0.5);
  }}

  .legend-ticks {{
    display: flex;
    justify-content: space-between;
    font-size: 0.72rem;
    color: #94A3B8;
    font-weight: 600;
  }}

  /* Hover HUD Tooltip */
  .hud-tooltip {{
    position: absolute;
    pointer-events: none;
    background: rgba(15, 23, 42, 0.94);
    border: 1px solid var(--cyan-accent);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.7), 0 0 18px rgba(0, 240, 255, 0.25);
    border-radius: 14px;
    padding: 12px 16px;
    color: #F8FAFC;
    font-size: 0.86rem;
    z-index: 100;
    opacity: 0;
    transform: translate(-50%, -115%);
    transition: opacity 0.18s ease, transform 0.18s ease;
    min-width: 230px;
    backdrop-filter: blur(8px);
  }}

  .hud-tooltip.active {{
    opacity: 1;
  }}

  .hud-tooltip h4 {{
    font-size: 1.05rem;
    font-weight: 800;
    color: #FFFFFF;
    margin-bottom: 3px;
    display: flex;
    align-items: center;
    gap: 6px;
  }}

  .hud-zone-pill {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 10px;
    font-size: 0.72rem;
    font-weight: 700;
    background: rgba(255, 255, 255, 0.12);
    color: #93C5FD;
    margin-bottom: 8px;
  }}

  .hud-metric-row {{
    display: flex;
    justify-content: space-between;
    font-size: 0.82rem;
    margin-bottom: 4px;
    color: #CBD5E1;
  }}

  .hud-metric-row b {{
    color: #FFFFFF;
  }}

  .hud-special-tag {{
    margin-top: 6px;
    padding-top: 6px;
    border-top: 1px dashed rgba(255, 255, 255, 0.15);
    font-size: 0.82rem;
    color: #FCD34D;
    font-weight: 700;
  }}

  /* Right: Unified District Micro-Dashboard */
  .micro-dashboard-panel {{
    background: rgba(15, 23, 42, 0.85);
    border-radius: 20px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    padding: 18px 20px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
    height: 100%;
    max-height: 680px;
    display: flex;
    flex-direction: column;
    overflow-y: auto;
  }}

  /* State Overview Placeholder when no district is selected */
  .state-overview-box {{
    display: flex;
    flex-direction: column;
    height: 100%;
    justify-content: center;
    align-items: center;
    text-align: center;
    padding: 30px 18px;
    gap: 16px;
  }}

  .state-overview-box h3 {{
    font-size: 1.6rem;
    font-weight: 800;
    color: #FFFFFF;
  }}

  .state-overview-box p {{
    color: #94A3B8;
    max-width: 440px;
    font-size: 0.95rem;
    line-height: 1.5;
  }}

  .spotlight-shortcut-grid {{
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
    width: 100%;
    max-width: 460px;
    margin-top: 10px;
  }}

  .shortcut-card {{
    background: rgba(30, 41, 59, 0.8);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 12px;
    padding: 12px;
    text-align: left;
    cursor: pointer;
    transition: all 0.2s;
  }}

  .shortcut-card:hover {{
    background: rgba(56, 189, 248, 0.15);
    border-color: var(--cyan-accent);
    transform: translateY(-2px);
  }}

  .shortcut-card .title {{
    font-size: 0.92rem;
    font-weight: 700;
    color: #FFFFFF;
    display: flex;
    align-items: center;
    gap: 6px;
  }}

  .shortcut-card .subtitle {{
    font-size: 0.76rem;
    color: #94A3B8;
    margin-top: 3px;
  }}

  /* Selected District Dashboard View */
  .district-detail-view {{
    display: flex;
    flex-direction: column;
    gap: 16px;
    animation: fadeIn 0.3s ease;
  }}

  @keyframes fadeIn {{
    from {{ opacity: 0; transform: translateY(6px); }}
    to {{ opacity: 1; transform: translateY(0); }}
  }}

  .detail-header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    border-bottom: 1px solid rgba(255, 255, 255, 0.1);
    padding-bottom: 14px;
  }}

  .detail-header-left h3 {{
    font-size: 1.65rem;
    font-weight: 800;
    color: #FFFFFF;
    display: flex;
    align-items: center;
    gap: 8px;
  }}

  .detail-tags {{
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 6px;
  }}

  .tag-pill {{
    background: rgba(255, 255, 255, 0.1);
    border: 1px solid rgba(255, 255, 255, 0.15);
    border-radius: 16px;
    padding: 3px 10px;
    font-size: 0.78rem;
    font-weight: 600;
    color: #E2E8F0;
  }}

  .close-btn {{
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #CBD5E1;
    border-radius: 10px;
    padding: 6px 12px;
    cursor: pointer;
    font-size: 0.82rem;
    font-weight: 700;
    transition: 0.2s;
  }}

  .close-btn:hover {{
    background: rgba(239, 68, 68, 0.2);
    border-color: #EF4444;
    color: #FFFFFF;
  }}

  /* Hero KPI Cards */
  .kpi-row {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
  }}

  @media (max-width: 640px) {{
    .kpi-row {{
      grid-template-columns: repeat(2, 1fr);
    }}
  }}

  .micro-kpi {{
    background: rgba(30, 41, 59, 0.7);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 12px;
    text-align: center;
  }}

  .micro-kpi .ic {{
    font-size: 1.25rem;
    margin-bottom: 2px;
  }}

  .micro-kpi .label {{
    font-size: 0.72rem;
    color: #94A3B8;
    text-transform: uppercase;
    font-weight: 700;
    letter-spacing: 0.4px;
  }}

  .micro-kpi .val {{
    font-size: 1.15rem;
    font-weight: 800;
    color: #FFFFFF;
    margin-top: 2px;
  }}

  .micro-kpi .sub {{
    font-size: 0.7rem;
    color: #38BDF8;
    margin-top: 1px;
    font-weight: 600;
  }}

  /* Tabs inside Micro-Dashboard */
  .dashboard-tabs {{
    display: flex;
    gap: 6px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.1);
    padding-bottom: 6px;
    margin-top: 4px;
    overflow-x: auto;
  }}

  .dash-tab {{
    background: transparent;
    border: none;
    color: #94A3B8;
    padding: 7px 12px;
    border-radius: 8px;
    font-size: 0.84rem;
    font-weight: 700;
    cursor: pointer;
    transition: 0.2s;
    white-space: nowrap;
  }}

  .dash-tab:hover {{
    color: #FFFFFF;
    background: rgba(255, 255, 255, 0.05);
  }}

  .dash-tab.active {{
    background: rgba(56, 189, 248, 0.16);
    color: var(--cyan-accent);
    border: 1px solid rgba(56, 189, 248, 0.3);
  }}

  .tab-pane {{
    display: none;
    padding-top: 12px;
    animation: fadeIn 0.25s ease;
  }}

  .tab-pane.active {{
    display: block;
  }}

  /* Tab 1: Specialization Card & Crops Table */
  .specialization-banner-card {{
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.15) 0%, rgba(6, 182, 212, 0.12) 100%);
    border: 1px solid rgba(16, 185, 129, 0.3);
    border-radius: 12px;
    padding: 12px 16px;
    margin-bottom: 12px;
  }}

  .specialization-banner-card .title {{
    font-size: 0.98rem;
    font-weight: 800;
    color: #34D399;
    margin-bottom: 4px;
    display: flex;
    align-items: center;
    gap: 6px;
  }}

  .specialization-banner-card .desc {{
    font-size: 0.84rem;
    color: #E2E8F0;
    line-height: 1.45;
  }}

  .crops-mini-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.82rem;
    margin-top: 8px;
  }}

  .crops-mini-table th {{
    text-align: left;
    color: #94A3B8;
    padding: 6px 8px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.1);
    font-weight: 700;
    font-size: 0.75rem;
    text-transform: uppercase;
  }}

  .crops-mini-table td {{
    padding: 7px 8px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    color: #F1F5F9;
  }}

  .share-bar-cell {{
    display: flex;
    align-items: center;
    gap: 8px;
  }}

  .mini-progress-bar {{
    height: 6px;
    background: rgba(255, 255, 255, 0.1);
    border-radius: 4px;
    flex-grow: 1;
    overflow: hidden;
  }}

  .mini-progress-fill {{
    height: 100%;
    background: linear-gradient(90deg, #10B981, #06B6D4);
    border-radius: 4px;
  }}

  /* Tab 2: Soil Profile */
  .soil-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin-bottom: 14px;
  }}

  .soil-card {{
    background: rgba(30, 41, 59, 0.7);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 10px;
    text-align: center;
  }}

  .soil-card .title {{
    font-size: 0.72rem;
    color: #94A3B8;
    text-transform: uppercase;
    font-weight: 700;
  }}

  .soil-card .val {{
    font-size: 1.1rem;
    font-weight: 800;
    color: #FFFFFF;
    margin-top: 3px;
  }}

  .soil-card .sub {{
    font-size: 0.72rem;
    color: #38BDF8;
    margin-top: 2px;
  }}

  .npk-bar-item {{
    margin-bottom: 10px;
  }}

  .npk-bar-header {{
    display: flex;
    justify-content: space-between;
    font-size: 0.8rem;
    margin-bottom: 3px;
    color: #E2E8F0;
    font-weight: 600;
  }}

  /* Tab 3: Climate Month Bars */
  .climate-chart-container {{
    background: rgba(10, 17, 40, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 14px;
    margin-bottom: 12px;
  }}

  .monthly-bars-flex {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    height: 120px;
    padding-top: 15px;
    gap: 4px;
  }}

  .month-bar-col {{
    display: flex;
    flex-direction: column;
    align-items: center;
    flex: 1;
    height: 100%;
    justify-content: flex-end;
  }}

  .month-bar-fill {{
    width: 100%;
    max-width: 22px;
    background: linear-gradient(180deg, #38BDF8 0%, #1D4ED8 100%);
    border-radius: 4px 4px 0 0;
    min-height: 4px;
    transition: height 0.3s;
    position: relative;
  }}

  .month-bar-col.peak .month-bar-fill {{
    background: linear-gradient(180deg, #F59E0B 0%, #DC2626 100%);
  }}

  .month-bar-lbl {{
    font-size: 0.68rem;
    color: #94A3B8;
    margin-top: 6px;
    font-weight: 600;
  }}

  /* Tab 4: AI Crop & Revenue Advisory */
  .ai-advisory-card {{
    background: linear-gradient(135deg, rgba(30, 58, 138, 0.3) 0%, rgba(88, 28, 135, 0.25) 100%);
    border: 1px solid rgba(147, 51, 234, 0.35);
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 14px;
  }}

  .ai-advisory-card .heading {{
    font-size: 1.05rem;
    font-weight: 800;
    color: #C084FC;
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
  }}

  .ai-advisory-card p {{
    font-size: 0.86rem;
    color: #E2E8F0;
    line-height: 1.5;
  }}

  /* Projector Mode Fullscreen Canvas Enlarger */
  body.projector-mode .geomap-container {{
    border: 2px solid var(--cyan-accent);
    box-shadow: 0 0 50px rgba(0, 240, 255, 0.3);
  }}

  body.projector-mode #karnatakaMap {{
    transform: scale(1.08);
  }}

  body.projector-mode .district-label-text {{
    font-size: 13px;
    font-weight: 800;
  }}
</style>
</head>
<body>

<div class="geomap-container" id="geomapRoot">
  <!-- Top Control Toolbar -->
  <div class="top-toolbar">
    <!-- Dynamic Heat Layer Switcher -->
    <div class="layer-pills" id="layerPills">
      <button class="layer-btn active" data-layer="yield" onclick="switchLayer('yield')">
        <span>🌾</span>
        <span>{'Yield Hotspots' if lang == 'en' else 'ಇಳುವರಿ ಹಾಟ್‌ಸ್ಪಾಟ್‌ಗಳು'}</span>
      </button>
      <button class="layer-btn" data-layer="rainfall" onclick="switchLayer('rainfall')">
        <span>🌧️</span>
        <span>{'Rainfall Vulnerability' if lang == 'en' else 'ಮಳೆ ದುರ್ಬಲತೆ'}</span>
      </button>
      <button class="layer-btn" data-layer="crop" onclick="switchLayer('crop')">
        <span>🌿</span>
        <span>{'Crop Specialization' if lang == 'en' else 'ಬೆಳೆ ವೈಶಿಷ್ಟ್ಯತೆ'}</span>
      </button>
    </div>

    <!-- Right: District Search & Tools -->
    <div class="action-controls">
      <select class="search-select" id="districtSearch" onchange="onDistrictDropdownSelect(this.value)">
        <option value="">🔍 {'Select / Zoom to District...' if lang == 'en' else 'ಜಿಲ್ಲೆಯನ್ನು ಆಯ್ಕೆ ಮಾಡಿ...'}</option>
      </select>

      <button class="tool-btn" id="projectorToggleBtn" onclick="toggleProjectorMode()" title="Optimize presentation for large screens & projectors">
        <span>📽️</span>
        <span>{'Projector Mode' if lang == 'en' else 'ಪ್ರೊಜೆಕ್ಟರ್ ಮೋಡ್'}</span>
      </button>

      <button class="tool-btn" onclick="resetStateMap()" title="Reset whole state map view">
        <span>🔄</span>
        <span>{'Reset' if lang == 'en' else 'ಮರುಹೊಂದಿಸಿ'}</span>
      </button>
    </div>
  </div>

  <!-- Dynamic Layer Spotlight Banner -->
  <div class="spotlight-banner" id="spotlightBanner">
    <div id="spotlightBannerText">
      <span class="badge" id="spotlightBadge">🌾 YIELD HOTSPOTS</span>
      <span id="spotlightMessage">{'Comparing high-yield sugarcane/irrigated belts (Belgaum, Mandya, Bijapur) against rainfed drylands.' if lang == 'en' else 'ಹೆಚ್ಚಿನ ಇಳುವರಿಯ ಕಬ್ಬು ಮತ್ತು ನೀರಾವರಿ ವಲಯಗಳನ್ನು ಒಣಭೂಮಿ ಪ್ರದೇಶಗಳೊಂದಿಗೆ ಹೋಲಿಸಲಾಗುತ್ತಿದೆ.'}</span>
    </div>
    <div style="font-size: 0.8rem; color: #94A3B8;">
      {'Click any district to inspect Micro-Dashboard' if lang == 'en' else 'ವಿವರಗಳಿಗೆ ಜಿಲ್ಲೆಯ ಮೇಲೆ ಕ್ಲಿಕ್ ಮಾಡಿ'}
    </div>
  </div>

  <!-- Workspace Layout: SVG Map Left, Micro-Dashboard Right -->
  <div class="workspace-layout">
    <!-- Left: SVG Vector Map -->
    <div class="map-viewport" id="mapViewport">
      <!-- Compass Rose -->
      <div class="compass-container">
        <svg class="compass-svg" viewBox="0 0 100 100">
          <circle cx="50" cy="50" r="44" fill="rgba(10,17,40,0.8)" stroke="rgba(255,255,255,0.2)" stroke-width="2"/>
          <polygon points="50,14 43,48 57,48" fill="#EF4444"/>
          <polygon points="50,86 43,52 57,52" fill="#CBD5E1"/>
          <text x="50" y="28" fill="#FFFFFF" font-size="12" font-weight="800" text-anchor="middle">N</text>
        </svg>
      </div>

      <!-- Zoom buttons -->
      <div class="zoom-toolbar">
        <button class="zoom-btn" onclick="zoomMap(1.2)" title="Zoom in">➕</button>
        <button class="zoom-btn" onclick="zoomMap(0.8)" title="Zoom out">➖</button>
        <button class="zoom-btn" onclick="resetZoom()" title="Reset zoom">⟲</button>
      </div>

      <!-- Centered Map Stage -->
      <div class="map-stage" id="mapStage">
        <!-- Scale bar -->
        <div class="scale-container">
          <div>0 &nbsp;&nbsp;&nbsp;&nbsp; 50 &nbsp;&nbsp;&nbsp;&nbsp; 100 km</div>
          <div class="scale-bar-line"></div>
         </div>

        <!-- Karnataka SVG Vector Map -->
        <svg id="karnatakaMap" viewBox="0 0 600 900" preserveAspectRatio="xMidYMid meet">
          <defs>
            <filter id="hover-glow" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation="3.5" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
            <filter id="selected-glow" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation="6" result="blur" />
              <feComponentTransfer in="blur" result="glow">
                <feFuncA type="linear" slope="0.8" />
              </feComponentTransfer>
              <feMerge>
                <feMergeNode in="glow" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          <!-- Dynamic District SVG Paths Group -->
          <g id="districtsGroup"></g>
          <!-- Dynamic District Centroid Labels Group -->
          <g id="labelsGroup"></g>
        </svg>
      </div>

      <!-- Dynamic Map Legend Bar -->
      <div class="map-legend-bar" id="mapLegendBar">
        <div class="legend-header">
          <span id="legendTitle">{'Yield Hotspots (t/ha)' if lang == 'en' else 'ಇಳುವರಿ ಹಾಟ್‌ಸ್ಪಾಟ್‌ಗಳು (ಟನ್/ಹೆ)'}</span>
          <span id="legendSubtitle">{'Low (<2.5) ➔ Hotspot (>8.0)' if lang == 'en' else 'ಕಡಿಮೆ (<2.5) ➔ ಗರಿಷ್ಠ (>8.0)'}</span>
        </div>
        <div class="legend-gradient-bar" id="legendGradient"></div>
        <div class="legend-ticks" id="legendTicks">
          <span>0.0</span>
          <span>3.0</span>
          <span>6.0</span>
          <span>10.0+</span>
        </div>
      </div>

      <!-- Hover HUD Tooltip -->
      <div class="hud-tooltip" id="hudTooltip">
        <h4 id="hudName">District Name</h4>
        <span class="hud-zone-pill" id="hudZone">Agro-Climatic Zone</span>
        <div class="hud-metric-row">
          <span id="hudMetricLbl">{'Yield:' if lang == 'en' else 'ಇಳುವರಿ:'}</span>
          <b id="hudMetricVal">0.0 t/ha</b>
        </div>
        <div class="hud-metric-row">
          <span>{'Annual Rain:' if lang == 'en' else 'ವಾರ್ಷಿಕ ಮಳೆ:'}</span>
          <b id="hudRainVal">0 mm</b>
        </div>
        <div class="hud-metric-row">
          <span>{'Primary Crop:' if lang == 'en' else 'ಪ್ರಮುಖ ಬೆಳೆ:'}</span>
          <b id="hudCropVal">Crop</b>
        </div>
        <div class="hud-special-tag" id="hudSpecialTag">Specialization highlight</div>
      </div>
    </div>

    <!-- Right: Unified District Micro-Dashboard -->
    <div class="micro-dashboard-panel" id="microDashboardPanel">
      <!-- Injected dynamically via JavaScript -->
    </div>
  </div>
</div>

<script>
  // Complete Dataset pre-compiled from Python
  const AGRI_DATA = {data_json};
  const MONTH_NAMES = {months_json};
  const INITIAL_DISTRICT = {init_dist_json};
  const CURRENT_LANG = "{lang}";

  let currentLayer = "yield"; // "yield", "rainfall", "crop"
  let selectedDistrict = null;
  let currentZoom = 1.0;

  // Initialize District Dropdown Options
  const selectElem = document.getElementById("districtSearch");
  const districtKeys = Object.keys(AGRI_DATA.districts).sort();
  districtKeys.forEach(k => {{
    const d = AGRI_DATA.districts[k];
    const opt = document.createElement("option");
    opt.value = k;
    opt.textContent = `${{d.display_name}} (${{d.name}})`;
    selectElem.appendChild(opt);
  }});

  // Render SVG Paths and Labels
  const group = document.getElementById("districtsGroup");
  const labelsGroup = document.getElementById("labelsGroup");
  const tooltip = document.getElementById("hudTooltip");
  const mapViewport = document.getElementById("mapViewport");

  function renderMapPolygons() {{
    group.innerHTML = "";
    labelsGroup.innerHTML = "";

    districtKeys.forEach(k => {{
      const d = AGRI_DATA.districts[k];
      if (!d.svg_path) return;

      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("id", "poly-" + k);
      path.setAttribute("d", d.svg_path);
      path.setAttribute("class", "district-path");
      path.setAttribute("data-name", k);

      // District Fill Color based on active layer
      path.setAttribute("fill", getDistrictFill(d, currentLayer));

      // Click Event -> Select District & Open Micro-Dashboard
      path.addEventListener("click", () => {{
        selectDistrict(k);
      }});

      // Hover Event -> Show HUD & Spotlight
      path.addEventListener("mouseenter", (e) => {{
        onDistrictHover(k, e);
      }});

      path.addEventListener("mousemove", (e) => {{
        moveHudTooltip(e);
      }});

      path.addEventListener("mouseleave", () => {{
        onDistrictLeave();
      }});

      group.appendChild(path);

      // Centroid dot & Label
      if (d.centroid && d.centroid.length === 2) {{
        const dot = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        dot.setAttribute("cx", d.centroid[0]);
        dot.setAttribute("cy", d.centroid[1]);
        dot.setAttribute("r", "2.8");
        dot.setAttribute("class", "district-centroid-dot");
        labelsGroup.appendChild(dot);

        const txt = document.createElementNS("http://www.w3.org/2000/svg", "text");
        txt.setAttribute("x", d.centroid[0]);
        txt.setAttribute("y", d.centroid[1] - 5);
        txt.setAttribute("class", "district-label-text");
        // Shorten label for cleaner map appearance
        let shortName = d.name;
        if (shortName === "Bangalore Rural") shortName = "Blr R.";
        else if (shortName === "Bangalore") shortName = "Blr U.";
        else if (shortName === "Dakshina Kannada") shortName = "D. Kannada";
        else if (shortName === "Uttara Kannada") shortName = "U. Kannada";
        else if (shortName === "Chikkaballapura") shortName = "C'ballapur";
        else if (shortName === "Chikmagalur") shortName = "Chikmagalur";

        txt.textContent = shortName;
        labelsGroup.appendChild(txt);
      }}
    }});

    // Re-apply selection highlight if active
    if (selectedDistrict) {{
      const p = document.getElementById("poly-" + selectedDistrict);
      if (p) p.classList.add("selected");
    }}
  }}

  function getDistrictFill(d, layer) {{
    if (layer === "yield") {{
      return d.yield_color;
    }} else if (layer === "rainfall") {{
      return d.rain_color;
    }} else if (layer === "crop") {{
      return d.crop_color;
    }}
    return "#10B981";
  }}

  // Layer Switching
  function switchLayer(layer) {{
    currentLayer = layer;
    document.querySelectorAll(".layer-btn").forEach(b => {{
      b.classList.toggle("active", b.getAttribute("data-layer") === layer);
    }});

    updateLegendAndBanner();
    renderMapPolygons();
  }}

  function updateLegendAndBanner() {{
    const bannerBadge = document.getElementById("spotlightBadge");
    const bannerMsg = document.getElementById("spotlightMessage");
    const legTitle = document.getElementById("legendTitle");
    const legSub = document.getElementById("legendSubtitle");
    const legGrad = document.getElementById("legendGradient");
    const legTicks = document.getElementById("legendTicks");

    if (currentLayer === "yield") {{
      bannerBadge.textContent = CURRENT_LANG === "en" ? "🌾 YIELD HOTSPOTS" : "🌾 ಇಳುವರಿ ಹಾಟ್‌ಸ್ಪಾಟ್‌ಗಳು";
      bannerBadge.style.color = "#00F0FF";
      bannerMsg.textContent = CURRENT_LANG === "en"
        ? "Visualizing high-productivity sugarcane & maize basins (Belgaum, Mandya, Bijapur) vs dryland farming zones."
        : "ಹೆಚ್ಚು ಉತ್ಪಾದಕತೆಯ ಬೆಳಗಾವಿ, ಮಂಡ್ಯ, ವಿಜಯಪುರ ನೀರಾವರಿ ವಲಯಗಳನ್ನು ಒಣಭೂಮಿ ಪ್ರದೇಶಗಳೊಂದಿಗೆ ಹೋಲಿಸಿ.";
      legTitle.textContent = CURRENT_LANG === "en" ? "Average Productivity (t/ha)" : "ಸರಾಸರಿ ಇಳುವರಿ (ಟನ್/ಹೆಕ್ಟೇರ್)";
      legSub.textContent = CURRENT_LANG === "en" ? "Low (<2.5) ➔ Hotspot (>8.0)" : "ಕಡಿಮೆ (<2.5) ➔ ಗರಿಷ್ಠ (>8.0)";
      legGrad.style.background = "linear-gradient(90deg, #EF4444 0%, #F59E0B 35%, #10B981 70%, #00F0FF 100%)";
      legTicks.innerHTML = `<span>< 2.5 t/ha</span><span>4.0 t/ha</span><span>8.0 t/ha</span><span>20.0+ t/ha</span>`;
    }} else if (currentLayer === "rainfall") {{
      bannerBadge.textContent = CURRENT_LANG === "en" ? "🌧️ RAINFALL VULNERABILITY" : "🌧️ ಮಳೆ ದುರ್ಬಲತೆ ಸೂಚ್ಯಂಕ";
      bannerBadge.style.color = "#38BDF8";
      bannerMsg.textContent = CURRENT_LANG === "en"
        ? "Drought-prone Northern Karnataka (Bijapur, Gulbarga <650 mm) vs Coastal heavy rainfall (Udupi, Dakshina Kannada >3200 mm)."
        : "ಉತ್ತರ ಕರ್ನಾಟಕದ ಬರ ಪೀಡಿತ ಜಿಲ್ಲೆಗಳು (ವಿಜಯಪುರ, ಕಲಬುರಗಿ <650 ಮಿ.ಮೀ) vs ಕರಾವಳಿ ಭಾರಿ ಮಳೆ (ಉಡುಪಿ, ದಕ್ಷಿಣ ಕನ್ನಡ >3200 ಮಿ.ಮೀ).";
      legTitle.textContent = CURRENT_LANG === "en" ? "Rainfall Vulnerability & Annual mm" : "ಮಳೆ ದುರ್ಬಲತೆ ಮತ್ತು ವಾರ್ಷಿಕ ಮಿ.ಮೀ";
      legSub.textContent = CURRENT_LANG === "en" ? "Drought (<650mm) ➔ Heavy Rain (>3000mm)" : "ಬರಪೀಡಿತ (<650ಮಿಮೀ) ➔ ಭಾರಿ ಮಳೆ (>3000ಮಿಮೀ)";
      legGrad.style.background = "linear-gradient(90deg, #EF4444 0%, #F59E0B 35%, #10B981 65%, #2563EB 100%)";
      legTicks.innerHTML = `<span>🚨 Drought (<650mm)</span><span>⚠️ Semi-Arid (750mm)</span><span>🌿 Sub-Humid (1200mm)</span><span>🌊 Coastal (>3000mm)</span>`;
    }} else if (currentLayer === "crop") {{
      bannerBadge.textContent = CURRENT_LANG === "en" ? "🌿 CROP SPECIALIZATION" : "🌿 ಬೆಳೆ ವೈಶಿಷ್ಟ್ಯತೆ";
      bannerBadge.style.color = "#C084FC";
      bannerMsg.textContent = CURRENT_LANG === "en"
        ? "Hovering over Belgaum highlights Sugarcane; Shimoga highlights Arecanut/Paddy; Gulbarga highlights GI Tur Dal."
        : "ಬೆಳಗಾವಿ ಮೇಲೆ ಸುಳಿದಾಗ ಕಬ್ಬು; ಶಿವಮೊಗ್ಗ ಮೇಲೆ ಅಡಿಕೆ/ಭತ್ತ; ಕಲಬುರಗಿ ಮೇಲೆ ತೊಗರಿ ಕಣಜ ಹೈಲೈಟ್ ಆಗುತ್ತದೆ.";
      legTitle.textContent = CURRENT_LANG === "en" ? "District Signature Crop Identity" : "ಜಿಲ್ಲೆಯ ಪ್ರಮುಖ ಬೆಳೆ ಗುರುತು";
      legSub.textContent = CURRENT_LANG === "en" ? "Belgaum Sugarcane · Shimoga Arecanut · Gulbarga Tur" : "ಬೆಳಗಾವಿ ಕಬ್ಬು · ಶಿವಮೊಗ್ಗ ಅಡಿಕೆ/ಭತ್ತ · ಕಲಬುರಗಿ ತೊಗರಿ";
      legGrad.style.background = "linear-gradient(90deg, #10B981 0%, #D97706 25%, #047857 50%, #DC2626 75%, #8B5CF6 100%)";
      legTicks.innerHTML = `<span>Sugarcane</span><span>Paddy</span><span>Plantation</span><span>Pulses</span><span>Horticulture</span>`;
    }}
  }}

  // Hover Interactions
  function onDistrictHover(districtKey, e) {{
    const d = AGRI_DATA.districts[districtKey];
    if (!d) return;

    // Highlight banner callout
    const bannerMsg = document.getElementById("spotlightMessage");
    bannerMsg.innerHTML = `<b>${{d.display_name}}</b>: ${{d.specialization_badge}} — ${{d.specialization_desc.slice(0, 110)}}...`;

    // Populate HUD
    document.getElementById("hudName").textContent = `${{d.display_name}} (${{d.name}})`;
    document.getElementById("hudZone").textContent = d.zone_display;

    if (currentLayer === "yield") {{
      document.getElementById("hudMetricLbl").textContent = CURRENT_LANG === "en" ? "Yield:" : "ಇಳುವರಿ:";
      document.getElementById("hudMetricVal").textContent = `${{d.yield_t_ha}} t/ha (${{d.yield_tier}})`;
    }} else if (currentLayer === "rainfall") {{
      document.getElementById("hudMetricLbl").textContent = CURRENT_LANG === "en" ? "Rainfall:" : "ಮಳೆ ಪ್ರಮಾಣ:";
      document.getElementById("hudMetricVal").textContent = `${{d.annual_rain_mm}} mm (${{d.rain_category}})`;
    }} else {{
      document.getElementById("hudMetricLbl").textContent = CURRENT_LANG === "en" ? "Specialization:" : "ವಿಶೇಷ ಬೆಳೆ:";
      document.getElementById("hudMetricVal").textContent = d.specialization_primary;
    }}

    document.getElementById("hudRainVal").textContent = `${{d.annual_rain_mm}} mm/yr`;
    document.getElementById("hudCropVal").textContent = d.top_crops.length > 0 ? d.top_crops[0].crop_display : d.specialization_primary;
    document.getElementById("hudSpecialTag").textContent = d.specialization_badge;

    tooltip.classList.add("active");
    moveHudTooltip(e);
  }}

  function moveHudTooltip(e) {{
    const rect = mapViewport.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    tooltip.style.left = x + "px";
    tooltip.style.top = y + "px";
  }}

  function onDistrictLeave() {{
    tooltip.classList.remove("active");
    updateLegendAndBanner();
  }}

  // District Selection & Unified Micro-Dashboard
  function selectDistrict(districtKey) {{
    if (!districtKey) {{
      resetStateMap();
      return;
    }}

    selectedDistrict = districtKey;
    document.getElementById("districtSearch").value = districtKey;

    // Highlight path
    document.querySelectorAll(".district-path").forEach(p => p.classList.remove("selected"));
    const p = document.getElementById("poly-" + districtKey);
    if (p) p.classList.add("selected");

    renderDistrictMicroDashboard(districtKey);
  }}

  function onDistrictDropdownSelect(val) {{
    selectDistrict(val);
  }}

  function resetStateMap() {{
    selectedDistrict = null;
    document.getElementById("districtSearch").value = "";
    document.querySelectorAll(".district-path").forEach(p => p.classList.remove("selected"));
    renderStateOverview();
  }}

  // Render State Overview when no district is selected
  function renderStateOverview() {{
    const panel = document.getElementById("microDashboardPanel");
    panel.innerHTML = `
      <div class="state-overview-box">
        <div style="font-size: 3rem;">🗺️</div>
        <h3>${{CURRENT_LANG === 'en' ? 'Karnataka Agro-Climatic Hub' : 'ಕರ್ನಾಟಕ ಕೃಷಿ ಮಾಹಿತಿ ಕೇಂದ್ರ'}}</h3>
        <p>${{CURRENT_LANG === 'en'
          ? 'Click on any of Karnataka\\'s 30 districts on the vector map to open its unified Micro-Dashboard with yield trends, soil health, rainfall curves, and AI crop advisory.'
          : 'ನಕ್ಷೆಯಲ್ಲಿ ಯಾವುದೇ ಜಿಲ್ಲೆಯ ಮೇಲೆ ಕ್ಲಿಕ್ ಮಾಡಿ ಇಳುವರಿ, ಮಣ್ಣಿನ ಆರೋಗ್ಯ, ಮಳೆ ಮಾಹಿತಿ ಮತ್ತು AI ಕೃಷಿ ಸಲಹೆಯನ್ನು ಪರಿಶೀಲಿಸಿ.'}}
        </p>

        <div style="font-weight: 700; color: #E2E8F0; margin-top: 10px; font-size: 0.95rem;">
          ${{CURRENT_LANG === 'en' ? '🌟 Explore Signature Agro-Spotlights:' : '🌟 ಪ್ರಮುಖ ಕೃಷಿ ತಾಣಗಳನ್ನು ಪರಿಶೀಲಿಸಿ:'}}
        </div>

        <div class="spotlight-shortcut-grid">
          <div class="shortcut-card" onclick="selectDistrict('Belgaum')">
            <div class="title">🌾 Belgaum (Belagavi)</div>
            <div class="subtitle">${{CURRENT_LANG === 'en' ? 'Sugarcane Capital · 47.4M t' : 'ಸಕ್ಕರೆ ರಾಜಧಾನಿ · 47.4 ಮಿ.ಟನ್'}}</div>
          </div>
          <div class="shortcut-card" onclick="selectDistrict('Shimoga')">
            <div class="title">🌴 Shimoga (Shivamogga)</div>
            <div class="subtitle">${{CURRENT_LANG === 'en' ? 'Arecanut & Paddy Cradle' : 'ಅಡಿಕೆ ಮತ್ತು ಭತ್ತದ ತೊಟ್ಟಿಲು'}}</div>
          </div>
          <div class="shortcut-card" onclick="selectDistrict('Bijapur')">
            <div class="title">🌾 Bijapur (Vijayapura)</div>
            <div class="subtitle">${{CURRENT_LANG === 'en' ? 'Drought-Prone Jowar Belt' : 'ಬರಪೀಡಿತ ಜೋಳದ ಕಣಜ'}}</div>
          </div>
          <div class="shortcut-card" onclick="selectDistrict('Gulbarga')">
            <div class="title">🍲 Gulbarga (Kalaburagi)</div>
            <div class="subtitle">${{CURRENT_LANG === 'en' ? 'Dal Bowl · GI Tur Redgram' : 'ತೊಗರಿ ಬಟ್ಟಲು · ಜಿಐ ತೊಗರಿ'}}</div>
          </div>
          <div class="shortcut-card" onclick="selectDistrict('Udupi')">
            <div class="title">🌊 Udupi</div>
            <div class="subtitle">${{CURRENT_LANG === 'en' ? 'Heavy Coastal Rain (3,216mm)' : 'ಕರಾವಳಿ ಭಾರಿ ಮಳೆ (3,216ಮಿಮೀ)'}}</div>
          </div>
          <div class="shortcut-card" onclick="selectDistrict('Dakshina Kannada')">
            <div class="title">🌴 Dakshina Kannada</div>
            <div class="subtitle">${{CURRENT_LANG === 'en' ? 'Areca, Cashew & Paddy' : 'ಅಡಿಕೆ, ಗೋಡಂಬಿ ಮತ್ತು ಭತ್ತ'}}</div>
          </div>
          <div class="shortcut-card" onclick="selectDistrict('Mandya')">
            <div class="title">🎋 Mandya</div>
            <div class="subtitle">${{CURRENT_LANG === 'en' ? 'Sugar Bowl of Karnataka' : 'ಸಕ್ಕರೆ ಕಣಿವೆ ಮತ್ತು ಭತ್ತ'}}</div>
          </div>
          <div class="shortcut-card" onclick="selectDistrict('Kodagu')">
            <div class="title">☕ Kodagu (Coorg)</div>
            <div class="subtitle">${{CURRENT_LANG === 'en' ? 'Coffee Capital & Spices' : 'ಕಾಫಿ ರಾಜಧಾನಿ ಮತ್ತು ಸಾಂಬಾರ ಬೆಳೆ'}}</div>
          </div>
        </div>
      </div>
    `;
  }}

  // Render Unified District Micro-Dashboard
  function renderDistrictMicroDashboard(districtKey) {{
    const d = AGRI_DATA.districts[districtKey];
    if (!d) return;

    const panel = document.getElementById("microDashboardPanel");

    // Precompute crops rows
    let cropsRowsHtml = "";
    d.top_crops.forEach(c => {{
      cropsRowsHtml += `
        <tr>
          <td><b>${{c.crop_display}}</b></td>
          <td>${{c.production.toLocaleString()}} t</td>
          <td>${{c.yield.toFixed(2)}} t/ha</td>
          <td>
            <div class="share-bar-cell">
              <div class="mini-progress-bar">
                <div class="mini-progress-fill" style="width: ${{Math.min(c.share_pct, 100)}}%;"></div>
              </div>
              <span style="font-size: 0.72rem; color: #94A3B8;">${{c.share_pct}}%</span>
            </div>
          </td>
        </tr>
      `;
    }});

    // Precompute monthly bars
    let maxRain = Math.max(...d.monthly_rain, 1);
    let peakIdx = d.monthly_rain.indexOf(maxRain);
    let monthlyBarsHtml = "";
    d.monthly_rain.forEach((mm, i) => {{
      let pct = Math.round((mm / maxRain) * 100);
      let isPeak = (i === peakIdx);
      monthlyBarsHtml += `
        <div class="month-bar-col ${{isPeak ? 'peak' : ''}}">
          <div class="month-bar-fill" style="height: ${{Math.max(pct, 4)}}%;" title="${{MONTH_NAMES[i]}}: ${{mm}} mm"></div>
          <div class="month-bar-lbl">${{MONTH_NAMES[i]}}</div>
        </div>
      `;
    }});

    // Soil Ratings
    let phStatus = d.soil.ph < 6.5 ? (CURRENT_LANG === 'en' ? 'Acidic (Lime recommended)' : 'ಆಮ್ಲೀಯ (ಸುಣ್ಣ ಅಗತ್ಯ)')
      : (d.soil.ph <= 7.5 ? (CURRENT_LANG === 'en' ? 'Neutral (Optimum)' : 'ತಟಸ್ಥ / ಸೂಕ್ತ')
      : (CURRENT_LANG === 'en' ? 'Alkaline / Calcareous' : 'ಕ್ಷಾರೀಯ / ಕ್ಯಾಲ್ಕೇರಿಯಸ್'));

    let nRating = d.soil.nitrogen > 560 ? 'High' : (d.soil.nitrogen >= 280 ? 'Medium' : 'Low (<280)');
    let pRating = d.soil.phosphorus > 25 ? 'High' : (d.soil.phosphorus >= 10 ? 'Medium' : 'Low (<10)');
    let kRating = d.soil.potassium > 280 ? 'High' : (d.soil.potassium >= 120 ? 'Medium' : 'Low (<120)');

    panel.innerHTML = `
      <div class="district-detail-view">
        <!-- Header -->
        <div class="detail-header">
          <div class="detail-header-left">
            <h3>📍 ${{d.display_name}} <span style="font-size: 1.1rem; color: #94A3B8; font-weight: 500;">(${{d.name}})</span></h3>
            <div class="detail-tags">
              <span class="tag-pill" style="background: rgba(56, 189, 248, 0.15); color: #38BDF8; border-color: rgba(56, 189, 248, 0.3);">
                ${{d.zone_display}}
              </span>
              <span class="tag-pill">🌐 ${{d.lat.toFixed(2)}}° N, ${{d.lon.toFixed(2)}}° E</span>
              <span class="tag-pill">🌧️ ${{d.annual_rain_mm}} mm/yr</span>
              <span class="tag-pill">🌡️ ${{d.avg_temp_c}} °C</span>
            </div>
          </div>
          <button class="close-btn" onclick="resetStateMap()" title="Return to state overview">✕ ${{CURRENT_LANG === 'en' ? 'Overview' : 'ಅವಲೋಕನ'}}</button>
        </div>

        <!-- 4 Hero KPI Cards -->
        <div class="kpi-row">
          <div class="micro-kpi">
            <div class="ic">🌾</div>
            <div class="label">${{CURRENT_LANG === 'en' ? 'Production' : 'ಉತ್ಪಾದನೆ'}}</div>
            <div class="val">${{(d.production_t / 1000000).toFixed(2)}}M t</div>
            <div class="sub">${{((d.production_t / AGRI_DATA.state_total_prod) * 100).toFixed(1)}}% ${{CURRENT_LANG === 'en' ? 'state share' : 'ರಾಜ್ಯ ಪಾಲು'}}</div>
          </div>
          <div class="micro-kpi">
            <div class="ic">📐</div>
            <div class="label">${{CURRENT_LANG === 'en' ? 'Acreage' : 'ವಿಸ್ತೀರ್ಣ'}}</div>
            <div class="val">${{(d.area_ha / 1000).toFixed(0)}}k ha</div>
            <div class="sub">${{((d.area_ha / AGRI_DATA.state_total_area) * 100).toFixed(1)}}% ${{CURRENT_LANG === 'en' ? 'state land' : 'ಕೃಷಿ ಭೂಮಿ'}}</div>
          </div>
          <div class="micro-kpi">
            <div class="ic">⚖️</div>
            <div class="label">${{CURRENT_LANG === 'en' ? 'Avg Yield' : 'ಇಳುವರಿ'}}</div>
            <div class="val" style="color: ${{d.yield_color}};">${{d.yield_t_ha}} t/ha</div>
            <div class="sub" style="color: ${{d.state_yield_comparison >= 0 ? '#10B981' : '#EF4444'}};">
              ${{d.state_yield_comparison >= 0 ? '+' : ''}}${{d.state_yield_comparison}}% ${{CURRENT_LANG === 'en' ? 'vs State Avg' : 'ರಾಜ್ಯ ಸರಾಸರಿಗಿಂತ'}}
            </div>
          </div>
          <div class="micro-kpi">
            <div class="ic">🌧️</div>
            <div class="label">${{CURRENT_LANG === 'en' ? 'Vulnerability' : 'ದುರ್ಬಲತೆ'}}</div>
            <div class="val" style="color: ${{d.rain_color}};">${{d.annual_rain_mm}} mm</div>
            <div class="sub">${{d.rain_category.slice(0, 20)}}</div>
          </div>
        </div>

        <!-- Dashboard Micro-Tabs -->
        <div class="dashboard-tabs">
          <button class="dash-tab active" onclick="switchDashTab(event, 'tabCrop')">
            🌾 ${{CURRENT_LANG === 'en' ? 'Specialization & Crops' : 'ಬೆಳೆ ವೈಶಿಷ್ಟ್ಯತೆ'}}
          </button>
          <button class="dash-tab" onclick="switchDashTab(event, 'tabSoil')">
            🧪 ${{CURRENT_LANG === 'en' ? 'Soil Health' : 'ಮಣ್ಣಿನ ಆರೋಗ್ಯ'}}
          </button>
          <button class="dash-tab" onclick="switchDashTab(event, 'tabClimate')">
            🌦️ ${{CURRENT_LANG === 'en' ? '12-Mo Climate' : 'ಹವಾಮಾನ'}}
          </button>
          <button class="dash-tab" onclick="switchDashTab(event, 'tabAdvisory')">
            🔮 ${{CURRENT_LANG === 'en' ? 'AI Advisory' : 'AI ಕೃಷಿ ಸಲಹೆ'}}
          </button>
        </div>

        <!-- Tab 1: Crop Specialization & Distribution -->
        <div class="tab-pane active" id="tabCrop">
          <div class="specialization-banner-card">
            <div class="title">${{d.specialization_badge}}</div>
            <div class="desc">${{d.specialization_desc}}</div>
          </div>

          <div style="font-size: 0.84rem; font-weight: 700; color: #CBD5E1; margin-top: 8px;">
            ${{CURRENT_LANG === 'en' ? 'Top Crops Distribution' : 'ಪ್ರಮುಖ ಬೆಳೆಗಳ ಹಂಚಿಕೆ'}}:
          </div>
          <table class="crops-mini-table">
            <thead>
              <tr>
                <th>${{CURRENT_LANG === 'en' ? 'Crop' : 'ಬೆಳೆ'}}</th>
                <th>${{CURRENT_LANG === 'en' ? 'Production' : 'ಉತ್ಪಾದನೆ'}}</th>
                <th>${{CURRENT_LANG === 'en' ? 'Yield' : 'ಇಳುವರಿ'}}</th>
                <th>${{CURRENT_LANG === 'en' ? 'Share' : 'ಪಾಲು'}}</th>
              </tr>
            </thead>
            <tbody>
              ${{cropsRowsHtml}}
            </tbody>
          </table>
        </div>

        <!-- Tab 2: Soil Profile -->
        <div class="tab-pane" id="tabSoil">
          <div class="soil-grid">
            <div class="soil-card">
              <div class="title">${{CURRENT_LANG === 'en' ? 'Soil Type' : 'ಮಣ್ಣಿನ ವಿಧ'}}</div>
              <div class="val" style="font-size: 0.95rem;">${{d.soil_display}}</div>
              <div class="sub">${{CURRENT_LANG === 'en' ? 'Predominant' : 'ಪ್ರಮುಖ ಮಣ್ಣು'}}</div>
            </div>
            <div class="soil-card">
              <div class="title">pH</div>
              <div class="val">${{d.soil.ph.toFixed(1)}}</div>
              <div class="sub">${{phStatus}}</div>
            </div>
            <div class="soil-card">
              <div class="title">${{CURRENT_LANG === 'en' ? 'Organic Carbon' : 'ಸಾವಯವ ಇಂಗಾಲ'}}</div>
              <div class="val">${{d.soil.organic_carbon.toFixed(2)}}%</div>
              <div class="sub">${{d.soil.organic_carbon >= 0.75 ? 'High' : (d.soil.organic_carbon >= 0.5 ? 'Medium' : 'Low')}}</div>
            </div>
          </div>

          <div style="font-size: 0.84rem; font-weight: 700; color: #CBD5E1; margin-bottom: 8px;">
            ${{CURRENT_LANG === 'en' ? 'N-P-K Soil Macronutrients (kg/ha)' : 'N-P-K ಪೋಷಕಾಂಶಗಳ ಮಟ್ಟ (ಕೆಜಿ/ಹೆಕ್ಟೇರ್)'}}:
          </div>

          <div class="npk-bar-item">
            <div class="npk-bar-header">
              <span>${{CURRENT_LANG === 'en' ? 'Nitrogen (N)' : 'ಸಾರಜನಕ (N)'}}: ${{d.soil.nitrogen.toFixed(0)}} kg/ha</span>
              <span style="color: ${{nRating === 'High' ? '#10B981' : (nRating === 'Medium' ? '#F59E0B' : '#EF4444')}};">${{nRating}}</span>
            </div>
            <div class="mini-progress-bar">
              <div class="mini-progress-fill" style="width: ${{Math.min((d.soil.nitrogen / 600) * 100, 100)}}%;"></div>
            </div>
          </div>

          <div class="npk-bar-item">
            <div class="npk-bar-header">
              <span>${{CURRENT_LANG === 'en' ? 'Phosphorus (P)' : 'ರಂಜಕ (P)'}}: ${{d.soil.phosphorus.toFixed(0)}} kg/ha</span>
              <span style="color: ${{pRating === 'High' ? '#10B981' : (pRating === 'Medium' ? '#F59E0B' : '#EF4444')}};">${{pRating}}</span>
            </div>
            <div class="mini-progress-bar">
              <div class="mini-progress-fill" style="width: ${{Math.min((d.soil.phosphorus / 35) * 100, 100)}}%;"></div>
            </div>
          </div>

          <div class="npk-bar-item">
            <div class="npk-bar-header">
              <span>${{CURRENT_LANG === 'en' ? 'Potassium (K)' : 'ಪೊಟ್ಯಾಷ್ (K)'}}: ${{d.soil.potassium.toFixed(0)}} kg/ha</span>
              <span style="color: ${{kRating === 'High' ? '#10B981' : (kRating === 'Medium' ? '#F59E0B' : '#EF4444')}};">${{kRating}}</span>
            </div>
            <div class="mini-progress-bar">
              <div class="mini-progress-fill" style="width: ${{Math.min((d.soil.potassium / 350) * 100, 100)}}%;"></div>
            </div>
          </div>
        </div>

        <!-- Tab 3: Climate & Rainfall -->
        <div class="tab-pane" id="tabClimate">
          <div class="climate-chart-container">
            <div style="font-size: 0.84rem; font-weight: 700; color: #CBD5E1; margin-bottom: 4px; display: flex; justify-content: space-between;">
              <span>${{CURRENT_LANG === 'en' ? '12-Month Rainfall Curve (mm)' : '12 ತಿಂಗಳ ಮಳೆ ವಿತರಣೆ (ಮಿ.ಮೀ)'}}</span>
              <span style="color: #F59E0B;">Peak: ${{MONTH_NAMES[peakIdx]}} (${{maxRain.toFixed(0)}} mm)</span>
            </div>
            <div class="monthly-bars-flex">
              ${{monthlyBarsHtml}}
            </div>
          </div>

          <div style="background: rgba(30, 41, 59, 0.7); border-radius: 10px; padding: 12px; font-size: 0.84rem; color: #E2E8F0; line-height: 1.45;">
            <b>${{d.rain_category}}:</b> ${{d.rain_status}}. ${{CURRENT_LANG === 'en'
              ? (d.annual_rain_mm < 700
                ? 'High water stress vulnerability. Drought-resistant cultivars (Maldandi Jowar, Redgram, Millets) and precision drip irrigation strongly advised.'
                : 'Substantial precipitation supporting plantation and wetland crops. Adequate drainage and root rot disease monitoring advised during peak monsoon.')
              : (d.annual_rain_mm < 700
                ? 'ಹೆಚ್ಚಿನ ನೀರಿನ ಕೊರತೆ. ಬರ ನಿರೋಧಕ ಬೆಳೆಗಳು (ಮಾಲ್ದಂಡಿ ಜೋಳ, ತೊಗರಿ, ಸಿರಿಧಾನ್ಯ) ಮತ್ತು ಹನಿ ನೀರಾವರಿ ಪದ್ಧತಿ ಅತ್ಯಗತ್ಯ.'
                : 'ಉತ್ತಮ ಮಳೆ ಪ್ರಮಾಣವಿದ್ದು, ಮಲೆನಾಡು ಹಾಗೂ ಕರಾವಳಿ ಬೆಳೆಗಳಿಗೆ ಪೂರಕ. ಮುಂಗಾರು ಮಳೆಯ ಸಮಯದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಎಚ್ಚರವಹಿಸಿ.')}}
          </div>
        </div>

        <!-- Tab 4: AI Crop & Revenue Advisory -->
        <div class="tab-pane" id="tabAdvisory">
          <div class="ai-advisory-card">
            <div class="heading">
              <span>🔮</span>
              <span>${{CURRENT_LANG === 'en' ? 'AI Agronomic Recommendation' : 'AI ಬೆಳೆ ಮತ್ತು ಆದಾಯ ಶಿಫಾರಸು'}}</span>
            </div>
            <p>
              ${{CURRENT_LANG === 'en'
                ? `Based on <b>${{d.display_name}}</b>'s agro-climatic zone (<b>${{d.zone_display}}</b>), <b>${{d.soil_display}}</b> soil (pH ${{d.soil.ph.toFixed(1)}}), and annual rainfall of <b>${{d.annual_rain_mm}} mm</b>, <b>${{d.specialization_primary}}</b> demonstrates optimum yield stability and highest gross revenue returns per hectare.`
                : `<b>${{d.display_name}}</b> ಜಿಲ್ಲೆಯ ಕೃಷಿ ವಲಯ (<b>${{d.zone_display}}</b>), <b>${{d.soil_display}}</b> ಮಣ್ಣು (pH ${{d.soil.ph.toFixed(1)}}) ಹಾಗೂ <b>${{d.annual_rain_mm}} ಮಿ.ಮೀ</b> ಮಳೆಯನ್ನು ಆಧರಿಸಿ, <b>${{d.specialization_primary}}</b> ಬೆಳೆಯು ಗರಿಷ್ಠ ಇಳುವರಿ ಮತ್ತು ಅತ್ಯುತ್ತಮ ಆದಾಯ ನೀಡುವ ಸಾಮರ್ಥ್ಯ ಹೊಂದಿದೆ.`}}
            </p>
          </div>

          <div style="background: rgba(15, 23, 42, 0.6); border: 1px dashed rgba(255, 255, 255, 0.15); border-radius: 12px; padding: 12px; font-size: 0.82rem; color: #94A3B8; text-align: center;">
            💬 ${{CURRENT_LANG === 'en' ? 'Consult AgriSense AI Assistant below for crop-specific sowing schedules, MSP, and pest management!' : 'ಈ ಜಿಲ್ಲೆಯ ಸಮಗ್ರ ಕೃಷಿ ಸಲಹೆ ಮತ್ತು ಕೀಟ ನಿರ್ವಹಣೆಗೆ ಕೆಳಗಿನ AI ಸಹಾಯಕ ಬಟನ್ ಬಳಸಿ!'}}
          </div>
        </div>
      </div>
    `;
  }}

  function switchDashTab(e, tabId) {{
    document.querySelectorAll(".dash-tab").forEach(t => t.classList.remove("active"));
    document.querySelectorAll(".tab-pane").forEach(p => p.classList.remove("active"));
    e.currentTarget.classList.add("active");
    const target = document.getElementById(tabId);
    if (target) target.classList.add("active");
  }}

  // Zoom controls
  function zoomMap(factor) {{
    currentZoom = Math.min(Math.max(currentZoom * factor, 0.75), 2.5);
    document.getElementById("karnatakaMap").style.transform = `scale(${{currentZoom}})`;
  }}

  function resetZoom() {{
    currentZoom = 1.0;
    document.getElementById("karnatakaMap").style.transform = `scale(1.0)`;
  }}

  // Projector / Big Screen Mode
  function toggleProjectorMode() {{
    document.body.classList.toggle("projector-mode");
    const btn = document.getElementById("projectorToggleBtn");
    btn.classList.toggle("active");
  }}

  // Initial Load
  updateLegendAndBanner();
  renderMapPolygons();

  if (INITIAL_DISTRICT && AGRI_DATA.districts[INITIAL_DISTRICT]) {{
    selectDistrict(INITIAL_DISTRICT);
  }} else {{
    renderStateOverview();
  }}
</script>
</body>
</html>
"""
    return html_code


def render_karnataka_map_page(df, dist, price, msp, soil, land, rain, temp, ly, lang="en"):
    """
    Renders the dedicated Karnataka Map Section inside AgriSense.
    Features the interactive SVG Agro-Climatic Geo-Map and Unified District Micro-Dashboard.
    """
    # Sleek Hero Banner
    banner_title = "🗺️ Karnataka Agro-Climatic Geo-Map" if lang == "en" else "🗺️ ಕರ್ನಾಟಕ ಕೃಷಿ-ಹವಾಮಾನ ಭೌಗೋಳಿಕ ನಕ್ಷೆ"
    banner_subtitle = (
        "Interactive Stylized Vector Geo-Visualizer · 30 Agro-Climatic Districts · Dynamic Heat Layers · Presentation Ready"
        if lang == "en" else
        "ಪಾರಸ್ಪರಿಕ ವೆಕ್ಟರ್ ಭೂಪಟ · 30 ಕೃಷಿ-ಹವಾಮಾನ ಜಿಲ್ಲೆಗಳು · ಡೈನಾಮಿಕ್ ಹೀಟ್ ಲೇಯರ್‌ಗಳು · ಪ್ರಸ್ತುತಿ ಸಿದ್ಧ"
    )

    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #070D1E 0%, #0A1128 40%, #101F42 75%, #1E3A8A 100%); padding: 22px 28px; border-radius: 20px; color: #FFFFFF; margin-bottom: 18px; box-shadow: 0 8px 30px rgba(7,13,30,0.4); border: 1px solid rgba(56,189,248,0.2);">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;">
            <div>
                <h2 style="margin: 0; color: #FFFFFF !important; font-size: 2.05rem; font-weight: 800; letter-spacing: -0.5px;">{banner_title}</h2>
                <p style="margin: 6px 0 0 0; color: #94A3B8; font-size: 0.98rem; font-weight: 500;">{banner_subtitle}</p>
            </div>
            <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                <span style="background: rgba(16,185,129,0.18); color: #10B981; border: 1px solid rgba(16,185,129,0.3); padding: 5px 12px; border-radius: 20px; font-size: 0.82rem; font-weight: 700;">
                    🌾 {'Yield Hotspots' if lang == 'en' else 'ಇಳುವರಿ ಹಾಟ್‌ಸ್ಪಾಟ್'}
                </span>
                <span style="background: rgba(37,99,235,0.18); color: #38BDF8; border: 1px solid rgba(37,99,235,0.3); padding: 5px 12px; border-radius: 20px; font-size: 0.82rem; font-weight: 700;">
                    🌧️ {'Rainfall Vulnerability' if lang == 'en' else 'ಮಳೆ ದುರ್ಬಲತೆ'}
                </span>
                <span style="background: rgba(147,51,234,0.18); color: #C084FC; border: 1px solid rgba(147,51,234,0.3); padding: 5px 12px; border-radius: 20px; font-size: 0.82rem; font-weight: 700;">
                    🌿 {'Crop Specialization' if lang == 'en' else 'ಬೆಳೆ ವೈಶಿಷ್ಟ್ಯತೆ'}
                </span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Export bar container (above filters)
    export_container = st.container()

    # Highlighted Filter Section
    with st.container(key="filter_box_map", border=True):
        map_title = "🗺️ ನಕ್ಷೆ ಫಿಲ್ಟರ್ ನಿಯಂತ್ರಣಗಳು (ವರ್ಷ ಮತ್ತು ಜಿಲ್ಲೆ)" if lang == "kn" else "🗺️ Geo-Map Filter Controls (Year & District Deep-Dive)"
        map_hint = "ಜಿಲ್ಲೆ ಮತ್ತು ವರ್ಷ ಆಯ್ಕೆಮಾಡಿ" if lang == "kn" else "Select district and year for live GIS exploration"
        map_badge = "ಸಕ್ರಿಯ ಫಿಲ್ಟರ್‌ಗಳು" if lang == "kn" else "ACTIVE FILTERS"
        st.html(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px solid rgba(147, 197, 253, 0.4); flex-wrap: wrap; gap: 6px;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.15rem;">🎛️</span>
                <span style="font-size: 0.92rem; font-weight: 800; color: #1E3A8A; text-transform: uppercase; letter-spacing: 0.5px;">{map_title}</span>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 0.76rem; color: #64748B; font-weight: 500;">{map_hint}</span>
                <span style="background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: #FFFFFF; font-size: 0.72rem; font-weight: 700; padding: 3px 10px; border-radius: 12px; letter-spacing: 0.5px; box-shadow: 0 2px 6px rgba(37,99,235,0.25);">⚡ {map_badge}</span>
            </div>
        </div>
        """)
        c_yr, c_dst_sync = st.columns([1.5, 2.5])
        with c_yr:
            yr = st.slider(t("year", lang), int(df.start_year.min()), ly, ly, key="kmap_year_slider")
        
        with c_dst_sync:
            # Synchronized Streamlit District Quick Selector
            if "selected_district" not in st.session_state:
                st.session_state.selected_district = None

            dist_display_opts, dist_map = [], {}
            all_lbl = "Karnataka (All 30 Districts Overview)" if lang == "en" else "ಕರ್ನಾಟಕ (ಎಲ್ಲಾ 30 ಜಿಲ್ಲೆಗಳ ಅವಲೋಕನ)"
            dist_display_opts.append(all_lbl)
            dist_map[all_lbl] = None

            for d_name in sorted(GEOJSON_TO_CSV.keys()):
                csv_name = GEOJSON_TO_CSV[d_name]
                lbl = f"📍 {district_label(csv_name, lang)} ({d_name})"
                dist_display_opts.append(lbl)
                dist_map[lbl] = d_name

            curr_idx = 0
            if st.session_state.selected_district:
                for idx, opt in enumerate(dist_display_opts):
                    if dist_map.get(opt) == st.session_state.selected_district or dist_map.get(opt) == CSV_TO_GEOJSON.get(st.session_state.selected_district):
                        curr_idx = idx
                        break

            sel_opt = st.selectbox(
            "📍 " + ("Direct District Deep-Dive Sync:" if lang == "en" else "ಜಿಲ್ಲಾ ಸೂಕ್ಷ್ಮ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ಆಯ್ಕೆ:"),
            dist_display_opts,
            index=curr_idx,
            key="kmap_sync_district_dropdown"
        )
            picked_district = dist_map[sel_opt]
            if picked_district != st.session_state.selected_district:
                st.session_state.selected_district = picked_district
                st.rerun()

    active_csv_dist = GEOJSON_TO_CSV.get(st.session_state.selected_district, st.session_state.selected_district) if st.session_state.selected_district else None
    with export_container:
        render_dashboard_export_bar("map", df, dist, price, msp, soil, land, yr, lang=lang, extra_params={"district": active_csv_dist, "year": yr})
        st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)

    # Compile data payload for interactive Geo-Map
    map_data = build_district_agro_data(df, dist, rain, temp, soil, price, yr, lang=lang)

    # Resolve initial selected district
    init_gj_dist = None
    if st.session_state.selected_district:
        init_gj_dist = CSV_TO_GEOJSON.get(st.session_state.selected_district, st.session_state.selected_district)

    # Render High-Fidelity Interactive SVG Geo-Map Component
    html_content = generate_geomap_html(map_data, initial_district=init_gj_dist)
    components.html(html_content, height=880, scrolling=True)

    # -------------------------------------------------------------
    # Deep District AI Advisory & Intelligence Actions Bar
    # -------------------------------------------------------------
    if st.session_state.selected_district:
        active_gj = CSV_TO_GEOJSON.get(st.session_state.selected_district, st.session_state.selected_district)
        active_csv = GEOJSON_TO_CSV.get(active_gj, active_gj)
        active_display = district_label(active_csv, lang)
        d_meta = map_data["districts"].get(active_gj, {})

        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%); padding: 16px 22px; border-radius: 16px; margin-top: 14px; margin-bottom: 14px; border: 1px solid rgba(56,189,248,0.25); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;">
            <div>
                <span style="font-size: 0.82rem; color: #38BDF8; font-weight: 700; text-transform: uppercase;">
                    {'Active Micro-Dashboard Spotlight' if lang == 'en' else 'ಸಕ್ರಿಯ ಜಿಲ್ಲಾ ಸ್ಪಾಟ್‌ಲೈಟ್'}
                </span>
                <h4 style="margin: 2px 0 0 0; color: #FFFFFF; font-size: 1.35rem; font-weight: 800;">
                    📍 {active_display} ({active_gj}) · {d_meta.get('specialization_badge', '')}
                </h4>
            </div>
        </div>
        """, unsafe_allow_html=True)

        col_ai_btn, col_reset_btn = st.columns([3, 1])
        with col_ai_btn:
            ask_prompt_txt = f"{t('ask_ai_for_district', lang)} {active_display}"
            if st.button(ask_prompt_txt, key=f"btn_ask_ai_{active_gj}", type="primary", use_container_width=True):
                st.session_state.setdefault("chat", [])
                if lang == "kn":
                    user_msg = f"{active_display} ({active_gj}) ಜಿಲ್ಲೆಯ ಕೃಷಿ, ಮಣ್ಣಿನ ಫಲವತ್ತತೆ, ಮಳೆ ಮತ್ತು ಬೆಳೆ ನಿರ್ವಹಣೆಯ ಬಗ್ಗೆ ಸಂಪೂರ್ಣ ಮಾರ್ಗದರ್ಶನ ನೀಡಿ."
                else:
                    user_msg = f"Provide a comprehensive agronomic guide, best farming practices, soil nutrition plan, and high-value crop recommendations for {active_csv} ({active_gj}) district."
                st.session_state.chat.append(("user", user_msg))
                summary_ctx = (
                    f"District: {active_csv} ({active_gj}). Zone: {d_meta.get('zone_display', '')}. "
                    f"Rainfall: {d_meta.get('annual_rain_mm', 0)} mm ({d_meta.get('rain_category', '')}). "
                    f"Soil: {d_meta.get('soil', {}).get('soil_type', '')} (pH {d_meta.get('soil', {}).get('ph', 7.0)}). "
                    f"Yield: {d_meta.get('yield_t_ha', 0)} t/ha. Specialization: {d_meta.get('specialization_primary', '')}."
                )
                with st.spinner(f"AgriSense AI is generating comprehensive advisory for {active_display}..."):
                    reply = ask(user_msg, summary_ctx)
                st.session_state.chat.append(("assistant", reply))
                st.session_state.show_chat_modal = True
                st.rerun()

        with col_reset_btn:
            if st.button("✕ " + ("State Overview" if lang == "en" else "ರಾಜ್ಯ ಅವಲೋಕನ"), key="btn_reset_dist_sync", use_container_width=True):
                st.session_state.selected_district = None
                st.rerun()

    # Ranked Summary Table of All 30 Districts
    st.markdown(f"### {t('ranked_districts', lang)}")
    summary_rows = []
    for k, v in map_data["districts"].items():
        summary_rows.append({
            "district": v["display_name"],
            "zone": v["zone_display"],
            "specialization": v["specialization_badge"],
            "yield_t_ha": v["yield_t_ha"],
            "production_t": v["production_t"],
            "annual_rain_mm": v["annual_rain_mm"]
        })

    rank_df = pd.DataFrame(summary_rows).sort_values("yield_t_ha", ascending=False)
    if lang == "kn":
        rank_df.columns = ["ಜಿಲ್ಲೆ (District)", "ವಲಯ (Zone)", "ಪ್ರಮುಖ ವೈಶಿಷ್ಟ್ಯತೆ", "ಇಳುವರಿ (t/ha)", "ಉತ್ಪಾದನೆ (t)", "ವಾರ್ಷಿಕ ಮಳೆ (mm)"]
    else:
        rank_df.columns = ["District", "Agro-Zone", "Crop Specialization", "Avg Yield (t/ha)", "Production (tonnes)", "Annual Rainfall (mm)"]

    c_yld = rank_df.columns[3]
    c_prd = rank_df.columns[4]
    c_rain = rank_df.columns[5]
    rank_df[c_yld] = rank_df[c_yld].map("{:.2f}".format)
    rank_df[c_prd] = rank_df[c_prd].map("{:,.0f}".format)
    rank_df[c_rain] = rank_df[c_rain].map("{:,.1f}".format)
    st.dataframe(rank_df, use_container_width=True, hide_index=True)
