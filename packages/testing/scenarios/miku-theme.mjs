/**
 * Miku theme on the real host: the style cards fit, the default context ramp is
 * the Miku one, and running, done and waiting rows share the chibi status icons
 * with their reduced-motion and forced-colors fallbacks. The view tabs, the turn
 * capsule and the search pane carry the same palette.
 */
import path from 'node:path'
import { dismissOverlays } from '../dsh-web.mjs'
import { sanitizePage } from '../../../scripts/shared/privacy.mjs'
import { converter, differenceEuclidean, wcagContrast } from 'culori'
import { host, surface } from '../specs/fixtures/behaviour.mjs'
import { sendPrompt, waitForTurn } from '../prompt.mjs'

const PART = surface.attribute('skin.part')
const ROW_STATUS = surface.attribute('sidebar-status.row')
const ONGOING_INDICATOR = surface.attribute('skin.ongoing-indicator')
const MOTION = surface.attribute('skin.motion')
const DARK = host('shell.dark-theme')
const CONTEXT_KEYS = ['messages', 'assistant', 'tool-call', 'tool-result', 'tools', 'attachment', 'system', 'fixed']
const CONTEXT_INDEX = [0, 3, 1, 2, 6, 4, 8, 9]
const DATA_SETS = {
  light: {
    canvas: '#f4fbfa',
    data: ['#0f948c', '#c51f74', '#2a73b8', '#6a59d1', '#2a8c5a', '#8a3f9d', '#a25c18', '#b83e4a', '#7f8a1e', '#4f6f85'],
  },
  dark: {
    canvas: '#0a1518',
    data: ['#39c5bb', '#ff6fa9', '#72c8f0', '#9b8cff', '#5bd6a0', '#d99bff', '#f4c66a', '#ff8a96', '#c8e879', '#8daec9'],
  },
}
const MIKU_PATCH = [
  '- id: ui-skin-miku-style',
  '  config:',
  '    brand: miku',
  '    typeface: miku',
  '    contextRampMode: default',
  '    contextNumbers: true',
  '    ongoingIndicator: breathe',
  '    ongoingIndicatorSide: left',
  '    messageActions: true',
]
const oklab = converter('oklab')
const oklabDistance = differenceEuclidean('oklab')

function paletteCheck(notes) {
  const palette = notes.palette
  if (palette === null || palette === undefined) return { ok: false, detail: null }
  const detail = {}
  let ok = true
  for (const [scheme, expected] of Object.entries(DATA_SETS)) {
    const read = palette[scheme]
    if (read === undefined) { ok = false; continue }
    const data = read.data.map(value => value.toLowerCase())
    const expectedContext = CONTEXT_INDEX.map(index => expected.data[index])
    const context = CONTEXT_KEYS.map(key => read.context[key]?.toLowerCase())
    const contrasts = data.map(value => wcagContrast(value, expected.canvas))
    let minDistance = Infinity
    for (let left = 0; left < data.length; left++) {
      for (let right = left + 1; right < data.length; right++) {
        minDistance = Math.min(minDistance, oklabDistance(oklab(data[left]), oklab(data[right])))
      }
    }
    const schemeOk = JSON.stringify(data) === JSON.stringify(expected.data)
      && JSON.stringify(context) === JSON.stringify(expectedContext)
      && contrasts.every(value => value >= 3)
      && minDistance >= 0.06
    detail[scheme] = { exact: JSON.stringify(data) === JSON.stringify(expected.data) && JSON.stringify(context) === JSON.stringify(expectedContext), minContrast: Math.min(...contrasts).toFixed(2), minDistance: minDistance.toFixed(3) }
    if (!schemeOk) ok = false
  }
  return { ok, detail }
}

