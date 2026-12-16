"""
Turkish (TR) Localization Catalog for Veeam ONE API payloads:
- Security & Best Practices (groups, rule names, recommendations)
- Veeam ONE Alarms (names, object types, descriptions)
Preserves original English payloads when lang == "en".
"""

import re
from typing import Dict, Any, Tuple

BP_GROUP_TR: Dict[str, str] = {
    "BackupInfrastructureSecurity": "Altyapı Güvenliği",
    "ProductConfiguration": "Ürün Yapılandırması",
    "General": "Genel",
    "Security": "Güvenlik",
    "Backup": "Yedekleme",
    "Infrastructure": "Altyapı",
    "Configuration": "Yapılandırma",
    "Storage": "Depolama",
    "Network": "Ağ",
    "Immutability": "Değiştirilemezlik",
    "Resilience": "Dayanıklılık",
}

# Exact mapping for Veeam v12/v13 Security & Best Practices (Linux VSA + Windows VBR)
BP_RULES_TR: Dict[str, Tuple[str, str]] = {
    "Address space layout randomization (ASLR) should be used": (
        "Adres alanı düzeni rastgeleleştirme (ASLR) kullanılmalıdır",
        "Ele geçirilme riskini azaltmak için program verileri bellekte rastgele konumlarda saklanmalıdır."
    ),
    "All backups should have at least one copy (the 3-2-1 backup rule)": (
        "Tüm yedeklerin en az bir kopyası bulunmalıdır (3-2-1 yedekleme kuralı)",
        "3-2-1 kuralına uymak için en az bir yedek kopyalama işi (Backup Copy Job) oluşturulmalı veya kopya/arşiv katmanına sahip Scale-Out Backup Repository eklenmelidir."
    ),
    "Audit binaries should be owned by root": (
        "Denetim (audit) ikili dosyalarının sahibi root olmalıdır",
        "Sistem performansını etkileyebilecek veya eksik olay kaydına yol açabilecek yetkisiz değişiklikleri önlemek için denetim dosyalarına erişim kısıtlanmalıdır."
    ),
    "Auditd should be enabled and configured to forward audit logs": (
        "Auditd etkinleştirilmeli ve denetim günlüklerini iletecek şekilde yapılandırılmalıdır",
        "Sistemin düzgün izlenebilmesi için Linux denetim sistemi (auditd) etkinleştirilmeli ve günlük iletimi (log forwarding) yapılandırılmalıdır."
    ),
    "Backup encryption passwords should follow length and complexity recommendations": (
        "Yedek şifreleme parolaları uzunluk ve karmaşıklık önerilerine uymalıdır",
        "Yetkisiz erişim olasılığını en aza indirmek için parolalar en az 12 karakter uzunluğunda olmalı; en az bir büyük harf, bir küçük harf, bir özel karakter ve bir rakam içermelidir."
    ),
    "Backup jobs to cloud repositories should use encryption": (
        "Bulut depolarına yapılan yedekleme işlerinde şifreleme kullanılmalıdır",
        "Bulut saldırı yüzeyini azaltmak için yedekleme işi düzeyinde şifreleme etkinleştirilmelidir."
    ),
    "Backup server should not be a part of the production domain": (
        "Yedekleme sunucusu üretim (production) etki alanının parçası olmamalıdır",
        "En güvenli altyapıyı kurmak için yedekleme sunucusu ve bileşenleri ayrı bir Active Directory ormanındaki yönetim etki alanına eklenmelidir. Küçük ve orta ölçekli ortamlarda ayrı bir çalışma grubuna (workgroup) yerleştirilebilir."
    ),
    "Compliance mode should be used for repositories with backup immutability enabled": (
        "Değiştirilemezlik etkin depolarda Uyumluluk (Compliance) modu kullanılmalıdır",
        "Değiştirilemezliği etkin nesne depolama (object storage) havuzları için Yönetişim (Governance) modu yerine daha güvenli olan Uyumluluk (Compliance) saklama modu kullanılmalıdır."
    ),
    "Configuration backup should be enabled and use encryption": (
        "Yapılandırma yedeği etkinleştirilmeli ve şifreleme kullanmalıdır",
        "Veri kaybı riskini azaltmak ve Veeam Backup & Replication yapılandırma veritabanını kolayca yönetmek için yapılandırma yedeği etkinleştirilmeli, hassas verileri korumak için şifreleme açılmalıdır."
    ),
    "Credentials and encryption passwords should be rotated at least annually": (
        "Kimlik bilgileri ve şifreleme parolaları en az yılda bir değiştirilmelidir",
        "Kimlik Bilgileri Yöneticisi, Bulut Kimlik Bilgileri Yöneticisi ve Parola Yöneticisi'ne eklenen tüm hesapların parolaları yılda en az bir kez yenilenmelidir."
    ),
    "Email notifications should be enabled": (
        "E-posta bildirimleri etkinleştirilmelidir",
        "Yedekleme işlerinin durumlarını anlık takip edebilmek için e-posta bildirimleri aktif edilmelidir."
    ),
    "Firewall should be enabled": (
        "Güvenlik duvarı (Firewall) etkin olmalıdır",
        "Windows için Gelişmiş Güvenlikli Microsoft Defender Güvenlik Duvarı, Linux için sistem güvenlik duvarı açık olmalı; gelen ve giden bağlantı kuralları güvenlik en iyi uygulamalarına göre yapılandırılmalıdır."
    ),
    "Hardened repositories should have the SSH Server disabled": (
        "Sertleştirilmiş (Hardened) depolarda SSH sunucusu devre dışı olmalıdır",
        "SSH bağlantısı yalnızca Veeam Data Mover kurulumu ve yükseltmesi için gereklidir. Sertleştirilmiş depo eklendikten sonra güvenlik amacıyla Linux sunucusundaki SSH hizmeti kapatılmalıdır."
    ),
    "Hardened repositories should not be hosted in virtual machines": (
        "Sertleştirilmiş (Hardened) depolar sanal makinelerde barındırılmamalıdır",
        "Saldırı yüzeyini küçültmek için sertleştirilmiş depo yerel diske sahip fiziksel bir sunucu üzerinde barındırılmalıdır."
    ),
    "Hardened repositories should not be used as backup proxy servers due to expanded attack surface": (
        "Sertleştirilmiş depolar, genişleyen saldırı yüzeyi nedeniyle yedekleme proxy sunucusu olarak kullanılmamalıdır",
        "VMware yedekleme proxy'si VMware VDDK bileşenlerini gerektirir. VDDK güvenlik açıkları üzerinden gelebilecek saldırıları önlemek için sertleştirilmiş depoya yalnızca tek bir rol atanmalıdır."
    ),
    "High Availability cluster should be configured for this backup server": (
        "Bu yedekleme sunucusu için Yüksek Erişilebilirlik (HA) kümesi yapılandırılmalıdır",
        "Kesintisiz çalışabilirlik sağlamak ve yedekleme sunucusu kesinti süresini en aza indirmek için iki yedekleme düğümü kümeleyerek Yüksek Erişilebilirlik (HA) etkinleştirilmelidir."
    ),
    "Host to proxy traffic encryption should be enabled for the Network transport mode": (
        "Ağ (Network) aktarım modu için sunucudan proxy'ye trafik şifrelemesi etkin olmalıdır",
        "VMware yedekleme proxy'si Ağ aktarım modunu kullanıyorsa, sanal makine verilerinin şifreli TLS bağlantısı üzerinden aktarılması önerilir."
    ),
    "Immutable or offline (air gapped) media should be used": (
        "Değiştirilemez (Immutable) veya çevrimdışı (air-gapped) medya kullanılmalıdır",
        "Yedek dosyalarını değiştirilmeye veya silinmeye karşı korumak için değiştirilemez depolar kullanılmalı, sanal depolamaya ek olarak çevrimdışı (air-gapped) medya bulundurulmalıdır."
    ),
    "Latest software updates should be installed": (
        "En güncel yazılım güncellemeleri yüklü olmalıdır",
        "Veeam Software Appliance bileşenleri düzenli olarak güncellenmelidir. Ana sürümler, toplu yamalar ve güvenlik güncellemeleri saldırı riskini azaltan kritik düzeltmeler içerir."
    ),
    "Linux servers should have password-based authentication disabled": (
        "Linux sunucularında parola tabanlı kimlik doğrulama devre dışı bırakılmalıdır",
        "Anahtar tabanlı SSH doğrulaması parola doğrulamasına göre çok daha güvenlidir ve ortadaki adam (MITM) saldırılarını önlemeye yardımcı olur."
    ),
    "MFA for the backup console should be enabled": (
        "Yedekleme konsolu için Çok Faktörlü Kimlik Doğrulama (MFA) etkinleştirilmelidir",
        "Kullanıcı hesaplarını ek doğrulama katmanıyla korumak için Veeam Backup & Replication konsolunda MFA etkinleştirilmelidir."
    ),
    "Network traffic encryption should be enabled in the backup network": (
        "Yedekleme ağında ağ trafiği şifrelemesi etkinleştirilmelidir",
        "Hassas verilerin yalnızca genel ağlarda değil özel ağlarda da güvenli iletilmesi için yedekleme ağında trafik şifrelemesi aktif edilmelidir."
    ),
    "OS should be configured to use TCP syncookies": (
        "İşletim sistemi TCP SYN çerezleri (syncookies) kullanacak şekilde yapılandırılmalıdır",
        "SYN flood hizmet reddi (DoS) saldırılarının etkisini azaltmak ve yarı açık bağlantı kuyruğu dolsa bile geçerli bağlantıları kabul etmek için SYN çerezleri etkinleştirilmelidir."
    ),
    "OS should be in FIPS mode": (
        "İşletim sistemi FIPS uyumlu modda çalışmalıdır",
        "Linux işletim sistemi kriptografik uyumluluk için FIPS uyumlu çalışma modunda çalıştırılmalıdır."
    ),
    "Password loss protection should be enabled": (
        "Parola kaybı koruması (Password Loss Protection) etkinleştirilmelidir",
        "Şifreli bir yedek veya teyp parolası kaybolduğunda verilerin şifresini çözebilmek için Veeam Backup Enterprise Manager üzerinde parola kaybı koruması etkinleştirilmelidir."
    ),
    "Password policy should be configured to enforce passwords length and complexity rules for local accounts": (
        "Yerel hesaplar için parola uzunluk ve karmaşıklık politikası zorunlu kılınmalıdır",
        "Linux yerel kimlik bilgileri en az 15 karakter uzunluğunda olmalı; en az bir büyük harf, bir küçük harf, bir rakam ve bir özel karakter içermelidir."
    ),
    "PostgreSQL server should be configured with recommended settings": (
        "PostgreSQL sunucusu önerilen ayarlarla yapılandırılmalıdır",
        "PostgreSQL veritabanı sunucusunun kararlı ve yüksek performanslı çalışması için önerilen çalışma zamanı ayarları uygulanmalıdır."
    ),
    "Reverse incremental backup mode is deprecated and should be avoided": (
        "Ters artımlı (Reverse Incremental) yedekleme modu kullanımdan kaldırılmıştır ve kaçınılmalıdır",
        "Ters artımlı yedekleme yöntemi diğer yöntemlere kıyasla depolama üzerinde en ağır G/Ç (I/O) yükünü oluşturduğu için kullanılmamalıdır."
    ),
    "Saved credentials should follow password length and complexity recommendations": (
        "Kayıtlı kimlik bilgileri parola uzunluk ve karmaşıklık önerilerine uymalıdır",
        "Yetkisiz erişim riskini azaltmak için kayıtlı parolalar en az 12 karakter uzunluğunda olmalı; büyük harf, küçük harf, rakam ve özel karakter içermelidir."
    ),
    "Secure Boot should be enabled": (
        "Güvenli Önyükleme (Secure Boot) etkinleştirilmelidir",
        "Rootkit yazılımlarının sistemi ele geçirme riskini azaltmak için Veeam Backup & Replication yüklü makinede UEFI Secure Boot etkin olmalıdır."
    ),
    "Services with known security issues should be disabled": (
        "Bilinen güvenlik açığı bulunan hizmetler devre dışı bırakılmalıdır",
        "Çok sayıda bilinen güvenlik açığına sahip olan rlogin, telnetd ve rsh-server servisleri devre dışı bırakılmalıdır."
    ),
    "SMBv1 protocol should be disabled": (
        "SMBv1 protokolü devre dışı bırakılmalıdır",
        "Uzaktan kod yürütme dahil ciddi güvenlik açıkları barındıran eski SMB 1.0 ağ protokolü devre dışı bırakılmalıdır."
    ),
    "SMBv3 signing and encryption should be enabled": (
        "SMBv3 imzalama ve şifreleme etkinleştirilmelidir",
        "Yedekleme altyapısında SMB paylaşımları kullanılıyorsa, NTLMv2 aktarım (relay) saldırılarını önlemek için SMB imzalama ve şifreleme açılmalıdır."
    ),
    "System should use a security module": (
        "Sistem bir güvenlik modülü (SELinux) kullanmalıdır",
        "Sistem bütünlüğünü korumak ve ele geçirilme riskini azaltmak için Security-Enhanced Linux (SELinux) modülü etkinleştirilmelidir."
    ),
    "The configuration backup must not be stored on the backup server": (
        "Yapılandırma yedeği yedekleme sunucusu üzerinde saklanmamalıdır",
        "Arıza durumunda yapılandırmayı kurtarabilmek için yapılandırma yedeği yedekleme sunucusu veya varsayılan depo dışında ayrı bir konumda saklanmalıdır."
    ),
    "Unknown Linux servers should not be trusted automatically": (
        "Bilinmeyen Linux sunucularına otomatik olarak güvenilmemelidir",
        "Güvenilmeyen Linux sanal makineleri ve sunucularının yedekleme sunucusuna yalnızca manuel SSH parmak izi doğrulamasıyla bağlanmasına izin verilmelidir."
    ),
    "World-writable directories should not be executable": (
        "Herkes tarafından yazılabilir (world-writable) dizinler çalıştırılabilir olmamalıdır",
        "Sistemdeki herhangi bir kullanıcı tarafından değiştirilebilen dizinler kötü amaçlı kişilere açık olduğundan çalıştırma yetkisi kaldırılmalıdır."
    ),
    # Common Windows VBR Best Practices (for portability to other organizations)
    "Windows firewall should be enabled": (
        "Windows Güvenlik Duvarı etkin olmalıdır",
        "Gelişmiş Güvenlikli Microsoft Defender Güvenlik Duvarı açık olmalı ve yalnızca gerekli portlara izin verilmelidir."
    ),
    "Remote Desktop Services should be disabled": (
        "Uzak Masaüstü Hizmetleri (RDP) devre dışı bırakılmalıdır",
        "Saldırı yüzeyini küçültmek için yedekleme sunucusunda Uzak Masaüstü (RDP) erişimi kapatılmalı veya sıkı şekilde kısıtlanmalıdır."
    ),
    "WDigest credentials caching should be disabled": (
        "WDigest kimlik bilgisi önbellekleme devre dışı bırakılmalıdır",
        "Parolaların bellekte düz metin (cleartext) olarak tutulmasını önlemek için WDigest önbelleklemesi kapatılmalıdır."
    ),
    "NetBIOS protocol should be disabled on all network interfaces": (
        "Tüm ağ arayüzlerinde NetBIOS protokolü devre dışı bırakılmalıdır",
        "Kimlik bilgisi yakalama ve ağ zehirleme saldırılarını önlemek için NetBIOS kapatılmalıdır."
    ),
    "LLMNR protocol should be disabled": (
        "LLMNR protokolü devre dışı bırakılmalıdır",
        "Ağ içi kimlik bilgisi ele geçirme saldırılarını önlemek için LLMNR protokolü devre dışı bırakılmalıdır."
    ),
    "TLS 1.2 should be enabled": (
        "TLS 1.2 protokolü etkinleştirilmelidir",
        "Güvenli şifreli iletişim için TLS 1.2 etkinleştirilmeli, eski SSL/TLS sürümleri kapatılmalıdır."
    ),
    "WinRM service should be disabled": (
        "WinRM hizmeti devre dışı bırakılmalıdır",
        "Gerekli değilse uzaktan yönetim saldırı yüzeyini azaltmak için Windows Remote Management (WinRM) kapatılmalıdır."
    ),
    "Remote registry service should be disabled": (
        "Uzak Kayıt Defteri (Remote Registry) hizmeti devre dışı bırakılmalıdır",
        "Kayıt defterine uzaktan yetkisiz erişimi engellemek için Remote Registry servisi kapatılmalıdır."
    ),
    "Local Security Authority (LSA) protection should be enabled": (
        "Yerel Güvenlik Yetkilisi (LSA) koruması etkinleştirilmelidir",
        "Kimlik bilgisi hırsızlığı araçlarının LSASS belleğini okumasını engellemek için LSA koruması açılmalıdır."
    ),
}

