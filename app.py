import streamlit as st
from google import genai
from datetime import datetime
import json
import re
import time
import hashlib
from copy import deepcopy

# =========================================================
# APIKRIZ 2.4.1
# Karar Takibi | Kriz Hafızası | Kaynak Kontrolü
# Geliştirilmiş hata yönetimi | Karar sonuçları | JSON Kayıt
# =========================================================

st.set_page_config(
    page_title="APIkriz | Dijital Kriz Yönetimi",
    page_icon="🏥",
    layout="wide"
)

st.markdown("""
<style>
.stApp { background-color: #F3F7FA; }
.main-title { color: #12345A; font-size: 43px; font-weight: 850; }
.subtitle { color: #238B9E; font-size: 17px; }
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
h1, h2, h3 { color: #12345A !important; }
</style>
""", unsafe_allow_html=True)


# =========================================================
# GEMINI BAĞLANTISI
# =========================================================

try:
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
except Exception:
    client = None

MODEL = "gemini-3.8-flash"


# =========================================================
# SENARYOLAR
# =========================================================

SCENARIOS = {
    "Acil Servis Yoğunluğu": """
Bir şehir hastanesinin acil servisinde beklenmedik hasta yoğunluğu
oluşmuştur. Personel yetersizliği, uzayan bekleme süreleri,
hasta yakını şikayetleri ve kaynak yetersizliği krizin temel unsurlarıdır.
Öğrenci hastane yöneticisidir.
""",

    "Deprem ve Afet Yönetimi": """
Şehirde meydana gelen büyük bir deprem sonrasında hastaneye çok sayıda
yaralı başvurmaktadır. Yatak kapasitesi, ameliyathane, personel,
kan ve lojistik kaynakları yetersiz kalmaktadır.
Öğrenci hastane yöneticisidir.
""",

    "Personel Yetersizliği": """
Hastanede beklenmedik personel eksikliği yaşanmaktadır.
Vardiya planları bozulmuş, bazı kliniklerde hizmet sürekliliği
tehlikeye girmiştir. Öğrenci hastane yöneticisidir.
""",

    "Bilgi Sistemi Çökmesi": """
Hastanenin bilgi yönetim sistemi aniden çalışmayı durdurmuştur.
Hasta kayıtları, laboratuvar sonuçları, randevular ve idari işlemler
aksamaktadır. Öğrenci hastane yöneticisidir.
""",

    "Sosyal Medya Krizi": """
Bir hasta yakınının sosyal medyada yaptığı paylaşım hızla yayılmıştır.
Hastane ihmal iddialarıyla karşı karşıyadır.
Medya kuruluşları açıklama beklemektedir.
Öğrenci hastane yöneticisidir.
"""
}


DIFFICULTIES = {
    "Başlangıç": """
ZORLUK: BAŞLANGIÇ
- Aynı anda en fazla iki temel kriz olayı oluştur.
- Bilgileri görece açık ve anlaşılır sun.
- Öğrencinin kararlarını uygulayabilmesi için yeterli süre tanı.
- Önceliklendirme ve temel koordinasyon becerilerini ölç.
- Birimler arasındaki iletişim sorunlarını sınırlı tut.
""",

    "Orta": """
ZORLUK: ORTA
- Aynı anda üç veya dört kriz olayı oluştur.
- Kaynaklar sınırlı ve bazı bilgiler eksik olsun.
- Birimler arasında koordinasyon sorunları yaşanabilsin.
- Öğrencinin kararlarının bazı olumlu ve olumsuz sonuçları olsun.
- Önceliklendirme, kaynak tahsisi ve liderlik becerilerini ölç.
""",

    "İleri": """
ZORLUK: İLERİ
- Birbiriyle bağlantılı en az dört kriz olayı oluştur.
- Birden fazla sorun eş zamanlı olarak gelişsin.
- Kaynak yetersizliği, zaman baskısı ve iletişim sorunları yaşansın.
- Bir kararın bir krizi hafifletirken başka bir riski artırabilmesi mümkün olsun.
- Öğrencinin stratejik düşünme, adaptif liderlik ve kriz önceliklendirme
  becerilerini ciddi biçimde sınayacak gelişmeler oluştur.
- Önceki kararların gecikmiş sonuçlarını sonraki turlarda göster.
"""
}


# =========================================================
# SABİTLER
# =========================================================

RESOURCE_KEYS = [
    "personel", "yatak", "sedye", "ekipman", "sarf_malzeme"
]

ISSUE_STATUSES = [
    "Açık",
    "Müdahale ediliyor",
    "Kısmen kontrol altında",
    "Çözüldü"
]

CRITERIA = {
    "Kriz Yönetimi": 25,
    "Karar Verme": 20,
    "Liderlik": 15,
    "İnsan Kaynakları Yönetimi": 15,
    "Kurumsal İletişim": 10,
    "Kaynak Yönetimi": 15
}


# =========================================================
# BAŞLANGIÇ VERİLERİ
# =========================================================

def fresh_issues():
    return []


def fresh_resources():
    return {
        "personel": "Başlangıç durumu henüz belirlenmedi",
        "yatak": "Başlangıç durumu henüz belirlenmedi",
        "ekipman": "Başlangıç durumu henüz belirlenmedi",
        "sarf_malzeme": "Başlangıç durumu henüz belirlenmedi",
        "not": "Kaynak bilgileri simülasyon raporlarına göre güncellenir."
    }


def fresh_resource_ledger():
    return {
        key: {
            "quantity": None,
            "unit": "",
            "evidence": "",
            "updated_turn": 0
        }
        for key in RESOURCE_KEYS
    }


DEFAULTS = {
    "started": False,
    "evaluated": False,
    "scenario": None,
    "difficulty": "Başlangıç",
    "messages": [],
    "report": None,
    "student_name": "",
    "student_department": "Sağlık Yönetimi",
    "start_time": None,
    "decision_count": 0,
    "decision_history": [],
    "issues": [],
    "resources": fresh_resources(),
    "resource_ledger": fresh_resource_ledger(),
    "resource_audit": [],
    "issue_counter": 0,
    "last_error": None,
    "pending_request": None,
    "turn_busy": False,
    "simulation_id": None
}


