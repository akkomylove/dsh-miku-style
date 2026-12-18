/**
 * The Miku theme at 560 and 390 pixels: settings cards, the context previews,
 * the search pane and the conversation keep their contents inside the viewport,
 * and the composer mascot steps up and scales down before the composer controls.
 */
import path from 'node:path'
import { sanitizePage } from '../../../scripts/shared/privacy.mjs'
import { host, surface } from '../specs/fixtures/behaviour.mjs'
import { closeSettings, measureTurnCapsule, mikuScenarioBase, openThemeGeneral } from './miku-theme.mjs'

const PART = surface.attribute('skin.part')
const DARK = host('shell.dark-theme')

function mikuNarrowScenario({ check }) {
  return {
    ...mikuScenarioBase(),
    async beforeSend({ page, notes }) {
      const tabs = await openThemeGeneral(page)
      for (const width of [560, 390]) {
        await page.setViewportSize({ width, height: width === 390 ? 844 : 900 })
        await page.waitForTimeout(550)
        notes[`cards-${width}`] = await page.evaluate(() => ({
          innerWidth: window.innerWidth,
          scrollWidth: document.documentElement.scrollWidth,
          cards: [...document.querySelectorAll('.dsh-claude-brand-card')].map(card => {
            const box = card.getBoundingClientRect()
            const lockup = card.querySelector('.dsh-claude-brand-card-lockup')?.getBoundingClientRect()
            return {
              brand: card.getAttribute('data-brand'),
              left: box.left,
              right: box.right,
              width: box.width,
              scrollWidth: card.scrollWidth,
              clientWidth: card.clientWidth,
              lockupRight: lockup?.right ?? null,
              cardRight: box.right,
            }
          }),
          pickerColumns: (() => {
            const picker = document.querySelector('.dsh-claude-preview-picker')
            return picker === null ? null : getComputedStyle(picker).gridTemplateColumns
          })(),
          overflowing: [...document.querySelectorAll('.dsh-claude-settings *')].filter(element => {
            const box = element.getBoundingClientRect()
            return box.width > 0 && box.right > window.innerWidth + 0.5
          }).slice(0, 6).map(element => ({ tag: element.tagName, cls: element.className?.toString().slice(0, 70), right: Math.round(element.getBoundingClientRect().right) })),
        }))
      }
      await page.setViewportSize({ width: 390, height: 844 })
      await page.waitForTimeout(250)
      await tabs.filter({ hasText: /输入|Input/ }).first().click()
      await page.waitForTimeout(500)
      notes.input = await page.evaluate(() => ({
        innerWidth: window.innerWidth,
        scrollWidth: document.documentElement.scrollWidth,
        cards: [...document.querySelectorAll('.dsh-claude-context-display-card')].map(card => ({
          width: Math.round(card.getBoundingClientRect().width),
          right: Math.round(card.getBoundingClientRect().right),
          scrollWidth: card.scrollWidth,
          clientWidth: card.clientWidth,
        })),
        overflowing: [...document.querySelectorAll('.dsh-claude-context-display-card, .dsh-claude-settings-row')].filter(element => {
          const box = element.getBoundingClientRect()
          return box.width > 0 && box.right > window.innerWidth + 0.5
        }).slice(0, 6).map(element => ({ cls: element.className?.toString().slice(0, 70), right: Math.round(element.getBoundingClientRect().right) })),
      }))
      await page.setViewportSize({ width: 1440, height: 900 })
      await page.waitForTimeout(250)
      await closeSettings(page)
      await page.waitForTimeout(200)
    },
    async afterTurn({ page, notes, out }) {
      for (const width of [560, 390]) {
        await page.setViewportSize({ width, height: width === 390 ? 844 : 900 })
        await page.waitForTimeout(650)
        notes[`conversation-${width}`] = await page.evaluate((part) => {
          const rect = (selector) => {
            const element = document.querySelector(selector)
            if (element === null) return null
            const box = element.getBoundingClientRect()
            return { left: Math.round(box.left), top: Math.round(box.top), right: Math.round(box.right), bottom: Math.round(box.bottom), width: Math.round(box.width), height: Math.round(box.height) }
          }
          return {
            innerWidth: window.innerWidth,
            scrollWidth: document.documentElement.scrollWidth,
            bodyScrollWidth: document.body.scrollWidth,
            mascot: rect('.dsh-claude-pack'),
            composer: rect(`[${part}~="composer-stack"]`),
            input: rect('[data-composer-card]'),
          }
        }, PART)
        notes[`capsule-${width}`] = await page.evaluate(measureTurnCapsule)
      }
      await page.setViewportSize({ width: 1440, height: 900 })
      await page.waitForTimeout(300)
      await page.keyboard.press('Control+Alt+k')
      await page.waitForTimeout(500)
      if (await page.locator('.dsh-claude-search-dialog').count() === 0) {
        await page.evaluate(() => document.querySelector('.GAkraW_searchButton')?.click())
        await page.waitForTimeout(500)
      }
      if (await page.locator('.dsh-claude-search-dialog').count() > 0) {
        await page.locator('.dsh-claude-search-input').fill('主题')
        await page.waitForTimeout(500)
        await page.setViewportSize({ width: 360, height: 800 })
        await page.waitForTimeout(450)
        notes.search = await page.evaluate(() => {
          const rect = (element) => {
            if (element === null) return null
            const box = element.getBoundingClientRect()
            return { left: Math.round(box.left), top: Math.round(box.top), right: Math.round(box.right), bottom: Math.round(box.bottom), width: Math.round(box.width) }
          }
          const filters = document.querySelector('.dsh-claude-search-filters')
          return {
            innerWidth: window.innerWidth,
            scrollWidth: document.documentElement.scrollWidth,
            dialog: rect(document.querySelector('.dsh-claude-search-dialog')),
            filters: filters === null ? null : {
              rect: rect(filters),
              clientWidth: filters.clientWidth,
              scrollWidth: filters.scrollWidth,
              overflowX: getComputedStyle(filters).overflowX,
            },
            foot: rect(document.querySelector('.dsh-claude-search-foot')),
          }
        })
        await page.keyboard.press('Escape')
        await page.waitForTimeout(300)
      } else {
        notes.search = null
      }
      await page.setViewportSize({ width: 1440, height: 900 })
      await page.waitForTimeout(300)
      await sanitizePage(expression => page.evaluate(expression))
      for (const [width, scheme] of [[560, 'light'], [390, 'light'], [390, 'dark']]) {
        await page.setViewportSize({ width, height: width === 390 ? 844 : 900 })
        await page.evaluate(([attribute, on]) => {
          if (on) document.body.setAttribute(attribute, '')
          else document.body.removeAttribute(attribute)
        }, [DARK, scheme === 'dark'])
        await page.waitForTimeout(600)
        await page.screenshot({ path: path.join(out, `miku-narrow-${scheme}-${width}.png`) })
      }
      await page.setViewportSize({ width: 1440, height: 900 })
      await page.waitForTimeout(300)
    },
    async assert({ session, notes }) {
      const cards = (width) => notes[`cards-${width}`]
      const cardsFit = [560, 390].every(width => {
        const reading = cards(width)
        return reading !== undefined && reading.scrollWidth <= reading.innerWidth
          && reading.cards.length === 3
          && reading.cards.every(card => card.scrollWidth <= card.clientWidth && card.left >= 0 && card.right <= reading.innerWidth + 0.5 && (card.lockupRight === null || card.lockupRight <= card.cardRight + 0.5))
          && reading.overflowing.length === 0
      })
      const input = notes.input ?? {}
      const inputFit = input.innerWidth === 390 && input.scrollWidth <= input.innerWidth && input.cards.length === 2
        && input.cards.every(card => card.right <= input.innerWidth && card.scrollWidth <= card.clientWidth) && input.overflowing.length === 0
      const conv390 = notes['conversation-390'] ?? {}
      const conv560 = notes['conversation-560'] ?? {}
      const convFit = [conv390, conv560].every(reading => reading.innerWidth !== undefined && reading.scrollWidth <= reading.innerWidth && reading.bodyScrollWidth <= reading.innerWidth)
      const mascotFit = conv390.mascot === null || (conv390.composer !== null
        && conv390.mascot.width < 110 && conv390.mascot.bottom <= conv390.composer.top + 0.5)
      const search = notes.search ?? {}
      const capsule390 = notes['capsule-390'] ?? {}
      const capsuleFit = capsule390.outerHeight !== undefined
        && capsule390.labelLeftInset >= 10 && capsule390.arrowRightInset >= 10
        && capsule390.labelCenterDelta <= 1 && capsule390.chevronCenterDelta <= 1
        && capsule390.background.includes('linear-gradient') && Math.abs(capsule390.outerHeight - 33) <= 1
      const searchFit = search.dialog !== null && search.dialog !== undefined
        && search.dialog.left >= 0 && search.dialog.right <= search.innerWidth && search.dialog.bottom <= 800
        && search.filters !== null && search.filters.scrollWidth > search.filters.clientWidth && search.filters.overflowX === 'auto'
        && search.scrollWidth <= search.innerWidth
      return [
        check('560 与 390 像素下三张主题风格卡都在设置面板内且不溢出', cardsFit, JSON.stringify({ 560: cards(560), 390: cards(390) })),
        check('390 像素下上下文图示预览卡仍完整并可并排阅读', inputFit, JSON.stringify(input)),
        check('390 像素下已安装的吉祥物缩小并落在输入框上沿之外', mascotFit, JSON.stringify({ installed: conv390.mascot !== null, conv390, conv560 })),
        check('560 与 390 像素的对话页面没有横向溢出', convFit, JSON.stringify({ conv560, conv390 })),
        check('360 像素下搜索筛选行可横向滚动且浮层留在视口内', searchFit, JSON.stringify(search)),
        check('390 像素下已完成回合摘要仍在胶囊内对齐', capsuleFit, JSON.stringify({ capsule390, capsule560: notes['capsule-560'] })),
        check('窄屏场景控制台没有主题异常', session.problems.filter(problem => !/generation is still not ready/.test(problem)).length === 0, session.problems.slice(0, 3).join(' | ')),
      ]
    },
  }
}

export { mikuNarrowScenario }
