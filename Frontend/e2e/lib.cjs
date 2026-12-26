// Shared helpers for the browser tests. See ../README.md for how to run them.
const path = require('path')
const { chromium } = require('playwright')
const assert = require('assert')
const BASE = 'http://localhost:5173'
exports.assert = assert
exports.BASE = BASE
exports.SCREENSHOTS = path.join(__dirname, 'screenshots')
exports.run = async (fn) => {
  const browser = await chromium.launch()
  const problems = []
  const open = async (opts = {}) => {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, ...opts })
    const page = await ctx.newPage()
    page.setDefaultTimeout(5000)
    page.on('pageerror', e => problems.push('pageerror ' + e.message))
    page.on('console', m => m.type() === 'error' && problems.push('console ' + m.text()))
    page.login = async (email) => {
      await page.goto(BASE + '/login'); await page.getByLabel('Email').fill(email)
      await page.getByLabel('Password').fill('demo-password')
      await page.getByRole('main').getByRole('button', { name: 'Sign in' }).click()
      await page.getByRole('button', { name: 'Sign out' }).waitFor()
    }
    page.overflow = () => page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
    return page
  }
  try { await fn(open); console.log('OK') } catch (e) { console.log('FAIL', e.stack.slice(0, 900)); process.exitCode = 1 }
  finally { if (problems.length) console.log('browser problems:', [...new Set(problems)].join('\n')); await browser.close() }
}
