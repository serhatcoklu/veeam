"""
Veeam ONE Neural AI Copilot Engine (Bilingual TR / EN)
- Conversational local engine (greetings, entity lookup for VMs/Jobs/Datastores/Rules,
  specific operational intents, smart fallback — never blindly dumps telemetry on "merhaba")
- Optional real LLM backend (Google Gemini, OpenAI, or Local Ollama) fed with live telemetry
"""

import re
import ssl
import json
import urllib.request
import urllib.error
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

_ssl_ctx = ssl.create_default_context()
_ssl_ctx.check_hostname = False
_ssl_ctx.verify_mode = ssl.CERT_NONE


def _bytes_to_gb(val: Optional[float]) -> float:
    if not val:
        return 0.0
    return round(float(val) / (1024 ** 3), 2)


def _status_tr(st: str) -> str:
    m = {
        "passed": "Geçti",
        "notimplemented": "Uygulanmadı",
        "failed": "Başarısız",
        "error": "Hata",
        "warning": "Uyarı",
        "unabletocheck": "Kontrol Edilemedi",
        "success": "Başarılı",
        "poweredon": "Açık",
        "poweredoff": "Kapalı",
        "connected": "Bağlı",
        "notresponding": "Yanıt Vermiyor",
        "disconnected": "Bağlantı Kesik",
        "resolved": "Çözümlendi",
        "healthy": "Sağlıklı",
    }
    return m.get(str(st or "").lower(), str(st or "-"))


def _build_compact_telemetry_context(vone: Dict[str, Any], ai: Dict[str, Any], lang: str) -> str:
    k = ai.get("kpis", {})
    lic = vone.get("license") or {}
    ctx = {
        "health_score": ai.get("overall_health_score"),
        "health_label": ai.get("health_label"),
        "kpis": k,
        "license": {
            "company": lic.get("company"),
            "package": lic.get("package"),
            "instances": lic.get("instances"),
            "expirationDate": lic.get("expirationDate"),
        },
        "unprotected_vms": [u.get("name") for u in ai.get("unprotected_vms_list", [])],
        "vsphere_vms": [
            {
                "name": v.get("name"),
                "powerState": v.get("powerState"),
                "cpu": v.get("cpuCount"),
                "ram_gb": round((v.get("memorySizeMb") or 0) / 1024, 1),
                "ips": (v.get("guestIpAddresses") or [])[:2],
                "os": v.get("guestOs"),
            }
            for v in (vone.get("vsphere_vms") or [])[:25]
        ],
        "jobs": [
            {
                "name": j.get("name"),
                "status": j.get("status"),
                "platform": j.get("platform"),
                "lastRun": j.get("lastRun"),
                "lastSec": j.get("lastRunDurationSec"),
                "avgSec": j.get("avgDurationSec"),
                "transferGB": _bytes_to_gb(j.get("lastTransferredDataBytes")),
            }
            for j in (vone.get("vm_backup_jobs") or [])[:25]
        ],
        "repositories": ai.get("repo_forecasts", []),
        "extra_jobs": ai.get("extra_jobs", []),
        "proxies": ai.get("proxies_list", []),
        "job_schedules": ai.get("job_schedules", []),
        "datastores": [
            {
                "name": d.get("name"),
                "type": d.get("type"),
                "state": d.get("connectionState"),
                "cap_gb": _bytes_to_gb(d.get("capacityBytes")),
                "free_gb": _bytes_to_gb(d.get("freeSpaceBytes")),
            }
            for d in (vone.get("vsphere_datastores") or [])
        ],
        "hosts": [
            {
                "name": h.get("name"),
                "model": f"{h.get('vendor','')} {h.get('model','')}".strip(),
                "cores": h.get("cpuCoreCount"),
                "cpuMhz": h.get("cpuUsageMhz"),
                "ramUsedGB": round((h.get("memoryUsageMb") or 0) / 1024, 1),
                "ramTotalGB": round((h.get("memorySizeBytes") or 0) / (1024 ** 3), 1),
            }
            for h in (vone.get("vsphere_hosts") or [])
        ],
        "failed_best_practices": [
            {"name": b.get("bestPracticeName"), "group": b.get("group"), "status": b.get("status")}
            for b in (vone.get("best_practices") or [])
            if str(b.get("status", "")).lower() in ("failed", "violation", "error", "notimplemented", "warning")
        ][:15],
        "anomalies": [
            {"id": a.get("id"), "severity": a.get("severity"), "title": a.get("title"), "action": a.get("action")}
            for a in (ai.get("anomalies") or [])[:8]
        ],
        "alarms": [
            {"name": a.get("name"), "status": a.get("status"), "object": (a.get("alarmSource") or {}).get("objectName"), "desc": a.get("description")}
            for a in (vone.get("alarms") or [])[:10]
        ],
    }
    return json.dumps(ctx, ensure_ascii=False)


