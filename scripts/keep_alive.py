from playwright.sync_api import sync_playwright

URL = "https://visao360.streamlit.app"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(URL, wait_until="networkidle", timeout=60000)

    # Se aparecer o botão de acordar o app (em inglês ou português), clica nele
    botoes = [
        "button:has-text('Yes, get this app back up')",
        "button:has-text('Sim, vamos restaurar esse aplicativo')",
        "button:has-text('restaurar')",
    ]
    clicou = False
    for seletor in botoes:
        loc = page.locator(seletor)
        if loc.count() > 0 and loc.first.is_visible():
            loc.first.click()
            print(f"App estava dormindo. Cliquei em: {seletor}")
            page.wait_for_timeout(15000)
            clicou = True
            break

    if not clicou:
        # Mantém a página aberta por alguns segundos para o Streamlit registrar atividade
        page.wait_for_timeout(10000)
        print("App já estava acordado e carregou normalmente.")

    print("Título da página:", page.title())
    browser.close()
