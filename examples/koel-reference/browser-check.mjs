import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'

const php = `http://127.0.0.1:${process.env.KOEL_PHP_PORT || 18089}`
const rust = `http://127.0.0.1:${process.env.KOEL_RUST_PORT || 18090}/play`

function mediaPath(url) {
  const address = new URL(url)
  return address.origin === php && address.pathname.startsWith('/play/')
}

async function exercise(browser, useRust) {
  const page = await browser.newPage({ serviceWorkers: 'block' })
  let delegated = 0
  let unsignedPath
  let acceptedRange

  try {
    if (useRust) {
      await page.route(mediaPath, async route => {
        const incoming = route.request()
        const authorization = await page.request.head(incoming.url(), { maxRedirects: 0 })
        if (authorization.status() !== 200) {
          await route.fulfill({ response: authorization })
          return
        }

        const range = incoming.headers().range
        const outgoing = await page.request.fetch(rust, {
          method: incoming.method(),
          headers: range ? { Range: range } : {},
        })
        delegated += 1
        if (range && outgoing.status() === 206) acceptedRange = range
        unsignedPath = new URL(incoming.url()).pathname
        await route.fulfill({ response: outgoing })
      })
    }

    await page.goto(php)
    await page.getByPlaceholder('Your email address').fill('admin@koel.dev')
    await page.getByPlaceholder('Your password').fill('KoelIsCool')
    await page.getByTestId('submit').click()
    await page.getByText('Migration Lab', { exact: true }).first().click()
    await page.getByTestId('song-item').filter({ hasText: 'tone' }).dblclick()

    await page.waitForFunction(() => {
      const audio = document.querySelector('#audio-player')
      return audio && audio.currentTime > 0.1 && audio.duration === 8
    }, null, { timeout: 10_000 })
    await page.locator('#audio-player').evaluate(audio => { audio.currentTime = 5.5 })
    const settled = await page.waitForFunction(() => {
      const audio = document.querySelector('#audio-player')
      return !audio.seeking && !audio.paused && audio.currentTime >= 5.5 && audio.currentTime
    }, null, { timeout: 10_000 })
    const seekTime = await settled.jsonValue()
    const advanced = await page.waitForFunction(start => {
      const audio = document.querySelector('#audio-player')
      return !audio.seeking && !audio.paused && audio.currentTime >= start + 0.2 && audio.currentTime
    }, seekTime, { timeout: 10_000 })
    const playTime = await advanced.jsonValue()

    if (useRust) {
      assert.ok(delegated > 0 && unsignedPath, 'No media request reached Rust')
      assert.ok(acceptedRange, 'No browser Range request received HTTP 206 from Rust')
      const before = delegated
      const status = await page.evaluate(async path => (await fetch(path)).status, unsignedPath)
      assert.equal(status, 401)
      assert.equal(delegated, before, 'The unsigned request must stop at PHP')
    }

    const label = useRust ? 'Koel Vue with test routing to Rust' : 'Original Koel Vue and PHP'
    console.log(`${label}: 8s WAV, seek to 5.5s, playback advanced from ${seekTime.toFixed(3)}s to ${playTime.toFixed(3)}s`)
    if (useRust) {
      console.log(`Rust returned HTTP 206 for ${acceptedRange}`)
      console.log('Unsigned request stopped at PHP with HTTP 401')
    }
  } finally {
    await page.close()
  }
}

const browser = await chromium.launch({ channel: 'chrome', headless: true })
try {
  await exercise(browser, false)
  await exercise(browser, true)
} finally {
  await browser.close()
}
