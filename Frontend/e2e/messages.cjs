const { run, assert, BASE, SCREENSHOTS } = require('./lib.cjs'); const D = SCREENSHOTS
run(async open => {
  const a = await open(); await a.login('anna@demo.edu')
  await a.locator('.badge').filter({ hasText: '1' }).waitFor()
  await a.getByRole('link', { name: /^Messages/ }).click(); await a.getByText('1 unread', { exact: true }).waitFor(); await a.screenshot({ path: D + '/messages.png' })
  await a.getByRole('link', { name: 'Pantry' }).click(); await a.getByText('Hi Anna').waitFor(); await a.locator('.badge').waitFor({ state: 'detached', timeout: 2000 })
  await a.getByLabel('Your message').fill('Thursday at 10?\nI am free all day.'); await a.getByRole('button', { name: 'Send' }).click(); await a.locator('.chat li').nth(1).waitFor()
  assert.equal(await a.getByLabel('Your message').inputValue(), '')
  const s = await open({ viewport: { width: 360, height: 740 } }); await s.login('hello@pantry.app'); await s.goto(BASE + '/notices'); await s.getByRole('link', { name: 'Frontend developer' }).click()
  await s.getByRole('main').getByRole('link', { name: 'Messages' }).click(); await s.getByText('Thursday at 10?').waitFor(); assert(await s.overflow() <= 0)
  await s.getByLabel('Your message').fill('Deal!'); await s.getByRole('button', { name: 'Send' }).click()
  await a.getByText('Deal!').waitFor({ timeout: 9000 })   // arrives without reloading
  await a.screenshot({ path: D + '/chat.png' }); await a.goto(BASE + '/messages'); await a.getByText('Deal!').waitFor(); await a.waitForTimeout(300); assert.equal(await a.locator('.badge').count(), 0)
  // long history: paging back shows every message exactly once
  await a.evaluate(async () => { const t = localStorage.getItem('studentplace.token'); const h = { Authorization: 'Bearer ' + t, 'Content-Type': 'application/json' }
    const [c] = await (await fetch('http://localhost:8000/api/v1/conversations', { headers: h })).json()
    for (let i = 0; i < 110; i++) await fetch(`http://localhost:8000/api/v1/applications/${c.application.id}/messages`, { method: 'POST', headers: h, body: JSON.stringify({ body: 'n' + i }) }) })
  await a.getByRole('link', { name: 'Pantry' }).click(); await a.waitForFunction(() => document.querySelectorAll('.chat li').length === 50)
  await a.getByRole('button', { name: 'Show older' }).click(); await a.waitForFunction(() => document.querySelectorAll('.chat li').length === 100)
  await a.getByRole('button', { name: 'Show older' }).click(); await a.waitForFunction(() => document.querySelectorAll('.chat li').length === 113)
  assert.equal(await a.getByRole('button', { name: 'Show older' }).count(), 0)
})
