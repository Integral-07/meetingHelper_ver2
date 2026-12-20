import json, urllib.request
from django.utils import timezone

GEOLOCATION_ENDPOINT_URL = "https://ipinfo.io/{ip}/json"
GEOLOCATION_TIMEOUT_SECONDS = 3
UNKNOWN = "不明"

# Render等のプロキシ経由ではREMOTE_ADDRがプロキシのIPになるため、X-Forwarded-Forの先頭をクライアントIPとみなす
# ※X-Forwarded-Forはクライアントが偽装できるため、参考情報として扱うこと
def getClientIp(request):

    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()

    return request.META.get("REMOTE_ADDR", UNKNOWN)


# IPアドレスから地域を推定する(失敗しても送信処理を止めないよう、例外時は「不明」を返す)
def getRegion(ip):

    if ip == UNKNOWN:
        return UNKNOWN

    try:
        with urllib.request.urlopen(GEOLOCATION_ENDPOINT_URL.format(ip=ip), timeout=GEOLOCATION_TIMEOUT_SECONDS) as res:
            geo = json.loads(res.read().decode("utf-8"))
    except Exception as err:
        print(err)
        return UNKNOWN

    region = ", ".join(part for part in [geo.get("city"), geo.get("region"), geo.get("country")] if part)
    return region or UNKNOWN


# User-AgentからOSとブラウザを判定する(判定順に意味があるので、より特殊なものを先に置く)
OS_PATTERNS = [
    ("iPhone", "iPhone"),
    ("iPad", "iPad"),
    ("Android", "Android"),
    ("Windows", "Windows"),
    ("Macintosh", "Mac"),
    ("CrOS", "ChromeOS"),
    ("Linux", "Linux"),
]

BROWSER_PATTERNS = [
    ("Line/", "LINE内ブラウザ"),
    ("Instagram", "Instagram内ブラウザ"),
    ("Edg", "Edge"),
    ("OPR/", "Opera"),
    ("SamsungBrowser", "Samsung Internet"),
    ("CriOS", "Chrome"),
    ("FxiOS", "Firefox"),
    ("Firefox", "Firefox"),
    ("Chrome", "Chrome"),
    ("Safari", "Safari"),
]

def getBrowser(request):

    user_agent = request.META.get("HTTP_USER_AGENT", "")
    if not user_agent:
        return UNKNOWN

    os_name = next((name for pattern, name in OS_PATTERNS if pattern in user_agent), None)
    browser_name = next((name for pattern, name in BROWSER_PATTERNS if pattern in user_agent), None)

    # 判定できない場合(curl等のツールからのアクセス)は、User-Agentをそのまま返す
    if os_name is None and browser_name is None:
        return user_agent[:100]

    return f"{browser_name or '不明なブラウザ'} ({os_name or '不明なOS'})"


def getRequestedTime():

    return timezone.localtime().strftime("%Y/%m/%d %H:%M:%S")