def call_external_llm(
    question: str,
    vone: Dict[str, Any],
    ai: Dict[str, Any],
    lang: str,
    cfg: Dict[str, Any],
    history: Optional[List[Dict[str, str]]] = None,
) -> Optional[str]:
    provider = str(cfg.get("llm_provider") or "builtin").lower().strip()
    if provider == "builtin":
        return None

    api_key = str(cfg.get("llm_api_key") or "").strip()
    model = str(cfg.get("llm_model") or "").strip()
    endpoint = str(cfg.get("llm_endpoint") or "").strip().rstrip("/")

    if provider in ("gemini", "openai") and not api_key:
        return None

    en = (lang == "en")
    sys_prompt = (
        "You are Veeam ONE Neural AI Copilot, a helpful, concise, natural conversational infrastructure & backup expert. "
        "Respond strictly in English. If the user greets you or makes small talk, respond warmly and briefly without dumping telemetry. "
        "When they ask about their environment, use the live Veeam ONE JSON telemetry below accurately."
        if en else
        "Sen Veeam ONE Yapay Zeka Asistanısın. Doğal, samimi, net ve uzman bir yedekleme/altyapı asistanı olarak yalnızca Türkçe yanıt ver. "
        "Kullanıcı selam verirse veya sohbet ederse tüm telemetriyi dökme, kısa ve doğal yanıt ver. "
        "Altyapı, VM, iş, depo, güvenlik veya lisans sorulduğunda aşağıdaki canlı Veeam ONE JSON telemetrisinden kesin verilerle yanıtla."
    )
    context_json = _build_compact_telemetry_context(vone, ai, lang)
    full_system = f"{sys_prompt}\n\nLIVE_VEEAM_ONE_TELEMETRY_JSON:\n{context_json}"
    recent = (history or [])[-6:]

    try:
        if provider == "gemini":
            mdl = model or "gemini-2.5-flash"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{mdl}:generateContent?key={api_key}"
            contents = []
            for h in recent:
                role = "model" if h.get("role") == "ai" else "user"
                contents.append({"role": role, "parts": [{"text": str(h.get("text", ""))[:1000]}]})
            contents.append({"role": "user", "parts": [{"text": question}]})
            body = json.dumps({
                "system_instruction": {"parts": [{"text": full_system}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.4, "maxOutputTokens": 1000},
            }).encode("utf-8")
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, context=_ssl_ctx, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["candidates"][0]["content"]["parts"][0]["text"]

        if provider == "openai":
            mdl = model or "gpt-4o-mini"
            url = f"{endpoint or 'https://api.openai.com/v1'}/chat/completions"
            msgs = [{"role": "system", "content": full_system}]
            for h in recent:
                msgs.append({"role": "assistant" if h.get("role") == "ai" else "user", "content": str(h.get("text", ""))[:1000]})
            msgs.append({"role": "user", "content": question})
            body = json.dumps({"model": mdl, "messages": msgs, "temperature": 0.4, "max_tokens": 1000}).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                method="POST",
            )
            with urllib.request.urlopen(req, context=_ssl_ctx, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["choices"][0]["message"]["content"]

        if provider == "ollama":
            mdl = model or "llama3.1"
            url = f"{endpoint or 'http://127.0.0.1:11434'}/api/chat"
            msgs = [{"role": "system", "content": full_system}]
            for h in recent:
                msgs.append({"role": "assistant" if h.get("role") == "ai" else "user", "content": str(h.get("text", ""))[:1000]})
            msgs.append({"role": "user", "content": question})
            body = json.dumps({"model": mdl, "messages": msgs, "stream": False}).encode("utf-8")
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, context=_ssl_ctx, timeout=35) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["message"]["content"]
    except Exception:
        return None
    return None


def _has_word(q: str, words: List[str]) -> bool:
    for w in words:
        if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", q):
            return True
    return False


