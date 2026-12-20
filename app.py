import streamlit as st
from google import genai
from datetime import datetime
import json
import time

# =========================================================
# APIKRIZ 2.2 - KOTA KONTROLLÜ VE OPTİMİZE KRİZ HAFIZASI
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
    "turn_busy": False
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value.copy() if isinstance(value, (dict, list)) else value


def reset_simulation():
    for key, value in DEFAULTS.items():
        st.session_state[key] = value.copy() if isinstance(value, (dict, list)) else value


def build_history(max_messages=10, max_chars=12000):
    """Son mesajları kullanarak gereksiz geçmiş token tüketimini sınırlar."""
    recent = st.session_state.messages[-max_messages:]
    parts = []

    for item in recent:
        role = "HASTANE YÖNETİCİSİ" if item["role"] == "user" else "KRİZ KOORDİNATÖRÜ"
        parts.append(f"{role}:\n{item['content']}")

    history = "\n\n".join(parts)

    if len(history) > max_chars:
        history = "[Önceki konuşmanın eski bölümü kısaltıldı.]\n\n" + history[-max_chars:]

    return history


def get_decisions():
    return [
        m["content"]
        for m in st.session_state.messages
        if m["role"] == "user"
    ]


def state_summary():
    issues = st.session_state.issues

    if not issues:
        issue_text = "Henüz yapılandırılmış kriz olayı kaydı yok."
    else:
        issue_text = "\n".join(
            f"- {x.get('title', 'Başlıksız olay')} | "
            f"Durum: {x.get('status', 'Açık')} | "
            f"Son bilgi: {x.get('latest_update', 'Belirtilmedi')} | "
            f"Kaynak: {x.get('source', 'Simülasyon')}"
            for x in issues
        )

    return f"""
MEVCUT KRİZ OLAYLARI:
{issue_text}

MEVCUT KAYNAK DURUMU:
{json.dumps(st.session_state.resources, ensure_ascii=False, indent=2)}
"""


# -------------------- API İSTEK YÖNETİMİ --------------------
def ask_ai(prompt, retries=1):
    """Gemini çağrısı: günlük kota hatasında tekrar deneme yapmaz."""

    if client is None:
        raise RuntimeError(
            "Gemini bağlantısı kurulamadı. "
            "Streamlit Secrets içindeki GEMINI_API_KEY ayarını kontrol edin."
        )

    last_exception = None

    for attempt in range(retries + 1):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )

            answer = getattr(response, "text", None)

            if answer and answer.strip():
                return answer.strip()

            raise RuntimeError("Yapay zekâ boş yanıt döndürdü.")

        except Exception as exc:
            last_exception = exc
            error_text = str(exc).lower()

            # Günlük ücretsiz kota dolduysa tekrar istek gönderme.
            if (
                "429" in error_text
                or "resource_exhausted" in error_text
                or "quota" in error_text
            ):

                if any(term in error_text for term in [
                    "per day",
                    "perday",
                    "requestsperday",
                    "free_tier_requests",
                    "daily"
                ]):
                    raise RuntimeError(
                        "Günlük Gemini API ücretsiz kullanım kotası dolmuş. "
                        "Bu nedenle yeni yanıt üretilemedi. "
                        "Kota Google AI Studio'da yenilendiğinde yeniden deneyin. "
                        "Kararınız bu hata nedeniyle simülasyon geçmişine eklenmedi."
                    ) from exc

                raise RuntimeError(
                    "Gemini API istek sınırına ulaşıldı. "
                    "Birkaç dakika bekleyip yeniden deneyin. "
                    "Kararınız bu hata nedeniyle simülasyon geçmişine eklenmedi."
                ) from exc

            # Yalnızca geçici sunucu/ağ hatalarında yeniden dene.
            transient = any(term in error_text for term in [
                "503",
                "500",
                "unavailable",
                "timeout",
                "timed out",
                "connection reset"
            ])

            if not transient or attempt >= retries:
                break

            time.sleep(2)

    raise RuntimeError(f"Gemini yanıtı alınamadı: {last_exception}")


