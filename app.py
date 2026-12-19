import streamlit as st
from google import genai
from datetime import datetime
import json
import re

# ==========================================
# APIKRIZ 2.0
# YAPAY ZEKA DESTEKLI KRIZ YONETIM PLATFORMU
# ==========================================

st.set_page_config(
    page_title="APIkriz | Akıllı Kriz Yönetimi",
    page_icon="🏥",
    layout="wide"
)

# ==========================================
# TASARIM
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #F3F7FA;
}

header {
    background-color: transparent;
}

.main-title {
    color: #12345A;
    font-size: 43px;
    font-weight: 850;
}

.subtitle {
    color: #238B9E;
    font-size: 17px;
}

.card {
    background: white;
    padding: 22px;
    border-radius: 14px;
    border-left: 5px solid #238B9E;
    margin-bottom: 15px;
}

div.stButton > button {
    border-radius: 9px;
    font-weight: 650;
    min-height: 42px;
}

.metric-card {
    background: white;
    padding: 18px;
    border-radius: 12px;
}

h1, h2, h3 {
    color: #12345A !important;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# YAPAY ZEKA BAGLANTISI
# ==========================================

try:
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )
except Exception:
    client = None

MODEL = "gemini-3.8-flash"


# ==========================================
# KRIZ SENARYOLARI
# ==========================================

SCENARIOS = {

    "Acil Servis Yoğunluğu": """
Bir şehir hastanesinin acil servisinde
beklenmedik hasta yoğunluğu oluşmuştur.

Personel yetersizliği, uzayan bekleme süreleri,
hasta yakını şikayetleri ve kaynak yetersizliği
krizin temel unsurlarıdır.

Öğrenci hastane yöneticisidir.
""",

    "Deprem ve Afet Yönetimi": """
Şehirde meydana gelen büyük bir deprem
sonrasında hastaneye çok sayıda yaralı
başvurmaktadır.

Yatak kapasitesi, ameliyathane, personel,
kan ve lojistik kaynakları yetersiz kalmaktadır.

Öğrenci hastane yöneticisidir.
""",

    "Personel Yetersizliği": """
Hastanede beklenmedik personel eksikliği
yaşanmaktadır.

Vardiya planları bozulmuş, bazı kliniklerde
hizmet sürekliliği tehlikeye girmiştir.

Öğrenci hastane yöneticisidir.
""",

    "Bilgi Sistemi Çökmesi": """
Hastanenin bilgi yönetim sistemi aniden
çalışmayı durdurmuştur.

Hasta kayıtları, laboratuvar sonuçları,
randevular ve idari işlemler aksamaktadır.

Öğrenci hastane yöneticisidir.
""",

    "Sosyal Medya Krizi": """
Bir hasta yakınının sosyal medyada yaptığı
paylaşım hızla yayılmıştır.

Hastane ihmal iddialarıyla karşı karşıyadır.
Medya kuruluşları açıklama beklemektedir.

Öğrenci hastane yöneticisidir.
"""
}


# ==========================================
# OTURUM DEGISKENLERI
# ==========================================

defaults = {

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
    "last_error": None

}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# YARDIMCI FONKSIYONLAR
# ==========================================

def get_decisions():

    return [
        m["content"]
        for m in st.session_state.messages
        if m["role"] == "user"
    ]


def build_history():

    history = ""

    for message in st.session_state.messages:

        role = (
            "HASTANE YONETICISI"
            if message["role"] == "user"
            else "KRIZ KOORDINATORU"
        )

        history += (
            f"\n{role}:\n"
            f"{message['content']}\n"
        )

    return history


def reset_simulation():

    st.session_state.started = False
    st.session_state.evaluated = False
    st.session_state.scenario = None
    st.session_state.messages = []
    st.session_state.report = None
    st.session_state.start_time = None
    st.session_state.decision_count = 0
    st.session_state.decision_history = []
    st.session_state.last_error = None


def ask_ai(prompt):

    if client is None:

        raise RuntimeError(
            "Gemini bağlantısı kurulamadı. "
            "GEMINI_API_KEY ayarını kontrol edin."
        )

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    if not response.text:
        raise RuntimeError("Yapay zekâ boş yanıt döndürdü.")

    return response.text


# ==========================================
# BASLIK
# ==========================================