async function openSettings(page, enterTheme = true) {
  const settings = page.locator('.dsh-claude-settings')
  if (await settings.isVisible()) return
  await dismissOverlays(page, { quietMs: 1500, settleMs: 15000 })
  const section = 'button[data-dsh-section="claude-style"]'
  const finishing = page.getByRole('button', { name: /^(继续|Continue)$/ }).first()
  for (let attempt = 0; attempt < 4; attempt++) {
    if (await finishing.isVisible().catch(() => false)) {
      await finishing.click().catch(() => {})
      await page.waitForTimeout(400)
      continue
    }
    const account = page.getByRole('button', { name: /账号菜单|Account menu/ }).first()
    if (await account.isVisible().catch(() => false)) {
      await account.click({ timeout: 3000 }).catch(() => {})
      await page.waitForTimeout(450)
      const clicked = await page.evaluate((part) => {
        const item = [...document.querySelectorAll(`[role="menuitem"], [role="menu"] button, [role="menu"] a, [${part}~="menu-item-label"]`)]
          .find(element => /^(设置|Settings)$/.test((element.textContent ?? '').trim()))
        if (item === undefined) return false
        const button = item.closest('button, [role="menuitem"], a') ?? item
        button.click()
        return true
      }, PART)
      if (!clicked) await page.keyboard.press('Control+Alt+Comma')
      await page.waitForTimeout(700)
    } else {
      await page.keyboard.press('Control+Alt+Comma')
      await page.waitForTimeout(700)
    }
    if (await page.locator(section).count() === 0) {
      await page.keyboard.press('Control+Alt+Comma')
      await page.waitForTimeout(700)
    }
    if (!enterTheme && await page.evaluate(() => [...document.querySelectorAll('[role="dialog"], dialog')].some(element => element.checkVisibility()))) {
      await page.waitForTimeout(250)
      return
    }
    if (await page.locator(section).count() > 0) {
      await page.evaluate((selector) => {
        const buttons = [...document.querySelectorAll(selector)]
        ;(buttons.find(button => button.checkVisibility()) ?? buttons[0])?.click()
      }, section)
      if (await settings.waitFor({ timeout: 6000 }).then(() => true, () => false)) {
        await page.waitForTimeout(350)
        if (!(await finishing.isVisible().catch(() => false))) return
      }
    }
  }
  throw new Error('Miku settings page did not open')
}

async function closeSettings(page) {
  await page.keyboard.press('Escape')
  await page.waitForTimeout(250)
  await page.keyboard.press('Escape')
  await page.waitForTimeout(250)
  await page.locator('.dsh-claude-settings').waitFor({ state: 'hidden', timeout: 5000 }).catch(() => {})
  if (await page.locator('.dsh-claude-settings').isVisible()) await page.locator('.dsh-claude-settings').press('Escape')
  await page.waitForTimeout(350)
}

const statusMark = `[${PART}~="session-row"][${ROW_STATUS}="active"] > [${PART}~="row-slot"] > [data-state]`

function readStatus(page) {
  return page.evaluate((selector) => {
    const mark = document.querySelector(selector)
    if (mark === null) return null
    const style = getComputedStyle(mark)
    return {
      state: mark.getAttribute('data-state'),
      width: style.width,
      height: style.height,
      background: style.backgroundImage.slice(0, 100),
      animation: style.animationName,
      color: style.color,
    }
  }, statusMark)
}

function measureTurnCapsule() {
  const button = document.querySelector('[data-turn-process]')
  if (button === null) return null
  const box = button.getBoundingClientRect()
  const style = getComputedStyle(button)
  const before = getComputedStyle(button, '::before')
  const label = button.querySelector('span')
  const chevron = button.querySelector('svg')
  if (label === null || chevron === null) return null
  const labelBox = label.getBoundingClientRect()
  const chevronBox = chevron.getBoundingClientRect()
  const bottomInset = Number.parseFloat(before.bottom) || Number.parseFloat(style.paddingBottom) || 0
  const paint = { top: box.top, bottom: box.bottom - bottomInset, left: box.left, right: box.right }
  const center = (rect) => (rect.top + rect.bottom) / 2
  return {
    outerHeight: box.height,
    outerWidth: box.width,
    paddingInline: [style.paddingLeft, style.paddingRight],
    labelLeftInset: labelBox.left - paint.left,
    arrowRightInset: paint.right - chevronBox.right,
    labelCenterDelta: Math.abs(center(labelBox) - (paint.top + paint.bottom) / 2),
    chevronCenterDelta: Math.abs(center(chevronBox) - (paint.top + paint.bottom) / 2),
    background: before.backgroundImage.slice(0, 160),
    borderRadius: before.borderRadius,
  }
}