for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = deepcopy(value)


def reset_simulation():
    for key, value in DEFAULTS.items():
        st.session_state[key] = deepcopy(value)


# =========================================================
# YARDIMCI FONKSİYONLAR
# =========================================================

def normalize_title(value):
    return re.sub(r"\s+", " ", str(value or "").strip().casefold())


def full_decision_record():
    records = []

    for item in st.session_state.decision_history:
        records.append(
            f"""
KARAR: {item.get('decision_id')}
TÜR: {item.get('type')}
TALİMAT: {item.get('decision')}
BEKLENEN SONUÇ: {item.get('expected_outcome', '')}
GERÇEKLEŞEN SONUÇ: {item.get('actual_outcome', '')}
DURUM: {item.get('status', '')}
DEĞERLENDİRME: {item.get('evaluation', '')}
"""
        )

    return "\n".join(records)[-40000:]


def build_history(max_messages=12, max_chars=14000):
    recent = st.session_state.messages[-max_messages:]
    parts = []

    for item in recent:
        role = (
            "HASTANE YÖNETİCİSİ"
            if item["role"] == "user"
            else "KRİZ KOORDİNATÖRÜ"
        )
        parts.append(f"{role}:\n{item['content']}")

    history = "\n\n".join(parts)

    if len(history) > max_chars:
        history = "[Eski konuşma bölümü kısaltıldı.]\n\n" + history[-max_chars:]

    return history


def get_decisions():
    return [
        item for item in st.session_state.decision_history
        if item.get("type") == "Yönetim kararı"
    ]


def state_summary():
    issues = st.session_state.issues

    issue_text = "\n".join(
        f"- {x.get('issue_id')} | {x.get('title')} | "
        f"Durum: {x.get('status')} | "
        f"Son gelişme: {x.get('latest_update')}"
        for x in issues
    ) or "Henüz kayıtlı kriz olayı bulunmuyor."

    return f"""
KRİZ OLAYLARI:
{issue_text}

KAYNAK AÇIKLAMALARI:
{json.dumps(st.session_state.resources, ensure_ascii=False, indent=2)}

SAYISAL KAYNAK DEFTERİ:
{json.dumps(st.session_state.resource_ledger, ensure_ascii=False, indent=2)}

SON KAYNAK HAREKETLERİ:
{json.dumps(st.session_state.resource_audit[-20:], ensure_ascii=False, indent=2)}

ÖĞRENCİNİN ÖNCEKİ KARARLARI:
{full_decision_record()}
"""


# =========================================================
# MESAJ SINIFLANDIRMA
# =========================================================

def classify_message(message):
    """Bilgi talebini, açık yönetim talimatlarından ayırır."""
    text = re.sub(r"\s+", " ", str(message or "").casefold()).strip()

    question_markers = [
        "kaç", "ne kadar", "ne durumda", "hangi", "kim",
        "ne zaman", "nasıl", "neden", "niçin", "bilgi ver",
        "bilgi istiyorum", "rapor ver", "rapor istiyorum",
        "belirtir misin", "söyler misin", "öğrenmek istiyorum",
        "durumu nedir", "mevcut durum"
    ]
    action_words = [
        "görevlendir", "görevlendirilsin", "çağır", "çağrılsın",
        "başlat", "başlatılsın", "uygula", "uygulansın",
        "açıl", "açılsın", "talimat ver", "emrediyorum",
        "sağlansın", "koordine et", "koordine edilsin",
        "nakledilsin", "bildirilsin", "hazırlansın", "yapılsın",
        "yürütülsün", "derhal", "öncelik ver", "devreye alın",
        "devreye alınsın", "toplantı düzenle", "planla",
        "planlansın", "artır", "azalt", "güçlendir",
        "güçlendirilsin", "gönderilsin", "oluşturulsun",
        "uygulamaya alın", "kontrol edilsin", "temin edilsin"
    ]

    # Açık bir talimat varsa, soru eki içerse bile karar olarak sınıflandır.
    if any(word in text for word in action_words):
        return "Yönetim kararı"

    if "?" in text or any(word in text for word in question_markers):
        return "Bilgi / açıklama"

    return "Bilgi / açıklama"


# =========================================================
# GEMINI İSTEĞİ
# =========================================================

def ask_ai(prompt, retries=3):
    """Geçici servis hatalarında sınırlı üstel bekleme ile yeniden dener."""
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

            if any(term in error_text for term in [
                "429", "resource_exhausted", "quota"
            ]):
                if any(term in error_text for term in [
                    "per day", "perday", "requestsperday",
                    "free_tier_requests", "daily"
                ]):
                    raise RuntimeError(
                        "Gemini günlük ücretsiz kullanım kotası dolmuş. "
                        "Kota yenilendiğinde yeniden deneyebilirsiniz."
                    ) from exc
                raise RuntimeError(
                    "Gemini API istek sınırına ulaşıldı. "
                    "Birkaç dakika bekleyip yeniden deneyin."
                ) from exc

            transient = any(term in error_text for term in [
                "503", "500", "502", "504", "unavailable",
                "timeout", "timed out", "connection reset",
                "deadline_exceeded", "temporarily unavailable"
            ])
            if not transient or attempt >= retries:
                break

            # 2, 4 ve 8 saniyelik artan bekleme süreleri.
            time.sleep(2 ** (attempt + 1))

    raise RuntimeError(f"Gemini yanıtı alınamadı: {last_exception}")


# =========================================================
# JSON DURUM BLOĞU
# =========================================================

def extract_state_block(answer):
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


# =========================================================
# KRİZ OLAYI YÖNETİMİ
# =========================================================

