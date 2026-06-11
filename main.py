import pygame
import math
import random
import json
import os
import sys
import struct

HARITA_BOYUTU = 2500
VARSAYILAN_AYARLAR = {"muzik_sesi": 0.15, "efekt_sesi": 0.45, "fps_limiti": 60}

durum = {}
gorseller = {}
ayarlar = {}

aktif_muzik = None
duraklama_muzigi = None
yazi_buyuk = None
yazi_orta = None
yazi_kucuk = None

def kayit_klasoru():
    """Belgeler/SonViraj klasörünü döndürür; yoksa oluşturmaya çalışır."""
    yol = os.path.join(os.path.expanduser("~"), "Documents", "SonViraj")
    try:
        os.makedirs(yol, exist_ok=True)
    except OSError:
        yol = "."
    return yol

def kayit_yolu(dosya_adi):
    return os.path.join(kayit_klasoru(), dosya_adi)

def ayarlari_yukle():
    global ayarlar
    yol = kayit_yolu("settings.json")
    try:
        with open(yol, "r") as f:
            veri = json.load(f)
        ayarlar = {
            "muzik_sesi":  veri.get("music_volume", 0.15),
            "efekt_sesi":  veri.get("sfx_volume",   0.45),
            "fps_limiti":  veri.get("fps_limit",     60),
        }
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        ayarlar = dict(VARSAYILAN_AYARLAR)

def ayarlari_kaydet():
    yol = kayit_yolu("settings.json")
    try:
        with open(yol, "w") as f:
            json.dump({
                "music_volume": ayarlar["muzik_sesi"],
                "sfx_volume":   ayarlar["efekt_sesi"],
                "fps_limit":    ayarlar["fps_limiti"],
            }, f)
    except OSError:
        pass

def en_yuksek_skoru_yukle():
    yol = kayit_yolu("high_score.json")
    try:
        with open(yol, "r") as f:
            return json.load(f).get("high_score", 0)
    except (FileNotFoundError, json.JSONDecodeError):
        return 0

def en_yuksek_skoru_kaydet(skor):
    yol = kayit_yolu("high_score.json")
    try:
        with open(yol, "w") as f:
            json.dump({"high_score": skor}, f)
    except OSError:
        pass

def ses_seviyelerini_guncelle():
    try:
        pygame.mixer.music.set_volume(ayarlar["muzik_sesi"])
        if duraklama_muzigi:
            duraklama_muzigi.set_volume(ayarlar["muzik_sesi"])
    except pygame.error:
        pass

    for ses in durum.get("sesler", {}).values():
        if ses:
            ses.set_volume(ayarlar["efekt_sesi"])

def ses_cal(ad):
    ses = durum.get("sesler", {}).get(ad)
    if ses:
        ses.play()

def muzik_cal(dosya_yolu):
    global aktif_muzik
    if not os.path.isfile(dosya_yolu):
        return
    if aktif_muzik == dosya_yolu:
        return
    try:
        pygame.mixer.music.load(dosya_yolu)
        pygame.mixer.music.set_volume(ayarlar["muzik_sesi"])
        pygame.mixer.music.play(-1)
        aktif_muzik = dosya_yolu
    except pygame.error:
        pass

def oyunu_sifirla():
    global durum
    eski_sesler = durum.get("sesler", {k: None for k in ["ates", "q_yetenek", "e_yetenek", "depar", "hasar"]})

    durum = {
        "durum":          "GIRIS",
        "oyuncu": {
            "x": 1250.0, "y": 1250.0,
            "can": 100.0, "max_can": 100.0,
            "hiz": 320.0, "aci": 0.0,
            "ates_bekleme": 0.0,
            "hareket_durumu": "bekliyor",
            "kare_indeksi": 0,
            "kare_bekleme": 0.0,
            "depar_aktif": False,
            "enerji": 100.0, "max_enerji": 100.0,
            "hasarsizlik": 0.0,
        },
        "q_bekleme":     0.0,
        "e_bekleme":     0.0,
        "patron":        None,
        "dusmanlar":     [],
        "mermiler":      [],
        "parcaciklar":   [],
        "dalga":         1,
        "dalga_spawn":   0,
        "dalga_oldurulen": 0,
        "dalga_hedef":   15,
        "dalga_bekleme": 2.0,
        "oldurulen":     0,
        "skor":          0,
        "bolum":         1,
        "en_yuksek":     en_yuksek_skoru_yukle(),
        "kamera":        {"x": 0.0, "y": 0.0},
        "sarsinti":      {"guc": 0.0, "sure": 0.0},
        "tuslar":        [],
        "butonlar":      [],
        "ayar_kaydiricilar": [],
        "ayar_butonlari":    [],
        "suruklenen":        None,
        "patron_arenasi":    None,
        "opel":              None,
        "opel_sayaci":       0.0,
        "diken_bekleme":     0.0,
        "ayarlar_acik":      False,
        "sesler":            eski_sesler,
        "bildirim_yazi":     "",
        "bildirim_sure":     0.0,
        "hasar_sure":        0.0,
    }
    bolum_bildirimini_goster()

def bolum_bildirimini_goster():
    mesajlar = [
        "KALICI ÖZELLİK: HIZLI ATEŞ!",
        "KALICI ÖZELLİKLER: HIZLI ATEŞ + ÇİFT HASAR!",
        "KALICI ÖZELLİKLER: HIZLI ATEŞ + ÇİFT HASAR + ÇOKLU ATIŞ!",
    ]
    indeks = min(durum["bolum"] - 1, 2)
    durum["bildirim_yazi"] = mesajlar[indeks]
    durum["bildirim_sure"] = 3.5

def arena_aktif_mi():
    return durum["patron_arenasi"] is not None and (durum["patron"] is not None or durum["durum"] == "OPEL_ETKINLIGI")

def arena_icerisinde_sinirla(x, y, yaricap):
    arena = durum["patron_arenasi"]
    if not arena:
        return x, y
    guvenli_sinir = max(40.0, arena["yaricap"] - arena["diken_genisligi"] - yaricap)
    dx = x - arena["cx"]
    dy = y - arena["cy"]
    uzaklik = math.hypot(dx, dy)
    if uzaklik > guvenli_sinir and uzaklik > 0:
        x = arena["cx"] + (dx / uzaklik) * guvenli_sinir
        y = arena["cy"] + (dy / uzaklik) * guvenli_sinir
    return x, y

def diken_listesi_olustur(cx, cy, yaricap, genislik):
    dikenler = []
    adet = max(40, int(yaricap / 8))
    halka_yaricap = (yaricap - genislik) + genislik * 0.45

    for i in range(adet):
        aci = i * (2 * math.pi / adet) + random.uniform(-0.03, 0.03)
        dikenler.append({
            "x":         cx + math.cos(aci) * halka_yaricap,
            "y":         cy + math.sin(aci) * halka_yaricap,
            "aci":       aci + math.pi,
            "isabet_r":  26,
            "dal_sayisi": random.randint(7, 10),
        })
    return dikenler

def diken_hasarini_isle(dt):
    arena = durum["patron_arenasi"]
    if not arena or not arena_aktif_mi():
        return

    oyuncu = durum["oyuncu"]
    temas = (
        math.hypot(oyuncu["x"] - arena["cx"], oyuncu["y"] - arena["cy"]) + 16
        >= (arena["yaricap"] - arena["diken_genisligi"]) - 4
    )

    if not temas:
        for diken in arena["dikenler"]:
            if math.hypot(oyuncu["x"] - diken["x"], oyuncu["y"] - diken["y"]) < 16 + diken["isabet_r"]:
                temas = True
                break

    if temas:
        durum["diken_bekleme"] -= dt
        if durum["diken_bekleme"] <= 0:
            durum["diken_bekleme"] = 0.35
            oyuncu_hasar_al(15)

def patron_arenasini_kur(yaricap=520.0):
    oyuncu = durum["oyuncu"]
    cx = max(yaricap, min(HARITA_BOYUTU - yaricap, oyuncu["x"]))
    cy = max(yaricap, min(HARITA_BOYUTU - yaricap, oyuncu["y"]))
    durum["patron_arenasi"] = {
        "cx":              cx,
        "cy":              cy,
        "yaricap":         yaricap,
        "diken_genisligi": 32,
        "dikenler":        diken_listesi_olustur(cx, cy, yaricap, 32),
    }
    oyuncu["x"], oyuncu["y"] = arena_icerisinde_sinirla(oyuncu["x"], oyuncu["y"], 16)

def parcacik_olustur(x, y, renk, adet=10, hiz_araligi=(50, 150), boyut_araligi=(2, 5), omur_araligi=(0.2, 0.5)):
    for _ in range(adet):
        aci  = random.uniform(0, 2 * math.pi)
        hiz  = random.uniform(*hiz_araligi)
        omur = random.uniform(*omur_araligi)
        durum["parcaciklar"].append({
            "x":       x,
            "y":       y,
            "vx":      math.cos(aci) * hiz,
            "vy":      math.sin(aci) * hiz,
            "renk":    renk,
            "boyut":   random.uniform(*boyut_araligi),
            "omur":    omur,
            "max_omur": omur,
        })

def sarsinti_uygula(guc, sure):
    if guc > durum["sarsinti"]["guc"] or durum["sarsinti"]["sure"] <= 0:
        durum["sarsinti"]["guc"] = guc
        durum["sarsinti"]["sure"] = sure