function readTurnRail(page) {
  return page.evaluate(() => {
    const rail = document.querySelector('.dsh-claude-turn-rail')
    const marks = [...document.querySelectorAll('.dsh-claude-turn-rail-mark')]
    if (rail === null || marks.length === 0) return null
    const paint = (mark) => getComputedStyle(mark, '::before').backgroundImage
    const current = marks.find(mark => mark.hasAttribute('data-current')) ?? null
    const rest = marks.find(mark => mark !== current) ?? marks[0]
    const restBg = paint(rest)
    let currentBg = current === null ? null : paint(current)
    let synthetic = false
    if (currentBg === null) {
      rest.setAttribute('data-current', '')
      currentBg = paint(rest)
      rest.removeAttribute('data-current')
      synthetic = true
    }
    return { marks: marks.length, current: current !== null, synthetic, restBg, currentBg }
  })
}

async function readRailHover(page) {
  const rail = page.locator('.dsh-claude-turn-rail')
  if (await rail.count() === 0) return null
  await rail.hover().catch(() => {})
  await page.waitForTimeout(350)
  const row = page.locator('.dsh-claude-turn-nav-row:not([data-current])').first()
  if (await row.count() === 0) return null
  const dash = row.locator('.dsh-claude-turn-nav-dash')
  const before = await dash.evaluate(element => getComputedStyle(element).backgroundImage)
  await row.hover().catch(() => {})
  await page.waitForTimeout(220)
  const after = await dash.evaluate(element => getComputedStyle(element).backgroundImage)
  return { before, after }
}

async function readMessageActions(page) {
  const read = () => page.evaluate(() => [...document.querySelectorAll('.dsh-claude-message-action')].map(button => {
    const style = getComputedStyle(button)
    const kind = [...button.attributes].find(attribute => attribute.name.endsWith('message-action'))?.value ?? ''
    return {
      kind,
      color: style.color,
      background: style.backgroundColor,
      backgroundImage: style.backgroundImage.slice(0, 140),
      boxShadow: style.boxShadow.slice(0, 120),
      outline: style.outline,
      radius: style.borderRadius,
      width: style.width,
      height: style.height,
    }
  }))
  const row = page.locator('[data-chat-flow-kind="user"]').first()
  if (await row.count()) await row.hover().catch(() => {})
  const bubble = page.locator('[data-chat-flow-kind="user"] [data-message-bubble]').first()
  if (await bubble.count()) await bubble.hover().catch(() => {})
  if (await page.locator('.dsh-claude-message-action').count() === 0) {
    const tail = page.locator('[data-clock="end"]').last()
    if (await tail.count()) await tail.hover().catch(() => {})
  }
  await page.waitForTimeout(260)
  const items = await read()
  let hovered = null
  if (items.length > 0) {
    const index = items.findIndex(item => item.kind !== 'delete')
    await page.locator('.dsh-claude-message-action').nth(index < 0 ? 0 : index).hover().catch(() => {})
    await page.waitForTimeout(180)
    hovered = (await read())[index < 0 ? 0 : index] ?? null
  }
  return {
    items,
    hovered,
    debug: {
      users: await page.locator('[data-chat-flow-kind="user"]').count(),
      bubbles: await page.locator('[data-message-bubble]').count(),
      clocks: await page.locator('[data-clock]').count(),
      tails: await page.locator('[data-chat-flow-kind="turn-tail"]').count(),
    },
  }
}