def update_issue_records(incoming_issues):
    if not isinstance(incoming_issues, list):
        return

    current = st.session_state.issues

    by_title = {
        normalize_title(x.get("title")): x
        for x in current
    }

    for item in incoming_issues[:40]:
        if not isinstance(item, dict):
            continue

        title = str(item.get("title", "")).strip()[:160]

        if not title:
            continue

        key = normalize_title(title)

        status = item.get("status", "Açık")

        if status not in ISSUE_STATUSES:
            status = "Açık"

        update_text = str(
            item.get("latest_update", "Güncelleme yok")
        ).strip()[:500]

        source = str(
            item.get("source", "Simülasyon raporu")
        ).strip()[:100]

        existing = by_title.get(key)

        if existing:
            old_status = existing.get("status", "Açık")
            reopened_reason = str(
                item.get("reopened_reason", "")
            ).strip()

            # Statü geriye ancak açık ve somut bir bozulma gerekçesi varsa dönebilir.
            if old_status == "Çözüldü" and status != "Çözüldü":
                if len(reopened_reason) < 25:
                    status = "Çözüldü"

            elif old_status == "Kısmen kontrol altında" and status in ["Açık", "Müdahale ediliyor"]:
                if len(reopened_reason) < 25:
                    status = "Kısmen kontrol altında"

            elif old_status == "Müdahale ediliyor" and status == "Açık":
                if len(reopened_reason) < 25:
                    status = "Müdahale ediliyor"

            existing.update({
                "status": status,
                "latest_update": update_text,
                "source": source,
                "updated_turn": st.session_state.decision_count
            })

        else:
            # JSON'dan yüklenmiş kayıtlarda sayaç geride kalmış olabilir.
            existing_numbers = []
            for old_issue in current:
                match = re.search(r"(\d+)$", str(old_issue.get("issue_id", "")))
                if match:
                    existing_numbers.append(int(match.group(1)))
            st.session_state.issue_counter = max(
                st.session_state.issue_counter,
                max(existing_numbers, default=0)
            ) + 1

            record = {
                "issue_id": f"OLAY-{st.session_state.issue_counter:04d}",
                "title": title,
                "status": status,
                "latest_update": update_text,
                "source": source,
                "created_turn": st.session_state.decision_count,
                "updated_turn": st.session_state.decision_count
            }

            current.append(record)
            by_title[key] = record


# =========================================================
# KAYNAK DEFTERİ
# =========================================================