st.markdown(
    '<div class="main-title">🏥 APIkriz</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Akıllı Yapay Zekâ Destekli Dijital '
    'Sağlık Kriz Yönetimi Platformu'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# YAN PANEL
# ==========================================

with st.sidebar:

    st.header("🏥 APIkriz Paneli")

    st.caption("Eğitim ve Simülasyon Merkezi")

    st.divider()

    st.subheader("Öğrenci Profili")

    if not st.session_state.started:

        student_name = st.text_input(
            "Ad Soyad",
            value=st.session_state.student_name
        )

        student_department = st.selectbox(
            "Bölüm",
            [
                "Sağlık Yönetimi",
                "Hemşirelik",
                "Tıp",
                "İnsan Kaynakları Yönetimi",
                "Diğer"
            ],
            index=0
        )

        st.session_state.student_name = student_name
        st.session_state.student_department = student_department

    else:

        st.write(
            st.session_state.student_name or "Öğrenci"
        )

        st.caption(
            st.session_state.student_department
        )

    st.divider()

    st.subheader("Kriz Senaryoları")

    selected = st.selectbox(
        "Senaryo Seçiniz",
        list(SCENARIOS.keys()),
        disabled=st.session_state.started
    )

    st.divider()

    st.subheader("Eğitim Modülleri")

    modules = [
        "Kriz Yönetimi",
        "Stratejik Karar Verme",
        "Liderlik",
        "Kurumsal İletişim",
        "İnsan Kaynakları",
        "Kaynak Yönetimi"
    ]

    for module in modules:
        st.write("• " + module)

    st.divider()

    st.caption("APIkriz | 2026")


# ==========================================
# ANA PANEL
# ==========================================

st.header("Kriz Simülasyon Merkezi")

col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "Simülasyon Durumu",
        "Aktif" if st.session_state.started
        else "Hazır"
    )

with col2:

    st.metric(
        "Verilen Kararlar",
        st.session_state.decision_count
    )

with col3:

    st.metric(
        "Kriz Senaryosu",
        st.session_state.scenario
        if st.session_state.scenario
        else selected
    )


st.markdown("""
<div class="card">

<b>APIkriz Akıllı Simülasyon Motoru</b>

Bu platformda hastane yöneticisi rolünü
üstlenecek, gerçekçi kriz senaryolarında
stratejik kararlar vereceksiniz.

Yapay zekâ kararlarınızı analiz edecek,
sahadaki gelişmeleri değiştirecek ve
yönetim performansınızı değerlendirecektir.

</div>
""", unsafe_allow_html=True)


# ==========================================
# SIMULASYON BASLATMA
# ==========================================

if not st.session_state.started:

    st.subheader("Yeni Eğitim Simülasyonu")

    st.warning(SCENARIOS[selected])

    if st.button(
        "🚀 Simülasyonu Başlat",
        type="primary",
        use_container_width=True
    ):

        if not st.session_state.student_name.strip():

            st.warning(
                "Lütfen öğrenci adını giriniz."
            )

        elif client is None:

            st.error(
                "Yapay zekâ bağlantısı bulunamadı. "
                "GEMINI_API_KEY ayarını kontrol edin."
            )

        else:

            st.session_state.started = True
            st.session_state.evaluated = False
            st.session_state.scenario = selected
            st.session_state.start_time = datetime.now()
            st.session_state.decision_count = 0
            st.session_state.decision_history = []
            st.session_state.report = None

            opening = f"""
Sayın {st.session_state.student_name},

APIkriz dijital kriz yönetimi simülasyonuna
hoş geldiniz.

Bugün hastane yöneticisi olarak görev yapacaksınız.

Seçtiğiniz senaryo:

{SCENARIOS[selected]}

Kriz koordinatörünüz olarak size ilk gelişmeleri
aktaracağım.

Kararlarınızın sonuçları gerçekçi biçimde
simüle edilecek.

İlk yönetim kararınızı bekliyorum.
"""

            st.session_state.messages = [
                {
                    "role": "assistant",
                    "content": opening
                }
            ]

            st.rerun()


# ==========================================
# AKILLI KRIZ MOTORU
# ==========================================

