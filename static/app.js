/* Veeam ONE Neural AI Command Center — Frontend App (Multi-Site & Bilingual TR/EN) */

let globalData = null;
let cachedConfig = null;
let charts = {};
let bpFilter = "all";
let bpSearch = "";
let sensorFilter = "all";
let alarmFilter = "all";
let extraJobFilter = "all";
let schedFilter = "all";
let schedSearch = "";
let activeTab = "overview";
let currentLang = localStorage.getItem("vone_ai_lang") || "tr";

// ---------------------------------------------------------------------------
// Complete TR / EN Localization Dictionary
// ---------------------------------------------------------------------------
const I18N = {
  tr: {
    page_doc_title: "Veeam ONE — Operasyon & Analiz Merkezi",
    brand_sub: "OPERASYON KOMUTA MERKEZİ",
    nav_overview: "Komuta Merkezi",
    nav_security: "Güvenlik & Uyumluluk",
    nav_backup: "Yedekleme İşleri & RPO",
    nav_schedules: "Zamanlama & Politikalar",
    kpi_sched_total: "TOPLAM İŞ",
    kpi_sched_total_sub: "İncelenen Yedekleme İşi",
    kpi_sched_auto: "OTOMATİK ZAMANLI",
    kpi_sched_auto_sub: "Zamanlaması Aktif",
    kpi_sched_manual: "MANUEL / ZAMANLANMAMIŞ",
    kpi_sched_manual_sub: "Otomatik Saat Yok",
    kpi_sched_gfs: "GFS ARŞİV AKTİF",
    kpi_sched_gfs_sub: "Haftalık/Aylık/Yıllık",
    card_sched_table: "İş Zamanlama, Full / Artımlı & Saklama (Retention / GFS) Matrisi",
    ph_sched_search: "İş adı veya depo ara...",
    flt_sched_auto: "Zamanlı",
    flt_sched_manual: "Manuel",
    flt_sched_gfs: "GFS Aktif",
    th_sched_time: "Zamanlama & Saat",
    th_backup_mode: "Yedekleme Modu",
    th_full_policy: "Full Stratejisi (Synthetic / Active)",
    th_ret_gfs: "Retention & GFS",
    th_target_repo: "Hedef Depo",
    no_schedules: "Filtreye uygun zamanlama kaydı bulunamadı.",
    nav_copyrepl: "Copy & Replikasyon",
    nav_proxies: "Proxy Sunucuları",
    kpi_proxy_total: "TOPLAM PROXY",
    kpi_proxy_total_sub: "Tanımlı Proxy Sunucusu",
    kpi_proxy_up: "ÇEVRİMİÇİ (UP)",
    kpi_proxy_up_sub: "Aktif & Erişilebilir",
    kpi_proxy_down: "ÇEVRİMDIŞI (DOWN)",
    kpi_proxy_down_sub: "Erişilemeyen Proxy",
    kpi_proxy_tasks: "AKTİF GÖREV YÜKÜ",
    kpi_proxy_tasks_sub: "Çalışan / Maks. Görev Slotu",
    card_proxies_table: "Yedekleme Proxy Sunucuları — Detaylı Durum & Kaynaklar",
    th_updown: "Durum (UP/DOWN)",
    th_proxy_name: "Proxy Adı",
    th_proxy_type: "Tür / Aktarım Modu",
    th_proxy_host: "Sunucu / Sürüm",
    th_proxy_tasks: "Aktif Görevler",
    th_proxy_res: "CPU / RAM / Disk",
    proxy_task_load: "Canlı Görev Slotu Yükü",
    proxy_no_os_metrics: "API üzerinden OS CPU/RAM yok",
    no_proxies: "Tanımlı yedekleme proxy sunucusu bulunamadı.",
    kpi_copy_jobs: "BACKUP COPY İŞLERİ",
    kpi_copy_sub: "3-2-1 Kopya İşleri",
    kpi_repl_jobs: "REPLİKASYON & CDP",
    kpi_repl_sub: "Felaket Kurtarma (DR)",
    kpi_sure_jobs: "SUREBACKUP",
    kpi_sure_sub: "Otomatik Kurtarma Testi",
    kpi_s3_repos: "S3 / OBJECT STORAGE",
    kpi_s3_sub: "Bulut / MinIO Depoları",
    nav_infra: "vSphere & Sensörler",
    nav_alarms: "Alarmlar & Korelasyon",
    nav_copilot: "Operasyon Asistanı",
    pill_live: "CANLI",
    btn_sidebar_connect: "Veeam ONE'a Bağlan / Değiştir",
    lbl_vbr_server: "VBR Sunucu",
    lbl_esxi_host: "ESXi Sunucu",
    lic_loading: "Lisans yükleniyor...",
    title_profile_pill: "Kurum / Veeam ONE Bağlantısını Değiştir",
    title_lang_select: "Dil Seçimi / Language",
    title_theme_select: "Tema Paleti Seç",
    title_print: "Yönetici Raporu Yazdır / PDF",
    theme_colorful: "🎨 Renkli Pastel",
    theme_warm: "🌅 Sıcak Gün Batımı",
    theme_ocean: "🌊 Gece Okyanus (Koyu)",
    btn_connect_settings: "Bağlantı Ayarları",
    btn_pdf: "PDF Rapor",
    btn_refresh: "Yenile",
    kpi_health: "SAĞLIK SKORU",
    kpi_security: "GÜVENLİK UYUMU",
    kpi_bp_sub: "En İyi Uygulamalar",
    kpi_jobs: "İŞ BAŞARI ORANI",
    kpi_vms: "VM KORUMA KAPSAMI",
    kpi_vms_sub: "Korunan / Yedeksiz",
    kpi_repo: "DEPO & DOLMA TAHMİNİ",
    kpi_repo_sub: "Kalan kapasite",
    kpi_alarms: "SENSÖR & ALARMLAR",
    kpi_alarms_sub: "Donanım & Olay",
    calculating: "Hesaplanıyor...",
    card_exec_summary: "Yönetici Özeti & Risk Değerlendirmesi",
    chip_neural_engine: "ANALİZ MOTORU",
    ticker_label: "ÖNERİLER",
    ticker_pause: "Durdur",
    ticker_play: "Devam",
    title_ticker_pause: "Kayan yazıyı durdur / devam ettir",
    gauge_caption: "/ 100 SKOR",
    loading_telemetry: "Veeam ONE üzerinden canlı telemetri toplanıyor...",
    ms_source: "Kaynak Veri",
    ms_backup: "Yedek Boyutu",
    ms_dedup: "Tekilleştirme",
    ms_immut: "Değiştirilemezlik",
    card_radar: "6-Eksenli Risk Radarı",
    card_anomalies: "Anomali & Kök Neden Tespit Motoru",
    scanning_anomalies: "Anomaliler taranıyor...",
    card_recs: "Öncelikli Aksiyon Planı",
    card_trend: "Canlı Telemetri Akışı",
    card_sec_dist: "Güvenlik & En İyi Uygulama Dağılımı",
    card_sec_cat: "Kategori Bazlı Uyumluluk",
    card_sec_table: "Tüm Veeam Güvenlik & En İyi Uygulama Denetimleri",
    ph_bp_search: "Kural veya öneri ara...",
    flt_all: "Tümü",
    flt_failed: "Başarısız",
    flt_warning: "Uyarı",
    flt_passed: "Geçti",
    flt_temp: "Sıcaklık",
    flt_fan: "Fan",
    flt_power: "Güç",
    flt_mem: "Bellek",
    flt_storage: "Depolama",
    flt_active: "Aktif",
    flt_resolved: "Çözümlenmiş",
    th_status: "Durum",
    th_group: "Grup",
    th_rule: "Kural Adı",
    th_rec: "Veeam Önerisi",
    card_job_dur: "İş Süre Analizi: Son Çalışma vs Ortalama (sn)",
    card_repo_cap: "Yedekleme Deposu & Dolma Tahmini",
    card_vm_jobs: "Sanal Makine Yedekleme İşleri",
    card_copy_jobs: "Backup Copy İşleri",
    card_repl_jobs: "Replikasyon & CDP İşleri",
    card_sure_jobs: "SureBackup Kurtarma Doğrulama İşleri",
    th_job_type: "Tür",
    no_copy_jobs: "Tanımlı Backup Copy işi bulunamadı.",
    no_repl_jobs: "Tanımlı Replikasyon / CDP işi bulunamadı.",
    no_sure_jobs: "Tanımlı SureBackup işi bulunamadı.",
    th_job_name: "İş Adı",
    th_platform: "Platform",
    th_last_run: "Son Çalışma",
    th_duration: "Süre (Son / Ort)",
    th_transfer: "Aktarım",
    card_protected_vms: "Korunan Sanal Makineler & Yedek Zincirleri (RPO Analizi)",
    th_vm_name: "VM Adı",
    th_plat_cluster: "Platform / Küme",
    th_job: "Yedekleme İşi",
    th_src_size: "Kaynak Boyutu",
    th_last_backup: "Son Yedek / RPO Yaşı",
    th_rpo_status: "RPO Durumu",
    card_vsphere_vms: "vSphere Sanal Makineleri (Disk & Yedekleme Kapsamı)",
    th_power: "Güç",
    th_cpu_ram: "vCPU / RAM",
    th_ip_os: "IP / İşletim Sistemi",
    th_guest_disk: "Misafir Disk Kullanımı",
    th_backup_state: "Yedekleme Durumu",
    card_sensors: "Fiziksel Donanım Sensör Matrisi",
    card_alarms: "Veeam ONE Tetiklenen Alarmlar & Tekrar Korelasyonu",
    th_alarm_name: "Alarm Adı",
    th_source_obj: "Kaynak Nesne",
    th_repeat: "Tekrar",
    th_time: "Zaman",
    th_desc: "Açıklama",
    card_copilot: "Veeam ONE Operasyon Asistanı — Canlı Altyapı Analisti",
    chip_live_data: "CANLI VERİYE BAĞLI",
    qp_1: "🧠 Genel Yönetici Özeti",
    qp_2: "🛡️ Güvenlik & Fidye Koruma",
    qp_3: "🎯 Korunmayan VM & RPO",
    qp_4: "💾 Kapasite & Dolma Tahmini",
    qp_5: "⚡ İş Performans Analizi",
    qp_6: "🖥️ Donanım & Sensör Raporu",
    copilot_welcome: "<strong>Veeam ONE Operasyon Asistanı hazır!</strong><br/>Bağlı olan Veeam ONE sunucusundaki tüm canlı verileri analiz ediyorum. Yukarıdaki hazır sorulardan birine tıklayın veya aşağıya kendi sorunuzu yazın.",
    ph_chat_input: "Örn: Hangi VM'lerin yedeği yok? Depo kaç günde dolar?",
    btn_analyze: "Analiz Et",
    modal_title: "Veeam ONE Bağlantı & Kurum Profilleri",
    modal_sec_profiles: "Kayıtlı Kurum Profilleri",
    lbl_select_profile: "Kayıtlı Profilden Seç",
    btn_switch: "Geçiş Yap",
    title_del_profile: "Profili Sil",
    lbl_profile_name: "Kurum / Profil Adı (Yeni veya Mevcut)",
    ph_profile_name: "Örn: ABC Holding - Merkez",
    lbl_poll_sec: "Otomatik Yenileme (Saniye)",
    modal_sec_vone: "Veeam ONE Sunucu Bağlantısı (Zorunlu)",
    lbl_vone_url: "Veeam ONE Web / API Adresi (Port 1239)",
    lbl_vone_user: "Kullanıcı Adı (DOMAIN\\user veya sunucu\\user)",
    lbl_vone_pass: "Şifre (Değiştirmek istemiyorsanız boş bırakın)",
    modal_sec_vbr: "Veeam Backup & Replication API (Opsiyonel)",
    lbl_vbr_enabled: "VBR API Aktif",
    lbl_vbr_url: "VBR REST API Adresi (Port 9419)",
    lbl_vbr_user: "VBR Kullanıcı Adı",
    lbl_vbr_pass: "VBR Şifre",
    modal_sec_llm: "Asistan Motoru (Opsiyonel: Gemini / OpenAI / Ollama)",
    lbl_llm_provider: "Sağlayıcı",
    opt_llm_builtin: "Yerleşik Akıllı Motor (Ücretsiz / Çevrimdışı)",
    lbl_llm_model: "Model Adı (Opsiyonel)",
    lbl_llm_key: "API Anahtarı (Gemini / OpenAI)",
    lbl_llm_endpoint: "Özel Endpoint (Ollama / Proxy)",
    btn_test_conn: "Bağlantıyı Test Et",
    btn_cancel: "İptal",
    btn_save_conn: "Kaydet & Bağlan",
    tab_titles: {
      overview: "Komuta Merkezi",
      security: "Güvenlik & En İyi Uygulama Denetimi",
      backup: "Yedekleme İşleri, Kapasite & RPO Analizi",
      schedules: "İş Zamanlamaları, Full/Artımlı & Saklama Politikaları",
      copyrepl: "Backup Copy, Replikasyon & SureBackup",
      proxies: "Yedekleme Proxy Sunucuları & Canlı Yük",
      infra: "vSphere Altyapısı & Fiziksel Sensörler",
      alarms: "Alarmlar & Olay Korelasyonu",
      copilot: "Veeam ONE Operasyon Asistanı"
    },
    default_profile: "Varsayılan Kurum",
    live_sync: "Canlı Telemetri Senkronize",
    conn_warn: "Bağlantı Uyarısı: ",
    conn_err: "Bağlantı Hatası: ",
    inst_lbl: "Örnek",
    bp_sub_tpl: (p, t, f) => `${p}/${t} Geçti • ${f} İhlal`,
    jobs_sub_tpl: (s, w, f) => `${s} Başarılı • ${w} Uyarı • ${f} Hata`,
    vms_unprot_tpl: n => `⚠️ ${n} ESXi VM Yedeksiz!`,
    vms_all_prot: "✅ Tüm VM'ler Korunuyor",
    repo_sub_tpl: (g, d) => `${g} GB Boş • ~${d} Gün`,
    alarms_active_tpl: n => `${n} Aktif`,
    alarms_sub_tpl: (tot, iss, alm) => `${tot} Sensör (${iss} Sorunlu) • ${alm} Alarm`,
    immut_yes: "Değiştirilemez",
    immut_std: "Standart",
    chart_radar_lbl: "Sağlık Skoru",
    chart_trend_health: "Sağlık",
    chart_trend_ram: "Sunucu RAM %",
    chart_trend_repo: "Depo %",
    findings_tpl: n => `${n} Bulgu`,
    no_anomalies: "Aktif kritik anomali tespit edilmedi.",
    ai_conf: "Güven",
    lbl_impact: "Etki:",
    lbl_action: "Öneri:",
    no_recs: "Öncelikli bekleyen aksiyon yok.",
    bp_donut_labels: ["Geçti / Uyumlu", "Başarısız / İhlal", "Uyarı / Kontrol"],
    bp_bar_passed: "Geçti",
    bp_bar_warn: "Uyarı",
    bp_bar_fail: "Başarısız",
    no_bp: "Filtreye uygun kural bulunamadı.",
    jobs_chip_tpl: n => `${n} İş`,
    chart_last_dur: "Son Süre (sn)",
    chart_avg_dur: "Ortalama (sn)",
    repo_immut_badge: "Değiştirilemez (Linux)",
    repo_cap: "Kapasite",
    repo_free: "Boş Alan",
    repo_daily: "Günlük Artış",
    repo_eta: "Dolma Tahmini",
    days_unit: "Gün",
    no_repos: "Yedekleme deposu bulunamadı.",
    sec_unit: "sn",
    no_jobs: "Yedekleme işi bulunamadı.",
    hrs_ago: h => `${h} saat önce`,
    days_ago: d => `${d} gün önce`,
    rpo_ok: "24s Uyumlu",
    rpo_warn: "RPO > 24s",
    rpo_stale: "Eski Yedek",
    no_prot_vms: "Korunan VM bulunamadı.",
    esxi_host_prefix: "ESXi Sunucu",
    cores_unit: "Çekirdek",
    cpu_usage: "CPU Kullanımı",
    ram_usage: "RAM Kullanımı",
    ds_card_title: "vSphere Veri Deposu (Datastore) Durumu",
    free_suffix: "boş",
    ds_unreachable: "Erişilemiyor / Kapasite okunamadı",
    no_hosts: "vSphere sunucusu bulunamadı.",
    no_guest_tools: "Misafir Araçları Yok",
    vm_protected: "Korunuyor",
    vm_unprotected: "YEDEKSİZ!",
    no_esxi_vms: "ESXi VM bulunamadı.",
    no_sensors: "Sensör bulunamadı.",
    no_alarms: "Alarm kaydı bulunamadı.",
    test_running: "Bağlantı test ediliyor...",
    test_fail: "Test isteği başarısız: ",
    saving_conn: "Kaydediliyor ve yeni Veeam ONE sunucusundan veri çekiliyor...",
    saved_warn: "Kaydedildi ancak bağlantı uyarısı: ",
    switching_profile: p => `'${p}' profiline geçiliyor...`,
    delete_fail: "Silinemedi.",
    no_answer: "Yanıt alınamadı.",
    err_prefix: "Hata: ",
    pct_fmt: v => `%${v}`,
    dedup_fmt: (r, s) => `${r}x (-%${s})`
  },
  en: {
    page_doc_title: "Veeam ONE — Operations & Analytics Center",
    brand_sub: "OPERATIONS COMMAND CENTER",
    nav_overview: "Command Center",
    nav_security: "Security & Compliance",
    nav_backup: "Backup Jobs & RPO",
    nav_schedules: "Schedules & Policies",
    kpi_sched_total: "TOTAL JOBS",
    kpi_sched_total_sub: "Inspected Backup Jobs",
    kpi_sched_auto: "SCHEDULED (AUTO)",
    kpi_sched_auto_sub: "Active Schedule",
    kpi_sched_manual: "MANUAL / UNSCHEDULED",
    kpi_sched_manual_sub: "No Auto Schedule",
    kpi_sched_gfs: "GFS ARCHIVE ENABLED",
    kpi_sched_gfs_sub: "Weekly/Monthly/Yearly",
    card_sched_table: "Job Schedule, Full / Incremental & Retention / GFS Matrix",
    ph_sched_search: "Search job or repository...",
    flt_sched_auto: "Scheduled",
    flt_sched_manual: "Manual",
    flt_sched_gfs: "GFS Active",
    th_sched_time: "Schedule & Time",
    th_backup_mode: "Backup Mode",
    th_full_policy: "Full Strategy (Synthetic / Active)",
    th_ret_gfs: "Retention & GFS",
    th_target_repo: "Target Repository",
    no_schedules: "No matching job schedules found.",
    nav_copyrepl: "Copy & Replication",
    nav_proxies: "Backup Proxies",
    kpi_proxy_total: "TOTAL PROXIES",
    kpi_proxy_total_sub: "Configured Proxy Servers",
    kpi_proxy_up: "ONLINE (UP)",
    kpi_proxy_up_sub: "Active & Reachable",
    kpi_proxy_down: "OFFLINE (DOWN)",
    kpi_proxy_down_sub: "Unreachable Proxies",
    kpi_proxy_tasks: "ACTIVE TASK LOAD",
    kpi_proxy_tasks_sub: "Running / Max Task Slots",
    card_proxies_table: "Backup Proxy Servers — Live Status & Resources",
    th_updown: "Status (UP/DOWN)",
    th_proxy_name: "Proxy Name",
    th_proxy_type: "Type / Transport Mode",
    th_proxy_host: "Host / Version",
    th_proxy_tasks: "Active Tasks",
    th_proxy_res: "CPU / RAM / Disk",
    proxy_task_load: "Live Task Slot Load",
    proxy_no_os_metrics: "OS CPU/RAM not exposed via API",
    no_proxies: "No backup proxy servers found.",
    kpi_copy_jobs: "BACKUP COPY JOBS",
    kpi_copy_sub: "3-2-1 Offsite Copy",
    kpi_repl_jobs: "REPLICATION & CDP",
    kpi_repl_sub: "Disaster Recovery (DR)",
    kpi_sure_jobs: "SUREBACKUP",
    kpi_sure_sub: "Recovery Verification",
    kpi_s3_repos: "S3 / OBJECT STORAGE",
    kpi_s3_sub: "Cloud / MinIO Storage",
    nav_infra: "vSphere & Sensors",
    nav_alarms: "Alarms & Correlation",
    nav_copilot: "Operations Assistant",
    pill_live: "LIVE",
    btn_sidebar_connect: "Connect / Switch Veeam ONE",
    lbl_vbr_server: "VBR Server",
    lbl_esxi_host: "ESXi Host",
    lic_loading: "Loading license...",
    title_profile_pill: "Switch Organization / Veeam ONE Connection",
    title_lang_select: "Language / Dil Seçimi",
    title_theme_select: "Select Color Theme",
    title_print: "Print Executive Report / PDF",
    theme_colorful: "🎨 Colorful Pastel",
    theme_warm: "🌅 Warm Sunset",
    theme_ocean: "🌊 Ocean Night (Dark)",
    btn_connect_settings: "Connection Settings",
    btn_pdf: "PDF Report",
    btn_refresh: "Refresh",
    kpi_health: "HEALTH SCORE",
    kpi_security: "SECURITY COMPLIANCE",
    kpi_bp_sub: "Best Practices",
    kpi_jobs: "JOB SUCCESS RATE",
    kpi_vms: "VM PROTECTION SCOPE",
    kpi_vms_sub: "Protected / Unprotected",
    kpi_repo: "REPOSITORY & FORECAST",
    kpi_repo_sub: "Remaining capacity",
    kpi_alarms: "SENSORS & ALARMS",
    kpi_alarms_sub: "Hardware & Events",
    calculating: "Calculating...",
    card_exec_summary: "Executive Summary & Risk Assessment",
    chip_neural_engine: "ANALYTICS ENGINE",
    ticker_label: "ACTIONS",
    ticker_pause: "Pause",
    ticker_play: "Resume",
    title_ticker_pause: "Pause / resume scrolling ticker",
    gauge_caption: "/ 100 SCORE",
    loading_telemetry: "Collecting live telemetry from Veeam ONE...",
    ms_source: "Source Data",
    ms_backup: "Backup Size",
    ms_dedup: "Dedup Ratio",
    ms_immut: "Immutability",
    card_radar: "6-Axis Risk Radar",
    card_anomalies: "Anomaly & Root Cause Engine",
    scanning_anomalies: "Scanning anomalies...",
    card_recs: "Priority Action Plan",
    card_trend: "Live Telemetry Stream",
    card_sec_dist: "Security & Best Practices Breakdown",
    card_sec_cat: "Compliance by Category",
    card_sec_table: "All Veeam Security & Best Practice Audits",
    ph_bp_search: "Search rules or recommendations...",
    flt_all: "All",
    flt_failed: "Failed",
    flt_warning: "Warning",
    flt_passed: "Passed",
    flt_temp: "Temperature",
    flt_fan: "Fan",
    flt_power: "Power",
    flt_mem: "Memory",
    flt_storage: "Storage",
    flt_active: "Active",
    flt_resolved: "Resolved",
    th_status: "Status",
    th_group: "Group",
    th_rule: "Rule Name",
    th_rec: "Veeam Recommendation",
    card_job_dur: "Job Duration Analysis: Last Run vs Average (sec)",
    card_repo_cap: "Backup Repositories & Fill Forecast",
    card_vm_jobs: "VM Backup Jobs",
    card_copy_jobs: "Backup Copy Jobs",
    card_repl_jobs: "Replication & CDP Jobs",
    card_sure_jobs: "SureBackup Recovery Verification Jobs",
    th_job_type: "Type",
    no_copy_jobs: "No Backup Copy jobs found.",
    no_repl_jobs: "No Replication / CDP jobs found.",
    no_sure_jobs: "No SureBackup jobs found.",
    th_job_name: "Job Name",
    th_platform: "Platform",
    th_last_run: "Last Run",
    th_duration: "Duration (Last / Avg)",
    th_transfer: "Transferred",
    card_protected_vms: "Protected Virtual Machines & Backup Chains (RPO Analysis)",
    th_vm_name: "VM Name",
    th_plat_cluster: "Platform / Cluster",
    th_job: "Backup Job",
    th_src_size: "Source Size",
    th_last_backup: "Last Backup / RPO Age",
    th_rpo_status: "RPO Status",
    card_vsphere_vms: "vSphere Virtual Machines (Disk & Backup Coverage)",
    th_power: "Power",
    th_cpu_ram: "vCPU / RAM",
    th_ip_os: "IP / Operating System",
    th_guest_disk: "Guest Disk Usage",
    th_backup_state: "Backup Status",
    card_sensors: "Physical Hardware Sensor Matrix",
    card_alarms: "Veeam ONE Triggered Alarms & Repeat Correlation",
    th_alarm_name: "Alarm Name",
    th_source_obj: "Source Object",
    th_repeat: "Repeats",
    th_time: "Timestamp",
    th_desc: "Description",
    card_copilot: "Veeam ONE Operations Assistant — Live Infrastructure Analyst",
    chip_live_data: "LIVE DATA LINKED",
    qp_1: "🧠 Executive Summary",
    qp_2: "🛡️ Security & Ransomware",
    qp_3: "🎯 Unprotected VMs & RPO",
    qp_4: "💾 Capacity & Fill Forecast",
    qp_5: "⚡ Job Performance Analysis",
    qp_6: "🖥️ Hardware & Sensor Report",
    copilot_welcome: "<strong>Veeam ONE Operations Assistant is ready!</strong><br/>I analyze all live telemetry from your connected Veeam ONE server. Click one of the quick prompts above or type your own question below.",
    ph_chat_input: "e.g. Which VMs are unprotected? When will the repository fill up?",
    btn_analyze: "Analyze",
    modal_title: "Veeam ONE Connection & Organization Profiles",
    modal_sec_profiles: "Saved Organization Profiles",
    lbl_select_profile: "Select Saved Profile",
    btn_switch: "Switch",
    title_del_profile: "Delete Profile",
    lbl_profile_name: "Organization / Profile Name (New or Existing)",
    ph_profile_name: "e.g. Acme Corp - HQ",
    lbl_poll_sec: "Auto-Refresh Interval (Seconds)",
    modal_sec_vone: "Veeam ONE Server Connection (Required)",
    lbl_vone_url: "Veeam ONE Web / API URL (Port 1239)",
    lbl_vone_user: "Username (DOMAIN\\user or host\\user)",
    lbl_vone_pass: "Password (Leave blank to keep existing)",
    modal_sec_vbr: "Veeam Backup & Replication API (Optional)",
    lbl_vbr_enabled: "Enable VBR API",
    lbl_vbr_url: "VBR REST API URL (Port 9419)",
    lbl_vbr_user: "VBR Username",
    lbl_vbr_pass: "VBR Password",
    modal_sec_llm: "Assistant Engine (Optional: Gemini / OpenAI / Ollama)",
    lbl_llm_provider: "Provider",
    opt_llm_builtin: "Built-in Smart Engine (Free / Offline)",
    lbl_llm_model: "Model Name (Optional)",
    lbl_llm_key: "API Key (Gemini / OpenAI)",
    lbl_llm_endpoint: "Custom Endpoint (Ollama / Proxy)",
    btn_test_conn: "Test Connection",
    btn_cancel: "Cancel",
    btn_save_conn: "Save & Connect",
    tab_titles: {
      overview: "Command Center",
      security: "Security & Best Practices Audit",
      backup: "Backup Jobs, Capacity & RPO Analysis",
      schedules: "Job Schedules, Full/Incremental & Retention Policies",
      copyrepl: "Backup Copy, Replication & SureBackup",
      proxies: "Backup Proxy Servers & Live Load",
      infra: "vSphere Infrastructure & Physical Sensors",
      alarms: "Alarms & Event Correlation",
      copilot: "Veeam ONE Operations Assistant"
    },
    default_profile: "Default Organization",
    live_sync: "Live Telemetry Synchronized",
    conn_warn: "Connection Warning: ",
    conn_err: "Connection Error: ",
    inst_lbl: "Inst",
    bp_sub_tpl: (p, t, f) => `${p}/${t} Passed • ${f} Failed`,
    jobs_sub_tpl: (s, w, f) => `${s} Success • ${w} Warning • ${f} Failed`,
    vms_unprot_tpl: n => `⚠️ ${n} ESXi VMs Unprotected!`,
    vms_all_prot: "✅ All VMs Protected",
    repo_sub_tpl: (g, d) => `${g} GB Free • ~${d} Days`,
    alarms_active_tpl: n => `${n} Active`,
    alarms_sub_tpl: (tot, iss, alm) => `${tot} Sensors (${iss} Issues) • ${alm} Alarms`,
    immut_yes: "Immutable",
    immut_std: "Standard",
    chart_radar_lbl: "Health Score",
    chart_trend_health: "Health",
    chart_trend_ram: "Host RAM %",
    chart_trend_repo: "Repo %",
    findings_tpl: n => `${n} Findings`,
    no_anomalies: "No active critical anomalies detected.",
    ai_conf: "Confidence",
    lbl_impact: "Impact:",
    lbl_action: "Action:",
    no_recs: "No pending priority actions.",
    bp_donut_labels: ["Passed / Compliant", "Failed / Violation", "Warning / Check"],
    bp_bar_passed: "Passed",
    bp_bar_warn: "Warning",
    bp_bar_fail: "Failed",
    no_bp: "No matching rules found.",
    jobs_chip_tpl: n => `${n} Jobs`,
    chart_last_dur: "Last Run (sec)",
    chart_avg_dur: "Average (sec)",
    repo_immut_badge: "Immutable (LinuxHardened)",
    repo_cap: "Capacity",
    repo_free: "Free Space",
    repo_daily: "Daily Growth",
    repo_eta: "Fill Forecast",
    days_unit: "Days",
    no_repos: "No backup repositories found.",
    sec_unit: "s",
    no_jobs: "No backup jobs found.",
    hrs_ago: h => `${h}h ago`,
    days_ago: d => `${d}d ago`,
    rpo_ok: "24h Compliant",
    rpo_warn: "RPO > 24h",
    rpo_stale: "Stale Backup",
    no_prot_vms: "No protected VMs found.",
    esxi_host_prefix: "ESXi Host",
    cores_unit: "Cores",
    cpu_usage: "CPU Usage",
    ram_usage: "RAM Usage",
    ds_card_title: "vSphere Datastore Status",
    free_suffix: "free",
    ds_unreachable: "Unreachable / Capacity unavailable",
    no_hosts: "No vSphere hosts found.",
    no_guest_tools: "No Guest Tools",
    vm_protected: "Protected",
    vm_unprotected: "UNPROTECTED!",
    no_esxi_vms: "No ESXi VMs found.",
    no_sensors: "No sensors found.",
    no_alarms: "No alarm records found.",
    test_running: "Testing connection...",
    test_fail: "Test request failed: ",
    saving_conn: "Saving and pulling telemetry from the Veeam ONE server...",
    saved_warn: "Saved with connection warning: ",
    switching_profile: p => `Switching to '${p}' profile...`,
    delete_fail: "Failed to delete profile.",
    no_answer: "No response received.",
    err_prefix: "Error: ",
    pct_fmt: v => `${v}%`,
    dedup_fmt: (r, s) => `${r}x (-${s}%)`
  }
};

