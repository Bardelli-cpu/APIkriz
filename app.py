import streamlit as st
from google import genai
from datetime import datetime
import json
import re
import time

# =========================================================
# APIKRIZ 2.1 - YAPILANDIRILMIŞ KRİZ HAFIZASI
# =========================================================

st.set_page_config(
    page_title="APIkriz | Akıllı Kriz Yönetimi",
    page_icon="🏥",
    layout="wide"
)

st.markdown("""
<style>
.stApp { background-color: #F3F7FA; }
header { background-color: transparent; }
.main-title { color: #12345A; font-size: 43px; font-weight: 850; }
.subtitle { color: #238B9E; font-size: 17px; }
.card { background: white; padding: 22px; border-radius: 14px;
        border-left: 5px solid #238B9E; margin-bottom: 15px; }
div.stButton > button { border-radius: 9px; font-weight: 650; min-height: 42px; }
h1, h2, h3 { color: #12345A !important; }
</style>
""", unsafe_allow_html=True)

# -------------------- GEMINI --------------------
try:
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
except Exception:
    client = None

# Mevcut projedeki model adı korundu. Model hatası alınırsa
# Google AI Studio'da hesabın erişebildiği model adı kontrol edilmelidir.
MODEL = "gemini-3.8-flash"

# -------------------- SENARYOLAR --------------------
SCENARIOS = {
    "Acil Servis Yoğunluğu": """
Bir şehir hastanesinin acil servisinde beklenmedik hasta yoğunluğu oluşmuştur.
Personel yetersizliği, uzayan bekleme süreleri, hasta yakını şikayetleri ve
kaynak yetersizliği krizin temel unsurlarıdır. Öğrenci hastane yöneticisidir.
""",
    "Deprem ve Afet Yönetimi": """
Şehirde meydana gelen büyük bir deprem sonrasında hastaneye çok sayıda yaralı
başvurmaktadır. Yatak kapasitesi, ameliyathane, personel, kan ve lojistik
kaynakları yetersiz kalmaktadır. Öğrenci hastane yöneticisidir.
""",
    "Personel Yetersizliği": """
Hastanede beklenmedik personel eksikliği yaşanmaktadır. Vardiya planları
bozulmuş, bazı kliniklerde hizmet sürekliliği tehlikeye girmiştir.
Öğrenci hastane yöneticisidir.
""",
    "Bilgi Sistemi Çökmesi": """
Hastanenin bilgi yönetim sistemi aniden çalışmayı durdurmuştur. Hasta kayıtları,
laboratuvar sonuçları, randevular ve idari işlemler aksamaktadır.
Öğrenci hastane yöneticisidir.
""",
    "Sosyal Medya Krizi": """
Bir hasta yakınının sosyal medyada yaptığı paylaşım hızla yayılmıştır.
Hastane ihmal iddialarıyla karşı karşıyadır. Medya kuruluşları açıklama beklemektedir.
Öğrenci hastane yöneticisidir.
"""
}

# -------------------- OTURUM VERİLERİ --------------------
def fresh_issues():
    return []

def fresh_resources():
    return {
        "personel": "Başlangıç durumu henüz belirlenmedi",
        "yatak": "Başlangıç durumu henüz belirlenmedi",
        "ekipman": "Başlangıç durumu henüz belirlenmedi",
        "sarf_malzeme": "Başlangıç durumu henüz belirlenmedi",
        "not": "Kaynak bilgileri yalnızca simülasyonda açıkça bildirilen gelişmelerle güncellenir."
    }

DEFAULTS = {
    "started": False,
    "evaluated": False,
    "scenario": None,
    "messages": [],
    "report": None,
    "student_name": "",
    "student_department": "Sağlık Yönetimi",
    "start_time": None,
    "decision_count": 0,
    "decision_history": [],
    "issues": fresh_issues(),
    "resources": fresh_resources(),
    "last_error": None,import streamlit as st
from google import genai
from datetime import datetime
import json
import re
import time

# =========================================================
# APIKRIZ 2.1 - YAPILANDIRILMIŞ KRİZ HAFIZASI
# =========================================================

st.set_page_config(
    page_title="APIkriz | Akıllı Kriz Yönetimi",
    page_icon="🏥",
    layout="wide"
)

st.markdown("""
<style>
.stApp { background-color: #F3F7FA; }
header { background-color: transparent; }
.main-title { color: #12345A; font-size: 43px; font-weight: 850; }
.subtitle { color: #238B9E; font-size: 17px; }
.card { background: white; padding: 22px; border-radius: 14px;
        border-left: 5px solid #238B9E; margin-bottom: 15px; }
div.stButton > button { border-radius: 9px; font-weight: 650; min-height: 42px; }
h1, h2, h3 { color: #12345A !important; }
</style>
""", unsafe_allow_html=True)

# -------------------- GEMINI --------------------
try:
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
except Exception:
    client = None

# Mevcut projedeki model adı korundu. Model hatası alınırsa
# Google AI Studio'da hesabın erişebildiği model adı kontrol edilmelidir.
MODEL = "gemini-3.8-flash"

# -------------------- SENARYOLAR --------------------
SCENARIOS = {
    "Acil Servis Yoğunluğu": """
Bir şehir hastanesinin acil servisinde beklenmedik hasta yoğunluğu oluşmuştur.
Personel yetersizliği, uzayan bekleme süreleri, hasta yakını şikayetleri ve
kaynak yetersizliği krizin temel unsurlarıdır. Öğrenci hastane yöneticisidir.
""",
    "Deprem ve Afet Yönetimi": """
Şehirde meydana gelen büyük bir deprem sonrasında hastaneye çok sayıda yaralı
başvurmaktadır. Yatak kapasitesi, ameliyathane, personel, kan ve lojistik
kaynakları yetersiz kalmaktadır. Öğrenci hastane yöneticisidir.
""",
    "Personel Yetersizliği": """
Hastanede beklenmedik personel eksikliği yaşanmaktadır. Vardiya planları
bozulmuş, bazı kliniklerde hizmet sürekliliği tehlikeye girmiştir.
Öğrenci hastane yöneticisidir.
""",
    "Bilgi Sistemi Çökmesi": """
Hastanenin bilgi yönetim sistemi aniden çalışmayı durdurmuştur. Hasta kayıtları,
laboratuvar sonuçları, randevular ve idari işlemler aksamaktadır.
Öğrenci hastane yöneticisidir.
""",
    "Sosyal Medya Krizi": """
Bir hasta yakınının sosyal medyada yaptığı paylaşım hızla yayılmıştır.
Hastane ihmal iddialarıyla karşı karşıyadır. Medya kuruluşları açıklama beklemektedir.
Öğrenci hastane yöneticisidir.
"""
}

# -------------------- OTURUM VERİLERİ --------------------
def fresh_issues():
    return []

def fresh_resources():
    return {
        "personel": "Başlangıç durumu henüz belirlenmedi",
        "yatak": "Başlangıç durumu henüz belirlenmedi",
        "ekipman": "Başlangıç durumu henüz belirlenmedi",
        "sarf_malzeme": "Başlangıç durumu henüz belirlenmedi",
        "not": "Kaynak bilgileri yalnızca simülasyonda açıkça bildirilen gelişmelerle güncellenir."
    }

DEFAULTS = {
    "started": False,
    "evaluated": False,
    "scenario": None,
    "messages": [],
    "report": None,
    "student_name": "",
    "student_department": "Sağlık Yönetimi",
    "start_time": None,
    "decision_count": 0,
    "decision_history": [],
    "issues": fresh_issues(),
    "resources": fresh_resources(),
    "last_error": None, 
