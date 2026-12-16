#!/usr/bin/env python3
"""
Veeam ONE v13 + VBR v13 — Neural AI Command Center & Telemetry Backend
Portable & Multi-Site Ready:
  - Dynamic connection settings & customer profiles stored in config.json
  - Live connection tester (/api/config/test)
  - Pulls live telemetry from Veeam ONE v2.3 REST API + optional VBR v1.3 REST API
"""

import os
import ssl
import json
import time
import threading
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from fastapi import FastAPI, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from tr_catalog import localize_vone_data
from copilot_engine import answer_copilot

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

DEFAULT_CONFIG: Dict[str, Any] = {
    "active_profile": "Yeni Kurum",
    "poll_interval_sec": 45,
    "vone_url": os.environ.get("VONE_HOST", ""),
    "vone_user": os.environ.get("VONE_USER", ""),
    "vone_pass": os.environ.get("VONE_PASS", ""),
    "vbr_enabled": False,
    "vbr_url": os.environ.get("VBR_HOST", ""),
    "vbr_user": os.environ.get("VBR_USER", ""),
    "vbr_pass": os.environ.get("VBR_PASS", ""),
    "llm_provider": "builtin",
    "llm_api_key": os.environ.get("LLM_API_KEY", ""),
    "llm_model": "",
    "llm_endpoint": "",
    "profiles": {},
}

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