# -------------------- KRİZ HAFIZASI --------------------
def extract_state_block(answer):
    """İç içe JSON nesnelerini bozmadan durum bloğunu ayıklar."""

    start_tag = "<APIKRIZ_STATE>"
    end_tag = "</APIKRIZ_STATE>"

    start = answer.find(start_tag)

    if start == -1:
        return answer, None

    content_start = start + len(start_tag)
    end = answer.find(end_tag, content_start)

    if end == -1:
        return answer, None

    raw_json = answer[content_start:end].strip()

    try:
        payload = json.loads(raw_json)

        clean_answer = (
            answer[:start] + answer[end + len(end_tag):]
        ).strip()

        return clean_answer, payload

    except (json.JSONDecodeError, TypeError):
        return answer, None


def apply_state_update(payload):
    if not isinstance(payload, dict):
        return

    incoming_issues = payload.get("issues")

    if isinstance(incoming_issues, list):
        normalized = []

        for item in incoming_issues[:40]:

            if not isinstance(item, dict) or not item.get("title"):
                continue

            status = item.get("status", "Açık")

            if status not in [
                "Açık",
                "Müdahale ediliyor",
                "Çözüldü"
            ]:
                status = "Açık"

            normalized.append({
                "title": str(item["title"])[:160],
                "status": status,
                "latest_update": str(
                    item.get("latest_update", "Güncelleme yok")
                )[:500],
                "source": str(
                    item.get("source", "Simülasyon")
                )[:100]
            })

        st.session_state.issues = normalized

    incoming_resources = payload.get("resources")

    if isinstance(incoming_resources, dict):

        allowed = [
            "personel",
            "yatak",
            "ekipman",
            "sarf_malzeme",
            "not"
        ]

        for key in allowed:

            if (
                key in incoming_resources
                and isinstance(
                    incoming_resources[key],
                    (str, int, float)
                )
            ):
                st.session_state.resources[key] = str(
                    incoming_resources[key]
                )[:500]


# -------------------- BAŞLIK --------------------
st.markdown(
    '<div class="main-title">🏥 APIkriz</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Akıllı Yapay Zekâ Destekli Dijital Sağlık Kriz Yönetimi Platformu'
    '</div>',
    unsafe_allow_html=True
)

st.caption(
    "Sürüm 2.2 | Kota Kontrollü ve Optimize Edilmiş Kriz Hafızası"
)

st.divider()


# -------------------- YAN PANEL --------------------
with st.sidebar:

    st.header("🏥 APIkriz Paneli")
    st.caption("Eğitim ve Simülasyon Merkezi")
    st.divider()

    st.subheader("Öğrenci Profili")

    if not st.session_state.started:

        st.session_state.student_name = st.text_input(
            "Ad Soyad",
            value=st.session_state.student_name
        )

        departments = [
            "Sağlık Yönetimi",
            "Hemşirelik",
            "Tıp",
            "İnsan Kaynakları Yönetimi",
            "Diğer"
        ]

        current_department = st.session_state.student_department

        index = (
            departments.index(current_department)
            if current_department in departments
            else 0
        )

        st.session_state.student_department = st.selectbox(
            "Bölüm",
            departments,
            index=index
        )

    else:

        st.write(
            st.session_state.student_name or "Öğrenci"
        )

        st.caption(st.session_state.student_department)

    st.divider()

    st.subheader("Kriz Senaryoları")

    selected = st.selectbox(
        "Senaryo Seçiniz",
        list(SCENARIOS.keys()),
        disabled=st.session_state.started
    )

    st.divider()

    st.subheader("Eğitim Modülleri")

    for module in [
        "Kriz Yönetimi",
        "Stratejik Karar Verme",
        "Liderlik",
        "Kurumsal İletişim",
        "İnsan Kaynakları",
        "Kaynak Yönetimi"
    ]:
        st.write("• " + module)

    st.divider()
    st.caption("APIkriz | 2026")


# -------------------- ANA PANEL --------------------
st.header("Kriz Simülasyon Merkezi")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Simülasyon Durumu",
        "Aktif" if st.session_state.started else "Hazır"
    )

with col2:
    st.metric(
        "Verilen Kararlar",
        st.session_state.decision_count
    )

with col3:
    st.metric(
        "Kriz Senaryosu",
        st.session_state.scenario or selected
    )


