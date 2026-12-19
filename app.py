import streamlit as st
from google import genai

# SAYFA AYARLARI
st.set_page_config(
    page_title="APIkriz",
    page_icon="🏥",
    layout="wide"
)

# TASARIM
st.markdown("""
<style>
.stApp {
    background-color: #F2F6FA;
}
.main-title {
    color: #12345A;
    font-size: 45px;
    font-weight: bold;
}
.subtitle {
    color: #238B9E;
    font-size: 19px;
}
</style>
""", unsafe_allow_html=True)

# API BAĞLANTISI
try:
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )
except Exception:
    client = None

# SENARYOLAR
scenarios = {
    "Acil Servis Yoğunluğu": """
Bir şehir hastanesinin acil servisinde yoğunluk
beklenmedik şekilde artmıştır.

Bekleme süreleri uzamış, personel yetersizliği
yaşanmaya başlamış ve hasta yakınlarından
şikayetler gelmektedir.
""",

    "Personel Yetersizliği": """
Hastanenizde beklenmedik personel eksikliği
yaşanmaktadır.

Bazı birimlerde iş yükü artmış, vardiya
planlamasında aksaklıklar oluşmuştur.
""",

    "Bilgi Sistemi Çökmesi": """
Hastanenin bilgi yönetim sistemi aniden
çalışmayı durdurmuştur.

Randevu, kayıt ve idari işlemlerde aksamalar
yaşanmaktadır.
""",

    "Deprem ve Afet Yönetimi": """
Bölgenizde meydana gelen deprem sonrasında
hastaneye yönelik başvurular artmıştır.

Hastane yönetiminin koordinasyon,
personel ve kaynak yönetimini sağlaması
gerekmektedir.
""",

    "Sosyal Medya Krizi": """
Hastaneniz hakkında sosyal medyada
olumsuz bir paylaşım hızla yayılmaktadır.

Hasta yakınları açıklama beklemekte,
kurumun itibarı zarar görme riski taşımaktadır.
"""
}

# BAŞLIK
st.markdown(
    '<div class="main-title">APIkriz</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Yapay Zekâ Destekli Dijital Sağlık '
    'Kriz Yönetimi Simülasyonu</div>',
    unsafe_allow_html=True
)

st.divider()

st.info(
    "Gerçek krize girmeden kriz yönetimini öğren!"
)

# YAN MENÜ
with st.sidebar:
    st.header("APIkriz Paneli")

    st.write("Hoş geldiniz!")

    scenario = st.selectbox(
        "Kriz Senaryosu Seçiniz",
        list(scenarios.keys())
    )

    st.write("---")

    st.write("Eğitim Modülü")
    st.write("• Kriz Yönetimi")
    st.write("• Karar Verme")
    st.write("• Liderlik")
    st.write("• İletişim")
    st.write("• Kaynak Yönetimi")

    if st.button("Yeni Simülasyon Başlat"):
        st.session_state.messages = []
        st.session_state.started = True
        st.session_state.current_scenario = scenario
        st.rerun()

# OTURUM BAŞLANGICI
if "messages" not in st.session_state:
    st.session_state.messages = []

if "started" not in st.session_state:
    st.session_state.started = False

if "current_scenario" not in st.session_state:
    st.session_state.current_scenario = scenario

# SENARYO EKRANI
st.subheader("Kriz Simülasyon Merkezi")

st.write(
    "Seçtiğiniz senaryoda hastane yöneticisi olarak "
    "krizi yönetmeniz beklenmektedir."
)

st.warning(
    scenarios[scenario]
)

if not st.session_state.started:
    if st.button("Simülasyonu Başlat", type="primary"):
        st.session_state.started = True
        st.session_state.current_scenario = scenario

        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Merhaba. Ben APIkriz yapay zekâ "
                    "kriz koordinatörüyüm. "
                    "Bugün hastane yönetiminde önemli "
                    "bir krizle karşı karşıyayız. "
                    "Siz hastane yöneticisisiniz. "
                    "İlk olarak nasıl hareket etmek "
                    "istersiniz?"
                )
            }
        ]
        st.rerun()