def dusman_olustur(tip):
    oyuncu = durum["oyuncu"]
    aci = random.uniform(0, 2 * math.pi)

    if arena_aktif_mi():
        arena = durum["patron_arenasi"]
        ex, ey = arena_icerisinde_sinirla(
            arena["cx"] + math.cos(aci) * random.uniform(80, arena["yaricap"] * 0.75),
            arena["cy"] + math.sin(aci) * random.uniform(80, arena["yaricap"] * 0.75),
            16,
        )
    else:
        ex = max(0.0, min(float(HARITA_BOYUTU), oyuncu["x"] + math.cos(aci) * random.uniform(600, 750)))
        ey = max(0.0, min(float(HARITA_BOYUTU), oyuncu["y"] + math.sin(aci) * random.uniform(600, 750)))

    istatistikler = {
        "normal": (3,   110.0, 16,  8),
        "hizli":  (2,   190.0, 12,  6),
        "tank":   (8,    65.0, 24, 14),
    }
    can, hiz, r, hasar = istatistikler.get(tip, (3, 110.0, 16, 8))

    if durum["bolum"] == 1:
        carpan = 1.0
    elif durum["bolum"] == 2:
        carpan = 1.3
    else:
        carpan = 1.5
    can   = max(1, int(can * carpan * 1.10))
    hasar = max(1, int(hasar * carpan))

    durum["dusmanlar"].append({
        "x":              ex,
        "y":              ey,
        "can":            can,
        "max_can":        can,
        "hiz":            hiz,
        "tip":            tip,
        "yaricap":        r,
        "kare_indeksi":   0,
        "kare_bekleme":   0.0,
        "aci":            0.0,
        "parlama_suresi": 0.0,
        "temas_hasari":   hasar,
    })

def patron_olustur():
    patron_arenasini_kur()
    arena = durum["patron_arenasi"]
    aci = random.uniform(0, 2 * math.pi)
    bx, by = arena_icerisinde_sinirla(
        arena["cx"] + math.cos(aci) * arena["yaricap"] * 0.5,
        arena["cy"] + math.sin(aci) * arena["yaricap"] * 0.5,
        45,
    )
    can = (120.0 + (durum["bolum"] - 1) * 100.0) * 1.15
    durum["patron"] = {
        "x":              bx,
        "y":              by,
        "can":            can,
        "max_can":        can,
        "hiz":            85.0,
        "bekleme":        0.0,
        "yaricap":        45,
        "aci":            0.0,
        "kare_indeksi":   0,
        "kare_bekleme":   0.0,
        "parlama_suresi": 0.0,
    }
    durum["dusmanlar"] = []
    durum["mermiler"]  = []
    sarsinti_uygula(15.0, 0.8)
    parcacik_olustur(bx, by, (230, 20, 120), 40, (100, 300), (4, 8), (0.5, 0.8))

def dusman_oldu(dusman):
    if dusman.get("olum_islendi"):
        return
    dusman["olum_islendi"] = True
    durum["oldurulen"]       += 1
    durum["dalga_oldurulen"] += 1
    puan = {"normal": 100, "hizli": 180, "tank": 250}.get(dusman["tip"], 100)
    durum["skor"] += puan
    parcacik_olustur(dusman["x"], dusman["y"], (50, 220, 90), 12, (60, 180), (3, 6))

def oyuncu_hasar_al(miktar):
    oyuncu = durum["oyuncu"]
    if oyuncu["hasarsizlik"] > 0:
        return

    ses_cal("hasar")
    oyuncu["can"] -= miktar
    oyuncu["hasarsizlik"] = 0.6
    durum["hasar_sure"]   = 0.4
    sarsinti_uygula(10.0, 0.25)
    parcacik_olustur(oyuncu["x"], oyuncu["y"], (230, 50, 50), 15, (80, 200), (3, 6))

    if oyuncu["can"] <= 0:
        oyuncu["can"]  = 0
        durum["durum"] = "YENILGI_OPEL" if durum.get("durum") == "OPEL_ETKINLIGI" else "YENILGI"
        durum["sarsinti"] = {"guc": 0.0, "sure": 0.0}
        if durum["skor"] > durum["en_yuksek"]:
            durum["en_yuksek"] = durum["skor"]
            en_yuksek_skoru_kaydet(durum["en_yuksek"])

def mermi_atesle(x, y, aci):
    hasar = 2 if durum["bolum"] >= 2 else 1
    durum["mermiler"].append({
        "x": x, "y": y,
        "vx": math.cos(aci) * 600.0,
        "vy": math.sin(aci) * 600.0,
        "hasar":   hasar,
        "yaricap": 6,
        "tip":     "mermi",
        "aktif":   True,
    })

def q_yetenek_atesle(x, y, aci):
    ses_cal("q_yetenek")
    hasar = 20 if durum["bolum"] >= 2 else 10
    durum["mermiler"].append({
        "x": x, "y": y,
        "vx": math.cos(aci) * 880.0,
        "vy": math.sin(aci) * 880.0,
        "hasar":   hasar,
        "yaricap": 30,
        "tip":     "guclu_ates",
        "aktif":   True,
    })
    parcacik_olustur(
        x + math.cos(aci) * 15,
        y + math.sin(aci) * 15,
        (255, 255, 255), 20, (80, 200), (4, 8),
    )
    sarsinti_uygula(8.0, 0.25)

def e_yetenek_atesle(x, y):
    ses_cal("e_yetenek")
    hasar = (16 if durum["bolum"] >= 2 else 8) * 0.95
    durum["mermiler"].append({
        "x": x, "y": y,
        "vx": 0.0, "vy": 0.0,
        "hasar":    hasar,
        "yaricap":  35,
        "tip":      "nova_patlamasi",
        "aktif":    True,
        "omur":     0.9,
        "max_omur": 0.9,
        "ilk_r":    35,
        "son_r":    260,
        "delme_cd": {},
    })
    for i in range(12):
        aci = i * (2 * math.pi / 12)
        durum["mermiler"].append({
            "x": x, "y": y,
            "vx": math.cos(aci) * 600.0,
            "vy": math.sin(aci) * 600.0,
            "hasar":   hasar // 2,
            "yaricap": 6,
            "tip":     "mermi",
            "aktif":   True,
        })
    parcacik_olustur(x, y, (255, 255, 255), 35, (60, 200), (4, 8))
    sarsinti_uygula(12.0, 0.4)

def patron_mermisi_atesle(x, y, aci):
    hasar = 10 + (durum["bolum"] - 1) * 4
    durum["mermiler"].append({
        "x": x, "y": y,
        "vx": math.cos(aci) * 360.0,
        "vy": math.sin(aci) * 360.0,
        "hasar":   hasar,
        "yaricap": 8,
        "tip":     "patron_mermisi",
        "aktif":   True,
    })

def carpismalari_isle(dt):
    oyuncu  = durum["oyuncu"]
    patron  = durum["patron"]
    dusmanlar = durum["dusmanlar"]

    for i in range(len(dusmanlar)):
        for j in range(i + 1, len(dusmanlar)):
            d1, d2 = dusmanlar[i], dusmanlar[j]
            dx = d2["x"] - d1["x"]
            dy = d2["y"] - d1["y"]
            mesafe = math.hypot(dx, dy)
            sinir   = d1["yaricap"] + d2["yaricap"]
            if 0 < mesafe < sinir:
                oran  = (sinir - mesafe) * 0.5 / mesafe
                d1["x"] -= dx * oran
                d1["y"] -= dy * oran
                d2["x"] += dx * oran
                d2["y"] += dy * oran

    for dusman in dusmanlar:
        dx = oyuncu["x"] - dusman["x"]
        dy = oyuncu["y"] - dusman["y"]
        mesafe = math.hypot(dx, dy)
        sinir   = 16 + dusman["yaricap"]
        if 0 < mesafe < sinir:
            itme = sinir - mesafe
            nx, ny = dx / mesafe, dy / mesafe
            oyuncu["x"]  += nx * itme * 0.2
            oyuncu["y"]  += ny * itme * 0.2
            dusman["x"]  -= nx * itme * 0.8
            dusman["y"]  -= ny * itme * 0.8

    for mermi in durum["mermiler"]:
        if not mermi["aktif"]:
            continue

        if mermi["tip"] == "patron_mermisi":
            if math.hypot(oyuncu["x"] - mermi["x"], oyuncu["y"] - mermi["y"]) < 16 + mermi["yaricap"]:
                mermi["aktif"] = False
                oyuncu_hasar_al(mermi["hasar"])
            continue

        if mermi["tip"] == "nova_patlamasi":
            for anahtar in list(mermi["delme_cd"]):
                mermi["delme_cd"][anahtar] -= dt
                if mermi["delme_cd"][anahtar] <= 0:
                    del mermi["delme_cd"][anahtar]

            for dusman in dusmanlar:
                if dusman["can"] > 0 and math.hypot(dusman["x"] - mermi["x"], dusman["y"] - mermi["y"]) < mermi["yaricap"] + dusman["yaricap"]:
                    kd = id(dusman)
                    if kd not in mermi["delme_cd"]:
                        dusman["can"] -= mermi["hasar"]
                        dusman["parlama_suresi"] = 0.1
                        mermi["delme_cd"][kd] = 0.22
                        if dusman["can"] <= 0:
                            dusman_oldu(dusman)

            if patron and math.hypot(patron["x"] - mermi["x"], patron["y"] - mermi["y"]) < mermi["yaricap"] + patron["yaricap"]:
                kd = id(patron)
                if kd not in mermi["delme_cd"]:
                    patron["can"] -= mermi["hasar"]
                    patron["parlama_suresi"] = 0.12
                    mermi["delme_cd"][kd] = 0.22
                    sarsinti_uygula(4.0, 0.1)
            continue

        for dusman in dusmanlar:
            if dusman["can"] > 0 and math.hypot(dusman["x"] - mermi["x"], dusman["y"] - mermi["y"]) < dusman["yaricap"] + mermi["yaricap"]:
                mermi["aktif"] = False
                dusman["can"] -= mermi["hasar"]
                dusman["parlama_suresi"] = 0.1
                parcacik_olustur(mermi["x"], mermi["y"], (255, 255, 255), 6, (40, 120))
                if dusman["can"] <= 0:
                    dusman_oldu(dusman)
                break

        if mermi["aktif"] and patron and math.hypot(patron["x"] - mermi["x"], patron["y"] - mermi["y"]) < patron["yaricap"] + mermi["yaricap"]:
            mermi["aktif"] = False
            patron["can"] -= mermi["hasar"]
            patron["parlama_suresi"] = 0.12
            parcacik_olustur(mermi["x"], mermi["y"], (230, 20, 120), 8, (60, 160))
            sarsinti_uygula(4.0, 0.1)

    for dusman in dusmanlar:
        if dusman["can"] > 0 and math.hypot(oyuncu["x"] - dusman["x"], oyuncu["y"] - dusman["y"]) < 16 + dusman["yaricap"]:
            oyuncu_hasar_al(dusman.get("temas_hasari", 10))

    if patron and math.hypot(oyuncu["x"] - patron["x"], oyuncu["y"] - patron["y"]) < 16 + patron["yaricap"]:
        oyuncu_hasar_al(20)