const STATUS_LABELS = {
  tr: {
    success: "Başarılı",
    ok: "Normal",
    passed: "Geçti",
    healthy: "Sağlıklı",
    connected: "Bağlı",
    running: "Çalışıyor",
    poweredon: "Açık",
    poweredoff: "Kapalı",
    suspended: "Askıda",
    resolved: "Çözümlendi",
    available: "Kullanılabilir",
    warning: "Uyarı",
    unabletocheck: "Kontrol Edilemedi",
    processing: "İşleniyor",
    suppressed: "Bastırıldı",
    notapplicable: "Geçersiz",
    failed: "Başarısız",
    error: "Hata",
    violation: "İhlal",
    unhealthy: "Sağlıksız",
    notresponding: "Yanıt Vermiyor",
    critical: "Kritik",
    disconnected: "Bağlantı Kesik",
    notimplemented: "Uygulanmadı",
    information: "Bilgi",
    unknown: "Bilinmiyor",
    none: "Yok"
  },
  en: {
    success: "Success",
    ok: "OK",
    passed: "Passed",
    healthy: "Healthy",
    connected: "Connected",
    running: "Running",
    poweredon: "Powered On",
    poweredoff: "Powered Off",
    suspended: "Suspended",
    resolved: "Resolved",
    available: "Available",
    warning: "Warning",
    unabletocheck: "Unable to Check",
    processing: "Processing",
    suppressed: "Suppressed",
    notapplicable: "N/A",
    failed: "Failed",
    error: "Error",
    violation: "Violation",
    unhealthy: "Unhealthy",
    notresponding: "Not Responding",
    critical: "Critical",
    disconnected: "Disconnected",
    notimplemented: "Not Implemented",
    information: "Information",
    unknown: "Unknown",
    none: "None"
  }
};