if st.session_state.started:

    st.divider()

    st.subheader("📡 Canlı Kriz Koordinasyon Merkezi")

    st.success(
        "Simülasyon aktif. Kriz koordinatörü bağlantıda."
    )

    decisions = get_decisions()

    st.progress(
        min(len(decisions) / 8, 1.0),
        text=f"Karar aşaması: {len(decisions)} / 8"
    )

    st.caption(
        "Sekiz karar aşaması önerilen eğitim hedefidir; "
        "simülasyon daha erken tamamlanabilir."
    )

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])


    # ======================================
    # KARAR GONDERME
    # ======================================

    if not st.session_state.evaluated:

        user_input = st.chat_input(
            "Yönetim kararınızı ve operasyonel talimatlarınızı yazın..."
        )

        if user_input:

            if len(user_input.strip()) < 10:

                st.warning(
                    "Lütfen kararınızı daha ayrıntılı açıklayın."
                )

            else:

                st.session_state.messages.append({
                    "role": "user",
                    "content": user_input
                })

                st.session_state.decision_count += 1

                history = build_history()

                system_prompt = f"""

SEN APIKRIZ PLATFORMUNUN GELISMIS
YAPAY ZEKA KRIZ KOORDINATORUSUN.

ÖĞRENCİ:
{st.session_state.student_name}

BÖLÜM:
{st.session_state.student_department}

SENARYO:
{SCENARIOS[st.session_state.scenario]}

GÖREVİN:

Öğrencinin verdiği yönetim kararlarına göre
dinamik bir sağlık kurumu kriz simülasyonu yürütmek.

EN ÖNEMLİ KURAL:

Öğrencinin önceki kararlarını mutlaka hatırla.
Aynı kararları tekrar tekrar önermesini teşvik etme.

ÖĞRENCİ KARARLARININ GEÇMİŞİ:

{history}

ADAPTİF KRİZ MOTORU:

1. Her kararı ayrı ayrı analiz et.

2. Kararın uygulanabilirliğini değerlendir.

3. Önceki kararlarla tutarlılığını kontrol et.

4. Daha önce çözülmüş sorunları sebepsiz yere
   tekrar ortaya çıkarma.

5. Uygulanmayan kararları uygulanmış kabul etme.

6. Öğrencinin verdiği kararların sonuçlarını üret.

7. Başarılı kararların olumlu sonuçlarını göster.

8. Eksik kararların doğurabileceği riskleri göster.

9. Öğrenci aynı hatayı tekrarlıyorsa bunu açıkça belirt.

10. Her aşamada yeni ve gerçekçi gelişmeler oluştur.

11. Kaynakların sınırlı olduğunu unutma.

12. Gerektiğinde personel, bütçe, zaman ve
    kapasite kısıtlarını simülasyona dahil et.

13. Her yanıtında yeni bir karar problemi oluştur.

14. Öğrencinin tüm kararlarını otomatik olarak
    başarılı kabul etme.

15. Gerçek tıbbi tedavi talimatları verme.
    Klinik uygulamaları yetkili sağlık personeline bırak.

YANIT FORMATI:

- Kararınızın değerlendirilmesi
- Sahadaki olumlu ve olumsuz sonuçlar
- Yeni gelişmeler
- Ortaya çıkan riskler
- Çözülmesi gereken sorunlar
- Yeni yönetim kararınız

ÜSLUP:

Profesyonel bir hastane kriz koordinatörü gibi konuş.

Öğrenciye Sayın Yöneticim şeklinde hitap et.

Gerçekçi, ciddi ve kurumsal bir dil kullan.

Senaryo eğitim amaçlı kurgusaldır.

Şimdi son kararını değerlendir ve
simülasyonu devam ettir.
"""

                try:

                    with st.spinner(
                        "Kriz koordinatörü kararınızı analiz ediyor..."
                    ):

                        answer = ask_ai(system_prompt)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                    st.session_state.decision_history.append({
                        "decision": user_input,
                        "response": answer,
                        "time": datetime.now().strftime("%H:%M")
                    })

                    st.rerun()

                except Exception as e:

                    st.session_state.messages.pop()

                    st.session_state.decision_count -= 1

                    st.error(
                        f"Yanıt oluşturulamadı: {e}"
                    )


# ==========================================
# KARAR GECMISI
# ==========================================

if st.session_state.started:

    with st.expander("📋 Yönetim Kararları Geçmişi"):

        if st.session_state.decision_history:

            for index, item in enumerate(
                st.session_state.decision_history,
                start=1
            ):

                st.markdown(
                    f"**Karar {index} - {item['time']}**"
                )

                st.write(item["decision"])

                st.divider()

        else:

            st.info(
                "Henüz yönetim kararı verilmedi."
            )


# ==========================================
# PERFORMANS DEGERLENDIRME
# ==========================================

