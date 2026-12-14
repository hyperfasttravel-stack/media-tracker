import pytest
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8000"

@pytest.fixture(scope="module")
def logged_page():
    js_errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.on("pageerror", lambda err: js_errors.append(str(err)))
        page.goto(BASE_URL)
        page.wait_for_timeout(400)

        if page.locator("#token-modal").is_visible():
            page.fill("#inp-auth-email", "fast_travel@bk.ru")
            page.fill("#inp-auth-pass", "123456")
            page.click("button:has-text('Войти / Создать')")
            page.wait_for_selector("#token-modal", state="hidden", timeout=15000)

        page.wait_for_timeout(1500)
        yield page, js_errors

        browser.close()

def test_01_no_js_syntax_errors(logged_page):
    _, js_errors = logged_page
    assert not js_errors, f"Ошибки JS на странице: {js_errors}"

def test_02_profile_loaded(logged_page):
    page, _ = logged_page
    assert page.locator("#ui-username").inner_text().strip() != ""
    assert "Уровень" in page.locator("#ui-level").inner_text()

@pytest.mark.parametrize("tab_label", ["Все просмотры", "Аниме", "Сериалы", "Фильмы"])
def test_03_media_tabs_switch(logged_page, tab_label):
    page, _ = logged_page
    page.click(f".tab:has-text('{tab_label}')")
    assert page.locator("#view-media").is_visible()

def test_04_achievements_tab(logged_page):
    page, _ = logged_page
    page.click(".tab:has-text('Ачивки')")
    assert page.locator("#view-achievements").is_visible()
    assert page.locator(".ach-card").count() >= 18

def test_05_account_modal_opens_and_closes(logged_page):
    page, _ = logged_page
    page.click(".topbar button:has-text('Аккаунт'), .topbar button:has-text('Токен')")
    assert page.locator("#token-modal").is_visible(), "Окно аккаунта не открылось"
    page.click("#token-modal button:has-text('Закрыть')")
    assert not page.locator("#token-modal").is_visible()

def test_06_add_watch_modal_opens(logged_page):
    page, _ = logged_page
    page.click("button:has-text('Записать просмотр')")
    assert page.locator("#add-modal").is_visible(), "Модалка записи просмотра (#add-modal) не найдена или не открылась"

def test_07_submit_watch_and_get_xp(logged_page):
    page, _ = logged_page
    if not page.locator("#add-modal").is_visible():
        page.click("button:has-text('Записать просмотр')")
    page.fill("#inp-raw-title", "Магическая битва 1 сезон 2 серия")
    page.click("#btn-submit-watch")
    page.wait_for_selector("#add-modal", state="hidden", timeout=5000)
    page.click(".tab:has-text('Все просмотры')")
    assert "Магическая битва" in page.locator("#view-media").inner_text()

def test_08_review_modal_and_save(logged_page):
    page, _ = logged_page
    rev_btns = page.locator("#view-media button:has-text('Оценка')")
    assert rev_btns.count() > 0, "Нет карточек для проверки отзыва"
    rev_btns.first.click()
    assert page.locator("#rev-modal").is_visible(), "Модалка отзыва (#rev-modal) не открылась"
    page.fill("#rev-rating", "9")
    page.fill("#rev-note", "Автотест Playwright")
    page.click("#rev-modal button:has-text('Сохранить отзыв')")
    page.wait_for_selector("#rev-modal", state="hidden", timeout=5000)
    assert "9/10" in page.locator("#view-media").inner_text()
