# tests/thz_ablation.py
import math, csv, sys, os
from phy.large_scale_fading import _thz_subband_freqs
from utils import config
from types import SimpleNamespace # SimpleNamespace import'u üste taşındı

# --- Makale (3)-(8) ile uyumlu parametreler ---
# THz merkez/bant (uygun sabitleri config'te tuttuysan oradan çekilecek)
# Girişim yok; ana lob hizalı kazançlar:
def thz_sinr_db(d_m, alpha_per_m, subband_idx=0):
    c   = config.LIGHT_SPEED
    W   = config.THZ_TOTAL_BW_HZ
    M   = config.THZ_NUM_SUBBANDS
    fm  = _thz_subband_freqs()[subband_idx]
    P   = config.THZ_TX_POWER_W                # alt-band başına güç
    Gt  = config.THZ_GTX_MAX_LINEAR            # ana lob
    Gr  = config.THZ_GRX_MAX_LINEAR            # ana lob
    Wm  = W / M
    N0  = config.THZ_NOISE_PSD_W_HZ * Wm

    d   = max(d_m, 0.1)
    # (3): h_m(d)
    h   = (c**2)/((4*math.pi*fm)**2) * (d**-2) * math.exp(-alpha_per_m*d)
    # (7): SINR (girişim yok: I_agg = 0)
    S   = P * Gt * Gr * h
    eta = S / (N0 + 1e-30)
    return 10*math.log10(max(eta, 1e-30))

def main(output_filename="thz_ablation_direct.csv"):
    """
    --grid komutuyla çağrılan ana fonksiyon.
    SINR değerlerini hesaplar ve belirtilen CSV dosyasına yazar.
    """
    # Deney ızgarası
    alphas = [0.0, 0.002, 0.01]
    dists  = [50, 100, 150, 200]

    # config THZ modunda olduğundan emin ol
    setattr(config, "MAC_MODE", "THZ")

    print(f"Veriler '{output_filename}' dosyasına yazılacak...")

    # --- YENİ EKLENEN BÖLÜM ---
    # Dosyayı yazmadan önce bulunduğu dizinin var olduğundan emin ol
    try:
        # Çıktı dizinini al (örn: 'out')
        output_dir = os.path.dirname(output_filename)
        # Eğer bir dizin yolu belirtilmişse (örn: 'out/' gibi)
        if output_dir:
            # Dizin yoksa oluştur (varsa hiçbir şey yapma)
            os.makedirs(output_dir, exist_ok=True) 
    except OSError as e:
        print(f"HATA: '{output_dir}' dizini oluşturulamadı.")
        print(f"Detay: {e}")
        return # Dizin oluşturulamazsa fonksiyondan çık
    # --- YENİ BÖLÜM SONU ---

    # Dosya yazma işlemi
    try:
        with open(output_filename, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["alpha_per_m", "distance_m", "sinr_db"])
            for a in alphas:
                for d in dists:
                    sinr = thz_sinr_db(d, a)
                    w.writerow([a, d, f"{sinr:.4f}"])
                    print(f"alpha={a:.4f}  d={d:4d} m  ->  SINR = {sinr:.2f} dB")
        
        print(f"Yazma işlemi tamamlandı. Dosya: {output_filename}")
        
    except IOError as e:
        # Hata mesajını güncelledik çünkü dizin kontrolünü artık kod yapıyor
        print(f"HATA: Dosya yazılamadı! '{output_filename}'")
        print(f"Detay: {e}")
        print("Lütfen dosya yazma izinlerinizi kontrol edin.")
# ================== SUBBAND ISOLATION / INTERFERENCE TEST ==================
# İki verici (TX0, TX1) ve bir alıcı (RX). TX0->RX linkinin SINR'ını ölçüyoruz.
# Senaryo A: TX1 aynı subband'da (girişim var)
# Senaryo B: TX1 farklı subband'da (girişim yok ~ sadece gürültü)

from phy.large_scale_fading import _thz_sinr_linear # Bu import zaten vardı, yeri OK

def _db(x):
    return 10.0 * math.log10(max(x, 1e-30))