if st.session_state.started:

    st.divider()

    st.subheader("🎓 Öğrenci Performans Değerlendirmesi")

    st.write(
        "Simülasyon tamamlandığında yapay zekâ "
        "kararlarınızı altı yetkinlik alanında analiz edecektir."
    )

    criteria = [
        "Kriz Yönetimi",
        "Karar Verme",
        "Liderlik",
        "İnsan Kaynakları Yönetimi",
        "Kurumsal İletişim",
        "Kaynak Yönetimi"
    ]

    weights = [25, 20, 15, 15, 10, 15]

    for criterion, weight in zip(criteria, weights):

        st.write(
            f"• {criterion}: %{weight}"
        )

    st.divider()

    if not st.session_state.evaluated:

        if st.button(
            "🏆 Simülasyonu Bitir ve Değerlendir",
            type="primary",
            use_container_width=True
        ):

            decisions = get_decisions()

            if len(decisions) < 2:

                st.warning(
                    "Değerlendirme için en az iki "
                    "yönetim kararı vermelisiniz."
                )

            elif client is None:

                st.error(
                    "Yapay zekâ bağlantısı bulunamadı."
                )

            else:

                conversation = build_history()

                evaluation_prompt = f"""

Sen sağlık yönetimi ve kriz yönetimi
alanında uzman bir akademik değerlendiricisin.

ÖĞRENCİ:
{st.session_state.student_name}

BÖLÜM:
{st.session_state.student_department}

SENARYO:
{st.session_state.scenario}

ÖĞRENCİNİN TÜM KARARLARI:
{conversation}

ÖĞRENCİYİ AŞAĞIDAKİ ALTI YETKİNLİK
ALANINDA DEĞERLENDİR:

1. Kriz Yönetimi: %25
2. Karar Verme: %20
3. Liderlik: %15
4. İnsan Kaynakları Yönetimi: %15
5. Kurumsal İletişim: %10
6. Kaynak Yönetimi: %15

HER ALANA 100 ÜZERİNDEN PUAN VER.

PUANLARI ÖĞRENCİNİN GERÇEKTEN VERDİĞİ
KARARLARA DAYANDIR.

AĞIRLIKLI ORTALAMAYI HESAPLA.

RAPOR BAŞLIKLARI:

# APIKRIZ ÖĞRENCİ BAŞARI KARNESİ

## 1. Öğrenci Bilgileri

## 2. Genel Başarı Puanı

## 3. Altı Yetkinlik Alanında Puanlama

Her yetkinlik için:
- Puan
- Başarı gerekçesi
- Güçlü yönler
- Eksiklikler

## 4. Stratejik Yönetim Becerileri

## 5. Kritik Karar Hataları

## 6. Kriz Yönetiminde Başarılı Davranışlar

## 7. Geliştirilmesi Gereken Yetkinlikler

## 8. Alternatif Yönetim Önerileri

## 9. Akademik Eğitmen Görüşü

## 10. Genel Sonuç

ÖNEMLİ:

Öğrencinin vermediği kararları vermiş gibi
değerlendirme.

Kurgusal klinik sonuçları doğrudan öğrencinin
kişisel başarısı olarak değerlendirme.

Puanlamada tutarlı ve objektif ol.

Türkçe yaz.

Bu rapor eğitim amaçlıdır.
"""

                try:

                    with st.spinner(
                        "Başarı karneniz hazırlanıyor..."
                    ):

                        report = ask_ai(evaluation_prompt)

                    st.session_state.report = report

                    st.session_state.evaluated = True

                    st.rerun()

                except Exception as e:

                    st.error(
                        f"Değerlendirme oluşturulamadı: {e}"
                    )


# ==========================================
# BASARI KARNESI
# ==========================================

if st.session_state.report:

    st.divider()

    st.header("🏆 APIkriz Öğrenci Başarı Karnesi")

    st.success(
        "Simülasyon tamamlandı. "
        "Performans raporunuz hazır."
    )

    st.markdown(
        st.session_state.report
    )

    st.download_button(
        label="📥 Başarı Karnesini İndir",
        data=st.session_state.report,
        file_name="APIkriz_Basari_Karnesi.md",
        mime="text/markdown",
        use_container_width=True
    )


# ==========================================
# YENI SIMULASYON
# ==========================================

if st.session_state.started:

    st.divider()

    if st.button(
        "🔄 Yeni Simülasyon Başlat",
        use_container_width=True
    ):

        reset_simulation()

        st.rerun()


# ==========================================
# ALT BILGI
# ==========================================

st.divider()

st.caption(
    "APIkriz © 2026 | Akıllı Dijital "
    "Sağlık Kriz Yönetimi Platformu"
)

st.caption(
    "Eğitim ve simülasyon amaçlıdır. "
    "Gerçek klinik kararların yerini almaz."
) 