def answer_copilot(
    question: str,
    vone: Dict[str, Any],
    ai: Dict[str, Any],
    lang: str = "tr",
    cfg: Optional[Dict[str, Any]] = None,
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    en = (lang == "en")
    q_raw = (question or "").strip()
    q = q_raw.lower()
    kpis = ai.get("kpis", {})

    # 1) Try external LLM first if user configured Gemini / OpenAI / Ollama
    if cfg and str(cfg.get("llm_provider", "builtin")).lower() != "builtin":
        llm_reply = call_external_llm(q_raw, vone, ai, lang, cfg, history)
        if llm_reply:
            return {"answer": llm_reply, "highlights": [], "engine": cfg.get("llm_provider")}

    # 2) Natural Greetings, Small Talk & Meta Help
    greeting_words = [
        "merhaba", "selam", "slm", "mrb", "günaydın", "gunaydin", "iyi günler", "iyi gunler",
        "iyi akşamlar", "iyi aksamlar", "tünaydın", "hello", "hi", "hey", "good morning", "good evening"
    ]
    howru_words = ["nasılsın", "nasilsin", "naber", "ne haber", "keyifler nasıl", "how are you", "what's up", "whats up"]
    thanks_words = ["teşekkür", "tesekkur", "sağol", "sagol", "eyvallah", "thanks", "thank you", "thx", "süpersin", "harikasın"]
    bye_words = ["görüşürüz", "gorusuruz", "hoşça kal", "hoscakal", "bye", "goodbye", "iyi çalışmalar"]
    who_words = ["kimsin", "nesin", "adın ne", "ne yapabilirsin", "yardım", "yardim", "neler sorabilirim", "who are you", "what can you do", "help"]

    is_short = len(q.split()) <= 5

    if is_short and _has_word(q, greeting_words):
        score = ai.get("overall_health_score", "--")
        unp_n = kpis.get("unprotected_vms", 0)
        if en:
            ans = (
                f"Hello! 👋 I'm **Veeam ONE Operations Assistant**.\n\n"
                f"Your environment is currently monitored live (Health Score: **{score}/100**).\n"
                f"How can I help you today? You can ask me about a specific VM, backup job, S3 repository, replication, license expiry, or security rule."
            )
        else:
            extra = f", şu an **{unp_n} yedeksiz VM** dikkat bekliyor" if unp_n > 0 else ""
            ans = (
                f"Merhaba! 👋 Ben **Veeam ONE Operasyon Asistanı**.\n\n"
                f"Altyapınızı canlı olarak takip ediyorum (Genel Sağlık Skoru: **{score}/100**{extra}).\n"
                f"Size nasıl yardımcı olabilirim? Örn: belirli bir VM adını, yedekleme/replikasyon işini, S3 deposunu, lisans bitiş tarihini veya güvenlik kurallarını sorabilirsiniz."
            )
        return {"answer": ans, "highlights": [], "engine": "builtin"}

    if is_short and any(w in q for w in howru_words):
        if en:
            ans = f"Doing great, thanks for asking! 😊 I'm actively watching **{kpis.get('jobs_total',0)} backup jobs** and **{kpis.get('sensors_total',0)} hardware sensors** in real time. What would you like to check?"
        else:
            ans = f"Teşekkür ederim, harikayım! 😊 Arka planda **{kpis.get('jobs_total',0)} yedekleme işini** ve **{kpis.get('sensors_total',0)} donanım sensörünü** canlı izliyorum. Bugün sistemde neye bakalım?"
        return {"answer": ans, "highlights": [], "engine": "builtin"}

    if is_short and any(w in q for w in thanks_words):
        ans = "You're very welcome! 😊 Let me know anytime you want to inspect another VM, job, alarm, or security rule." if en else "Rica ederim! 😊 Başka bir VM, yedekleme işi, alarm veya güvenlik kuralı hakkında sorunuz olursa her zaman buradayım."
        return {"answer": ans, "highlights": [], "engine": "builtin"}

    if is_short and any(w in q for w in bye_words):
        ans = "See you later! I'll keep watching your Veeam ONE infrastructure in the background. 👋" if en else "Görüşmek üzere! Ben arka planda Veeam ONE altyapınızı izlemeye devam ediyorum. 👋"
        return {"answer": ans, "highlights": [], "engine": "builtin"}

    if any(w in q for w in who_words):
        sample_vm = (vone.get("vsphere_vms") or [{}])[0].get("name", "sta0")
        sample_ds = (vone.get("vsphere_datastores") or [{}])[0].get("name", "datastore1")
        if en:
            ans = (
                "🤖 **I am Veeam ONE Operations Assistant.** Here's what you can ask me:\n"
                f"• **Specific VM lookup:** *\"What is the status of {sample_vm}?\"*\n"
                f"• **Datastore, S3 & Capacity:** *\"Check {sample_ds}\"* or *\"When will storage fill up?\"*\n"
                "• **Copy, Replication & SureBackup:** *\"Show S3, Backup Copy and Replication status\"*\n"
                "• **Security & Rules:** *\"What is the 3-2-1 rule status?\"* or *\"Is MFA enabled?\"*\n"
                "• **Jobs, RPO & License:** *\"Which jobs failed?\"*, *\"When does my license expire?\"*\n"
                "• **Hardware & Alarms:** *\"ESXi CPU/RAM and sensor issues\"*"
            )
        else:
            ans = (
                "🤖 **Ben Veeam ONE Operasyon Asistanıyım.** Bana canlı sisteminiz hakkında şunları sorabilirsiniz:\n"
                f"• **Tekil VM sorgulama:** *\"{sample_vm} ne durumda?\"*\n"
                f"• **Datastore, S3 & Depo Kapasitesi:** *\"{sample_ds} durumu nedir?\"* veya *\"Depo ne zaman dolar?\"*\n"
                "• **Copy, Replikasyon & SureBackup:** *\"S3, Backup Copy ve Replikasyon durumu nedir?\"*\n"
                "• **Güvenlik Kuralları:** *\"3-2-1 kuralı ne durumda?\"*, *\"MFA veya e-posta bildirimi açık mı?\"*\n"
                "• **Yedekleme İşleri, RPO & Lisans:** *\"Hangi işler hatalı?\"*, *\"Lisansım ne zaman bitiyor?\"*\n"
                "• **Donanım, Sensörler & Alarmlar:** *\"ESXi CPU/RAM ve sensör sorunları neler?\"*"
            )
        return {"answer": ans, "highlights": [], "engine": "builtin"}

    # 3) Entity-Specific Lookup (Exact VM, Job, Datastore, or Security Rule mentioned by name!)
    # 3a) Specific VM Lookup
    vsphere_vms = vone.get("vsphere_vms") or []
    protected_vms = vone.get("protected_vms") or []
    prot_by_name = {str(v.get("name", "")).lower(): v for v in protected_vms if v.get("name")}
    matched_vms = []
    seen_vm_names = set()
    for vm in vsphere_vms:
        nm = str(vm.get("name") or "")
        if len(nm) >= 3 and _has_word(q, [nm.lower()]):
            matched_vms.append(("vsphere", vm))
            seen_vm_names.add(nm.lower())
    for pv in protected_vms:
        nm = str(pv.get("name") or "")
        if len(nm) >= 3 and nm.lower() not in seen_vm_names and _has_word(q, [nm.lower()]):
            matched_vms.append(("protected", pv))
            seen_vm_names.add(nm.lower())

    if matched_vms:
        lines = ["🖥️ **VM Canlı Tanı Raporu**" if not en else "🖥️ **Live VM Diagnostic Report**"]
        for src_kind, vm in matched_vms[:4]:
            nm = vm.get("name", "-")
            if src_kind == "vsphere":
                pinfo = prot_by_name.get(nm.lower())
                is_prot = bool((vm.get("vmProtectionJobUids") or []) or vm.get("lastProtectedDate") or pinfo)
                ips = ", ".join([ip for ip in (vm.get("guestIpAddresses") or []) if ":" not in ip][:2]) or "-"
                ram_gb = round((vm.get("memorySizeMb") or 0) / 1024, 1)
                pwr = vm.get("powerState") if en else _status_tr(vm.get("powerState", ""))
                if en:
                    lines.append(f"\n• **{nm}** ({pwr}) — {vm.get('cpuCount')} vCPU / {ram_gb} GB RAM | IP: `{ips}` | OS: {vm.get('guestOs') or '-'}")
                    lines.append(f"  - **Backup Status:** {'✅ Protected' if is_prot else '⚠️ UNPROTECTED (Not in any backup job!)'}")
                    if pinfo:
                        lines.append(f"  - **Job:** `{pinfo.get('jobName')}` | **Last Backup:** {pinfo.get('lastProtectedDate')}")
                else:
                    lines.append(f"\n• **{nm}** ({pwr}) — {vm.get('cpuCount')} vCPU / {ram_gb} GB RAM | IP: `{ips}` | İşletim Sistemi: {vm.get('guestOs') or '-'}")
                    lines.append(f"  - **Yedekleme Durumu:** {'✅ Korunuyor' if is_prot else '⚠️ YEDEKSİZ (Hiçbir yedekleme işinde değil!)'}")
                    if pinfo:
                        lines.append(f"  - **Yedekleme İşi:** `{pinfo.get('jobName')}` | **Son Yedek:** {pinfo.get('lastProtectedDate')}")
                for gd in (vm.get("guestDisks") or []):
                    cap = gd.get("capacityBytes") or 0
                    free = gd.get("freeSpaceBytes") or 0
                    pct = round(((cap - free) / cap) * 100, 1) if cap > 0 else 0
                    lines.append(f"  - Disk `{gd.get('name')}`: {'%' + str(pct) + ' dolu' if not en else str(pct) + '% used'} ({_bytes_to_gb(free)} GB {'boş' if not en else 'free'})")
            else:
                if en:
                    lines.append(f"\n• **{nm}** ({vm.get('platform')}) — Job: `{vm.get('jobName')}` | Source: {_bytes_to_gb(vm.get('usedSourceSizeBytes'))} GB | Last Backup: {vm.get('lastProtectedDate')}")
                else:
                    lines.append(f"\n• **{nm}** ({vm.get('platform')}) — İş: `{vm.get('jobName')}` | Kaynak: {_bytes_to_gb(vm.get('usedSourceSizeBytes'))} GB | Son Yedek: {vm.get('lastProtectedDate')}")
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 3b) Specific Backup Job Lookup
    jobs = vone.get("vm_backup_jobs") or []
    matched_jobs = [j for j in jobs if len(str(j.get("name") or "")) >= 4 and str(j.get("name")).lower() in q]
    if matched_jobs:
        lines = ["⚡ **Yedekleme İşi Detay Analizi**" if not en else "⚡ **Backup Job Detailed Analysis**"]
        for j in matched_jobs[:4]:
            st = j.get("status") if en else _status_tr(j.get("status", ""))
            lines.append(
                f"• **{j.get('name')}** ({j.get('platform')}) — {'Durum' if not en else 'Status'}: **{st}** | "
                f"{'Son Çalışma' if not en else 'Last Run'}: `{j.get('lastRun') or '-'}` | "
                f"{'Süre' if not en else 'Duration'}: {j.get('lastRunDurationSec',0)}s / {'Ort' if not en else 'Avg'} {j.get('avgDurationSec',0)}s | "
                f"{'Aktarım' if not en else 'Transfer'}: {_bytes_to_gb(j.get('lastTransferredDataBytes'))} GB"
            )
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 3c) Specific Datastore Lookup
    datastores = vone.get("vsphere_datastores") or []
    matched_ds = [d for d in datastores if len(str(d.get("name") or "")) >= 4 and str(d.get("name")).lower() in q]
    if matched_ds or any(w in q for w in ["datastore", "veri deposu", "nfs", "vmfs", "erişilemiyor", "notresponding"]):
        target_ds = matched_ds or datastores
        lines = ["🗄️ **vSphere Veri Deposu (Datastore) Durumu**" if not en else "🗄️ **vSphere Datastore Status**"]
        for d in target_ds:
            st = d.get("connectionState") if en else _status_tr(d.get("connectionState", ""))
            cap = _bytes_to_gb(d.get("capacityBytes"))
            free = _bytes_to_gb(d.get("freeSpaceBytes"))
            if cap > 0:
                used_pct = round(((cap - free) / cap) * 100, 1)
                lines.append(f"• **{d.get('name')}** ({d.get('type')}) — **{st}** | {cap} GB ({free} GB {'boş' if not en else 'free'}, {'%' + str(used_pct) if not en else str(used_pct) + '%'})")
            else:
                lines.append(f"• **{d.get('name')}** ({d.get('type')}) — ⚠️ **{st}** ({'Kapasite okunamıyor / erişim yok' if not en else 'Capacity unavailable / unreachable'})")
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 3d) Specific Security Rule Lookup (ASLR, 3-2-1, MFA, SSH, SELinux, Email, FIPS, SMB, Secure Boot, PostgreSQL, Firewall)
    rule_terms = [
        "aslr", "3-2-1", "321", "mfa", "ssh", "selinux", "fips", "smbv1", "smbv3", "smb",
        "secure boot", "postgresql", "e-posta", "eposta", "email", "mail", "firewall",
        "güvenlik duvarı", "auditd", "syncookies", "reverse incremental", "yapılandırma yedeği",
        "configuration backup", "parola", "password"
    ]
    hit_terms = [rt for rt in rule_terms if rt in q]
    if hit_terms:
        bps = vone.get("best_practices") or []
        matched_bps = [
            b for b in bps
            if any(rt in f"{b.get('bestPracticeName','')} {b.get('recommendation','')}".lower() for rt in hit_terms)
        ]
        if matched_bps:
            lines = ["🔐 **İlgili Güvenlik & En İyi Uygulama Kuralları**" if not en else "🔐 **Matching Security & Best Practice Rules**"]
            for b in matched_bps[:6]:
                st = b.get("status") if en else _status_tr(b.get("status", ""))
                icon = "✅" if str(b.get("status", "")).lower() in ("passed", "ok") else "❌"
                lines.append(f"• {icon} **[{st}] {b.get('bestPracticeName')}** ({b.get('group')})\n  {b.get('recommendation')}")
            return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 4) Operational Intents
    # 4a) License
    if any(w in q for w in ["lisans", "license", "bitiş", "bitis", "bitiyor", "expir", "paket", "package", "instance", "şirket", "sirket"]):
        lic = vone.get("license") or {}
        if not lic.get("company"):
            return {"answer": "License information is not available from Veeam ONE." if en else "Veeam ONE üzerinden lisans bilgisi alınamadı.", "highlights": [], "engine": "builtin"}
        exp_raw = str(lic.get("expirationDate") or "")
        exp_date = exp_raw.split("T")[0]
        days_rem = ""
        try:
            dt = datetime.fromisoformat(exp_raw.replace("Z", "+00:00"))
            rem = (dt - datetime.now(timezone.utc)).days
            days_rem = f" (~{rem} days remaining)" if en else f" (kalan ~{rem} gün)"
        except Exception:
            pass
        if en:
            ans = (
                "📜 **Veeam ONE License Details**\n"
                f"• **Company:** {lic.get('company')}\n"
                f"• **Package / Edition:** {lic.get('package') or '-'}\n"
                f"• **Licensed Instances:** {lic.get('instances', 0)}\n"
                f"• **Expiration Date:** `{exp_date}`{days_rem}"
            )
        else:
            ans = (
                "📜 **Veeam ONE Lisans Bilgileri**\n"
                f"• **Kurum:** {lic.get('company')}\n"
                f"• **Paket / Sürüm:** {lic.get('package') or '-'}\n"
                f"• **Lisanslı Örnek (Instance):** {lic.get('instances', 0)}\n"
                f"• **Bitiş Tarihi:** `{exp_date}`{days_rem}"
            )
        return {"answer": ans, "highlights": [], "engine": "builtin"}

    # 4a-bis) Backup Copy, Replication, SureBackup, S3 Object Storage
    if any(w in q for w in ["s3", "minio", "object storage", "backup copy", "kopya", "s3copy", "replication", "replikasyon", "surebackup", "cdp"]):
        obj_repos = [r for r in ai.get("repo_forecasts", []) if r.get("is_object_storage")]
        ex_jobs = ai.get("extra_jobs", [])
        lines = ["☁️ **S3 Object Storage, Backup Copy, Replication & SureBackup**" if en else "☁️ **S3 Nesne Depolama, Backup Copy, Replikasyon & SureBackup**"]
        if obj_repos:
            lines.append("\n**Object Storage (S3) Repositories:**" if en else "\n**S3 / Nesne Depolama Havuzları:**")
            for o in obj_repos:
                imm_txt = ("Immutable ✅" if en else "Değiştirilemez ✅") if o.get("immutable") else ("Standard" if en else "Standart")
                lines.append(f"• **{o['name']}** (`{o.get('path')}`) — {o['capacity_gb']} GB ({o['free_gb']} GB {'free' if en else 'boş'}) | {imm_txt}")
        else:
            lines.append("• " + ("No S3 / Object Storage repositories detected." if en else "Tanımlı S3 / Nesne depolama havuzu bulunamadı."))
        lines.append(
            f"\n• **Backup Copy:** {kpis.get('copy_jobs_total',0)} | **Replication:** {kpis.get('replication_jobs_total',0)} | **SureBackup:** {kpis.get('surebackup_jobs_total',0)} | **CDP:** {kpis.get('cdp_policies_total',0)}"
        )
        for ej in ex_jobs[:8]:
            st = ej.get("status") if en else _status_tr(ej.get("status", ""))
            lines.append(f"  - [{ej.get('category')}] **{ej.get('name')}** — **{st}** ({ej.get('lastRun') or '-'})")
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 4a-ter) Backup Proxies
    if any(w in q for w in ["proxy", "proksi", "proxiler", "proxies"]):
        pxs = ai.get("proxies_list", [])
        lines = ["🔌 **Backup Proxy Status & Live Task Load**" if en else "🔌 **Yedekleme Proxy Durumu & Canlı Görev Yükü**"]
        lines.append(
            f"- **{'Total' if en else 'Toplam'}:** {kpis.get('proxies_total',0)} | "
            f"🟢 **UP:** {kpis.get('proxies_online',0)} | 🔴 **DOWN:** {kpis.get('proxies_down',0)} | "
            f"**{'Active Tasks' if en else 'Aktif Görev'}:** {kpis.get('proxies_running_tasks',0)}/{kpis.get('proxies_max_tasks',0)}"
        )
        for px in pxs:
            st = "🟢 UP" if px.get("online") else "🔴 DOWN"
            lines.append(
                f"• **{px['name']}** ({px['type']}) — **{st}** | "
                f"{'Tasks' if en else 'Görev'}: {px['running_tasks']}/{px['max_tasks']} ({px['task_pct']}%) | "
                f"{'Mode' if en else 'Mod'}: `{px['transport_mode']}` | Host: `{px['host']}`"
            )
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 4a-quater) Job Schedules, Full/Incremental & GFS
    if any(w in q for w in ["zamanlama", "saat", "schedule", "gfs", "retention", "synthetic", "active full", "incremental", "artımlı", "haftalık"]):
        jsched = ai.get("job_schedules", [])
        lines = ["🗓️ **Backup Job Schedules, Full/Incremental & Retention Policies**" if en else "🗓️ **Yedekleme İş Zamanlamaları, Full/Artımlı & Saklama Politikaları**"]
        lines.append(
            f"- **{'Total' if en else 'Toplam'}:** {len(jsched)} | **{'Scheduled' if en else 'Zamanlı'}:** {kpis.get('sched_auto',0)} | **{'Manual' if en else 'Manuel'}:** {kpis.get('sched_manual',0)} | **GFS:** {kpis.get('sched_gfs',0)}"
        )
        for js in jsched[:12]:
            lines.append(
                f"• **{js['name']}** ({js['platform']}) — ⏰ {js['schedule_text']} | **{js['backup_mode']}** | {js['full_policy']} | {js['retention_gfs']}"
            )
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 4b) Dedup / Data Reduction
    if any(w in q for w in ["dedup", "tekilleştirme", "tekillestirme", "sıkıştırma", "sikistirma", "tasarruf", "verimlilik", "efficiency", "savings"]):
        if en:
            ans = (
                "📉 **Data Reduction & Storage Efficiency**\n"
                f"• **Total Source Data:** {kpis.get('total_source_gb')} GB\n"
                f"• **Actual Backup Footprint:** {kpis.get('total_backup_gb')} GB\n"
                f"• **Dedup / Compression Ratio:** **{kpis.get('dedup_ratio')}x** (**{kpis.get('dedup_savings_pct')}% storage saved**)"
            )
        else:
            ans = (
                "📉 **Veri Azaltma & Tekilleştirme Verimliliği**\n"
                f"• **Toplam Kaynak Veri:** {kpis.get('total_source_gb')} GB\n"
                f"• **Gerçek Yedek Boyutu:** {kpis.get('total_backup_gb')} GB\n"
                f"• **Tekilleştirme / Sıkıştırma Oranı:** **{kpis.get('dedup_ratio')}x** (**%{kpis.get('dedup_savings_pct')} depolama tasarrufu**)"
            )
        return {"answer": ans, "highlights": [], "engine": "builtin"}

    # 4c) Security & Ransomware
    if any(w in q for w in ["güvenlik", "guvenlik", "security", "best practice", "en iyi uygulama", "açık", "acik", "fidye", "ransomware", "malware", "immutable", "değiştirilemez", "uyumluluk"]):
        bps = vone.get("best_practices", [])
        failed = [b for b in bps if str(b.get("status", "")).lower() in ("failed", "violation", "error", "notimplemented")]
        warns = [b for b in bps if str(b.get("status", "")).lower() in ("warning", "unabletocheck")]
        if en:
            lines = [
                "🛡️ **Security & Ransomware Analysis**",
                f"- **Compliance Score:** {kpis.get('security_score')}/100 ({kpis.get('bp_passed')}/{kpis.get('bp_total')} passed)",
                f"- **Not Implemented / Failed:** {len(failed)} | **Warnings:** {len(warns)} | **Malware Events:** {kpis.get('malware_events')}",
                f"- **Immutability:** {'✅ Linux Hardened Repository ACTIVE' if kpis.get('has_hardened_repo') else '⚠️ Not Active'}",
                "", "**Top Priority Security Findings:**"
            ]
        else:
            lines = [
                "🛡️ **Güvenlik & Fidye Yazılımı Analizi**",
                f"- **Güvenlik Uyum Skoru:** {kpis.get('security_score')}/100 ({kpis.get('bp_passed')}/{kpis.get('bp_total')} kural geçti)",
                f"- **Uygulanmamış / Başarısız:** {len(failed)} | **Uyarı:** {len(warns)} | **Zararlı Yazılım Olayı:** {kpis.get('malware_events')}",
                f"- **Değiştirilemezlik (Immutability):** {'✅ Linux Sertleştirilmiş Depo AKTİF' if kpis.get('has_hardened_repo') else '⚠️ Aktif Değil'}",
                "", "**Öncelikli Kapatılması Gereken Güvenlik Bulguları:**"
            ]
        for b in (failed + warns)[:6]:
            disp_st = b.get("status") if en else _status_tr(b.get("status", ""))
            lines.append(f"• **[{disp_st}] {b.get('bestPracticeName')}** ({b.get('group')}) — {b.get('recommendation', '')[:160]}")
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 4d) Capacity & Repository Forecast
    if any(w in q for w in ["kapasite", "disk", "dol", "repo", "depo", "storage", "depolama", "ne zaman", "tahmin", "forecast", "capacity", "full"]):
        if en:
            lines = [
                "💾 **Capacity & Growth Forecast Report**",
                f"- **Total Repository:** {kpis.get('repo_capacity_gb')} GB | **Free:** {kpis.get('repo_free_gb')} GB (**{kpis.get('repo_used_pct')}% used**)",
                f"- **Data Reduction (Dedup/Comp):** {kpis.get('dedup_ratio')}x (**{kpis.get('dedup_savings_pct')}% savings**) — {kpis.get('total_source_gb')} GB source → {kpis.get('total_backup_gb')} GB backup",
                f"- **Estimated Daily Growth:** ~{kpis.get('daily_growth_gb')} GB/day", ""
            ]
            for rf in ai.get("repo_forecasts", []):
                lines.append(f"• **{rf['name']}** ({rf['type']}): {rf['used_pct']}% used, **{rf['free_gb']} GB** free → Projected full in **~{rf['predicted_days_left']} days**")
        else:
            lines = [
                "💾 **Kapasite & Büyüme Tahmin Raporu**",
                f"- **Toplam Depo:** {kpis.get('repo_capacity_gb')} GB | **Boş:** {kpis.get('repo_free_gb')} GB (**%{kpis.get('repo_used_pct')} dolu**)",
                f"- **Veri Azaltma (Tekilleştirme/Sıkıştırma):** {kpis.get('dedup_ratio')}x (**%{kpis.get('dedup_savings_pct')} tasarruf**) — {kpis.get('total_source_gb')} GB kaynak → {kpis.get('total_backup_gb')} GB yedek",
                f"- **Tahmini Günlük Artış:** ~{kpis.get('daily_growth_gb')} GB/gün", ""
            ]
            for rf in ai.get("repo_forecasts", []):
                lines.append(f"• **{rf['name']}** ({rf['type']}): %{rf['used_pct']} dolu, kalan **{rf['free_gb']} GB** → Tahmini dolma süresi: **~{rf['predicted_days_left']} gün**")
        ds_bad = [d for d in datastores if str(d.get("connectionState", "")).lower() not in ("connected", "accessible", "ok")]
        if ds_bad:
            lines.append((f"\n⚠️ **Datastore Alert:** `{ds_bad[0].get('name')}` ({ds_bad[0].get('type')}) is currently **{ds_bad[0].get('connectionState')}**!" if en
                          else f"\n⚠️ **vSphere Veri Deposu Uyarısı:** `{ds_bad[0].get('name')}` ({ds_bad[0].get('type')}) şu an **Erişilemiyor (Yanıt Vermiyor)** durumunda!"))
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 4e) Unprotected VMs & RPO
    if any(w in q for w in ["korunmayan", "yedeksiz", "unprotected", "vm", "sanal", "rpo", "riskli", "proxmox", "korunan"]):
        unp = ai.get("unprotected_vms_list", [])
        rpo_v = ai.get("rpo_violations", [])
        if en:
            lines = [
                "🎯 **VM Protection Coverage & RPO Analysis**",
                f"- **Protected VMs:** {kpis.get('protected_vms')} | **Unprotected VMs:** {len(unp)}",
                f"- **Avg RPO Age:** {kpis.get('avg_rpo_hours')} hours | **24h RPO Compliance:** {kpis.get('rpo_compliance_pct')}%", ""
            ]
            if unp:
                lines.append("**⚠️ Unprotected VMs Requiring Immediate Backup:**")
                for u in unp:
                    lines.append(f"• **{u['name']}** ({u['powerState']}, {u['cpuCount']} vCPU, {round((u['memorySizeMb'] or 0)/1024,1)} GB RAM, IP: {', '.join(u['ips'][:2]) or '-'})")
            if rpo_v:
                lines.append(f"\n**⏱️ RPO Violations > 24h ({len(rpo_v)} VMs):**")
                for rv in rpo_v[:6]:
                    lines.append(f"• **{rv['name']}** ({rv['platform']}) — Last backup **{rv['hours']}h ago** (Job: {rv['job']})")
        else:
            lines = [
                "🎯 **Sanal Makine Koruma Kapsamı & RPO Analizi**",
                f"- **Korunan VM:** {kpis.get('protected_vms')} adet | **Yedeksiz (Korunmayan) VM:** {len(unp)} adet",
                f"- **Ortalama RPO Yaşı:** {kpis.get('avg_rpo_hours')} saat | **24 Saat RPO Uyumu:** %{kpis.get('rpo_compliance_pct')}", ""
            ]
            if unp:
                lines.append("**⚠️ Derhal Yedekleme Planına Alınması Gereken Makineler:**")
                for u in unp:
                    lines.append(f"• **{u['name']}** ({_status_tr(u['powerState'])}, {u['cpuCount']} vCPU, {round((u['memorySizeMb'] or 0)/1024,1)} GB RAM, IP: {', '.join(u['ips'][:2]) or '-'})")
            if rpo_v:
                lines.append(f"\n**⏱️ 24 Saati Aşan RPO İhlalleri ({len(rpo_v)} VM):**")
                for rv in rpo_v[:6]:
                    lines.append(f"• **{rv['name']}** ({rv['platform']}) — Son yedek **{rv['hours']} saat önce** (İş: {rv['job']})")
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 4f) Backup Jobs & Performance
    if any(w in q for w in ["job", "iş", "is ", "yavaş", "yavas", "hata", "fail", "performans", "süre", "sure", "backup", "yedek", "slow", "perf"]):
        if en:
            lines = [
                "⚡ **Backup Jobs & Performance Anomaly Analysis**",
                f"- **Total Jobs:** {kpis.get('jobs_total')} | ✅ Success: {kpis.get('jobs_success')} | ⚠️ Warning: {kpis.get('jobs_warning')} | ❌ Failed: {kpis.get('jobs_failed')} (**{kpis.get('job_success_rate')}%**)", ""
            ]
            if ai.get("slow_jobs"):
                lines.append("**🐢 Jobs Showing Duration Drift:**")
                for sj in ai["slow_jobs"][:5]:
                    lines.append(f"• **{sj['name']}**: Last {sj['last_sec']}s vs Avg {sj['avg_sec']}s (+{sj['drift_pct']}%)")
            if ai.get("stale_jobs"):
                lines.append(f"\n**⏳ Stale Jobs > 48h ({len(ai['stale_jobs'])}):**")
                for st in ai["stale_jobs"][:5]:
                    lines.append(f"• **{st['name']}** ({st['status']}) — {st['hours_ago']}h ago")
        else:
            lines = [
                "⚡ **Yedekleme İşleri & Performans Anomali Analizi**",
                f"- **Toplam İş:** {kpis.get('jobs_total')} | ✅ Başarılı: {kpis.get('jobs_success')} | ⚠️ Uyarı: {kpis.get('jobs_warning')} | ❌ Hatalı: {kpis.get('jobs_failed')} (**%{kpis.get('job_success_rate')}**)", ""
            ]
            if ai.get("slow_jobs"):
                lines.append("**🐢 Süre Sapması (Yavaşlama) Gösteren İşler:**")
                for sj in ai["slow_jobs"][:5]:
                    lines.append(f"• **{sj['name']}**: Son {sj['last_sec']} sn vs Ortalama {sj['avg_sec']} sn (+%{sj['drift_pct']} yavaşlama)")
            if ai.get("stale_jobs"):
                lines.append(f"\n**⏳ 48 Saatten Uzun Süredir Çalışmayan İşler ({len(ai['stale_jobs'])} adet):**")
                for st in ai["stale_jobs"][:5]:
                    lines.append(f"• **{st['name']}** ({_status_tr(st['status'])}) — {st['hours_ago']} saat önce")
        sorted_j = sorted(jobs, key=lambda x: x.get("lastTransferredDataBytes") or 0, reverse=True)
        if sorted_j:
            top = sorted_j[0]
            lines.append((f"\n📦 **Highest Data Transfer:** `{top.get('name')}` ({_bytes_to_gb(top.get('lastTransferredDataBytes'))} GB, {top.get('lastRunDurationSec')}s)" if en
                          else f"\n📦 **En Yüksek Veri Transferi:** `{top.get('name')}` ({_bytes_to_gb(top.get('lastTransferredDataBytes'))} GB, {top.get('lastRunDurationSec')} sn)"))
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 4g) Hardware, ESXi, Sensors & Alarms
    if any(w in q for w in ["donanım", "donanim", "sensör", "sensor", "esxi", "host", "sunucu", "cpu", "ram", "bellek", "sıcaklık", "sicaklik", "fan", "alarm", "hardware"]):
        hosts = vone.get("vsphere_hosts", [])
        sensors = vone.get("vsphere_sensors", [])
        alarms = vone.get("alarms", [])
        lines = ["🖥️ **Physical Hardware, vSphere & Alarm Report**" if en else "🖥️ **Fiziksel Donanım, Sanallaştırma & Alarm Raporu**"]
        for h in hosts:
            mem_tot = round((h.get("memorySizeBytes") or 0) / (1024 ** 3), 1)
            mem_use = round((h.get("memoryUsageMb") or 0) / 1024, 1)
            lines.append(f"• **{'Host' if en else 'Sunucu'} {h.get('name')}** ({h.get('vendor')} {h.get('model')}): {h.get('cpuCoreCount')} {'Core' if en else 'Çekirdek'}, CPU: {h.get('cpuUsageMhz')} MHz, RAM: {mem_use}/{mem_tot} GB")
        lines.append((f"• **Hardware Sensors:** {len(sensors)} total, issues: **{kpis.get('sensors_issues')}**" if en else f"• **Donanım Sensörleri:** Toplam {len(sensors)} sensör, sorunlu: **{kpis.get('sensors_issues')}**"))
        lines.append((f"• **Alarms:** {len(alarms)} total ({kpis.get('active_alarms')} active)" if en else f"• **Alarmlar:** Toplam {len(alarms)} kayıt ({kpis.get('active_alarms')} aktif)"))
        for a in alarms[:4]:
            st = a.get("status") if en else _status_tr(a.get("status", ""))
            lines.append(f"  - [{st}] **{a.get('name')}** ({(a.get('alarmSource') or {}).get('objectName')}) — {a.get('repeatCount')}x")
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 4h) Critical Issues / Priority Actions / Executive Summary (ONLY when explicitly requested!)
    if any(w in q for w in [
        "özet", "ozet", "genel", "rapor", "skor", "sağlık", "saglik", "aksiyon", "öneri", "oneri",
        "kritik", "acil", "sorun", "problem", "anomali", "ne yapmalıyım", "düzelt",
        "summary", "overview", "briefing", "health", "score", "action", "critical", "urgent", "recommend", "report", "anomaly"
    ]):
        if en:
            lines = [
                "🧠 **Veeam ONE Executive Briefing (Live Telemetry)**",
                f"- **Overall Health Score:** **{ai.get('overall_health_score')}/100** ({ai.get('health_label')})",
                "", ai.get("executive_summary", ""), "", "**Prioritized Action Plan:**"
            ]
        else:
            lines = [
                "🧠 **Veeam ONE Yönetici Özeti (Canlı Telemetri)**",
                f"- **Genel Sağlık Skoru:** **{ai.get('overall_health_score')}/100** ({ai.get('health_label')})",
                "", ai.get("executive_summary", ""), "", "**Öncelikli Aksiyon Planı:**"
            ]
        for idx, rec in enumerate(ai.get("recommendations", [])[:5], 1):
            lines.append(f"{idx}. **[{rec['priority']}] {rec['title']}** — {rec['detail']} *({('Impact' if en else 'Etki')}: {rec['gain']})*")
        return {"answer": "\n".join(lines), "highlights": [], "engine": "builtin"}

    # 5) Smart Conversational Fallback (NEVER blindly dumps Executive Summary!)
    sample_vm = (vsphere_vms[0].get("name") if vsphere_vms else "sta0")
    if en:
        ans = (
            f"I didn't match **\"{q_raw}\"** to a specific Veeam ONE infrastructure query 🤔\n\n"
            "Try asking something specific about your live environment, such as:\n"
            f"• *\"What is the status of {sample_vm}?\"*\n"
            "• *\"When does my Veeam license expire?\"*\n"
            "• *\"Show datastore status\"* or *\"Is 3-2-1 rule passed?\"*\n"
            "• *\"Give me an executive summary\"*\n\n"
            "💡 *Want full free-form AI chat? Add a **Gemini / OpenAI API key** or **Ollama URL** in **Connection Settings**.*"
        )
    else:
        ans = (
            f"**\"{q_raw}\"** ifadesini belirli bir Veeam ONE altyapı sorusuyla eşleştiremedim 🤔\n\n"
            "Canlı ortamınızla ilgili doğrudan şunun gibi sorular sorabilirsiniz:\n"
            f"• *\"{sample_vm} ne durumda?\"*\n"
            "• *\"Lisansım ne zaman bitiyor?\"*\n"
            "• *\"Datastore durumu nedir?\"* veya *\"3-2-1 kuralı ne durumda?\"*\n"
            "• *\"Genel yönetici özeti çıkar\"*\n\n"
            "💡 *Tam serbest sohbetli yapay zeka isterseniz **Bağlantı Ayarları → AI Motoru** bölümünden **Gemini / OpenAI API anahtarı** veya **yerel Ollama** ekleyebilirsiniz.*"
        )
    return {"answer": ans, "highlights": [], "engine": "builtin"}
