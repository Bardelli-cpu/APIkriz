import streamlit as st
from google import genai
from datetime import datetime
import json
import re
import time

# =========================================================
# APIKRIZ 2.3 - DENETİMLİ KRİZ HAFIZASI VE KAYNAK KAYIT DEFTERİ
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


def fresh_resource_ledger():
    # Sayısal miktar bilinmiyorsa None tutulur; sıfır varsayılmaz.
    return {
        key: {"quantity": None, "unit": "", "evidence": "", "updated_turn": 0}
        for key in ["personel", "yatak", "sedye", "ekipman", "sarf_malzeme"]
    }


def normalize_title(value):
    return re.sub(r"\s+", " ", str(value or "").strip().casefold())


def full_decision_record():
    records = []
    for index, item in enumerate(st.session_state.decision_history, start=1):
        records.append(
            f"KARAR {index} | {item.get('time', '')}\n"
            f"ÖĞRENCİ KARARI: {item.get('decision', '')}\n"
            f"KRİZ KOORDİNATÖRÜ GERİ BİLDİRİMİ: {item.get('response', '')}"
        )
    joined = "\n\n".join(records)
    return joined[-40000:] if len(joined) > 40000 else joined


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
    "resource_ledger": fresh_resource_ledger(),
    "resource_audit": [],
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
    return [m["content"] for m in st.session_state.messages if m["role"] == "user"]


def state_summary():
    issues = st.session_state.issues

    if not issues:
        issue_text = "Henüz yapılandırılmış kriz olayı kaydı yok."
    else:
        issue_text = "\n".join(
            f"- {x.get('title', 'Başlıksız olay')} | Durum: {x.get('status', 'Açık')} | "
            f"Son bilgi: {x.get('latest_update', 'Belirtilmedi')} | "
            f"Kaynak: {x.get('source', 'Simülasyon')}"
            for x in issues
        )

    return f"""
MEVCUT KRİZ OLAYLARI:
{issue_text}

MEVCUT KAYNAK DURUMU (AÇIKLAMA):
{json.dumps(st.session_state.resources, ensure_ascii=False, indent=2)}

SAYISAL KAYNAK DEFTERİ:
{json.dumps(st.session_state.resource_ledger, ensure_ascii=False, indent=2)}

SON KAYNAK HAREKETLERİ:
{json.dumps(st.session_state.resource_audit[-20:], ensure_ascii=False, indent=2)}
"""