function mikuScenarioBase() {
  return {
    script: 'process',
    prompt: 'look around',
    delayMs: 300,
    viewport: { width: 1440, height: 900 },
    patch: MIKU_PATCH,
  }
}

async function openThemeGeneral(page, alreadyOpen = false) {
  if (!alreadyOpen) {
    await openSettings(page)
  } else {
    const section = 'button[data-dsh-section="claude-style"]'
    const settings = page.locator('.dsh-claude-settings')
    for (let attempt = 0; attempt < 3; attempt++) {
      await page.locator(section).first().waitFor({ state: 'visible', timeout: 4500 }).catch(() => {})
      await page.evaluate((selector) => {
        const buttons = [...document.querySelectorAll(selector)]
        ;(buttons.find(button => button.checkVisibility()) ?? buttons[0])?.click()
      }, section)
      if (await settings.waitFor({ state: 'visible', timeout: 3500 }).then(() => true, () => false)) break
      await page.waitForTimeout(350)
    }
    if (!(await settings.isVisible().catch(() => false))) throw new Error('Miku settings page did not open')
  }
  await page.waitForTimeout(450)
  const tabs = page.locator('.dsh-claude-settings-tabs [role="tab"]')
  if (await tabs.first().getAttribute('aria-selected') !== 'true') await tabs.first().click()
  await page.locator('.dsh-claude-brand-card').first().waitFor()
  return tabs
}