# Lowercase lookup map for case-insensitive matching
BP_RULES_TR_LOWER: Dict[str, Tuple[str, str]] = {
    k.lower(): v for k, v in BP_RULES_TR.items()
}

ALARM_NAME_TR: Dict[str, str] = {
    "Host hardware status": "Sunucu Donanım Durumu",
    "Host NIC link status": "Sunucu Ağ Kartı (NIC) Bağlantı Durumu",
    "Guest disk space": "Misafir Disk Alanı",
    "Datastore write latency": "Veri Deposu Yazma Gecikmesi",
    "Datastore read latency": "Veri Deposu Okuma Gecikmesi",
    "Object properties data collection failure": "Nesne Verisi Toplama Hatası",
    "Bad Host username logon attempt": "Hatalı Sunucu Oturum Açma Denemesi",
    "VM total disk latency": "VM Toplam Disk Gecikmesi",
    "Veeam malware detection activity state": "Veeam Zararlı Yazılım Tespit Durumu",
    "Backup Server Failed Logon Attempt": "Yedekleme Sunucusu Başarısız Oturum Denemesi",
    "Backup server security & compliance state": "Yedekleme Sunucusu Güvenlik & Uyumluluk Durumu",
    "Backup job state": "Yedekleme İşi Durumu",
    "Host connection failure": "Sunucu Bağlantı Hatası",
    "Datastore free space": "Veri Deposu Boş Alanı",
    "Repository free space": "Yedekleme Deposu Boş Alanı",
    "Host CPU usage": "Sunucu CPU Kullanımı",
    "Host memory usage": "Sunucu Bellek Kullanımı",
    "VM CPU usage": "VM CPU Kullanımı",
    "VM memory usage": "VM Bellek Kullanımı",
    "Suspicious incremental backup size": "Şüpheli Artımlı Yedek Boyutu",
    "Possible ransomware activity": "Olası Fidye Yazılımı Aktivitesi",
}
ALARM_NAME_TR_LOWER: Dict[str, str] = {k.lower(): v for k, v in ALARM_NAME_TR.items()}