const SENSOR_TYPE_LABELS = {
  tr: {
    temperature: "Sıcaklık",
    fan: "Fan",
    power: "Güç",
    memory: "Bellek",
    storage: "Depolama",
    voltage: "Voltaj",
    system: "Sistem",
    battery: "Batarya",
    other: "Diğer",
    processors: "İşlemci",
    network: "Ağ"
  },
  en: {
    temperature: "Temperature",
    fan: "Fan",
    power: "Power",
    memory: "Memory",
    storage: "Storage",
    voltage: "Voltage",
    system: "System",
    battery: "Battery",
    other: "Other",
    processors: "Processors",
    network: "Network"
  }
};

const GROUP_LABELS = {
  tr: {
    general: "Genel",
    security: "Güvenlik",
    backup: "Yedekleme",
    infrastructure: "Altyapı",
    configuration: "Yapılandırma",
    storage: "Depolama",
    network: "Ağ",
    immutability: "Değiştirilemezlik",
    resilience: "Dayanıklılık",
    authentication: "Kimlik Doğrulama",
    encryption: "Şifreleme",
    access: "Erişim"
  },
  en: {}
};

function t(key) {
  return (I18N[currentLang] && I18N[currentLang][key]) || I18N.tr[key] || key;
}

function translateStatus(st) {
  const s = String(st || "Unknown");
  const l = s.toLowerCase();
  const dict = STATUS_LABELS[currentLang] || STATUS_LABELS.tr;
  return dict[l] || s;
}

