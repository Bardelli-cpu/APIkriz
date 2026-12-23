import streamlit as st
from google import genai
from datetime import datetime
import json
import re
import time
import hashlib
from copy import deepcopy

# =========================================================
# APIKRIZ 2.4.3
# Karar Takibi | Kriz Hafızası | Kaynak Kontrolü
# Zorluk Seviyeleri | Başarı Karnesi | JSON Kayıt
# Geliştirilmiş Gemini Hata Yönetimi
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
    "Açık", "Müdahale ediliyor", "Kısmen kontrol altında", "Çözüldü"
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


def fresh_metrics():
    return {
        "patient_total": None, "wait_green_min": None, "wait_yellow_min": None,
        "red_patients": None, "beds_total": None, "beds_occupied": None,
        "beds_available": None, "stretchers_total": None,
        "stretchers_occupied": None, "stretchers_available": None,
        "clinical_staff_active": None, "security_staff_active": None,
        "on_call_active": None, "on_call_resting": None,
        "evidence": "", "updated_turn": 0
    }


def fresh_staffing_ledger():
    return {
        "clinical_staff": {"quantity": None, "evidence": ""},
        "security_staff": {"quantity": None, "evidence": ""},
        "on_call_active": {"quantity": None, "evidence": ""},
        "on_call_resting": {"quantity": None, "evidence": ""}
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
    "turn_busy": False,
    "simulation_id": None,
    "baseline_metrics": None,
    "current_metrics": fresh_metrics(),
    "staffing_ledger": fresh_staffing_ledger(),
    "dof_actions": [],
    "aar_record": {"status": "Planlanmadı", "date": "", "participants": [], "findings": [], "owner": ""},
    "open_risks": [],
    "closure_requested": False,
    "closure_approved": False,
    "closure_note": ""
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

OPERASYONEL GÖSTERGELER, PERSONEL AYRIMI, DÖF VE KAPANIŞ:
{json.dumps(operational_summary(), ensure_ascii=False, indent=2)}
"""


def _valid_nonnegative_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def update_operational_register(payload):
    if not isinstance(payload, dict):
        return

    metrics = payload.get("operational_metrics")
    if isinstance(metrics, dict):
        numeric_keys = [
            "patient_total", "wait_green_min", "wait_yellow_min", "red_patients",
            "beds_total", "beds_occupied", "beds_available", "stretchers_total",
            "stretchers_occupied", "stretchers_available", "clinical_staff_active",
            "security_staff_active", "on_call_active", "on_call_resting"
        ]
        current = dict(st.session_state.current_metrics)
        changed = False
        for key in numeric_keys:
            value = metrics.get(key)
            if _valid_nonnegative_int(value):
                current[key] = value
                changed = True
        evidence = str(metrics.get("evidence", "")).strip()[:500]
        if evidence:
            current["evidence"] = evidence
        if changed:
            current["updated_turn"] = st.session_state.decision_count
            st.session_state.current_metrics = current
            if st.session_state.baseline_metrics is None:
                st.session_state.baseline_metrics = fresh_metrics()
            baseline = dict(st.session_state.baseline_metrics)
            for key in numeric_keys:
                if baseline.get(key) is None and current.get(key) is not None:
                    baseline[key] = current[key]
            if not baseline.get("evidence") and evidence:
                baseline["evidence"] = evidence
            st.session_state.baseline_metrics = baseline

    staffing = payload.get("staffing_breakdown")
    if isinstance(staffing, dict):
        for key in st.session_state.staffing_ledger:
            item = staffing.get(key)
            if isinstance(item, dict):
                qty = item.get("quantity")
                evidence = str(item.get("evidence", "")).strip()[:300]
                if _valid_nonnegative_int(qty) and len(evidence) >= 8:
                    st.session_state.staffing_ledger[key] = {
                        "quantity": qty, "evidence": evidence
                    }

    incoming_dof = payload.get("dof_actions")
    if isinstance(incoming_dof, list):
        existing = {x.get("dof_id"): x for x in st.session_state.dof_actions}
        for item in incoming_dof[:30]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title", "")).strip()[:180]
            if not title:
                continue
            dof_id = str(item.get("dof_id", "")).strip()[:30]
            if not dof_id:
                dof_id = "DOF-" + hashlib.sha256(normalize_title(title).encode()).hexdigest()[:8].upper()
            status = str(item.get("status", "Planlandı")).strip()
            if status not in ["Planlandı", "Devam ediyor", "Tamamlandı", "Doğrulandı"]:
                status = "Planlandı"
            record = {
                "dof_id": dof_id, "title": title,
                "responsible_unit": str(item.get("responsible_unit", "")).strip()[:120],
                "target_date": str(item.get("target_date", "")).strip()[:40],
                "status": status,
                "verification": str(item.get("verification", "")).strip()[:400],
                "updated_turn": st.session_state.decision_count
            }
            if dof_id in existing:
                old = existing[dof_id]
                if old.get("status") in ["Tamamlandı", "Doğrulandı"] and status not in ["Tamamlandı", "Doğrulandı"]:
                    record["status"] = old["status"]
                old.update(record)
            else:
                st.session_state.dof_actions.append(record)

    risks = payload.get("open_risks")
    if isinstance(risks, list):
        st.session_state.open_risks = [
            str(x).strip()[:300] for x in risks[:30] if str(x).strip()
        ]

    aar = payload.get("aar_record")
    if isinstance(aar, dict):
        status = str(aar.get("status", "")).strip()
        if status in ["Planlanmadı", "Planlandı", "Gerçekleştirildi"]:
            current_aar = st.session_state.aar_record
            current_aar["status"] = status
            current_aar["date"] = str(aar.get("date", "")).strip()[:60]
            current_aar["participants"] = [
                str(x)[:100] for x in aar.get("participants", [])[:20]
            ] if isinstance(aar.get("participants"), list) else []
            current_aar["findings"] = [
                str(x)[:300] for x in aar.get("findings", [])[:20]
            ] if isinstance(aar.get("findings"), list) else []
            current_aar["owner"] = str(aar.get("owner", "")).strip()[:120]

    closure = payload.get("closure")
    if isinstance(closure, dict):
        st.session_state.closure_requested = bool(closure.get("requested", False))
        st.session_state.closure_note = str(closure.get("note", "")).strip()[:500]


def operational_summary():
    return {
        "baseline": st.session_state.baseline_metrics or {},
        "current": st.session_state.current_metrics,
        "staffing": st.session_state.staffing_ledger,
        "open_risks": st.session_state.open_risks,
        "dof_actions": st.session_state.dof_actions,
        "aar": st.session_state.aar_record,
        "closure_requested": st.session_state.closure_requested,
        "closure_approved": st.session_state.closure_approved
    }



# =========================================================
# MESAJ SINIFLANDIRMA
# =========================================================

def classify_message(message):
    """Açık bilgi sorularını karardan ayırır; yalnızca belirgin talimatları karar sayar."""
    text = re.sub(r"\s+", " ", str(message or "").casefold()).strip()

    question_patterns = [
        r"\?", r"\bkaç\b", r"\bne kadar\b", r"\bne durumda\b",
        r"\bkim(ler)?\b", r"\bhangi\b", r"\bnerede\b",
        r"\bne zaman\b", r"\bnasıl\b", r"\bmi\b", r"\bmı\b",
        r"\bmu\b", r"\bmü\b", r"\bbilgi(\s+ver|\s+ist|\s+al)"
    ]

    explicit_actions = [
        r"\bgörevlendir\w*\b", r"\bçağır\w*\b", r"\bbaşlat\w*\b",
        r"\buygula\w*\b", r"\baç(?:ılsın|ın|ınsın|alım)?\b",
        r"\bkoordine\s+et\w*\b", r"\bnaklet\w*\b",
        r"\bbildirilsin\b", r"\bhazırlansın\b", r"\byapılsın\b",
        r"\byürütülsün\b", r"\bdevreye\s+al\w*\b",
        r"\böncelik\s+ver\w*\b", r"\btoplantı\s+düzenle\w*\b",
        r"\bplanla(?:n|nacak|nsın)?\b", r"\bartır\w*",
        r"\bazalt\w*\b", r"\bgüçlendir\w*\b", r"\bsağlansın\b",
        r"\btalimat\s+ver\w*\b", r"\bemrediyorum\b"
    ]

    has_action = any(re.search(pattern, text) for pattern in explicit_actions)
    has_question = any(re.search(pattern, text) for pattern in question_patterns)

    if has_action and not (
        has_question
        and not re.search(r"\b(derhal|hemen|ivedilikle)\b", text)
    ):
        return "Yönetim kararı"

    return "Bilgi / açıklama"


# =========================================================
# GEMINI İSTEĞİ - 2.4.3
# =========================================================

def ask_ai(prompt, retries=3):
    """Gemini isteğini geçici servis hatalarında artan bekleme ile yineler."""

    if client is None:
        raise RuntimeError(
            "Gemini bağlantısı kurulamadı. "
            "Streamlit Secrets içindeki GEMINI_API_KEY ayarını kontrol edin."
        )

    last_exception = None
    wait_times = [2, 5, 10]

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

            # 429: kota veya istek sınırı
            if (
                "429" in error_text
                or "resource_exhausted" in error_text
                or "quota" in error_text
            ):

                daily_quota = any(term in error_text for term in [
                    "per day",
                    "perday",
                    "requestsperday",
                    "free_tier_requests",
                    "daily"
                ])

                if daily_quota:
                    raise RuntimeError(
                        "Gemini günlük ücretsiz kullanım kotası dolmuş. "
                        "Kota yenilendiğinde tekrar deneyebilirsiniz."
                    ) from exc

                if attempt < retries:
                    time.sleep(
                        wait_times[min(attempt, len(wait_times) - 1)]
                    )
                    continue

                raise RuntimeError(
                    "Gemini API istek sınırına ulaşıldı. "
                    "Bir süre bekleyip tekrar deneyin."
                ) from exc

            # 500/503 ve geçici bağlantı sorunları
            transient = any(term in error_text for term in [
                "503",
                "500",
                "unavailable",
                "high demand",
                "timeout",
                "timed out",
                "connection reset",
                "internal server error",
                "service unavailable"
            ])

            if transient and attempt < retries:
                time.sleep(
                    wait_times[min(attempt, len(wait_times) - 1)]
                )
                continue

            if transient:
                raise RuntimeError(
                    "Gemini sunucuları şu anda yoğun. "
                    "2, 5 ve 10 saniyelik otomatik yeniden denemeler "
                    "sonuç vermedi. Birkaç dakika sonra tekrar deneyin."
                ) from exc

            raise RuntimeError(
                f"Gemini yanıtı alınamadı: {exc}"
            ) from exc

    raise RuntimeError(
        f"Gemini yanıtı alınamadı: {last_exception}"
    )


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

            if old_status == "Çözüldü" and status != "Çözüldü":
                if len(reopened_reason) < 25:
                    status = "Çözüldü"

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
            st.session_state.issue_counter += 1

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

    fields = {
        "responsible_unit": 150,
        "expected_outcome": 300,
        "actual_outcome": 500,
        "status": 80,
        "evaluation": 500
    }

    decisions = st.session_state.decision_history

    for followup in followups[:20]:
        if not isinstance(followup, dict):
            continue

        decision_id = str(
            followup.get("decision_id", "")
        ).strip()

        if not decision_id:
            continue

        for decision in decisions:
            if decision.get("decision_id") == decision_id:
                for field, limit in fields.items():
                    value = followup.get(field)

                    if value is None:
                        continue

                    value = str(value).strip()

                    if value:
                        decision[field] = value[:limit]

                break


def apply_state_update(payload):
    if not isinstance(payload, dict):
        return False

    update_issue_records(payload.get("issues"))
    update_resource_records(payload)
    update_decision_followups(payload)
    update_operational_register(payload)

    return True


# =========================================================
# JSON KAYIT VE GERİ YÜKLEME
# =========================================================

def export_simulation():
    data = {
        "version": "2.4.3",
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
        "simulation_id": st.session_state.simulation_id,
        "baseline_metrics": st.session_state.baseline_metrics,
        "current_metrics": st.session_state.current_metrics,
        "staffing_ledger": st.session_state.staffing_ledger,
        "dof_actions": st.session_state.dof_actions,
        "aar_record": st.session_state.aar_record,
        "open_risks": st.session_state.open_risks,
        "closure_requested": st.session_state.closure_requested,
        "closure_approved": st.session_state.closure_approved,
        "closure_note": st.session_state.closure_note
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

        if data.get("version") not in [
            "2.3", "2.4", "2.4.1", "2.4.2", "2.4.3"
        ]:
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
            "simulation_id", "baseline_metrics", "current_metrics",
            "staffing_ledger", "dof_actions", "aar_record", "open_risks",
            "closure_requested", "closure_approved", "closure_note"
        ]:
            if key in data:
                st.session_state[key] = data[key]

        for issue in st.session_state.issues:
            if issue.get("status") not in ISSUE_STATUSES:
                issue["status"] = "Açık"

        if data.get("start_time"):
            try:
                st.session_state.start_time = datetime.fromisoformat(
                    data["start_time"]
                )
            except Exception:
                st.session_state.start_time = None

        if not st.session_state.simulation_id:
            st.session_state.simulation_id = "APIKRIZ-" + hashlib.sha256(
                str(datetime.now()).encode()
            ).hexdigest()[:10].upper()

        return True, "Simülasyon kaydı başarıyla yüklendi."

    except Exception as exc:
        return False, f"Kayıt yüklenemedi: {exc}"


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
    "Sürüm 2.4.3 | Karar Takibi, Kriz Hafızası ve Geliştirilmiş Gemini Hata Yönetimi"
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
            st.session_state.baseline_metrics = None
            st.session_state.current_metrics = fresh_metrics()
            st.session_state.staffing_ledger = fresh_staffing_ledger()
            st.session_state.dof_actions = []
            st.session_state.aar_record = {"status": "Planlanmadı", "date": "", "participants": [], "findings": [], "owner": ""}
            st.session_state.open_risks = []
            st.session_state.closure_requested = False
            st.session_state.closure_approved = False
            st.session_state.closure_note = ""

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

    if st.session_state.closure_approved:
        st.success("Kriz resmen kapatıldı. Simülasyon kayıt ve değerlendirme aşamasında.")
    else:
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

    if not st.session_state.evaluated and not st.session_state.closure_approved:

        user_input = st.chat_input(
            "Yönetim kararınızı, talimatınızı veya bilgi talebinizi yazın..."
        )

        if user_input:

            if len(user_input.strip()) < 5:
                st.warning("Lütfen mesajınızı biraz daha ayrıntılı yazın.")

            elif st.session_state.turn_busy:
                st.warning("Önceki işlem devam ediyor.")

            else:

                message_type = classify_message(user_input)

                st.session_state.turn_busy = True

                st.session_state.messages.append({
                    "role": "user",
                    "content": user_input
                })

                if message_type == "Yönetim kararı":
                    st.session_state.decision_count += 1

                current_decision_id = (
                    f"KARAR-{st.session_state.decision_count:03d}"
                    if message_type == "Yönetim kararı"
                    else None
                )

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
4. Talimatların uygulanıp uygulanmadığını ayırt et.
5. Uygulanmamış talimatı uygulanmış kabul etme.
6. Önceki olayların durumunu tutarlı biçimde takip et.
7. Çözülmüş olayı gerekçesiz yeniden açma.
8. Önceki kararların gecikmiş sonuçlarını gerektiğinde göster.
9. Kaynak miktarlarını uydurma.
10. Öğrencinin kararlarının olumsuz sonuçlarını da gerçekçi biçimde göster.
11. Zorluk seviyesine uygun yeni gelişmeler üret.
12. Öğrenciye her durumda haklı olduğunu söyleme.
13. Öğrencinin liderlik yaklaşımını, koordinasyonunu ve önceliklendirmesini değerlendir.
14. Gerçek tıbbi tedavi talimatı verme. Klinik kararları yetkili sağlık personeline bırak.

KARAR TAKİBİ:

Öğrencinin son mesajı bir yönetim kararı ise bu karar için:
- Sorumlu birimi,
- Beklenen sonucu,
- Gerçekleşen sonucu,
- Uygulama durumunu,
- Gecikme veya aksama nedenini,
- Kararın değerlendirmesini
takip et.

Karar numarası: {current_decision_id or "Yok"}

Görünür yanıtında şu başlıkları kullan:

- Kararınızın değerlendirilmesi
- Sahadaki olumlu ve olumsuz sonuçlar
- Önceki kararların sonuçları
- Yeni gelişmeler
- Ortaya çıkan riskler
- Çözülmesi gereken sorunlar
- Yeni yönetim kararınız

DİL:
Türkçe, profesyonel, kurumsal ve gerçekçi.
Öğrenciye "Sayın Yöneticim" diye hitap et.

YANITIN SONUNA kullanıcıya gösterilmeyecek bir JSON durum bloğu ekle.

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
  "operational_metrics": {{
    "patient_total": null, "wait_green_min": null, "wait_yellow_min": null,
    "red_patients": null, "beds_total": null, "beds_occupied": null,
    "beds_available": null, "stretchers_total": null, "stretchers_occupied": null,
    "stretchers_available": null, "clinical_staff_active": null,
    "security_staff_active": null, "on_call_active": null, "on_call_resting": null,
    "evidence": "Bu turdaki raporun kısa dayanağı"
  }},
  "staffing_breakdown": {{
    "clinical_staff": {{"quantity": null, "evidence": ""}},
    "security_staff": {{"quantity": null, "evidence": ""}},
    "on_call_active": {{"quantity": null, "evidence": ""}},
    "on_call_resting": {{"quantity": null, "evidence": ""}}
  }},
  "dof_actions": [],
  "aar_record": {{"status": "Planlanmadı", "date": "", "participants": [], "findings": [], "owner": ""}},
  "open_risks": [],
  "closure": {{"requested": false, "note": ""}},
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

JSON kuralları:
- Geçerli JSON üret.
- Mevcut olayları koru ve güncelle.
- Aynı olay için yeni kayıt oluşturma.
- Olay durumunu Açık, Müdahale ediliyor, Kısmen kontrol altında veya Çözüldü seçeneklerinden biriyle belirt.
- Bilinmeyen miktarlarda quantity=null kullan.
- Snapshot miktarları açık rapor kanıtına dayanmalı.
- Snapshot ile aynı kaynağa ait delta hareketini aynı turda birlikte gönderme.
- resource_changes yalnızca bu turda gerçekleşen net değişimleri içermeli.
- Aynı kaynak hareketini sonraki turlarda tekrar gönderme.
- decision_followups yalnızca mevcut karar geçmişindeki karar numaralarını güncellemeli.
- Bilgi talebi mesajında yeni bir yönetim kararı kaydı üretme.
- Uygulanmamış kararı tamamlanmış olarak gösterme.
- İlk kanıtlı sayısal ölçüm her gösterge için başlangıç referansıdır; başlangıç değerini değiştirme.
- operational_metrics yalnızca açıkça raporlanan sayıları içersin; bilinmeyenlerde null kullan.
- Sağlık personeli, güvenlik, aktif icapçı ve dinlenmedeki icapçıyı ayrı kategorilerde tut.
- Yatak ve sedye toplam, dolu/kullanımda ve boş/hazır değerlerini ayrı ver; aritmetik tutarlılığı kontrol et.
- DÖF kayıtlarında sorumlu birim, hedef tarih, durum ve doğrulama ölçütü belirt.
- AAR yapılmadıysa Gerçekleştirildi deme; planlandıysa tarih ve katılımcıları belirt.
- Açık riskleri open_risks listesinde tut; risk yoksa boş liste ver.
- closure.requested yalnızca kapanış koşulları sağlanmışsa true olabilir. Model kapanışı onaylayamaz.
- Zaman bilgisini mevcut simülasyon akışına göre tutarlı kullan.
"""

                try:

                    with st.spinner(
                        "Kriz koordinatörü gelişmeleri değerlendiriyor..."
                    ):
                        answer = ask_ai(prompt)

                    visible_answer, state_payload = extract_state_block(answer)

                    new_decision_added = False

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
                            "state_updated": False
                        })

                        new_decision_added = True

                    if isinstance(state_payload, dict):
                        state_backup = {
                            key: deepcopy(st.session_state[key])
                            for key in [
                                "issues",
                                "resources",
                                "resource_ledger",
                                "resource_audit",
                                "issue_counter",
                                "decision_history"
                            ]
                        }

                        try:
                            apply_state_update(state_payload)

                            if new_decision_added:
                                st.session_state.decision_history[-1]["state_updated"] = True

                        except Exception:
                            for key, value in state_backup.items():
                                st.session_state[key] = value
                            raise

                    else:
                        st.session_state.last_error = (
                            "Bu turda yapılandırılmış hafıza güncellenemedi. "
                            "Sohbet yanıtı kaydedildi."
                        )

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": visible_answer
                    })

                    st.session_state.last_error = (
                        None
                        if isinstance(state_payload, dict)
                        else st.session_state.last_error
                    )

                    st.session_state.turn_busy = False
                    st.rerun()

                except Exception as exc:

                    # Kullanıcının mesajını geçmişte koru.
                    # Servis hatasında mesaj silinmez.

                    if message_type == "Yönetim kararı":
                        st.session_state.decision_history = [
                            item for item in st.session_state.decision_history
                            if item.get("decision_id") != current_decision_id
                        ]

                        st.session_state.decision_count = max(
                            0,
                            st.session_state.decision_count - 1
                        )

                    st.session_state.turn_busy = False
                    st.session_state.last_error = str(exc)

                    st.error(f"Yanıt oluşturulamadı: {exc}")

                    st.info(
                        "Mesajınız konuşma geçmişinde korundu. "
                        "Servis normale döndüğünde kararınızı yeniden gönderebilirsiniz."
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

                    elif status in [
                        "Müdahale ediliyor",
                        "Kısmen kontrol altında"
                    ]:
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
    # OPERASYONEL GÖSTERGELER, DÖF VE KAPANIŞ KONTROLÜ
    # =====================================================

    st.divider()
    st.subheader("📊 Operasyonel Gösterge ve Kurumsal Öğrenme Kaydı")
    baseline = st.session_state.baseline_metrics or {}
    current = st.session_state.current_metrics or {}
    metric_labels = [
        ("patient_total", "Toplam hasta"),
        ("wait_green_min", "Yeşil alan bekleme (dk)"),
        ("wait_yellow_min", "Sarı alan bekleme (dk)"),
        ("red_patients", "Kırmızı alan hasta"),
        ("beds_available", "Boş/hazır yatak"),
        ("stretchers_available", "Boş/hazır sedye")
    ]
    rows = []
    for key, label in metric_labels:
        before, after = baseline.get(key), current.get(key)
        if before is not None or after is not None:
            rows.append({
                "Gösterge": label,
                "İlk kayıt": before if before is not None else "—",
                "Son kayıt": after if after is not None else "—"
            })
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)
        st.caption("İlk kayıt, her gösterge için ilk kanıtlı sayısal değerdir; geriye dönük değiştirilmez.")
    else:
        st.info("Henüz doğrulanmış sayısal operasyonel gösterge kaydı bulunmuyor.")

    with st.expander("Personel dağılımı ve kategorik kaynak kaydı"):
        for key, label in [
            ("clinical_staff", "Aktif sağlık personeli"),
            ("security_staff", "Aktif güvenlik"),
            ("on_call_active", "Görevdeki icapçı"),
            ("on_call_resting", "Dinlenmedeki icapçı")
        ]:
            entry = st.session_state.staffing_ledger.get(key, {})
            qty = entry.get("quantity")
            st.write(f"**{label}:** {qty if qty is not None else 'Doğrulanmadı'}")
            if entry.get("evidence"):
                st.caption(entry["evidence"])

    with st.expander("Düzeltici ve Önleyici Faaliyetler (DÖF)"):
        if st.session_state.dof_actions:
            for item in st.session_state.dof_actions:
                st.markdown(f"**{item['dof_id']} · {item['title']}**")
                st.write(
                    f"Sorumlu: {item.get('responsible_unit') or 'Belirtilmedi'} | "
                    f"Hedef: {item.get('target_date') or 'Belirtilmedi'} | "
                    f"Durum: {item.get('status', 'Planlandı')}"
                )
                if item.get("verification"):
                    st.caption("Doğrulama: " + item["verification"])
        else:
            st.info("Henüz yapılandırılmış DÖF kaydı bulunmuyor.")

    with st.expander("Olay Sonrası Değerlendirme (AAR)"):
        aar = st.session_state.aar_record
        st.write(f"**Durum:** {aar.get('status', 'Planlanmadı')}")
        st.write(f"**Tarih:** {aar.get('date') or 'Belirtilmedi'}")
        st.write(f"**Sorumlu:** {aar.get('owner') or 'Belirtilmedi'}")
        if aar.get("participants"):
            st.write("**Katılımcılar:** " + ", ".join(aar["participants"]))
        for finding in aar.get("findings", []):
            st.write("• " + finding)

    st.subheader("Kriz Kapanış Kontrolü")
    if st.session_state.open_risks:
        st.warning("Açık risk kaydı bulunduğu için kriz kapanışı onaylanamaz.")
        for risk in st.session_state.open_risks:
            st.write("• " + risk)
    elif not st.session_state.closure_requested:
        st.info("Yapay zekâ henüz resmî kapanış talebi oluşturmadı. Kapanış koşullarını doğrulamasını isteyin.")
    elif not st.session_state.closure_approved:
        all_issues_closed = all(
            item.get("status") == "Çözüldü"
            for item in st.session_state.issues
        )
        aar_ready = st.session_state.aar_record.get("status") in [
            "Planlandı", "Gerçekleştirildi"
        ]
        if not all_issues_closed:
            st.warning("Kriz olaylarının tamamı Çözüldü durumunda değil. Kapanış onayı bekletiliyor.")
        elif not aar_ready:
            st.warning("Olay Sonrası Değerlendirme toplantısı en azından planlanmadan kapanış onayı verilemez.")
        else:
            st.warning("Kapanış önerildi; nihai onay yöneticiye aittir.")
            if st.button("Kriz Kapanışını Onayla", type="primary", use_container_width=True):
                st.session_state.closure_approved = True
                st.session_state.closure_note = st.session_state.closure_note or "Yönetici tarafından onaylandı."
                st.rerun()
    else:
        st.success("Kriz kapanışı yönetici tarafından onaylandı.")
        st.caption(st.session_state.closure_note)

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
    "APIkriz © 2026 | Dijital Sağlık Kriz Yönetimi Platformu | Sürüm 2.4.3"
)

st.caption(
    "Eğitim ve simülasyon amaçlıdır. Gerçek klinik kararların yerini almaz."
)