OBJECT_TYPE_TR: Dict[str, str] = {
    "VSphereHost": "vSphere Sunucu",
    "VSphereVm": "vSphere VM",
    "VSphereDatastore": "vSphere Veri Deposu",
    "VirtualInfrastructure": "Sanal Altyapı",
    "VbrBackupServer": "VBR Sunucu",
    "VbrRepository": "Yedekleme Deposu",
    "VbrProxy": "VBR Proxy",
    "VbrJob": "Yedekleme İşi",
    "HyperVHost": "Hyper-V Sunucu",
    "HyperVVm": "Hyper-V VM",
}


def clean_html_breaks(text: str) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"<br\s*/?>", " • ", str(text), flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip()


def translate_bp_rule(name: str, rec: str) -> Tuple[str, str]:
    hit = BP_RULES_TR_LOWER.get(str(name or "").strip().lower())
    if hit:
        return hit
    return name, rec


def translate_alarm_desc_tr(desc: str) -> str:
    raw = clean_html_breaks(desc)
    low = raw.lower()
    if low == "alarm has been disabled":
        return "Alarm devre dışı bırakıldı"
    if low == "all metrics are back to normal":
        return "Tüm metrikler normale döndü"
    if low == "inline entropy analysis was disabled":
        return "Satır içi entropi (zararlı yazılım) analizi devre dışı bırakıldı"

    m_res = re.match(r"^Resolved by user\s+(.+)$", raw, flags=re.IGNORECASE)
    if m_res:
        return f"{m_res.group(1)} kullanıcısı tarafından çözümlendi"

    m_bp = re.match(r'^Best practice "(.+?)" has (.+?) status$', raw, flags=re.IGNORECASE)
    if m_bp:
        rule_en = m_bp.group(1)
        st_en = m_bp.group(2).strip().lower()
        rule_tr, _ = translate_bp_rule(rule_en, "")
        st_map = {
            "not implemented": "Uygulanmadı",
            "failed": "Başarısız",
            "warning": "Uyarı",
            "passed": "Geçti",
            "unable to check": "Kontrol Edilemedi",
        }
        st_tr = st_map.get(st_en, m_bp.group(2))
        return f'En iyi uygulama "{rule_tr}" için durum: {st_tr}'

    if "fired by event:" in low:
        out = raw
        out = re.sub(r"Fired by event:", "Tetikleyen olay:", out, flags=re.IGNORECASE)
        out = re.sub(r"Event description:", "Olay açıklaması:", out, flags=re.IGNORECASE)
        out = re.sub(r"Cannot login\s+", "Oturum açılamadı: ", out, flags=re.IGNORECASE)
        out = re.sub(r"Initiated by:", "Başlatan:", out, flags=re.IGNORECASE)
        return out

    return raw


