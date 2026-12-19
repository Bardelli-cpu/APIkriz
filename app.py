import streamlit as st
from google import genai
from datetime import datetime

# --------------------------------
# APIKRIZ - YENI SURUM
# --------------------------------

st.set_page_config(
    page_title="APIkriz | Dijital Kriz Simülasyonu",
    page_icon="🏥",
    layout="wide"
)

# TASARIM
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
    font-size: 42px;
    font-weight: 800;
}

.subtitle {
    color: #238B9E;
    font-size: 17px;
}

.card {
    background-color: white;
    padding: 22px;
    border-radius: 12px;
    border-left: 5px solid #238B9E;
    margin-bottom: 15px;
}

div.stButton > button {
    border-radius: 8px;
    font-weight: 600;
}

h1, h2, h3 {
    color: #12345A !important;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------
# YAPAY ZEKA BAGLANTISI
# --------------------------------

try:
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )
except Exception:
    client = None

MODEL = "gemini-3.8-flash"


# --------------------------------
# KRIZ SENARYOLARI
# --------------------------------

scenarios = {

    "Acil Servis Yoğunluğu": """
Bir şehir hastanesinin acil servisinde hasta
yoğunluğu beklenmedik şekilde artmıştır.

Bekleme süreleri uzamış, personel yetersizliği
yaşanmış ve hasta yakınlarından şikayetler
gelmeye başlamıştır.

Öğrencinin görevi hastane yöneticisi olarak
kriz yönetimini sağlamaktır.
""",

    "Deprem ve Afet Yönetimi": """
Şehirde meydana gelen deprem sonrasında
hastaneye çok sayıda yaralı başvurmuştur.

Personel, yatak, ameliyathane ve lojistik
kaynaklarının yönetilmesi gerekmektedir.
""",

    "Personel Yetersizliği": """
Hastanede beklenmedik personel eksikliği
yaşanmaktadır.

Vardiya planlaması bozulmuş, bazı birimlerde
hizmet aksaması meydana gelmiştir.
""",

    "Bilgi Sistemi Çökmesi": """
Hastanenin bilgi yönetim sistemi aniden
çalışmayı durdurmuştur.

Hasta kayıtları, randevular ve idari işlemler
aksamaktadır.
""",

    "Sosyal Medya Krizi": """
Bir hasta yakınının sosyal medyada yaptığı
paylaşım hızla yayılmıştır.

Hastane yönetimi ihmal iddialarıyla
karşı karşıyadır.
"""
}


# --------------------------------
# OTURUM DEGISKENLERI
# --------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "started" not in st.session_state:
    st.session_state.started = False

if "evaluated" not in st.session_state:
    st.session_state.evaluated = False

if "scenario" not in st.session_state:
    st.session_state.scenario = "Acil Servis Yoğunluğu"

if "start_time" not in st.session_state:
    st.session_state.start_time = None

if "report" not in st.session_state:
    st.session_state.report = None


# --------------------------------
# BASLIK
# --------------------------------

st.markdown(
    '<div class="main-title">APIkriz</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Yapay Zekâ Destekli Dijital Sağlık '
    'Kriz Yönetimi Simülasyonu'
    '</div>',
    unsafe_allow_html=True
)

st.divider()

st.info(
    "Gerçek krizlere girmeden karar verme, "
    "liderlik ve kriz yönetimi becerilerinizi geliştirin."
)


# --------------------------------
# YAN PANEL
# --------------------------------

with st.sidebar:

    st.header("🏥 APIkriz Paneli")

    st.write("Eğitim ve Simülasyon Merkezi")

    selected = st.selectbox(
        "Kriz Senaryosu Seçiniz",
        list(scenarios.keys())
    )

    st.write("---")

    st.subheader("Eğitim Modülleri")

    st.write("• Kriz Yönetimi")
    st.write("• Karar Verme")
    st.write("• Liderlik")
    st.write("• İletişim")
    st.write("• İnsan Kaynakları")
    st.write("• Kaynak Yönetimi")

    st.write("---")

    st.caption("APIkriz | 2026")


# --------------------------------
# ANA PANEL
# --------------------------------

st.subheader("Kriz Simülasyon Merkezi")

col1, col2 = st.columns(2)

with col1:
    st.metric(
        "Simülasyon Durumu",
        "Aktif" if st.session_state.started
        else "Başlatılmadı"
    )