def update_resource_records(payload):
    if not isinstance(payload, dict):
        return

    incoming_resources = payload.get("resources")

    if isinstance(incoming_resources, dict):
        for key in [
            "personel", "yatak", "ekipman",
            "sarf_malzeme", "not"
        ]:
            value = incoming_resources.get(key)

            if isinstance(value, (str, int, float)) and not isinstance(value, bool):
                st.session_state.resources[key] = str(value)[:500]

    snapshot = payload.get("resource_snapshot")
    changes = payload.get("resource_changes")

    valid_snapshots = set()

    # Önce anlık görüntüler doğrulanır.
    if isinstance(snapshot, dict):
        for key in RESOURCE_KEYS:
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

                valid_snapshots.add(key)

    # Aynı turda snapshot bulunan kaynak için delta uygulanmaz.
    # Böylece çift sayım engellenir.
    if isinstance(changes, list):
        for item in changes[:20]:
            if not isinstance(item, dict):
                continue

            key = item.get("resource")
            delta = item.get("delta")

            evidence = str(
                item.get("evidence", "")
            ).strip()[:300]

            reason = str(
                item.get("reason", "")
            ).strip()[:160]

            if key not in RESOURCE_KEYS:
                continue

            if key in valid_snapshots:
                continue

            if (
                not isinstance(delta, int)
                or isinstance(delta, bool)
                or len(evidence) < 12
            ):
                continue

            # Aynı hareketin tekrar kaydedilmesini engelle.
            signature = hashlib.sha256(
                f"{st.session_state.decision_count}|{key}|"
                f"{delta}|{reason}|{evidence}".encode("utf-8")
            ).hexdigest()

            if any(
                x.get("signature") == signature
                for x in st.session_state.resource_audit
            ):
                continue

            balance = st.session_state.resource_ledger[key]
            current_qty = balance.get("quantity")

            if not isinstance(current_qty, int):
                st.session_state.resource_audit.append({
                    "signature": signature,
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
                continue

            balance["quantity"] = new_qty
            balance["evidence"] = evidence
            balance["updated_turn"] = st.session_state.decision_count

            st.session_state.resource_audit.append({
                "signature": signature,
                "resource": key,
                "delta": delta,
                "reason": reason,
                "evidence": evidence,
                "balance": new_qty,
                "turn": st.session_state.decision_count
            })

    st.session_state.resource_audit = (
        st.session_state.resource_audit[-100:]
    )


# =========================================================
# KARAR SONUÇ TAKİBİ
# =========================================================

def update_decision_followups(payload):
    if not isinstance(payload, dict):
        return

    followups = payload.get("decision_followups")

    if not isinstance(followups, list):
        return

    decisions = st.session_state.decision_history

    for followup in followups[:20]:
        if not isinstance(followup, dict):
            continue

        decision_id = str(
            followup.get("decision_id", "")
        ).strip()

        for decision in decisions:
            if decision.get("decision_id") == decision_id:
                decision["responsible_unit"] = str(
                    followup.get("responsible_unit", "")
                )[:150]

                decision["expected_outcome"] = str(
                    followup.get("expected_outcome", "")
                )[:300]

                decision["actual_outcome"] = str(
                    followup.get("actual_outcome", "")
                )[:500]

                decision["status"] = str(
                    followup.get("status", decision.get("status", "İzleniyor"))
                )[:80]

                decision["evaluation"] = str(
                    followup.get("evaluation", "")
                )[:500]

                break


def apply_state_update(payload):
    if not isinstance(payload, dict):
        return False

    update_issue_records(payload.get("issues"))
    update_resource_records(payload)
    update_decision_followups(payload)

    return True


# =========================================================
# JSON KAYIT VE GERİ YÜKLEME
# =========================================================

def export_simulation():
    data = {
        "version": "2.4.1",
        "exported_at": datetime.now().isoformat(),
        "student_name": st.session_state.student_name,
        "student_department": st.session_state.student_department,
        "scenario": st.session_state.scenario,
        "difficulty": st.session_state.difficulty,
        "started": st.session_state.started,
        "evaluated": st.session_state.evaluated,
        "start_time": (
            st.session_state.start_time.isoformat()
            if isinstance(st.session_state.start_time, datetime)
            else None
        ),
        "decision_count": st.session_state.decision_count,
        "decision_history": st.session_state.decision_history,
        "messages": st.session_state.messages,
        "issues": st.session_state.issues,
        "resources": st.session_state.resources,
        "resource_ledger": st.session_state.resource_ledger,
        "resource_audit": st.session_state.resource_audit,
        "issue_counter": st.session_state.issue_counter,
        "report": st.session_state.report,
        "simulation_id": st.session_state.simulation_id
    }

    return json.dumps(
        data,
        ensure_ascii=False,
        indent=2
    )


def import_simulation(uploaded_file):
    try:
        data = json.loads(
            uploaded_file.getvalue().decode("utf-8")
        )

        if not isinstance(data, dict):
            raise ValueError("Kayıt dosyası geçerli değil.")

        if data.get("version") not in ["2.3", "2.4", "2.4.1"]:
            raise ValueError("Desteklenmeyen kayıt dosyası sürümü.")

        required = [
            "student_name", "scenario", "messages",
            "decision_history", "issues"
        ]

        if not all(key in data for key in required):
            raise ValueError("Kayıt dosyasında gerekli bilgiler eksik.")

        if data["scenario"] not in SCENARIOS:
            raise ValueError("Kayıt dosyasındaki senaryo tanınmıyor.")

        reset_simulation()

        for key in [
            "student_name", "student_department", "scenario",
            "difficulty", "started", "evaluated",
            "decision_count", "decision_history", "messages",
            "issues", "resources", "resource_ledger",
            "resource_audit", "issue_counter", "report",
            "simulation_id"
        ]:
            if key in data:
                st.session_state[key] = data[key]

        if data.get("start_time"):
            try:
                st.session_state.start_time = datetime.fromisoformat(
                    data["start_time"]
                )
            except Exception:
                st.session_state.start_time = None

        # Eski sürüm kayıtlarını yeni alanlarla uyumlu hale getir.
        for decision in st.session_state.decision_history:
            if isinstance(decision, dict):
                decision.setdefault("responsible_unit", "")
                decision.setdefault("expected_outcome", "")
                decision.setdefault("actual_outcome", "")
                decision.setdefault("status", "İzleniyor")
                decision.setdefault("evaluation", "")

        issue_numbers = []
        for issue in st.session_state.issues:
            match = re.search(r"(\d+)$", str(issue.get("issue_id", "")))
            if match:
                issue_numbers.append(int(match.group(1)))

        st.session_state.issue_counter = max(
            st.session_state.issue_counter,
            max(issue_numbers, default=0)
        )

        if not st.session_state.simulation_id:
            st.session_state.simulation_id = "APIKRIZ-" + hashlib.sha256(
                str(datetime.now()).encode()
            ).hexdigest()[:10].upper()

        return True, "Simülasyon kaydı başarıyla yüklendi."

    
                except Exception as exc:
                    # Öğrencinin mesajını koru.
                    # Yeniden denemede mesaj ikinci kez eklenmez.
                    st.session_state.pending_request = {
                        "content": user_input,
                        "message_type": message_type,
                        "decision_id": current_decision_id
                    }

                    st.session_state.turn_busy = False
                    st.session_state.last_error = str(exc)

                    st.error(
                        f"Yanıt oluşturulamadı: {exc} "
                        "Mesajınız korunmuştur."
                    )

                    # Hata ekranını yenile ve yeniden deneme
                    # düğmesinin görünmesini sağla.
                    st.rerun()



# =========================================================
# BAŞARI KARNESİ - PUANLAMA
# =========================================================

def extract_report_json(answer):
    start_tag = "<APIKRIZ_REPORT>"
    end_tag = "</APIKRIZ_REPORT>"

    start = answer.find(start_tag)

    if start == -1:
        raise ValueError("Başarı raporu JSON formatında alınamadı.")

    content_start = start + len(start_tag)
    end = answer.find(end_tag, content_start)

    if end == -1:
        raise ValueError("Başarı raporu tamamlanmamış.")

    raw = answer[content_start:end].strip()
    return json.loads(raw)


def build_final_report(report_data):
    scores = report_data.get("scores", {})

    validated_scores = {}

    for criterion in CRITERIA:
        value = scores.get(criterion, 0)

        try:
            value = int(round(float(value)))
        except Exception:
            value = 0

        validated_scores[criterion] = max(0, min(100, value))

    weighted_total = sum(
        validated_scores[key] * weight
        for key, weight in CRITERIA.items()
    ) / 100

    lines = [
        "# APIKRIZ ÖĞRENCİ BAŞARI KARNESİ",
        "",
        f"**Öğrenci:** {st.session_state.student_name}",
        f"**Bölüm:** {st.session_state.student_department}",
        f"**Senaryo:** {st.session_state.scenario}",
        f"**Zorluk:** {st.session_state.difficulty}",
        "",
        "# Genel Başarı Puanı",
        f"## {weighted_total:.1f} / 100",
        "",
        "Bu puan, altı yetkinlik alanındaki puanların ağırlıklı toplamıdır.",
        "",
        "# Yetkinlik Alanları"
    ]

    details = report_data.get("details", {})

    for criterion, weight in CRITERIA.items():
        detail = details.get(criterion, {})

        if not isinstance(detail, dict):
            detail = {}

        lines.extend([
            "",
            f"## {criterion} — {validated_scores[criterion]}/100",
            f"**Ağırlık:** %{weight}",
            f"**Gerekçe:** {detail.get('reason', 'Belirtilmedi')}",
            f"**Güçlü yön:** {detail.get('strength', 'Belirtilmedi')}",
            f"**Gelişim alanı:** {detail.get('improvement', 'Belirtilmedi')}"
        ])

    for title, key in [
        ("Stratejik Yönetim Becerileri", "strategic"),
        ("Kritik Karar Hataları", "mistakes"),
        ("Başarılı Davranışlar", "successes"),
        ("Gelişim Önerileri", "recommendations"),
        ("Alternatif Yönetim Yaklaşımı", "alternatives"),
        ("Akademik Eğitmen Görüşü", "instructor_comment")
    ]:
        lines.extend([
            "",
            f"# {title}",
            str(report_data.get(key, "Bu bölüm için değerlendirme oluşturulmadı."))
        ])

    lines.extend([
        "",
        "# Genel Sonuç",
        f"**Ağırlıklı başarı puanı: {weighted_total:.1f}/100**",
        "",
        "Bu rapor eğitim ve simülasyon amacıyla hazırlanmıştır."
    ])

    return "\n".join(lines)


# =========================================================
# BAŞLIK
# =========================================================

st.markdown(
    '<div class="main-title">🏥 APIkriz</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Akıllı Yapay Zekâ Destekli Dijital Sağlık Kriz Yönetimi Platformu</div>',
    unsafe_allow_html=True
)

st.caption(
    "Sürüm 2.4.1 | Geliştirilmiş Karar Takibi, Kriz Hafızası ve Hata Yönetimi"
)

st.divider()


# =========================================================
# YAN PANEL
# =========================================================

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
        st.write(st.session_state.student_name)
        st.caption(st.session_state.student_department)

    st.divider()

    st.subheader("Kriz Senaryoları")

    selected = st.selectbox(
        "Senaryo seçiniz",
        list(SCENARIOS.keys()),
        disabled=st.session_state.started
    )

    difficulty_options = ["Başlangıç", "Orta", "İleri"]

    difficulty_index = difficulty_options.index(
        st.session_state.difficulty
    )

    selected_difficulty = st.selectbox(
        "Kriz zorluk seviyesi",
        difficulty_options,
        index=difficulty_index,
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

    st.subheader("Simülasyon Kaydı")

    uploaded_record = st.file_uploader(
        "Önceki simülasyon kaydını yükle",
        type=["json"],
        disabled=st.session_state.started
    )

    if uploaded_record is not None:
        if st.button("📂 Kaydı Yükle", use_container_width=True):
            success, message = import_simulation(uploaded_record)

            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

    st.divider()
    st.caption("APIkriz | 2026")


# =========================================================
# ANA PANEL
# =========================================================

st.header("Kriz Simülasyon Merkezi")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Simülasyon Durumu",
        "Aktif" if st.session_state.started else "Hazır"
    )

with col2:
    st.metric(
        "Verilen Yönetim Kararları",
        st.session_state.decision_count
    )

with col3:
    st.metric(
        "Kriz Zorluk Seviyesi",
        st.session_state.difficulty if st.session_state.started
        else selected_difficulty
    )

st.markdown("""
<div class="card">
<b>APIkriz Akıllı Simülasyon Motoru</b><br><br>
Bu platformda hastane yöneticisi rolünü üstlenecek,
gerçekçi kriz senaryolarında stratejik kararlar vereceksiniz.
Yapay zekâ kararlarınızı analiz edecek, kriz olaylarını ve kaynakları
takip edecek, kararlarınızın sonuçlarını değerlendirecektir.
</div>
""", unsafe_allow_html=True)


# =========================================================
# SİMÜLASYON BAŞLATMA
# =========================================================

if not st.session_state.started:

    st.subheader("Yeni Eğitim Simülasyonu")

    st.warning(SCENARIOS[selected])

    st.info(DIFFICULTIES[selected_difficulty])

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
            st.session_state.difficulty = selected_difficulty
            st.session_state.start_time = datetime.now()
            st.session_state.decision_count = 0
            st.session_state.decision_history = []
            st.session_state.issues = []
            st.session_state.resources = fresh_resources()
            st.session_state.resource_ledger = fresh_resource_ledger()
            st.session_state.resource_audit = []
            st.session_state.issue_counter = 0
            st.session_state.pending_request = None

            st.session_state.simulation_id = (
                "APIKRIZ-" +
                hashlib.sha256(
                    str(datetime.now()).encode()
                ).hexdigest()[:10].upper()
            )

            opening = f"""
Sayın {st.session_state.student_name},

APIkriz dijital kriz yönetimi simülasyonuna hoş geldiniz.

Bugün {selected} senaryosunda hastane yöneticisi olarak görev yapacaksınız.

Zorluk seviyeniz: {selected_difficulty}

{SCENARIOS[selected]}

Kriz koordinatörünüz olarak ilk gelişmeleri aktaracağım.
İlk yönetim kararınızı bekliyorum.
"""

            st.session_state.messages = [
                {"role": "assistant", "content": opening}
            ]

            st.rerun()


# =========================================================
# KRİZ MOTORU
# =========================================================

if st.session_state.started:

    st.divider()
    st.subheader("📡 Canlı Kriz Koordinasyon Merkezi")

    st.success("Simülasyon aktif. Kriz koordinatörü bağlantıda.")

    st.progress(
        min(st.session_state.decision_count / 8, 1.0),
        text=f"Karar aşaması: {st.session_state.decision_count} / 8"
    )

    st.caption(
        "Sekiz karar aşaması önerilen eğitim hedefidir. "
        "Simülasyon daha erken tamamlanabilir."
    )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if not st.session_state.evaluated:

        pending = st.session_state.pending_request
        retry_requested = False

        if pending:
            st.warning(
                "Önceki mesaj Gemini'den yanıt alınamadığı için beklemede. "
                "Mesajınız korunmuştur; yeniden denediğinizde ikinci kez eklenmeyecektir."
            )
            retry_requested = st.button(
                "↻ Önceki mesajı yeniden dene",
                type="primary",
                use_container_width=True
            )
            user_input = pending.get("content") if retry_requested else None
            is_retry = bool(retry_requested)
        else:
            user_input = st.chat_input(
                "Yönetim kararınızı, talimatınızı veya bilgi talebinizi yazın..."
            )
            is_retry = False

        if user_input:
            if len(user_input.strip()) < 5:
                st.warning("Lütfen mesajınızı biraz daha ayrıntılı yazın.")
            elif st.session_state.turn_busy:
                st.warning("Önceki işlem devam ediyor.")
            else:
                message_type = (
                    pending.get("message_type") if is_retry
                    else classify_message(user_input)
                )
                current_turn = st.session_state.decision_count + (
                    1 if message_type == "Yönetim kararı" else 0
                )
                current_decision_id = (
                    f"KARAR-{current_turn:03d}"
                    if message_type == "Yönetim kararı" else None
                )

                st.session_state.turn_busy = True

                if not is_retry:
                    st.session_state.messages.append({
                        "role": "user",
                        "content": user_input
                    })

                history = build_history()

                prompt = f"""
SEN APIKRIZ PLATFORMUNUN YAPAY ZEKÂ KRİZ KOORDİNATÖRÜSÜN.

ÖĞRENCİ: {st.session_state.student_name}
BÖLÜM: {st.session_state.student_department}
SENARYO: {st.session_state.scenario}
ZORLUK: {st.session_state.difficulty}

SENARYO TANIMI:
{SCENARIOS[st.session_state.scenario]}

ZORLUK TALİMATLARI:
{DIFFICULTIES[st.session_state.difficulty]}

ÖĞRENCİNİN SON MESAJ TÜRÜ:
{message_type}

SON KARAR NUMARASI:
{current_decision_id or "Bu mesaj yönetim kararı değildir."}

ÖNCEKİ KONUŞMA:
{history}

YAPILANDIRILMIŞ MEVCUT HAFIZA:
{state_summary()}

GÖREVİN:
1. Öğrencinin mesajını dikkatle değerlendir.
2. Bilgi talebi ise doğrudan bilgi ver; otomatik olarak yönetim kararı sayma.
3. Yönetim kararı ise kararın güçlü ve zayıf yönlerini değerlendir.
4. Talimatların uygulanıp uygulanmadığını ayırt et; uygulanmamış talimatı uygulanmış kabul etme.
5. Önceki olayların durumunu tutarlı biçimde takip et; çözülmüş olayı gerekçesiz yeniden açma.
6. Önceki kararların gecikmiş sonuçlarını gerektiğinde göster.
7. Kaynak miktarlarını uydurma; bilinmeyen miktarları bilinmiyor olarak belirt.
8. Öğrencinin kararlarının olumsuz sonuçlarını da gerçekçi biçimde göster.
9. Zorluk seviyesine uygun yeni gelişmeler üret.
10. Öğrenciye her durumda haklı olduğunu söyleme; liderlik, koordinasyon ve önceliklendirmeyi değerlendir.
11. Gerçek tıbbi tedavi talimatı verme. Klinik kararları yetkili sağlık personeline bırak.

KARAR TAKİBİ:
Karar varsa sorumlu birim, beklenen sonuç, gerçekleşen sonuç, uygulama durumu,
gecikme/aksama nedeni ve karar değerlendirmesini JSON alanlarına yaz.
Karar numarası: {current_decision_id or "Yok"}
Karar takip statüsü şu değerlerden biri olsun: "İzleniyor", "Devam ediyor",
"Kısmen tamamlandı", "Tamamlandı", "Gecikmede", "Engellendi".
Sorumlu birimi ve beklenen sonucu boş bırakmamaya çalış; ancak bilinmiyorsa
uydurma ve "Belirlenecek" yaz.

GÖRÜNÜR YANIT BAŞLIKLARI:
- Kararınızın değerlendirilmesi
- Sahadaki olumlu ve olumsuz sonuçlar
- Önceki kararların sonuçları
- Yeni gelişmeler
- Ortaya çıkan riskler
- Çözülmesi gereken sorunlar
- Yeni yönetim kararınız

DİL: Türkçe, profesyonel, kurumsal ve gerçekçi.
Öğrenciye "Sayın Yöneticim" diye hitap et.

Yanıtın sonuna kullanıcıya gösterilmeyecek JSON durum bloğu ekle.

<APIKRIZ_STATE>
{{
  "issues": [
    {{
      "title": "Olay başlığı",
      "status": "Açık",
      "latest_update": "Son gelişme",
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
  "resource_changes": [],
  "decision_followups": [
    {{
      "decision_id": "{current_decision_id or 'YOK'}",
      "responsible_unit": "",
      "expected_outcome": "",
      "actual_outcome": "",
      "status": "İzleniyor",
      "evaluation": ""
    }}
  ]
}}
</APIKRIZ_STATE>

JSON KURALLARI:
- Geçerli JSON üret.
- Mevcut olayları koru ve güncelle; aynı olay için yeni kayıt oluşturma.
- Olay statüleri yalnızca "Açık", "Müdahale ediliyor", "Kısmen kontrol altında", "Çözüldü" olsun.
- Bir olayın statüsünü geriye alıyorsan reopened_reason alanında somut gerekçe yaz.
- Bilinmeyen kaynak miktarlarında quantity=null kullan.
- Snapshot miktarları açık rapor kanıtına dayanmalı.
- Snapshot ile aynı kaynağa ait delta hareketini aynı turda birlikte gönderme.
- resource_changes yalnızca bu turda gerçekleşen net değişimleri içermeli.
- Aynı kaynak hareketini sonraki turlarda tekrar gönderme.
- decision_followups yalnızca mevcut karar geçmişindeki karar numaralarını güncellemeli.
- Son mesaj bilgi talebiyse yeni yönetim kararı kaydı üretme.
- Uygulanmamış kararı tamamlanmış gösterme.
"""

                try:
                    with st.spinner("Kriz koordinatörü gelişmeleri değerlendiriyor..."):
                        answer = ask_ai(prompt)

                    visible_answer, state_payload = extract_state_block(answer)

                    # Durum değişiklikleri tek işlem gibi uygulanır.
                    state_keys = [
                        "decision_count", "decision_history", "issues",
                        "resources", "resource_ledger", "resource_audit",
                        "issue_counter"
                    ]
                    state_backup = {
                        key: deepcopy(st.session_state[key])
                        for key in state_keys
                    }

                    try:
                        if message_type == "Yönetim kararı":
                            st.session_state.decision_history.append({
                                "decision_id": current_decision_id,
                                "type": "Yönetim kararı",
                                "decision": user_input,
                                "responsible_unit": "",
                                "expected_outcome": "",
                                "actual_outcome": "",
                                "status": "İzleniyor",
                                "evaluation": visible_answer[:1500],
                                "time": datetime.now().strftime("%d.%m.%Y %H:%M"),
                                "state_updated": isinstance(state_payload, dict)
                            })
                            st.session_state.decision_count = current_turn

                        if isinstance(state_payload, dict):
                            apply_state_update(state_payload)
                        else:
                            st.session_state.last_error = (
                                "Yanıt alındı ancak yapılandırılmış kriz hafızası "
                                "bu turda güncellenemedi. Karar ve sohbet kaydı korundu."
                            )

                    except Exception:
                        for key, value in state_backup.items():
                            st.session_state[key] = value
                        raise

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": visible_answer
                    })
                    st.session_state.pending_request = None
                    st.session_state.last_error = (
                        None if isinstance(state_payload, dict)
                        else st.session_state.last_error
                    )
                    st.session_state.turn_busy = False
                    st.rerun()

                except Exception as exc:
                    # Öğrencinin mesajını silme. Yeniden deneme aynı mesajı
                    # ikinci kez konuşma geçmişine eklemeden işler.
                    st.session_state.pending_request = {
                        "content": user_input,
                        "message_type": message_type,
                        "decision_id": current_decision_id
                    }
                    st.session_state.turn_busy = False
                    st.session_state.last_error = str(exc)
                    st.error(
                        f"Yanıt oluşturulamadı: {exc} "
                        "Mesajınız korunmuştur. Yeniden dene düğmesini kullanabilirsiniz."
                    )


    if st.session_state.last_error:
        st.warning(st.session_state.last_error)


    # =====================================================
    # YAPILANDIRILMIŞ KRİZ HAFIZASI
    # =====================================================

    st.divider()
    st.subheader("🧠 Yapılandırılmış Kriz Hafızası")

    st.caption(
        "Kayıtlar bu Streamlit oturumu boyunca tutulur. "
        "JSON dosyası indirerek simülasyonunuzu saklayabilirsiniz. "
        "Bu kayıtlar gerçek hastane envanteri değildir."
    )

    tab1, tab2, tab3 = st.tabs([
        "Kriz Olayları",
        "Kaynak Durumu",
        "Karar Sonuçları"
    ])

    with tab1:

        if st.session_state.issues:

            for issue in st.session_state.issues:

                with st.container(border=True):

                    st.markdown(
                        f"**{issue.get('issue_id')} · {issue.get('title')}**"
                    )

                    status = issue.get("status", "Açık")

                    if status == "Çözüldü":
                        st.success(status)
                    elif status in ["Müdahale ediliyor", "Kısmen kontrol altında"]:
                        st.warning(status)
                    else:
                        st.error(status)

                    st.write(issue.get("latest_update", ""))

                    st.caption(
                        f"Kaynak: {issue.get('source', '')} | "
                        f"Son güncelleme turu: {issue.get('updated_turn', 0)}"
                    )

        else:
            st.info("Henüz yapılandırılmış kriz olayı kaydı bulunmuyor.")


    with tab2:

        st.markdown("### Kaynakların Metinsel Durumu")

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

        st.divider()
        st.markdown("### Sayısal Kaynak Defteri")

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
                st.write(f"**{label}:** Sayısal miktar doğrulanmadı.")
            else:
                st.write(
                    f"**{label}:** {qty} {entry.get('unit', '')}"
                )

                st.caption(
                    f"Dayanak: {entry.get('evidence', '')}"
                )

        if st.session_state.resource_audit:

            with st.expander("Kaynak hareket kayıtları"):

                for event in reversed(
                    st.session_state.resource_audit[-20:]
                ):

                    st.write(
                        f"Tur {event['turn']} · {event['resource']} · "
                        f"Değişim: {event['delta']:+} · "
                        f"Bakiye: {event['balance']}"
                    )

                    st.caption(
                        f"{event['reason']} | {event['evidence']}"
                    )


    with tab3:

        decisions = get_decisions()

        if decisions:

            for item in decisions:

                with st.container(border=True):

                    st.markdown(
                        f"**{item.get('decision_id')} · {item.get('time')}**"
                    )

                    st.write(item.get("decision", ""))

                    st.write(
                        f"**Sorumlu birim:** "
                        f"{item.get('responsible_unit') or 'Henüz belirlenmedi'}"
                    )

                    st.write(
                        f"**Beklenen sonuç:** "
                        f"{item.get('expected_outcome') or 'Henüz belirlenmedi'}"
                    )

                    st.write(
                        f"**Gerçekleşen sonuç:** "
                        f"{item.get('actual_outcome') or 'Henüz raporlanmadı'}"
                    )

                    st.info(
                        f"Uygulama durumu: {item.get('status', 'İzleniyor')}"
                    )

                    st.caption(
                        item.get("evaluation", "")
                    )

        else:
            st.info("Henüz yönetim kararı kaydedilmedi.")


    # =====================================================
    # KARAR GEÇMİŞİ
    # =====================================================

    with st.expander("📋 Tüm Mesaj ve Yönetim Kararları"):

        for item in st.session_state.messages:

            role = (
                "ÖĞRENCİ"
                if item["role"] == "user"
                else "KRİZ KOORDİNATÖRÜ"
            )

            st.markdown(f"**{role}**")
            st.write(item["content"])
            st.divider()


    # =====================================================
    # SİMÜLASYON KAYDINI İNDİR
    # =====================================================

    st.divider()
    st.subheader("💾 Simülasyon Kaydı")

    st.write(
        "Simülasyonunuzu JSON dosyası olarak bilgisayarınıza kaydedebilir, "
        "daha sonra ana ekrandan yükleyerek devam edebilirsiniz."
    )

    st.download_button(
        label="📥 Simülasyon Kaydını İndir",
        data=export_simulation(),
        file_name=(
            f"APIkriz_{st.session_state.student_name.replace(' ', '_')}_"
            f"{st.session_state.simulation_id}.json"
        ),
        mime="application/json",
        use_container_width=True
    )


    # =====================================================
    # PERFORMANS DEĞERLENDİRMESİ
    # =====================================================

    st.divider()
    st.subheader("🎓 Öğrenci Performans Değerlendirmesi")

    st.write(
        "Simülasyon tamamlandığında kararlarınız altı yetkinlik "
        "alanında ayrı ayrı puanlanacaktır."
    )

    for criterion, weight in CRITERIA.items():
        st.write(f"• {criterion}: %{weight}")

    if not st.session_state.evaluated:

        if st.button(
            "🏆 Simülasyonu Bitir ve Ayrıntılı Karnemi Oluştur",
            type="primary",
            use_container_width=True
        ):

            decisions = get_decisions()

            if len(decisions) < 2:

                st.warning(
                    "Başarı karnesi için en az iki yönetim kararı vermelisiniz."
                )

            else:

                evaluation_prompt = f"""
Sen sağlık yönetimi ve kriz yönetimi alanında akademik değerlendiricisin.

ÖĞRENCİ:
{st.session_state.student_name}

BÖLÜM:
{st.session_state.student_department}

SENARYO:
{st.session_state.scenario}

ZORLUK:
{st.session_state.difficulty}

YÖNETİM KARARLARI VE SONUÇLARI:
{full_decision_record()}

YAPILANDIRILMIŞ KRİZ HAFIZASI:
{state_summary()}

Öğrenciyi 6 yetkinlik alanında 0-100 arasında puanla.

Ağırlıklar:
- Kriz Yönetimi: %25
- Karar Verme: %20
- Liderlik: %15
- İnsan Kaynakları Yönetimi: %15
- Kurumsal İletişim: %10
- Kaynak Yönetimi: %15

Puanları yalnızca öğrencinin gerçek yönetim kararlarına dayandır.
Simülasyonun kurgusal sonuçlarını öğrencinin doğrudan başarısı sayma.
Uygulanmamış talimatı başarı olarak değerlendirme.
Zorluk seviyesini dikkate al.
Her alan için gerekçe, güçlü yön ve gelişim alanı yaz.
Somut karar örneklerine atıfta bulun.
Öğrencinin adaptif liderliğini değerlendir.

Yalnızca aşağıdaki etiketler arasında geçerli JSON üret:

<APIKRIZ_REPORT>
{{
  "scores": {{
    "Kriz Yönetimi": 0,
    "Karar Verme": 0,
    "Liderlik": 0,
    "İnsan Kaynakları Yönetimi": 0,
    "Kurumsal İletişim": 0,
    "Kaynak Yönetimi": 0
  }},
  "details": {{
    "Kriz Yönetimi": {{
      "reason": "",
      "strength": "",
      "improvement": ""
    }},
    "Karar Verme": {{
      "reason": "",
      "strength": "",
      "improvement": ""
    }},
    "Liderlik": {{
      "reason": "",
      "strength": "",
      "improvement": ""
    }},
    "İnsan Kaynakları Yönetimi": {{
      "reason": "",
      "strength": "",
      "improvement": ""
    }},
    "Kurumsal İletişim": {{
      "reason": "",
      "strength": "",
      "improvement": ""
    }},
    "Kaynak Yönetimi": {{
      "reason": "",
      "strength": "",
      "improvement": ""
    }}
  }},
  "strategic": "",
  "mistakes": "",
  "successes": "",
  "recommendations": "",
  "alternatives": "",
  "instructor_comment": ""
}}
</APIKRIZ_REPORT>

JSON dışında açıklama yazma.
"""

                try:

                    with st.spinner(
                        "Akademik başarı karneniz hazırlanıyor..."
                    ):

                        raw_report = ask_ai(evaluation_prompt)

                    report_data = extract_report_json(raw_report)

                    report = build_final_report(report_data)

                    st.session_state.report = report
                    st.session_state.evaluated = True

                    st.rerun()

                except Exception as exc:

                    st.error(
                        f"Başarı karnesi oluşturulamadı: {exc}"
                    )


# =========================================================
# BAŞARI KARNESİ
# =========================================================

if st.session_state.report:

    st.divider()
    st.header("🏆 APIkriz Öğrenci Başarı Karnesi")

    st.success(
        "Simülasyon tamamlandı. Ayrıntılı performans raporunuz hazır."
    )

    st.markdown(st.session_state.report)

    st.download_button(
        label="📥 Başarı Karnesini İndir",
        data=st.session_state.report,
        file_name="APIkriz_Basari_Karnesi.md",
        mime="text/markdown",
        use_container_width=True
    )


# =========================================================
# YENİ SİMÜLASYON
# =========================================================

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
    "APIkriz © 2026 | Dijital Sağlık Kriz Yönetimi Platformu | Sürüm 2.4.1"
)

st.caption(
    "Eğitim ve simülasyon amaçlıdır. Gerçek klinik kararların yerini almaz."
)