def localize_vone_data(vone: Dict[str, Any], lang: str = "tr") -> Dict[str, Any]:
    """
    Returns a shallow-localized copy of Veeam ONE telemetry without mutating cached raw data.
    - When lang == 'en', cleans HTML <br> tags in alarm descriptions and keeps English intact.
    - When lang == 'tr', translates Best Practices (group, name, recommendation) and Alarms.
    """
    if not vone:
        return {}
    en = (lang == "en")
    out = dict(vone)

    # Best practices
    bps = vone.get("best_practices") or []
    if en:
        out["best_practices"] = bps
    else:
        loc_bps = []
        for b in bps:
            nb = dict(b)
            grp = str(b.get("group") or "General")
            nb["group"] = BP_GROUP_TR.get(grp, grp)
            n_tr, r_tr = translate_bp_rule(b.get("bestPracticeName", ""), b.get("recommendation", ""))
            nb["bestPracticeName"] = n_tr
            nb["recommendation"] = r_tr
            loc_bps.append(nb)
        out["best_practices"] = loc_bps

    # Alarms
    alarms = vone.get("alarms") or []
    loc_alarms = []
    for a in alarms:
        na = dict(a)
        if en:
            na["description"] = clean_html_breaks(a.get("description", ""))
        else:
            aname = str(a.get("name") or "")
            na["name"] = ALARM_NAME_TR_LOWER.get(aname.lower(), aname)
            na["description"] = translate_alarm_desc_tr(a.get("description", ""))
            src = a.get("alarmSource")
            if isinstance(src, dict):
                nsrc = dict(src)
                ot = str(src.get("objectType") or "")
                nsrc["objectType"] = OBJECT_TYPE_TR.get(ot, ot)
                na["alarmSource"] = nsrc
        loc_alarms.append(na)
    out["alarms"] = loc_alarms

    return out
