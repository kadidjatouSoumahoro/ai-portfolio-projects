"""Optional local browser integration test (requires playwright + Chromium)."""
from pathlib import Path
import tempfile, json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path="/usr/bin/chromium",headless=True,args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1280,"height":920},accept_downloads=True)
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto((ROOT/"Cognitive_AI_Benchmark.html").as_uri())
    page.locator("#model").fill("Test local")
    page.locator("#model").press("Tab")
    test=page.locator("#testselect").input_value()
    page.locator("#raw").fill("VERDICT: INSUFFISANT\nJUSTIFICATION: Test technique.\nVERIFICATION: Test technique.")
    page.locator("#record").click()
    assert "1 / 14 réponses" in page.locator("#app").inner_text()
    page.get_by_role("button",name="Évaluer",exact=True).click()
    page.get_by_role("button",name="Afficher le corrigé").click()
    page.locator("#reason").select_option("2")
    page.locator("#check").select_option("1")
    page.locator("#saveReview").click()
    page.get_by_role("button",name="Comparer",exact=True).click()
    assert "3.00" in page.locator("#app").inner_text()
    with page.expect_download() as info:
        page.get_by_role("button",name="Exporter les preuves JSON").click()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"session.json";info.value.save_as(path)
        s=json.loads(path.read_text());assert s["observations"][0]["test_id"]==test
        assert s["observations"][0]["reason_score"]==2
    page.get_by_role("button",name="Collecter",exact=True).click()
    page.on("dialog",lambda dialog:dialog.accept())
    page.locator("#file").set_input_files(str(ROOT/"data/demo_simulation.json"))
    page.get_by_role("button",name="Comparer",exact=True).click()
    assert "SIMULATION A" in page.locator("#app").inner_text()
    assert "28" in page.locator(".kpi").inner_text()
    assert "Simulation pédagogique" in page.locator("#banner").inner_text()
    page.screenshot(path="/tmp/cognitive-dashboard-test.png",full_page=True)
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path="/tmp/cognitive-dashboard-mobile.png",full_page=True)
    page.get_by_role("button",name="Collecter",exact=True).click()
    page.screenshot(path="/tmp/cognitive-collect-mobile.png",full_page=True)
    assert not errors,errors
    browser.close()
    print("Dashboard : collecte, revue, export, import simulation, comparaison, mobile OK.")
