"""Run with Python Playwright and Chrome against DayNote's local npm run dev preview."""
from playwright.sync_api import expect, sync_playwright


def height(element):
    return element.bounding_box()["height"]


def drag(page, pixels):
    handle = page.get_by_title("上下拖动调整备注高度")
    handle.scroll_into_view_if_needed()
    box = handle.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x, y + pixels, steps=6)
    page.mouse.up()


def verify(page):
    page.goto("http://127.0.0.1:1420/", wait_until="networkidle")
    page.get_by_text("练习演讲", exact=True).click()
    note = page.get_by_role("textbox", name="备注", exact=True)
    text = "\n".join(f"第 {i} 行，核对项目演示内容和完成要求。" for i in range(1, 61))
    note.fill(text)
    page.get_by_role("textbox", name="添加步骤").click()
    compact = height(note)
    assert 110 <= compact <= 120, compact

    note.click()
    assert height(note) == compact, "Focusing the text should only start editing"
    expand = page.get_by_role("button", name="展开备注", exact=True)
    restore = page.get_by_role("button", name="恢复备注高度", exact=True)
    expand.click()
    tall = height(note)
    assert 530 < tall < 600, f"Expected about 60% of the available list, got {tall}px"
    expect(restore).to_have_attribute("aria-expanded", "true")
    note.click()
    assert height(note) == tall
    # Selecting text beyond the bottom edge must not look like an outside click.
    box = note.bounding_box()
    page.mouse.move(box["x"] + 18, box["y"] + 14)
    page.mouse.down()
    page.mouse.move(box["x"] + 150, box["y"] + box["height"] + 14, steps=10)
    page.mouse.up()
    assert note.evaluate("n => n.selectionEnd > n.selectionStart")
    assert height(note) == tall, "Dragging a selection out of the note collapsed it"
    restore.click()
    assert height(note) == compact
    expect(expand).to_have_attribute("aria-expanded", "false")
    note.click()
    assert height(note) == compact
    expand.click()
    page.set_viewport_size({"width": 380, "height": 640})
    assert 260 < height(note) < 310, height(note)
    expect(page.get_by_title("上下拖动调整备注高度")).to_be_in_viewport(ratio=1, timeout=1500)
    expect(restore).to_be_in_viewport(ratio=1, timeout=1500)
    page.set_viewport_size({"width": 483, "height": 1126})
    assert height(note) == tall
    page.get_by_role("textbox", name="新事项").focus()
    assert height(note) == compact
    expect(note).to_have_value(text)

    # Click below the growing editor. Shrinking on mousedown would move the target.
    expand.click()
    note.click()
    page.get_by_text("确认下次会议时间", exact=True).click()
    expect(page.get_by_role("textbox", name="任务标题")).to_have_value("确认下次会议时间")
    page.get_by_text("练习演讲", exact=True).click()
    assert height(note) == compact
    expect(note).to_have_value(text)

    # Starting from either state should preserve the grab point and the user's text.
    drag(page, 90)
    assert abs(height(note) - compact - 90) < 2, height(note)
    expect(note).to_be_focused()
    page.get_by_role("textbox", name="添加步骤").focus()
    assert height(note) == compact
    expand.click()
    note.click()
    drag(page, -130)
    assert abs(height(note) - tall + 130) < 2, height(note)
    drag(page, 180)
    assert abs(height(note) - tall - 50) < 2, height(note)
    page.set_viewport_size({"width": 380, "height": 640})
    assert 300 < height(note) < 410, height(note)
    page.set_viewport_size({"width": 483, "height": 1126})
    page.get_by_role("textbox", name="新事项").click()
    assert height(note) == compact
    expect(note).to_have_value(text)

    # Allow a second headless tab to take real focus instead of emulating blur.
    session = page.context.new_cdp_session(page)
    session.send("Emulation.setFocusEmulationEnabled", {"enabled": False})
    expand.click()
    note.click()
    note.press("Alt+ArrowUp")
    assert abs(height(note) - tall + 24) < 2
    other = page.context.new_page()
    other.bring_to_front()
    expect(note).not_to_be_focused()
    assert height(note) == compact
    other.close()
    page.bring_to_front()
    assert height(note) == compact
    note.click()
    assert height(note) == compact
    expand.click()
    assert height(note) == tall

    # Even with the daily note open at the minimum window size, the control must
    # provide more reading space and let the user return to the original height.
    page.set_viewport_size({"width": 340, "height": 420})
    page.get_by_role("button", name="周五前准备项目演示。").click()
    small = height(note)
    expand.click()
    assert height(note) > small + 18
    expect(note).to_be_in_viewport(ratio=1, timeout=1500)
    restore.click()
    assert height(note) == small


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        try:
            page = browser.new_context(viewport={"width": 483, "height": 1126}).new_page()
            page.set_default_timeout(4000)
            verify(page)
            print("Task note interactions passed")
        finally:
            browser.close()