# YAPAY ZEKÂ SİMÜLASYONU
if st.session_state.started:

    st.success("Simülasyon aktif!")

    if client is None:
        st.error(
            "Yapay zekâ bağlantısı kurulamadı. "
            "API anahtarınızı kontrol edin."
        )
    else:

        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.write(message["content"])

        user_input = st.chat_input(
            "Kararınızı yazın..."
        )

        if user_input:

            st.session_state.messages.append({
                "role": "user",
                "content": user_input
            })

            history = ""

            for message in st.session_state.messages:
                role = (
                    "ÖĞRENCİ"
                    if message["role"] == "user"
                    else "KRİZ KOORDİNATÖRÜ"
                )

                history += (
                    f"\n{role}: {message['content']}\n"
                )

            system_prompt = f"""
Sen APIkriz adlı eğitim platformunun
yapay zekâ destekli kriz koordinatörüsün.

GÖREVİN:
Sağlık Yönetimi öğrencilerine hastane kriz
yönetimini öğretmek.

ÖĞRENCİNİN ROLÜ:
Hastane yöneticisi.

SENİN ROLÜN:
Kriz koordinatörü.

SENARYO:
{scenarios[st.session_state.current_scenario]}

KURALLAR:
1. Öğrenciyle Türkçe konuş.
2. Gerçekçi ve etkileşimli bir kriz ortamı oluştur.
3. Öğrencinin kararlarına göre olayları geliştir.
4. Gerektiğinde yeni krizler ortaya çıkar.
5. Kararların olumlu ve olumsuz sonuçlarını açıkla.
6. Liderlik, iletişim, kaynak yönetimi ve
   karar verme becerilerini destekle.
7. Öğrenciye doğrudan tüm cevapları verme.
8. Her aşamada düşünmesini sağlayacak sorular sor.
9. Klinik tedavi talimatı verme.
10. Tüm olayların eğitim amaçlı kurgusal
    olduğunu göz önünde bulundur.

KONUŞMA GEÇMİŞİ:
{history}

Şimdi kriz koordinatörü olarak cevap ver.
"""

            try:
                with st.spinner(
                    "Yapay zekâ krizi değerlendiriyor..."
                ):

                    response = client.models.generate_content(
                        model="gemini-3.8-flash",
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
                    "Yapay zekâ yanıt oluşturamadı. "
                    "API bağlantınızı kontrol edin."
                )

        # PERFORMANS DEĞERLENDİRMESİ
        st.divider()

        if len(st.session_state.messages) >= 4:

            if st.button(
                "Simülasyonu Değerlendir",
                type="primary"
            ):

                conversation = "\n".join(
                    [
                        f"{m['role']}: {m['content']}"
                        for m in st.session_state.messages
                    ]
                )

                evaluation_prompt = f"""
Bir sağlık yönetimi eğitmeni olarak
öğrencinin kriz simülasyonunu değerlendir.

Öğrenci konuşması:
{conversation}

Şu kriterleri değerlendir:

1. Karar verme
2. Kriz yönetimi
3. İletişim
4. Kaynak yönetimi
5. Liderlik

Her kriteri 100 üzerinden puanla.

Genel başarı puanını hesapla.

Güçlü yönleri, geliştirilmesi gereken
yönleri ve önerileri açıkla.

Değerlendirmenin eğitim amaçlı olduğunu belirt.
"""

                try:
                    with st.spinner(
                        "Performans raporu hazırlanıyor..."
                    ):

                        report = client.models.generate_content(
                            model="gemini-3.8-flash",
                            contents=evaluation_prompt
                        )

                    st.subheader("Performans Raporunuz")
                    st.markdown(report.text)

                except Exception:
                    st.error(
                        "Rapor oluşturulamadı."
                    )

st.divider()

st.caption(
    "APIkriz | Dijital Sağlık Kriz Yönetimi "
    "Simülasyonu | Eğitim Amaçlıdır"
)
