"""Record the local simulation. It is labelled throughout; no live APIs are used."""
import asyncio
import os
import subprocess
import tempfile
from pathlib import Path
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]

async def run():
    os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH','/private/tmp/shikayat-playwright')
    with tempfile.TemporaryDirectory() as temp:
        async with async_playwright() as p:
            browser=await p.chromium.launch(headless=True,slow_mo=120)
            context=await browser.new_context(viewport={'width':1440,'height':900},record_video_dir=temp,record_video_size={'width':1440,'height':900})
            page=await context.new_page()
            await page.goto('http://127.0.0.1:8765/',wait_until='domcontentloaded')
            await page.get_by_text('Simulation · no live changes',exact=False).wait_for()
            async def caption(text,seconds=7):
                await page.evaluate('''text=>{let b=document.getElementById('caption');if(!b){b=document.createElement('div');b.id='caption';Object.assign(b.style,{position:'fixed',bottom:'0',left:'0',right:'0',padding:'18px',background:'rgba(4,8,16,.95)',color:'white',font:'24px Arial',textAlign:'center',zIndex:'9999'});document.body.appendChild(b)}b.textContent=text}''',text)
                await page.wait_for_timeout(seconds*1000)
            await caption('FlagRescue: investigate an incident and review a flag change. This walkthrough is simulated.')
            await caption('The new checkout has 56 failures out of 200, versus 8 out of 200 in the control.')
            await caption('These are fictional observations. Correlation does not establish causation.',9)
            await page.get_by_role('button',name='Review simulated containment plan ↗').click()
            await caption('Review the exact before and after state and a rollback instruction.',9)
            await page.get_by_role('textbox',name='Type approval phrase').fill('checkout_test OFF')
            await caption('A human types the exact approval phrase. Nothing changes before approval.')
            await page.get_by_role('button',name='Approve change').click()
            await caption('Simulated change verified. No Flagsmith or AI call was made in this recording.',9)
            await page.get_by_role('button',name='Enable checkout ↗').click()
            await page.get_by_role('button',name='Create a change plan ↗').click()
            await page.get_by_role('textbox',name='Type approval phrase').fill('checkout_test ON')
            await page.get_by_role('button',name='Approve change').click()
            await caption('The reverse change also requires approval. Live integration verification is pending.',9)
            video=page.video
            await context.close()
            subprocess.run(['ffmpeg','-y','-loglevel','error','-i',await video.path(),'-c:v','libx264','-preset','veryfast','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart',str(ROOT/'demo'/'flagflight-demo.mp4')],check=True)
            await browser.close()

if __name__=='__main__':
    asyncio.run(run())