function mikuThemeScenario({ check }) {
  return {
    ...mikuScenarioBase(),
    async beforeSend({ page, notes }) {
      await openSettings(page, false)
      await page.waitForTimeout(300)
      notes.hostSettings = await page.evaluate(() => {
        const dialog = [...document.querySelectorAll('[role="dialog"], dialog')].find(element => element.checkVisibility()) ?? null
        if (dialog === null) return null
        const read = (element) => {
          if (element === null) return null
          const style = getComputedStyle(element)
          return {
            background: style.backgroundImage !== 'none' ? style.backgroundImage.slice(0, 160) : style.backgroundColor,
            color: style.color,
            radius: style.borderRadius,
            shadow: style.boxShadow.slice(0, 120),
          }
        }
        return {
          active: read(dialog.querySelector('nav button[class*="_navCell"][class*="_active"]')),
          rest: read(dialog.querySelector('nav button[class*="_navCell"]:not([class*="_active"])')),
          close: read(dialog.querySelector('button[class*="_close"]')),
          outline: read(dialog.querySelector('button[class*="_button"][class*="_outline"]')),
          card: read(dialog.querySelector('[class*="_card"]')),
        }
      })
      const tabs = await openThemeGeneral(page, true)
      notes.cards = await page.evaluate(() => [...document.querySelectorAll('.dsh-claude-brand-card')].map(card => {
        const box = card.getBoundingClientRect()
        const lockup = card.querySelector('.dsh-claude-brand-card-lockup')?.getBoundingClientRect()
        return {
          brand: card.getAttribute('data-brand'),
          width: box.width,
          scrollWidth: card.scrollWidth,
          clientWidth: card.clientWidth,
          lockupRight: lockup?.right ?? null,
          cardRight: box.right,
        }
      }))
      notes.palette = await page.evaluate(([darkAttribute, prefix]) => {
        const read = () => {
          const style = getComputedStyle(document.body)
          return {
            data: Array.from({ length: 10 }, (_, index) => style.getPropertyValue(`${prefix}data-${index}`).trim()),
            context: Object.fromEntries(['messages', 'assistant', 'tool-call', 'tool-result', 'tools', 'attachment', 'system', 'fixed'].map(key => [key, style.getPropertyValue(`${prefix}context-${key}`).trim()])),
          }
        }
        document.body.removeAttribute(darkAttribute)
        const light = read()
        document.body.setAttribute(darkAttribute, '')
        const dark = read()
        document.body.removeAttribute(darkAttribute)
        return { light, dark }
      }, [DARK, '--dsh' + '-claude-'])
      if (await tabs.count() > 3) {
        await page.waitForTimeout(250)
        await tabs.filter({ hasText: /输入|Input/ }).first().click()
        await page.waitForTimeout(500)
        const card = page.locator('.dsh-claude-context-display-card').first()
        await card.waitFor({ timeout: 2500 }).catch(() => {})
        if (await card.count()) {
          await card.scrollIntoViewIfNeeded()
          await page.waitForTimeout(250)
          await page.waitForFunction(() => {
            const values = [...document.querySelectorAll('.dsh-claude-context-display-stage .dsh-claude-context-sample-value')]
            return values.some(el => Number.parseInt(el.textContent ?? '0', 10) >= 90)
          }, undefined, { timeout: 12000 }).catch(() => {})
          notes.context = await page.evaluate(() => {
            const value = document.querySelector('.dsh-claude-context-display-stage .dsh-claude-context-sample-value')
            const label = value?.closest('.dsh-claude-context-sample')?.getAttribute('data-face')
            return value === null || label === null ? null : { face: label, text: value.textContent, color: getComputedStyle(value).color }
          })
        }
      }
      await closeSettings(page)
    },
    async duringTurn({ page, notes }) {
      await page.waitForFunction((selector) => {
        const mark = document.querySelector(selector)
        return mark !== null && getComputedStyle(mark).width === '20px'
      }, statusMark, { timeout: 15000 })
      notes.running = await readStatus(page)
      notes.indicator = await page.evaluate((attribute) => document.body.getAttribute(attribute), ONGOING_INDICATOR)
      notes.rowTemplate = await page.evaluate(([selector, part]) => {
        const mark = document.querySelector(selector)
        return mark?.closest(`[${part}~="session-row"]`)?.outerHTML ?? null
      }, [statusMark, PART])
    },
    async afterTurn({ page, notes, out }) {
      await page.locator('[data-turn-process]').first().waitFor({ timeout: 10000 }).catch(() => {})
      notes.chrome = await page.evaluate((part) => {
        const process = document.querySelector('[data-turn-process]')
        const processStyle = process === null ? null : getComputedStyle(process)
        const activeTab = document.querySelector(`[${part}~="view-tab-active"]`)
        const underline = document.querySelector('[data-dsh-view-tabs-underline]')
        const underlineStyle = underline === null ? null : getComputedStyle(underline, '::after')
        const perm = document.querySelector('.dsh-claude-perm-btn')
        const effort = document.querySelector('.dsh-claude-effort-btn[data-effort-tier="surge"]')
        const permStyle = perm === null ? null : getComputedStyle(perm)
        const effortStyle = effort === null ? null : getComputedStyle(effort)
        return {
          process: process === null ? null : {
            text: process.innerText.replace(/\s+/g, ' ').trim().slice(0, 60),
            background: processStyle.backgroundImage.slice(0, 140),
            radius: processStyle.borderRadius,
            height: Math.round(process.getBoundingClientRect().height),
          },
          activeTab: activeTab === null ? null : { color: getComputedStyle(activeTab).color, text: activeTab.innerText.trim() },
          underline: underlineStyle === null ? null : underlineStyle.backgroundImage.slice(0, 140),
          perm: permStyle === null ? null : { text: perm.innerText.trim(), color: permStyle.color, radius: permStyle.borderRadius },
          effort: effortStyle === null ? null : { text: effort.innerText.trim(), color: effortStyle.color, radius: effortStyle.borderRadius },
        }
      }, PART)
      notes.capsule = await page.evaluate(measureTurnCapsule)
      notes.rail = await readTurnRail(page)
      notes.actions = await readMessageActions(page)
      const editIndex = notes.actions.items.findIndex(item => item.kind === 'edit')
      if (editIndex >= 0) {
        await page.locator('.dsh-claude-message-action').nth(editIndex).click()
        await page.waitForTimeout(280)
        notes.editor = await page.evaluate(() => {
          const input = document.querySelector('.dsh-claude-message-editor-input')
          const cancel = document.querySelector('.dsh-claude-message-editor-cancel')
          const save = document.querySelector('.dsh-claude-message-editor-save')
          const read = (element) => {
            if (element === null) return null
            const style = getComputedStyle(element)
            return {
              background: style.backgroundImage !== 'none' ? style.backgroundImage.slice(0, 160) : style.backgroundColor,
              backgroundColor: style.backgroundColor,
              color: style.color,
              radius: style.borderRadius,
              borderColor: style.borderTopColor,
              shadow: style.boxShadow.slice(0, 160),
              caret: style.caretColor,
            }
          }
          const initial = read(input)
          input?.focus()
          const focused = read(input)
          return { input: initial, focused, cancel: read(cancel), save: read(save) }
        })
        await page.locator('.dsh-claude-message-editor-cancel').click().catch(() => {})
        await page.waitForTimeout(220)
      }
      if (notes.rail === null) {
        await sendPrompt(page, 'look around again')
        await waitForTurn(page)
        await page.locator('.dsh-claude-turn-rail-mark').first().waitFor({ timeout: 5000 }).catch(() => {})
        await page.waitForTimeout(300)
        notes.rail = await readTurnRail(page)
      }
      notes.railHover = await readRailHover(page)
      // Build the done and warning rows from a real row node in the sidebar so the
      // host's own hashed classes stay in place; only the state the host may draw moves.
      await page.evaluate(({ template, part, rowStatus }) => {
        const source = document.querySelector(`[${part}~="session-row"]`)
        if (source === null || template === null) return
        const holder = document.createElement('div')
        holder.innerHTML = template.trim()
        const base = holder.firstElementChild
        if (base === null) return
        const host = document.createElement('div')
        host.id = 'miku-status-fixture'
        host.style.cssText = 'position:fixed;left:18px;top:120px;z-index:9999;padding:14px;border-radius:14px;background:var(--dsw-alias-bg-layer-1);display:flex;flex-direction:column;gap:8px;box-shadow:0 8px 30px rgba(0,0,0,.2)'
        for (const [state, label] of [['done', '未读完成'], ['warning', '等待回答']]) {
          const row = base.cloneNode(true)
          for (const attribute of ['id', 'aria-selected', 'aria-current', 'tabindex']) row.removeAttribute(attribute)
          row.setAttribute(rowStatus, 'active')
          row.style.cssText = 'display:flex;align-items:center;height:28px;width:210px;padding:0 8px'
          const slot = row.querySelector(`:scope > [${part}~="row-slot"]`)
          const mark = slot?.querySelector('[data-state]')
          if (!slot || !mark) continue
          mark.setAttribute('data-state', state)
          mark.className = ''
          mark.innerHTML = state === 'done'
            ? '<svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M2 7L5 10L12 3" stroke="currentColor"/></svg>'
            : '!'
          const title = row.querySelector(`[${part}~="row-title"]`)
          if (title !== null) title.textContent = label
          host.append(row)
        }
        source.parentElement?.append(host)
      }, { template: notes.rowTemplate ?? null, part: PART, rowStatus: ROW_STATUS })
      await page.waitForTimeout(260)
      notes.fixture = await page.evaluate(() => [...document.querySelectorAll('#miku-status-fixture [data-state]')].map(mark => {
        const style = getComputedStyle(mark)
        return { state: mark.getAttribute('data-state'), width: style.width, height: style.height, background: style.backgroundImage.slice(0, 100), animation: style.animationName }
      }))
      await page.evaluate((attribute) => document.body.setAttribute(attribute, 'reduced'), MOTION)
      await page.waitForTimeout(180)
      notes.reduced = await page.evaluate(() => [...document.querySelectorAll('#miku-status-fixture [data-state]')].map(mark => {
        const style = getComputedStyle(mark)
        return { state: mark.getAttribute('data-state'), width: style.width, animation: style.animationName, background: style.backgroundImage.slice(0, 50) }
      }))
      await page.evaluate((attribute) => document.body.setAttribute(attribute, 'full'), MOTION)
      try {
        await page.emulateMedia({ forcedColors: 'active' })
        await page.waitForTimeout(200)
        notes.forced = await page.evaluate(() => [...document.querySelectorAll('#miku-status-fixture [data-state]')].map(mark => {
          const style = getComputedStyle(mark)
          return { state: mark.getAttribute('data-state'), width: style.width, animation: style.animationName, background: style.backgroundColor, radius: style.borderRadius }
        }))
        notes.railForced = await page.evaluate(async () => {
          const marks = [...document.querySelectorAll('.dsh-claude-turn-rail-mark')]
          if (marks.length === 0) return null
          const read = (mark) => {
            const style = getComputedStyle(mark, '::before')
            return { background: style.backgroundColor, image: style.backgroundImage.slice(0, 80), shadow: style.boxShadow, transform: style.transform }
          }
          const current = marks.find(mark => mark.hasAttribute('data-current')) ?? marks[0]
          const rest = marks.find(mark => mark !== current) ?? marks[0]
          const had = current.hasAttribute('data-current')
          if (!had) {
            current.setAttribute('data-current', '')
            await new Promise(resolve => setTimeout(resolve, 240))
          }
          const result = { current: read(current), rest: read(rest) }
          if (!had) current.removeAttribute('data-current')
          return result
        })
      } finally {
        await page.emulateMedia({ forcedColors: 'none' })
      }
      await page.evaluate(() => document.querySelector('#miku-status-fixture')?.remove())
      await page.mouse.move(720, 36)
      await page.waitForTimeout(350)
      await sanitizePage(expression => page.evaluate(expression))
      await page.screenshot({ path: path.join(out, 'miku-nav-light.png') })
      await page.evaluate((attribute) => document.body.setAttribute(attribute, ''), DARK)
      await page.waitForTimeout(350)
      await page.screenshot({ path: path.join(out, 'miku-nav-dark.png') })
      await page.evaluate((attribute) => document.body.removeAttribute(attribute), DARK)
    },
    async assert({ page, session, notes }) {
      const cards = notes.cards ?? []
      const cardFit = cards.length === 3 && cards.every(card => card.scrollWidth <= card.clientWidth && (card.lockupRight === null || card.lockupRight <= card.cardRight + 0.5))
      const context = notes.context
      const running = notes.running ?? {}
      const fixture = notes.fixture ?? []
      const reduced = notes.reduced ?? []
      const forced = notes.forced ?? []
      const chrome = notes.chrome ?? {}
      const hostSettings = notes.hostSettings ?? null
      const palette = paletteCheck(notes)
      const capsule = notes.capsule
      const rail = notes.rail
      const railHover = notes.railHover
      const railForced = notes.railForced
      const editor = notes.editor ?? null
      const actions = notes.actions
      return [
        check('三张主题风格卡在 1440 像素下没有横向溢出', cardFit, JSON.stringify(cards)),
        check('默认上下文占用色阶的高占用读数落到初音洋红', context !== null && context.text !== null && /^9\d%$/.test(context.text) && context.color === 'rgb(197, 31, 116)', JSON.stringify(context)),
        check('运行中的会话左侧显示 20 像素初音图标并轻跳', notes.indicator === 'breathe' && running.state === 'ongoing' && running.width === '20px' && running.background.startsWith('url("data:image/svg+xml') && running.animation.includes('run-bob'), JSON.stringify(notes.running)),
        check('未读完成与等待回答各用独立的初音状态图标', fixture.length === 2 && fixture.every(item => item.width === '20px' && item.background.startsWith('url("data:image/svg+xml')) && fixture.some(item => item.state === 'done' && item.animation.includes('done-pop')) && fixture.some(item => item.state === 'warning' && item.animation.includes('wait-sway')), JSON.stringify(fixture)),
        check('动效减弱时保留图标并停住动画', reduced.length === 2 && reduced.every(item => item.animation === 'none' && item.background.startsWith('url("data:image/svg+xml')), JSON.stringify(reduced)),
        check('强制颜色模式回退到系统色圆点并停住动画', forced.length === 2 && forced.every(item => item.width === '8px' && item.animation === 'none' && item.radius === '50%'), JSON.stringify(forced)),
        check('已完成回合摘要、视图标签与输入区控件使用初音主题', chrome.process !== null && capsule?.background.includes('linear-gradient') && chrome.underline !== null && chrome.underline.includes('linear-gradient') && chrome.activeTab?.color === 'rgb(10, 89, 96)' && chrome.perm?.radius === '999px' && (chrome.effort === null || chrome.effort.radius === '999px'), JSON.stringify({ chrome, capsule })),
        check('页面仍处于初音品牌且控制台没有主题异常', cards.some(card => card.brand === 'miku') && session.problems.filter(problem => !/generation is still not ready/.test(problem)).length === 0, `${session.problems.slice(0, 3).join(' | ')}`),
        check('数据盘与上下文盘在浅深色下都使用初音颜色并满足对比与区分度', palette.ok, JSON.stringify(palette.detail)),
        check('已完成回合摘要的文字与箭头在胶囊内对齐', capsule !== null && capsule.labelLeftInset >= 10 && capsule.arrowRightInset >= 10 && capsule.labelCenterDelta <= 1 && capsule.chevronCenterDelta <= 1 && capsule.background.includes('linear-gradient') && Math.abs(capsule.outerHeight - 33) <= 1, JSON.stringify(capsule)),
        check('回合导航轨使用初音水青歌单与洋红当前刻度', rail !== null && rail.restBg.includes('linear-gradient') && rail.restBg.includes('57, 197, 187') && rail.currentBg.includes('225, 40, 133') && railHover !== null && railHover.before !== railHover.after && railHover.after.includes('141, 243, 232'), JSON.stringify({ rail, railHover })),
        check('消息操作行使用初音玻璃键并保留错误语义', actions !== null && actions.items.length > 0 && actions.items.every(item => item.radius === '8px' && item.background !== 'rgba(0, 0, 0, 0)') && (actions.hovered === null || actions.hovered.background !== actions.items.find(item => item.kind === actions.hovered.kind)?.background) && (actions.items.find(item => item.kind === 'delete') === undefined || actions.items.find(item => item.kind === 'delete').color !== actions.items.find(item => item.kind !== 'delete')?.color), JSON.stringify(actions)),
        check('强制颜色模式下当前回合轨道仍与其他刻度区分', railForced !== null && railForced.current.image === 'none' && railForced.rest.image === 'none' && (railForced.current.transform !== railForced.rest.transform || railForced.current.background !== railForced.rest.background), JSON.stringify(railForced)),
        check('宿主设置弹窗的导航、按钮与卡片使用初音玻璃', hostSettings !== null && hostSettings.active !== null && hostSettings.active.background.includes('linear-gradient') && hostSettings.active.background.includes('141, 243, 232') && hostSettings.active.color === 'rgb(10, 89, 96)' && hostSettings.rest !== null && hostSettings.rest.background === 'rgba(0, 0, 0, 0)' && hostSettings.close?.radius === '9px' && hostSettings.outline?.radius === '10px' && hostSettings.card?.radius === '14px', JSON.stringify(hostSettings)),
        check('消息内联编辑框与操作键使用初音玻璃', editor !== null && editor.input?.radius === '12px' && editor.input.background.includes('linear-gradient') && editor.focused?.borderColor === 'rgb(57, 197, 187)' && editor.cancel?.radius === '999px' && editor.cancel.background !== 'rgba(0, 0, 0, 0)' && editor.save?.radius === '999px' && editor.save.background.includes('linear-gradient') && editor.save.background.includes('141, 243, 232'), JSON.stringify(editor)),
      ]
    },
  }
}

export { mikuThemeScenario, openSettings, closeSettings, mikuScenarioBase, openThemeGeneral, measureTurnCapsule }
