from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchElementException
from bs4 import BeautifulSoup
import datetime, re, time, os, sys

# ----------------- CONFIG -----------------
chromedriver_path = r"D:\Code\Python\Laporan briefing\chromedriver-win64\chromedriver.exe"
user_data_dir = r"D:\Code\Python\ChromeSelenium"
group_name = "4DX Susut 6.20 %"   # ganti sesuai nama grup
max_scroll_attempts = 120
scroll_pause = 0.8
# ------------------------------------------

if not os.path.exists(chromedriver_path):
    raise FileNotFoundError(f"Chromedriver tidak ditemukan: {chromedriver_path}")

options = Options()
options.add_argument(f'--user-data-dir={user_data_dir}')
options.add_argument("--start-maximized")
options.add_argument("--no-first-run")
options.add_argument("--no-default-browser-check")
options.add_argument("--disable-session-crashed-bubble")
options.add_experimental_option("detach", True)  # biar browser tetap terbuka

service = Service(executable_path=chromedriver_path)
driver = webdriver.Chrome(service=service, options=options)

driver.get("https://web.whatsapp.com/")
WebDriverWait(driver, 60).until(EC.presence_of_element_located((By.ID, "side")))
print("✅ WhatsApp Web siap (login OK)")

# === membuka grup ===
search_box = WebDriverWait(driver, 20).until(
    EC.presence_of_element_located((By.XPATH,
        "//div[@role='textbox' and (@aria-label='Cari input kotak teks' or @aria-placeholder='Cari atau mulai chat baru')]"))
)
ActionChains(driver).move_to_element(search_box).click().perform()
time.sleep(0.25)
ActionChains(driver).key_down(Keys.CONTROL).send_keys('a').key_up(Keys.CONTROL).send_keys(Keys.DELETE).perform()
time.sleep(0.25)
ActionChains(driver).send_keys(group_name).perform()

group = WebDriverWait(driver, 20).until(EC.element_to_be_clickable((By.XPATH, f"//span[@title='{group_name}']")))
group.click()
print(f"✅ Masuk grup: {group_name}")
WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.CSS_SELECTOR, ".copyable-text")))

# =========================
# fungsi: temukan panel pesan
# =========================
def find_message_panel():
    # coba beberapa selector yang umum untuk panel chat
    selectors = [
        "div[data-testid='conversation-panel-messages']",
        "div[data-testid='conversation-panel']",
        "div[role='region']",
        "#main"
    ]
    for sel in selectors:
        try:
            el = driver.find_element(By.CSS_SELECTOR, sel)
            if el.is_displayed():
                return el
        except Exception:
            continue
    # fallback: pilih elemen pesan pertama sebagai target fokus
    try:
        return driver.find_element(By.CSS_SELECTOR, ".copyable-text")
    except Exception:
        return None

panel = find_message_panel()
if not panel:
    print("⚠️ Peringatan: panel pesan tidak ditemukan. PAGE_UP mungkin akan dikirim ke window umum.")
else:
    print("✅ Panel pesan ditemukan. Mengirim PAGE_UP ke panel ini.")

# =========================
# fungsi: scroll up menggunakan PAGE_UP
# =========================
def pageup_scroll(panel_elem, max_attempts=40, pause=0.8):
    last_count = -1
    stable = 0
    for i in range(max_attempts):
        try:
            # pastikan panel terlihat & fokus
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", panel_elem)
            time.sleep(0.12)
        except Exception:
            pass

        # buat ActionChains baru tiap iterasi (lebih handal)
        try:
            actions = ActionChains(driver)
            actions.move_to_element(panel_elem).click().send_keys(Keys.PAGE_UP).perform()
        except Exception:
            # fallback: kirim PAGE_UP ke body jika gagal fokus ke panel
            try:
                ActionChains(driver).send_keys(Keys.PAGE_UP).perform()
            except Exception:
                pass

        time.sleep(pause)

        # debug: hitung jumlah elemen pesan yang ter-load
        try:
            msgs = driver.find_elements(By.CSS_SELECTOR, ".copyable-text")
            curr_count = len(msgs)
            print(f"[{i+1}/{max_attempts}] loaded messages: {curr_count}")
            if curr_count == last_count:
                stable += 1
            else:
                stable = 0
            last_count = curr_count
        except Exception as e:
            print(f"[{i+1}] Error membaca pesan: {e}")

        # jika tidak ada penambahan pesan selama beberapa iterasi, bisa asumsikan sudah sampai top
        if stable >= 6 and i > 6:
            print("ℹ️ Tidak ada pesan baru setelah beberapa scroll — kemungkinan sudah di bagian atas yang dimuat.")
            break

    print("🔚 Selesai PAGE_UP loop.")

# jalankan scroll (hanya lakukan jika panel ditemukan, jika tidak tetap coba ke body)
if panel:
    pageup_scroll(panel, max_attempts=max_scroll_attempts, pause=scroll_pause)
else:
    # fallback: kirim PAGE_UP ke body
    for i in range(max_scroll_attempts):
        try:
            ActionChains(driver).send_keys(Keys.PAGE_UP).perform()
        except:
            pass
        print(f"[fallback PAGE_UP] iterasi {i+1}")
        time.sleep(scroll_pause)
    print("🔚 Selesai fallback PAGE_UP loop.")


# === membiarkan browser tetap terbuka ===    
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("Menutup browser...")
    driver.quit()
    sys.exit(0)
