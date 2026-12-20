"""First-run coach + start-screen control hint + level-1 ease-in (v0.3.22).

Checks (390x844 touch, zh):
  1. start screen shows a control hint line
  2. on a fresh device the first play shows the coach and the snake does NOT move until the first input
  3. first steer clears the coach, sets localStorage cyberSnake.coach, and the snake starts moving
  4. second play (after reload) shows no coach
  5. level 1 tick interval is 0.17 s; level 2 resumes the original 0.155 s curve
"""
from __future__ import annotations
import sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:18940/cyber-snake/'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
fails = []
def check(ok, msg):
    print(('ok   ' if ok else 'FAIL ') + msg, flush=True)
    if not ok: fails.append(msg)

with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    c = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = c.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL + '?lang=zh', wait_until='domcontentloaded')
    pg.wait_for_selector('#screen-start .title', timeout=60000)
    pg.evaluate('localStorage.clear()')
    pg.reload(wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_selector('#screen-start .title', timeout=60000)
    pg.wait_for_timeout(600)

    # 1. start-screen hint
    hint = pg.evaluate("""() => {
      const h = document.querySelector('#screen-start .snake-hint');
      if (!h) return null;
      const vis = [...h.children].filter(e => getComputedStyle(e).display !== 'none');
      return vis.map(e => e.textContent.trim());
    }""")
    print('start hint (visible):', hint)
    check(bool(hint) and any('滑動' in t for t in hint), 'start screen shows a touch control hint')

    pg.click('#btn-start')
    pg.wait_for_function("() => __snake.state === 'playing'", timeout=15000)

    # 2. coach is up and the snake does not move
    st = pg.evaluate("() => ({coach:__snake.coach, vis:!document.getElementById('coach').classList.contains('hidden'), head:{...__snake.game.snake[0]}, acc:__snake.game.acc})")
    print('on start:', st)
    check(st['coach'] and st['vis'], 'first play shows the coach')
    pg.wait_for_timeout(3000)
    st2 = pg.evaluate("() => ({state:__snake.state, coach:__snake.coach, head:{...__snake.game.snake[0]}, len:__snake.length, score:__snake.score, lv:__snake.level})")
    print('after 3s idle:', st2)
    check(st2['state'] == 'playing' and st2['head'] == st['head'] and st2['score'] == 0, 'snake waits (no movement, no death) while the coach is up')

    # 3. first steer clears the coach and starts the game
    pg.keyboard.press('ArrowRight')
    pg.wait_for_timeout(400)
    st3 = pg.evaluate("() => ({coach:__snake.coach, flag:localStorage.getItem('cyberSnake.coach'), dir:__snake.game.dir})")
    print('after ArrowRight:', st3)
    check(not st3['coach'] and st3['flag'] == '1', 'first steer clears the coach and is remembered')
    try:
        pg.wait_for_function("() => __snake.length > 0 && (__snake.game.snake[0].x !== 10 || __snake.game.snake[0].z !== 15)", timeout=60000)
    except Exception:
        pass  # the head check below reports the failure
    st4 = pg.evaluate("() => ({state:__snake.state, head:{...__snake.game.snake[0]}, len:__snake.length})")
    print('after steer (head moved):', st4)
    check(st4['head'] != st['head'], 'snake moves after the first steer')
    check(pg.evaluate("() => document.getElementById('coach').classList.contains('hidden')"), 'coach overlay is hidden')

    # 4. second play: no coach
    pg.reload(wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_selector('#screen-start .title', timeout=60000)
    pg.wait_for_timeout(500)
    pg.click('#btn-start')
    pg.wait_for_function("() => __snake.state === 'playing'", timeout=15000)
    again = pg.evaluate("() => ({coach:__snake.coach, vis:!document.getElementById('coach').classList.contains('hidden')})")
    print('second play:', again)
    check(not again['coach'] and not again['vis'], 'second play shows no coach')

    # 5. level-1 ease-in speed curve
    iv = pg.evaluate("() => ({l1:__snake.game.interval})")
    pg.evaluate('__snake.game.level = 1; __snake.game.levelUp()')  # level 2
    iv2 = pg.evaluate("() => ({l2:__snake.game.interval})")
    print('interval L1/L2:', iv, iv2)
    check(abs(iv['l1'] - 0.17) < 1e-6, 'level 1 interval = 0.17 s')
    check(abs(iv2['l2'] - 0.155) < 1e-6, 'level 2 interval = 0.155 s')

    check(len(errs) == 0, f'zero console errors {errs[:3]}')
    c.close(); b.close()

print(f'\n{len(fails)} FAILED' if fails else '\nALL PASSED')
raise SystemExit(1 if fails else 0)
