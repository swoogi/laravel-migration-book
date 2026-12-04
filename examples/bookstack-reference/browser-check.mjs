import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { chromium } from 'playwright-core'

const php = `http://127.0.0.1:${process.env.BOOKSTACK_PHP_PORT || '18101'}`
const go = `http://127.0.0.1:${process.env.BOOKSTACK_GO_PORT || '18102'}`
const fixture = JSON.parse(await readFile(new URL('.results/pages.json', import.meta.url), 'utf8'))
const source = JSON.parse(await readFile(new URL('.results/source.json', import.meta.url), 'utf8'))
const accounts = {
  editor: ['editor@example.test', 'EditorLab-2026!'],
  reader: ['reader@example.test', 'ReaderLab-2026!'],
}

function pagePath(slug) {
  return `/books/${fixture.book_slug}/page/${slug}`
}

async function login(page, base, role) {
  await page.goto(`${base}/login`)
  const email = page.locator('input[name="email"]')
  await email.fill(accounts[role][0])
  await page.locator('input[name="password"]').fill(accounts[role][1])
  await page.locator('form').filter({ has: email }).locator('button:not([type]), button[type="submit"]').click()
  await page.waitForURL(url => url.pathname !== '/login')
}

async function confirmVisibleLinks(page, base, address, expected, scope = 'body') {
  assert.equal((await page.goto(base + address)).status(), 200)
  for (const item of fixture.pages) {
    const links = page.locator(scope).locator(`a[href*="${pagePath(item.slug)}"]`)
    assert.equal((await links.count()) > 0, expected.includes(item), `${base}${address} ${item.slug}`)
  }
}

async function compare(browser, role) {
  const original = await browser.newPage()
  const target = await browser.newPage()
  original.setDefaultTimeout(10_000)
  target.setDefaultTimeout(10_000)
  try {
    await login(original, php, role)
    await login(target, go, role)
    const visible = fixture.pages.filter(item => item.read_roles.includes(role))
    await confirmVisibleLinks(original, php, `/books/${fixture.book_slug}`, visible)
    await confirmVisibleLinks(target, go, '/', visible)
    const restricted = visible.filter(item => item.slug === 'restricted-runbook')
    for (const [term, expected] of [['Runbook', visible], ['Restricted', restricted]]) {
      await confirmVisibleLinks(original, php, `/search?term=${term}`, expected, '#search-system .book-contents')
      await confirmVisibleLinks(target, go, `/search?q=${term}`, expected, 'main')
    }

    for (const item of fixture.pages) {
      const path = pagePath(item.slug)
      const status = item.read_roles.includes(role) ? 200 : 404
      assert.equal((await original.goto(php + path)).status(), status, `PHP ${role} ${item.slug}`)
      assert.equal((await target.goto(go + path)).status(), status, `Go ${role} ${item.slug}`)
      if (status === 200) {
        const article = target.locator('article')
        assert.equal(await article.getAttribute('data-page-id'), String(item.id))
        assert.equal(await article.getAttribute('data-page-revision'), String(item.revision))
      }
    }

    const attachment = await original.request.get(`${php}/attachments/${source.attachment_id}`)
    assert.equal(attachment.status(), role === 'editor' ? 200 : 404)
    if (role === 'editor') {
      assert.equal(await attachment.text(), 'Synthetic fixture: check the lab status before handover.\n')
      for (const alias of [`/link/${source.common_id}`, pagePath('common-runbook-draft')]) {
        const redirect = await original.request.get(php + alias, { maxRedirects: 0 })
        assert.ok([301, 302].includes(redirect.status()), `${alias} must redirect`)
        const destination = new URL(redirect.headers().location, php)
        assert.equal(destination.pathname, pagePath('common-runbook'))
      }
      const revisions = await original.goto(`${php}${pagePath('common-runbook')}/revisions`)
      assert.equal(revisions.status(), 200)
      assert.match(await original.locator('body').innerText(), /Review checklist and rename page/)
    }
    console.log(`${role}: PHP and Go list, search and page access agree; PHP attachment checked`)
  } finally {
    await original.close()
    await target.close()
  }
}

const browser = await chromium.launch({ channel: 'chrome', headless: true })
try {
  for (const role of Object.keys(accounts)) await compare(browser, role)
  console.log('PHP revision, old slug, permanent ID link and attachment bytes verified')
} finally {
  await browser.close()
}