def ask_ai(prompt, retries=1):
    """Gemini çağrısı: günlük kota hatasında tekrar deneme yapmaz."""
    if client is None:
        raise RuntimeError(
            "Gemini bağlantısı kurulamadı. Streamlit Secrets içindeki GEMINI_API_KEY ayarını kontrol edin."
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

            # Günlük ücretsiz kota dolduysa tekrar istek göndermek kotayı yenilemez.
            if "429" in error_text or "resource_exhausted" in error_text or "quota" in error_text:
                if any(term in error_text for term in [
                    "per day", "perday", "requestsperday", "free_tier_requests", "daily"
                ]):
                    raise RuntimeError(
                        "Günlük Gemini API ücretsiz kullanım kotası dolmuş. "
                        "Bu nedenle yeni yanıt üretilemedi. Kota Google AI Studio'da yenilendiğinde "
                        "yeniden deneyin. Kararınız bu hata nedeniyle simülasyon geçmişine eklenmedi."
                    ) from exc

                raise RuntimeError(
                    "Gemini API istek sınırına ulaşıldı. Birkaç dakika bekleyip yeniden deneyin. "
                    "Kararınız bu hata nedeniyle simülasyon geçmişine eklenmedi."
                ) from exc

            # Yalnızca geçici sunucu/ağ hatalarında bir kez kısa bekleme uygulanır.
            transient = any(term in error_text for term in [
                "503", "500", "unavailable", "timeout", "timed out", "connection reset"
            ])

            if not transient or attempt >= retries:
                break

            time.sleep(2)

    raise RuntimeError(f"Gemini yanıtı alınamadı: {last_exception}")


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
        clean_answer = (answer[:start] + answer[end + len(end_tag):]).strip()
        return clean_answer, payload

    except (json.JSONDecodeError, TypeError):
        return answer, None


def apply_state_update(payload):
    """
    Modelden gelen güncellemeleri doğrular.
    Olay kayıtlarını silip baştan yazmaz; mevcut kayıtları birleştirir.
    Sayısal kaynaklar yalnızca miktar + birim + kanıt birlikte verilirse güncellenir.
    """
    if not isinstance(payload, dict):
        return False

    current = st.session_state.issues
    by_title = {normalize_title(x.get("title")): x for x in current}
    incoming_issues = payload.get("issues")

    if isinstance(incoming_issues, list):
        for item in incoming_issues[:40]:
            if not isinstance(item, dict) or not str(item.get("title", "")).strip():
                continue

            title = str(item["title"]).strip()[:160]
            key = normalize_title(title)

            status = item.get("status", "Açık")

            if status not in ["Açık", "Müdahale ediliyor", "Çözüldü"]:
                status = "Açık"

            update_text = str(item.get("latest_update", "Güncelleme yok")).strip()[:500]
            source = str(item.get("source", "Simülasyon raporu")).strip()[:100]
            existing = by_title.get(key)

            if existing:
                # Çözülmüş olay, açık bir gerekçe olmadan yeniden açılamaz.
                if existing.get("status") == "Çözüldü" and status != "Çözüldü":
                    reason = str(item.get("reopened_reason", "")).strip()

                    if len(reason) < 25:
                        status = "Çözüldü"
                        update_text = (
                            "Olay çözülmüş olarak korundu. Yeniden açılması için "
                            "açık ve gerekçeli yeni kanıt gereklidir. " + update_text
                        )[:500]

                existing.update({
                    "status": status,
                    "latest_update": update_text,
                    "source": source,
                    "updated_turn": st.session_state.decision_count
                })

            else:
                record = {
                    "issue_id": f"OLAY-{len(current) + 1:03d}",
                    "title": title,
                    "status": status,
                    "latest_update": update_text,
                    "source": source,
                    "created_turn": st.session_state.decision_count,
                    "updated_turn": st.session_state.decision_count
                }

                current.append(record)
                by_title[key] = record

    incoming_resources = payload.get("resources")

    if isinstance(incoming_resources, dict):
        allowed = ["personel", "yatak", "ekipman", "sarf_malzeme", "not"]

        for key in allowed:
            value = incoming_resources.get(key)

            if isinstance(value, (str, int, float)) and not isinstance(value, bool):
                st.session_state.resources[key] = str(value)[:500]

    # Sayısal kaynak anlık görüntüleri: kanıt zorunlu, bilinmeyen değer değiştirilmez.
    snapshot = payload.get("resource_snapshot")

    if isinstance(snapshot, dict):
        for key in ["personel", "yatak", "sedye", "ekipman", "sarf_malzeme"]:
            item = snapshot.get(key)

            if not isinstance(item, dict):
                continue

            quantity = item.get("quantity")
            unit = str(item.get("unit", "")).strip()[:30]
            evidence = str(item.get("evidence", "")).strip()[:300]

            if (
                isinstance(quantity, int)
                and not isinstance(quantity, bool)
                and quantity >= 0
                and unit
                and len(evidence) >= 12
            ):
                st.session_state.resource_ledger[key] = {
                    "quantity": quantity,
                    "unit": unit,
                    "evidence": evidence,
                    "updated_turn": st.session_state.decision_count
                }

    # Değişim kayıtları: yalnızca açık kanıtla ve bilinen bakiye varsa hesaplanır.
    changes = payload.get("resource_changes")

    if isinstance(changes, list):
        for item in changes[:20]:
            if not isinstance(item, dict):
                continue

            key = item.get("resource")
            delta = item.get("delta")
            evidence = str(item.get("evidence", "")).strip()[:300]
            reason = str(item.get("reason", "")).strip()[:160]

            if (
                key not in ["personel", "yatak", "sedye", "ekipman", "sarf_malzeme"]
                or not isinstance(delta, int)
                or isinstance(delta, bool)
                or not evidence
                or len(evidence) < 12
            ):
                continue

            balance = st.session_state.resource_ledger[key]
            current_qty = balance.get("quantity")

            if not isinstance(current_qty, int):
                # Başlangıç miktarı bilinmiyorsa hareket kaydedilir ama bakiye uydurulmaz.
                st.session_state.resource_audit.append({
                    "resource": key,
                    "delta": delta,
                    "reason": reason,
                    "evidence": evidence,
                    "balance": "Başlangıç miktarı bilinmiyor",
                    "turn": st.session_state.decision_count
                })
                continue

            new_qty = current_qty + delta

            if new_qty < 0:
                # Negatif bakiye oluşturacak hareket reddedilir.
                continue

            balance["quantity"] = new_qty
            balance["evidence"] = evidence
            balance["updated_turn"] = st.session_state.decision_count

            st.session_state.resource_audit.append({
                "resource": key,
                "delta": delta,
                "reason": reason,
                "evidence": evidence,
                "balance": new_qty,
                "turn": st.session_state.decision_count
            })

    st.session_state.resource_audit = st.session_state.resource_audit[-100:]
    return True


# -------------------- BAŞLIK --------------------
st.markdown('<div class="main-title">🏥 APIkriz</div>', unsafe_allow_html=True)

st.markdown(
    '<div class="subtitle">Akıllı Yapay Zekâ Destekli Dijital Sağlık Kriz Yönetimi Platformu</div>',
    unsafe_allow_html=True
)

st.caption("Sürüm 2.3 | Denetimli Kriz Hafızası ve Kaynak Kayıt Defteri")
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
        index = departments.index(current_department) if current_department in departments else 0

        st.session_state.student_department = st.selectbox(
            "Bölüm",
            departments,
            index=index
        )

    else:
        st.write(st.session_state.student_name or "Öğrenci")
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
    st.metric("Verilen Kararlar", st.session_state.decision_count)

with col3:
    st.metric("Kriz Senaryosu", st.session_state.scenario or selected)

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

    if st.button("🚀 Simülasyonu Başlat", type="primary", use_container_width=True):
        if not st.session_state.student_name.strip():
            st.warning("Lütfen öğrenci adını giriniz.")

        elif client is None:
            st.error("Yapay zekâ bağlantısı bulunamadı. GEMINI_API_KEY ayarını kontrol edin.")

        else:
            st.session_state.started = True
            st.session_state.evaluated = False
            st.session_state.scenario = selected
            st.session_state.start_time = datetime.now()
            st.session_state.decision_count = 0
            st.session_state.decision_history = []
            st.session_state.issues = []
            st.session_state.resources = fresh_resources()
            st.session_state.resource_ledger = fresh_resource_ledger()
            st.session_state.resource_audit = []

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

    st.success("Simülasyon aktif. Kriz koordinatörü bağlantıda.")

    st.progress(
        min(st.session_state.decision_count / 8, 1.0),
        text=f"Karar aşaması: {st.session_state.decision_count} / 8"
    )

    st.caption("Sekiz karar aşaması önerilen eğitim hedefidir; simülasyon daha erken tamamlanabilir.")

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if not st.session_state.evaluated:
        user_input = st.chat_input(
            "Yönetim kararınızı ve operasyonel talimatlarınızı yazın..."
        )

        if user_input:
            if len(user_input.strip()) < 10:
                st.warning("Lütfen kararınızı en az 10 karakterle daha ayrıntılı açıklayın.")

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
Yeni personel, yatak, ekipman veya sarf kaynağı yaratma.
Bir kaynağın sayısal miktarını yalnızca bu simülasyon raporunda açıkça bildirilen
miktara dayanarak yaz. Belirsizse quantity değerini null bırak.
Önceki olayları listeden silme; aynı olayın başlığını koruyup güncelle.
Çözülmüş olayı ancak yeni ve açık bir gelişme varsa reopened_reason alanıyla yeniden aç.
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
Durum bloğu biçimi (tüm anahtarları koru; bilinmeyen miktarda quantity=null kullan):

<APIKRIZ_STATE>
{{
  "issues": [
    {{
      "title": "Olay başlığı",
      "status": "Açık",
      "latest_update": "Son raporda açıkça bildirilen gelişme",
      "source": "Simülasyon raporu",
      "reopened_reason": ""
    }}
  ],
  "resources": {{
    "personel": "Metinsel durum",
    "yatak": "Metinsel durum",
    "ekipman": "Metinsel durum",
    "sarf_malzeme": "Metinsel durum",
    "not": "Belirsizlikler"
  }},
  "resource_snapshot": {{
    "personel": {{"quantity": null, "unit": "kişi", "evidence": ""}},
    "yatak": {{"quantity": null, "unit": "adet", "evidence": ""}},
    "sedye": {{"quantity": null, "unit": "adet", "evidence": ""}},
    "ekipman": {{"quantity": null, "unit": "adet", "evidence": ""}},
    "sarf_malzeme": {{"quantity": null, "unit": "adet", "evidence": ""}}
  }},
  "resource_changes": [
    {{"resource": "sedye", "delta": 0, "reason": "Hareket açıklaması", "evidence": "Rapor içindeki açık dayanak"}}
  ]
}}
</APIKRIZ_STATE>

resource_changes yalnızca bu turda gerçekleştiği açıkça raporlanan net değişimleri içerir.
Aynı değişimi sonraki turlarda tekrar kaydetme. Miktar veya kanıt kesin değilse
resource_changes listesine ekleme. Delta pozitif artış, negatif azalıştır.
"""

                try:
                    with st.spinner("Kriz koordinatörü kararınızı analiz ediyor..."):
                        answer = ask_ai(prompt)

                    visible_answer, state_payload = extract_state_block(answer)

                    if isinstance(state_payload, dict):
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
                        "decision_id": f"KARAR-{st.session_state.decision_count:03d}",
                        "decision": user_input,
                        "response": visible_answer,
                        "time": datetime.now().strftime("%H:%M"),
                        "state_updated": isinstance(state_payload, dict)
                    })

                    st.session_state.last_error = (
                        st.session_state.last_error
                        if not isinstance(state_payload, dict)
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
                    st.error(f"Yanıt oluşturulamadı: {exc}")

    if st.session_state.last_error:
        st.warning(st.session_state.last_error)

    # -------------------- YAPILANDIRILMIŞ HAFIZA --------------------
    st.divider()
    st.subheader("🧠 Yapılandırılmış Kriz Hafızası")

    st.caption(
        "Kayıtlar bu Streamlit oturumu boyunca tutulur; kalıcı veritabanı değildir. "
        "Sayısal kaynaklar simülasyon raporlarına dayalıdır, gerçek hastane envanteri değildir."
    )

    tab1, tab2 = st.tabs(["Kriz Olayları", "Kaynak Durumu"])

    with tab1:
        if st.session_state.issues:
            for issue in st.session_state.issues:
                with st.container(border=True):
                    st.markdown(
                        f"**{issue.get('issue_id', 'OLAY')} · {issue['title']}**"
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
                f"**{label}:** {st.session_state.resources.get(key, 'Bilinmiyor')}"
            )

        st.markdown("#### Sayısal Kaynak Defteri")
        st.caption(
            "Miktarlar yalnızca simülasyon raporunda açık dayanak bulunduğunda kaydedilir."
        )

        for key, label in [
            ("personel", "Personel"),
            ("yatak", "Yatak"),
            ("sedye", "Sedye"),
            ("ekipman", "Ekipman"),
            ("sarf_malzeme", "Sarf malzeme")
        ]:
            entry = st.session_state.resource_ledger.get(key, {})
            qty = entry.get("quantity")

            if qty is None:
                st.write(f"**{label}:** Sayısal miktar henüz doğrulanmadı")
            else:
                st.write(f"**{label}:** {qty} {entry.get('unit', '')}")
                st.caption(f"Dayanak: {entry.get('evidence', '')}")

        if st.session_state.resource_audit:
            with st.expander("Kaynak hareket kayıtları"):
                for event in reversed(st.session_state.resource_audit[-20:]):
                    st.write(
                        f"Tur {event['turn']} · {event['resource']} · "
                        f"Değişim: {event['delta']:+} · Bakiye: {event['balance']}"
                    )
                    st.caption(
                        f"{event['reason']} | Dayanak: {event['evidence']}"
                    )

    # -------------------- KARAR GEÇMİŞİ --------------------
    with st.expander("📋 Yönetim Kararları Geçmişi"):
        if st.session_state.decision_history:
            for index, item in enumerate(
                st.session_state.decision_history,
                start=1
            ):
                st.markdown(
                    f"**{item.get('decision_id', f'KARAR-{index:03d}')} - {item['time']}**"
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

TÜM YÖNETİM KARARLARI VE GERİ BİLDİRİMLERİ:
{full_decision_record()}

YAPILANDIRILMIŞ KRİZ HAFIZASI:
{state_summary()}

Öğrenciyi şu ağırlıklarla 100 üzerinden değerlendir:
Kriz Yönetimi %25, Karar Verme %20, Liderlik %15,
İnsan Kaynakları Yönetimi %15, Kurumsal İletişim %10, Kaynak Yönetimi %15.
Ağırlıklı toplamı hesapla. Puanları yalnızca öğrencinin gerçekten verdiği kararlara
dayandır. Simülasyonun kurgusal sonuçlarını öğrencinin doğrudan başarısı sayma.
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
                    with st.spinner("Başarı karneniz hazırlanıyor..."):
                        report = ask_ai(evaluation_prompt)

                    st.session_state.report = report
                    st.session_state.evaluated = True
                    st.rerun()

                except Exception as exc:
                    st.error(f"Değerlendirme oluşturulamadı: {exc}")


# -------------------- BAŞARI KARNESİ --------------------
if st.session_state.report:
    st.divider()
    st.header("🏆 APIkriz Öğrenci Başarı Karnesi")
    st.success("Simülasyon tamamlandı. Performans raporunuz hazır.")
    st.markdown(st.session_state.report)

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

    if st.button("🔄 Yeni Simülasyon Başlat", use_container_width=True):
        reset_simulation()
        st.rerun()


st.divider()
st.caption(
    "APIkriz © 2026 | Akıllı Dijital Sağlık Kriz Yönetimi Platformu | Sürüm 2.3"
)
st.caption(
    "Eğitim ve simülasyon amaçlıdır. Gerçek klinik kararların yerini almaz."
) 