st.markdown("""
<div class="card">
<b>APIkriz Akıllı Simülasyon Motoru</b><br><br>
Bu platformda hastane yöneticisi rolünü üstlenecek, gerçekçi kriz senaryolarında
stratejik kararlar vereceksiniz. Yapay zekâ kararlarınızı analiz edecek;
yapılandırılmış kriz hafızası ise olayların ve kaynak durumunun oturum boyunca
takip edilmesine yardımcı olacaktır.
</div>
""", unsafe_allow_html=True)


# -------------------- SİMÜLASYON BAŞLATMA --------------------
if not st.session_state.started:

    st.subheader("Yeni Eğitim Simülasyonu")
    st.warning(SCENARIOS[selected])

    if st.button(
        "🚀 Simülasyonu Başlat",
        type="primary",
        use_container_width=True
    ):

        if not st.session_state.student_name.strip():

            st.warning("Lütfen öğrenci adını giriniz.")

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
            st.session_state.issues = []
            st.session_state.resources = fresh_resources()

            opening = f"""
Sayın {st.session_state.student_name},

APIkriz dijital kriz yönetimi simülasyonuna hoş geldiniz.
Bugün {st.session_state.scenario} senaryosunda hastane yöneticisi olarak görev yapacaksınız.

{SCENARIOS[selected]}

Kriz koordinatörünüz olarak ilk gelişmeleri aktaracağım.
İlk yönetim kararınızı bekliyorum.
"""

            st.session_state.messages = [
                {"role": "assistant", "content": opening}
            ]

            st.rerun()