function translateSensorType(st) {
  const s = String(st || "");
  const l = s.toLowerCase();
  const dict = SENSOR_TYPE_LABELS[currentLang] || SENSOR_TYPE_LABELS.tr;
  return dict[l] || s;
}

function translateGroup(g) {
  const s = String(g || "General");
  if (currentLang === "en") return s;
  return GROUP_LABELS.tr[s.toLowerCase()] || s;
}

function applyStaticI18n() {
  document.documentElement.lang = currentLang;
  document.title = t("page_doc_title");

  document.querySelectorAll("[data-i18n]").forEach(el => {
    const key = el.dataset.i18n;
    const val = t(key);
    if (typeof val === "string") el.textContent = val;
  });

  document.querySelectorAll("[data-i18n-placeholder]").forEach(el => {
    const key = el.dataset.i18nPlaceholder;
    const val = t(key);
    if (typeof val === "string") el.setAttribute("placeholder", val);
  });

  document.querySelectorAll("[data-i18n-title]").forEach(el => {
    const key = el.dataset.i18nTitle;
    const val = t(key);
    if (typeof val === "string") el.setAttribute("title", val);
  });

  const welcome = document.getElementById("copilot-welcome-bubble");
  if (welcome) welcome.innerHTML = t("copilot_welcome");

  const titles = t("tab_titles");
  document.getElementById("page-title").textContent = (titles && titles[activeTab]) || "Dashboard";
  syncTickerToggleBtn();
}

async function setLanguage(lang) {
  currentLang = lang === "en" ? "en" : "tr";
  localStorage.setItem("vone_ai_lang", currentLang);
  const langSel = document.getElementById("lang-select");
  if (langSel) langSel.value = currentLang;
  applyStaticI18n();
  await loadTelemetry();
}

// ---------------------------------------------------------------------------
// Formatting Helpers
// ---------------------------------------------------------------------------
function fmtGB(bytes) {
  if (!bytes) return "0 GB";
  const gb = bytes / (1024 ** 3);
  return gb >= 1024 ? (gb / 1024).toFixed(2) + " TB" : gb.toFixed(1) + " GB";
}

function fmtDate(iso) {
  if (!iso) return "-";
  try {
    const d = new Date(iso);
    const locale = currentLang === "en" ? "en-US" : "tr-TR";
    return d.toLocaleString(locale, { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
  } catch {
    return iso;
  }
}

function hoursAgo(iso) {
  if (!iso) return null;
  const diff = (Date.now() - new Date(iso).getTime()) / 3600000;
  return Math.max(0, diff);
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, m => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}

function statusBadge(st) {
  const s = String(st || "Unknown");
  const l = s.toLowerCase();
  const lbl = translateStatus(s);
  if (["success", "ok", "passed", "healthy", "connected", "running", "poweredon", "resolved", "available"].includes(l)) {
    return `<span class="badge badge-ok"><i class="fa-solid fa-circle-check"></i> ${esc(lbl)}</span>`;
  }
  if (["warning", "unabletocheck", "processing", "suppressed", "suspended"].includes(l)) {
    return `<span class="badge badge-warn"><i class="fa-solid fa-triangle-exclamation"></i> ${esc(lbl)}</span>`;
  }
  if (["failed", "error", "violation", "unhealthy", "notresponding", "critical", "disconnected", "notimplemented"].includes(l)) {
    return `<span class="badge badge-err"><i class="fa-solid fa-circle-xmark"></i> ${esc(lbl)}</span>`;
  }
  return `<span class="badge badge-muted">${esc(lbl)}</span>`;
}

// ---------------------------------------------------------------------------
// Navigation, Language & Theme Controls
// ---------------------------------------------------------------------------
document.querySelectorAll(".nav-item").forEach(btn => {
  btn.addEventListener("click", () => {
    activeTab = btn.dataset.tab;
    document.querySelectorAll(".nav-item").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
    document.getElementById(`tab-${activeTab}`).classList.add("active");
    const titles = t("tab_titles");
    document.getElementById("page-title").textContent = (titles && titles[activeTab]) || "Dashboard";
  });
});

// Language Switcher
const langSel = document.getElementById("lang-select");
if (langSel) {
  langSel.value = currentLang;
  langSel.addEventListener("change", e => setLanguage(e.target.value));
}

// Theme Switcher (Colorful Pastel / Warm Sunset / Ocean Dark)
const themeSel = document.getElementById("theme-select");
function getChartThemeColors() {
  const isDark = document.body.getAttribute("data-theme") === "ocean";
  return {
    tick: isDark ? "#9fb0c7" : "#475569",
    label: isDark ? "#cbd5e1" : "#1e293b",
    grid: isDark ? "rgba(148,163,184,0.14)" : "rgba(30,58,102,0.10)"
  };
}
function applyTheme(th) {
  document.body.setAttribute("data-theme", th);
  localStorage.setItem("vone_ai_theme", th);
  if (themeSel) themeSel.value = th;
  if (globalData) renderAll(globalData);
}
if (themeSel) {
  const savedTheme = localStorage.getItem("vone_ai_theme") || "colorful";
  document.body.setAttribute("data-theme", savedTheme);
  themeSel.value = savedTheme;
  themeSel.addEventListener("change", e => applyTheme(e.target.value));
}

document.getElementById("btn-print").addEventListener("click", () => window.print());

document.getElementById("btn-refresh").addEventListener("click", async () => {
  const btn = document.getElementById("btn-refresh");
  btn.classList.add("spinning");
  try {
    await fetch("/api/refresh", { method: "POST" });
    await loadTelemetry();
  } finally {
    btn.classList.remove("spinning");
  }
});

// Filters
document.querySelectorAll("#bp-filters .fchip").forEach(c => {
  c.addEventListener("click", () => {
    document.querySelectorAll("#bp-filters .fchip").forEach(x => x.classList.remove("active"));
    c.classList.add("active");
    bpFilter = c.dataset.filter;
    renderBestPractices();
  });
});
document.getElementById("bp-search").addEventListener("input", e => {
  bpSearch = e.target.value.toLowerCase();
  renderBestPractices();
});

document.querySelectorAll("#sensor-filters .fchip").forEach(c => {
  c.addEventListener("click", () => {
    document.querySelectorAll("#sensor-filters .fchip").forEach(x => x.classList.remove("active"));
    c.classList.add("active");
    sensorFilter = c.dataset.sensor;
    renderSensors();
  });
});

document.querySelectorAll("#alarm-filters .fchip").forEach(c => {
  c.addEventListener("click", () => {
    document.querySelectorAll("#alarm-filters .fchip").forEach(x => x.classList.remove("active"));
    c.classList.add("active");
    alarmFilter = c.dataset.alarm;
    renderAlarms();
  });
});

document.querySelectorAll("#extra-job-filters .fchip").forEach(c => {
  c.addEventListener("click", () => {
    document.querySelectorAll("#extra-job-filters .fchip").forEach(x => x.classList.remove("active"));
    c.classList.add("active");
    extraJobFilter = c.dataset.ej;
    renderExtraJobs();
  });
});

document.querySelectorAll("#sched-filters .fchip").forEach(c => {
  c.addEventListener("click", () => {
    document.querySelectorAll("#sched-filters .fchip").forEach(x => x.classList.remove("active"));
    c.classList.add("active");
    schedFilter = c.dataset.sf;
    renderSchedulesTab();
  });
});
const schedSearchEl = document.getElementById("sched-search");
if (schedSearchEl) {
  schedSearchEl.addEventListener("input", e => {
    schedSearch = e.target.value.toLowerCase();
    renderSchedulesTab();
  });
}

// ---------------------------------------------------------------------------
// Connection Settings & Multi-Profile Modal
// ---------------------------------------------------------------------------
const modal = document.getElementById("connect-modal");
const vbrCheck = document.getElementById("cfg-vbr-enabled");
const vbrWrap = document.getElementById("vbr-fields-wrap");
const testBox = document.getElementById("cfg-test-result");

function syncVbrVisibility() {
  vbrWrap.style.opacity = vbrCheck.checked ? "1" : "0.45";
  vbrWrap.style.pointerEvents = vbrCheck.checked ? "auto" : "none";
}
vbrCheck.addEventListener("change", syncVbrVisibility);

async function openConnectModal() {
  testBox.className = "test-result-box";
  testBox.textContent = "";
  try {
    const res = await fetch("/api/config");
    cachedConfig = await res.json();
    populateConfigForm(cachedConfig);
  } catch (e) {
    console.error(e);
  }
  modal.classList.add("open");
}

function closeConnectModal() {
  modal.classList.remove("open");
}

function syncLlmVisibility() {
  const prov = document.getElementById("cfg-llm-provider");
  const wrap = document.getElementById("llm-extra-wrap");
  if (!prov || !wrap) return;
  const isBuiltin = prov.value === "builtin";
  wrap.style.opacity = isBuiltin ? "0.45" : "1";
  wrap.style.pointerEvents = isBuiltin ? "none" : "auto";
}
const llmProvEl = document.getElementById("cfg-llm-provider");
if (llmProvEl) llmProvEl.addEventListener("change", syncLlmVisibility);

function populateConfigForm(cfg) {
  const sel = document.getElementById("cfg-profile-select");
  const profiles = cfg.profiles || {};
  sel.innerHTML = Object.keys(profiles).map(p =>
    `<option value="${esc(p)}" ${p === cfg.active_profile ? "selected" : ""}>${esc(p)}</option>`
  ).join("");

  document.getElementById("cfg-profile-name").value = cfg.active_profile || "";
  document.getElementById("cfg-poll-sec").value = cfg.poll_interval_sec || 45;
  document.getElementById("cfg-vone-url").value = cfg.vone_url || "";
  document.getElementById("cfg-vone-user").value = cfg.vone_user || "";
  document.getElementById("cfg-vone-pass").value = "";
  document.getElementById("cfg-vbr-enabled").checked = Boolean(cfg.vbr_enabled);
  document.getElementById("cfg-vbr-url").value = cfg.vbr_url || "";
  document.getElementById("cfg-vbr-user").value = cfg.vbr_user || "";
  document.getElementById("cfg-vbr-pass").value = "";
  if (document.getElementById("cfg-llm-provider")) {
    document.getElementById("cfg-llm-provider").value = cfg.llm_provider || "builtin";
    document.getElementById("cfg-llm-model").value = cfg.llm_model || "";
    document.getElementById("cfg-llm-key").value = "";
    document.getElementById("cfg-llm-endpoint").value = cfg.llm_endpoint || "";
    syncLlmVisibility();
  }
  syncVbrVisibility();
}

document.getElementById("cfg-profile-select").addEventListener("change", e => {
  if (!cachedConfig || !cachedConfig.profiles) return;
  const pname = e.target.value;
  const p = cachedConfig.profiles[pname];
  if (!p) return;
  document.getElementById("cfg-profile-name").value = pname;
  document.getElementById("cfg-vone-url").value = p.vone_url || "";
  document.getElementById("cfg-vone-user").value = p.vone_user || "";
  document.getElementById("cfg-vone-pass").value = "";
  document.getElementById("cfg-vbr-enabled").checked = Boolean(p.vbr_enabled);
  document.getElementById("cfg-vbr-url").value = p.vbr_url || "";
  document.getElementById("cfg-vbr-user").value = p.vbr_user || "";
  document.getElementById("cfg-vbr-pass").value = "";
  syncVbrVisibility();
});

function gatherFormPayload() {
  return {
    profile_name: document.getElementById("cfg-profile-name").value.trim(),
    poll_interval_sec: parseInt(document.getElementById("cfg-poll-sec").value, 10) || 45,
    vone_url: document.getElementById("cfg-vone-url").value.trim(),
    vone_user: document.getElementById("cfg-vone-user").value.trim(),
    vone_pass: document.getElementById("cfg-vone-pass").value,
    vbr_enabled: document.getElementById("cfg-vbr-enabled").checked,
    vbr_url: document.getElementById("cfg-vbr-url").value.trim(),
    vbr_user: document.getElementById("cfg-vbr-user").value.trim(),
    vbr_pass: document.getElementById("cfg-vbr-pass").value,
    llm_provider: document.getElementById("cfg-llm-provider") ? document.getElementById("cfg-llm-provider").value : "builtin",
    llm_model: document.getElementById("cfg-llm-model") ? document.getElementById("cfg-llm-model").value.trim() : "",
    llm_api_key: document.getElementById("cfg-llm-key") ? document.getElementById("cfg-llm-key").value.trim() : "",
    llm_endpoint: document.getElementById("cfg-llm-endpoint") ? document.getElementById("cfg-llm-endpoint").value.trim() : ""
  };
}

document.getElementById("btn-test-conn").addEventListener("click", async () => {
  testBox.className = "test-result-box show";
  testBox.textContent = t("test_running");
  try {
    const res = await fetch("/api/config/test", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(gatherFormPayload())
    });
    const d = await res.json();
    const lines = [];
    lines.push((d.vone_ok ? "✅ " : "❌ ") + d.vone_msg);
    if (d.vbr_ok !== null) {
      lines.push((d.vbr_ok ? "✅ " : "❌ ") + d.vbr_msg);
    }
    testBox.className = "test-result-box show " + (d.vone_ok ? "ok" : "err");
    testBox.innerHTML = lines.map(esc).join("<br/>");
  } catch (err) {
    testBox.className = "test-result-box show err";
    testBox.textContent = t("test_fail") + err.message;
  }
});

document.getElementById("btn-save-conn").addEventListener("click", async () => {
  const btn = document.getElementById("btn-save-conn");
  btn.disabled = true;
  testBox.className = "test-result-box show";
  testBox.textContent = t("saving_conn");
  try {
    const res = await fetch("/api/config/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(gatherFormPayload())
    });
    const d = await res.json();
    await loadTelemetry();
    if (d.status === "online") {
      closeConnectModal();
    } else {
      testBox.className = "test-result-box show err";
      testBox.textContent = t("saved_warn") + (d.error || d.status);
    }
  } finally {
    btn.disabled = false;
  }
});