with col2:
    st.metric(
        "Kriz Senaryosu",
        "Seçildi" if selected else "Bekleniyor"
    )

st.markdown(
    '<div class="card">'
    '<b>Simülasyon Hakkında</b><br>'
    'Seçtiğiniz senaryoda hastane yöneticisi '
    'olarak görev yapacaksınız. Yapay zekâ '
    'kriz koordinatörü rolünü üstlenecek ve '
    'kararlarınızın sonuçlarına göre yeni '
    'gelişmeler oluşturacaktır.'
    '</div>',
    unsafe_allow_html=True
)

st.warning(scenarios[selected])


# --------------------------------
# SIMULASYON BASLATMA
# --------------------------------

if not st.session_state.started:

    if st.button(
        "Simülasyonu Başlat",
        type="primary",
        use_container_width=True
    ):

        st.session_state.started = True
        st.session_state.evaluated = False
        st.session_state.scenario = selected
        st.session_state.start_time = datetime.now()
        st.session_state.report = None

        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Merhaba! Ben APIkriz yapay zekâ "
                    "kriz koordinatörüyüm. "
                    "Siz hastane yöneticisisiniz. "
                    "Seçtiğiniz senaryoda kriz yönetimini "
                    "birlikte yürüteceğiz. "
                    "İlk yönetim kararınız nedir?"
                )
            }
        ]

        st.rerun()


# --------------------------------
# YAPAY ZEKA SOHBETI
# --------------------------------

if st.session_state.started:

    st.success("Simülasyonunuz devam ediyor.")

    if st.session_state.evaluated:

        st.info("Bu simülasyon tamamlandı.")

    else:

        for message in st.session_state.messages:

            with st.chat_message(message["role"]):
                st.write(message["content"])

        user_input = st.chat_input(
            "Yönetim kararınızı buraya yazın..."
        )

        if user_input:

            st.session_state.messages.append({
                "role": "user",
                "content": user_input
            })

            history = ""

            for message in st.session_state.messages:

                role = (
                    "HASTANE YONETICISI"
                    if message["role"] == "user"
                    else "KRIZ KOORDINATORU"
                )

                history += (
                    f"\n{role}: {message['content']}\n"
                )

            system_prompt = f"""
Sen APIkriz eğitim platformunun yapay zekâ
destekli kriz koordinatörüsün.

ÖĞRENCİNİN ROLÜ:
Hastane yöneticisi.

SENİN ROLÜN:
Kriz koordinatörü.

SENARYO:
{scenarios[st.session_state.scenario]}

GÖREVLERİN:

1. Öğrenciyle Türkçe konuş.
2. Gerçekçi kriz ortamları oluştur.
3. Öğrencinin kararlarına göre gelişmeler üret.
4. Yeni sorunlar ve beklenmedik olaylar oluştur.
5. Kararların olumlu ve olumsuz sonuçlarını açıkla.
6. Öğrencinin liderlik, iletişim, karar verme,
   kaynak yönetimi ve koordinasyon becerilerini
   gözlemle.
7. Öğrencinin her kararını otomatik olarak
   başarılı kabul etme.
8. Hatalı kararları gerekçeleriyle açıkla.
9. Öğrenciye düşünmesini sağlayacak sorular sor.
10. Klinik tedavi talimatı verme.
11. Gerçek hastane prosedürleri bilinmiyorsa
    kesin kurumsal talimatlar verme.
12. Senaryodaki verilerin kurgusal eğitim
    verileri olduğunu unutma.

Öğrencinin kararları:
{history}

Şimdi kriz koordinatörü olarak cevap ver.
"""

            if client is None:

                st.error(
                    "Yapay zekâ bağlantısı kurulamadı. "
                    "Streamlit Secrets ayarlarını kontrol edin."
                )

            else:

                try:

                    with st.spinner(
                        "APIkriz yapay zekâ yanıt hazırlıyor..."
                    ):

                        response = client.models.generate_content(
                            model=MODEL,
                            contents=system_prompt
                        )

                        answer = response.text

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                    st.rerun()

                except Exception as e:

                    st.error(
                        f"Yapay zekâ yanıt oluşturamadı: {e}"
                    )


# --------------------------------
# PERFORMANS DEGERLENDIRME
# --------------------------------