# -------------------- KRİZ MOTORU --------------------
if st.session_state.started:

    st.divider()

    st.subheader("📡 Canlı Kriz Koordinasyon Merkezi")

    st.success(
        "Simülasyon aktif. Kriz koordinatörü bağlantıda."
    )

    st.progress(
        min(st.session_state.decision_count / 8, 1.0),
        text=f"Karar aşaması: {st.session_state.decision_count} / 8"
    )

    st.caption(
        "Sekiz karar aşaması önerilen eğitim hedefidir; "
        "simülasyon daha erken tamamlanabilir."
    )

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if not st.session_state.evaluated:

        user_input = st.chat_input(
            "Yönetim kararınızı ve operasyonel talimatlarınızı yazın..."
        )

        if user_input:

            if len(user_input.strip()) < 10:

                st.warning(
                    "Lütfen kararınızı en az 10 karakterle daha ayrıntılı açıklayın."
                )

            else:

                st.session_state.messages.append({
                    "role": "user",
                    "content": user_input
                })

                st.session_state.decision_count += 1

                history = build_history()

                prompt = f"""
SEN APIKRIZ PLATFORMUNUN YAPAY ZEKÂ KRİZ KOORDİNATÖRÜSÜN.

ÖĞRENCİ: {st.session_state.student_name}
BÖLÜM: {st.session_state.student_department}
SENARYO: {st.session_state.scenario}

SENARYO TANIMI:
{SCENARIOS[st.session_state.scenario]}

ÖNCEKİ KONUŞMA:
{history}

YAPILANDIRILMIŞ MEVCUT HAFIZA:
{state_summary()}

GÖREV:
Öğrencinin son yönetim kararını değerlendir ve simülasyonu sürdür.
Önceki olayları ve karar sonuçlarını tutarlı biçimde takip et.
Çözülmüş bir olayı gerekçe olmadan yeniden açma.
Uygulanmamış kararı uygulanmış kabul etme.
Yeni personel, yatak, ekipman veya sarf kaynağı yaratma; kaynak değişikliğini
yalnızca simülasyon içinde açıkça gerçekleşmiş bir gelişme olarak kaydet.
Öğrencinin her kararını başarılı kabul etme.
Gerçek tıbbi tedavi talimatı verme; klinik kararları yetkili sağlık personeline bırak.
Birim sorumlularını gereksiz yere fiziksel toplantıya çağırarak sahada boşluk yaratma.
Kullanıcının yalnızca bilgi istediği veya test yaptığı mesajları otomatik olarak
operasyonel karar kabul etme; gerekirse açıklama iste.

YANITIN GÖRÜNÜR BÖLÜMÜNDE ŞU BAŞLIKLARI KULLAN:
- Kararınızın değerlendirilmesi
- Sahadaki olumlu ve olumsuz sonuçlar
- Yeni gelişmeler
- Ortaya çıkan riskler
- Çözülmesi gereken sorunlar
- Yeni yönetim kararınız

DİL: Türkçe, profesyonel ve kurumsal. Öğrenciye "Sayın Yöneticim" diye hitap et.
Senaryo eğitim amaçlı kurgusaldır.

YANITIN SONUNA, kullanıcıya gösterilmeyecek aşağıdaki yapılandırılmış durum bloğunu ekle.
JSON geçerli olmalı. Yalnızca mevcut ve yeni olayları listele. Her olayda title,
status (Açık / Müdahale ediliyor / Çözüldü), latest_update ve source alanları olsun.
Kaynak alanlarında personel, yatak, ekipman, sarf_malzeme ve not alanlarını kullan.
Bilinmeyen kaynak miktarlarını uydurma; "Bilinmiyor" yaz.

Durum bloğu biçimi:

<APIKRIZ_STATE>
{{
  "issues": [
    {{
      "title": "Olay başlığı",
      "status": "Açık",
      "latest_update": "Son doğrulanmış gelişme",
      "source": "Simülasyon"
    }}
  ],
  "resources": {{
    "personel": "Bilinen durum",
    "yatak": "Bilinen durum",
    "ekipman": "Bilinen durum",
    "sarf_malzeme": "Bilinen durum",
    "not": "Belirsizlikler"
  }}
}}
</APIKRIZ_STATE>
"""

                try:

                    with st.spinner(
                        "Kriz koordinatörü kararınızı analiz ediyor..."
                    ):

                        answer = ask_ai(prompt)

                    visible_answer, state_payload = extract_state_block(answer)

                    if state_payload:

                        apply_state_update(state_payload)

                    else:

                        st.session_state.last_error = (
                            "Bu turda yapılandırılmış hafıza güncellemesi alınamadı. "
                            "Sohbet yanıtı kaydedildi; önceki hafıza kayıtları korundu."
                        )

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": visible_answer
                    })

                    st.session_state.decision_history.append({
                        "decision": user_input,
                        "response": visible_answer,
                        "time": datetime.now().strftime("%H:%M"),
                        "state_updated": bool(state_payload)
                    })

                    st.session_state.last_error = (
                        st.session_state.last_error
                        if not state_payload
                        else None
                    )

                    st.rerun()

                except Exception as exc:

                    st.session_state.messages.pop()

                    st.session_state.decision_count = max(
                        0,
                        st.session_state.decision_count - 1
                    )

                    st.session_state.last_error = str(exc)

                    st.error(
                        f"Yanıt oluşturulamadı: {exc}"
                    )

    if st.session_state.last_error:
        st.warning(st.session_state.last_error)


    # -------------------- YAPILANDIRILMIŞ HAFIZA --------------------
    st.divider()

    st.subheader("🧠 Yapılandırılmış Kriz Hafızası")

    st.caption(
        "Bu kayıtlar mevcut Streamlit oturumu boyunca tutulur; "
        "kalıcı veritabanı değildir."
    )

    tab1, tab2 = st.tabs([
        "Kriz Olayları",
        "Kaynak Durumu"
    ])

    with tab1:

        if st.session_state.issues:

            for issue in st.session_state.issues:

                with st.container(border=True):

                    st.markdown(
                        f"**{issue['title']}**"
                    )

                    status = issue["status"]

                    if status == "Çözüldü":
                        st.success(status)

                    elif status == "Müdahale ediliyor":
                        st.warning(status)

                    else:
                        st.error(status)

                    st.write(issue["latest_update"])

        else:

            st.info(
                "Henüz yapılandırılmış kriz olayı kaydı oluşmadı. "
                "İlk karar yanıtından sonra güncellenecektir."
            )

    with tab2:

        for label, key in [
            ("Personel", "personel"),
            ("Yatak", "yatak"),
            ("Ekipman", "ekipman"),
            ("Sarf malzeme", "sarf_malzeme"),
            ("Notlar", "not")
        ]:

            st.markdown(
                f"**{label}:** "
                f"{st.session_state.resources.get(key, 'Bilinmiyor')}"
            )


    # -------------------- KARAR GEÇMİŞİ --------------------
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

                st.caption(
                    "Kriz hafızası güncellendi."
                    if item.get("state_updated")
                    else "Bu turda yapılandırılmış hafıza güncellenemedi."
                )

                st.divider()

        else:

            st.info("Henüz yönetim kararı verilmedi.")


    # -------------------- PERFORMANS DEĞERLENDİRME --------------------
    st.divider()

    st.subheader("🎓 Öğrenci Performans Değerlendirmesi")

    st.write(
        "Simülasyon tamamlandığında kararlarınız altı yetkinlik alanında değerlendirilecektir."
    )

    criteria = [
        ("Kriz Yönetimi", 25),
        ("Karar Verme", 20),
        ("Liderlik", 15),
        ("İnsan Kaynakları Yönetimi", 15),
        ("Kurumsal İletişim", 10),
        ("Kaynak Yönetimi", 15)
    ]

    for criterion, weight in criteria:
        st.write(f"• {criterion}: %{weight}")

    if not st.session_state.evaluated:

        if st.button(
            "🏆 Simülasyonu Bitir ve Değerlendir",
            type="primary",
            use_container_width=True
        ):

            decisions = get_decisions()

            if len(decisions) < 2:

                st.warning(
                    "Değerlendirme için en az iki yönetim kararı vermelisiniz."
                )

            else:

                evaluation_prompt = f"""
Sen sağlık yönetimi ve kriz yönetimi alanında akademik değerlendiricisin.

Öğrenci: {st.session_state.student_name}
Bölüm: {st.session_state.student_department}
Senaryo: {st.session_state.scenario}

KONUŞMA GEÇMİŞİ:
{build_history()}

YAPILANDIRILMIŞ KRİZ HAFIZASI:
{state_summary()}

Öğrenciyi şu ağırlıklarla 100 üzerinden değerlendir:

Kriz Yönetimi %25
Karar Verme %20
Liderlik %15
İnsan Kaynakları Yönetimi %15
Kurumsal İletişim %10
Kaynak Yönetimi %15

Ağırlıklı toplamı hesapla.
Puanları yalnızca öğrencinin gerçekten verdiği kararlara dayandır.
Simülasyonun kurgusal sonuçlarını öğrencinin doğrudan başarısı sayma.

Her alan için puan, gerekçe, güçlü yön ve gelişim alanı yaz.

Rapor başlıkları:

# APIKRIZ ÖĞRENCİ BAŞARI KARNESİ
## 1. Öğrenci Bilgileri
## 2. Genel Başarı Puanı
## 3. Altı Yetkinlik Alanında Puanlama
## 4. Stratejik Yönetim Becerileri
## 5. Kritik Karar Hataları
## 6. Başarılı Davranışlar
## 7. Gelişim Alanları
## 8. Alternatif Yönetim Önerileri
## 9. Akademik Eğitmen Görüşü
## 10. Genel Sonuç

Türkçe yaz. Rapor eğitim amaçlıdır.
"""

                try:

                    with st.spinner(
                        "Başarı karneniz hazırlanıyor..."
                    ):

                        report = ask_ai(evaluation_prompt)

                    st.session_state.report = report
                    st.session_state.evaluated = True

                    st.rerun()

                except Exception as exc:

                    st.error(
                        f"Değerlendirme oluşturulamadı: {exc}"
                    )


# -------------------- BAŞARI KARNESİ --------------------
if st.session_state.report:

    st.divider()

    st.header("🏆 APIkriz Öğrenci Başarı Karnesi")

    st.success(
        "Simülasyon tamamlandı. Performans raporunuz hazır."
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


# -------------------- YENİ SİMÜLASYON --------------------
if st.session_state.started:

    st.divider()

    if st.button(
        "🔄 Yeni Simülasyon Başlat",
        use_container_width=True
    ):

        reset_simulation()
        st.rerun()


st.divider()

st.caption(
    "APIkriz © 2026 | Akıllı Dijital Sağlık Kriz Yönetimi Platformu | Sürüm 2.2"
)

st.caption(
    "Eğitim ve simülasyon amaçlıdır. Gerçek klinik kararların yerini almaz."
) 