document.getElementById("btn-switch-profile").addEventListener("click", async () => {
  const pname = document.getElementById("cfg-profile-select").value;
  if (!pname) return;
  testBox.className = "test-result-box show";
  testBox.textContent = t("switching_profile")(pname);
  await fetch("/api/config/switch", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile_name: pname })
  });
  await loadTelemetry();
  closeConnectModal();
});

document.getElementById("btn-delete-profile").addEventListener("click", async () => {
  const pname = document.getElementById("cfg-profile-select").value;
  if (!pname) return;
  const res = await fetch("/api/config/delete", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile_name: pname })
  });
  const d = await res.json();
  if (d.ok) {
    openConnectModal();
  } else {
    testBox.className = "test-result-box show err";
    testBox.textContent = d.error || t("delete_fail");
  }
});

document.getElementById("btn-open-connect").addEventListener("click", openConnectModal);
document.getElementById("btn-sidebar-connect").addEventListener("click", openConnectModal);
document.getElementById("btn-profile-pill").addEventListener("click", openConnectModal);
document.getElementById("btn-close-modal").addEventListener("click", closeConnectModal);
document.getElementById("btn-cancel-modal").addEventListener("click", closeConnectModal);
modal.addEventListener("click", e => { if (e.target === modal) closeConnectModal(); });

// ---------------------------------------------------------------------------
// Load & Render All Telemetry
// ---------------------------------------------------------------------------
async function loadTelemetry() {
  try {
    const res = await fetch(`/api/telemetry?lang=${encodeURIComponent(currentLang)}`);
    const data = await res.json();
    globalData = data;
    if (data.status === "unconfigured") {
      openConnectModal();
      return;
    }
    renderAll(data);
  } catch (err) {
    document.getElementById("live-status-text").textContent = t("conn_err") + err.message;
  }
}

function renderAll(data) {
  if (!data) return;
  document.getElementById("active-profile-label").textContent = data.active_profile || t("default_profile");
  document.getElementById("last-updated").textContent = data.last_updated || "--";
  document.getElementById("live-status-text").textContent = data.status === "online"
    ? t("live_sync")
    : t("conn_warn") + (data.error || data.status);

  const ep = data.endpoints || {};
  document.getElementById("ep-vone").textContent = ep.vone || "-";
  document.getElementById("ep-vbr").textContent = ep.vbr || "-";
  document.getElementById("ep-esxi").textContent = ep.esxi || "-";
  document.getElementById("dot-vone").className = "dot " + (data.status === "online" ? "live" : "err");
  document.getElementById("dot-vbr").className = "dot " + (ep.vbr && ep.vbr !== "-" ? "live" : "err");
  document.getElementById("dot-esxi").className = "dot " + (ep.esxi && ep.esxi !== "-" ? "live" : "err");

  if (!data.ai || !data.raw || !data.raw.vone) return;
  const ai = data.ai;
  const k = ai.kpis || {};
  const vone = data.raw.vone || {};

  const lic = vone.license || {};
  if (lic.company) {
    const exp = (lic.expirationDate || "").split("T")[0];
    document.getElementById("license-mini").innerHTML = `<i class="fa-solid fa-certificate"></i><span>${esc(lic.company)} • ${esc(lic.package || '')} (${lic.instances || 0} ${t("inst_lbl")}) • ${esc(exp)}</span>`;
  }

  document.getElementById("pill-anomalies").textContent = (ai.anomalies || []).length;
  document.getElementById("pill-security").textContent = `${k.security_score ?? "--"}%`;
  document.getElementById("pill-jobs").textContent = k.jobs_total ?? 0;
  document.getElementById("pill-vms").textContent = (vone.vsphere_vms || []).length;
  document.getElementById("pill-alarms").textContent = k.total_alarms ?? 0;

  document.getElementById("kpi-health").textContent = `${k.overall_health ?? "--"}/100`;
  document.getElementById("kpi-health-label").textContent = ai.health_label || "-";

  document.getElementById("kpi-security").textContent = `${k.security_score ?? "--"}%`;
  document.getElementById("kpi-security-sub").textContent = t("bp_sub_tpl")(k.bp_passed, k.bp_total, k.bp_failed);

  document.getElementById("kpi-jobs").textContent = `${k.job_success_rate ?? "--"}%`;
  document.getElementById("kpi-jobs-sub").textContent = t("jobs_sub_tpl")(k.jobs_success, k.jobs_warning, k.jobs_failed);

  document.getElementById("kpi-vms").textContent = `${k.protected_vms ?? 0}`;
  document.getElementById("kpi-vms-sub").textContent = k.unprotected_vms > 0
    ? t("vms_unprot_tpl")(k.unprotected_vms)
    : t("vms_all_prot");

  document.getElementById("kpi-repo").textContent = `${k.repo_used_pct ?? "--"}%`;
  const daysLeft = (ai.repo_forecasts && ai.repo_forecasts[0]) ? ai.repo_forecasts[0].predicted_days_left : "?";
  document.getElementById("kpi-repo-sub").textContent = t("repo_sub_tpl")(k.repo_free_gb, daysLeft);

  document.getElementById("kpi-alarms").textContent = t("alarms_active_tpl")(k.active_alarms ?? 0);
  document.getElementById("kpi-alarms-sub").textContent = t("alarms_sub_tpl")(k.sensors_total, k.sensors_issues, k.total_alarms);

  const score = ai.overall_health_score || 0;
  document.getElementById("gauge-score").textContent = score;
  const circumference = 2 * Math.PI * 74;
  document.getElementById("health-ring-circle").style.strokeDashoffset = circumference * (1 - score / 100);
  document.getElementById("ai-exec-summary").textContent = ai.executive_summary || "";

  document.getElementById("ms-source").textContent = `${k.total_source_gb} GB`;
  document.getElementById("ms-backup").textContent = `${k.total_backup_gb} GB`;
  document.getElementById("ms-dedup").textContent = t("dedup_fmt")(k.dedup_ratio, k.dedup_savings_pct);
  document.getElementById("ms-immut").innerHTML = k.has_hardened_repo
    ? `<span class="badge badge-ok"><i class="fa-solid fa-lock"></i> ${esc(t("immut_yes"))}</span>`
    : `<span class="badge badge-warn">${esc(t("immut_std"))}</span>`;

  renderTicker(ai);
  renderRadarChart(ai.radar);
  renderTrendChart(data.history || []);
  renderAnomalies(ai.anomalies || []);
  renderRecommendations(ai.recommendations || []);
  renderSecurityCharts(k, ai.bp_groups || {});
  renderBestPractices();
  renderBackupTab(vone, ai);
  renderSchedulesTab();
  renderProxiesTab(ai);
  renderInfraTab(vone, ai);
  renderSensors();
  renderAlarms();
}

let tickerPaused = false;
function syncTickerToggleBtn() {
  const bar = document.getElementById("ai-ticker-bar");
  const btn = document.getElementById("btn-ticker-toggle");
  if (!bar || !btn) return;
  bar.classList.toggle("paused", tickerPaused);
  btn.innerHTML = tickerPaused
    ? `<i class="fa-solid fa-play"></i><span>${esc(t("ticker_play"))}</span>`
    : `<i class="fa-solid fa-pause"></i><span>${esc(t("ticker_pause"))}</span>`;
}
const tickerBtnEl = document.getElementById("btn-ticker-toggle");
if (tickerBtnEl) {
  tickerBtnEl.addEventListener("click", () => {
    tickerPaused = !tickerPaused;
    syncTickerToggleBtn();
  });
}

function renderTicker(ai) {
  const track = document.getElementById("ai-ticker-track");
  if (!track) return;
  const items = [];

  (ai.recommendations || []).forEach(r => {
    const p = String(r.priority || "");
    const cls = p.includes("P1") ? "p1" : (p.includes("P2") ? "p2" : "p3");
    const txt = `${r.title}${r.detail ? " — " + r.detail : ""}`;
    items.push({ tag: p, cls, text: txt });
  });

  (ai.anomalies || []).slice(0, 4).forEach(a => {
    if (a.action) {
      const cls = a.severity === "critical" ? "p1" : (a.severity === "warning" ? "p2" : "info");
      items.push({ tag: a.category || "AI", cls, text: `${a.title}: ${a.action}` });
    }
  });

  if (!items.length) {
    items.push({ tag: "AI", cls: "info", text: ai.executive_summary || t("no_recs") });
  }

  const chunkHtml = items.map(it => `
    <span class="ticker-item">
      <span class="ticker-tag ${it.cls}">${esc(it.tag)}</span>
      <span>${esc(it.text)}</span>
      <span class="ticker-sep">◆</span>
    </span>
  `).join("");

  // Duplicate twice for seamless continuous right-to-left loop
  track.innerHTML = chunkHtml + chunkHtml;
  const totalChars = items.reduce((acc, it) => acc + it.text.length + it.tag.length + 6, 0);
  const durSec = Math.max(24, Math.min(95, Math.round(totalChars * 0.13)));
  track.style.setProperty("--ticker-dur", `${durSec}s`);
}