def subband_isolation_test(d_main=150.0, d_int=150.0, subband_idx=0):
    """
    d_main : TX0->RX mesafesi (m)
    d_int  : TX1->RX mesafesi (m)
    subband_idx : TX0 için kullanılan subband indeksi (0..M-1)
    """

    # --- Dummy sim + drone şablonu (yalnızca .coords, .identifier ve .simulator gerekli) ---
    sim = SimpleNamespace()
    rx  = SimpleNamespace(identifier=99, coords=(0.0, 0.0, 20.0), simulator=sim)
    tx0 = SimpleNamespace(identifier=0,  coords=(d_main, 0.0, 20.0), simulator=sim)
    tx1 = SimpleNamespace(identifier=1,  coords=(0.0,  d_int, 20.0), simulator=sim)
    sim.drones = {0: tx0, 1: tx1, 99: rx}

    # --- Senaryo A: aynı subband -> aktif girişimci listesine TX1'i koy ---
    eta_lin_A = _thz_sinr_linear(tx0, rx, subband_idx=subband_idx,
                                 active_tx_same_subband_ids=[tx1.identifier])
    eta_db_A  = _db(eta_lin_A)

    # --- Senaryo B: farklı subband -> aktif girişimci listesi boş (yalnızca gürültü) ---
    eta_lin_B = _thz_sinr_linear(tx0, rx, subband_idx=subband_idx,
                                 active_tx_same_subband_ids=[])
    eta_db_B  = _db(eta_lin_B)

    print(f"[Subband Isolation] d_main={d_main:.0f} m, d_int={d_int:.0f} m, subband={subband_idx}")
    print(f"  Same-subband    (with interferer) : SINR = {eta_db_A:6.2f} dB")
    print(f"  Different-subband (no interferer) : SINR = {eta_db_B:6.2f} dB")
    print(f"  Δ (diff - same)                  : {eta_db_B - eta_db_A:6.2f} dB")

    # Basit bir güvenlik kontrolü: aynı subband’da SINR daha düşük olmalı
    if eta_db_B <= eta_db_A:
        print("WARNING: Beklenen fark oluşmadı. Parametrelerini (gürültü PSD, TX gücü, kazançlar) kontrol et.")
    return eta_db_A, eta_db_B

# ================== CLI KANCASI ==================
# `python -m tests.thz_ablation --interf` veya `--grid` ile çalıştırmak için
if __name__ == "__main__":
    
    # Argümanları küçük harfe çevirerek kontrolü kolaylaştır
    # Orijinal sys.argv'i de sakla, çünkü dosya yolu büyük/küçük harf duyarlı olabilir
    args_lower = [arg.strip().lower() for arg in sys.argv]

    if "--grid" in args_lower:
        # --- --grid çalıştırılıyor ---
        output_file = "thz_ablation_direct.csv" # Varsayılan dosya adı
        
        # --csv argümanını ve değerini bul
        try:
            # --csv'nin indeksini küçük harfli listede bul
            csv_index_lower = args_lower.index("--csv")
            # Dosya adını orijinal (büyük/küçük harf duyarlı) listeden al
            output_file = sys.argv[csv_index_lower + 1]
        except (ValueError, IndexError):
            # --csv bulunamazsa veya sonrası boşsa
            print(f"Uyarı: '--csv' argümanı bulunamadı veya hatalı.")
            print(f"Varsayılan dosya adı '{output_file}' kullanılacak.")
        
        # main() fonksiyonunu yakalanan dosya adıyla çağır
        main(output_filename=output_file)

    elif "--interf" in args_lower:
        # --- --interf çalıştırılıyor ---
        print("[Interference Test] Başlatılıyor...")
        subband_isolation_test(d_main=150, d_int=150, subband_idx=0)
        subband_isolation_test(d_main=100, d_int=100, subband_idx=0)
        subband_isolation_test(d_main=200, d_int=100, subband_idx=0)
        print("[Interference Test] Tamamlandı.")
    
    else:
        # Hiç argüman verilmezse veya tanınmazsa
        print("Kullanım Hatası! Geçerli bir argüman belirtilmedi.")
        print("Kullanılabilir argümanlar:")
        print("  --grid [--csv <dosya_adı>] : SINR ızgara deneyini çalıştırır.")
        print("    (Ör: python -m tests.thz_ablation --grid --csv out/cap_sweep.csv)")
        print("")
        print("  --interf                   : Subband izolasyon testini çalıştırır.")
        print("  (Ör: python -m tests.thz_ablation --interf)")