app = FastAPI(title="Veeam ONE AI Command Center", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

config_lock = threading.Lock()
state_lock = threading.Lock()


def normalize_url(u: str, default_port: int) -> str:
    u = (u or "").strip().rstrip("/")
    if not u:
        return ""
    if not u.startswith("http://") and not u.startswith("https://"):
        u = "https://" + u
    parsed = urllib.parse.urlparse(u)
    if parsed.port is None:
        u = f"{parsed.scheme}://{parsed.hostname}:{default_port}"
    return u


def load_config() -> Dict[str, Any]:
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = dict(DEFAULT_CONFIG)
            merged.update(data)
            if "profiles" not in merged or not isinstance(merged["profiles"], dict):
                merged["profiles"] = {}
            return merged
        except Exception:
            pass
    save_config(DEFAULT_CONFIG)
    return dict(DEFAULT_CONFIG)


def save_config(cfg: Dict[str, Any]) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


current_config: Dict[str, Any] = load_config()


def safe_public_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Returns config to UI with passwords masked (never sends raw secret unless edited)."""
    profiles_meta = {}
    for pname, pdata in (cfg.get("profiles") or {}).items():
        profiles_meta[pname] = {
            "vone_url": pdata.get("vone_url", ""),
            "vone_user": pdata.get("vone_user", ""),
            "vbr_enabled": bool(pdata.get("vbr_enabled", False)),
            "vbr_url": pdata.get("vbr_url", ""),
            "vbr_user": pdata.get("vbr_user", ""),
        }
    return {
        "active_profile": cfg.get("active_profile", "Varsayılan Kurum"),
        "poll_interval_sec": int(cfg.get("poll_interval_sec", 45)),
        "vone_url": cfg.get("vone_url", ""),
        "vone_user": cfg.get("vone_user", ""),
        "vone_has_pass": bool(cfg.get("vone_pass")),
        "vbr_enabled": bool(cfg.get("vbr_enabled", False)),
        "vbr_url": cfg.get("vbr_url", ""),
        "vbr_user": cfg.get("vbr_user", ""),
        "vbr_has_pass": bool(cfg.get("vbr_pass")),
        "llm_provider": cfg.get("llm_provider", "builtin"),
        "llm_has_key": bool(cfg.get("llm_api_key")),
        "llm_model": cfg.get("llm_model", ""),
        "llm_endpoint": cfg.get("llm_endpoint", ""),
        "profiles": profiles_meta,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def http_json(url: str, method: str = "GET", headers: Optional[Dict[str, str]] = None,
              data: Optional[bytes] = None, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        return json.loads(raw) if raw.strip() else {}


def parse_iso(dt_str: Optional[str]) -> Optional[datetime]:
    if not dt_str:
        return None
    try:
        s = dt_str.replace("Z", "+00:00")
        if "." in s:
            head, tail = s.split(".", 1)
            tz_idx = max(tail.find("+"), tail.find("-"))
            if tz_idx != -1:
                frac = tail[:tz_idx][:6]
                tz = tail[tz_idx:]
                s = f"{head}.{frac}{tz}"
            else:
                s = f"{head}.{tail[:6]}"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def hours_since(dt_str: Optional[str]) -> Optional[float]:
    dt = parse_iso(dt_str)
    if not dt:
        return None
    delta = datetime.now(timezone.utc) - dt.astimezone(timezone.utc)
    return round(delta.total_seconds() / 3600.0, 2)


def bytes_to_gb(b: Optional[float]) -> float:
    if not b:
        return 0.0
    return round(float(b) / (1024 ** 3), 2)


# ---------------------------------------------------------------------------
# Live Data Collector (Veeam ONE v2.3 + Optional VBR v1.3)
# ---------------------------------------------------------------------------
telemetry_cache: Dict[str, Any] = {
    "status": "initializing",
    "last_updated": None,
    "last_updated_ts": 0,
    "error": None,
    "active_profile": current_config.get("active_profile", "Varsayılan Kurum"),
    "endpoints": {},
    "raw": {},
    "ai": {},
    "history": [],
}


def fetch_vone_data(vone_url: str, vone_user: str, vone_pass: str) -> Dict[str, Any]:
    form = urllib.parse.urlencode({
        "grant_type": "password",
        "username": vone_user,
        "password": vone_pass
    }).encode()
    tok_res = http_json(
        f"{vone_url}/api/token",
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data=form,
        timeout=12,
    )
    tok = tok_res["access_token"]
    hdr = {"Authorization": f"Bearer {tok}", "Accept": "application/json", "Content-Type": "application/json"}

    def safe_get(path: str, default=None):
        try:
            res = http_json(f"{vone_url}{path}", method="GET", headers=hdr, timeout=12)
            if isinstance(res, dict) and "items" in res:
                return res["items"]
            return res
        except Exception:
            return default if default is not None else []

    def safe_post(path: str, payload: bytes = b"{}", default=None):
        try:
            res = http_json(f"{vone_url}{path}", method="POST", headers=hdr, data=payload, timeout=12)
            if isinstance(res, dict) and "items" in res:
                return res["items"]
            return res
        except Exception:
            return default if default is not None else []

    return {
        "about": safe_get("/api/v2.3/about", {}),
        "license": safe_get("/api/v2.3/license", {}),
        "hosts_collection": safe_post("/api/v2.3/hosts/collection?Offset=0&Limit=100", b"{}", []),
        "backup_servers": safe_get("/api/v2.3/vbr/backupServers?Limit=100", []),
        "best_practices": safe_get("/api/v2.3/vbr/backupServers/bestPractices?Limit=200", []),
        "repositories": safe_get("/api/v2.3/vbr/repositories?Limit=100", []),
        "object_storages": safe_get("/api/v2.3/vbr/repositories/objectStorages?Limit=100", []),
        "scaleout_repos": safe_get("/api/v2.3/vbr/scaleoutRepositories?Limit=100", []),
        "proxies": safe_get("/api/v2.3/vbr/backupProxies?Limit=100", []),
        "vm_backup_jobs": safe_get("/api/v2.3/vbrJobs/vmBackupJobs?Limit=200", []),
        "copy_jobs": safe_get("/api/v2.3/vbrJobs/backupCopyJobs?Limit=200", []),
        "replication_jobs": safe_get("/api/v2.3/vbrJobs/vmReplicationJobs?Limit=200", []),
        "surebackup_jobs": safe_get("/api/v2.3/vbrJobs/sureBackupJobs?Limit=200", []),
        "cdp_policies": safe_get("/api/v2.3/vbrJobs/cdpPolicies?Limit=200", []),
        "agent_jobs": safe_get("/api/v2.3/vbrJobs/agentBackupJobs?Limit=200", []),
        "protected_vms": safe_get("/api/v2.3/protectedData/virtualMachines?Limit=200", []),
        "vm_backups": safe_get("/api/v2.3/protectedData/virtualMachines/backups?Limit=200", []),
        "protected_computers": safe_get("/api/v2.3/protectedData/computers?Limit=200", []),
        "vsphere_hosts": safe_get("/api/v2.3/vSphere/hosts?Limit=100", []),
        "vsphere_sensors": safe_get("/api/v2.3/vSphere/hosts/sensors?Limit=300", []),
        "vsphere_vms": safe_get("/api/v2.3/vSphere/vms?Limit=200", []),
        "vsphere_datastores": safe_get("/api/v2.3/vSphere/datastores?Limit=100", []),
        "alarms": safe_get("/api/v2.3/alarms/triggeredAlarms?Limit=200", []),
        "sessions": safe_get("/api/v2.3/sessions?Limit=100", []),
        "data_collection_status": safe_get("/api/v2.3/dataCollection/status", {}),
    }


def fetch_vbr_data(vbr_enabled: bool, vbr_url: str, vbr_user: str, vbr_pass: str) -> Dict[str, Any]:
    if not vbr_enabled or not vbr_url:
        return {"connected": False, "disabled": True, "vbr_sessions": [], "malware_events": []}
    try:
        form = urllib.parse.urlencode({
            "grant_type": "password",
            "username": vbr_user,
            "password": vbr_pass
        }).encode()
        tok_res = http_json(
            f"{vbr_url}/api/oauth2/token",
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded", "x-api-version": "1.3-rev0"},
            data=form,
            timeout=10,
        )
        tok = tok_res["access_token"]
        hdr = {"Authorization": f"Bearer {tok}", "x-api-version": "1.3-rev0", "Accept": "application/json"}

        def safe_get(path: str, default=None):
            try:
                res = http_json(f"{vbr_url}{path}", method="GET", headers=hdr, timeout=10)
                if isinstance(res, dict) and "data" in res:
                    return res["data"]
                return res
            except Exception:
                return default if default is not None else []

        return {
            "connected": True,
            "disabled": False,
            "server_info": safe_get("/api/v1/serverInfo", {}),
            "vbr_sessions": safe_get("/api/v1/sessions?limit=80&orderColumn=CreationTime&orderAsc=false", []),
            "vbr_replicas": safe_get("/api/v1/replicas", []),
            "vbr_proxy_states": safe_get("/api/v1/backupInfrastructure/proxies/states", []),
            "vbr_jobs": safe_get("/api/v1/jobs", []),
            "vbr_job_states": safe_get("/api/v1/jobs/states", []),
            "malware_events": safe_get("/api/v1/malwareDetection/events", []),
            "security_analyzer": safe_get("/api/v1/securityAnalyzer/lastRun", {}),
            "vbr_license": safe_get("/api/v1/license", {}),
        }
    except Exception as e:
        return {"connected": False, "disabled": False, "error": str(e), "vbr_sessions": [], "vbr_replicas": [], "vbr_proxy_states": [], "vbr_jobs": [], "vbr_job_states": [], "malware_events": []}


# ---------------------------------------------------------------------------
# Advanced Bilingual (TR / EN) AI Analytics Engine
# ---------------------------------------------------------------------------
def run_ai_analytics(vone: Dict[str, Any], vbr: Dict[str, Any], lang: str = "tr") -> Dict[str, Any]:
    en = (lang == "en")
    anomalies: List[Dict[str, Any]] = []
    recommendations: List[Dict[str, Any]] = []

    jobs = vone.get("vm_backup_jobs", []) or []
    copy_jobs = vone.get("copy_jobs", []) or []
    replication_jobs = vone.get("replication_jobs", []) or []
    surebackup_jobs = vone.get("surebackup_jobs", []) or []
    cdp_policies = vone.get("cdp_policies", []) or []
    agent_jobs = vone.get("agent_jobs", []) or []
    repos = vone.get("repositories", []) or []
    object_storages = vone.get("object_storages", []) or []
    scaleout_repos = vone.get("scaleout_repos", []) or []
    best_practices = vone.get("best_practices", []) or []
    protected_vms = vone.get("protected_vms", []) or []
    vm_backups = vone.get("vm_backups", []) or []
    vsphere_hosts = vone.get("vsphere_hosts", []) or []
    vsphere_vms = vone.get("vsphere_vms", []) or []
    vsphere_datastores = vone.get("vsphere_datastores", []) or []
    sensors = vone.get("vsphere_sensors", []) or []
    alarms = vone.get("alarms", []) or []
    malware_events = vbr.get("malware_events", []) or []
    vbr_sessions = vbr.get("vbr_sessions", []) or []

    # 1. Security & Best Practices Compliance
    bp_total = len(best_practices)
    bp_passed = sum(1 for b in best_practices if str(b.get("status", "")).lower() in ("ok", "passed", "suppressed", "notapplicable"))
    bp_failed = [b for b in best_practices if str(b.get("status", "")).lower() in ("failed", "violation", "error", "notimplemented")]
    bp_warning = [b for b in best_practices if str(b.get("status", "")).lower() in ("warning", "unabletocheck")]
    bp_groups: Dict[str, Dict[str, int]] = {}
    for b in best_practices:
        g = b.get("group") or ("General" if en else "Genel")
        st = str(b.get("status", "")).lower()
        bp_groups.setdefault(g, {"passed": 0, "failed": 0, "warning": 0, "total": 0})
        bp_groups[g]["total"] += 1
        if st in ("ok", "passed", "suppressed", "notapplicable"):
            bp_groups[g]["passed"] += 1
        elif st in ("failed", "violation", "error", "notimplemented"):
            bp_groups[g]["failed"] += 1
        else:
            bp_groups[g]["warning"] += 1

    security_score = round((bp_passed / bp_total) * 100) if bp_total else 85

    if bp_failed:
        top_names = ", ".join(b.get("bestPracticeName", "") for b in bp_failed[:3])
        anomalies.append({
            "id": "SEC-BP-FAIL",
            "category": "Security & Compliance" if en else "Güvenlik & Uyumluluk",
            "severity": "critical" if len(bp_failed) >= 5 else "warning",
            "confidence": 99,
            "title": (f"{len(bp_failed)} Veeam Security Best Practice Violations Detected" if en
                      else f"{len(bp_failed)} Adet Veeam Güvenlik Kuralı Uygulanmamış"),
            "detail": (f"Out of {bp_total} security checks, {len(bp_failed)} are not implemented/failed and {len(bp_warning)} have warnings. Top items: {top_names}." if en
                       else f"Toplam {bp_total} güvenlik denetiminden {len(bp_failed)} tanesi uygulanmamış, {len(bp_warning)} tanesi uyarı veriyor. Öncelikli maddeler: {top_names}."),
            "impact": ("Reduces hardening posture against ransomware attacks targeting backup infrastructure." if en
                       else "Fidye yazılımı saldırılarında yedekleme altyapısının sertleştirme seviyesini düşürür."),
            "action": ("Filter failed rules in the Security & Compliance tab and enforce encryption, 3-2-1 copy, and hardening rules." if en
                       else "Güvenlik & Uyumluluk sekmesinden uygulanmamış kuralları filtreleyip şifreleme, 3-2-1 kuralı ve sertleştirme adımlarını uygulayın.")
        })

    # 2. Backup Jobs & Duration Drift
    job_total = len(jobs)
    job_success = sum(1 for j in jobs if str(j.get("status", "")).lower() == "success")
    job_warning = sum(1 for j in jobs if str(j.get("status", "")).lower() == "warning")
    job_failed = sum(1 for j in jobs if str(j.get("status", "")).lower() in ("failed", "error"))
    job_success_rate = round((job_success / job_total) * 100, 1) if job_total else 100.0

    slow_jobs = []
    stale_jobs = []
    for j in jobs:
        last_d = j.get("lastRunDurationSec") or 0
        avg_d = j.get("avgDurationSec") or 0
        hrs = hours_since(j.get("lastRun"))
        if avg_d > 30 and last_d > avg_d * 1.35:
            drift_pct = round(((last_d - avg_d) / avg_d) * 100, 1)
            slow_jobs.append({"name": j.get("name"), "last_sec": last_d, "avg_sec": avg_d, "drift_pct": drift_pct})
        if hrs is not None and hrs > 48:
            stale_jobs.append({"name": j.get("name"), "hours_ago": hrs, "status": j.get("status")})

    if job_failed > 0:
        failed_names = [j.get("name") for j in jobs if str(j.get("status", "")).lower() in ("failed", "error")]
        anomalies.append({
            "id": "JOB-FAIL",
            "category": "Backup Operations" if en else "Yedekleme Operasyonu",
            "severity": "critical",
            "confidence": 98,
            "title": (f"{job_failed} Backup Job(s) in Failed State" if en else f"{job_failed} Yedekleme İşi Başarısız Durumda"),
            "detail": (f"Failed jobs: {', '.join(failed_names[:5])}. RPO targets are at risk." if en
                       else f"Hatalı işler: {', '.join(failed_names[:5])}. RPO hedefleri risk altında."),
            "impact": ("Data loss exposure (RPO breach) and missing recent restore points." if en
                       else "Veri kaybı riski (RPO ihlali) ve güncel geri dönüş noktası eksikliği."),
            "action": ("Inspect failed job session logs in VBR and verify target repository & proxy connectivity." if en
                       else "VBR üzerinde başarısız işlerin oturum loglarını inceleyin, hedef depo ve proxy erişimini doğrulayın.")
        })

    if slow_jobs:
        sj = slow_jobs[0]
        anomalies.append({
            "id": "JOB-DRIFT",
            "category": "Performance Anomaly" if en else "Performans Anomalisi",
            "severity": "warning",
            "confidence": 91,
            "title": (f"Duration Drift Detected in {len(slow_jobs)} Job(s)" if en else f"{len(slow_jobs)} İşte Süre Sapması Algılandı"),
            "detail": (f"Job '{sj['name']}' averaged {sj['avg_sec']}s historically but last run took {sj['last_sec']}s (+{sj['drift_pct']}%)." if en
                       else f"'{sj['name']}' işi ortalama {sj['avg_sec']} sn sürerken son çalışmada {sj['last_sec']} sn (+%{sj['drift_pct']}) sürdü."),
            "impact": ("Risk of backup window overrun and storage I/O bottleneck." if en
                       else "Yedekleme penceresi taşması ve disk I/O darboğazı habercisi."),
            "action": ("Verify proxy transport mode (HotAdd/Direct SAN) and target repository write latency." if en
                       else "Proxy taşıma modunu (HotAdd/Direct SAN) ve hedef disk yazma gecikmesini inceleyin.")
        })

    if stale_jobs:
        anomalies.append({
            "id": "JOB-STALE",
            "category": "RPO & Scheduling" if en else "RPO & Zamanlama",
            "severity": "warning",
            "confidence": 94,
            "title": (f"{len(stale_jobs)} Backup Jobs Have Not Run in Over 48 Hours" if en else f"{len(stale_jobs)} Yedekleme İşi 48 Saatten Uzun Süredir Çalışmadı"),
            "detail": (f"Oldest run: '{stale_jobs[0]['name']}' ({stale_jobs[0]['hours_ago']} hours ago)." if en
                       else f"En eski çalışma: '{stale_jobs[0]['name']}' ({stale_jobs[0]['hours_ago']} saat önce)."),
            "impact": ("Stale restore points increase potential data loss during disaster recovery." if en
                       else "Güncel geri dönüş noktası bulunmadığı için kurtarma anında veri kaybı yaşanabilir."),
            "action": ("Verify that job schedules are enabled and not paused/disabled." if en
                       else "İlgili iş zamanlamalarının aktif olduğunu ve durdurulmadığını doğrulayın.")
        })

    # 3. Protected vs Unprotected VM Correlation
    protected_names_lower = {str(v.get("name", "")).strip().lower() for v in protected_vms}
    unprotected_vsphere = []
    guest_disk_risks = []
    for vm in vsphere_vms:
        vname = vm.get("name", "")
        has_job = bool(vm.get("vmProtectionJobUids")) or bool(vm.get("lastProtectedDate")) or (vname.strip().lower() in protected_names_lower)
        if not has_job:
            unprotected_vsphere.append({
                "name": vname,
                "powerState": vm.get("powerState"),
                "guestOs": vm.get("guestOs"),
                "memorySizeMb": vm.get("memorySizeMb"),
                "cpuCount": vm.get("cpuCount"),
                "ips": vm.get("guestIpAddresses", [])
            })
        for gd in (vm.get("guestDisks") or []):
            cap = gd.get("capacityBytes") or 0
            free = gd.get("freeSpaceBytes") or 0
            if cap > 0:
                used_pct = round(((cap - free) / cap) * 100, 1)
                if used_pct >= 80:
                    guest_disk_risks.append({
                        "vm": vname,
                        "disk": gd.get("name"),
                        "used_pct": used_pct,
                        "free_gb": bytes_to_gb(free),
                        "cap_gb": bytes_to_gb(cap)
                    })

    if unprotected_vsphere:
        up_names = ", ".join(u["name"] for u in unprotected_vsphere[:5])
        anomalies.append({
            "id": "VM-UNPROT",
            "category": "Protection Coverage (SLA)" if en else "Koruma Kapsamı (SLA)",
            "severity": "critical",
            "confidence": 97,
            "title": (f"{len(unprotected_vsphere)} Unprotected VM(s) Found on vSphere!" if en else f"vSphere Üzerinde {len(unprotected_vsphere)} Adet Yedeksiz Sanal Makine!"),
            "detail": (f"VMs not covered by any backup job: {up_names}." if en else f"Hiçbir yedekleme işine dahil olmayan VM'ler: {up_names}."),
            "impact": ("These workloads cannot be recovered in case of hardware failure or ransomware." if en else "Donanım arızası veya siber saldırı durumunda bu makineler geri döndürülemez."),
            "action": ("Immediately add these VMs to a scheduled VBR Backup Job." if en else "Bu sanal makineleri derhal zamanlanmış bir VBR yedekleme işine dahil edin.")
        })

    if guest_disk_risks:
        gd0 = guest_disk_risks[0]
        anomalies.append({
            "id": "VM-DISK-FULL",
            "category": "Capacity Risk" if en else "Kapasite Riski",
            "severity": "warning" if gd0["used_pct"] < 90 else "critical",
            "confidence": 96,
            "title": (f"Guest Disk Pressure (>80%) on {len(guest_disk_risks)} VM(s)" if en else f"{len(guest_disk_risks)} Sanal Makinede Disk Doluluk Riski (>%80)"),
            "detail": (f"'{gd0['vm']}' ({gd0['disk']}) is {gd0['used_pct']}% full ({gd0['free_gb']} GB free)." if en else f"'{gd0['vm']}' ({gd0['disk']}) diski %{gd0['used_pct']} dolu (Boş: {gd0['free_gb']} GB)."),
            "impact": ("May cause VSS snapshot failures or guest OS freeze." if en else "VSS snapshot hatalarına ve işletim sistemi kilitlenmesine yol açabilir."),
            "action": ("Clean up temporary/log files inside the guest OS or extend the virtual disk." if en else "Guest OS içinde gereksiz dosyaları temizleyin veya sanal diski genişletin.")
        })

    rpo_ages = []
    rpo_violations = []
    for pvm in protected_vms:
        h = hours_since(pvm.get("lastProtectedDate"))
        if h is not None:
            rpo_ages.append(h)
            if h > 24:
                rpo_violations.append({"name": pvm.get("name"), "platform": pvm.get("platform"), "hours": h, "job": pvm.get("jobName")})

    avg_rpo_hours = round(sum(rpo_ages) / len(rpo_ages), 1) if rpo_ages else 0.0
    rpo_compliance_pct = round(((len(protected_vms) - len(rpo_violations)) / len(protected_vms)) * 100, 1) if protected_vms else 100.0

    # 4. Storage Capacity & Forecast
    total_repo_cap_gb = 0.0
    total_repo_free_gb = 0.0
    has_hardened_repo = False
    repo_forecasts = []

    daily_change_est_gb = 0.0
    total_source_gb = sum(bytes_to_gb(v.get("usedSourceSizeBytes")) for v in protected_vms)
    total_backup_gb = sum(bytes_to_gb(b.get("totalRestorePointSizeBytes")) for b in vm_backups)
    if vm_backups:
        inc_sum = 0.0
        for b in vm_backups:
            rp = max(1, b.get("restorePoints") or 1)
            tot_b = bytes_to_gb(b.get("totalRestorePointSizeBytes"))
            lat_b = bytes_to_gb(b.get("latestRestorePointSizeBytes"))
            if rp > 1 and tot_b > lat_b:
                inc_sum += (tot_b - lat_b) / (rp - 1)
            else:
                inc_sum += lat_b * 0.04
        daily_change_est_gb = round(max(0.5, inc_sum), 2)

    for r in repos:
        cap = bytes_to_gb(r.get("capacityBytes"))
        free = bytes_to_gb(r.get("freeSpaceBytes"))
        used = round(max(0.0, cap - free), 2)
        used_pct = round((used / cap) * 100, 1) if cap > 0 else 0.0
        total_repo_cap_gb += cap
        total_repo_free_gb += free
        if "hardened" in str(r.get("type", "")).lower():
            has_hardened_repo = True

        oos_api = r.get("outOfSpaceInDays")
        est_days = oos_api if (isinstance(oos_api, (int, float)) and oos_api > 0) else (
            int(free / daily_change_est_gb) if daily_change_est_gb > 0 else 999
        )
        repo_forecasts.append({
            "name": r.get("name"),
            "type": r.get("type"),
            "state": r.get("state"),
            "path": r.get("path"),
            "capacity_gb": cap,
            "used_gb": used,
            "free_gb": free,
            "used_pct": used_pct,
            "daily_growth_gb": daily_change_est_gb,
            "predicted_days_left": est_days,
            "immutable": "hardened" in str(r.get("type", "")).lower(),
            "is_object_storage": False,
        })

        if used_pct >= 65:
            sev = "critical" if used_pct >= 85 else "warning"
            anomalies.append({
                "id": f"REPO-CAP-{r.get('repositoryId')}",
                "category": "Capacity Forecast" if en else "Kapasite Tahmini",
                "severity": sev,
                "confidence": 93,
                "title": (f"Repository '{r.get('name')}' is {used_pct}% Full (~{est_days} Days Left)" if en
                          else f"'{r.get('name')}' Deposu %{used_pct} Dolu (~{est_days} Gün Kaldı)"),
                "detail": (f"Capacity: {cap} GB, Used: {used} GB, Free: {free} GB. At ~{daily_change_est_gb} GB/day estimated growth, depletion is projected in ~{est_days} days." if en
                           else f"Kapasite: {cap} GB, Kullanılan: {used} GB, Boş: {free} GB. Günlük ~{daily_change_est_gb} GB artış tahminine göre dolma süresi: ~{est_days} gün."),
                "impact": ("All backup jobs will halt once the repository reaches 100% capacity." if en
                           else "Depo tamamen dolduğunda tüm yedekleme işleri durur."),
                "action": ("Review retention policies or expand repository/SOBR storage capacity." if en
                           else "Saklama politikalarını gözden geçirin veya ek disk/SOBR kapasitesi ekleyin.")
            })

    # Include Object Storage (S3 / MinIO / Azure / AWS) Repositories
    for o in object_storages:
        cap = bytes_to_gb(o.get("capacityBytes"))
        used = bytes_to_gb(o.get("usedSpaceBytes"))
        free = round(max(0.0, cap - used), 2) if cap > 0 else 0.0
        used_pct = round((used / cap) * 100, 1) if cap > 0 else 0.0
        total_repo_cap_gb += cap
        total_repo_free_gb += free
        is_imm = bool(o.get("isImmutable"))
        if is_imm:
            has_hardened_repo = True
        est_days = int(free / daily_change_est_gb) if (cap > 0 and daily_change_est_gb > 0) else 999
        repo_forecasts.append({
            "name": o.get("name"),
            "type": o.get("type") or "S3ObjectStorage",
            "state": "Available",
            "path": f"s3://{o.get('bucket') or '-'}" + (f" ({o.get('region')})" if o.get("region") else ""),
            "bucket": o.get("bucket") or "",
            "region": o.get("region") or "",
            "capacity_gb": cap,
            "used_gb": used,
            "free_gb": free,
            "used_pct": used_pct,
            "daily_growth_gb": daily_change_est_gb,
            "predicted_days_left": est_days,
            "immutable": is_imm,
            "immutability_days": o.get("immutabilityIntervalDays"),
            "is_object_storage": True,
        })

    # Unified Backup Copy, Replication, SureBackup & CDP Jobs
    extra_jobs: List[Dict[str, Any]] = []
    for cj in copy_jobs:
        extra_jobs.append({
            "category": "BackupCopy",
            "name": cj.get("name"),
            "status": cj.get("status") or "Unknown",
            "lastRun": cj.get("lastRun"),
            "durationSec": cj.get("lastRunDurationSec"),
            "transferredBytes": cj.get("lastTransferredDataBytes"),
            "description": cj.get("description") or "",
        })
    for rj in replication_jobs:
        extra_jobs.append({
            "category": "Replication",
            "name": rj.get("name"),
            "status": rj.get("status") or "Unknown",
            "lastRun": rj.get("lastRun"),
            "durationSec": rj.get("lastRunDurationSec"),
            "transferredBytes": rj.get("lastTransferredDataBytes"),
            "description": rj.get("description") or rj.get("platform") or "",
        })

    # Merge VBR Replicas & ReplicaJob sessions (covers Proxmox VE / CustomPlatform replicas!)
    seen_repl = {str(e.get("name") or "").lower() for e in extra_jobs if e["category"] == "Replication"}
    repl_sessions = [s for s in vbr_sessions if "replica" in str(s.get("sessionType") or "").lower()]
    for rep in (vbr.get("vbr_replicas") or []):
        rname = str(rep.get("name") or "").strip()
        if not rname or rname.lower() in seen_repl:
            continue
        seen_repl.add(rname.lower())
        msess = next((s for s in repl_sessions if rname.lower() in str(s.get("name") or "").lower()), None)
        res_st = ((msess.get("result") or {}).get("result") if msess else None) or ("Success" if str(rep.get("state") or "").lower() == "ready" else rep.get("state") or "Unknown")
        last_run = (msess.get("creationTime") if msess else None) or rep.get("creationTime")
        plat = rep.get("platformName") or "VBR"
        if plat == "CustomPlatform":
            plat = "Proxmox VE / CustomPlatform"
        extra_jobs.append({
            "category": "Replication",
            "name": rname,
            "status": res_st,
            "lastRun": last_run,
            "durationSec": None,
            "transferredBytes": None,
            "description": f"{plat} • {rep.get('type') or 'Replica'} ({rep.get('state') or 'Ready'})",
        })
    for s in repl_sessions:
        sname = str(s.get("name") or "").split(" (")[0].strip()
        if not sname or sname.lower() in seen_repl:
            continue
        seen_repl.add(sname.lower())
        res_st = (s.get("result") or {}).get("result") or s.get("state") or "Unknown"
        extra_jobs.append({
            "category": "Replication",
            "name": sname,
            "status": res_st,
            "lastRun": s.get("creationTime"),
            "durationSec": None,
            "transferredBytes": None,
            "description": str(s.get("sessionType") or "ReplicaJob"),
        })

    for sb in surebackup_jobs:
        extra_jobs.append({
            "category": "SureBackup",
            "name": sb.get("name"),
            "status": sb.get("status") or "Unknown",
            "lastRun": sb.get("lastRun"),
            "durationSec": sb.get("lastRunDurationSec"),
            "transferredBytes": None,
            "description": sb.get("description") or "",
        })
    seen_sb = {str(e.get("name") or "").lower() for e in extra_jobs if e["category"] == "SureBackup"}
    for s in vbr_sessions:
        if "surebackup" in str(s.get("sessionType") or "").lower():
            sname = str(s.get("name") or "").split(" (")[0].strip()
            if sname and sname.lower() not in seen_sb:
                seen_sb.add(sname.lower())
                extra_jobs.append({
                    "category": "SureBackup",
                    "name": sname,
                    "status": (s.get("result") or {}).get("result") or s.get("state") or "Unknown",
                    "lastRun": s.get("creationTime"),
                    "durationSec": None,
                    "transferredBytes": None,
                    "description": str(s.get("sessionType") or "SureBackup"),
                })
    for cp in cdp_policies:
        extra_jobs.append({
            "category": "CDP",
            "name": cp.get("name"),
            "status": cp.get("status") or cp.get("state") or "Unknown",
            "lastRun": cp.get("lastRun"),
            "durationSec": None,
            "transferredBytes": None,
            "description": cp.get("description") or "",
        })

    extra_failed = [ej for ej in extra_jobs if str(ej.get("status", "")).lower() in ("failed", "error")]
    if extra_failed:
        ef_names = ", ".join(f"{e['name']} ({e['category']})" for e in extra_failed[:4])
        anomalies.append({
            "id": "EXTRA-JOB-FAIL",
            "category": "Copy / Replication / SureBackup" if en else "Kopya / Replikasyon / SureBackup",
            "severity": "critical",
            "confidence": 98,
            "title": (f"{len(extra_failed)} Copy/Replication/SureBackup Job(s) Failed" if en
                      else f"{len(extra_failed)} Kopya/Replikasyon/SureBackup İşi Başarısız"),
            "detail": (f"Failed jobs: {ef_names}." if en else f"Hatalı işler: {ef_names}."),
            "impact": ("Offsite copy, DR readiness, or automated recovery verification is degraded." if en
                       else "3-2-1 kopya, felaket kurtarma (DR) veya otomatik kurtarma testi risk altında."),
            "action": ("Check target repository/host connectivity and job session logs in VBR." if en
                       else "VBR üzerinden hedef depo/sunucu erişimini ve iş oturum günlüklerini inceleyin.")
        })

    dedup_ratio = round(total_source_gb / total_backup_gb, 2) if total_backup_gb > 0 else 1.0
    dedup_savings_pct = round(max(0.0, (1 - (total_backup_gb / total_source_gb)) * 100), 1) if total_source_gb > 0 else 0.0

    # 5. Hardware Sensors & Datastores
    sensor_issues = [s for s in sensors if str(s.get("state", "")).lower() not in ("healthy", "ok", "normal", "unknown")]
    ds_issues = [ds for ds in vsphere_datastores if str(ds.get("connectionState", "")).lower() not in ("connected", "accessible", "ok")]

    if ds_issues:
        for ds in ds_issues:
            anomalies.append({
                "id": f"DS-ERR-{ds.get('datastoreId')}",
                "category": "Storage & vSphere" if en else "Depolama & vSphere",
                "severity": "critical",
                "confidence": 99,
                "title": (f"Datastore Unreachable: '{ds.get('name')}' ({ds.get('connectionState')})" if en
                          else f"Datastore Erişilemiyor: '{ds.get('name')}' (Yanıt Vermiyor)"),
                "detail": (f"Type: {ds.get('type')} | Path: {ds.get('moRef')}. ESXi host cannot reach this datastore." if en
                           else f"Tip: {ds.get('type')} | Yol: {ds.get('moRef')}. ESXi sunucusu bu depolama alanına erişemiyor."),
                "impact": ("Instant Recovery, vPower NFS, or VM operations on this datastore will fail." if en
                           else "Instant Recovery, vPower NFS veya bu alana bağlı yedek/VM işlemleri başarısız olur."),
                "action": ("Check vPower NFS service/network connectivity or unmount the stale NFS entry from ESXi." if en
                           else "vPower NFS servisini / ağ bağlantısını kontrol edin veya kullanılmayan eski bağlantıyı ESXi üzerinden kaldırın.")
            })

    if sensor_issues:
        anomalies.append({
            "id": "HW-SENSOR",
            "category": "Hardware Health" if en else "Donanım Sağlığı",
            "severity": "critical",
            "confidence": 96,
            "title": (f"{len(sensor_issues)} Hardware Sensor Alert(s) on Physical Host!" if en
                      else f"Fiziksel Sunucuda {len(sensor_issues)} Donanım Sensörü Uyarısı!"),
            "detail": ", ".join(f"{s.get('name')} ({s.get('state')})" for s in sensor_issues[:4]),
            "impact": ("Risk of physical hardware failure and unplanned host downtime." if en
                       else "Fiziksel donanım arızası ve planlanmamış kesinti riski."),
            "action": ("Inspect hardware event logs (iLO / iDRAC / iBMC) on the physical server." if en
                       else "Sunucu donanım yönetim arayüzünden (iLO / iDRAC / iBMC) arıza loglarını kontrol edin.")
        })

    # 5b. Backup Proxies Status, Task Load & vSphere VM Resource Correlation
    vone_proxies = vone.get("proxies", []) or []
    vbr_proxy_states = vbr.get("vbr_proxy_states", []) or []
    vbr_state_by_id = {str(p.get("id") or "").lower(): p for p in vbr_proxy_states if p.get("id")}
    vbr_state_by_name = {str(p.get("name") or "").lower(): p for p in vbr_proxy_states if p.get("name")}

    def _find_vm_metrics(host_hint: str, proxy_name: str):
        hints = [h.lower().strip() for h in (host_hint, proxy_name) if h and h.lower() not in ("this server", "localhost")]
        if not hints:
            return None
        for vm in vsphere_vms:
            vname = str(vm.get("name") or "").lower()
            vdns = str(vm.get("guestDnsName") or "").lower()
            vips = [str(ip).lower() for ip in (vm.get("guestIpAddresses") or [])]
            if any(h == vname or h == vdns or h in vips or (len(h) >= 4 and h in vname) for h in hints):
                disks = []
                max_disk_pct = None
                for gd in (vm.get("guestDisks") or []):
                    cap = gd.get("capacityBytes") or 0
                    free = gd.get("freeSpaceBytes") or 0
                    if cap > 0:
                        pct = round(((cap - free) / cap) * 100, 1)
                        disks.append({"name": gd.get("name"), "used_pct": pct, "free_gb": bytes_to_gb(free)})
                        max_disk_pct = pct if max_disk_pct is None else max(max_disk_pct, pct)
                return {
                    "vm_name": vm.get("name"),
                    "cpu_count": vm.get("cpuCount"),
                    "ram_gb": round((vm.get("memorySizeMb") or 0) / 1024, 1),
                    "power_state": vm.get("powerState"),
                    "max_disk_pct": max_disk_pct,
                    "disks": disks,
                }
        return None

    proxy_list: List[Dict[str, Any]] = []
    seen_proxy_ids = set()
    for p in vone_proxies:
        puid = str(p.get("proxyUidInVbr") or "").lower()
        pname = str(p.get("name") or "")
        vst = vbr_state_by_id.get(puid) or vbr_state_by_name.get(pname.lower()) or {}
        if puid:
            seen_proxy_ids.add(puid)
        seen_proxy_ids.add(pname.lower())

        raw_state = str(p.get("state") or "Unknown")
        is_online = vst.get("isOnline")
        if is_online is None:
            is_online = raw_state.lower() in ("ok", "available", "online", "healthy", "connected")
        enabled = bool(p.get("enabled", True)) and not bool(vst.get("isDisabled", False))
        running = int(p.get("runningTasks") or 0)
        max_tasks = int(p.get("maxConcurrentTasks") or 0)
        task_pct = round((running / max_tasks) * 100, 1) if max_tasks > 0 else 0.0
        host_name = vst.get("hostName") or "-"
        vm_res = _find_vm_metrics(host_name, pname)

        proxy_list.append({
            "name": pname,
            "type": p.get("type") or vst.get("type") or "Proxy",
            "host": host_name,
            "version": p.get("version") or "-",
            "enabled": enabled,
            "online": bool(is_online),
            "state": "Online" if is_online else "Offline",
            "raw_state": raw_state,
            "running_tasks": running,
            "max_tasks": max_tasks,
            "task_pct": task_pct,
            "transport_mode": p.get("transportMode") or "-",
            "throttling": bool(p.get("throttlingEnabled", False)),
            "upgrade_required": bool(p.get("upgradeRequired", False) or vst.get("isOutOfDate", False)),
            "vm_resources": vm_res,
        })

    for vp in vbr_proxy_states:
        pid = str(vp.get("id") or "").lower()
        pname = str(vp.get("name") or "")
        if pid in seen_proxy_ids or pname.lower() in seen_proxy_ids:
            continue
        is_online = bool(vp.get("isOnline", True))
        enabled = not bool(vp.get("isDisabled", False))
        host_name = vp.get("hostName") or "-"
        proxy_list.append({
            "name": pname,
            "type": vp.get("type") or "Proxy",
            "host": host_name,
            "version": "-",
            "enabled": enabled,
            "online": is_online,
            "state": "Online" if is_online else "Offline",
            "raw_state": "Ok" if is_online else "Offline",
            "running_tasks": 0,
            "max_tasks": 0,
            "task_pct": 0.0,
            "transport_mode": "-",
            "throttling": False,
            "upgrade_required": bool(vp.get("isOutOfDate", False)),
            "vm_resources": _find_vm_metrics(host_name, pname),
        })

    proxies_down = [px for px in proxy_list if px["enabled"] and not px["online"]]
    proxies_saturated = [px for px in proxy_list if px["online"] and px["max_tasks"] > 0 and px["task_pct"] >= 85]
    proxies_outdated = [px for px in proxy_list if px["upgrade_required"]]
    proxies_disabled = [px for px in proxy_list if not px["enabled"]]

    if proxies_down:
        pd_names = ", ".join(p["name"] for p in proxies_down[:4])
        anomalies.append({
            "id": "PROXY-DOWN",
            "category": "Backup Proxies" if en else "Yedekleme Proxy'leri",
            "severity": "critical",
            "confidence": 99,
            "title": (f"{len(proxies_down)} Backup Proxy Server(s) Offline (DOWN)!" if en
                      else f"{len(proxies_down)} Yedekleme Proxy Sunucusu Çevrimdışı (DOWN)!"),
            "detail": (f"Unreachable proxies: {pd_names}." if en else f"Erişilemeyen proxy sunucuları: {pd_names}."),
            "impact": ("Backup and replication jobs assigned to these proxies will fail or slow down." if en
                       else "Bu proxy'lere atanmış yedekleme ve replikasyon işleri hata verir veya yavaşlar."),
            "action": ("Check proxy server power/network status and Veeam Transport service." if en
                       else "Proxy sunucusunun erişilebilirliğini ve Veeam Transport servisini kontrol edin.")
        })
    if proxies_saturated:
        ps_names = ", ".join(f"{p['name']} ({p['running_tasks']}/{p['max_tasks']})" for p in proxies_saturated[:3])
        anomalies.append({
            "id": "PROXY-SATURATED",
            "category": "Backup Proxies" if en else "Yedekleme Proxy'leri",
            "severity": "warning",
            "confidence": 94,
            "title": (f"{len(proxies_saturated)} Proxy Server(s) at High Task Saturation (>85%)" if en
                      else f"{len(proxies_saturated)} Proxy Sunucusunda Görev Darboğazı (>%85)"),
            "detail": (f"Saturated proxies: {ps_names}." if en else f"Dolu proxy'ler: {ps_names}."),
            "impact": ("Concurrent backup/replication jobs will queue and exceed backup windows." if en
                       else "Eşzamanlı yedekleme/replikasyon işleri kuyrukta bekler ve pencere süresi uzar."),
            "action": ("Increase concurrent task slots if CPU/RAM allows, or deploy an additional proxy." if en
                       else "CPU/RAM uygunsa eşzamanlı görev sayısını artırın veya ek proxy sunucusu ekleyin.")
        })
    if proxies_outdated:
        po_names = ", ".join(p["name"] for p in proxies_outdated[:4])
        anomalies.append({
            "id": "PROXY-OUTDATED",
            "category": "Backup Proxies" if en else "Yedekleme Proxy'leri",
            "severity": "warning",
            "confidence": 97,
            "title": (f"{len(proxies_outdated)} Proxy Server(s) Require Component Upgrade" if en
                      else f"{len(proxies_outdated)} Proxy Sunucusu Güncelleme Bekliyor"),
            "detail": (f"Out-of-date proxies: {po_names}." if en else f"Eski sürümdeki proxy'ler: {po_names}."),
            "impact": ("Version mismatch with VBR server can cause transport errors or degraded speed." if en
                       else "VBR sunucusuyla sürüm uyumsuzluğu aktarım hatalarına veya yavaşlamaya yol açabilir."),
            "action": ("Run component upgrade from VBR Backup Infrastructure -> Backup Proxies." if en
                       else "VBR üzerinden Backup Infrastructure -> Backup Proxies bölümünden bileşen güncellemesi yapın.")
        })
    if proxies_disabled:
        pdis_names = ", ".join(p["name"] for p in proxies_disabled[:4])
        anomalies.append({
            "id": "PROXY-DISABLED",
            "category": "Backup Proxies" if en else "Yedekleme Proxy'leri",
            "severity": "warning",
            "confidence": 95,
            "title": (f"{len(proxies_disabled)} Backup Proxy Server(s) Disabled" if en
                      else f"{len(proxies_disabled)} Yedekleme Proxy Sunucusu Devre Dışı"),
            "detail": (f"Disabled proxies: {pdis_names}." if en else f"Devre dışı proxy'ler: {pdis_names}."),
            "impact": ("Reduced backup throughput and failover redundancy." if en
                       else "Yedekleme aktarım kapasitesi ve yedeklilik azalır."),
            "action": ("Re-enable the proxy in VBR if maintenance is complete." if en
                       else "Bakım tamamlandıysa VBR üzerinden proxy sunucusunu tekrar etkinleştirin.")
        })

    # 5c. Per-Job Schedules, Backup Mode (Incremental/Full), Synthetic/Active Full & Retention/GFS Matrix
    day_tr = {
        "monday": "Pzt", "tuesday": "Sal", "wednesday": "Çar", "thursday": "Per",
        "friday": "Cum", "saturday": "Cmt", "sunday": "Paz",
    }
    day_en = {
        "monday": "Mon", "tuesday": "Tue", "wednesday": "Wed", "thursday": "Thu",
        "friday": "Fri", "saturday": "Sat", "sunday": "Sun",
    }
    ord_tr = {"first": "1.", "second": "2.", "third": "3.", "fourth": "4.", "last": "Son"}

    def _fmt_days(days_list):
        dmap = day_en if en else day_tr
        return ", ".join(dmap.get(str(d).lower(), str(d)) for d in (days_list or []))

    def _fmt_full_rule(rule: Dict[str, Any], label: str) -> Optional[str]:
        if not isinstance(rule, dict) or not rule.get("isEnabled"):
            return None
        wk = rule.get("weekly") or {}
        mo = rule.get("monthly") or {}
        parts = []
        if wk.get("isEnabled"):
            ds = _fmt_days(wk.get("days"))
            parts.append((f"Weekly ({ds})" if en else f"Haftalık ({ds})") if ds else ("Weekly" if en else "Haftalık"))
        if mo.get("isEnabled"):
            dn = str(mo.get("dayNumberInMonth") or "")
            dw = str(mo.get("dayOfWeek") or "").lower()
            if en:
                parts.append(f"Monthly ({dn} {day_en.get(dw, dw)})")
            else:
                parts.append(f"Aylık ({ord_tr.get(dn.lower(), dn)} {day_tr.get(dw, dw)})")
        detail = " + ".join(parts) if parts else ("Enabled" if en else "Açık")
        return f"{label}: {detail}"

    vbr_jobs_raw = vbr.get("vbr_jobs", []) or []
    vbr_states_raw = vbr.get("vbr_job_states", []) or []
    vbr_jobs_by_name = {str(j.get("name") or "").lower(): j for j in vbr_jobs_raw if j.get("name")}
    vbr_states_by_name = {str(s.get("name") or "").lower(): s for s in vbr_states_raw if s.get("name")}
    vone_jobs_by_name = {str(j.get("name") or "").lower(): j for j in jobs if j.get("name")}
    vone_copy_by_name = {str(j.get("name") or "").lower(): j for j in copy_jobs if j.get("name")}

    all_sched_names = []
    for src_dict in (vbr_jobs_by_name, vbr_states_by_name, vone_jobs_by_name, vone_copy_by_name):
        for kname in src_dict.keys():
            if kname not in all_sched_names:
                all_sched_names.append(kname)

    job_schedules: List[Dict[str, Any]] = []
    for kname in all_sched_names:
        vj = vbr_jobs_by_name.get(kname) or {}
        vs = vbr_states_by_name.get(kname) or {}
        oj = vone_jobs_by_name.get(kname) or vone_copy_by_name.get(kname) or {}

        disp_name = vj.get("name") or vs.get("name") or oj.get("name") or kname
        jtype = vj.get("type") or (vs.get("type") if vs.get("type") not in (None, "Unknown") else None) or oj.get("platform") or "VM"
        status_val = oj.get("status") or vs.get("lastResult") or vs.get("status") or "Unknown"
        repo_name = vs.get("repositoryName") or "-"
        obj_cnt = vs.get("objectsCount")
        next_raw = str(vs.get("nextRunPolicy") or "").strip()
        is_unsched_str = (not next_raw) or ("not scheduled" in next_raw.lower())

        # Schedule parsing
        sched = vj.get("schedule") or {}
        scheduled = False
        sched_text = ""
        if sched:
            if sched.get("scheduleMode") == "Continuous" or sched.get("type") == "Immediate":
                scheduled = True
                sched_text = "Continuous (Immediate)" if en else "Sürekli (Anlık / Immediate)"
            else:
                auto = bool(sched.get("runAutomatically", False))
                scheduled = auto
                sub = ""
                daily = sched.get("daily") or {}
                monthly = sched.get("monthly") or {}
                period = sched.get("periodically") or {}
                cont = sched.get("continuously") or {}
                after = sched.get("afterThisJob") or {}
                if daily.get("isEnabled"):
                    lt = daily.get("localTime") or ""
                    dk = str(daily.get("dailyKind") or "Everyday")
                    if dk.lower() == "everyday":
                        sub = f"Daily {lt}" if en else f"Her gün {lt}"
                    else:
                        sub = f"{dk} ({_fmt_days(daily.get('days'))}) {lt}"
                elif monthly.get("isEnabled"):
                    sub = (f"Monthly {monthly.get('localTime') or ''}" if en else f"Aylık {monthly.get('localTime') or ''}")
                elif period.get("isEnabled"):
                    sub = (f"Every {period.get('frequency', 1)} {period.get('periodicallyKind', 'Hours')}" if en
                           else f"Her {period.get('frequency', 1)} saatte bir")
                elif cont.get("isEnabled"):
                    sub = "Continuous" if en else "Sürekli"
                elif after.get("isEnabled"):
                    sub = "After another job" if en else "Başka işten sonra"
                if auto:
                    sched_text = sub or ("Scheduled" if en else "Zamanlı")
                else:
                    sched_text = (f"Manual (Configured: {sub})" if (en and sub) else (f"Manuel (Ayarlı: {sub})" if sub else ("Manual" if en else "Manuel")))
        else:
            if not is_unsched_str:
                scheduled = True
                sched_text = next_raw
            else:
                sched_text = "Not scheduled (Manual)" if en else "Zamanlanmamış (Manuel)"

        # Backup Mode, Synthetic/Active Full & Retention/GFS
        st_cfg = vj.get("storage") or {}
        adv = st_cfg.get("advancedSettings") or {}
        ret = st_cfg.get("retentionPolicy") or {}
        gfs = st_cfg.get("gfsPolicy") or {}
        has_gfs = bool(gfs.get("isEnabled"))

        if vj:
            if jtype == "BackupCopy":
                mode_text = "Backup Copy (3-2-1)"
                full_text = "Follows source chain" if en else "Kaynak zinciri takip eder"
            else:
                bmode = str(adv.get("backupModeType") or "Incremental")
                mode_text = ("Incremental" if en else "Artımlı (Incremental)") if "reverse" not in bmode.lower() else ("Reverse Incremental" if en else "Ters Artımlı (Reverse)")
                sf = _fmt_full_rule(adv.get("synthenticFulls") or adv.get("syntheticFulls") or {}, "Synthetic Full")
                af = _fmt_full_rule(adv.get("activeFulls") or {}, "Active Full")
                fp = [x for x in (sf, af) if x]
                full_text = " • ".join(fp) if fp else ("Forever Forward Incremental" if en else "Sürekli Artımlı (Full yok)")

            ret_parts = []
            if ret.get("quantity"):
                rtype = str(ret.get("type") or "Days")
                if not en and rtype.lower() == "days":
                    rtype = "Gün"
                elif not en and rtype.lower() == "restorepoints":
                    rtype = "Nokta"
                ret_parts.append(f"{ret.get('quantity')} {rtype}")
            if has_gfs:
                glist = []
                gw = gfs.get("weekly") or {}
                gm = gfs.get("monthly") or {}
                gy = gfs.get("yearly") or {}
                if gw.get("isEnabled"):
                    glist.append(f"{gw.get('keepForNumberOfWeeks')}w ({gw.get('desiredTime','')})" if en else f"{gw.get('keepForNumberOfWeeks')} Hafta ({day_tr.get(str(gw.get('desiredTime','')).lower(), gw.get('desiredTime',''))})")
                if gm.get("isEnabled"):
                    glist.append(f"{gm.get('keepForNumberOfMonths')}m" if en else f"{gm.get('keepForNumberOfMonths')} Ay")
                if gy.get("isEnabled"):
                    glist.append(f"{gy.get('keepForNumberOfYears')}y" if en else f"{gy.get('keepForNumberOfYears')} Yıl")
                ret_parts.append("GFS: " + (", ".join(glist) if glist else ("On" if en else "Açık")))
            else:
                ret_parts.append("GFS: Off" if en else "GFS: Kapalı")
            ret_text = " • ".join(ret_parts) if ret_parts else "-"
        else:
            # Proxmox / CustomPlatform fallback from VBR sessions
            ms = next((s for s in vbr_sessions if disp_name.lower() in str(s.get("name") or "").lower()), None)
            if ms and "(full)" in str(ms.get("name") or "").lower():
                mode_text = "Last Session: Full" if en else "Son Oturum: Full"
            elif ms and "(incremental)" in str(ms.get("name") or "").lower():
                mode_text = "Last Session: Incremental" if en else "Son Oturum: Artımlı"
            else:
                mode_text = "Incremental (Plugin)" if en else "Artımlı (Eklenti)"
            full_text = "Managed in VBR UI (Proxmox API)" if en else "VBR Konsoldan yönetilir (Proxmox)"
            ret_text = "-"

        job_schedules.append({
            "name": disp_name,
            "platform": jtype,
            "status": status_val,
            "scheduled": scheduled,
            "has_gfs": has_gfs,
            "schedule_text": sched_text,
            "next_run": ("Not scheduled" if en else "Zamanlanmamış") if is_unsched_str else next_raw,
            "backup_mode": mode_text,
            "full_policy": full_text,
            "retention_gfs": ret_text,
            "repository": repo_name,
            "objects_count": obj_cnt,
        })

    # 6. Alarms
    active_alarms = [a for a in alarms if str(a.get("status", "")).lower() not in ("resolved", "acknowledged")]
    flapping_alarms = [a for a in alarms if (a.get("repeatCount") or 0) >= 3]
    if flapping_alarms:
        fa = flapping_alarms[0]
        anomalies.append({
            "id": "ALARM-FLAP",
            "category": "Alarm Correlation" if en else "Alarm Korelasyonu",
            "severity": "info",
            "confidence": 88,
            "title": (f"Flapping Alarm Pattern: '{fa.get('name')}' ({fa.get('repeatCount')}x)" if en
                      else f"Tekrarlayan Alarm Örüntüsü: '{fa.get('name')}' ({fa.get('repeatCount')} kez)"),
            "detail": (f"Source: {(fa.get('alarmSource') or {}).get('objectName', '-')}. {len(flapping_alarms)} alarm(s) triggered repeatedly." if en
                       else f"Kaynak: {(fa.get('alarmSource') or {}).get('objectName', '-')}. Toplam {len(flapping_alarms)} alarm birden fazla kez tekrarlanmış."),
            "impact": ("Causes alert fatigue and may mask genuine critical incidents." if en else "Alarm yorgunluğu yaratır ve gerçek kritik olayların gözden kaçmasına neden olabilir."),
            "action": ("Calibrate alarm thresholds or stabilize the underlying hardware/service." if en else "Alarm eşik değerlerini düzenleyin veya kök donanım/servis kaynağını stabilize edin.")
        })

    # 7. Malware
    malware_count = len(malware_events)
    if malware_count > 0:
        anomalies.append({
            "id": "SEC-MALWARE",
            "category": "Cybersecurity" if en else "Siber Güvenlik",
            "severity": "critical",
            "confidence": 100,
            "title": (f"CRITICAL: {malware_count} Malware Detection Event(s)!" if en else f"KRİTİK: {malware_count} Zararlı Yazılım Olayı Algılandı!"),
            "detail": ("VBR Malware Detection engine flagged suspicious activity." if en else "VBR zararlı yazılım tespit motoru şüpheli aktivite raporladı."),
            "impact": ("Risk of infected restore points across backup chains." if en else "Yedek zincirlerinin zararlı yazılımla enfekte olma riski."),
            "action": ("Isolate affected VMs immediately and perform Secure Restore." if en else "Etkilenen VM'leri izole edin ve temiz kurtarma için Secure Restore uygulayın.")
        })

    # S3 / Object Storage Immutability & SureBackup Analytics
    s3_non_immut = [r for r in repo_forecasts if r.get("is_object_storage") and not r.get("immutable")]
    if s3_non_immut:
        s3_names = ", ".join(r["name"] for r in s3_non_immut[:3])
        anomalies.append({
            "id": "S3-NO-IMMUT",
            "category": "S3 / Object Storage" if en else "S3 / Nesne Depolama",
            "severity": "warning",
            "confidence": 95,
            "title": (f"{len(s3_non_immut)} S3 Repository Missing Immutability" if en
                      else f"{len(s3_non_immut)} S3 Deposunda Değiştirilemezlik (Immutability) Kapalı"),
            "detail": (f"Object storage without Object Lock immutability: {s3_names}." if en
                       else f"Object Lock değişmezliği aktif olmayan S3 depoları: {s3_names}."),
            "impact": ("Offsite S3 backup copies remain vulnerable to deletion or ransomware encryption." if en
                       else "S3 üzerindeki kopya yedekler silinme veya fidye yazılımı saldırılarına karşı korunmasız kalır."),
            "action": ("Enable Object Locking (without Default Retention) on the bucket and activate Immutability in VBR." if en
                       else "MinIO/S3 bucket'ında (Default Retention kapalı olacak şekilde) Object Lock açıp VBR'da Immutability etkinleştirin.")
        })

    copy_cnt = sum(1 for e in extra_jobs if e["category"] == "BackupCopy")
    repl_cnt = sum(1 for e in extra_jobs if e["category"] == "Replication")
    sure_cnt = sum(1 for e in extra_jobs if e["category"] == "SureBackup")
    cdp_cnt = sum(1 for e in extra_jobs if e["category"] == "CDP")
    s3_cnt = len(object_storages)

    if sure_cnt == 0 and len(protected_vms) > 0:
        anomalies.append({
            "id": "NO-SUREBACKUP",
            "category": "Recovery Verification" if en else "Kurtarma Doğrulaması",
            "severity": "info",
            "confidence": 90,
            "title": ("No SureBackup Recovery Verification Configured" if en
                      else "SureBackup Otomatik Kurtarma Testi Tanımlı Değil"),
            "detail": (f"{len(protected_vms)} protected VM(s) have no automated SureBackup verification job." if en
                       else f"{len(protected_vms)} korunan VM için otomatik kurtarma doğrulama (SureBackup) işi bulunmuyor."),
            "impact": ("Backup recoverability and boot integrity are not automatically verified." if en
                       else "Yedeklerin açılabilirliği ve bütünlüğü otomatik olarak doğrulanmıyor."),
            "action": ("Create a Virtual Lab and SureBackup job in VBR to test critical VM backups periodically." if en
                       else "Kritik VM yedeklerini düzenli test etmek için VBR üzerinde SureBackup işi oluşturun.")
        })

    backup_score = max(0, min(100, int(
        job_success_rate * 0.50
        + (100 - min(40, len(unprotected_vsphere) * 12)) * 0.22
        + (100 - min(30, len(stale_jobs) * 4)) * 0.18
        + (10 if copy_cnt > 0 else 0)
        + (5 if repl_cnt > 0 else 0)
        + (5 if sure_cnt > 0 else 0)
        - len(extra_failed) * 10
        - len(proxies_down) * 15
    )))
    used_repo_pct = round(((total_repo_cap_gb - total_repo_free_gb) / total_repo_cap_gb) * 100, 1) if total_repo_cap_gb else 0.0
    storage_score = max(0, min(100, int(100 - max(0, used_repo_pct - 45) * 1.4 - len(ds_issues) * 15)))
    hardware_score = max(0, min(100, int(100 - len(sensor_issues) * 15 - len(ds_issues) * 10)))
    s3_immut_bonus = 8 if any(r.get("is_object_storage") and r.get("immutable") for r in repo_forecasts) else 0
    copy_bonus = 7 if copy_cnt > 0 else 0
    ransomware_score = max(0, min(100, int((40 if has_hardened_repo else 15) + s3_immut_bonus + copy_bonus + (security_score * 0.45) - (malware_count * 30))))
    efficiency_score = max(0, min(100, int(min(100, 50 + dedup_savings_pct * 0.6))))

    overall_health = round(
        security_score * 0.20 +
        backup_score * 0.25 +
        storage_score * 0.15 +
        hardware_score * 0.15 +
        ransomware_score * 0.15 +
        efficiency_score * 0.10
    )

    sev_rank = {"critical": 0, "warning": 1, "info": 2}
    anomalies.sort(key=lambda x: (sev_rank.get(x["severity"], 9), -x["confidence"]))

    if en:
        health_label = ("EXCELLENT" if overall_health >= 85 else "GOOD (MONITOR)" if overall_health >= 70 else "MODERATE RISK" if overall_health >= 55 else "CRITICAL ACTION NEEDED")
    else:
        health_label = ("MÜKEMMEL" if overall_health >= 85 else "İYİ (İZLENMELİ)" if overall_health >= 70 else "ORTA RİSKLİ" if overall_health >= 55 else "KRİTİK MÜDAHALE GEREKLİ")

    crit_cnt = sum(1 for a in anomalies if a["severity"] == "critical")
    warn_cnt = sum(1 for a in anomalies if a["severity"] == "warning")

    if en:
        exec_summary = (
            f"Infrastructure Assessment: Overall health score is {overall_health}/100 ({health_label}). "
            f"Analyzed {len(vone.get('backup_servers', []))} VBR server(s), {job_total} VM backup jobs ({job_success_rate}% success), "
            f"{copy_cnt} Backup Copy, {repl_cnt} Replication, {sure_cnt} SureBackup job(s), {s3_cnt} S3 Object Storage repo(s), "
            f"{len(protected_vms)} protected VMs, {len(vsphere_hosts)} physical host(s) ({len(sensors)} sensors), and {bp_total} security rules in real time. "
            f"Detected {crit_cnt} critical and {warn_cnt} warning findings. "
        )
        if has_hardened_repo:
            exec_summary += f"Immutable storage is active ({round(total_repo_free_gb, 1)} GB total free, {used_repo_pct}% used). "
        if unprotected_vsphere:
            exec_summary += f"Top priority: Protect {len(unprotected_vsphere)} unprotected vSphere VM(s). "
        if ds_issues:
            exec_summary += f"Also resolve unreachable datastore '{ds_issues[0].get('name')}'."
        if proxies_down:
            exec_summary += f" CRITICAL: {len(proxies_down)} backup proxy server(s) offline ({proxies_down[0]['name']})."
    else:
        exec_summary = (
            f"Altyapı Değerlendirmesi: Genel sağlık skoru {overall_health}/100 ({health_label}). "
            f"Veeam ONE ve VBR üzerinden {len(vone.get('backup_servers', []))} sunucu, "
            f"{job_total} VM yedekleme işi (%{job_success_rate} başarı), {copy_cnt} Backup Copy, {repl_cnt} Replikasyon, {sure_cnt} SureBackup işi, "
            f"{s3_cnt} S3/Nesne deposu, {len(protected_vms)} korunan VM, {len(vsphere_hosts)} fiziksel sunucu ({len(sensors)} sensör) ve {bp_total} güvenlik kuralı canlı analiz edildi. "
            f"Toplam {crit_cnt} kritik ve {warn_cnt} uyarı bulgusu tespit edildi. "
        )
        if has_hardened_repo:
            exec_summary += f"Değiştirilemez (Immutable) depolama aktif (Toplam kalan: {round(total_repo_free_gb, 1)} GB, doluluk %{used_repo_pct}). "
        if unprotected_vsphere:
            exec_summary += f"Öncelikli aksiyon: Yedeklenmeyen {len(unprotected_vsphere)} sanal makine koruma altına alınmalı. "
        if ds_issues:
            exec_summary += f"Ayrıca '{ds_issues[0].get('name')}' veri deposunun erişilemez durumu giderilmelidir."
        if proxies_down:
            exec_summary += f" KRİTİK: {len(proxies_down)} yedekleme proxy sunucusu çevrimdışı ({proxies_down[0]['name']})!"

    if proxies_down:
        recommendations.append({
            "priority": "P1 - Urgent" if en else "P1 - Acil",
            "title": (f"Restore Offline Backup Proxy '{proxies_down[0]['name']}'" if en else f"Çevrimdışı Proxy Sunucusunu Ayağa Kaldır: '{proxies_down[0]['name']}'"),
            "detail": ", ".join(p["name"] for p in proxies_down[:4]),
            "gain": "+15 Backup Score" if en else "+15 Yedekleme Skoru"
        })
    if proxies_outdated:
        recommendations.append({
            "priority": "P2 - Update" if en else "P2 - Güncelleme",
            "title": (f"Upgrade {len(proxies_outdated)} Out-of-Date Proxy Server(s)" if en else f"{len(proxies_outdated)} Eski Sürüm Proxy Sunucusunu Güncelle"),
            "detail": ", ".join(p["name"] for p in proxies_outdated[:4]),
            "gain": "Stable Transport" if en else "Kararlı Aktarım"
        })
    if extra_failed:
        recommendations.append({
            "priority": "P1 - Urgent" if en else "P1 - Acil",
            "title": (f"Fix {len(extra_failed)} Failed Copy/Replication/SureBackup Job(s)" if en else f"{len(extra_failed)} Hatalı Copy/Replikasyon/SureBackup İşini Düzelt"),
            "detail": ", ".join(e["name"] for e in extra_failed[:4]),
            "gain": "+10 DR Score" if en else "+10 DR Skoru"
        })
    if s3_non_immut:
        recommendations.append({
            "priority": "P2 - Security" if en else "P2 - Güvenlik",
            "title": (f"Enable Immutability on S3 '{s3_non_immut[0]['name']}'" if en else f"'{s3_non_immut[0]['name']}' S3 Deposunda Immutability Aç"),
            "detail": ("Enable Object Locking (without Default Retention) for ransomware-proof 3-2-1 copies." if en else "Fidye yazılımına karşı korumalı 3-2-1 kopya için Object Lock (Default Retention kapalı) etkinleştirin."),
            "gain": "+8 Ransomware Score" if en else "+8 Fidye Koruması"
        })
    if sure_cnt == 0 and len(protected_vms) > 0:
        recommendations.append({
            "priority": "P3 - Verification" if en else "P3 - Doğrulama",
            "title": ("Configure Automated SureBackup Verification" if en else "Otomatik SureBackup Doğrulaması Kur"),
            "detail": ("Periodically test boot & integrity of critical VM backups." if en else "Kritik VM yedeklerinin açılabilirliğini ve bütünlüğünü periyodik test edin."),
            "gain": "+5 SLA Score" if en else "+5 SLA Skoru"
        })

    if unprotected_vsphere:
        recommendations.append({
            "priority": "P1 - Urgent" if en else "P1 - Acil",
            "title": (f"Add {len(unprotected_vsphere)} Unprotected VM(s) to Backup Plan" if en else f"{len(unprotected_vsphere)} Yedeksiz VM'i Yedekleme Planına Ekle"),
            "detail": ", ".join(u["name"] for u in unprotected_vsphere[:6]),
            "gain": "+15 SLA Score" if en else "+15 SLA Skoru"
        })
    if ds_issues:
        recommendations.append({
            "priority": "P1 - Urgent" if en else "P1 - Acil",
            "title": (f"Fix Unreachable Datastore '{ds_issues[0].get('name')}'" if en else f"Erişilemeyen '{ds_issues[0].get('name')}' Deposunu Düzelt"),
            "detail": (f"NotResponding on host ({vsphere_hosts[0].get('name') if vsphere_hosts else '-'})." if en else f"Sunucu ({vsphere_hosts[0].get('name') if vsphere_hosts else '-'}) üzerinde yanıt vermiyor."),
            "gain": "+15 Infra Score" if en else "+15 Altyapı Skoru"
        })
    if bp_failed:
        recommendations.append({
            "priority": "P2 - High" if en else "P2 - Yüksek",
            "title": (f"Remediate {len(bp_failed)} Security Best Practice Rules" if en else f"{len(bp_failed)} Uygulanmamış Güvenlik Kuralını Düzelt"),
            "detail": bp_failed[0].get("bestPracticeName", ""),
            "gain": (f"+{min(20, len(bp_failed)*2)} Security Score" if en else f"+{min(20, len(bp_failed)*2)} Güvenlik Skoru")
        })
    if used_repo_pct >= 60:
        recommendations.append({
            "priority": "P2 - Capacity" if en else "P2 - Kapasite",
            "title": "Plan Repository Capacity Expansion" if en else "Depo Kapasite Planlaması Yap",
            "detail": (f"Usage {used_repo_pct}% ({round(total_repo_free_gb,1)} GB free). Projected full in ~{repo_forecasts[0]['predicted_days_left'] if repo_forecasts else '?'} days." if en
                       else f"Doluluk %{used_repo_pct} ({round(total_repo_free_gb,1)} GB boş). Tahmini dolma: ~{repo_forecasts[0]['predicted_days_left'] if repo_forecasts else '?'} gün."),
            "gain": "Uninterrupted Backups" if en else "Kesintisiz Yedekleme"
        })
    if stale_jobs:
        recommendations.append({
            "priority": "P3 - Optimize" if en else "P3 - Optimizasyon",
            "title": (f"Review {len(stale_jobs)} Stale/Inactive Backup Jobs" if en else f"{len(stale_jobs)} Eski/Pasif Yedekleme İşini İncele"),
            "detail": ("Check schedules for jobs inactive over 48 hours." if en else "48 saatten uzun süredir çalışmayan işlerin zamanlamalarını kontrol edin."),
            "gain": "Fresh RPO" if en else "Güncel RPO"
        })

    radar_labels = (
        ["Security & Compliance", "Backup & RPO", "Storage Capacity", "Hardware & Host", "Ransomware Defense", "Data Efficiency"]
        if en else
        ["Güvenlik & Uyum", "Yedekleme & RPO", "Depolama Kapasitesi", "Donanım & Sunucu", "Fidye Koruması", "Veri Verimliliği"]
    )

    return {
        "overall_health_score": overall_health,
        "health_label": health_label,
        "executive_summary": exec_summary,
        "radar": {
            "labels": radar_labels,
            "scores": [security_score, backup_score, storage_score, hardware_score, ransomware_score, efficiency_score]
        },
        "kpis": {
            "overall_health": overall_health,
            "security_score": security_score,
            "job_success_rate": job_success_rate,
            "jobs_total": job_total,
            "jobs_success": job_success,
            "jobs_warning": job_warning,
            "jobs_failed": job_failed,
            "protected_vms": len(protected_vms),
            "unprotected_vms": len(unprotected_vsphere),
            "backup_chains": len(vm_backups),
            "repo_capacity_gb": round(total_repo_cap_gb, 1),
            "repo_free_gb": round(total_repo_free_gb, 1),
            "repo_used_pct": used_repo_pct,
            "total_source_gb": round(total_source_gb, 1),
            "total_backup_gb": round(total_backup_gb, 1),
            "dedup_ratio": dedup_ratio,
            "dedup_savings_pct": dedup_savings_pct,
            "daily_growth_gb": daily_change_est_gb,
            "avg_rpo_hours": avg_rpo_hours,
            "rpo_compliance_pct": rpo_compliance_pct,
            "active_alarms": len(active_alarms),
            "total_alarms": len(alarms),
            "bp_total": bp_total,
            "bp_passed": bp_passed,
            "bp_failed": len(bp_failed),
            "bp_warning": len(bp_warning),
            "sensors_total": len(sensors),
            "sensors_issues": len(sensor_issues),
            "malware_events": malware_count,
            "has_hardened_repo": has_hardened_repo,
            "object_repos_total": len(object_storages),
            "scaleout_repos_total": len(scaleout_repos),
            "copy_jobs_total": sum(1 for e in extra_jobs if e["category"] == "BackupCopy"),
            "replication_jobs_total": sum(1 for e in extra_jobs if e["category"] == "Replication"),
            "surebackup_jobs_total": sum(1 for e in extra_jobs if e["category"] == "SureBackup"),
            "cdp_policies_total": sum(1 for e in extra_jobs if e["category"] == "CDP"),
            "proxies_total": len(proxy_list),
            "proxies_online": sum(1 for px in proxy_list if px["online"]),
            "proxies_down": len(proxies_down),
            "proxies_running_tasks": sum(px["running_tasks"] for px in proxy_list),
            "proxies_max_tasks": sum(px["max_tasks"] for px in proxy_list),
            "sched_total": len(job_schedules),
            "sched_auto": sum(1 for js in job_schedules if js["scheduled"]),
            "sched_manual": sum(1 for js in job_schedules if not js["scheduled"]),
            "sched_gfs": sum(1 for js in job_schedules if js["has_gfs"]),
        },
        "bp_groups": bp_groups,
        "anomalies": anomalies,
        "recommendations": recommendations,
        "unprotected_vms_list": unprotected_vsphere,
        "guest_disk_risks": guest_disk_risks,
        "slow_jobs": slow_jobs,
        "stale_jobs": stale_jobs,
        "rpo_violations": rpo_violations,
        "repo_forecasts": repo_forecasts,
        "extra_jobs": extra_jobs,
        "proxies_list": proxy_list,
        "job_schedules": job_schedules,
        "vbr_sessions_count": len(vbr_sessions),
    }


def refresh_telemetry(reset_history: bool = False):
    with config_lock:
        cfg = dict(current_config)

    vone_url = normalize_url(cfg.get("vone_url", ""), 1239)
    vone_user = cfg.get("vone_user", "")
    vone_pass = cfg.get("vone_pass", "")
    vbr_enabled = bool(cfg.get("vbr_enabled", False))
    vbr_url = normalize_url(cfg.get("vbr_url", ""), 9419)
    vbr_user = cfg.get("vbr_user", "")
    vbr_pass = cfg.get("vbr_pass", "")

    if not vone_url or not vone_user:
        with state_lock:
            telemetry_cache["status"] = "unconfigured"
            telemetry_cache["error"] = "Veeam ONE bağlantısı yapılandırılmadı."
            telemetry_cache["active_profile"] = cfg.get("active_profile", "")
        return

    try:
        vone = fetch_vone_data(vone_url, vone_user, vone_pass)
        vbr = fetch_vbr_data(vbr_enabled, vbr_url, vbr_user, vbr_pass)
        ai = run_ai_analytics(vone, vbr)
        now_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        ts = time.time()

        cpu_pct = 0.0
        ram_pct = 0.0
        if vone.get("vsphere_hosts"):
            h = vone["vsphere_hosts"][0]
            total_mhz = (h.get("cpuCoreCount") or 1) * (h.get("cpuMhz") or 2000)
            cpu_pct = round(min(100.0, ((h.get("cpuUsageMhz") or 0) / total_mhz) * 100), 1)
            mem_total_mb = (h.get("memorySizeBytes") or 1) / (1024 ** 2)
            ram_pct = round(min(100.0, ((h.get("memoryUsageMb") or 0) / mem_total_mb) * 100), 1)

        snap = {
            "time": datetime.now().strftime("%H:%M:%S"),
            "health": ai["overall_health_score"],
            "cpu_pct": cpu_pct,
            "ram_pct": ram_pct,
            "repo_pct": ai["kpis"]["repo_used_pct"],
            "active_alarms": ai["kpis"]["active_alarms"],
        }

        vone_host_disp = urllib.parse.urlparse(vone_url).hostname or vone_url
        vbr_host_disp = (
            (vone.get("backup_servers")[0].get("name") if vone.get("backup_servers") else "")
            or (urllib.parse.urlparse(vbr_url).hostname if vbr_url else "-")
        )
        esxi_host_disp = vone["vsphere_hosts"][0].get("name") if vone.get("vsphere_hosts") else "-"

        with state_lock:
            if reset_history:
                telemetry_cache["history"] = []
            telemetry_cache["status"] = "online"
            telemetry_cache["last_updated"] = now_str
            telemetry_cache["last_updated_ts"] = ts
            telemetry_cache["error"] = None
            telemetry_cache["active_profile"] = cfg.get("active_profile", "Varsayılan Kurum")
            telemetry_cache["endpoints"] = {
                "vone": vone_host_disp,
                "vbr": vbr_host_disp,
                "esxi": esxi_host_disp,
                "vbr_api_enabled": vbr_enabled,
                "vbr_api_connected": bool(vbr.get("connected")),
            }
            telemetry_cache["raw"] = {"vone": vone, "vbr": vbr}
            telemetry_cache["ai"] = ai
            telemetry_cache["history"].append(snap)
            if len(telemetry_cache["history"]) > 40:
                telemetry_cache["history"] = telemetry_cache["history"][-40:]
    except Exception as e:
        with state_lock:
            telemetry_cache["status"] = "error"
            telemetry_cache["error"] = str(e)
            telemetry_cache["active_profile"] = cfg.get("active_profile", "")


def background_poller():
    while True:
        refresh_telemetry()
        with config_lock:
            interval = max(15, int(current_config.get("poll_interval_sec", 45)))
        time.sleep(interval)


@app.on_event("startup")
def on_startup():
    t = threading.Thread(target=background_poller, daemon=True)
    t.start()


# ---------------------------------------------------------------------------
# Interactive Bilingual (TR / EN) AI Copilot
# ---------------------------------------------------------------------------
def answer_ai_query(question: str, lang: str = "tr", history: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
    en = (lang == "en")
    with state_lock:
        raw = telemetry_cache.get("raw") or {}
    with config_lock:
        cfg = dict(current_config)
    if not raw or not raw.get("vone"):
        msg = "Telemetry data is still loading or Veeam ONE is not configured yet." if en else "Telemetri verileri henüz yükleniyor veya Veeam ONE bağlantısı yapılandırılmadı."
        return {"answer": msg, "highlights": []}

    vone = localize_vone_data(raw.get("vone", {}), lang)
    vbr = raw.get("vbr", {})
    ai = run_ai_analytics(vone, vbr, lang)
    return answer_copilot(question, vone, ai, lang, cfg, history)


# ---------------------------------------------------------------------------
# Connection Settings & Multi-Profile Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/config")
def get_config():
    with config_lock:
        return JSONResponse(safe_public_config(current_config))


@app.post("/api/config/test")
def test_connection(payload: Dict[str, Any] = Body(...)):
    with config_lock:
        existing = dict(current_config)

    vone_url = normalize_url(payload.get("vone_url", ""), 1239)
    vone_user = (payload.get("vone_user") or "").strip()
    vone_pass = payload.get("vone_pass") or existing.get("vone_pass", "")

    vbr_enabled = bool(payload.get("vbr_enabled", False))
    vbr_url = normalize_url(payload.get("vbr_url", ""), 9419)
    vbr_user = (payload.get("vbr_user") or "").strip()
    vbr_pass = payload.get("vbr_pass") or existing.get("vbr_pass", "")

    result: Dict[str, Any] = {"vone_ok": False, "vone_msg": "", "vbr_ok": None, "vbr_msg": ""}

    # Test Veeam ONE
    try:
        form = urllib.parse.urlencode({"grant_type": "password", "username": vone_user, "password": vone_pass}).encode()
        tok_res = http_json(f"{vone_url}/api/token", "POST", {"Content-Type": "application/x-www-form-urlencoded"}, form, timeout=10)
        tok = tok_res["access_token"]
        about = http_json(f"{vone_url}/api/v2.3/about", "GET", {"Authorization": f"Bearer {tok}", "Accept": "application/json"}, timeout=8)
        ver = about.get("version") or about.get("serverVersion") or "v13"
        result["vone_ok"] = True
        result["vone_msg"] = f"Bağlantı başarılı! (Veeam ONE {ver})"
    except Exception as e:
        result["vone_ok"] = False
        result["vone_msg"] = f"Veeam ONE bağlantı hatası: {e}"

    # Optional VBR test
    if vbr_enabled and vbr_url:
        try:
            form = urllib.parse.urlencode({"grant_type": "password", "username": vbr_user, "password": vbr_pass}).encode()
            tok_res = http_json(
                f"{vbr_url}/api/oauth2/token",
                "POST",
                {"Content-Type": "application/x-www-form-urlencoded", "x-api-version": "1.3-rev0"},
                form,
                timeout=10,
            )
            tok = tok_res["access_token"]
            info = http_json(f"{vbr_url}/api/v1/serverInfo", "GET", {"Authorization": f"Bearer {tok}", "x-api-version": "1.3-rev0"}, timeout=8)
            result["vbr_ok"] = True
            result["vbr_msg"] = f"VBR bağlantısı başarılı! ({info.get('name', '')} v{info.get('buildVersion', '')})"
        except Exception as e:
            result["vbr_ok"] = False
            result["vbr_msg"] = f"VBR bağlantı hatası: {e}"

    return JSONResponse(result)


@app.post("/api/config/save")
def save_connection_config(payload: Dict[str, Any] = Body(...)):
    global current_config
    with config_lock:
        profile_name = (payload.get("profile_name") or current_config.get("active_profile") or "Varsayılan Kurum").strip()
        existing_prof = (current_config.get("profiles") or {}).get(profile_name, {})

        vone_url = normalize_url(payload.get("vone_url", ""), 1239)
        vone_user = (payload.get("vone_user") or "").strip()
        vone_pass = payload.get("vone_pass") or existing_prof.get("vone_pass") or current_config.get("vone_pass", "")

        vbr_enabled = bool(payload.get("vbr_enabled", False))
        vbr_url = normalize_url(payload.get("vbr_url", ""), 9419)
        vbr_user = (payload.get("vbr_user") or "").strip()
        vbr_pass = payload.get("vbr_pass") or existing_prof.get("vbr_pass") or current_config.get("vbr_pass", "")
        poll_sec = max(15, int(payload.get("poll_interval_sec", 45)))

        llm_provider = (payload.get("llm_provider") or current_config.get("llm_provider") or "builtin").strip().lower()
        llm_api_key = payload.get("llm_api_key") or current_config.get("llm_api_key", "")
        llm_model = (payload.get("llm_model") if "llm_model" in payload else current_config.get("llm_model", "")).strip()
        llm_endpoint = (payload.get("llm_endpoint") if "llm_endpoint" in payload else current_config.get("llm_endpoint", "")).strip()

        prof_obj = {
            "vone_url": vone_url,
            "vone_user": vone_user,
            "vone_pass": vone_pass,
            "vbr_enabled": vbr_enabled,
            "vbr_url": vbr_url,
            "vbr_user": vbr_user,
            "vbr_pass": vbr_pass,
        }
        profiles = dict(current_config.get("profiles") or {})
        profiles[profile_name] = prof_obj

        current_config = {
            "active_profile": profile_name,
            "poll_interval_sec": poll_sec,
            **prof_obj,
            "llm_provider": llm_provider,
            "llm_api_key": llm_api_key,
            "llm_model": llm_model,
            "llm_endpoint": llm_endpoint,
            "profiles": profiles,
        }
        save_config(current_config)

    # Immediately refresh against the new Veeam ONE server
    refresh_telemetry(reset_history=True)
    with state_lock:
        return JSONResponse({
            "saved": True,
            "status": telemetry_cache["status"],
            "error": telemetry_cache["error"],
            "active_profile": profile_name,
        })


@app.post("/api/config/switch")
def switch_profile(payload: Dict[str, Any] = Body(...)):
    global current_config
    pname = (payload.get("profile_name") or "").strip()
    with config_lock:
        profiles = current_config.get("profiles") or {}
        if pname not in profiles:
            return JSONResponse({"ok": False, "error": "Profil bulunamadı."}, status_code=404)
        p = profiles[pname]
        current_config.update({
            "active_profile": pname,
            "vone_url": p.get("vone_url", ""),
            "vone_user": p.get("vone_user", ""),
            "vone_pass": p.get("vone_pass", ""),
            "vbr_enabled": bool(p.get("vbr_enabled", False)),
            "vbr_url": p.get("vbr_url", ""),
            "vbr_user": p.get("vbr_user", ""),
            "vbr_pass": p.get("vbr_pass", ""),
        })
        save_config(current_config)
    refresh_telemetry(reset_history=True)
    return JSONResponse({"ok": True, "active_profile": pname})


@app.post("/api/config/delete")
def delete_profile(payload: Dict[str, Any] = Body(...)):
    global current_config
    pname = (payload.get("profile_name") or "").strip()
    with config_lock:
        profiles = dict(current_config.get("profiles") or {})
        if pname in profiles and len(profiles) > 1:
            del profiles[pname]
            current_config["profiles"] = profiles
            if current_config.get("active_profile") == pname:
                first_key = next(iter(profiles.keys()))
                current_config["active_profile"] = first_key
                current_config.update(profiles[first_key])
            save_config(current_config)
            return JSONResponse({"ok": True})
    return JSONResponse({"ok": False, "error": "Son profil silinemez."}, status_code=400)


# ---------------------------------------------------------------------------
# Telemetry & AI Endpoints (with ?lang=tr|en)
# ---------------------------------------------------------------------------
@app.get("/api/telemetry")
def get_telemetry(lang: str = "tr"):
    lang_code = "en" if str(lang).lower().startswith("en") else "tr"
    with state_lock:
        needs_init = telemetry_cache["status"] == "initializing"
    if needs_init:
        refresh_telemetry()
    with state_lock:
        payload = dict(telemetry_cache)
        raw = payload.get("raw") or {}
        if raw.get("vone"):
            loc_vone = localize_vone_data(raw.get("vone", {}), lang_code)
            payload["raw"] = {"vone": loc_vone, "vbr": raw.get("vbr", {})}
            payload["ai"] = run_ai_analytics(loc_vone, raw.get("vbr", {}), lang_code)
    return JSONResponse(payload)


@app.post("/api/refresh")
def force_refresh():
    refresh_telemetry()
    with state_lock:
        return JSONResponse({"status": telemetry_cache["status"], "last_updated": telemetry_cache["last_updated"]})


@app.post("/api/ai/ask")
def ai_ask(payload: Dict[str, Any] = Body(...)):
    lang_code = "en" if str(payload.get("lang", "tr")).lower().startswith("en") else "tr"
    q = str(payload.get("question", "")).strip()
    if not q:
        q = "hello" if lang_code == "en" else "merhaba"
    history = payload.get("history") if isinstance(payload.get("history"), list) else []
    res = answer_ai_query(q, lang_code, history)
    return JSONResponse({
        "question": q,
        "lang": lang_code,
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        **res
    })


if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def serve_index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))
