/**
 * The Miku theme on the host pages outside the conversation: the plugins
 * directory and the automation task page keep their layout while their tabs,
 * cards, buttons and search fields take the aqua glass of the main stage.
 */
import { mikuScenarioBase } from './miku-theme.mjs'

function readStyledElements(input) {
  const root = document.querySelector(input.root)
  if (root === null) return null
  const read = (element) => {
    if (element === null) return null
    const style = getComputedStyle(element)
    return {
      background: style.backgroundImage !== 'none' ? style.backgroundImage.slice(0, 200) : style.backgroundColor,
      radius: style.borderRadius,
      shadow: style.boxShadow.slice(0, 140),
      color: style.color,
      border: style.borderTopColor,
    }
  }
  const result = {}
  for (const [name, selector] of Object.entries(input.selectors)) result[name] = read(root.querySelector(selector))
  result.overflow = root.scrollWidth > root.clientWidth + 1
  return result
}

function mikuPagesScenario({ check }) {
  return {
    ...mikuScenarioBase(),
    async afterTurn({ page, notes }) {
      const pluginsNav = page.getByRole('button', { name: /^(插件|Plugins)$/ }).first()
      await pluginsNav.click()
      await page.locator('.V7pFBG_page').waitFor({ timeout: 9000 })
      await page.waitForTimeout(450)
      notes.plugins = await page.evaluate(readStyledElements, {
        root: '.V7pFBG_page',
        selectors: {
          activeTab: '.V7pFBG_pageTabs [role="tab"][aria-selected="true"]',
          inactiveTab: '.V7pFBG_pageTabs [role="tab"][aria-selected="false"]',
          card: '.V7pFBG_card',
          icon: '.V7pFBG_cardIcon',
          primary: '.O0EOaW_button.O0EOaW_primary',
          outline: '.O0EOaW_button.O0EOaW_outline',
        },
      })
      const automationNav = page.getByRole('button', { name: /^(自动化任务|Automations)$/ }).first()
      await automationNav.click()
      await page.locator('.olCj9W_page').waitFor({ timeout: 9000 })
      await page.waitForTimeout(450)
      notes.automation = await page.evaluate(readStyledElements, {
        root: '.olCj9W_page',
        selectors: {
          activeFilter: '.olCj9W_filterTabActive',
          inactiveFilter: '.olCj9W_filterTab:not(.olCj9W_filterTabActive)',
          search: '.dqzJAG_wrap',
          row: '.olCj9W_row',
          primary: '.O0EOaW_button.O0EOaW_primary',
        },
      })
    },
    async assert({ session, notes }) {
      const plugins = notes.plugins ?? null
      const automation = notes.automation ?? null
      const pluginsThemed = plugins !== null
        && (plugins.activeTab === null || (plugins.activeTab.background.includes('linear-gradient') && plugins.activeTab.background.includes('141, 243, 232')))
        && (plugins.inactiveTab === null || plugins.inactiveTab.radius === '9px')
        && plugins.card?.radius === '14px' && plugins.card.background.includes('linear-gradient')
        && plugins.icon?.radius === '13px' && plugins.icon.background.includes('57, 197, 187')
        && plugins.primary?.background.includes('linear-gradient')
        && plugins.outline?.radius === '999px' && plugins.outline.background.includes('57, 197, 187')
        && plugins.overflow === false
      const automationThemed = automation !== null
        && automation.activeFilter?.background.includes('linear-gradient')
        && automation.activeFilter.background.includes('141, 243, 232')
        && automation.inactiveFilter?.radius === '10px'
        && automation.search?.radius === '12px' && automation.search.background.includes('linear-gradient')
        && automation.primary?.background.includes('linear-gradient')
        && (automation.row === null || (automation.row.radius === '14px' && automation.row.background.includes('linear-gradient')))
        && automation.overflow === false
      return [
        check('插件页的分页、卡片与按钮使用初音玻璃', pluginsThemed, JSON.stringify(plugins)),
        check('自动化任务页的筛选、搜索与任务行使用初音玻璃', automationThemed, JSON.stringify(automation)),
        check('全页面场景控制台没有主题异常', session.problems.filter(problem => !/generation is still not ready/.test(problem)).length === 0, session.problems.slice(0, 3).join(' | ')),
      ]
    },
  }
}

export { mikuPagesScenario }