def oyun_guncelle(dt, tuslar, fare_konumu):
    if durum["durum"] not in ("OYUN", "OPEL_ETKINLIGI"):
        if pygame.K_r in durum["tuslar"]:
            oyunu_sifirla()
            durum["durum"] = "OYUN"
        return

    oyuncu = durum["oyuncu"]

    if oyuncu["ates_bekleme"] > 0:
        oyuncu["ates_bekleme"] -= dt
    if oyuncu["hasarsizlik"] > 0:
        oyuncu["hasarsizlik"] -= dt
    durum["q_bekleme"] = max(0.0, durum["q_bekleme"] - dt)
    durum["e_bekleme"] = max(0.0, durum["e_bekleme"] - dt)
    durum["bildirim_sure"] = max(0.0, durum["bildirim_sure"] - dt)

    hareket_var = any([
        tuslar[pygame.K_w], tuslar[pygame.K_s],
        tuslar[pygame.K_a], tuslar[pygame.K_d],
        tuslar[pygame.K_UP], tuslar[pygame.K_DOWN],
        tuslar[pygame.K_LEFT], tuslar[pygame.K_RIGHT],
    ])
    depar_isteniyor = tuslar[pygame.K_LSHIFT] and hareket_var

    if depar_isteniyor and oyuncu["enerji"] > 0:
        oyuncu["depar_aktif"] = True
        oyuncu["enerji"] = max(0.0, oyuncu["enerji"] - 25 * dt)
    else:
        oyuncu["depar_aktif"] = False
        oyuncu["enerji"] = min(oyuncu["max_enerji"], oyuncu["enerji"] + 15 * dt)

    gercek_hiz = 420.0 if oyuncu["depar_aktif"] else oyuncu["hiz"]
    dx, dy = 0, 0
    if tuslar[pygame.K_w] or tuslar[pygame.K_UP]:    dy -= 1
    if tuslar[pygame.K_s] or tuslar[pygame.K_DOWN]:  dy += 1
    if tuslar[pygame.K_a] or tuslar[pygame.K_LEFT]:  dx -= 1
    if tuslar[pygame.K_d] or tuslar[pygame.K_RIGHT]: dx += 1

    if dx != 0 or dy != 0:
        boy = math.hypot(dx, dy)
        oyuncu["x"] += (dx / boy) * gercek_hiz * dt
        oyuncu["y"] += (dy / boy) * gercek_hiz * dt
        oyuncu["hareket_durumu"] = "kosuyor" if oyuncu["depar_aktif"] else "yuruyor"
    else:
        oyuncu["hareket_durumu"] = "bekliyor"

    if arena_aktif_mi():
        oyuncu["x"], oyuncu["y"] = arena_icerisinde_sinirla(oyuncu["x"], oyuncu["y"], 16)
        diken_hasarini_isle(dt)

    oyuncu["x"] = max(0.0, min(float(HARITA_BOYUTU), oyuncu["x"]))
    oyuncu["y"] = max(0.0, min(float(HARITA_BOYUTU), oyuncu["y"]))
    oyuncu["aci"] = math.atan2(fare_konumu[1] - 360, fare_konumu[0] - 640)

    if tuslar[pygame.K_q] and durum["q_bekleme"] <= 0:
        q_yetenek_atesle(oyuncu["x"], oyuncu["y"], oyuncu["aci"])
        durum["q_bekleme"] = 3.0
    if tuslar[pygame.K_e] and durum["e_bekleme"] <= 0:
        e_yetenek_atesle(oyuncu["x"], oyuncu["y"])
        durum["e_bekleme"] = 5.0

    if pygame.mouse.get_pressed()[0] and oyuncu["ates_bekleme"] <= 0:
        if durum["bolum"] >= 3:
            mermi_atesle(oyuncu["x"], oyuncu["y"], oyuncu["aci"] - 0.15)
            mermi_atesle(oyuncu["x"], oyuncu["y"], oyuncu["aci"])
            mermi_atesle(oyuncu["x"], oyuncu["y"], oyuncu["aci"] + 0.15)
        else:
            mermi_atesle(oyuncu["x"], oyuncu["y"], oyuncu["aci"])
        ses_cal("ates")
        oyuncu["ates_bekleme"] = 0.17
        oyuncu["hareket_durumu"] = "saldiruyor"

    oyuncu["kare_bekleme"] += dt
    kare_siniri = 0.06 if oyuncu["hareket_durumu"] in ("saldiruyor", "kosuyor") else 0.10
    if oyuncu["kare_bekleme"] >= kare_siniri:
        oyuncu["kare_bekleme"] = 0.0
        animasyon = gorseller.get("oyuncu", {}).get(oyuncu["hareket_durumu"], [])
        if animasyon:
            oyuncu["kare_indeksi"] = (oyuncu["kare_indeksi"] + 1) % len(animasyon)

    patron = durum["patron"]
    if patron is None and durum["durum"] != "OPEL_ETKINLIGI":
        if durum["dalga_bekleme"] > 0:
            durum["dalga_bekleme"] -= dt
        else:
            if durum["dalga_spawn"] < durum["dalga_hedef"] and len(durum["dusmanlar"]) < 8:
                havuz = ["normal"]
                if durum["bolum"] >= 2: havuz.append("hizli")
                if durum["bolum"] >= 3: havuz.append("tank")
                dusman_olustur(random.choice(havuz))
                durum["dalga_spawn"] += 1

            hepsi_oldu  = durum["dalga_oldurulen"] >= durum["dalga_hedef"]
            alan_bos    = len(durum["dusmanlar"]) == 0
            if hepsi_oldu and alan_bos:
                durum["dalga_spawn"]     = 0
                durum["dalga_oldurulen"] = 0
                durum["dalga"]          += 1
                durum["dalga_bekleme"]   = 2.0
                if durum["dalga"] == 4:
                    patron_olustur()
                else:
                    durum["dalga_hedef"] = 15 + (durum["dalga"] - 1) * 8

    for dusman in durum["dusmanlar"]:
        dusman["parlama_suresi"] -= dt
        dx = oyuncu["x"] - dusman["x"]
        dy = oyuncu["y"] - dusman["y"]
        uzaklik = math.hypot(dx, dy)
        if uzaklik > 0:
            dusman["aci"] = math.atan2(dy, dx)
            dusman["x"] += (dx / uzaklik) * dusman["hiz"] * dt
            dusman["y"] += (dy / uzaklik) * dusman["hiz"] * dt
        dusman["kare_bekleme"] += dt
        if dusman["kare_bekleme"] >= 0.08:
            dusman["kare_bekleme"] = 0.0
            dusman["kare_indeksi"] = (dusman["kare_indeksi"] + 1) % 8
        if arena_aktif_mi():
            dusman["x"], dusman["y"] = arena_icerisinde_sinirla(dusman["x"], dusman["y"], dusman["yaricap"])

    if patron:
        patron["parlama_suresi"] -= dt
        dx = oyuncu["x"] - patron["x"]
        dy = oyuncu["y"] - patron["y"]
        uzaklik = math.hypot(dx, dy)
        if uzaklik > 0:
            patron["aci"] = math.atan2(dy, dx)
            patron["x"] += (dx / uzaklik) * patron["hiz"] * dt
            patron["y"] += (dy / uzaklik) * patron["hiz"] * dt
        patron["x"], patron["y"] = arena_icerisinde_sinirla(patron["x"], patron["y"], patron["yaricap"])

        patron["bekleme"] -= dt
        if patron["bekleme"] <= 0.0:
            patron_mermisi_atesle(patron["x"], patron["y"], patron["aci"])
            patron["bekleme"] = 1.5

        patron["kare_bekleme"] += dt
        if patron["kare_bekleme"] >= 0.08:
            patron["kare_bekleme"] = 0.0
            patron["kare_indeksi"] = (patron["kare_indeksi"] + 1) % 8

        if patron["can"] <= 0:
            durum["patron"]        = None
            durum["patron_arenasi"] = None
            durum["skor"]          += 1000
            durum["mermiler"]      = []
            durum["dusmanlar"]     = []

            if durum["bolum"] < 3:
                durum["bolum"]           += 1
                durum["dalga"]            = 1
                durum["dalga_spawn"]      = 0
                durum["dalga_oldurulen"]  = 0
                durum["dalga_bekleme"]    = 2.0
                durum["dalga_hedef"]      = 15
                bolum_bildirimini_goster()
                sarsinti_uygula(15.0, 0.7)
                parcacik_olustur(oyuncu["x"], oyuncu["y"], (50, 220, 90), 30, (80, 200))
            else:
                durum["durum"] = "OPEL_ETKINLIGI"
                durum["opel_sayaci"] = 90.0
                patron_arenasini_kur(530.0)
                arena = durum["patron_arenasi"]
                durum["opel"] = {
                    "x": arena["cx"],
                    "y": arena["cy"] - 200,
                    "hiz": 205.0,
                    "yaricap": 25,
                    "sapma_bekleme": 0.0,
                    "aci_sapmasi": 0.0,
                    "aci": 0.0,
                }
                sarsinti_uygula(15.0, 1.0)

    for mermi in durum["mermiler"]:
        mermi["x"] += mermi["vx"] * dt
        mermi["y"] += mermi["vy"] * dt
        if math.hypot(mermi["x"] - oyuncu["x"], mermi["y"] - oyuncu["y"]) > 1600:
            mermi["aktif"] = False
        if mermi["tip"] == "nova_patlamasi":
            mermi["omur"] -= dt
            if mermi["omur"] <= 0:
                mermi["aktif"] = False
            else:
                ilerleme = 1.0 - mermi["omur"] / mermi["max_omur"]
                mermi["yaricap"] = mermi["ilk_r"] + ilerleme * mermi["son_r"]
                for dusman in durum["dusmanlar"]:
                    if dusman["can"] > 0:
                        dx = dusman["x"] - oyuncu["x"]
                        dy = dusman["y"] - oyuncu["y"]
                        uzaklik = math.hypot(dx, dy)
                        if 5 < uzaklik < mermi["yaricap"]:
                            guc = 200.0 * (1.0 - uzaklik / mermi["yaricap"])
                            dusman["x"] += (dx / uzaklik) * guc * dt
                            dusman["y"] += (dy / uzaklik) * guc * dt

    carpismalari_isle(dt)

    durum["mermiler"]  = [m for m in durum["mermiler"]  if m["aktif"]]

    for dusman in durum["dusmanlar"]:
        if dusman["can"] <= 0:
            dusman_oldu(dusman)
    durum["dusmanlar"] = [d for d in durum["dusmanlar"] if d["can"] > 0]

    for prc in durum["parcaciklar"]:
        prc["omur"] -= dt
        prc["x"]    += prc["vx"] * dt
        prc["y"]    += prc["vy"] * dt
    durum["parcaciklar"] = [p for p in durum["parcaciklar"] if p["omur"] > 0]

    if durum["sarsinti"]["sure"] > 0:
        durum["sarsinti"]["sure"] -= dt
        if durum["sarsinti"]["sure"] <= 0:
            durum["sarsinti"]["guc"] = 0.0

    if durum["durum"] == "OPEL_ETKINLIGI" and durum.get("opel"):
        opel = durum["opel"]
        durum["opel_sayaci"] -= dt
        if durum["opel_sayaci"] <= 0:
            durum["durum"] = "ZAFER_OPEL"
            durum["opel"] = None
            if durum["skor"] > durum["en_yuksek"]:
                durum["en_yuksek"] = durum["skor"]
                en_yuksek_skoru_kaydet(durum["en_yuksek"])
        else:
            opel["sapma_bekleme"] -= dt
            if opel["sapma_bekleme"] <= 0:
                opel["sapma_bekleme"] = random.uniform(0.3, 1.0)
                opel["aci_sapmasi"] = random.uniform(-0.5, 0.5)
            dx = oyuncu["x"] - opel["x"]
            dy = oyuncu["y"] - opel["y"]
            uzaklik = math.hypot(dx, dy)
            if uzaklik > 0:
                hedef_aci = math.atan2(dy, dx)
                gercek_aci = hedef_aci + opel["aci_sapmasi"]
                opel["x"] += math.cos(gercek_aci) * opel["hiz"] * dt
                opel["y"] += math.sin(gercek_aci) * opel["hiz"] * dt
                opel["aci"] = gercek_aci
            
            opel["x"], opel["y"] = arena_icerisinde_sinirla(opel["x"], opel["y"], opel["yaricap"])
            
            if uzaklik < 16 + opel["yaricap"]:
                durum["durum"] = "YENILGI_OPEL"

