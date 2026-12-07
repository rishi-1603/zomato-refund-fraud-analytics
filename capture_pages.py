import asyncio
from playwright.async_api import async_playwright

async def capture_all_pages():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={'width': 1440, 'height': 900})
        await page.goto('http://localhost:8501', wait_until='networkidle', timeout=60000)
        await page.wait_for_timeout(3000)
        
        # Capture all 5 pages
        nav_items = ['1 Overview', '2 Refunds', '3 Risk review', '4 Operations', '5 Method']
        
        for i, item in enumerate(nav_items):
            # Click nav button
            btn = page.locator(f'button:has-text("{item}")')
            await btn.click()
            await page.wait_for_timeout(2000)
            
            # Capture desktop
            await page.screenshot(path=f'screenshots/page_{i+1}_{item.replace(" ", "_")}_1440.png', full_page=True)
            print(f'Captured page {i+1}: {item} (1440)')
            
            # Capture tablet
            await page.set_viewport_size({'width': 1024, 'height': 768})
            await page.wait_for_timeout(1000)
            await page.screenshot(path=f'screenshots/page_{i+1}_{item.replace(" ", "_")}_1024.png', full_page=True)
            
            # Capture mobile
            await page.set_viewport_size({'width': 375, 'height': 667})
            await page.wait_for_timeout(1000)
            await page.screenshot(path=f'screenshots/page_{i+1}_{item.replace(" ", "_")}_375.png', full_page=True)
            
            # Back to desktop
            await page.set_viewport_size({'width': 1440, 'height': 900})
        
        await browser.close()

asyncio.run(capture_all_pages())