if st.session_state.started:

    st.divider()

    st.subheader("Öğrenci Performans Değerlendirmesi")

    st.write(
        "Simülasyonu tamamladığınızda kararlarınız "
        "yapay zekâ tarafından analiz edilecektir."
    )

    student_count = sum(
        1 for m in st.session_state.messages
        if m["role"] == "user"
    )

    st.write(
        f"Verilen yönetim kararı sayısı: {student_count}"
    )

    if not st.session_state.evaluated:

        if st.button(
            "Simülasyonu Bitir ve Değerlendir",
            type="primary",
            use_container_width=True
        ):

            if student_count < 2:

                st.warning(
                    "Değerlendirme için en az iki "
                    "yönetim kararı vermelisiniz."
                )

            elif client is None:

                st.error("Yapay zekâ bağlantısı bulunamadı.")

            else:

                conversation = "\n".join(
                    [
                        f"{m['role']}: {m['content']}"
                        for m in st.session_state.messages
                    ]
                )

                evaluation_prompt = f"""
Sen sağlık yönetimi alanında uzman
bir eğitim değerlendiricisisin.

Aşağıdaki öğrencinin kriz simülasyonunu değerlendir.

SENARYO:
{st.session_state.scenario}

ÖĞRENCİ KONUŞMALARI:
{conversation}

DEĞERLENDİRME KRİTERLERİ:

1. Kriz yönetimi: %25
2. Karar verme: %20
3. Liderlik: %15
4. İnsan kaynakları yönetimi: %15
5. İletişim: %10
6. Kaynak yönetimi: %15

HER KRİTER İÇİN:

- 100 üzerinden puan ver.
- Puanın gerekçesini açıkla.
- Başarılı davranışları belirt.
- Eksik davranışları belirt.

GENEL BAŞARI PUANINI,
belirtilen ağırlıklara göre hesapla.

SONUÇ RAPORU ŞU BAŞLIKLARI İÇERSİN:

1. Genel Başarı Puanı
2. Yetkinlik Puanları
3. Öğrencinin Güçlü Yönleri
4. Geliştirilmesi Gereken Yönler
5. Kritik Karar Hataları
6. Alternatif Yönetim Önerileri
7. Eğitmen Değerlendirmesi

Değerlendirmeyi Türkçe yap.

Öğrencinin vermediği kararları vermiş gibi
değerlendirme. Klinik sonuçları öğrencinin
kişisel başarısı olarak kabul etme.

Bu rapor eğitim amaçlıdır.
"""

                try:

                    with st.spinner(
                        "Performans raporunuz hazırlanıyor..."
                    ):

                        result = client.models.generate_content(
                            model=MODEL,
                            contents=evaluation_prompt
                        )

                    st.session_state.report = result.text
                    st.session_state.evaluated = True

                    st.rerun()

                except Exception as e:

                    st.error(
                        f"Rapor oluşturulamadı: {e}"
                    )


# --------------------------------
# RAPOR EKRANI
# --------------------------------

if st.session_state.report:

    st.divider()

    st.header("📊 Öğrenci Performans Raporu")

    st.success(
        "Simülasyon başarıyla tamamlandı. "
        "Değerlendirme raporunuz hazır."
    )

    st.markdown(st.session_state.report)

    st.download_button(
        label="Performans Raporunu İndir",
        data=st.session_state.report,
        file_name="APIkriz_Performans_Raporu.txt",
        mime="text/plain",
        use_container_width=True
    )

    st.info(
        "Bu değerlendirme yapay zekâ tarafından "
        "oluşturulmuş eğitim amaçlı bir rapordur."
    )


# --------------------------------
# YENI SIMULASYON
# --------------------------------

if st.session_state.started:

    st.divider()

    if st.button("Yeni Simülasyon Başlat"):

        st.session_state.started = False
        st.session_state.evaluated = False
        st.session_state.messages = []
        st.session_state.report = None
        st.session_state.start_time = None

        st.rerun()


# --------------------------------
# ALT BILGI
# --------------------------------

st.divider()

st.caption(
    "APIkriz © 2026 | Yapay Zekâ Destekli "
    "Dijital Sağlık Kriz Yönetimi Platformu"
)

st.caption(
    "Platform eğitim ve simülasyon amacıyla "
    "tasarlanmıştır. Gerçek klinik kararların "
    "yerini almaz."
)