def kamerayi_guncelle(dt):
    oyuncu = durum["oyuncu"]
    kamera = durum["kamera"]
    kamera["x"] += (oyuncu["x"] - 640 - kamera["x"]) * 7.5 * dt
    kamera["y"] += (oyuncu["y"] - 360 - kamera["y"]) * 7.5 * dt

def haritayi_ciz(ekran, kx, ky):
    tema = "col" if durum["bolum"] == 2 else "sehir"
    karo = 500
    bas_x = int(kx // karo) * karo
    bas_y = int(ky // karo) * karo

    for gy in range(bas_y, int(ky) + 720 + karo, karo):
        for gx in range(bas_x, int(kx) + 1280 + karo, karo):
            if 0 <= gx < HARITA_BOYUTU and 0 <= gy < HARITA_BOYUTU:
                sx = gx - int(kx)
                sy = gy - int(ky)
                if tema == "col":
                    pygame.draw.rect(ekran, (180, 150, 80), pygame.Rect(sx, sy, karo, karo))
                    pygame.draw.rect(ekran, (165, 135, 65), pygame.Rect(sx, sy, karo, karo), 1)
                else:
                    pygame.draw.rect(ekran, (45, 45, 50),  pygame.Rect(sx, sy, karo, karo))
                    pygame.draw.rect(ekran, (80, 80, 85),  pygame.Rect(sx, sy, karo, karo), 1)
                    pygame.draw.line(ekran, (220, 180, 30), (sx + 250, sy), (sx + 250, sy + 20), 2)

    for b in range(0, HARITA_BOYUTU, 500):
        pygame.draw.line(ekran, (30, 30, 35), (b - int(kx), -int(ky)), (b - int(kx), HARITA_BOYUTU - int(ky)), 1)
        pygame.draw.line(ekran, (30, 30, 35), (-int(kx), b - int(ky)), (HARITA_BOYUTU - int(kx), b - int(ky)), 1)

    pygame.draw.rect(ekran, (60, 60, 65),
                     pygame.Rect(-int(kx), -int(ky), HARITA_BOYUTU, HARITA_BOYUTU), 4)

def patron_arenasini_ciz(ekran, kx, ky):
    arena = durum["patron_arenasi"]
    if not arena:
        return

    cx = int(arena["cx"] - kx)
    cy = int(arena["cy"] - ky)
    r  = arena["yaricap"]

    isik_alfa = int(40 + 20 * math.sin(pygame.time.get_ticks() * 0.004))
    for i in range(3):
        yuzen = pygame.Surface((r * 2 + 60, r * 2 + 60), pygame.SRCALPHA)
        pygame.draw.circle(yuzen, (255, 20, 80, max(5, isik_alfa - i * 12)),
                           (r + 30, r + 30), r + i * 8, 3)
        ekran.blit(yuzen, (cx - r - 30, cy - r - 30))

    pygame.draw.circle(ekran, (50, 15, 25), (cx, cy), r, 2)

    for diken in arena["dikenler"]:
        sx   = int(diken["x"] - kx)
        sy   = int(diken["y"] - ky)
        aci  = diken["aci"]
        adet = diken["dal_sayisi"]
        for s in range(adet):
            aci_sap = (s - adet / 2) * 0.12
            tip_x = sx + int(math.cos(aci + aci_sap) * 22)
            tip_y = sy + int(math.sin(aci + aci_sap) * 22)
            b1x   = sx + int(math.cos(aci + aci_sap + math.pi / 2) * 5)
            b1y   = sy + int(math.sin(aci + aci_sap + math.pi / 2) * 5)
            b2x   = sx + int(math.cos(aci + aci_sap - math.pi / 2) * 5)
            b2y   = sy + int(math.sin(aci + aci_sap - math.pi / 2) * 5)
            pygame.draw.polygon(ekran, (180, 60, 60), [(tip_x, tip_y), (b1x, b1y), (b2x, b2y)])

def oyun_sahnesini_ciz(ekran):
    kx = durum["kamera"]["x"]
    ky = durum["kamera"]["y"]

    sarsinti = durum["sarsinti"]
    if sarsinti["sure"] > 0 and sarsinti["guc"] > 0:
        kx += random.uniform(-sarsinti["guc"], sarsinti["guc"])
        ky += random.uniform(-sarsinti["guc"], sarsinti["guc"])

    ekran.fill((45, 45, 50))
    haritayi_ciz(ekran, kx, ky)
    patron_arenasini_ciz(ekran, kx, ky)

    oyuncu = durum["oyuncu"]
    patron = durum["patron"]

    for prc in durum["parcaciklar"]:
        alfa  = int(255 * (prc["omur"] / prc["max_omur"]))
        r     = max(1, int(prc["boyut"]))
        yuzey = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(yuzey, (*prc["renk"][:3], alfa), (r, r), r)
        ekran.blit(yuzey, (int(prc["x"] - kx - r), int(prc["y"] - ky - r)))

    tip_renkleri = {"normal": (180, 180, 180), "hizli": (80, 220, 80), "tank": (100, 100, 200)}
    for dusman in durum["dusmanlar"]:
        dx = int(dusman["x"] - kx)
        dy = int(dusman["y"] - ky)
        r  = dusman["yaricap"]
        renk = (255, 255, 255) if dusman["parlama_suresi"] > 0 else tip_renkleri.get(dusman["tip"], (180, 180, 180))
        pygame.draw.circle(ekran, renk, (dx, dy), r)
        pygame.draw.circle(ekran, (0, 0, 0), (dx, dy), r, 2)
        can_orani = max(0.0, dusman["can"] / max(1, dusman["max_can"]))
        pygame.draw.rect(ekran, (50, 50, 50),   pygame.Rect(dx - r, dy - r - 8, r * 2, 4))
        can_rengi  = (230, 50, 50) if can_orani < 0.3 else (50, 220, 90)
        pygame.draw.rect(ekran, can_rengi, pygame.Rect(dx - r, dy - r - 8, int(r * 2 * can_orani), 4))

    if patron:
        px = int(patron["x"] - kx)
        py = int(patron["y"] - ky)
        patron_ismi = ["boss_queen", "boss_toxic", "boss_shadow"][durum["bolum"] - 1]
        kareler = gorseller.get(patron_ismi, {}).get("idle", [])
        if kareler:
            kare = kareler[patron["kare_indeksi"] % len(kareler)]
            if patron["parlama_suresi"] > 0:
                ekran.blit(
                    pygame.mask.from_surface(kare).to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)),
                    (px - kare.get_width() // 2, py - kare.get_height() // 2),
                )
            else:
                donmus = pygame.transform.rotate(kare, -math.degrees(patron["aci"]))
                ekran.blit(donmus, donmus.get_rect(center=(px, py)))
        else:
            pygame.draw.circle(ekran, (230, 20, 120), (px, py), patron["yaricap"])
            pygame.draw.circle(ekran, (255, 255, 255), (px, py), patron["yaricap"], 3)

    if durum.get("opel") and durum["durum"] == "OPEL_ETKINLIGI":
        opel = durum["opel"]
        opx = int(opel["x"] - kx)
        opy = int(opel["y"] - ky)
        
        araba_yuzey = pygame.Surface((80, 50), pygame.SRCALPHA)
        pygame.draw.rect(araba_yuzey, (20, 20, 20), pygame.Rect(15, 0, 14, 8), border_radius=2)
        pygame.draw.rect(araba_yuzey, (20, 20, 20), pygame.Rect(51, 0, 14, 8), border_radius=2)
        pygame.draw.rect(araba_yuzey, (20, 20, 20), pygame.Rect(15, 42, 14, 8), border_radius=2)
        pygame.draw.rect(araba_yuzey, (20, 20, 20), pygame.Rect(51, 42, 14, 8), border_radius=2)
        
        # Ana Gövde (Mavi)
        pygame.draw.rect(araba_yuzey, (20, 40, 150), pygame.Rect(10, 5, 60, 40), border_radius=8)
        pygame.draw.rect(araba_yuzey, (200, 200, 200), pygame.Rect(10, 5, 60, 40), 2, border_radius=8)
        
        # Ön Cam (Sağ taraf, araç sağa bakıyor)
        pygame.draw.rect(araba_yuzey, (100, 150, 200), pygame.Rect(45, 10, 12, 30), border_radius=3)
        # Arka Cam (Sol taraf)
        pygame.draw.rect(araba_yuzey, (100, 150, 200), pygame.Rect(18, 12, 8, 26), border_radius=2)
        
        # Farlar (Sağ uç - Sarı)
        pygame.draw.rect(araba_yuzey, (255, 255, 100), pygame.Rect(66, 8, 4, 8), border_radius=2)
        pygame.draw.rect(araba_yuzey, (255, 255, 100), pygame.Rect(66, 34, 4, 8), border_radius=2)
        
        # Stop Lambaları (Sol uç - Kırmızı)
        pygame.draw.rect(araba_yuzey, (255, 50, 50), pygame.Rect(10, 8, 3, 8))
        pygame.draw.rect(araba_yuzey, (255, 50, 50), pygame.Rect(10, 34, 3, 8))
        
        donmus = pygame.transform.rotate(araba_yuzey, -math.degrees(opel.get("aci", 0.0)))
        ekran.blit(donmus, donmus.get_rect(center=(opx, opy)))

    ox = int(oyuncu["x"] - kx)
    oy = int(oyuncu["y"] - ky)
    oyuncu_animasyon = gorseller.get("oyuncu", {}).get(oyuncu["hareket_durumu"], [])
    if oyuncu_animasyon:
        kare  = oyuncu_animasyon[oyuncu["kare_indeksi"] % len(oyuncu_animasyon)]
        donmus = pygame.transform.rotate(kare, -math.degrees(oyuncu["aci"]))
        if oyuncu["hasarsizlik"] > 0:
            flas = pygame.Surface(donmus.get_size(), pygame.SRCALPHA)
            flas.fill((255, 255, 255, 120))
            donmus.blit(flas, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        ekran.blit(donmus, donmus.get_rect(center=(ox, oy)))
    else:
        pygame.draw.circle(ekran, (50, 120, 240), (ox, oy), 16)

    if durum["hasar_sure"] > 0:
        durum["hasar_sure"] = max(0.0, durum["hasar_sure"] - 0.016)
        alfa = int(160 * (durum["hasar_sure"] / 0.4))
        flas = pygame.Surface((1280, 720), pygame.SRCALPHA)
        for kenarl in range(80, 0, -10):
            pygame.draw.rect(flas, (200, 20, 20, max(0, alfa - (80 - kenarl) * 3) // 4),
                             flas.get_rect(), kenarl // 4)
        ekran.blit(flas, (0, 0))

    for mermi in durum["mermiler"]:
        if not mermi["aktif"]:
            continue
        mx = int(mermi["x"] - kx)
        my = int(mermi["y"] - ky)
        gorsel_adi = "proj_bullet" if mermi["tip"] == "mermi" else "proj_power"
        gorsel     = gorseller.get(gorsel_adi)
        if gorsel and mermi["tip"] in ("mermi", "guclu_ates"):
            donmus = pygame.transform.rotate(gorsel, -math.degrees(math.atan2(mermi["vy"], mermi["vx"])))
            ekran.blit(donmus, donmus.get_rect(center=(mx, my)))
        elif mermi["tip"] == "nova_patlamasi":
            r_alan = max(8, int(mermi.get("yaricap", 30)))
            alan   = pygame.Surface((r_alan * 2, r_alan * 2), pygame.SRCALPHA)
            pygame.draw.circle(alan, (200, 240, 255,  60), (r_alan, r_alan), r_alan)
            pygame.draw.circle(alan, (200, 240, 255, 160), (r_alan, r_alan), r_alan, 3)
            ekran.blit(alan, (mx - r_alan, my - r_alan))
        else:
            mermi_rengi = (255, 255, 255) if mermi["tip"] == "mermi" else (255, 30, 120)
            pygame.draw.circle(ekran, mermi_rengi, (mx, my), mermi.get("yaricap", 5))

    hud_ciz(ekran)

def hud_ciz(ekran):
    oyuncu = durum["oyuncu"]
    patron = durum["patron"]
    panel_g = 340
    px, py  = 1280 - panel_g - 18, 18

    arka = pygame.Surface((panel_g, 155), pygame.SRCALPHA)
    arka.fill((18, 20, 28, 210))
    ekran.blit(arka, (px, py))
    pygame.draw.rect(ekran, (72, 78, 100), pygame.Rect(px, py, panel_g, 155), 2, border_radius=10)

    dalga_yazi  = f"DALGA  {durum['dalga']} / 4"
    en_iyi_yazi = f"EN İYİ: {durum['en_yuksek']}"
    metinler = [
        (f"SKOR: {durum['skor']}",                    (255, 195,  55), yazi_orta,  (px + 16, py + 12)),
        (f"BÖLÜM {durum['bolum']} / 3",               (155, 160, 175), yazi_kucuk, (px + 16, py + 46)),
        (dalga_yazi,                                   (155, 160, 175), yazi_kucuk,
         (px + panel_g - 16 - yazi_kucuk.size(dalga_yazi)[0], py + 46)),
        (f"ÖLDÜRME: {durum['oldurulen']}",             (155, 160, 175), yazi_kucuk, (px + 16, py + 68)),
        (en_iyi_yazi,                                  (155, 160, 175), yazi_kucuk,
         (px + panel_g - 16 - yazi_kucuk.size(en_iyi_yazi)[0], py + 68)),
        (f"CAN  {max(0, int(oyuncu['can']))} / 100",   (255, 255, 255), yazi_kucuk, (px + 16, py + 92)),
    ]
    for metin, renk, font, konum in metinler:
        ekran.blit(font.render(metin, True, renk), konum)

    bar_g = panel_g - 32
    can_orani = max(0.0, oyuncu["can"] / 100.0)
    can_rengi = (220, 50, 50) if can_orani < 0.3 else ((220, 180, 0) if can_orani < 0.6 else (50, 200, 80))
    pygame.draw.rect(ekran, (30, 15, 15),  pygame.Rect(px + 16, py + 114, bar_g, 12), border_radius=5)
    if can_orani > 0:
        pygame.draw.rect(ekran, can_rengi, pygame.Rect(px + 16, py + 114, int(bar_g * can_orani), 12), border_radius=5)
    pygame.draw.rect(ekran, (100, 100, 100), pygame.Rect(px + 16, py + 114, bar_g, 12), 1, border_radius=5)

    enerji_orani = oyuncu["enerji"] / 100.0
    pygame.draw.rect(ekran, (15, 15, 30),  pygame.Rect(px + 16, py + 132, bar_g, 8), border_radius=4)
    if enerji_orani > 0:
        pygame.draw.rect(ekran, (50, 120, 240), pygame.Rect(px + 16, py + 132, int(bar_g * enerji_orani), 8), border_radius=4)
    pygame.draw.rect(ekran, (80, 80, 120), pygame.Rect(px + 16, py + 132, bar_g, 8), 1, border_radius=4)

    yetenekler = [
        (durum["q_bekleme"], "Q", (100, 200, 255)),
        (durum["e_bekleme"], "E", (255, 100, 200)),
    ]
    for i, (bekleme, tus, renk) in enumerate(yetenekler):
        bx = px + 101 + i * 74
        by = py + 162
        hazir = bekleme <= 0
        pygame.draw.rect(ekran, (15, 35, 15) if hazir else (28, 28, 40),
                         pygame.Rect(bx, by, 64, 38), border_radius=8)
        pygame.draw.rect(ekran, renk if hazir else (60, 60, 80),
                         pygame.Rect(bx, by, 64, 38), 2, border_radius=8)
        if not hazir:
            doluluk = int(38 * (bekleme / 3.0))
            pygame.draw.rect(ekran, (*renk, 70),
                             pygame.Rect(bx, by + 38 - doluluk, 64, doluluk), border_radius=8)
        tus_lbl = yazi_kucuk.render(tus, True, renk if hazir else (155, 160, 175))
        ekran.blit(tus_lbl, (bx + 32 - tus_lbl.get_width() // 2, by + 5))
        if not hazir:
            cd_lbl = yazi_kucuk.render(f"{bekleme:.1f}", True, (155, 160, 175))
            ekran.blit(cd_lbl, (bx + 32 - cd_lbl.get_width() // 2, by + 20))

    ozellikler = ["HIZLI ATEŞ"]
    if durum["bolum"] >= 2: ozellikler.append("ÇİFT HASAR")
    if durum["bolum"] >= 3: ozellikler.append("ÇOKLU ATIŞ")
    for j, ozellik in enumerate(ozellikler):
        ekran.blit(yazi_kucuk.render(ozellik, True, (50, 220, 90)), (px + 16, py + 210 + j * 22))

    if patron:
        pygame.draw.rect(ekran, (40, 15, 30),   (390, 650, 500, 22), border_radius=4)
        can_px = int(500 * (patron["can"] / patron["max_can"]))
        pygame.draw.rect(ekran, (230, 20, 120),  (390, 650, can_px, 22), border_radius=4)
        pygame.draw.rect(ekran, (255, 100, 200), (390, 650, 500, 22), 2, border_radius=4)
        ekran.blit(yazi_kucuk.render(f"BÖLÜM BOSS (Bölüm {durum['bolum']})", True, (255, 255, 255)), (390, 628))
        can_lbl = yazi_kucuk.render(f"{int(patron['can'])} / {int(patron['max_can'])}", True, (255, 255, 255))
        ekran.blit(can_lbl, (890 - can_lbl.get_width(), 628))

    if durum["bildirim_sure"] > 0 and durum["bildirim_yazi"]:
        titreme = int(180 + 75 * math.sin(pygame.time.get_ticks() * 0.04))
        bildirim_lbl = yazi_orta.render(durum["bildirim_yazi"], True, (titreme, titreme, 80))
        ekran.blit(bildirim_lbl, (640 - bildirim_lbl.get_width() // 2, 88))

    if durum.get("durum") == "OPEL_ETKINLIGI":
        kac_lbl = yazi_orta.render("OPELDEN KAÇ", True, (255, 30, 30))
        ekran.blit(kac_lbl, (1280 // 2 - kac_lbl.get_width() // 2, 30))
        
        s_metin = f"SÜRE: {max(0, int(durum.get('opel_sayaci', 0)))}"
        s_lbl = yazi_orta.render(s_metin, True, (255, 50, 50))
        ekran.blit(s_lbl, (1280 // 2 - s_lbl.get_width() // 2, 65))

def buton_ciz(ekran, alan, yazi, font, uzerinde=False, birincil=False, tehlikeli=False):
    if tehlikeli:
        arka = (88, 30, 38) if uzerinde else (62, 22, 28)
        cizer = (190, 60, 70) if uzerinde else (140, 45, 55)
    elif birincil:
        arka = (24, 78, 108) if uzerinde else (18, 55, 78)
        cizer = (0, 195, 255) if uzerinde else (0, 120, 170)
    else:
        arka = (42, 50, 72) if uzerinde else (28, 32, 44)
        cizer = (110, 118, 145) if uzerinde else (72, 78, 100)

    pygame.draw.rect(ekran, arka,  alan, border_radius=12)
    pygame.draw.rect(ekran, cizer, alan, 2, border_radius=12)
    lbl = font.render(yazi, True, (255, 255, 255))
    ekran.blit(lbl, (alan.centerx - lbl.get_width() // 2, alan.centery - lbl.get_height() // 2))

def panel_ciz(ekran, alan, saydamlik=215):
    yuzey = pygame.Surface(alan.size, pygame.SRCALPHA)
    yuzey.fill((18, 20, 28, saydamlik))
    ekran.blit(yuzey, alan.topleft)
    cerceve = pygame.Surface(alan.size, pygame.SRCALPHA)
    pygame.draw.rect(cerceve, (72, 78, 100, 150), cerceve.get_rect(), 2, border_radius=14)
    ekran.blit(cerceve, alan.topleft)

def menu_penceresi_ciz(ekran, baslik, baslik_rengi, panel_alani, buton_listesi, metin_satirlari, mx, my, karart=True):
    if karart:
        ortu = pygame.Surface((1280, 720), pygame.SRCALPHA)
        ortu.fill((0, 0, 0, 150))
        ekran.blit(ortu, (0, 0))
    panel_ciz(ekran, panel_alani)
    baslik_lbl = yazi_orta.render(baslik, True, baslik_rengi)
    ekran.blit(baslik_lbl, (panel_alani.centerx - baslik_lbl.get_width() // 2, panel_alani.y + 28))

    simdiki_y = panel_alani.y + 110
    for metin, renk, font in metin_satirlari:
        lbl = font.render(metin, True, renk)
        ekran.blit(lbl, (panel_alani.centerx - lbl.get_width() // 2, simdiki_y))
        simdiki_y += lbl.get_height() + 12

    for alan, yazi, eylem, birincil, tehlikeli in buton_listesi:
        font = yazi_orta if alan.height > 45 else yazi_kucuk
        buton_ciz(ekran, alan, yazi, font, alan.collidepoint(mx, my), birincil, tehlikeli)
        durum["butonlar"].append({"alan": alan, "eylem": eylem})

def tiklama_isle(mx, my):
    if durum["ayarlar_acik"]:
        for btn in durum.get("ayar_butonlari", []):
            if btn["alan"].collidepoint(mx, my) and btn["eylem"] == "kapat":
                durum["ayarlar_acik"] = False
        return

    for btn in durum.get("butonlar", []):
        if btn["alan"].collidepoint(mx, my):
            eylem = btn["eylem"]
            if eylem == "basla":
                oyunu_sifirla()
                durum["durum"] = "OYUN"
            elif eylem == "ayarlar":
                durum["ayarlar_acik"] = True
            elif eylem == "cikis":
                pygame.quit()
                sys.exit()
            elif eylem == "devam":
                durum["durum"] = durum.get("duraklatma_kaydi", "OYUN")
            elif eylem in ("yeniden", "anaekran"):
                oyunu_sifirla()
                durum["durum"] = "OYUN" if eylem == "yeniden" else "GIRIS"
            break

def menu_arkaplanini_ciz(ekran):
    ekran.fill((22, 22, 28))
    sure = pygame.time.get_ticks()
    for gy in range(-1, 720 // 500 + 2):
        for gx in range(-1, 1280 // 500 + 2):
            sx = gx * 500 - int(sure * 0.015) % 500
            pygame.draw.rect(ekran, (45, 45, 50), (sx, gy * 500, 500, 500))
    sis = pygame.Surface((1280, 720), pygame.SRCALPHA)
    sis.fill((8, 10, 18, 160))
    ekran.blit(sis, (0, 0))

def ana_menuyu_ciz(ekran, mx, my):
    ekran.blit(yazi_buyuk.render("SON VİRAJ", True, (0, 0, 0)),       (1280 // 2 - 130 + 3, 123))
    ekran.blit(yazi_buyuk.render("SON VİRAJ", True, (0, 195, 255)),   (1280 // 2 - 130,     120))
    ekran.blit(yazi_kucuk.render(f"En Yüksek Skor: {durum['en_yuksek']}", True, (255, 195, 55)),
               (1280 // 2 - 90, 240))

    buton_alanlari = [pygame.Rect(1280 // 2 - 180, 300 + i * 72, 360, 56) for i in range(3)]
    tanim_listesi  = [
        ("OYUNA BAŞLA", "basla",  True,  False),
        ("SES AYARLARI", "ayarlar", False, False),
        ("ÇIKIŞ",        "cikis",  False, True),
    ]
    for alan, (yazi, eylem, birincil, tehlikeli) in zip(buton_alanlari, tanim_listesi):
        buton_ciz(ekran, alan, yazi, yazi_orta, alan.collidepoint(mx, my), birincil, tehlikeli)
        durum["butonlar"].append({"alan": alan, "eylem": eylem})

    kontroller = [
        ("W A S D",    "Karakteri hareket ettirir"),
        ("Sol Shift",  "Depar atma"),
        ("Fare",       "Nişan alma"),
        ("Sol Tık",    "Normal saldırı (Basılı tut)"),
        ("Q",          "Güçlü atış yeteneği"),
        ("E",          "Alan hasarı"),
        ("ESC",        "Duraklat"),
    ]
    panel_alani = pygame.Rect(1280 // 2 + 190, 300, 430, 42 + len(kontroller) * 26)
    panel_ciz(ekran, panel_alani, 180)
    ekran.blit(yazi_kucuk.render("KONTROLLER", True, (255, 195, 55)),
               (panel_alani.x + 18, 315))
    for i, (tus, aciklama) in enumerate(kontroller):
        ekran.blit(yazi_kucuk.render(tus,      True, (0,   195, 255)), (panel_alani.x + 18,  345 + i * 26))
        ekran.blit(yazi_kucuk.render(aciklama, True, (155, 160, 175)), (panel_alani.x + 115, 345 + i * 26))

def ayarlar_penceresini_ciz(ekran, mx, my):
    ortu = pygame.Surface((1280, 720), pygame.SRCALPHA)
    ortu.fill((0, 0, 0, 140))
    ekran.blit(ortu, (0, 0))

    panel = pygame.Rect(1280 // 2 - 300, 720 // 2 - 160, 600, 320)
    panel_ciz(ekran, panel)
    ekran.blit(yazi_orta.render("SES AYARLARI", True, (0, 195, 255)),
               (panel.centerx - 110, panel.y + 22))

    durum["ayar_kaydiricilar"] = []
    durum["ayar_butonlari"]    = []

    ayar_siralari = [
        ("muzik_sesi", "Müzik Sesi", "muzik"),
        ("efekt_sesi", "Efekt Sesi", "efekt"),
    ]
    for i, (anahtar, etiket, kimlik) in enumerate(ayar_siralari):
        y    = panel.y + 95 + i * 70
        yol  = pygame.Rect(panel.x + 48, y, 504, 14)
        deger = ayarlar.get(anahtar, 0.5)

        ekran.blit(yazi_kucuk.render(etiket, True, (255, 255, 255)), (yol.x, yol.y - 26))
        yuzde = yazi_kucuk.render(f"{int(deger * 100)}%", True, (155, 160, 175))
        ekran.blit(yuzde, (yol.right - yuzde.get_width(), yol.y - 24))

        pygame.draw.rect(ekran, (25, 28, 38), yol, border_radius=6)
        pygame.draw.rect(ekran, (72, 78, 100), yol, 1, border_radius=6)
        dolu = max(0, int(yol.width * deger))
        if dolu > 0:
            pygame.draw.rect(ekran, (0, 120, 170), pygame.Rect(yol.x, yol.y, dolu, yol.height), border_radius=6)
        tutma_x = yol.x + dolu
        pygame.draw.circle(ekran, (0, 195, 255), (tutma_x, yol.centery), 11)
        pygame.draw.circle(ekran, (255, 255, 255), (tutma_x, yol.centery), 11, 2)
        durum["ayar_kaydiricilar"].append({"kimlik": kimlik, "yol": yol})

    kapat_alani = pygame.Rect(panel.centerx - 80, panel.bottom - 52, 160, 40)
    buton_ciz(ekran, kapat_alani, "KAPAT", yazi_kucuk, kapat_alani.collidepoint(mx, my))
    durum["ayar_butonlari"].append({"alan": kapat_alani, "eylem": "kapat"})

def kaydirici_degeri_guncelle(kimlik, fare_x):
    for kaydirici in durum.get("ayar_kaydiricilar", []):
        if kaydirici["kimlik"] != kimlik:
            continue
        yol = kaydirici["yol"]
        oran = max(0.0, min(1.0, (fare_x - yol.x) / max(1, yol.width)))
        if kimlik == "muzik":
            ayarlar["muzik_sesi"] = oran
        elif kimlik == "efekt":
            ayarlar["efekt_sesi"] = oran
        ses_seviyelerini_guncelle()
        ayarlari_kaydet()
        return True
    return False

def arayuzu_ciz(ekran, mx, my):
    durum["butonlar"] = []
    ekran_durumu = durum["durum"]
    if ekran_durumu == "OYUN":
        return
    if ekran_durumu == "GIRIS":
        ana_menuyu_ciz(ekran, mx, my)
    elif ekran_durumu == "DURAKLATILDI":
        buton_alanlari = [pygame.Rect(1280 // 2 - 152, 720 // 2 - 100 + i * 62, 304, 48) for i in range(4)]
        menu_penceresi_ciz(
            ekran, "II DURAKLATILDI", (0, 195, 255),
            pygame.Rect(1280 // 2 - 180, 720 // 2 - 180, 360, 360),
            [
                (buton_alanlari[0], "DEVAM ET",        "devam",    True,  False),
                (buton_alanlari[1], "SES AYARLARI",    "ayarlar",  False, False),
                (buton_alanlari[2], "YENİDEN BAŞLAT",  "yeniden",  False, False),
                (buton_alanlari[3], "ANA EKRAN",       "anaekran", False, True),
            ],
            [], mx, my,
        )
    elif ekran_durumu in ("YENILGI", "ZAFER", "YENILGI_OPEL", "ZAFER_OPEL"):
        yenilgi = ekran_durumu in ("YENILGI", "YENILGI_OPEL")
        b_alani = pygame.Rect(1280 // 2 - 180, 440 if yenilgi else 480, 360, 52)
        m_alani = pygame.Rect(1280 // 2 - 180, 505 if yenilgi else 545, 360, 52)
        if yenilgi:
            satirlar = [
                (f"Skor: {durum['skor']}",              (255, 255, 255), yazi_orta),
                (f"Öldürme: {durum['oldurulen']}",      (155, 160, 175), yazi_kucuk),
                (f"En Yüksek Skor: {durum['en_yuksek']}", (255, 195,  55), yazi_kucuk),
            ]
            if ekran_durumu == "YENILGI_OPEL":
                satirlar.insert(0, ("-3500 TL", (255, 50, 50), yazi_buyuk))
        else:
            satirlar = [
                ("Son virajı başarıyla geçtiniz!",      (255, 255, 255), yazi_orta),
                (f"SKOR: {durum['skor']}",              (255, 195,  55), yazi_buyuk),
                (f"Öldürme: {durum['oldurulen']}",      (255, 255, 255), yazi_kucuk),
                (f"En Yüksek Skor: {durum['en_yuksek']}", (155, 160, 175), yazi_kucuk),
            ]
            
        if ekran_durumu == "YENILGI_OPEL":
            baslik = "OPELDEN KAÇAMADINIZ"
        elif ekran_durumu == "ZAFER_OPEL":
            baslik = "TEBRİKLER OPELDEN KAÇTINIZ"
        else:
            baslik = "OYUN BİTTİ" if yenilgi else "TEBRİKLER, ZAFER!"
            
        menu_penceresi_ciz(
            ekran, baslik,
            (230, 50, 50) if yenilgi else (50, 220, 90),
            pygame.Rect(1280 // 2 - 340, 90, 680, 520),
            [
                (b_alani, "YENİDEN BAŞLAT", "yeniden",  True,  False),
                (m_alani, "ANA EKRAN",      "anaekran", False, False),
            ],
            satirlar, mx, my,
        )
    if durum["ayarlar_acik"]:
        ayarlar_penceresini_ciz(ekran, mx, my)

def ses_uret(frekans=440, sure=0.15, dalga_tipi="sinusoidal"):
    """PCM tamponu kullanarak basit bir ses efekti üretir."""
    try:
        ornekleme_orani = 44100
        ornekler = []
        for i in range(int(ornekleme_orani * sure)):
            t = i / ornekleme_orani
            zarf = math.sin(math.pi * (t / sure)) * 0.4
            if dalga_tipi == "sinusoidal":
                v = math.sin(2 * math.pi * frekans * t) * zarf
            elif dalga_tipi == "kare":
                v = (0.3 if math.sin(2 * math.pi * frekans * t) > 0 else -0.3) * zarf
            else:
                v = random.uniform(-0.5, 0.5) * zarf
            ornekler.append(int(max(-1.0, min(1.0, v)) * 32767))
        return pygame.mixer.Sound(buffer=struct.pack(f'<{len(ornekler)}h', *ornekler))
    except (pygame.error, struct.error):
        return None

def gorselleri_uret():
    """Tüm oyun sprite'larını çalışma zamanında çizer; harici dosyaya gerek yoktur."""
    spriteler = {}

    ten, tisort, kot, sac = (240, 190, 160), (240, 240, 240), (45, 95, 185), (75, 45, 25)

    def oyuncu_karesi_ciz(bob):
        yuzey = pygame.Surface((64, 64), pygame.SRCALPHA)
        for renk, r, kx in [(kot, 11, 24), (tisort, 13, 28), (ten, 10, 34), (sac, 10, 30)]:
            pygame.draw.circle(yuzey, renk, (kx, int(32 + bob)), r)
        return yuzey

    oyuncu_animasyonlari = {
        "bekliyor": [oyuncu_karesi_ciz(math.sin(i * (math.pi / 4)) * 1.2)  for i in range(8)],
        "yuruyor":  [oyuncu_karesi_ciz(abs(math.sin(i * (math.pi / 4))) * 1.5) for i in range(8)],
    }
    oyuncu_animasyonlari["kosuyor"]    = oyuncu_animasyonlari["yuruyor"]
    oyuncu_animasyonlari["saldiruyor"] = oyuncu_animasyonlari["yuruyor"]
    spriteler["oyuncu"] = oyuncu_animasyonlari

    def patron_karesi_olustur(ten_rengi, sac_rengi, zirhrengi, aura_rengi):
        kareler = []
        for i in range(8):
            yuzey = pygame.Surface((128, 128), pygame.SRCALPHA)
            bob = abs(math.sin(i * (math.pi / 4))) * 2.0
            parcalar = [
                (ten_rengi,  36, 64,      64 + bob),
                (sac_rengi,  34, 48,      64 + bob),
                (ten_rengi,  30, 62,      64 + bob),
                (zirhrengi,  10, 74,      52 + bob),
                (zirhrengi,  10, 74,      76 + bob),
                (zirhrengi,  15, 52,      64 + bob),
                (aura_rengi,  3, 80,      56 + bob),
                (aura_rengi,  3, 80,      72 + bob),
            ]
            for renk, r, cpx, cpy in parcalar:
                pygame.draw.circle(yuzey, renk, (cpx, int(cpy)), r)
            kareler.append(yuzey)
        return {"bekliyor": kareler, "kosuyor": kareler}

    spriteler["boss_queen"]  = patron_karesi_olustur((240, 195, 170), (230, 20, 120),  (240, 190, 20),  (0,   255, 255))
    spriteler["boss_toxic"]  = patron_karesi_olustur((60,  150, 80),  (180, 255, 100), (100, 220, 100), (180, 255, 100))
    spriteler["boss_shadow"] = patron_karesi_olustur((80,  50, 120),  (30,  10, 50),   (150, 50, 220),  (230, 100, 255))

    mermi = pygame.Surface((24, 12), pygame.SRCALPHA)
    pygame.draw.ellipse(mermi, (255, 255, 255), pygame.Rect(14, 3, 8, 6))
    pygame.draw.line(mermi, (255, 255, 255), (14, 6), (2, 6), 1)
    spriteler["proj_bullet"] = mermi

    guclu = pygame.Surface((48, 24), pygame.SRCALPHA)
    pygame.draw.ellipse(guclu, (255, 255, 255), pygame.Rect(28, 6, 18, 12))
    spriteler["proj_power"] = guclu

    return spriteler

def main():
    global yazi_buyuk, yazi_orta, yazi_kucuk, gorseller, ayarlar, duraklama_muzigi

    pygame.init()
    try:
        pygame.mixer.init()
    except pygame.error:
        pass

    ayarlari_yukle()
    oyunu_sifirla()

    ekran_genislik = 1280
    ekran_yukseklik = 720
    dosya_dizini = os.path.dirname(os.path.abspath(__file__))

    try:
        simge_yolu = os.path.join(dosya_dizini, "icon", "kapak.png")
        if not os.path.exists(simge_yolu):
            simge_yolu = os.path.join(dosya_dizini, "icon", "kapak.ico")
        if os.path.exists(simge_yolu):
            pygame.display.set_icon(pygame.image.load(simge_yolu))
    except (pygame.error, FileNotFoundError):
        pass

    ekran       = pygame.display.set_mode((ekran_genislik, ekran_yukseklik), pygame.RESIZABLE)
    sanal_ekran = pygame.Surface((1280, 720))
    pygame.display.set_caption("SON VİRAJ")
    saat = pygame.time.Clock()

    yazi_buyuk = pygame.font.SysFont("arial", 48)
    yazi_orta  = pygame.font.SysFont("arial", 32)
    yazi_kucuk = pygame.font.SysFont("arial", 22)

    durum["sesler"] = {
        "ates":      ses_uret(440, 0.10, "kare"),
        "q_yetenek": ses_uret(600, 0.15, "sinusoidal"),
        "e_yetenek": ses_uret(300, 0.30, "gurultu"),
        "depar":     ses_uret(800, 0.08, "kare"),
        "hasar":     ses_uret(200, 0.20, "gurultu"),
    }
    ses_seviyelerini_guncelle()
    gorseller = gorselleri_uret()

    muzik_dizini = os.path.join(dosya_dizini, "musics")
    arkaplan_m   = os.path.join(muzik_dizini, "background.mp3")
    menu_m       = os.path.join(muzik_dizini, "anaekran.mp3")
    duraklatma_m = os.path.join(muzik_dizini, "menu.mp3")
    kayip_m      = os.path.join(muzik_dizini, "lose.mp3")
    zafer_m      = os.path.join(muzik_dizini, "win.mp3")

    if os.path.exists(duraklatma_m):
        try:
            duraklama_muzigi = pygame.mixer.Sound(duraklatma_m)
        except pygame.error:
            pass

    ses_seviyelerini_guncelle()
    muzik_cal(menu_m)
    onceki_ekran = durum["durum"]

    calisiyor = True
    while calisiyor:
        durum["tuslar"] = []

        for olay in pygame.event.get():
            if olay.type == pygame.QUIT:
                calisiyor = False

            elif olay.type == pygame.VIDEORESIZE:
                ekran_genislik  = olay.w
                ekran_yukseklik = olay.h
                ekran = pygame.display.set_mode((ekran_genislik, ekran_yukseklik), pygame.RESIZABLE)

            elif olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1:
                mx = int(olay.pos[0] * (1280 / ekran_genislik))
                my = int(olay.pos[1] * (720  / ekran_yukseklik))
                if durum["ayarlar_acik"]:
                    kaydirici_isabet = False
                    for kaydirici in durum.get("ayar_kaydiricilar", []):
                        if kaydirici["yol"].collidepoint(mx, my):
                            durum["suruklenen"] = kaydirici["kimlik"]
                            kaydirici_degeri_guncelle(kaydirici["kimlik"], mx)
                            kaydirici_isabet = True
                            break
                    if not kaydirici_isabet:
                        for btn in durum.get("ayar_butonlari", []):
                            if btn["alan"].collidepoint(mx, my) and btn["eylem"] == "kapat":
                                durum["ayarlar_acik"] = False
                else:
                    tiklama_isle(mx, my)

            elif olay.type == pygame.MOUSEBUTTONUP and olay.button == 1:
                durum["suruklenen"] = None

            elif olay.type == pygame.MOUSEMOTION and durum["suruklenen"]:
                fare_x = int(olay.pos[0] * (1280 / ekran_genislik))
                kaydirici_degeri_guncelle(durum["suruklenen"], fare_x)

            elif olay.type == pygame.KEYDOWN:
                durum["tuslar"].append(olay.key)
                
                if hasattr(olay, 'unicode') and olay.unicode:
                    durum["hile_yazisi"] = durum.get("hile_yazisi", "") + olay.unicode.lower()
                    if len(durum["hile_yazisi"]) > 20:
                        durum["hile_yazisi"] = durum["hile_yazisi"][-20:]
                        
                    if "next" in durum["hile_yazisi"]:
                        durum["hile_yazisi"] = ""
                        if durum["durum"] == "OYUN":
                            if durum["bolum"] < 3:
                                durum["bolum"]           += 1
                                durum["dalga"]            = 1
                                durum["dalga_spawn"]      = 0
                                durum["dalga_oldurulen"]  = 0
                                durum["dalga_bekleme"]    = 2.0
                                durum["dalga_hedef"]      = 15
                                durum["patron"]           = None
                                durum["patron_arenasi"]   = None
                                durum["mermiler"]         = []
                                durum["dusmanlar"]        = []
                                bolum_bildirimini_goster()
                                sarsinti_uygula(15.0, 0.7)
                            else:
                                durum["durum"] = "OPEL_ETKINLIGI"
                                durum["opel_sayaci"] = 80.0
                                durum["patron"] = None
                                durum["mermiler"] = []
                                durum["dusmanlar"] = []
                                patron_arenasini_kur(530.0)
                                arena = durum["patron_arenasi"]
                                durum["opel"] = {
                                    "x": arena["cx"],
                                    "y": arena["cy"] - 200,
                                    "hiz": 205.0,
                                    "yaricap": 25,
                                    "sapma_bekleme": 0.0,
                                    "aci_sapmasi": 0.0,
                                    "aci": 0.0,
                                }
                                sarsinti_uygula(15.0, 1.0)
                    
                    elif "boss" in durum["hile_yazisi"]:
                        durum["hile_yazisi"] = ""
                        durum["bolum"] = 3
                        durum["durum"] = "OPEL_ETKINLIGI"
                        durum["opel_sayaci"] = 90.0
                        durum["patron"] = None
                        durum["mermiler"] = []
                        durum["dusmanlar"] = []
                        patron_arenasini_kur(530.0)
                        arena = durum["patron_arenasi"]
                        durum["opel"] = {
                            "x": arena["cx"],
                            "y": arena["cy"] - 200,
                            "hiz": 205.0,
                            "yaricap": 25,
                            "sapma_bekleme": 0.0,
                            "aci_sapmasi": 0.0,
                            "aci": 0.0,
                        }
                        sarsinti_uygula(15.0, 1.0)

                if olay.key == pygame.K_ESCAPE:
                    if durum["ayarlar_acik"]:
                        durum["ayarlar_acik"] = False
                        durum["suruklenen"]   = None
                    elif durum["durum"] in ("OYUN", "OPEL_ETKINLIGI"):
                        durum["duraklatma_kaydi"] = durum["durum"]
                        durum["durum"]   = "DURAKLATILDI"
                        durum["sarsinti"] = {"guc": 0.0, "sure": 0.0}
                    elif durum["durum"] == "DURAKLATILDI":
                        durum["durum"] = durum.get("duraklatma_kaydi", "OYUN")
                    else:
                        calisiyor = False

        fps_limiti = ayarlar.get("fps_limiti", 60)
        ham_dt = saat.tick(fps_limiti) if fps_limiti > 0 else saat.tick()
        dt = min(ham_dt / 1000.0, 0.1)

        olcek_x = 1280 / ekran_genislik
        olcek_y = 720  / ekran_yukseklik
        fare_x, fare_y = pygame.mouse.get_pos()
        sanal_fare = (int(fare_x * olcek_x), int(fare_y * olcek_y))

        tuslar = pygame.key.get_pressed()
        oyun_guncelle(dt, tuslar, sanal_fare)

        simdiki_ekran = durum["durum"]
        if simdiki_ekran != onceki_ekran:
            if onceki_ekran == "DURAKLATILDI" and duraklama_muzigi:
                duraklama_muzigi.stop()
            if simdiki_ekran == "OYUN":
                if onceki_ekran == "DURAKLATILDI":
                    pygame.mixer.music.unpause()
                else:
                    muzik_cal(arkaplan_m)
            elif simdiki_ekran == "DURAKLATILDI":
                pygame.mixer.music.pause()
                if duraklama_muzigi:
                    duraklama_muzigi.play(-1)
            else:
                muzik_esleme = {
                    "GIRIS":  menu_m,
                    "YENILGI": kayip_m,
                    "YENILGI_OPEL": kayip_m,
                    "ZAFER":  zafer_m,
                    "ZAFER_OPEL": zafer_m,
                }
                muzik_cal(muzik_esleme.get(simdiki_ekran, menu_m))
        onceki_ekran = simdiki_ekran

        if durum["durum"] == "OYUN":
            kamerayi_guncelle(dt)
        if durum["durum"] == "GIRIS":
            menu_arkaplanini_ciz(sanal_ekran)
        else:
            oyun_sahnesini_ciz(sanal_ekran)

        arayuzu_ciz(sanal_ekran, sanal_fare[0], sanal_fare[1])

        if durum["durum"] != "GIRIS":
            fps_lbl = yazi_kucuk.render(f"FPS: {int(saat.get_fps())}", True, (120, 120, 120))
            sanal_ekran.blit(fps_lbl, (10, 10))

        if ekran_genislik != 1280 or ekran_yukseklik != 720:
            ekran.blit(pygame.transform.scale(sanal_ekran, (ekran_genislik, ekran_yukseklik)), (0, 0))
        else:
            ekran.blit(sanal_ekran, (0, 0))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()