function renderRadarChart(radar) {
  if (!radar) return;
  const tc = getChartThemeColors();
  const ctx = document.getElementById("chart-radar").getContext("2d");
  if (charts.radar) charts.radar.destroy();
  charts.radar = new Chart(ctx, {
    type: "radar",
    data: {
      labels: radar.labels,
      datasets: [{
        label: t("chart_radar_lbl"),
        data: radar.scores,
        backgroundColor: "rgba(14, 165, 233, 0.22)",
        borderColor: "#0284c7",
        pointBackgroundColor: "#059669",
        pointBorderColor: "#fff",
        pointRadius: 4,
        borderWidth: 2.5
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: {
          min: 0, max: 100,
          ticks: { stepSize: 25, color: tc.tick, backdropColor: "transparent", font: { size: 10 } },
          grid: { color: tc.grid },
          angleLines: { color: tc.grid },
          pointLabels: { color: tc.label, font: { size: 11, weight: "600" } }
        }
      },
      plugins: { legend: { display: false } }
    }
  });
}

function renderTrendChart(history) {
  const tc = getChartThemeColors();
  const ctx = document.getElementById("chart-trend").getContext("2d");
  if (charts.trend) charts.trend.destroy();
  charts.trend = new Chart(ctx, {
    type: "line",
    data: {
      labels: history.map(h => h.time),
      datasets: [
        { label: t("chart_trend_health"), data: history.map(h => h.health), borderColor: "#059669", backgroundColor: "rgba(5,150,105,0.12)", fill: true, tension: 0.35, pointRadius: 3 },
        { label: t("chart_trend_ram"), data: history.map(h => h.ram_pct), borderColor: "#7c3aed", tension: 0.35, pointRadius: 3 },
        { label: t("chart_trend_repo"), data: history.map(h => h.repo_pct), borderColor: "#0284c7", tension: 0.35, pointRadius: 3 }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { ticks: { color: tc.tick, font: { size: 10 } }, grid: { display: false } },
        y: { min: 0, max: 100, ticks: { color: tc.tick, font: { size: 10 } }, grid: { color: tc.grid } }
      },
      plugins: { legend: { labels: { color: tc.label, boxWidth: 10, font: { size: 11 } } } }
    }
  });
}

function renderAnomalies(anomalies) {
  document.getElementById("anomaly-count-chip").textContent = t("findings_tpl")(anomalies.length);
  const box = document.getElementById("anomaly-list");
  if (!anomalies.length) {
    box.innerHTML = `<div class="empty-state text-emerald"><i class="fa-solid fa-circle-check"></i> ${esc(t("no_anomalies"))}</div>`;
    return;
  }
  box.innerHTML = anomalies.map(a => `
    <div class="anomaly-item ${esc(a.severity)}">
      <div class="anom-top">
        <span class="anom-cat">${esc(a.category)} • ${esc(a.id)}</span>
        <span class="anom-conf">${esc(t("ai_conf"))}: ${t("pct_fmt")(a.confidence)}</span>
      </div>
      <div class="anom-title">${esc(a.title)}</div>
      <div class="anom-detail">${esc(a.detail)}</div>
      <div class="anom-meta">
        <div><strong>${esc(t("lbl_impact"))}</strong> ${esc(a.impact)}</div>
        <div><strong>${esc(t("lbl_action"))}</strong> ${esc(a.action)}</div>
      </div>
    </div>
  `).join("");
}

function renderRecommendations(recs) {
  const box = document.getElementById("rec-list");
  if (!recs.length) {
    box.innerHTML = `<div class="empty-state">${esc(t("no_recs"))}</div>`;
    return;
  }
  box.innerHTML = recs.map(r => `
    <div class="rec-item">
      <div class="rec-top">
        <span class="rec-prio ${r.priority.includes('P1') ? 'p1' : ''}">${esc(r.priority)}</span>
        <span class="rec-gain">${esc(r.gain)}</span>
      </div>
      <div class="rec-title">${esc(r.title)}</div>
      <div class="rec-detail">${esc(r.detail)}</div>
    </div>
  `).join("");
}

function renderSecurityCharts(k, bpGroups) {
  const tc = getChartThemeColors();
  const ctx1 = document.getElementById("chart-bp-donut").getContext("2d");
  if (charts.bpDonut) charts.bpDonut.destroy();
  charts.bpDonut = new Chart(ctx1, {
    type: "doughnut",
    data: {
      labels: t("bp_donut_labels"),
      datasets: [{
        data: [k.bp_passed || 0, k.bp_failed || 0, k.bp_warning || 0],
        backgroundColor: ["#10b981", "#ef4444", "#f59e0b"],
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "66%",
      plugins: { legend: { position: "bottom", labels: { color: tc.label, padding: 14 } } }
    }
  });

  const grpNames = Object.keys(bpGroups);
  const ctx2 = document.getElementById("chart-bp-groups").getContext("2d");
  if (charts.bpGroups) charts.bpGroups.destroy();
  charts.bpGroups = new Chart(ctx2, {
    type: "bar",
    data: {
      labels: grpNames.map(g => translateGroup(g)),
      datasets: [
        { label: t("bp_bar_passed"), data: grpNames.map(g => bpGroups[g].passed), backgroundColor: "#10b981", borderRadius: 4 },
        { label: t("bp_bar_warn"), data: grpNames.map(g => bpGroups[g].warning), backgroundColor: "#f59e0b", borderRadius: 4 },
        { label: t("bp_bar_fail"), data: grpNames.map(g => bpGroups[g].failed), backgroundColor: "#ef4444", borderRadius: 4 }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { stacked: true, ticks: { color: tc.label }, grid: { display: false } },
        y: { stacked: true, ticks: { color: tc.tick }, grid: { color: tc.grid } }
      },
      plugins: { legend: { labels: { color: tc.label } } }
    }
  });
}

function renderBestPractices() {
  if (!globalData || !globalData.raw || !globalData.raw.vone) return;
  const list = (globalData.raw.vone.best_practices || []).filter(b => {
    const st = String(b.status || "").toLowerCase();
    if (bpFilter === "failed" && !["failed", "violation", "error", "notimplemented"].includes(st)) return false;
    if (bpFilter === "warning" && !["warning", "unabletocheck"].includes(st)) return false;
    if (bpFilter === "passed" && !["ok", "passed", "suppressed", "notapplicable"].includes(st)) return false;
    if (bpSearch && !`${b.bestPracticeName} ${b.recommendation} ${b.group}`.toLowerCase().includes(bpSearch)) return false;
    return true;
  });

  const tbody = document.getElementById("tbody-bp");
  if (!list.length) {
    tbody.innerHTML = `<tr><td colspan="4" class="empty-state">${esc(t("no_bp"))}</td></tr>`;
    return;
  }
  tbody.innerHTML = list.map(b => `
    <tr>
      <td>${statusBadge(b.status)}</td>
      <td><span class="badge badge-info">${esc(translateGroup(b.group || "General"))}</span></td>
      <td><strong>${esc(b.bestPracticeName)}</strong></td>
      <td style="color:var(--muted);max-width:460px;">${esc(b.recommendation || "-")}</td>
    </tr>
  `).join("");
}

function renderBackupTab(vone, ai) {
  const jobs = vone.vm_backup_jobs || [];
  document.getElementById("jobs-count-chip").textContent = t("jobs_chip_tpl")(jobs.length);

  const tc = getChartThemeColors();
  const ctx = document.getElementById("chart-job-duration").getContext("2d");
  if (charts.jobDur) charts.jobDur.destroy();
  const topJobs = jobs.slice(0, 12);
  charts.jobDur = new Chart(ctx, {
    type: "bar",
    data: {
      labels: topJobs.map(j => (j.name || "").slice(0, 18)),
      datasets: [
        { label: t("chart_last_dur"), data: topJobs.map(j => j.lastRunDurationSec || 0), backgroundColor: "#0284c7", borderRadius: 4 },
        { label: t("chart_avg_dur"), data: topJobs.map(j => j.avgDurationSec || 0), backgroundColor: "#8b5cf6", borderRadius: 4 }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { ticks: { color: tc.label, font: { size: 10 } }, grid: { display: false } },
        y: { ticks: { color: tc.tick }, grid: { color: tc.grid } }
      },
      plugins: { legend: { labels: { color: tc.label } } }
    }
  });

  const rbox = document.getElementById("repo-cards");
  const rfs = ai.repo_forecasts || [];
  rbox.innerHTML = rfs.map(r => {
    const cls = r.used_pct >= 85 ? "err" : (r.used_pct >= 65 ? "warn" : "");
    const icon = r.is_object_storage ? "fa-cloud text-cyan" : "fa-database text-emerald";
    const typeBadge = r.is_object_storage
      ? `<span class="badge badge-info"><i class="fa-solid fa-cloud"></i> S3 Object Storage</span>${r.immutable ? ` <span class="badge badge-ok"><i class="fa-solid fa-lock"></i> ${esc(t("immut_yes"))}${r.immutability_days ? ` (${r.immutability_days}g)` : ""}</span>` : ""}`
      : (r.immutable ? `<span class="badge badge-ok"><i class="fa-solid fa-lock"></i> ${esc(t("repo_immut_badge"))}</span>` : `<span class="badge badge-info">${esc(r.type)}</span>`);
    const subPath = r.is_object_storage && r.path ? `<div style="font-size:11.5px;color:var(--muted);margin-bottom:4px;" class="mono">${esc(r.path)}</div>` : "";
    return `
      <div class="repo-box">
        <div class="repo-top">
          <div class="repo-name"><i class="fa-solid ${icon}"></i> ${esc(r.name)}</div>
          <div>
            ${typeBadge}
            ${statusBadge(r.state)}
          </div>
        </div>
        ${subPath}
        <div class="bar-wrap">
          <div class="bar-track"><div class="bar-fill ${cls}" style="width:${Math.min(100, r.used_pct)}%"></div></div>
          <span class="mono" style="font-size:12px;font-weight:600;">${t("pct_fmt")(r.used_pct)}</span>
        </div>
        <div class="repo-stats">
          <div><span>${esc(t("repo_cap"))}</span><strong class="mono">${r.capacity_gb} GB</strong></div>
          <div><span>${esc(t("repo_free"))}</span><strong class="mono text-emerald">${r.free_gb} GB</strong></div>
          <div><span>${esc(t("repo_daily"))}</span><strong class="mono">~${r.daily_growth_gb} GB</strong></div>
          <div><span>${esc(t("repo_eta"))}</span><strong class="mono text-amber">~${r.predicted_days_left} ${esc(t("days_unit"))}</strong></div>
        </div>
      </div>
    `;
  }).join("") || `<div class="empty-state">${esc(t("no_repos"))}</div>`;

  renderExtraJobs();

  const su = t("sec_unit");
  const tbodyJ = document.getElementById("tbody-jobs");
  tbodyJ.innerHTML = jobs.map(j => {
    const lastD = j.lastRunDurationSec || 0;
    const avgD = j.avgDurationSec || 0;
    const drift = avgD > 0 ? Math.round(((lastD - avgD) / avgD) * 100) : 0;
    const driftTag = drift > 30
      ? `<span class="text-rose"> (+${t("pct_fmt")(drift)})</span>`
      : (drift < -20 ? `<span class="text-emerald"> (${t("pct_fmt")(drift)})</span>` : "");
    return `
      <tr>
        <td>${statusBadge(j.status)}</td>
        <td><strong>${esc(j.name)}</strong></td>
        <td><span class="badge badge-info">${esc(j.platform || "-")}</span></td>
        <td class="mono">${fmtDate(j.lastRun)}</td>
        <td class="mono">${lastD}${su} / ${avgD}${su}${driftTag}</td>
        <td class="mono">${fmtGB(j.lastTransferredDataBytes)}</td>
      </tr>
    `;
  }).join("") || `<tr><td colspan="6" class="empty-state">${esc(t("no_jobs"))}</td></tr>`;

  const pvms = vone.protected_vms || [];
  const tbodyP = document.getElementById("tbody-protected");
  tbodyP.innerHTML = pvms.map(v => {
    const hrs = hoursAgo(v.lastProtectedDate);
    const rpoStr = hrs === null ? "-" : (hrs < 24 ? t("hrs_ago")(hrs.toFixed(1)) : t("days_ago")((hrs / 24).toFixed(1)));
    const rpoBadge = hrs === null ? statusBadge("Unknown")
      : (hrs <= 24 ? `<span class="badge badge-ok">${esc(t("rpo_ok"))}</span>`
      : (hrs <= 72 ? `<span class="badge badge-warn">${esc(t("rpo_warn"))}</span>` : `<span class="badge badge-err">${esc(t("rpo_stale"))}</span>`));
    return `
      <tr>
        <td><strong>${esc(v.name)}</strong></td>
        <td>${esc(v.platform || "-")} <span style="color:var(--muted)">/ ${esc(v.parentHostName || "-")}</span></td>
        <td>${esc(v.jobName || "-")}</td>
        <td class="mono">${fmtGB(v.usedSourceSizeBytes)}</td>
        <td class="mono">${fmtDate(v.lastProtectedDate)} <span style="color:var(--muted)">(${rpoStr})</span></td>
        <td>${rpoBadge}</td>
      </tr>
    `;
  }).join("") || `<tr><td colspan="6" class="empty-state">${esc(t("no_prot_vms"))}</td></tr>`;
}

function renderExtraJobs() {
  if (!globalData || !globalData.ai) return;
  const k = globalData.ai.kpis || {};
  const all = globalData.ai.extra_jobs || [];
  const copyList = all.filter(ej => ej.category === "BackupCopy");
  const replList = all.filter(ej => ej.category === "Replication" || ej.category === "CDP");
  const sureList = all.filter(ej => ej.category === "SureBackup");

  const pillEx = document.getElementById("pill-extra-jobs");
  if (pillEx) pillEx.textContent = all.length;
  const kc = document.getElementById("kpi-copy-count");
  const kr = document.getElementById("kpi-repl-count");
  const ks = document.getElementById("kpi-sure-count");
  const ko = document.getElementById("kpi-s3-count");
  if (kc) kc.textContent = copyList.length;
  if (kr) kr.textContent = replList.length;
  if (ks) ks.textContent = sureList.length;
  if (ko) ko.textContent = k.object_repos_total ?? 0;

  const copyChip = document.getElementById("copy-jobs-chip");
  const replChip = document.getElementById("repl-jobs-chip");
  const sureChip = document.getElementById("sure-jobs-chip");
  if (copyChip) copyChip.textContent = t("jobs_chip_tpl")(copyList.length);
  if (replChip) replChip.textContent = t("jobs_chip_tpl")(replList.length);
  if (sureChip) sureChip.textContent = t("jobs_chip_tpl")(sureList.length);

  const tbCopy = document.getElementById("tbody-copy-jobs");
  if (tbCopy) {
    tbCopy.innerHTML = copyList.map(ej => `
      <tr>
        <td>${statusBadge(ej.status)}</td>
        <td><strong>${esc(ej.name)}</strong></td>
        <td class="mono">${fmtDate(ej.lastRun)}</td>
        <td style="color:var(--muted);max-width:340px;">${esc(ej.description || "-")}</td>
      </tr>
    `).join("") || `<tr><td colspan="4" class="empty-state">${esc(t("no_copy_jobs"))}</td></tr>`;
  }

  const tbRepl = document.getElementById("tbody-repl-jobs");
  if (tbRepl) {
    tbRepl.innerHTML = replList.map(ej => {
      const catLbl = ej.category === "Replication" ? (currentLang === "en" ? "Replication" : "Replikasyon") : "CDP";
      return `
        <tr>
          <td>${statusBadge(ej.status)}</td>
          <td><span class="badge badge-info">${esc(catLbl)}</span></td>
          <td><strong>${esc(ej.name)}</strong></td>
          <td class="mono">${fmtDate(ej.lastRun)}</td>
          <td style="color:var(--muted);max-width:320px;">${esc(ej.description || "-")}</td>
        </tr>
      `;
    }).join("") || `<tr><td colspan="5" class="empty-state">${esc(t("no_repl_jobs"))}</td></tr>`;
  }

  const tbSure = document.getElementById("tbody-sure-jobs");
  if (tbSure) {
    tbSure.innerHTML = sureList.map(ej => `
      <tr>
        <td>${statusBadge(ej.status)}</td>
        <td><strong>${esc(ej.name)}</strong></td>
        <td class="mono">${fmtDate(ej.lastRun)}</td>
        <td style="color:var(--muted);max-width:420px;">${esc(ej.description || "-")}</td>
      </tr>
    `).join("") || `<tr><td colspan="4" class="empty-state">${esc(t("no_sure_jobs"))}</td></tr>`;
  }
}

function renderSchedulesTab() {
  if (!globalData || !globalData.ai) return;
  const k = globalData.ai.kpis || {};
  const all = globalData.ai.job_schedules || [];

  const pillS = document.getElementById("pill-schedules");
  if (pillS) pillS.textContent = all.length;
  const elTot = document.getElementById("kpi-sched-total");
  const elAuto = document.getElementById("kpi-sched-auto");
  const elMan = document.getElementById("kpi-sched-manual");
  const elGfs = document.getElementById("kpi-sched-gfs");
  if (elTot) elTot.textContent = k.sched_total ?? all.length;
  if (elAuto) elAuto.textContent = k.sched_auto ?? 0;
  if (elMan) elMan.textContent = k.sched_manual ?? 0;
  if (elGfs) elGfs.textContent = k.sched_gfs ?? 0;

  const list = all.filter(js => {
    if (schedFilter === "auto" && !js.scheduled) return false;
    if (schedFilter === "manual" && js.scheduled) return false;
    if (schedFilter === "gfs" && !js.has_gfs) return false;
    if (schedSearch && !`${js.name} ${js.platform} ${js.repository} ${js.schedule_text} ${js.full_policy}`.toLowerCase().includes(schedSearch)) return false;
    return true;
  });

  const tbody = document.getElementById("tbody-schedules");
  if (!tbody) return;
  tbody.innerHTML = list.map(js => {
    const schedBadge = js.scheduled
      ? `<span class="badge badge-ok"><i class="fa-solid fa-clock"></i> ${esc(js.schedule_text)}</span>`
      : `<span class="badge badge-warn"><i class="fa-solid fa-hand"></i> ${esc(js.schedule_text)}</span>`;
    return `
      <tr>
        <td>${statusBadge(js.status)}</td>
        <td><strong>${esc(js.name)}</strong><div style="font-size:11px;color:var(--muted);">${esc(js.platform)}${js.objects_count != null ? ` • ${js.objects_count} VM` : ""}</div></td>
        <td>${schedBadge}</td>
        <td><span class="badge badge-info">${esc(js.backup_mode)}</span></td>
        <td style="font-size:12px;"><strong>${esc(js.full_policy)}</strong></td>
        <td style="font-size:12px;color:var(--muted);">${esc(js.retention_gfs)}</td>
        <td class="mono" style="font-size:11.5px;">${esc(js.repository || "-")}</td>
      </tr>
    `;
  }).join("") || `<tr><td colspan="7" class="empty-state">${esc(t("no_schedules"))}</td></tr>`;
}

function renderProxiesTab(ai) {
  const k = ai.kpis || {};
  const list = ai.proxies_list || [];

  const pillPx = document.getElementById("pill-proxies");
  if (pillPx) pillPx.textContent = list.length;
  const elTot = document.getElementById("kpi-proxy-total");
  const elUp = document.getElementById("kpi-proxy-up");
  const elDn = document.getElementById("kpi-proxy-down");
  const elTk = document.getElementById("kpi-proxy-tasks");
  if (elTot) elTot.textContent = k.proxies_total ?? list.length;
  if (elUp) elUp.textContent = k.proxies_online ?? 0;
  if (elDn) elDn.textContent = k.proxies_down ?? 0;
  if (elTk) elTk.textContent = `${k.proxies_running_tasks ?? 0} / ${k.proxies_max_tasks ?? 0}`;

  const grid = document.getElementById("proxy-cards-grid");
  if (grid) {
    grid.innerHTML = list.map(px => {
      const upBadge = px.online
        ? `<span class="badge badge-ok"><i class="fa-solid fa-circle-check"></i> UP</span>`
        : `<span class="badge badge-err"><i class="fa-solid fa-circle-xmark"></i> DOWN</span>`;
      const barCls = px.task_pct >= 90 ? "err" : (px.task_pct >= 60 ? "warn" : "");
      const vm = px.vm_resources;
      const vmHtml = vm ? `
        <div style="display:flex;gap:12px;flex-wrap:wrap;font-size:12px;margin-top:4px;padding-top:8px;border-top:1px dashed rgba(100,116,139,0.22);">
          <span><strong>vCPU:</strong> ${vm.cpu_count}</span>
          <span><strong>RAM:</strong> ${vm.ram_gb} GB</span>
          ${vm.max_disk_pct !== null && vm.max_disk_pct !== undefined ? `<span><strong>Disk:</strong> ${t("pct_fmt")(vm.max_disk_pct)}</span>` : ""}
        </div>` : "";
      return `
        <div class="card ${px.online ? 'rep-sec' : 'rep-anom'}">
          <div class="card-header">
            <div class="card-title"><i class="fa-solid fa-network-wired ${px.online ? 'text-emerald' : 'text-rose'}"></i><span>${esc(px.name)}</span></div>
            <div style="display:flex;gap:6px;align-items:center;">
              <span class="badge badge-info">${esc(px.type)}</span>
              ${upBadge}
            </div>
          </div>
          <div style="font-size:12px;color:var(--muted);">
            <strong>Host:</strong> ${esc(px.host)} • <strong>Mod:</strong> ${esc(px.transport_mode)} • <strong>v${esc(px.version)}</strong>
          </div>
          <div>
            <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;">
              <span>${esc(t("proxy_task_load"))}</span>
              <span class="mono"><strong>${px.running_tasks} / ${px.max_tasks}</strong> (${t("pct_fmt")(px.task_pct)})</span>
            </div>
            <div class="bar-track"><div class="bar-fill ${barCls}" style="width:${Math.min(100, px.task_pct)}%"></div></div>
          </div>
          ${vmHtml}
        </div>
      `;
    }).join("") || `<div class="card"><div class="empty-state">${esc(t("no_proxies"))}</div></div>`;
  }

  const tbody = document.getElementById("tbody-proxies");
  if (tbody) {
    tbody.innerHTML = list.map(px => {
      const upBadge = px.online
        ? `<span class="badge badge-ok"><i class="fa-solid fa-circle-check"></i> UP</span>`
        : `<span class="badge badge-err"><i class="fa-solid fa-circle-xmark"></i> DOWN</span>`;
      const vm = px.vm_resources;
      const resCell = vm
        ? `<span class="mono">${vm.cpu_count} vCPU / ${vm.ram_gb} GB${vm.max_disk_pct != null ? ` / Disk ${t("pct_fmt")(vm.max_disk_pct)}` : ""}</span>`
        : `<span style="color:var(--muted);font-size:11.5px;">${esc(t("proxy_no_os_metrics"))}</span>`;
      return `
        <tr>
          <td>${upBadge}</td>
          <td><strong>${esc(px.name)}</strong></td>
          <td><span class="badge badge-info">${esc(px.type)}</span> <span style="color:var(--muted);font-size:11.5px;">${esc(px.transport_mode)}</span></td>
          <td class="mono">${esc(px.host)} <span style="color:var(--muted)">(v${esc(px.version)})</span></td>
          <td class="mono"><strong>${px.running_tasks} / ${px.max_tasks}</strong> (${t("pct_fmt")(px.task_pct)})</td>
          <td>${resCell}</td>
        </tr>
      `;
    }).join("") || `<tr><td colspan="6" class="empty-state">${esc(t("no_proxies"))}</td></tr>`;
  }
}

function renderInfraTab(vone, ai) {
  const hosts = vone.vsphere_hosts || [];
  const dss = vone.vsphere_datastores || [];
  const vms = vone.vsphere_vms || [];
  const protNames = new Set((vone.protected_vms || []).map(x => String(x.name || "").toLowerCase()));

  const hostRow = document.getElementById("esxi-host-row");
  const hostCards = hosts.map(h => {
    const totalMhz = (h.cpuCoreCount || 1) * (h.cpuMhz || 2000);
    const cpuPct = Math.min(100, Math.round(((h.cpuUsageMhz || 0) / totalMhz) * 100));
    const memTotGb = ((h.memorySizeBytes || 0) / (1024 ** 3)).toFixed(1);
    const memUseGb = ((h.memoryUsageMb || 0) / 1024).toFixed(1);
    const memPct = Math.min(100, Math.round(((h.memoryUsageMb || 0) / ((h.memorySizeBytes || 1) / (1024 ** 2))) * 100));
    return `
      <div class="card rep-infra">
        <div class="card-header">
          <div class="card-title"><i class="fa-solid fa-server text-emerald"></i><span>${esc(t("esxi_host_prefix"))}: ${esc(h.name)}</span></div>
          ${statusBadge(h.connectionState)}
        </div>
        <div style="font-size:12.5px;color:var(--muted);">${esc(h.vendor)} ${esc(h.model)} • ${esc(h.cpuModel)} (${h.cpuCoreCount} ${esc(t("cores_unit"))}) • ESXi ${esc(h.version)}</div>
        <div style="display:flex;flex-direction:column;gap:10px;">
          <div>
            <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;"><span>${esc(t("cpu_usage"))}</span><span class="mono">${t("pct_fmt")(cpuPct)} (${h.cpuUsageMhz} MHz)</span></div>
            <div class="bar-track"><div class="bar-fill ${cpuPct > 80 ? 'err' : ''}" style="width:${cpuPct}%"></div></div>
          </div>
          <div>
            <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;"><span>${esc(t("ram_usage"))}</span><span class="mono">${t("pct_fmt")(memPct)} (${memUseGb} / ${memTotGb} GB)</span></div>
            <div class="bar-track"><div class="bar-fill ${memPct > 85 ? 'err' : (memPct > 70 ? 'warn' : '')}" style="width:${memPct}%"></div></div>
          </div>
        </div>
      </div>
    `;
  }).join("");

  const dsCard = `
    <div class="card rep-repo">
      <div class="card-header">
        <div class="card-title"><i class="fa-solid fa-hdd text-cyan"></i><span>${esc(t("ds_card_title"))}</span></div>
      </div>
      <div class="repo-cards">
        ${dss.map(d => {
          const cap = d.capacityBytes || 0;
          const free = d.freeSpaceBytes || 0;
          const pct = cap > 0 ? Math.round(((cap - free) / cap) * 100) : 0;
          return `
            <div class="repo-box">
              <div class="repo-top">
                <div class="repo-name">${esc(d.name)} <span style="color:var(--muted);font-size:11px;">(${esc(d.type)})</span></div>
                ${statusBadge(d.connectionState)}
              </div>
              <div style="font-size:11.5px;color:var(--muted);" class="mono">${esc(d.moRef || d.path)}</div>
              ${cap > 0 ? `<div class="bar-wrap"><div class="bar-track"><div class="bar-fill ${pct > 85 ? 'err' : ''}" style="width:${pct}%"></div></div><span class="mono">${t("pct_fmt")(pct)} (${fmtGB(free)} ${esc(t("free_suffix"))})</span></div>` : `<div style="font-size:11.5px;color:var(--rose);">${esc(t("ds_unreachable"))}</div>`}
            </div>
          `;
        }).join("")}
      </div>
    </div>
  `;
  hostRow.innerHTML = (hostCards || `<div class="card"><div class="empty-state">${esc(t("no_hosts"))}</div></div>`) + dsCard;

  const tbodyV = document.getElementById("tbody-esxi-vms");
  tbodyV.innerHTML = vms.map(vm => {
    const isProt = Boolean((vm.vmProtectionJobUids && vm.vmProtectionJobUids.length) || vm.lastProtectedDate || protNames.has(String(vm.name || "").toLowerCase()));
    const disks = (vm.guestDisks || []).map(gd => {
      const pct = gd.capacityBytes > 0 ? Math.round(((gd.capacityBytes - gd.freeSpaceBytes) / gd.capacityBytes) * 100) : 0;
      const cls = pct >= 90 ? "err" : (pct >= 80 ? "warn" : "");
      return `<div class="bar-wrap" style="margin:2px 0;"><span class="mono" style="font-size:11px;min-width:26px;">${esc(gd.name)}</span><div class="bar-track"><div class="bar-fill ${cls}" style="width:${pct}%"></div></div><span class="mono" style="font-size:11px;">${t("pct_fmt")(pct)}</span></div>`;
    }).join("") || `<span style="color:var(--muted)">${esc(t("no_guest_tools"))}</span>`;
    const ips = (vm.guestIpAddresses || []).filter(ip => !ip.includes(":")).slice(0, 2).join(", ") || "-";
    return `
      <tr>
        <td><strong>${esc(vm.name)}</strong><div style="font-size:11px;color:var(--muted)">${esc(vm.guestDnsName || "")}</div></td>
        <td>${statusBadge(vm.powerState)}</td>
        <td class="mono">${vm.cpuCount} vCPU / ${(vm.memorySizeMb / 1024).toFixed(0)} GB</td>
        <td><div class="mono" style="font-size:11.5px;">${esc(ips)}</div><div style="font-size:11px;color:var(--muted)">${esc(vm.guestOs || "-")}</div></td>
        <td>${disks}</td>
        <td>${isProt ? `<span class="badge badge-ok"><i class="fa-solid fa-shield"></i> ${esc(t("vm_protected"))}</span>` : `<span class="badge badge-err"><i class="fa-solid fa-shield-xmark"></i> ${esc(t("vm_unprotected"))}</span>`}</td>
      </tr>
    `;
  }).join("") || `<tr><td colspan="6" class="empty-state">${esc(t("no_esxi_vms"))}</td></tr>`;
}

function renderSensors() {
  if (!globalData || !globalData.raw || !globalData.raw.vone) return;
  const all = globalData.raw.vone.vsphere_sensors || [];
  const filtered = all.filter(s => {
    if (sensorFilter === "all") return true;
    return String(s.type || "").toLowerCase().includes(sensorFilter.toLowerCase());
  });
  const grid = document.getElementById("sensor-grid");
  grid.innerHTML = filtered.map(s => {
    const ok = ["healthy", "ok", "normal", "unknown"].includes(String(s.state || "").toLowerCase());
    const readingText = s.reading || translateStatus(s.state);
    return `
      <div class="sensor-item ${ok ? '' : 'issue'}">
        <div class="sensor-name">${esc(s.name)}</div>
        <div class="sensor-meta">
          <span>${esc(translateSensorType(s.type))}</span>
          <span class="${ok ? 'text-emerald' : 'text-rose'}">${esc(readingText)}</span>
        </div>
      </div>
    `;
  }).join("") || `<div class="empty-state">${esc(t("no_sensors"))}</div>`;
}

function renderAlarms() {
  if (!globalData || !globalData.raw || !globalData.raw.vone) return;
  const all = globalData.raw.vone.alarms || [];
  const list = all.filter(a => {
    const st = String(a.status || "").toLowerCase();
    if (alarmFilter === "active" && st === "resolved") return false;
    if (alarmFilter === "resolved" && st !== "resolved") return false;
    return true;
  });
  const tbody = document.getElementById("tbody-alarms");
  tbody.innerHTML = list.map(a => {
    const src = a.alarmSource || {};
    const rep = a.repeatCount || 1;
    return `
      <tr>
        <td>${statusBadge(a.status)}</td>
        <td><strong>${esc(a.name)}</strong></td>
        <td>${esc(src.objectName || "-")} <span style="color:var(--muted);font-size:11px;">(${esc(src.objectType || "")})</span></td>
        <td><span class="badge ${rep >= 3 ? 'badge-warn' : 'badge-muted'}">${rep}x</span></td>
        <td class="mono">${fmtDate(a.triggeredTime)}</td>
        <td style="color:var(--muted);max-width:360px;">${esc(a.description || "-")}</td>
      </tr>
    `;
  }).join("") || `<tr><td colspan="6" class="empty-state">${esc(t("no_alarms"))}</td></tr>`;
}

// ---------------------------------------------------------------------------
// Interactive AI Copilot
// ---------------------------------------------------------------------------
function formatAiMarkdown(text) {
  return esc(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em style='color:var(--emerald)'>$1</em>")
    .replace(/`(.+?)`/g, "<code class='mono' style='background:rgba(148,163,184,0.12);padding:1px 5px;border-radius:4px;'>$1</code>");
}

function appendChat(role, html) {
  const stream = document.getElementById("chat-stream");
  const icon = role === "user" ? "fa-user" : "fa-brain";
  const div = document.createElement("div");
  div.className = `chat-msg ${role}`;
  div.innerHTML = `<div class="chat-avatar"><i class="fa-solid ${icon}"></i></div><div class="chat-bubble">${html}</div>`;
  stream.appendChild(div);
  stream.scrollTop = stream.scrollHeight;
}

const chatHistory = [];

async function askCopilot(question) {
  if (!question.trim()) return;
  appendChat("user", esc(question));
  try {
    const res = await fetch("/api/ai/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, lang: currentLang, history: chatHistory.slice(-6) })
    });
    const data = await res.json();
    const ans = data.answer || t("no_answer");
    chatHistory.push({ role: "user", text: question }, { role: "ai", text: ans });
    if (chatHistory.length > 20) chatHistory.splice(0, chatHistory.length - 20);
    appendChat("ai", formatAiMarkdown(ans));
  } catch (err) {
    appendChat("ai", `${t("err_prefix")}${esc(err.message)}`);
  }
}

document.getElementById("chat-form").addEventListener("submit", e => {
  e.preventDefault();
  const inp = document.getElementById("chat-input");
  const q = inp.value.trim();
  if (!q) return;
  inp.value = "";
  askCopilot(q);
});

document.querySelectorAll(".prompt-chip").forEach(btn => {
  btn.addEventListener("click", () => {
    const q = currentLang === "en" ? (btn.dataset.qEn || btn.dataset.qTr) : (btn.dataset.qTr || btn.dataset.qEn);
    if (q) askCopilot(q);
  });
});

// Initialize UI language and start polling
applyStaticI18n();
loadTelemetry();
setInterval(loadTelemetry, 45000);
